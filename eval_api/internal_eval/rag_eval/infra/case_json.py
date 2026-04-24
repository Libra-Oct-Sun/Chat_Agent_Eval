"""JSON parsing and formatting for RAG evaluation cases."""
from __future__ import annotations

import json
from typing import Any

from eval_api.internal_eval.rag_eval.domain.common import Err, Ok, ParseError, Result, ValidationError
from eval_api.internal_eval.rag_eval.domain.models import RAGCase


_REQUIRED_FIELDS: dict[str, type] = {
    "task_id": str,
    "question": str,
    "answer": str,
    "contexts": list,
}


def parse_case_json(raw: str) -> Result[RAGCase, ParseError]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        return Err(ParseError(reason=str(error), position=f"line {error.lineno} column {error.colno}"))

    if not isinstance(data, dict):
        return Err(ParseError(reason="top-level value must be a JSON object"))

    for field_name, expected_type in _REQUIRED_FIELDS.items():
        if field_name not in data:
            return Err(ParseError(reason=f"missing required field: {field_name}"))
        if not isinstance(data[field_name], expected_type):
            return Err(
                ParseError(
                    reason=(
                        f"field {field_name} expected {expected_type.__name__}, "
                        f"got {type(data[field_name]).__name__}"
                    )
                )
            )

    contexts_result = _validate_contexts(data["contexts"])
    if isinstance(contexts_result, Err):
        return Err(contexts_result.error)

    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict):
        return Err(ParseError(reason="metadata must be an object if provided"))

    reference_answer = data.get("reference_answer")
    if reference_answer is not None and not isinstance(reference_answer, str):
        return Err(ParseError(reason="reference_answer must be a string if provided"))

    return Ok(
        RAGCase(
            task_id=data["task_id"],
            question=data["question"],
            answer=data["answer"],
            contexts=contexts_result.value,
            reference_answer=reference_answer,
            metadata={str(key): str(value) for key, value in metadata.items()},
        )
    )


def _validate_contexts(raw_contexts: Any) -> Result[list[str], ParseError]:
    if not isinstance(raw_contexts, list):
        return Err(ParseError(reason="contexts must be a list of strings"))
    contexts: list[str] = []
    for index, item in enumerate(raw_contexts):
        if not isinstance(item, str):
            return Err(ParseError(reason=f"contexts[{index}] must be a string"))
        cleaned = item.strip()
        if not cleaned:
            return Err(ParseError(reason=f"contexts[{index}] must not be empty"))
        contexts.append(cleaned)
    if not contexts:
        return Err(ParseError(reason="contexts must contain at least one item"))
    return Ok(contexts)


def format_case_json(case: RAGCase) -> str:
    payload = {
        "task_id": case.task_id,
        "question": case.question,
        "answer": case.answer,
        "contexts": case.contexts,
    }
    if case.reference_answer is not None:
        payload["reference_answer"] = case.reference_answer
    if case.metadata:
        payload["metadata"] = case.metadata
    return json.dumps(payload, ensure_ascii=False, indent=2)

