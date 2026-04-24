"""Service package for evaluation orchestration.

The public API wrapper functions live here alongside the internal *_impl
callables.  Pipeline callables are re-exported at module level so that
monkeypatch-based test overrides keep working (patch ``eval_api.services``).
"""
from __future__ import annotations

from eval_api.internal_eval.shared_eval.cli_backend import extract_backend_info
from eval_api.internal_pipelines import (
    dump_case_json,
    render_multi_turn_batch_index_html,
    render_multi_turn_report_html,
    render_rag_batch_index_html,
    render_rag_report_html,
    run_multi_turn_pipeline,
    run_rag_pipeline,
    summarize_multi_turn_index,
    summarize_rag_index,
)
from eval_api.schemas import (
    CombinedBatchEvaluationRequest,
    CombinedEvaluationRequest,
    EvaluationResponse,
    MultiTurnBatchEvaluationRequest,
    MultiTurnEvaluationRequest,
    RAGBatchEvaluationRequest,
    RAGEvaluationRequest,
)
from eval_api.services.batch import (
    evaluate_combined_batch_impl,
    evaluate_multi_turn_batch_impl,
    evaluate_rag_batch_impl,
)
from eval_api.services.single import (
    evaluate_combined_impl,
    evaluate_multi_turn_impl,
    evaluate_rag_impl,
)
from eval_api.storage import LocalEvaluationStore


def evaluate_multi_turn(request: MultiTurnEvaluationRequest, store: LocalEvaluationStore) -> EvaluationResponse:
    """Run a single multi-turn evaluation and optionally persist the result."""
    return evaluate_multi_turn_impl(
        request,
        store,
        dump_case_json=dump_case_json,
        run_multi_turn_pipeline=run_multi_turn_pipeline,
        render_multi_turn_report_html=render_multi_turn_report_html,
    )


def evaluate_rag(request: RAGEvaluationRequest, store: LocalEvaluationStore) -> EvaluationResponse:
    """Run a single RAG evaluation and optionally persist the result."""
    return evaluate_rag_impl(
        request,
        store,
        dump_case_json=dump_case_json,
        run_rag_pipeline=run_rag_pipeline,
        render_rag_report_html=render_rag_report_html,
    )


def evaluate_combined(request: CombinedEvaluationRequest, store: LocalEvaluationStore) -> EvaluationResponse:
    """Run the multi-turn and RAG evaluators together for a single request."""
    return evaluate_combined_impl(
        request,
        store,
        dump_case_json=dump_case_json,
        run_multi_turn_pipeline=run_multi_turn_pipeline,
        run_rag_pipeline=run_rag_pipeline,
        render_multi_turn_report_html=render_multi_turn_report_html,
        render_rag_report_html=render_rag_report_html,
    )


def evaluate_multi_turn_batch(
    request: MultiTurnBatchEvaluationRequest,
    store: LocalEvaluationStore,
    progress_callback=None,
) -> EvaluationResponse:
    """Run a batch of multi-turn evaluations and generate an index artifact."""
    return evaluate_multi_turn_batch_impl(
        request,
        store,
        progress_callback=progress_callback,
        dump_case_json=dump_case_json,
        run_multi_turn_pipeline=run_multi_turn_pipeline,
        render_multi_turn_report_html=render_multi_turn_report_html,
        render_multi_turn_batch_index_html=render_multi_turn_batch_index_html,
        summarize_multi_turn_index=summarize_multi_turn_index,
        extract_backend_info=extract_backend_info,
    )


def evaluate_rag_batch(
    request: RAGBatchEvaluationRequest,
    store: LocalEvaluationStore,
    progress_callback=None,
) -> EvaluationResponse:
    """Run a batch of RAG evaluations and generate an index artifact."""
    return evaluate_rag_batch_impl(
        request,
        store,
        progress_callback=progress_callback,
        dump_case_json=dump_case_json,
        run_rag_pipeline=run_rag_pipeline,
        render_rag_report_html=render_rag_report_html,
        render_rag_batch_index_html=render_rag_batch_index_html,
        summarize_rag_index=summarize_rag_index,
        extract_backend_info=extract_backend_info,
    )


def evaluate_combined_batch(
    request: CombinedBatchEvaluationRequest,
    store: LocalEvaluationStore,
    progress_callback=None,
) -> EvaluationResponse:
    """Run paired multi-turn + RAG evaluations for each batch item."""
    return evaluate_combined_batch_impl(
        request,
        store,
        progress_callback=progress_callback,
        dump_case_json=dump_case_json,
        run_multi_turn_pipeline=run_multi_turn_pipeline,
        run_rag_pipeline=run_rag_pipeline,
        render_multi_turn_report_html=render_multi_turn_report_html,
        render_rag_report_html=render_rag_report_html,
    )


__all__ = [
    "dump_case_json",
    "evaluate_combined",
    "evaluate_combined_batch",
    "evaluate_combined_batch_impl",
    "evaluate_combined_impl",
    "evaluate_multi_turn",
    "evaluate_multi_turn_batch",
    "evaluate_multi_turn_batch_impl",
    "evaluate_multi_turn_impl",
    "evaluate_rag",
    "evaluate_rag_batch",
    "evaluate_rag_batch_impl",
    "evaluate_rag_impl",
    "run_multi_turn_pipeline",
    "run_rag_pipeline",
]
