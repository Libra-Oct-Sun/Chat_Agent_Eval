"""Synchronous evaluation submission routes."""
from __future__ import annotations

from typing import Any

from eval_api.schemas import (
    CombinedBatchEvaluationRequest,
    CombinedEvaluationRequest,
    EvaluationResponse,
    MultiTurnBatchEvaluationRequest,
    MultiTurnEvaluationRequest,
    RAGBatchEvaluationRequest,
    RAGEvaluationRequest,
)
from eval_api.services import (
    evaluate_combined,
    evaluate_combined_batch,
    evaluate_multi_turn,
    evaluate_multi_turn_batch,
    evaluate_rag,
    evaluate_rag_batch,
)
from eval_api.storage import LocalEvaluationStore


def register_evaluation_routes(app: Any, *, store: LocalEvaluationStore) -> None:
    """Attach synchronous evaluation endpoints."""

    @app.post("/api/v1/evaluations/multi-turn", response_model=EvaluationResponse)
    def create_multi_turn_evaluation(request: MultiTurnEvaluationRequest) -> EvaluationResponse:
        return evaluate_multi_turn(request, store)

    @app.post("/api/v1/evaluations/multi-turn/batch", response_model=EvaluationResponse)
    def create_multi_turn_batch_evaluation(request: MultiTurnBatchEvaluationRequest) -> EvaluationResponse:
        return evaluate_multi_turn_batch(request, store)

    @app.post("/api/v1/evaluations/rag", response_model=EvaluationResponse)
    def create_rag_evaluation(request: RAGEvaluationRequest) -> EvaluationResponse:
        return evaluate_rag(request, store)

    @app.post("/api/v1/evaluations/rag/batch", response_model=EvaluationResponse)
    def create_rag_batch_evaluation(request: RAGBatchEvaluationRequest) -> EvaluationResponse:
        return evaluate_rag_batch(request, store)

    @app.post("/api/v1/evaluations/combined", response_model=EvaluationResponse)
    def create_combined_evaluation(request: CombinedEvaluationRequest) -> EvaluationResponse:
        return evaluate_combined(request, store)

    @app.post("/api/v1/evaluations/combined/batch", response_model=EvaluationResponse)
    def create_combined_batch_evaluation(request: CombinedBatchEvaluationRequest) -> EvaluationResponse:
        return evaluate_combined_batch(request, store)
