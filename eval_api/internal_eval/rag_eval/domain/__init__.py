"""Domain exports for the RAG evaluation tool."""

from eval_api.internal_eval.rag_eval.domain.common import ConfigError, Err, Ok, ParseError, Result, ValidationError
from eval_api.internal_eval.rag_eval.domain.grading import Grade, GradeResult, ThresholdConfig, ThresholdEntry
from eval_api.internal_eval.rag_eval.domain.models import (
    AnswerCorrectnessResult,
    AnswerRelevanceResult,
    FaithfulnessResult,
    RAGCase,
    RAGEvaluation,
    ReverseQuestionCandidate,
    StatementCheck,
)

__all__ = [
    "AnswerCorrectnessResult",
    "AnswerRelevanceResult",
    "ConfigError",
    "Err",
    "FaithfulnessResult",
    "Grade",
    "GradeResult",
    "Ok",
    "ParseError",
    "RAGCase",
    "RAGEvaluation",
    "Result",
    "ReverseQuestionCandidate",
    "StatementCheck",
    "ThresholdConfig",
    "ThresholdEntry",
    "ValidationError",
]

