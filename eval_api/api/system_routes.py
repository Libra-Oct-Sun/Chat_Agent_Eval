"""System and operational HTTP routes."""
from __future__ import annotations

from typing import Any

from eval_api.schemas import EvaluationResponse, HealthResponse, StoredEvaluationSummary
from eval_api.storage import LocalEvaluationStore


def register_system_routes(
    app: Any,
    *,
    store: LocalEvaluationStore,
    http_exception_cls: type,
    file_response_cls: type,
) -> None:
    """Attach health, listing, and artifact-download routes."""

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(storage_dir=str(store.root_dir), task_dir=str(store.task_dir))

    @app.get("/api/v1/evaluations", response_model=list[StoredEvaluationSummary])
    def list_evaluations() -> list[StoredEvaluationSummary]:
        return store.list()

    @app.get("/api/v1/evaluations/{evaluation_id}", response_model=EvaluationResponse)
    def get_evaluation(evaluation_id: str) -> EvaluationResponse:
        response = store.get(evaluation_id)
        if response is None:
            raise http_exception_cls(status_code=404, detail=f"evaluation_id 不存在: {evaluation_id}")
        return response

    @app.get("/api/v1/evaluations/{evaluation_id}/artifacts/{artifact_name:path}")
    def download_artifact(evaluation_id: str, artifact_name: str):
        artifact = store.get_artifact(evaluation_id, artifact_name)
        if artifact is None:
            raise http_exception_cls(status_code=404, detail=f"artifact 不存在: {artifact_name}")
        artifact_path, media_type = artifact
        return file_response_cls(path=artifact_path, media_type=media_type, filename=artifact_path.name)
