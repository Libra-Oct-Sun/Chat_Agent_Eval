"""Domain models that describe evaluation inputs and outputs."""
from __future__ import annotations

from dataclasses import dataclass, field

from .test_cases import ExceptionType, SlotMap, SlotValue, SuccessCriterion


@dataclass(slots=True, frozen=True)
class IntentRecognitionRecord:
    turn_id: int
    reference_intent: str
    recognized_intent: str


@dataclass(slots=True, frozen=True)
class IntentError:
    turn_id: int
    reference_intent: str
    recognized_intent: str


@dataclass(slots=True)
class IntentAccuracyResult:
    accuracy: float
    total_turns: int
    correct_turns: int
    errors: list[IntentError]
    message: str | None = None


@dataclass(slots=True, frozen=True)
class SlotError:
    slot_name: str
    expected_value: SlotValue
    actual_value: SlotValue
    reason: str


@dataclass(slots=True)
class SlotFillingResult:
    fill_rate: float
    completeness: bool
    accuracy_rate: float
    missing_slots: list[str]
    incorrect_slots: list[SlotError]
    turns_used: int | None = None
    message: str | None = None


@dataclass(slots=True)
class ReplyQualityResult:
    relevance: float
    faithfulness: float
    latency_ms: float | None = None


@dataclass(slots=True, frozen=True)
class TurnRelevancyDetail:
    turn_id: int | None
    score: float
    passed: bool
    reason: str


@dataclass(slots=True)
class TurnRelevancyResult:
    score: float
    total_turns: int
    relevant_turns: int
    details: list[TurnRelevancyDetail]
    message: str | None = None


@dataclass(slots=True)
class ConversationCompletenessResult:
    score: float
    completed: bool
    matched_signals: list[str]
    missing_signals: list[str]
    message: str | None = None


@dataclass(slots=True, frozen=True)
class MemoryCheck:
    item: str
    source_turn_id: int | None
    retained: bool
    evidence_turn_id: int | None = None
    evidence_text: str | None = None
    reason: str | None = None


@dataclass(slots=True)
class KnowledgeRetentionResult:
    score: float
    retained_items: int
    total_items: int
    details: list[MemoryCheck]
    message: str | None = None


@dataclass(slots=True, frozen=True)
class GroundingCheck:
    turn_id: int | None
    score: float
    grounded: bool
    evidence: str | None = None
    reason: str | None = None


@dataclass(slots=True)
class TurnFaithfulnessResult:
    score: float
    grounded_turns: int
    total_turns: int
    details: list[GroundingCheck]
    message: str | None = None


@dataclass(slots=True, frozen=True)
class ContextRelevancyCheck:
    turn_id: int | None
    context: str
    relevant: bool
    score: float
    reason: str | None = None


@dataclass(slots=True)
class ContextualRelevancyResult:
    score: float
    relevant_contexts: int
    total_contexts: int
    details: list[ContextRelevancyCheck]
    message: str | None = None


@dataclass(slots=True, frozen=True)
class StateAnomaly:
    turn_id: int
    type: str
    affected_fields: list[str]
    description: str


@dataclass(slots=True)
class CheckpointDetail:
    checkpoint_id: str
    expected_state: SlotMap
    actual_state: SlotMap
    passed: bool


@dataclass(slots=True)
class DSTResult:
    accuracy: float
    total_checkpoints: int
    correct_checkpoints: int
    anomalies: list[StateAnomaly]
    checkpoint_details: list[CheckpointDetail]
    message: str | None = None


@dataclass(slots=True, frozen=True)
class HandlingResult:
    scenario_id: str
    handled: bool
    failure_reason: str | None = None


@dataclass(slots=True, frozen=True)
class ExceptionDetail:
    scenario_id: str
    type: ExceptionType | str
    handled: bool
    failure_reason: str | None = None


@dataclass(slots=True)
class ExceptionHandlingResult:
    coverage_rate: float
    total_scenarios: int
    handled_scenarios: int
    details: list[ExceptionDetail]
    message: str | None = None


@dataclass(slots=True)
class FlowCorrectnessResult:
    order_correct: bool
    missing_steps: list[str]
    redundant_turns: list[int]
    end_condition_met: bool
    required_steps_completion: float


@dataclass(slots=True, frozen=True)
class TaskFailure:
    task_id: str
    missing_criteria: list[str]


@dataclass(slots=True)
class CompletionRateResult:
    completion_rate: float
    total_tasks: int
    completed_tasks: int
    failed_tasks: list[TaskFailure]
    message: str | None = None


@dataclass(slots=True)
class EfficiencyResult:
    efficiency: float
    min_turns: int
    actual_turns: int
    needs_optimization: bool
    message: str | None = None


@dataclass(slots=True)
class CSATDimensionScores:
    problem_resolution: float
    response_speed: float
    interaction_experience: float
    overall_satisfaction: float


@dataclass(slots=True)
class CSATResult:
    dimensions: CSATDimensionScores
    composite_score: float
    clamp_warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class TaskStatus:
    task_id: str
    success_criteria: list[SuccessCriterion]


@dataclass(slots=True)
class TaskEvaluation:
    task_id: str
    intent_accuracy: IntentAccuracyResult | None = None
    slot_filling: SlotFillingResult | None = None
    reply_quality: ReplyQualityResult | None = None
    turn_relevancy: TurnRelevancyResult | None = None
    turn_faithfulness: TurnFaithfulnessResult | None = None
    dst: DSTResult | None = None
    knowledge_retention: KnowledgeRetentionResult | None = None
    contextual_relevancy: ContextualRelevancyResult | None = None
    exception_handling: ExceptionHandlingResult | None = None
    flow_correctness: FlowCorrectnessResult | None = None
    conversation_completeness: ConversationCompletenessResult | None = None
    completion_rate: CompletionRateResult | None = None
    efficiency: EfficiencyResult | None = None
    csat: CSATResult | None = None
    backend_name: str | None = None
    api_base: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None

