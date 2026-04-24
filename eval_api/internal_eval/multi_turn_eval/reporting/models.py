"""Typed report models used by the reporting layer."""
from __future__ import annotations

from dataclasses import dataclass, field

from eval_api.internal_eval.multi_turn_eval.domain.evaluations import (
    CompletionRateResult,
    ContextualRelevancyResult,
    ConversationCompletenessResult,
    CSATResult,
    DSTResult,
    EfficiencyResult,
    ExceptionHandlingResult,
    FlowCorrectnessResult,
    IntentAccuracyResult,
    KnowledgeRetentionResult,
    ReplyQualityResult,
    SlotFillingResult,
    TurnFaithfulnessResult,
    TurnRelevancyResult,
)
from eval_api.internal_eval.multi_turn_eval.domain.grading import Grade, GradeResult


@dataclass(slots=True, frozen=True)
class Issue:
    severity: str
    category: str
    description: str


@dataclass(slots=True)
class TurnLevelReport:
    intent_accuracy: IntentAccuracyResult | None = None
    slot_filling: SlotFillingResult | None = None
    reply_quality: ReplyQualityResult | None = None
    turn_relevancy: TurnRelevancyResult | None = None
    turn_faithfulness: TurnFaithfulnessResult | None = None


@dataclass(slots=True)
class DialogLevelReport:
    dst: DSTResult | None = None
    knowledge_retention: KnowledgeRetentionResult | None = None
    contextual_relevancy: ContextualRelevancyResult | None = None
    exception_handling: ExceptionHandlingResult | None = None
    flow_correctness: FlowCorrectnessResult | None = None


@dataclass(slots=True)
class TaskLevelReport:
    conversation_completeness: ConversationCompletenessResult | None = None
    completion_rate: CompletionRateResult | None = None
    efficiency: EfficiencyResult | None = None
    csat: CSATResult | None = None


@dataclass(slots=True)
class TaskReport:
    task_id: str
    turn_level: TurnLevelReport
    dialog_level: DialogLevelReport
    task_level: TaskLevelReport
    backend_name: str | None = None
    api_base: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None
    grades: dict[str, GradeResult] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


@dataclass(slots=True)
class TaskSummary:
    task_id: str
    key_metrics: dict[str, float]
    grades: dict[str, Grade]
    needs_attention: bool


@dataclass(slots=True)
class SystemOverview:
    total_tasks: int
    average_metrics: dict[str, float]
    overall_grades: dict[str, GradeResult]


@dataclass(slots=True)
class SystemReport:
    overview: SystemOverview
    task_comparison: list[TaskSummary]
    priority_optimizations: list[str]

