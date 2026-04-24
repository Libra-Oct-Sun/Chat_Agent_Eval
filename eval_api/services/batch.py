"""Batch evaluation orchestration implementations."""
from __future__ import annotations

from typing import Any, Callable

from eval_api.core.progress import ProgressCallback, infer_item_name, notify_batch_progress, utc_now
from eval_api.core.report_builders import build_combined_batch_result, build_mode_batch_result
from eval_api.schemas import (
    CombinedBatchEvaluationRequest,
    EvaluationResponse,
    MultiTurnBatchEvaluationRequest,
    RAGBatchEvaluationRequest,
)
from eval_api.services.helpers import (
    build_artifact,
    build_multi_turn_payload_from_item,
    build_rag_payload_from_item,
    finalize_response,
    resolve_collection_status,
    resolve_single_status,
    slugify,
)
from eval_api.storage import LocalEvaluationStore


def evaluate_multi_turn_batch_impl(
    request: MultiTurnBatchEvaluationRequest,
    store: LocalEvaluationStore,
    *,
    progress_callback: ProgressCallback | None,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_multi_turn_pipeline: Callable[..., Any],
    render_multi_turn_report_html: Callable[[dict[str, Any]], str],
    render_multi_turn_batch_index_html: Callable[..., str],
    summarize_multi_turn_index: Callable[..., dict[str, Any]],
    extract_backend_info: Callable[[dict[str, Any]], dict[str, Any]],
) -> EvaluationResponse:
    """Run a batch of multi-turn evaluations and generate an index artifact."""
    created_at = utc_now()
    evaluation_id = store.create_evaluation_id("multi_turn")
    payloads: list[dict[str, Any]] = []
    total = len(request.items)

    for index, item in enumerate(request.items, start=1):
        item_name = infer_item_name(item.name, item.case_data.get("task_id"), index=index)
        notify_batch_progress(
            progress_callback,
            completed=index - 1,
            total=total,
            index=index,
            name=item_name,
            status="running",
        )
        payload = build_multi_turn_payload_from_item(
            item,
            dump_case_json=dump_case_json,
            run_multi_turn_pipeline=run_multi_turn_pipeline,
        )
        payloads.append(payload)
        notify_batch_progress(
            progress_callback,
            completed=index,
            total=total,
            index=index,
            name=item_name,
            status="completed",
            result_status=resolve_single_status(payload),
        )

    result_payload, artifacts = build_mode_batch_result(
        evaluation_id=evaluation_id,
        mode="multi_turn",
        batch_name=request.name,
        payloads=payloads,
        single_report_renderer=render_multi_turn_report_html,
        batch_index_renderer=render_multi_turn_batch_index_html,
        index_entry_builder=summarize_multi_turn_index,
        backend_info_extractor=extract_backend_info,
    )
    status = resolve_collection_status(payloads)
    return finalize_response(
        store=store,
        evaluation_id=evaluation_id,
        mode="multi_turn",
        status=status,
        name=request.name,
        created_at=created_at,
        request_payload=request.model_dump(mode="json"),
        result_payload=result_payload,
        artifacts=artifacts,
        persist=request.persist,
    )


def evaluate_rag_batch_impl(
    request: RAGBatchEvaluationRequest,
    store: LocalEvaluationStore,
    *,
    progress_callback: ProgressCallback | None,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_rag_pipeline: Callable[..., Any],
    render_rag_report_html: Callable[[dict[str, Any]], str],
    render_rag_batch_index_html: Callable[..., str],
    summarize_rag_index: Callable[..., dict[str, Any]],
    extract_backend_info: Callable[[dict[str, Any]], dict[str, Any]],
) -> EvaluationResponse:
    """Run a batch of RAG evaluations and generate an index artifact."""
    created_at = utc_now()
    evaluation_id = store.create_evaluation_id("rag")
    payloads: list[dict[str, Any]] = []
    total = len(request.items)

    for index, item in enumerate(request.items, start=1):
        item_name = infer_item_name(item.name, item.case_data.get("task_id"), index=index)
        notify_batch_progress(
            progress_callback,
            completed=index - 1,
            total=total,
            index=index,
            name=item_name,
            status="running",
        )
        payload = build_rag_payload_from_item(
            item,
            dump_case_json=dump_case_json,
            run_rag_pipeline=run_rag_pipeline,
        )
        payloads.append(payload)
        notify_batch_progress(
            progress_callback,
            completed=index,
            total=total,
            index=index,
            name=item_name,
            status="completed",
            result_status=resolve_single_status(payload),
        )

    result_payload, artifacts = build_mode_batch_result(
        evaluation_id=evaluation_id,
        mode="rag",
        batch_name=request.name,
        payloads=payloads,
        single_report_renderer=render_rag_report_html,
        batch_index_renderer=render_rag_batch_index_html,
        index_entry_builder=summarize_rag_index,
        backend_info_extractor=extract_backend_info,
    )
    status = resolve_collection_status(payloads)
    return finalize_response(
        store=store,
        evaluation_id=evaluation_id,
        mode="rag",
        status=status,
        name=request.name,
        created_at=created_at,
        request_payload=request.model_dump(mode="json"),
        result_payload=result_payload,
        artifacts=artifacts,
        persist=request.persist,
    )


