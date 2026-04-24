"""Shared helpers for timestamps, item naming, and batch-progress callbacks."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable

from eval_api.schemas import EvaluationStatus


ProgressCallback = Callable[[int, int, dict[str, Any] | None], None]


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp for API responses and task state."""
    return datetime.now(timezone.utc)


def infer_item_name(explicit_name: str | None, *candidates: Any, index: int) -> str:
    """Resolve a human-readable item name for batch displays and artifact names."""
    if explicit_name:
        return explicit_name
    for candidate in candidates:
        if candidate:
            return str(candidate)
    return f"item_{index}"


def notify_batch_progress(
    progress_callback: ProgressCallback | None,
    *,
    completed: int,
    total: int,
    index: int,
    name: str,
    status: str,
    result_status: EvaluationStatus | None = None,
) -> None:
    """Emit a progress update when a batch item starts or finishes."""
    if progress_callback is None:
        return

    item_update: dict[str, Any] = {
        "index": index,
        "name": name,
        "status": status,
        "error": None,
    }
    if status == "running":
        item_update["started_at"] = utc_now()
    else:
        item_update["finished_at"] = utc_now()
        item_update["result_status"] = result_status
    progress_callback(completed, total, item_update)
