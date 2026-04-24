"""Scenario-driven conversational evaluation services."""
from __future__ import annotations

import re

from eval_api.internal_eval.multi_turn_eval.backends import MultiTurnEvaluationBackend
from eval_api.internal_eval.multi_turn_eval.domain.evaluations import (
    ContextRelevancyCheck,
    ContextualRelevancyResult,
    ConversationCompletenessResult,
    GroundingCheck,
    KnowledgeRetentionResult,
    MemoryCheck,
    TurnFaithfulnessResult,
    TurnRelevancyDetail,
    TurnRelevancyResult,
)
from eval_api.internal_eval.multi_turn_eval.domain.test_cases import ConversationTurn, DialogTurn, TestCase, TurnRole

_LATIN_OR_DIGIT = re.compile(r"[a-z0-9_]+")
_CHINESE_BLOCK = re.compile(r"[\u4e00-\u9fff]+")
_GENERIC_TERMS = {
    "用户",
    "系统",
    "需要",
    "可以",
    "请问",
    "帮我",
    "一下",
    "这个",
    "那个",
    "我们",
    "你们",
    "已经",
    "还是",
    "一个",
    "问题",
    "说明",
    "情况",
    "提供",
    "处理",
    "进行",
    "然后",
}
_FOLLOW_UP_MARKERS = ("?", "？", "请问", "是否", "能否", "需要", "请提供", "什么时候", "哪里", "多少")


def evaluate_turn_relevancy(test_case: TestCase) -> TurnRelevancyResult:
    """Measure whether assistant turns stay relevant to the active conversation goal."""
    assistant_turns = [turn for turn in test_case.turns if _role_value(turn.role) == TurnRole.ASSISTANT.value]
    if not assistant_turns:
        return TurnRelevancyResult(
            score=0.0,
            total_turns=0,
            relevant_turns=0,
            details=[],
            message="无 assistant 轮次，无法计算 Turn Relevancy。",
        )

    details: list[TurnRelevancyDetail] = []
    relevant_turns = 0

    for turn in assistant_turns:
        prompt_context = _build_turn_context(test_case, turn.turn_id)
        candidates = [prompt_context]
        if test_case.scenario:
            candidates.append(test_case.scenario)
        if test_case.expected_outcome:
            candidates.append(test_case.expected_outcome)
        if turn.reference_content:
            candidates.append(turn.reference_content)

        best_score = max((_text_similarity(turn.content, candidate) for candidate in candidates if candidate), default=0.0)
        if best_score < 0.12 and _looks_like_follow_up_question(turn.content):
            best_score = max(best_score, 0.6)

        passed = best_score >= 0.5
        if passed:
            relevant_turns += 1

        details.append(
            TurnRelevancyDetail(
                turn_id=turn.turn_id,
                score=round(best_score, 4),
                passed=passed,
                reason="与最近上下文或目标高度相关" if passed else "与最近上下文的显式重合较弱",
            )
        )

    total_turns = len(details)
    return TurnRelevancyResult(
        score=round(relevant_turns / total_turns, 4),
        total_turns=total_turns,
        relevant_turns=relevant_turns,
        details=details,
    )


def evaluate_turn_relevancy_with_backend(
    test_case: TestCase,
    backend: MultiTurnEvaluationBackend,
) -> TurnRelevancyResult:
    """Measure turn relevancy using an LLM backend."""
    assistant_turns = [turn for turn in test_case.turns if _role_value(turn.role) == TurnRole.ASSISTANT.value]
    if not assistant_turns:
        return TurnRelevancyResult(
            score=0.0,
            total_turns=0,
            relevant_turns=0,
            details=[],
            message="无 assistant 轮次，无法计算 Turn Relevancy。",
        )

    details: list[TurnRelevancyDetail] = []
    relevant_turns = 0
    for turn in assistant_turns:
        score, passed, reason = backend.judge_turn_relevance(
            user_context=_build_turn_context(test_case, turn.turn_id),
            assistant_reply=turn.content,
            scenario=test_case.scenario,
            expected_outcome=test_case.expected_outcome,
            reference_content=turn.reference_content,
        )
        if passed:
            relevant_turns += 1
        details.append(
            TurnRelevancyDetail(
                turn_id=turn.turn_id,
                score=round(score, 4),
                passed=passed,
                reason=reason,
            )
        )

    total_turns = len(details)
    return TurnRelevancyResult(
        score=round(relevant_turns / total_turns, 4),
        total_turns=total_turns,
        relevant_turns=relevant_turns,
        details=details,
    )


