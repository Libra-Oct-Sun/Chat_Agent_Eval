"""Turn-level evaluation services."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.backends import MultiTurnEvaluationBackend
from eval_api.internal_eval.multi_turn_eval.domain.evaluations import (
    IntentAccuracyResult,
    IntentError,
    IntentRecognitionRecord,
    ReplyQualityResult,
    SlotError,
    SlotFillingResult,
)
from eval_api.internal_eval.multi_turn_eval.domain.test_cases import SlotMap


def evaluate_intent_accuracy(records: list[IntentRecognitionRecord]) -> IntentAccuracyResult:
    """Evaluate intent-recognition accuracy against reference labels."""
    if not records:
        return IntentAccuracyResult(
            accuracy=0.0,
            total_turns=0,
            correct_turns=0,
            errors=[],
            message="无有效轮次",
        )

    errors: list[IntentError] = []
    correct_turns = 0

    for record in records:
        if record.recognized_intent == record.reference_intent:
            correct_turns += 1
        else:
            errors.append(
                IntentError(
                    turn_id=record.turn_id,
                    reference_intent=record.reference_intent,
                    recognized_intent=record.recognized_intent,
                )
            )

    total_turns = len(records)
    return IntentAccuracyResult(
        accuracy=correct_turns / total_turns,
        total_turns=total_turns,
        correct_turns=correct_turns,
        errors=errors,
    )


def evaluate_slot_filling(
    required: list[str],
    actual: SlotMap,
    expected: SlotMap,
) -> SlotFillingResult:
    """Evaluate slot completeness and value accuracy for required slots."""
    if not required:
        return SlotFillingResult(
            fill_rate=1.0,
            completeness=True,
            accuracy_rate=1.0,
            missing_slots=[],
            incorrect_slots=[],
            message="无必需槽位",
        )

    missing_slots: list[str] = []
    incorrect_slots: list[SlotError] = []
    filled_count = 0

    for slot_name in required:
        if slot_name not in actual:
            missing_slots.append(slot_name)
            continue

        filled_count += 1
        actual_value = actual[slot_name]
        expected_value = expected.get(slot_name)

        if expected_value is not None and actual_value != expected_value:
            reason = "type_mismatch" if type(actual_value) is not type(expected_value) else "wrong_value"
            incorrect_slots.append(
                SlotError(
                    slot_name=slot_name,
                    expected_value=expected_value,
                    actual_value=actual_value,
                    reason=reason,
                )
            )

    total_required = len(required)
    correct_count = filled_count - len(incorrect_slots)
    return SlotFillingResult(
        fill_rate=filled_count / total_required,
        completeness=not missing_slots,
        accuracy_rate=correct_count / total_required,
        missing_slots=missing_slots,
        incorrect_slots=incorrect_slots,
    )


def evaluate_reply_quality(
    context: str,
    reply: str,
    reference: str | None = None,
    latency_ms: float | None = None,
    backend: MultiTurnEvaluationBackend | None = None,
) -> ReplyQualityResult:
    """Evaluate response relevance and faithfulness with an LLM backend."""
    if not reply:
        return ReplyQualityResult(relevance=0.0, faithfulness=0.0, latency_ms=latency_ms)

    if backend is None:
        raise ValueError("evaluate_reply_quality 需要传入 backend")

    relevance, faithfulness, _, _ = backend.score_reply_quality(
        context=context,
        reply=reply,
        reference=reference,
    )

    return ReplyQualityResult(
        relevance=relevance,
        faithfulness=faithfulness,
        latency_ms=latency_ms,
    )

