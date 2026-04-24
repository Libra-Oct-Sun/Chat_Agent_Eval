"""Schemas related to async task submission and polling."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from eval_api.schemas.base import AsyncTaskStatus, BatchProgressStatus, EvaluationMode, EvaluationStatus, TaskRequestKind


class BatchProgressItem(BaseModel):
    """Per-item progress snapshot for batch async tasks."""

    index: int
    name: str
    status: BatchProgressStatus = "pending"
    result_status: EvaluationStatus | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None


class TaskStatusResponse(BaseModel):
    """Persisted async task snapshot returned by task endpoints."""

    task_id: str
    mode: EvaluationMode
    request_kind: TaskRequestKind
    status: AsyncTaskStatus
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    updated_at: datetime
    evaluation_id: str | None = None
    error: str | None = None
    result: dict[str, Any] | None = None
    progress_total: int = 1
    progress_completed: int = 0
    progress_percent: float = 0.0
    progress_items: list[BatchProgressItem] = Field(default_factory=list)
    cancellable: bool = True
    cancel_reason: str | None = None
