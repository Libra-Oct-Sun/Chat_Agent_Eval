"""Application services that orchestrate cross-module evaluation flows."""
from __future__ import annotations

from dataclasses import dataclass

from eval_api.internal_eval.multi_turn_eval.analytics.coverage import CoverageResult, DeviationWarning, analyze_coverage as analyze_case_coverage, check_coverage_deviations
from eval_api.internal_eval.multi_turn_eval.backends import BackendConfig, create_backend
from eval_api.internal_eval.multi_turn_eval.domain.common import ParseError
from eval_api.internal_eval.multi_turn_eval.domain.evaluations import (
    CSATDimensionScores,
    HandlingResult,
    IntentRecognitionRecord,
    TaskEvaluation,
    TaskStatus,
)
from eval_api.internal_eval.multi_turn_eval.domain.grading import ThresholdConfig
from eval_api.internal_eval.multi_turn_eval.domain.test_cases import DialogTurn, SlotMap, StateRecord, TestCase
from eval_api.internal_eval.multi_turn_eval.evaluators.dialog import (
    evaluate_dst,
    evaluate_exception_handling,
    evaluate_flow_correctness,
)
from eval_api.internal_eval.multi_turn_eval.evaluators.conversation import (
    evaluate_contextual_relevancy_with_backend,
    evaluate_conversation_completeness_with_backend,
    evaluate_knowledge_retention_with_backend,
    evaluate_turn_faithfulness_with_backend,
    evaluate_turn_relevancy_with_backend,
)
from eval_api.internal_eval.multi_turn_eval.evaluators.task import (
    evaluate_completion_rate,
    evaluate_csat,
    evaluate_dialog_efficiency,
)
from eval_api.internal_eval.multi_turn_eval.evaluators.turn import (
    evaluate_intent_accuracy,
    evaluate_reply_quality,
    evaluate_slot_filling,
)
from eval_api.internal_eval.multi_turn_eval.infra.test_case_json import parse_test_case_json
from eval_api.internal_eval.multi_turn_eval.reporting.generator import generate_system_report, generate_task_report
from eval_api.internal_eval.multi_turn_eval.reporting.models import SystemReport, TaskReport


@dataclass(slots=True, frozen=True)
class SlotEvaluationSample:
    turn_id: int
    required_slots: list[str]
    actual_slots: SlotMap
    expected_slots: SlotMap


@dataclass(slots=True, frozen=True)
class ReplyEvaluationSample:
    turn_id: int
    context: str
    reply: str
    reference: str | None
    latency_ms: float | None


def run_evaluation_pipeline(
    raw_json: str,
    config: ThresholdConfig | None = None,
    csat_scores: CSATDimensionScores | None = None,
    exception_results: list[HandlingResult] | None = None,
    backend_config: BackendConfig | None = None,
) -> TaskReport | ParseError:
    """Run the full evaluation flow over a raw JSON test case."""
    parsed = parse_test_case_json(raw_json)
    if not parsed.ok:
        return parsed.error

    test_case = parsed.value
    try:
        backend = create_backend(backend_config or BackendConfig())
    except ValueError as error:
        return ParseError(reason=str(error))

    evaluation = build_task_evaluation(
        test_case=test_case,
        csat_scores=csat_scores,
        exception_results=exception_results,
        backend=backend,
    )
    return generate_task_report(evaluation, config)


