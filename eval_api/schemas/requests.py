"""Request schemas for sync and batch evaluation endpoints."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from eval_api.schemas.base import BackendConfigPayload, CSATScoresPayload, ExceptionResultPayload


class MultiTurnEvaluationItem(BaseModel):
    """Single multi-turn case definition used in sync and batch requests."""

    name: str | None = Field(default=None, description="可选任务名称，便于本地检索")
    case_data: dict[str, Any]
    csat_scores: CSATScoresPayload | None = None
    exception_results: list[ExceptionResultPayload] | None = None
    backend_config: BackendConfigPayload | None = None


class MultiTurnEvaluationRequest(MultiTurnEvaluationItem):
    """Single-request wrapper for multi-turn evaluation."""

    persist: bool = True


class MultiTurnBatchEvaluationRequest(BaseModel):
    """Batch request for multiple multi-turn evaluations."""

    name: str | None = Field(default=None, description="可选批量任务名称")
    items: list[MultiTurnEvaluationItem]
    persist: bool = True


class RAGEvaluationItem(BaseModel):
    """Single RAG case definition used in sync and batch requests."""

    name: str | None = Field(default=None, description="可选任务名称，便于本地检索")
    case_data: dict[str, Any]
    backend_config: BackendConfigPayload | None = None


class RAGEvaluationRequest(RAGEvaluationItem):
    """Single-request wrapper for RAG evaluation."""

    persist: bool = True


class RAGBatchEvaluationRequest(BaseModel):
    """Batch request for multiple RAG evaluations."""

    name: str | None = Field(default=None, description="可选批量任务名称")
    items: list[RAGEvaluationItem]
    persist: bool = True


class CombinedEvaluationItem(BaseModel):
    """Pair a multi-turn case and a RAG case into one combined request item."""

    name: str | None = Field(default=None, description="可选任务名称，便于本地检索")
    multi_turn_case: dict[str, Any]
    rag_case: dict[str, Any]
    csat_scores: CSATScoresPayload | None = None
    exception_results: list[ExceptionResultPayload] | None = None
    backend_config: BackendConfigPayload | None = None
    multi_turn_backend_config: BackendConfigPayload | None = None
    rag_backend_config: BackendConfigPayload | None = None


class CombinedEvaluationRequest(CombinedEvaluationItem):
    """Single-request wrapper for combined evaluation."""

    persist: bool = True


class CombinedBatchEvaluationRequest(BaseModel):
    """Batch request for combined multi-turn + RAG evaluation."""

    name: str | None = Field(default=None, description="可选批量任务名称")
    items: list[CombinedEvaluationItem]
    persist: bool = True
