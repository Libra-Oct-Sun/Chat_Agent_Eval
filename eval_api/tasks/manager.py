"""Async task manager for evaluation jobs."""
from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Callable

from eval_api.schemas import BatchProgressItem, EvaluationMode, EvaluationResponse, TaskRequestKind, TaskStatusResponse
from eval_api.storage import LocalEvaluationStore


class AsyncEvaluationTaskManager:
    """Submit evaluation jobs to a background executor and persist task status."""

    def __init__(self, store: LocalEvaluationStore, max_workers: int = 4):
        """Create a task manager backed by a thread pool and the local store."""
        self.store = store
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="eval-api")
        self._futures: dict[str, Future[None]] = {}
        self._lock = Lock()

    def submit(
        self,
        *,
        mode: EvaluationMode,
        request_kind: TaskRequestKind,
        progress_total: int = 1,
        progress_items: list[BatchProgressItem] | None = None,
        runner_factory: Callable[[str], Callable[[], EvaluationResponse]],
    ) -> TaskStatusResponse:
        """Create a task record and schedule its execution in the background."""
        created_at = datetime.now(timezone.utc)
        task_id = self.store.create_task_id(mode, request_kind)
        initial = TaskStatusResponse(
            task_id=task_id,
            mode=mode,
            request_kind=request_kind,
            status="pending",
            created_at=created_at,
            started_at=None,
            finished_at=None,
            updated_at=created_at,
            progress_total=max(1, progress_total),
            progress_completed=0,
            progress_percent=0.0,
            progress_items=progress_items or [],
            cancellable=True,
            cancel_reason="任务尚未开始执行，可直接取消",
        )
        self.store.save_task(initial)
        future = self.executor.submit(self._run_task, task_id, runner_factory(task_id))
        with self._lock:
            self._futures[task_id] = future
        return initial

    def get(self, task_id: str) -> TaskStatusResponse | None:
        """Fetch the latest task snapshot."""
        return self.store.get_task(task_id)

    def list(self) -> list[TaskStatusResponse]:
        """List all tasks."""
        return self.store.list_tasks()

    def cancel(self, task_id: str) -> TaskStatusResponse | None:
        """Cancel a task if it has not started running yet."""
        task = self.store.get_task(task_id)
        if task is None:
            return None
        if task.status in {"completed", "failed", "cancelled"}:
            return task

        with self._lock:
            future = self._futures.get(task_id)

        if future is not None and future.cancel():
            updated = self.store.update_task(
                task_id,
                status="cancelled",
                error="任务在执行前已取消",
                finished_at=datetime.now(timezone.utc),
                cancellable=False,
                cancel_reason="任务已取消",
            )
            with self._lock:
                self._futures.pop(task_id, None)
            return updated

        return self.store.update_task(
            task_id,
            status=task.status,
            error="任务已开始执行，当前不支持中途取消",
            cancellable=False,
            cancel_reason="任务已进入运行态，当前版本不支持中途强制取消",
        )

    def make_progress_callback(self, task_id: str) -> Callable[[int, int, dict[str, Any] | None], None]:
        """Build a callback that batch evaluators can use to report progress."""

        def callback(completed: int, total: int, item_update: dict[str, Any] | None = None) -> None:
            safe_total = max(1, total)
            safe_completed = max(0, min(completed, safe_total))
            current = self.store.get_task(task_id)
            progress_items = current.progress_items if current is not None else []
            if item_update is not None:
                progress_items = self._merge_progress_items(progress_items, item_update)
            self.store.update_task(
                task_id,
                status="running",
                progress_total=safe_total,
                progress_completed=safe_completed,
                progress_percent=round((safe_completed / safe_total) * 100, 2),
                progress_items=progress_items,
                cancellable=False,
                cancel_reason="任务已开始执行，当前版本不支持中途强制取消",
            )

        return callback

    def _run_task(self, task_id: str, runner: Callable[[], EvaluationResponse]) -> None:
        """Execute a task runner and persist either its success or failure state."""
        current = self.store.get_task(task_id)
        if current is None or current.status == "cancelled":
            with self._lock:
                self._futures.pop(task_id, None)
            return

        self.store.update_task(
            task_id,
            status="running",
            error=None,
            started_at=datetime.now(timezone.utc),
            progress_completed=0,
            progress_percent=0.0,
            cancellable=False,
            cancel_reason="任务已开始执行，当前版本不支持中途强制取消",
        )
        try:
            response = runner()
        except Exception as error:  # noqa: BLE001
            self.store.update_task(
                task_id,
                status="failed",
                error=str(error),
                finished_at=datetime.now(timezone.utc),
                cancellable=False,
                cancel_reason="任务执行失败，无法取消",
            )
            with self._lock:
                self._futures.pop(task_id, None)
            return
        total = current.progress_total if current.progress_total > 0 else 1
        self.store.update_task(
            task_id,
            status="completed",
            evaluation_id=response.evaluation_id,
            result=response.result,
            error=None,
            progress_total=total,
            progress_completed=total,
            progress_percent=100.0,
            finished_at=datetime.now(timezone.utc),
            cancellable=False,
            cancel_reason="任务已完成，无法取消",
        )
        with self._lock:
            self._futures.pop(task_id, None)

    def _merge_progress_items(
        self,
        existing: list[BatchProgressItem],
        item_update: dict[str, Any],
    ) -> list[BatchProgressItem]:
        """Merge a single progress-item delta into the current ordered item list."""
        items = {item.index: item for item in existing}
        index = int(item_update["index"])
        base = items.get(index, BatchProgressItem(index=index, name=str(item_update.get("name") or f"item_{index}")))
        items[index] = base.model_copy(update=item_update)
        return [items[key] for key in sorted(items)]
