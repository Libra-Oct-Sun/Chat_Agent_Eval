"""Application factory for the FastAPI evaluation backend.

`create_app()` 仅负责装配依赖与创建应用实例，具体的 HTTP 路由定义
集中在 `eval_api.api.routes` 中，便于阅读和后续扩展。
"""
from __future__ import annotations

from importlib import import_module
from typing import Any

from eval_api.api.routes import register_routes
from eval_api.storage import LocalEvaluationStore
from eval_api.tasks import AsyncEvaluationTaskManager


def create_app(store: LocalEvaluationStore | None = None, task_manager: AsyncEvaluationTaskManager | None = None) -> Any:
    """Create and configure the FastAPI application instance."""
    fastapi_module = import_module("fastapi")
    fastapi_cls = fastapi_module.FastAPI
    http_exception_cls = fastapi_module.HTTPException
    responses_module = import_module("fastapi.responses")
    file_response_cls = responses_module.FileResponse

    store = store or LocalEvaluationStore()
    task_manager = task_manager or AsyncEvaluationTaskManager(store)
    app = fastapi_cls(
        title="Evaluation Backend API",
        version="0.1.0",
        description="提供多轮评测、RAG 评测以及多轮+RAG 组合评测的本地 FastAPI 后端。",
    )

    register_routes(
        app,
        store=store,
        task_manager=task_manager,
        http_exception_cls=http_exception_cls,
        file_response_cls=file_response_cls,
    )

    return app


app = create_app()
