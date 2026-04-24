"""Response schemas for evaluation and operational endpoints."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from eval_api.schemas.base import EvaluationMode, EvaluationStatus


class ArtifactInfo(BaseModel):
    """Public artifact metadata returned by the API."""

    name: str
    media_type: str
    download_url: str


class StoredEvaluationSummary(BaseModel):
    """Compact representation used by the evaluation listing endpoint."""

    evaluation_id: str
    mode: EvaluationMode
    status: EvaluationStatus
    name: str | None = None
    created_at: datetime
    storage_dir: str
    artifact_count: int = 0


class EvaluationResponse(BaseModel):
    """Normalized evaluation response returned by sync endpoints."""

    evaluation_id: str
    mode: EvaluationMode
    status: EvaluationStatus
    created_at: datetime
    storage_dir: str | None = None
    result: dict[str, Any]
    artifacts: list[ArtifactInfo] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Health check payload exposing storage locations for diagnostics."""

    status: Literal["ok"] = "ok"
    storage_dir: str
    task_dir: str