def evaluate_conversation_completeness(test_case: TestCase) -> ConversationCompletenessResult:
    """Measure whether the conversation reaches the expected outcome."""
    if test_case.success_criteria:
        matched = [item.description for item in test_case.success_criteria if item.met]
        missing = [item.description for item in test_case.success_criteria if not item.met]
        total = len(test_case.success_criteria)
        score = len(matched) / total if total else 0.0
        return ConversationCompletenessResult(
            score=round(score, 4),
            completed=not missing and total > 0,
            matched_signals=matched,
            missing_signals=missing,
            message="基于 success_criteria 计算完成度。",
        )

    if not test_case.expected_outcome:
        return ConversationCompletenessResult(
            score=0.0,
            completed=False,
            matched_signals=[],
            missing_signals=[],
            message="未提供 expected_outcome，无法计算 Conversation Completeness。",
        )

    assistant_text = "\n".join(
        turn.content for turn in test_case.turns if _role_value(turn.role) == TurnRole.ASSISTANT.value
    )
    final_reply = next(
        (turn.content for turn in reversed(test_case.turns) if _role_value(turn.role) == TurnRole.ASSISTANT.value),
        "",
    )
    score = max(
        _text_similarity(test_case.expected_outcome, assistant_text),
        _text_similarity(test_case.expected_outcome, final_reply),
    )
    expected_signals = _extract_keywords(test_case.expected_outcome)
    transcript_text = "\n".join(turn.content for turn in test_case.turns)
    matched_signals = [signal for signal in expected_signals if _contains_keyword(transcript_text, signal)]
    missing_signals = [signal for signal in expected_signals if signal not in matched_signals]

    return ConversationCompletenessResult(
        score=round(score, 4),
        completed=score >= 0.7,
        matched_signals=matched_signals,
        missing_signals=missing_signals,
    )


def evaluate_conversation_completeness_with_backend(
    test_case: TestCase,
    backend: MultiTurnEvaluationBackend,
) -> ConversationCompletenessResult:
    """Measure conversation completeness using an LLM backend."""
    if not test_case.expected_outcome:
        return evaluate_conversation_completeness(test_case)

    transcript = "\n".join(f"{_role_value(turn.role)}: {turn.content}" for turn in test_case.turns)
    score, completed, matched, missing, reason = backend.judge_conversation_completeness(
        scenario=test_case.scenario,
        expected_outcome=test_case.expected_outcome,
        transcript=transcript,
        success_criteria=[item.description for item in test_case.success_criteria] or None,
    )
    return ConversationCompletenessResult(
        score=round(score, 4),
        completed=completed,
        matched_signals=matched,
        missing_signals=missing,
        message=reason,
    )


def evaluate_knowledge_retention(test_case: TestCase) -> KnowledgeRetentionResult:
    """Measure whether information introduced earlier is preserved later in the dialog."""
    memory_items = _collect_memory_items(test_case)
    if not memory_items:
        return KnowledgeRetentionResult(
            score=0.0,
            retained_items=0,
            total_items=0,
            details=[],
            message="未识别到可追踪的记忆项。",
        )

    details: list[MemoryCheck] = []
    retained_items = 0
    for item, source_turn_id in memory_items:
        evidence_turn_id = _find_memory_evidence(test_case, item, source_turn_id)
        retained = evidence_turn_id is not None
        if retained:
            retained_items += 1
        details.append(
            MemoryCheck(
                item=item,
                source_turn_id=source_turn_id,
                retained=retained,
                evidence_turn_id=evidence_turn_id,
            )
        )

    total_items = len(details)
    return KnowledgeRetentionResult(
        score=round(retained_items / total_items, 4),
        retained_items=retained_items,
        total_items=total_items,
        details=details,
    )


