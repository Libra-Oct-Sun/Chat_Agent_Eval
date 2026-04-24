"""Route registration entrypoint for the FastAPI surface.

This module now acts as a small composition layer that groups routes by concern:

- evaluation submission
- async task lifecycle
- system / storage operations
- configuration management
"""
from __future__ import annotations

from typing import Any

from eval_api.api.config_routes import register_config_routes
from eval_api.api.evaluation_routes import register_evaluation_routes
from eval_api.api.system_routes import register_system_routes
from eval_api.api.task_routes import register_task_routes
from eval_api.storage import LocalEvaluationStore
from eval_api.tasks import AsyncEvaluationTaskManager


def register_routes(
    app: Any,
    *,
    store: LocalEvaluationStore,
    task_manager: AsyncEvaluationTaskManager,
    http_exception_cls: type,
    file_response_cls: type,
) -> None:
    """Attach all HTTP endpoints to a FastAPI application instance."""
    register_system_routes(
        app,
        store=store,
        http_exception_cls=http_exception_cls,
        file_response_cls=file_response_cls,
    )
    register_evaluation_routes(app, store=store)
    register_task_routes(
        app,
        store=store,
        task_manager=task_manager,
        http_exception_cls=http_exception_cls,
    )
    register_config_routes(app, http_exception_cls=http_exception_cls)
