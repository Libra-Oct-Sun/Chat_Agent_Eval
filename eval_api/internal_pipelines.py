"""Internal pipeline adapters used by the FastAPI layer."""
from __future__ import annotations

import json
from typing import Any

from eval_api.schemas import BackendConfigPayload, CSATScoresPayload, ExceptionResultPayload
from eval_api.internal_eval.multi_turn_eval.application.pipeline import run_evaluation_pipeline as _run_multi_turn_pipeline
from eval_api.internal_eval.multi_turn_eval.domain.evaluations import CSATDimensionScores, HandlingResult
from eval_api.internal_eval.multi_turn_eval.reporting.html_renderer import (
    render_batch_index_html as render_multi_turn_batch_index_html,
    render_report_html as render_multi_turn_report_html,
    summarize_report_for_index as summarize_multi_turn_index,
)
from eval_api.internal_eval.rag_eval.application.pipeline import run_evaluation_pipeline as _run_rag_pipeline
from eval_api.internal_eval.rag_eval.reporting.html_renderer import (
    render_batch_index_html as render_rag_batch_index_html,
    render_report_html as render_rag_report_html,
    summarize_report_for_index as summarize_rag_index,
)


def run_multi_turn_pipeline(
    raw_json: str,
    *,
    csat_scores: CSATScoresPayload | None = None,
    exception_results: list[ExceptionResultPayload] | None = None,
    backend_config: BackendConfigPayload | None = None,
) -> dict[str, Any]:
    return _run_multi_turn_pipeline(
        raw_json,
        csat_scores=_build_csat_scores(csat_scores),
        exception_results=_build_exception_results(exception_results),
        backend_config=_build_backend_config(backend_config),
    )


def run_rag_pipeline(
    raw_json: str,
    *,
    backend_config: BackendConfigPayload | None = None,
) -> dict[str, Any]:
    return _run_rag_pipeline(
        raw_json,
        backend_config=_build_backend_config(backend_config),
    )


def dump_case_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _build_backend_config(payload: BackendConfigPayload | None):
    from eval_api.internal_eval.shared_eval.backends import BackendConfig
    from eval_api.config import get_config
    import logging
    
    logger = logging.getLogger(__name__)
    
    if payload:
        # 如果提供了 payload，使用它
        logger.info(f"Using provided backend config payload: {payload.model_dump()}")
        return BackendConfig(**payload.model_dump())
    
    # 否则从配置系统读取
    config = get_config()
    llm_config = config.get_llm_config()
    logger.info(f"Loading backend config from system config: {llm_config}")
    
    # 如果配置中没有必要的信息，返回 None
    if not llm_config.get("api_key") or not llm_config.get("api_base"):
        logger.warning("No API key or API base in config, returning None")
        return None
    
    # 创建 BackendConfig 实例（frozen dataclass，必须在构造时传入所有参数）
    backend_config = BackendConfig(
        name=llm_config.get("provider", "deepseek"),
        api_base=llm_config.get("api_base"),
        api_key=llm_config.get("api_key"),
        llm_model=llm_config.get("model"),
        embedding_model=None,  # 可以后续添加
    )
    
    logger.info(f"Created backend config: name={backend_config.name}, api_base={backend_config.api_base}, model={backend_config.llm_model}")
    
    return backend_config


def _build_csat_scores(payload: CSATScoresPayload | None):
    if not payload:
        return None
    return CSATDimensionScores(**payload.model_dump())


def _build_exception_results(payload: list[ExceptionResultPayload] | None):
    if not payload:
        return None
    return [HandlingResult(**item.model_dump()) for item in payload]


__all__ = [
    "dump_case_json",
    "render_multi_turn_batch_index_html",
    "render_multi_turn_report_html",
    "render_rag_batch_index_html",
    "render_rag_report_html",
    "run_multi_turn_pipeline",
    "run_rag_pipeline",
    "summarize_multi_turn_index",
    "summarize_rag_index",
]