def evaluate_knowledge_retention_with_backend(
    test_case: TestCase,
    backend: MultiTurnEvaluationBackend,
) -> KnowledgeRetentionResult:
    """Measure memory retention using an LLM backend."""
    memory_items = _collect_memory_items(test_case)
    if not memory_items:
        return KnowledgeRetentionResult(
            score=0.0,
            retained_items=0,
            total_items=0,
            details=[],
            message="未识别到可追踪的记忆项。",
        )

    details: list[MemoryCheck] = []
    retained_items = 0
    for item, source_turn_id in memory_items:
        transcript_after = _build_transcript_after_turn(test_case, source_turn_id)
        checks = backend.judge_memory_retention(memory_items=[item], transcript_after=transcript_after)
        check = checks[0] if checks else {"item": item, "retained": False, "evidence": None, "reason": "模型未返回结果"}
        retained = bool(check.get("retained", False))
        evidence_text = check.get("evidence") if isinstance(check.get("evidence"), str) else None
        evidence_turn_id = _find_turn_id_by_evidence(test_case, evidence_text, source_turn_id)
        if retained:
            retained_items += 1
        details.append(
            MemoryCheck(
                item=item,
                source_turn_id=source_turn_id,
                retained=retained,
                evidence_turn_id=evidence_turn_id,
                evidence_text=evidence_text,
                reason=str(check.get("reason")) if check.get("reason") is not None else None,
            )
        )

    total_items = len(details)
    return KnowledgeRetentionResult(
        score=round(retained_items / total_items, 4),
        retained_items=retained_items,
        total_items=total_items,
        details=details,
    )


def evaluate_turn_faithfulness(test_case: TestCase) -> TurnFaithfulnessResult | None:
    """Measure whether assistant turns stay grounded in provided references or retrieval contexts."""
    details: list[GroundingCheck] = []
    grounded_turns = 0

    for turn in test_case.turns:
        if _role_value(turn.role) != TurnRole.ASSISTANT.value:
            continue
        evidence_sources = list(turn.retrieval_context)
        if turn.reference_content:
            evidence_sources.append(turn.reference_content)
        if not evidence_sources:
            continue

        evidence = max(evidence_sources, key=lambda item: _text_similarity(turn.content, item))
        score = _text_similarity(turn.content, evidence)
        grounded = score >= 0.5
        if grounded:
            grounded_turns += 1
        details.append(
            GroundingCheck(
                turn_id=turn.turn_id,
                score=round(score, 4),
                grounded=grounded,
                evidence=evidence,
                reason="回复与提供的参考证据保持一致" if grounded else "回复与参考证据的重合较弱",
            )
        )

    if not details:
        return None

    total_turns = len(details)
    return TurnFaithfulnessResult(
        score=round(grounded_turns / total_turns, 4),
        grounded_turns=grounded_turns,
        total_turns=total_turns,
        details=details,
    )


def evaluate_turn_faithfulness_with_backend(
    test_case: TestCase,
    backend: MultiTurnEvaluationBackend,
) -> TurnFaithfulnessResult | None:
    """Measure groundedness using an LLM backend."""
    details: list[GroundingCheck] = []
    grounded_turns = 0
    for turn in test_case.turns:
        if _role_value(turn.role) != TurnRole.ASSISTANT.value:
            continue
        evidence_sources = list(turn.retrieval_context)
        if turn.reference_content:
            evidence_sources.append(turn.reference_content)
        if not evidence_sources:
            continue
        score, grounded, evidence, reason = backend.judge_turn_faithfulness(
            reply=turn.content,
            evidence_sources=evidence_sources,
        )
        if grounded:
            grounded_turns += 1
        details.append(
            GroundingCheck(
                turn_id=turn.turn_id,
                score=round(score, 4),
                grounded=grounded,
                evidence=evidence,
                reason=reason,
            )
        )

    if not details:
        return None

    total_turns = len(details)
    return TurnFaithfulnessResult(
        score=round(grounded_turns / total_turns, 4),
        grounded_turns=grounded_turns,
        total_turns=total_turns,
        details=details,
    )


