"""Single-item evaluation orchestration implementations."""
from __future__ import annotations

from typing import Any, Callable

from eval_api.core.progress import utc_now
from eval_api.core.report_builders import build_combined_single_artifacts
from eval_api.schemas import CombinedEvaluationRequest, EvaluationResponse, MultiTurnEvaluationRequest, RAGEvaluationRequest
from eval_api.services.helpers import (
    build_artifact,
    build_multi_turn_payload_from_item,
    build_rag_payload_from_item,
    finalize_response,
    resolve_collection_status,
    resolve_single_status,
)
from eval_api.storage import LocalEvaluationStore


def evaluate_multi_turn_impl(
    request: MultiTurnEvaluationRequest,
    store: LocalEvaluationStore,
    *,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_multi_turn_pipeline: Callable[..., Any],
    render_multi_turn_report_html: Callable[[dict[str, Any]], str],
) -> EvaluationResponse:
    """Run a single multi-turn evaluation and optionally persist the result."""
    created_at = utc_now()
    evaluation_id = store.create_evaluation_id("multi_turn")
    result_payload = build_multi_turn_payload_from_item(
        request,
        dump_case_json=dump_case_json,
        run_multi_turn_pipeline=run_multi_turn_pipeline,
    )
    status = resolve_single_status(result_payload)
    return finalize_response(
        store=store,
        evaluation_id=evaluation_id,
        mode="multi_turn",
        status=status,
        name=request.name,
        created_at=created_at,
        request_payload=request.model_dump(mode="json"),
        result_payload=result_payload,
        artifacts=[build_artifact("report.html", render_multi_turn_report_html(result_payload), "text/html; charset=utf-8")],
        persist=request.persist,
    )


def evaluate_rag_impl(
    request: RAGEvaluationRequest,
    store: LocalEvaluationStore,
    *,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_rag_pipeline: Callable[..., Any],
    render_rag_report_html: Callable[[dict[str, Any]], str],
) -> EvaluationResponse:
    """Run a single RAG evaluation and optionally persist the result."""
    created_at = utc_now()
    evaluation_id = store.create_evaluation_id("rag")
    result_payload = build_rag_payload_from_item(
        request,
        dump_case_json=dump_case_json,
        run_rag_pipeline=run_rag_pipeline,
    )
    status = resolve_single_status(result_payload)
    return finalize_response(
        store=store,
        evaluation_id=evaluation_id,
        mode="rag",
        status=status,
        name=request.name,
        created_at=created_at,
        request_payload=request.model_dump(mode="json"),
        result_payload=result_payload,
        artifacts=[build_artifact("report.html", render_rag_report_html(result_payload), "text/html; charset=utf-8")],
        persist=request.persist,
    )


def evaluate_combined_impl(
    request: CombinedEvaluationRequest,
    store: LocalEvaluationStore,
    *,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_multi_turn_pipeline: Callable[..., Any],
    run_rag_pipeline: Callable[..., Any],
    render_multi_turn_report_html: Callable[[dict[str, Any]], str],
    render_rag_report_html: Callable[[dict[str, Any]], str],
) -> EvaluationResponse:
    """Run the multi-turn and RAG evaluators together for a single request."""
    created_at = utc_now()
    evaluation_id = store.create_evaluation_id("combined")

    multi_turn_payload = build_multi_turn_payload_from_item(
        request,
        dump_case_json=dump_case_json,
        run_multi_turn_pipeline=run_multi_turn_pipeline,
    )
    rag_payload = build_rag_payload_from_item(
        request,
        dump_case_json=dump_case_json,
        run_rag_pipeline=run_rag_pipeline,
    )
    result_payload = {
        "mode": "combined",
        "multi_turn": multi_turn_payload,
        "rag": rag_payload,
    }
    status = resolve_collection_status([multi_turn_payload, rag_payload])

    return finalize_response(
        store=store,
        evaluation_id=evaluation_id,
        mode="combined",
        status=status,
        name=request.name,
        created_at=created_at,
        request_payload=request.model_dump(mode="json"),
        result_payload=result_payload,
        artifacts=build_combined_single_artifacts(
            evaluation_id=evaluation_id,
            multi_turn_payload=multi_turn_payload,
            rag_payload=rag_payload,
            multi_turn_report_renderer=render_multi_turn_report_html,
            rag_report_renderer=render_rag_report_html,
        ),
        persist=request.persist,
    )
