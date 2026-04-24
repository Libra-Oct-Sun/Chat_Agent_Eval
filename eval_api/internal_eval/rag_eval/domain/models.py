"""Typed models for RAG evaluation inputs and outputs."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True, frozen=True)
class RAGCase:
    task_id: str
    question: str
    answer: str
    contexts: list[str]
    reference_answer: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True, frozen=True)
class StatementCheck:
    statement: str
    supported: bool
    evidence: str | None = None
    reason: str | None = None
    similarity: float | None = None


@dataclass(slots=True, frozen=True)
class ContextCheck:
    context: str
    relevant: bool
    reason: str | None = None
    similarity: float | None = None


@dataclass(slots=True, frozen=True)
class FaithfulnessResult:
    score: float
    total_statements: int
    supported_statements: int
    unsupported_statements: int
    statement_checks: list[StatementCheck]


@dataclass(slots=True, frozen=True)
class ReverseQuestionCandidate:
    question: str
    similarity: float


@dataclass(slots=True, frozen=True)
class AnswerRelevanceResult:
    score: float
    reverse_questions: list[ReverseQuestionCandidate]


@dataclass(slots=True, frozen=True)
class ContextPrecisionResult:
    score: float
    average_precision: float
    relevant_contexts: int
    total_contexts: int
    context_checks: list[ContextCheck]


@dataclass(slots=True, frozen=True)
class ContextRecallResult:
    score: float | None
    covered_statements: int
    total_statements: int
    statement_checks: list[StatementCheck]
    note: str | None = None


@dataclass(slots=True, frozen=True)
class ContextRelevancyResult:
    score: float
    relevant_contexts: int
    total_contexts: int
    context_checks: list[ContextCheck]


@dataclass(slots=True, frozen=True)
class AnswerSimilarityResult:
    score: float | None
    note: str | None = None


@dataclass(slots=True, frozen=True)
class AnswerCorrectnessResult:
    score: float | None
    semantic_similarity: float | None
    statement_coverage: float | None
    true_positives: int
    false_positives: int
    false_negatives: int
    key_statement_checks: list[StatementCheck]
    note: str | None = None


@dataclass(slots=True, frozen=True)
class RAGEvaluation:
    task_id: str
    question: str
    answer: str
    contexts: list[str]
    reference_answer: str | None
    faithfulness: FaithfulnessResult
    answer_relevance: AnswerRelevanceResult
    context_precision: ContextPrecisionResult
    context_recall: ContextRecallResult
    context_relevancy: ContextRelevancyResult
    answer_similarity: AnswerSimilarityResult
    answer_correctness: AnswerCorrectnessResult
    backend_name: str
    api_base: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)