def build_task_evaluation(
    test_case: TestCase,
    *,
    backend=None,
    csat_scores: CSATDimensionScores | None = None,
    exception_results: list[HandlingResult] | None = None,
) -> TaskEvaluation:
    """Build a task evaluation from a parsed test case and optional external signals."""
    if backend is None:
        backend = create_backend(BackendConfig())

    intent_records = collect_intent_recognition_records(test_case.dialog_flow)
    slot_sample = select_latest_slot_sample(test_case.dialog_flow)
    reply_sample = select_first_reply_sample(test_case.dialog_flow)

    intent_result = evaluate_intent_accuracy(intent_records) if intent_records else None
    slot_result = None
    if slot_sample is not None:
        slot_result = evaluate_slot_filling(
            required=slot_sample.required_slots,
            actual=slot_sample.actual_slots,
            expected=slot_sample.expected_slots,
        )
        slot_result.turns_used = slot_sample.turn_id

    reply_result = None
    if reply_sample is not None:
        reply_result = evaluate_reply_quality(
            context=reply_sample.context,
            reply=reply_sample.reply,
            reference=reply_sample.reference,
            latency_ms=reply_sample.latency_ms,
            backend=backend,
        )

    turn_relevancy_result = evaluate_turn_relevancy_with_backend(test_case, backend) if test_case.turns else None
    turn_faithfulness_result = evaluate_turn_faithfulness_with_backend(test_case, backend) if test_case.turns else None
    knowledge_retention_result = evaluate_knowledge_retention_with_backend(test_case, backend) if test_case.turns else None
    contextual_relevancy_result = evaluate_contextual_relevancy_with_backend(test_case, backend) if test_case.turns else None

    dst_result = evaluate_dst(test_case.checkpoints, build_state_records(test_case.dialog_flow)) if test_case.checkpoints else None
    exception_result = None
    if test_case.exception_cases and exception_results is not None:
        exception_result = evaluate_exception_handling(test_case.exception_cases, exception_results)
    flow_result = evaluate_flow_correctness(test_case.expected_flow, test_case.dialog_flow) if test_case.expected_flow else None

    completion_result = evaluate_completion_rate(
        [TaskStatus(task_id=test_case.task_id, success_criteria=test_case.success_criteria)]
    )
    efficiency_result = (
        evaluate_dialog_efficiency(test_case.min_turns, len(test_case.dialog_flow))
        if test_case.min_turns is not None
        else None
    )
    csat_result = evaluate_csat(csat_scores) if csat_scores is not None else None
    conversation_completeness_result = evaluate_conversation_completeness_with_backend(test_case, backend)

    return TaskEvaluation(
        task_id=test_case.task_id,
        intent_accuracy=intent_result,
        slot_filling=slot_result,
        reply_quality=reply_result,
        turn_relevancy=turn_relevancy_result,
        turn_faithfulness=turn_faithfulness_result,
        dst=dst_result,
        knowledge_retention=knowledge_retention_result,
        contextual_relevancy=contextual_relevancy_result,
        exception_handling=exception_result,
        flow_correctness=flow_result,
        conversation_completeness=conversation_completeness_result,
        completion_rate=completion_result,
        efficiency=efficiency_result,
        csat=csat_result,
        backend_name=getattr(backend, "name", None),
        api_base=getattr(backend, "api_base", None),
        llm_model=getattr(backend, "llm_model", None),
        embedding_model=getattr(backend, "embedding_model", None),
    )


def collect_intent_recognition_records(dialog_flow: list[DialogTurn]) -> list[IntentRecognitionRecord]:
    """Collect intent-recognition comparisons from turns that contain observed intent labels."""
    return [
        IntentRecognitionRecord(
            turn_id=turn.turn_id,
            reference_intent=turn.expected_intent,
            recognized_intent=turn.recognized_intent,
        )
        for turn in dialog_flow
        if turn.recognized_intent is not None
    ]


def select_latest_slot_sample(dialog_flow: list[DialogTurn]) -> SlotEvaluationSample | None:
    """Select the latest turn that contains actual slot values for slot evaluation."""
    for turn in reversed(dialog_flow):
        if turn.actual_slots is None:
            continue
        return SlotEvaluationSample(
            turn_id=turn.turn_id,
            required_slots=list(turn.expected_slots.keys()),
            actual_slots=turn.actual_slots,
            expected_slots=turn.expected_slots,
        )
    return None


def select_first_reply_sample(dialog_flow: list[DialogTurn]) -> ReplyEvaluationSample | None:
    """Select the first turn that contains a system reply for reply-quality evaluation."""
    for turn in dialog_flow:
        if turn.system_reply is None:
            continue
        return ReplyEvaluationSample(
            turn_id=turn.turn_id,
            context=turn.user_input,
            reply=turn.system_reply,
            reference=turn.reference_content,
            latency_ms=turn.response_latency_ms,
        )
    return None


def build_state_records(dialog_flow: list[DialogTurn]) -> list[StateRecord]:
    """Build state records from turns that contain observed slot snapshots."""
    return [
        StateRecord(turn_id=turn.turn_id, state=turn.actual_slots)
        for turn in dialog_flow
        if turn.actual_slots is not None
    ]


def run_system_evaluation(
    evaluations: list[TaskEvaluation],
    config: ThresholdConfig | None = None,
) -> SystemReport:
    """Generate a system-level report from task evaluations."""
    return generate_system_report(evaluations, config)


def analyze_coverage(test_cases: list[TestCase]) -> tuple[CoverageResult, list[DeviationWarning]]:
    """Generate coverage statistics together with deviation warnings."""
    coverage = analyze_case_coverage(test_cases)
    return coverage, check_coverage_deviations(coverage)