def evaluate_contextual_relevancy(test_case: TestCase) -> ContextualRelevancyResult | None:
    """Measure whether retrieved contexts are relevant to the active user request."""
    checks: list[ContextRelevancyCheck] = []
    relevant_contexts = 0

    for turn in test_case.turns:
        if not turn.retrieval_context:
            continue
        prompt_context = _build_turn_context(test_case, turn.turn_id)
        for context in turn.retrieval_context:
            score = max(_text_similarity(prompt_context, context), _text_similarity(test_case.scenario or "", context))
            relevant = score >= 0.45
            if relevant:
                relevant_contexts += 1
            checks.append(
                ContextRelevancyCheck(
                    turn_id=turn.turn_id,
                    context=context,
                    relevant=relevant,
                    score=round(score, 4),
                    reason="检索内容与当前问题高度相关" if relevant else "检索内容与当前问题的显式重合较弱",
                )
            )

    if not checks:
        return None

    total_contexts = len(checks)
    return ContextualRelevancyResult(
        score=round(relevant_contexts / total_contexts, 4),
        relevant_contexts=relevant_contexts,
        total_contexts=total_contexts,
        details=checks,
    )


def evaluate_contextual_relevancy_with_backend(
    test_case: TestCase,
    backend: MultiTurnEvaluationBackend,
) -> ContextualRelevancyResult | None:
    """Measure retrieval-context relevancy using an LLM backend."""
    checks: list[ContextRelevancyCheck] = []
    relevant_contexts = 0

    for turn in test_case.turns:
        if not turn.retrieval_context:
            continue
        question = _build_turn_context(test_case, turn.turn_id) or test_case.scenario or ""
        for context in turn.retrieval_context:
            relevant, score, reason = backend.judge_context_relevance(
                question=question,
                context=context,
                scenario=test_case.scenario,
            )
            if relevant:
                relevant_contexts += 1
            checks.append(
                ContextRelevancyCheck(
                    turn_id=turn.turn_id,
                    context=context,
                    relevant=relevant,
                    score=round(score, 4),
                    reason=reason,
                )
            )

    if not checks:
        return None

    total_contexts = len(checks)
    return ContextualRelevancyResult(
        score=round(relevant_contexts / total_contexts, 4),
        relevant_contexts=relevant_contexts,
        total_contexts=total_contexts,
        details=checks,
    )


def build_conversation_turns(dialog_flow: list[DialogTurn]) -> list[ConversationTurn]:
    """Convert legacy dialog-flow samples into a conversational turn sequence."""
    turns: list[ConversationTurn] = []
    sequence_id = 1
    for dialog_turn in dialog_flow:
        turns.append(
            ConversationTurn(
                role=TurnRole.USER,
                turn_id=sequence_id,
                content=dialog_turn.user_input,
                additional_metadata={"source_turn_id": dialog_turn.turn_id},
            )
        )
        sequence_id += 1
        if dialog_turn.system_reply is None:
            continue
        turns.append(
            ConversationTurn(
                role=TurnRole.ASSISTANT,
                turn_id=sequence_id,
                content=dialog_turn.system_reply,
                reference_content=dialog_turn.reference_content,
                additional_metadata={"source_turn_id": dialog_turn.turn_id},
            )
        )
        sequence_id += 1
    return turns


def _build_turn_context(test_case: TestCase, turn_id: int | None) -> str:
    if turn_id is None:
        return test_case.scenario or ""

    snippets: list[str] = []
    for turn in test_case.turns:
        if turn.turn_id is None or turn.turn_id >= turn_id:
            break
        if _role_value(turn.role) == TurnRole.USER.value:
            snippets.append(turn.content)
    return "\n".join(snippets[-2:])


