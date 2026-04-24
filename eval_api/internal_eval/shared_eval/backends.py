"""Shared OpenAI-compatible backend layer for all evaluation packages."""
from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Protocol, TypeAlias

from openai import OpenAI


logger = logging.getLogger(__name__)


class SharedEvaluationBackend(Protocol):
    """Superset protocol covering both RAG and multi-turn LLM judging needs."""

    name: str
    api_base: str | None
    llm_model: str | None
    embedding_model: str | None

    # RAG-oriented capabilities
    def decompose_statements(self, text: str) -> list[str]: ...

    def verify_statement(self, statement: str, contexts: list[str]) -> tuple[bool, str | None, str | None, float]: ...

    def generate_reverse_questions(self, answer: str) -> list[str]: ...

    def semantic_similarity(self, left: str, right: str) -> float: ...

    def extract_key_statements(self, reference_answer: str) -> list[str]: ...

    def statement_present(self, statement: str, answer: str) -> tuple[bool, float, str | None]: ...

    def judge_context_relevance(
        self,
        question: str,
        context: str,
        reference_answer: str | None = None,
        scenario: str | None = None,
    ) -> tuple[bool, float, str | None]: ...

    # Multi-turn oriented capabilities
    def score_reply_quality(
        self,
        *,
        context: str,
        reply: str,
        reference: str | None = None,
    ) -> tuple[float, float, str | None, str | None]: ...

    def judge_turn_relevance(
        self,
        *,
        user_context: str,
        assistant_reply: str,
        scenario: str | None = None,
        expected_outcome: str | None = None,
        reference_content: str | None = None,
    ) -> tuple[float, bool, str]: ...

    def judge_conversation_completeness(
        self,
        *,
        scenario: str | None,
        expected_outcome: str,
        transcript: str,
        success_criteria: list[str] | None = None,
    ) -> tuple[float, bool, list[str], list[str], str | None]: ...

    def judge_memory_retention(
        self,
        *,
        memory_items: list[str],
        transcript_after: str,
    ) -> list[dict[str, Any]]: ...

    def judge_turn_faithfulness(
        self,
        *,
        reply: str,
        evidence_sources: list[str],
    ) -> tuple[float, bool, str | None, str | None]: ...


EvaluationBackend: TypeAlias = SharedEvaluationBackend
MultiTurnEvaluationBackend: TypeAlias = SharedEvaluationBackend


@dataclass(slots=True, frozen=True)
class BackendConfig:
    name: str = "deepseek"
    api_base: str | None = None
    api_key: str | None = None
    api_key_env: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None
    timeout_seconds: int = 180
    max_retries: int = 2
    retry_delay_seconds: float = 1.0


class BackendExecutionError(RuntimeError):
    """Raised when the backend cannot obtain usable model output."""


