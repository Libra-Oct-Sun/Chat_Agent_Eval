"""Asynchronous task submission and polling routes."""
from __future__ import annotations

from typing import Any

from eval_api.core.progress import infer_item_name
from eval_api.schemas import (
    BatchProgressItem,
    CombinedBatchEvaluationRequest,
    CombinedEvaluationRequest,
    MultiTurnBatchEvaluationRequest,
    MultiTurnEvaluationRequest,
    RAGBatchEvaluationRequest,
    RAGEvaluationRequest,
    TaskStatusResponse,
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
from eval_api.tasks import AsyncEvaluationTaskManager


def register_task_routes(
    app: Any,
    *,
    store: LocalEvaluationStore,
    task_manager: AsyncEvaluationTaskManager,
    http_exception_cls: type,
) -> None:
    """Attach async task submission, polling, and cancellation endpoints."""

    @app.post("/api/v1/tasks/multi-turn", response_model=TaskStatusResponse)
    def submit_multi_turn_task(request: MultiTurnEvaluationRequest) -> TaskStatusResponse:
        return task_manager.submit(
            mode="multi_turn",
            request_kind="single",
            progress_total=1,
            runner_factory=lambda task_id: lambda: evaluate_multi_turn(request, store),
        )

    @app.post("/api/v1/tasks/multi-turn/batch", response_model=TaskStatusResponse)
    def submit_multi_turn_batch_task(request: MultiTurnBatchEvaluationRequest) -> TaskStatusResponse:
        return task_manager.submit(
            mode="multi_turn",
            request_kind="batch",
            progress_total=max(1, len(request.items)),
            progress_items=[
                BatchProgressItem(
                    index=index,
                    name=infer_item_name(item.name, item.case_data.get("task_id"), index=index),
                )
                for index, item in enumerate(request.items, start=1)
            ],
            runner_factory=lambda task_id: lambda: evaluate_multi_turn_batch(
                request,
                store,
                progress_callback=task_manager.make_progress_callback(task_id),
            ),
        )

    @app.post("/api/v1/tasks/rag", response_model=TaskStatusResponse)
    def submit_rag_task(request: RAGEvaluationRequest) -> TaskStatusResponse:
        return task_manager.submit(
            mode="rag",
            request_kind="single",
            progress_total=1,
            runner_factory=lambda task_id: lambda: evaluate_rag(request, store),
        )

    @app.post("/api/v1/tasks/rag/batch", response_model=TaskStatusResponse)
    def submit_rag_batch_task(request: RAGBatchEvaluationRequest) -> TaskStatusResponse:
        return task_manager.submit(
            mode="rag",
            request_kind="batch",
            progress_total=max(1, len(request.items)),
            progress_items=[
                BatchProgressItem(
                    index=index,
                    name=infer_item_name(item.name, item.case_data.get("task_id"), index=index),
                )
                for index, item in enumerate(request.items, start=1)
            ],
            runner_factory=lambda task_id: lambda: evaluate_rag_batch(
                request,
                store,
                progress_callback=task_manager.make_progress_callback(task_id),
            ),
        )

    @app.post("/api/v1/tasks/combined", response_model=TaskStatusResponse)
    def submit_combined_task(request: CombinedEvaluationRequest) -> TaskStatusResponse:
        return task_manager.submit(
            mode="combined",
            request_kind="single",
            progress_total=1,
            runner_factory=lambda task_id: lambda: evaluate_combined(request, store),
        )

    @app.post("/api/v1/tasks/combined/batch", response_model=TaskStatusResponse)
    def submit_combined_batch_task(request: CombinedBatchEvaluationRequest) -> TaskStatusResponse:
        return task_manager.submit(
            mode="combined",
            request_kind="batch",
            progress_total=max(1, len(request.items)),
            progress_items=[
                BatchProgressItem(
                    index=index,
                    name=infer_item_name(
                        item.name,
                        item.multi_turn_case.get("task_id"),
                        item.rag_case.get("task_id"),
                        index=index,
                    ),
                )
                for index, item in enumerate(request.items, start=1)
            ],
            runner_factory=lambda task_id: lambda: evaluate_combined_batch(
                request,
                store,
                progress_callback=task_manager.make_progress_callback(task_id),
            ),
        )

    @app.get("/api/v1/tasks", response_model=list[TaskStatusResponse])
    def list_tasks() -> list[TaskStatusResponse]:
        return task_manager.list()

    @app.get("/api/v1/tasks/{task_id}", response_model=TaskStatusResponse)
    def get_task(task_id: str) -> TaskStatusResponse:
        task = task_manager.get(task_id)
        if task is None:
            raise http_exception_cls(status_code=404, detail=f"task_id 不存在: {task_id}")
        return task

    @app.post("/api/v1/tasks/{task_id}/cancel", response_model=TaskStatusResponse)
    def cancel_task(task_id: str) -> TaskStatusResponse:
        task = task_manager.cancel(task_id)
        if task is None:
            raise http_exception_cls(status_code=404, detail=f"task_id 不存在: {task_id}")
        return task