def evaluate_combined_batch_impl(
    request: CombinedBatchEvaluationRequest,
    store: LocalEvaluationStore,
    *,
    progress_callback: ProgressCallback | None,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_multi_turn_pipeline: Callable[..., Any],
    run_rag_pipeline: Callable[..., Any],
    render_multi_turn_report_html: Callable[[dict[str, Any]], str],
    render_rag_report_html: Callable[[dict[str, Any]], str],
) -> EvaluationResponse:
    """Run paired multi-turn + RAG evaluations for each batch item."""
    created_at = utc_now()
    evaluation_id = store.create_evaluation_id("combined")
    items: list[dict[str, Any]] = []
    statuses: list[dict[str, Any]] = []
    child_artifacts: list[dict[str, str]] = []
    total = len(request.items)

    for index, item in enumerate(request.items, start=1):
        item_name = infer_item_name(
            item.name,
            item.multi_turn_case.get("task_id"),
            item.rag_case.get("task_id"),
            index=index,
        )
        notify_batch_progress(
            progress_callback,
            completed=index - 1,
            total=total,
            index=index,
            name=item_name,
            status="running",
        )

        multi_turn_payload = build_multi_turn_payload_from_item(
            item,
            dump_case_json=dump_case_json,
            run_multi_turn_pipeline=run_multi_turn_pipeline,
        )
        rag_payload = build_rag_payload_from_item(
            item,
            dump_case_json=dump_case_json,
            run_rag_pipeline=run_rag_pipeline,
        )
        item_status = resolve_collection_status([multi_turn_payload, rag_payload])
        base_name = f"items/{index:03d}-{slugify(item_name)}"

        items.append(
            {
                "name": item_name,
                "status": item_status,
                "multi_turn_status": multi_turn_payload.get("status"),
                "rag_status": rag_payload.get("status"),
                "multi_turn_task_id": multi_turn_payload.get("task_id"),
                "rag_task_id": rag_payload.get("task_id"),
                "multi_turn_html": f"/api/v1/evaluations/{evaluation_id}/artifacts/{base_name}-multi-turn.html",
                "rag_html": f"/api/v1/evaluations/{evaluation_id}/artifacts/{base_name}-rag.html",
                "multi_turn": multi_turn_payload,
                "rag": rag_payload,
            }
        )
        statuses.extend([multi_turn_payload, rag_payload])
        child_artifacts.extend(
            [
                build_artifact(
                    f"{base_name}-multi-turn.html",
                    render_multi_turn_report_html(multi_turn_payload),
                    "text/html; charset=utf-8",
                ),
                build_artifact(
                    f"{base_name}-rag.html",
                    render_rag_report_html(rag_payload),
                    "text/html; charset=utf-8",
                ),
            ]
        )

        notify_batch_progress(
            progress_callback,
            completed=index,
            total=total,
            index=index,
            name=item_name,
            status="completed",
            result_status=item_status,
        )

    result_payload, artifacts = build_combined_batch_result(
        evaluation_id=evaluation_id,
        batch_name=request.name,
        items=items,
    )

    status = resolve_collection_status(statuses)
    return finalize_response(
        store=store,
        evaluation_id=evaluation_id,
        mode="combined",
        status=status,
        name=request.name,
        created_at=created_at,
        request_payload=request.model_dump(mode="json"),
        result_payload=result_payload,
        artifacts=[*child_artifacts, *artifacts],
        persist=request.persist,
    )