class OpenAICompatibleBackend:
    """Shared OpenAI-compatible chat-model backend."""

    _BACKEND_DEFAULTS: dict[str, dict[str, str]] = {
        "deepseek": {
            "api_base": "https://api.deepseek.com",
            "api_key_env": "DEEPSEEK_API_KEY",
            "llm_model": "deepseek-chat",
        },
        "qwen": {
            "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "api_key_env": "DASHSCOPE_API_KEY",
            "llm_model": "qwen-plus",
        },
        "openai-compatible": {
            "api_base": "https://api.openai.com/v1",
            "api_key_env": "OPENAI_API_KEY",
            "llm_model": "gpt-4.1-mini",
        },
    }

    def __init__(self, config: BackendConfig):
        backend_name = config.name.strip() or "deepseek"
        defaults = self._BACKEND_DEFAULTS.get(backend_name, {})
        env_prefix = backend_name.upper().replace("-", "_")

        api_base = config.api_base or os.getenv(f"{env_prefix}_API_BASE") or defaults.get("api_base")
        api_key_env = config.api_key_env or defaults.get("api_key_env") or f"{env_prefix}_API_KEY"
        api_key = config.api_key or os.getenv(api_key_env)
        llm_model = config.llm_model or os.getenv(f"{env_prefix}_MODEL") or defaults.get("llm_model")

        if not api_base:
            raise ValueError(f"backend={backend_name} 时必须提供 api_base")
        if not llm_model:
            raise ValueError(f"backend={backend_name} 时必须提供 llm_model")
        if not api_key:
            raise ValueError(
                f"backend={backend_name} 时必须提供 API Key，可通过 --api-key、--api-key-env 或环境变量 {api_key_env}"
            )

        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.api_key_env = api_key_env
        self.llm_model = llm_model
        self.embedding_model = config.embedding_model
        self.timeout_seconds = config.timeout_seconds
        self.max_retries = max(0, config.max_retries)
        self.retry_delay_seconds = max(0.0, config.retry_delay_seconds)
        self.provider_name = backend_name
        self.name = f"{backend_name}:{self.llm_model}"
        self.client = OpenAI(api_key=self.api_key, base_url=self.api_base, timeout=self.timeout_seconds)

    # ---- RAG methods ----
    def decompose_statements(self, text: str) -> list[str]:
        prompt = (
            "下面给你的是生成模型输出的 answer。"
            "请把它拆成若干独立、可验证的事实陈述。"
            "请只输出 JSON 对象，格式为 {\"statements\": [\"陈述1\", \"陈述2\"]}，不要输出解释。"
        )
        return _json_array_strings_from_dict(self._chat_json(prompt, f"answer:\n{text}"), "statements")

    def verify_statement(self, statement: str, contexts: list[str]) -> tuple[bool, str | None, str | None, float]:
        prompt = (
            "你要判断生成答案中的一条陈述，是否能被检索系统返回的 contexts 支持。"
            "请只输出 JSON 对象，字段为 supported(boolean)、evidence(string|null)、reason(string)、similarity(number, 0到1)。"
        )
        payload = self._chat_json(
            prompt,
            "contexts:\n- " + "\n- ".join(contexts) + f"\n\nstatement:\n{statement}",
        )
        if not isinstance(payload, dict):
            return False, None, "模型未返回合法结果", 0.0
        return (
            bool(payload.get("supported", False)),
            _nullable_str(payload.get("evidence")),
            _nullable_str(payload.get("reason")) or "模型未说明原因",
            _bounded_float(payload.get("similarity"), 0.0),
        )

    def generate_reverse_questions(self, answer: str) -> list[str]:
        prompt = (
            "下面给你的是生成模型输出的 answer。"
            "请反向生成 3 个最可能对应的用户问题。"
            "请只输出 JSON 对象，格式为 {\"questions\": [\"问题1\", \"问题2\"]}。"
        )
        return _json_array_strings_from_dict(self._chat_json(prompt, f"answer:\n{answer}"), "questions")[:3]

    def semantic_similarity(self, left: str, right: str) -> float:
        prompt = (
            "请判断两段文本的语义相似度。"
            "只输出 JSON 对象，格式为 {\"score\": 0到1之间的数字, \"reason\": \"简短说明\"}。"
        )
        payload = self._chat_json(prompt, f"text_a:\n{left}\n\ntext_b:\n{right}")
        if not isinstance(payload, dict):
            return 0.0
        return _bounded_float(payload.get("score"), 0.0)

    def extract_key_statements(self, reference_answer: str) -> list[str]:
        prompt = (
            "下面给你的是人工标注的 reference_answer。"
            "请从中抽取关键事实陈述。"
            "请只输出 JSON 对象，格式为 {\"statements\": [\"关键陈述1\", \"关键陈述2\"]}。"
        )
        return _json_array_strings_from_dict(self._chat_json(prompt, f"reference_answer:\n{reference_answer}"), "statements")

    def statement_present(self, statement: str, answer: str) -> tuple[bool, float, str | None]:
        prompt = (
            "请判断生成模型输出的 answer 是否覆盖 reference_answer 中的某条关键陈述。"
            "只输出 JSON 对象，字段为 present(boolean)、matched_text(string|null)、similarity(number, 0到1)。"
        )
        payload = self._chat_json(prompt, f"reference statement:\n{statement}\n\nanswer:\n{answer}")
        if not isinstance(payload, dict):
            return False, 0.0, None

        present = bool(payload.get("present", False))
        similarity = _bounded_float(payload.get("similarity"), 0.0)
        matched_text = _nullable_str(payload.get("matched_text"))

        answer_normalized = _clean(answer)
        matched_in_answer = bool(matched_text and _clean(matched_text) in answer_normalized)
        if present and not (matched_in_answer or similarity >= 0.6):
            return False, 0.0, None
        return present, similarity, matched_text

    def judge_context_relevance(
        self,
        question: str,
        context: str,
        reference_answer: str | None = None,
        scenario: str | None = None,
    ) -> tuple[bool, float, str | None]:
        prompt = (
            "请判断一段上下文是否对当前评估目标有帮助。"
            "如果提供了 reference_answer，要考虑它是否覆盖标准答案关键证据；"
            "如果提供了 scenario，要考虑它是否匹配多轮场景。"
            "只输出 JSON 对象，字段为 relevant(boolean)、similarity(number, 0到1)、reason(string)。"
        )
        reference_part = f"\n\nreference_answer:\n{reference_answer}" if reference_answer else ""
        scenario_part = f"\n\nscenario:\n{scenario}" if scenario else ""
        payload = self._chat_json(
            prompt,
            f"question:\n{question}\n\ncontext:\n{context}{reference_part}{scenario_part}",
        )
        if not isinstance(payload, dict):
            return False, 0.0, "模型未返回合法结果"
        return (
            bool(payload.get("relevant", False)),
            _bounded_float(payload.get("similarity", payload.get("score")), 0.0),
            _nullable_str(payload.get("reason")) or "模型未说明原因",
        )

    # ---- Multi-turn methods ----
    def score_reply_quality(
        self,
        *,
        context: str,
        reply: str,
        reference: str | None = None,
    ) -> tuple[float, float, str | None, str | None]:
        prompt = (
            "请评估一轮多轮对话中的 assistant 回复质量。"
            "relevance_score 表示回复是否紧扣当前用户上下文。"
            "faithfulness_score 表示回复是否忠实于 reference_content；如果没有 reference_content，则返回 0。"
            "只输出 JSON 对象，字段为 relevance_score(number 0到1)、faithfulness_score(number 0到1)、"
            "relevance_reason(string)、faithfulness_reason(string)。"
        )
        reference_part = f"\n\nreference_content:\n{reference}" if reference else ""
        payload = self._chat_json(prompt, f"context:\n{context}\n\nassistant_reply:\n{reply}{reference_part}")
        if not isinstance(payload, dict):
            return 0.0, 0.0, "模型未返回合法结果", "模型未返回合法结果"
        return (
            _bounded_float(payload.get("relevance_score"), 0.0),
            _bounded_float(payload.get("faithfulness_score"), 0.0),
            _nullable_str(payload.get("relevance_reason")),
            _nullable_str(payload.get("faithfulness_reason")),
        )

    def judge_turn_relevance(
        self,
        *,
        user_context: str,
        assistant_reply: str,
        scenario: str | None = None,
        expected_outcome: str | None = None,
        reference_content: str | None = None,
    ) -> tuple[float, bool, str]:
        prompt = (
            "请评估 assistant 当前这一轮回复，是否与最近用户上下文、多轮场景目标保持相关。"
            "只输出 JSON 对象，字段为 score(number 0到1)、passed(boolean)、reason(string)。"
        )
        scenario_part = f"\n\nscenario:\n{scenario}" if scenario else ""
        outcome_part = f"\n\nexpected_outcome:\n{expected_outcome}" if expected_outcome else ""
        reference_part = f"\n\nreference_content:\n{reference_content}" if reference_content else ""
        payload = self._chat_json(
            prompt,
            f"recent_user_context:\n{user_context}\n\nassistant_reply:\n{assistant_reply}{scenario_part}{outcome_part}{reference_part}",
        )
        if not isinstance(payload, dict):
            return 0.0, False, "模型未返回合法结果"
        score = _bounded_float(payload.get("score"), 0.0)
        passed = bool(payload.get("passed", score >= 0.5))
        reason = _nullable_str(payload.get("reason")) or "模型未说明原因"
        return score, passed, reason

    def judge_conversation_completeness(
        self,
        *,
        scenario: str | None,
        expected_outcome: str,
        transcript: str,
        success_criteria: list[str] | None = None,
    ) -> tuple[float, bool, list[str], list[str], str | None]:
        prompt = (
            "请判断一段多轮对话是否达成了 expected_outcome。"
            "如果提供 success_criteria，需要一并参考。"
            "只输出 JSON 对象，字段为 score(number 0到1)、completed(boolean)、matched_signals(array<string>)、"
            "missing_signals(array<string>)、reason(string)。"
        )
        scenario_part = f"\n\nscenario:\n{scenario}" if scenario else ""
        criteria_part = ""
        if success_criteria:
            criteria_part = "\n\nsuccess_criteria:\n- " + "\n- ".join(success_criteria)
        payload = self._chat_json(
            prompt,
            f"expected_outcome:\n{expected_outcome}{scenario_part}{criteria_part}\n\ntranscript:\n{transcript}",
        )
        if not isinstance(payload, dict):
            return 0.0, False, [], [], "模型未返回合法结果"
        return (
            _bounded_float(payload.get("score"), 0.0),
            bool(payload.get("completed", False)),
            _json_array_strings(payload.get("matched_signals")),
            _json_array_strings(payload.get("missing_signals")),
            _nullable_str(payload.get("reason")),
        )

    def judge_memory_retention(
        self,
        *,
        memory_items: list[str],
        transcript_after: str,
    ) -> list[dict[str, Any]]:
        prompt = (
            "请检查多轮对话后半段是否仍然记住了一组关键记忆项。"
            "只输出 JSON 对象，格式为 {\"checks\": [{\"item\": string, \"retained\": boolean, \"score\": number, \"evidence\": string|null, \"reason\": string}]}。"
        )
        payload = self._chat_json(
            prompt,
            "memory_items:\n- " + "\n- ".join(memory_items) + f"\n\nfollow_up_transcript:\n{transcript_after}",
        )
        if not isinstance(payload, dict):
            return []
        checks = payload.get("checks")
        if not isinstance(checks, list):
            return []
        normalized: list[dict[str, Any]] = []
        for item in checks:
            if not isinstance(item, dict):
                continue
            normalized.append(
                {
                    "item": str(item.get("item", "")).strip(),
                    "retained": bool(item.get("retained", False)),
                    "score": _bounded_float(item.get("score"), 0.0),
                    "evidence": _nullable_str(item.get("evidence")),
                    "reason": _nullable_str(item.get("reason")),
                }
            )
        return normalized

    def judge_turn_faithfulness(
        self,
        *,
        reply: str,
        evidence_sources: list[str],
    ) -> tuple[float, bool, str | None, str | None]:
        prompt = (
            "请判断 assistant 回复是否忠实于给定证据。"
            "只输出 JSON 对象，字段为 score(number 0到1)、grounded(boolean)、evidence(string|null)、reason(string)。"
        )
        payload = self._chat_json(
            prompt,
            f"assistant_reply:\n{reply}\n\nevidence_sources:\n- " + "\n- ".join(evidence_sources),
        )
        if not isinstance(payload, dict):
            return 0.0, False, None, "模型未返回合法结果"
        return (
            _bounded_float(payload.get("score"), 0.0),
            bool(payload.get("grounded", False)),
            _nullable_str(payload.get("evidence")),
            _nullable_str(payload.get("reason")) or "模型未说明原因",
        )

    # ---- Shared transport ----
    def _chat_json(self, system_prompt: str, user_prompt: str) -> Any:
        last_exception: Exception | None = None
        last_content: str | None = None
        total_attempts = self.max_retries + 1
        for attempt in range(total_attempts):
            try:
                response = self.client.chat.completions.create(
                    model=self.llm_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    stream=False,
                    temperature=0,
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content or ""
                last_content = content
                payload = _extract_json_payload(content)
                if payload is not None:
                    return payload
                logger.warning(
                    "%s 返回内容不是合法 JSON。attempt=%s/%s, model=%s, preview=%s",
                    self.provider_name,
                    attempt + 1,
                    total_attempts,
                    self.llm_model,
                    content[:200],
                )
            except Exception as error:
                last_exception = error
                logger.exception(
                    "%s 调用失败。attempt=%s/%s, model=%s",
                    self.provider_name,
                    attempt + 1,
                    total_attempts,
                    self.llm_model,
                )

            if attempt < total_attempts - 1 and self.retry_delay_seconds > 0:
                time.sleep(self.retry_delay_seconds)

        message = (
            f"{self.provider_name} 在 {total_attempts} 次尝试后仍未返回可用 JSON。"
            f" model={self.llm_model}, api_base={self.api_base}"
        )
        if last_content:
            message += f", last_content={last_content[:200]}"
        if last_exception:
            message += f", last_error={last_exception}"
        if self.provider_name == "qwen":
            message += ", help=https://help.aliyun.com/model-studio/developer-reference/error-code"
        logger.error(message)
        raise BackendExecutionError(message)


def create_backend(config: BackendConfig | None = None) -> SharedEvaluationBackend:
    return OpenAICompatibleBackend(config or BackendConfig())


def _clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _nullable_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _bounded_float(value: Any, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    return max(0.0, min(1.0, number))


def _json_array_strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [text for item in value if (text := str(item).strip())]


def _json_array_strings_from_dict(payload: Any, key: str) -> list[str]:
    if not isinstance(payload, dict):
        return []
    return _json_array_strings(payload.get(key))


def _extract_json_payload(content: str) -> Any:
    text = content.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    code_block = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if code_block:
        candidate = code_block.group(1).strip()
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    for start_char, end_char in [("[", "]"), ("{", "}")]:
        start = text.find(start_char)
        end = text.rfind(end_char)
        if start != -1 and end != -1 and end > start:
            candidate = text[start : end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
    return None


__all__ = [
    "BackendConfig",
    "BackendExecutionError",
    "EvaluationBackend",
    "MultiTurnEvaluationBackend",
    "OpenAICompatibleBackend",
    "SharedEvaluationBackend",
    "create_backend",
]