def _collect_memory_items(test_case: TestCase) -> list[tuple[str, int | None]]:
    items: list[tuple[str, int | None]] = []
    seen: set[str] = set()

    for dialog_turn in test_case.dialog_flow:
        for value in dialog_turn.expected_slots.values():
            item = str(value).strip()
            if len(item) < 2 or item in seen:
                continue
            items.append((item, dialog_turn.turn_id))
            seen.add(item)

    if items:
        return items

    for turn in test_case.turns:
        if _role_value(turn.role) != TurnRole.USER.value:
            continue
        for keyword in _extract_keywords(turn.content)[:3]:
            if keyword in seen:
                continue
            items.append((keyword, turn.turn_id))
            seen.add(keyword)
    return items


def _find_memory_evidence(test_case: TestCase, item: str, source_turn_id: int | None) -> int | None:
    for dialog_turn in test_case.dialog_flow:
        if source_turn_id is not None and dialog_turn.turn_id <= source_turn_id:
            continue
        if item in dialog_turn.user_input or (dialog_turn.system_reply and item in dialog_turn.system_reply):
            return dialog_turn.turn_id
        if any(str(value) == item for value in (dialog_turn.actual_slots or {}).values()):
            return dialog_turn.turn_id

    for turn in test_case.turns:
        if turn.turn_id is None or source_turn_id is None or turn.turn_id <= source_turn_id:
            continue
        if item in turn.content:
            return turn.turn_id
    return None


def _build_transcript_after_turn(test_case: TestCase, source_turn_id: int | None) -> str:
    lines: list[str] = []
    for turn in test_case.turns:
        if source_turn_id is not None and turn.turn_id is not None and turn.turn_id <= source_turn_id:
            continue
        lines.append(f"{_role_value(turn.role)}: {turn.content}")
    return "\n".join(lines)


def _find_turn_id_by_evidence(test_case: TestCase, evidence_text: str | None, source_turn_id: int | None) -> int | None:
    if not evidence_text:
        return None
    for turn in test_case.turns:
        if source_turn_id is not None and turn.turn_id is not None and turn.turn_id <= source_turn_id:
            continue
        if evidence_text in turn.content or turn.content in evidence_text:
            return turn.turn_id
    return None


def _text_similarity(left: str, right: str) -> float:
    left_tokens = set(_extract_keywords(left))
    right_tokens = set(_extract_keywords(right))
    if not left_tokens or not right_tokens:
        return 0.0
    union = left_tokens | right_tokens
    return len(left_tokens & right_tokens) / len(union)


def _extract_keywords(text: str) -> list[str]:
    if not text:
        return []

    normalized = text.lower()
    tokens: list[str] = []
    tokens.extend(_LATIN_OR_DIGIT.findall(normalized))

    for chunk in _CHINESE_BLOCK.findall(text):
        if len(chunk) <= 4:
            tokens.append(chunk)
        for size in (2, 3):
            if len(chunk) < size:
                continue
            for index in range(len(chunk) - size + 1):
                tokens.append(chunk[index:index + size])

    filtered: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        token = token.strip()
        if len(token) < 2 or token in _GENERIC_TERMS or token in seen:
            continue
        filtered.append(token)
        seen.add(token)
    return filtered


def _contains_keyword(text: str, keyword: str) -> bool:
    return keyword in text or _text_similarity(text, keyword) >= 0.5


def _looks_like_follow_up_question(text: str) -> bool:
    return any(marker in text for marker in _FOLLOW_UP_MARKERS)


def _role_value(role: TurnRole | str) -> str:
    return role.value if isinstance(role, TurnRole) else str(role)


__all__ = [
    "build_conversation_turns",
    "evaluate_contextual_relevancy",
    "evaluate_contextual_relevancy_with_backend",
    "evaluate_conversation_completeness",
    "evaluate_conversation_completeness_with_backend",
    "evaluate_knowledge_retention",
    "evaluate_knowledge_retention_with_backend",
    "evaluate_turn_faithfulness",
    "evaluate_turn_faithfulness_with_backend",
    "evaluate_turn_relevancy",
    "evaluate_turn_relevancy_with_backend",
]
