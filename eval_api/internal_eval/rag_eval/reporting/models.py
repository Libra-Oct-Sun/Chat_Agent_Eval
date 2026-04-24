"""Typed report models for RAG reporting."""
from __future__ import annotations

from dataclasses import dataclass, field

from eval_api.internal_eval.rag_eval.domain.grading import Grade, GradeResult
from eval_api.internal_eval.rag_eval.domain.models import (
    AnswerCorrectnessResult,
    AnswerRelevanceResult,
    AnswerSimilarityResult,
    ContextPrecisionResult,
    ContextRecallResult,
    ContextRelevancyResult,
    FaithfulnessResult,
)


@dataclass(slots=True, frozen=True)
class Issue:
    severity: str
    category: str
    description: str


@dataclass(slots=True)
class RAGMetricReport:
    faithfulness: FaithfulnessResult
    answer_relevance: AnswerRelevanceResult
    context_precision: ContextPrecisionResult
    context_recall: ContextRecallResult
    context_relevancy: ContextRelevancyResult
    answer_similarity: AnswerSimilarityResult
    answer_correctness: AnswerCorrectnessResult


@dataclass(slots=True)
class RAGTaskReport:
    task_id: str
    question: str
    answer: str
    contexts: list[str]
    reference_answer: str | None
    backend_name: str
    api_base: str | None
    llm_model: str | None
    embedding_model: str | None
    metrics: RAGMetricReport
    grades: dict[str, GradeResult] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class TaskSummary:
    task_id: str
    key_metrics: dict[str, float]
    grades: dict[str, Grade]
    needs_attention: bool


@dataclass(slots=True)
class BatchOverview:
    total_tasks: int
    average_metrics: dict[str, float]
    overall_grades: dict[str, GradeResult]


@dataclass(slots=True)
class BatchReport:
    overview: BatchOverview
    task_comparison: list[TaskSummary]
    priority_optimizations: list[str]

