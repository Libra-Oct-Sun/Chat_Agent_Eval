"""Shared schema aliases and common payload fragments.

This module contains the low-level building blocks reused by request, response,
and task schemas to avoid circular imports and reduce duplication.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


EvaluationMode = Literal["multi_turn", "rag", "combined"]
EvaluationStatus = Literal["completed", "parse_error", "partial_success"]
AsyncTaskStatus = Literal["pending", "running", "completed", "failed", "cancelled"]
TaskRequestKind = Literal["single", "batch"]
BatchProgressStatus = Literal["pending", "running", "completed", "failed", "cancelled"]


class BackendConfigPayload(BaseModel):
    """Serializable backend configuration accepted by API callers."""

    name: str = "deepseek"
    api_base: str | None = None
    api_key: str | None = None
    api_key_env: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None
    timeout_seconds: int = 180
    max_retries: int = 2
    retry_delay_seconds: float = 1.0


class CSATScoresPayload(BaseModel):
    """External CSAT scores that can be attached to multi-turn evaluation."""

    problem_resolution: float
    response_speed: float
    interaction_experience: float
    overall_satisfaction: float


class ExceptionResultPayload(BaseModel):
    """Outcome of a manually supplied exception-handling scenario."""

    scenario_id: str
    handled: bool
    failure_reason: str | None = None
