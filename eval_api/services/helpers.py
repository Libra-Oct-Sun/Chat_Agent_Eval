"""Shared helper functions for evaluation orchestration.

These helpers keep the sync and batch service modules compact while preserving a
single place for response normalization and persistence logic.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from eval_api.internal_eval.shared_eval.common import ParseError
from eval_api.internal_eval.shared_eval.json_utils import to_jsonable
from eval_api.schemas import EvaluationMode, EvaluationResponse, EvaluationStatus
from eval_api.storage import LocalEvaluationStore


def build_multi_turn_payload_from_item(
    request: Any,
    *,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_multi_turn_pipeline: Callable[..., Any],
) -> dict[str, Any]:
    """Run the multi-turn evaluator and normalize its output for API responses."""
    report = run_multi_turn_pipeline(
        dump_case_json(request.case_data if hasattr(request, "case_data") else request.multi_turn_case),
        csat_scores=getattr(request, "csat_scores", None),
        exception_results=getattr(request, "exception_results", None),
        backend_config=getattr(request, "multi_turn_backend_config", None) or getattr(request, "backend_config", None),
    )
    return normalize_report(report)


def build_rag_payload_from_item(
    request: Any,
    *,
    dump_case_json: Callable[[dict[str, Any]], str],
    run_rag_pipeline: Callable[..., Any],
) -> dict[str, Any]:
    """Run the RAG evaluator and normalize its output for API responses."""
    report = run_rag_pipeline(
        dump_case_json(request.case_data if hasattr(request, "case_data") else request.rag_case),
        backend_config=getattr(request, "rag_backend_config", None) or getattr(request, "backend_config", None),
    )
    return normalize_report(report)


def normalize_report(report: Any) -> dict[str, Any]:
    """Convert evaluator output objects into JSON-ready API payloads."""
    if isinstance(report, ParseError):
        return {
            "status": "parse_error",
            "reason": report.reason,
            "position": report.position,
        }
    payload = to_jsonable(report)
    if isinstance(payload, dict):
        payload.setdefault("status", "completed")
        return payload
    return {"status": "completed", "payload": payload}


def resolve_single_status(payload: dict[str, Any]) -> EvaluationStatus:
    """Resolve the final status for a single evaluation payload."""
    return "parse_error" if payload.get("status") == "parse_error" else "completed"


def resolve_collection_status(payloads: list[dict[str, Any]]) -> EvaluationStatus:
    """Resolve the aggregate status for a set of related payloads."""
    success_count = sum(1 for payload in payloads if payload.get("status") != "parse_error")
    if success_count == len(payloads):
        return "completed"
    if success_count == 0:
        return "parse_error"
    return "partial_success"


def finalize_response(
    *,
    store: LocalEvaluationStore,
    evaluation_id: str,
    mode: EvaluationMode,
    status: EvaluationStatus,
    name: str | None,
    created_at: datetime,
    request_payload: dict[str, Any],
    result_payload: dict[str, Any],
    artifacts: list[dict[str, str]] | None,
    persist: bool,
) -> EvaluationResponse:
    """Persist the response when requested; otherwise return an in-memory result."""
    if persist:
        return store.save(
            evaluation_id=evaluation_id,
            mode=mode,
            status=status,
            name=name,
            request_payload=request_payload,
            result_payload=result_payload,
            created_at=created_at,
            artifacts=artifacts,
        )
    return EvaluationResponse(
        evaluation_id=evaluation_id,
        mode=mode,
        status=status,
        created_at=created_at,
        storage_dir=None,
        result=result_payload,
    )


def slugify(value: str) -> str:
    """Convert a display name into an artifact-safe slug."""
    lowered = "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")
    return lowered or "item"


def build_artifact(name: str, content: str, media_type: str) -> dict[str, str]:
    """Build a storage-ready artifact payload."""
    return {"name": name, "content": content, "media_type": media_type}
