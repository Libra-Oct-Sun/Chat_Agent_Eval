"""Shared CLI helpers for backend-related argument resolution and templates."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from eval_api.internal_eval.shared_eval.backends import BackendConfig


def add_backend_cli_arguments(
    parser: argparse.ArgumentParser,
    *,
    backend_help: str | None = None,
    backend_config_help: str | None = None,
    generate_backend_config_help: str | None = None,
    api_base_help: str | None = None,
    api_key_help: str | None = None,
    api_key_env_help: str | None = None,
    llm_model_help: str | None = None,
    embedding_model_help: str | None = None,
    timeout_help: str | None = None,
    max_retries_help: str | None = None,
    retry_delay_help: str | None = None,
) -> argparse.ArgumentParser:
    """Add shared backend-related CLI arguments to a parser."""
    parser.add_argument(
        "--backend",
        default="deepseek",
        help=backend_help or "评估后端名称，默认 deepseek；支持 deepseek / qwen / openai-compatible / 自定义 OpenAI 兼容后端",
    )
    parser.add_argument("--backend-config", help=backend_config_help or "后端配置 JSON 文件路径")
    parser.add_argument(
        "--generate-backend-config",
        help=generate_backend_config_help or "生成后端配置 JSON 模板到指定路径，然后退出",
    )
    parser.add_argument("--api-base", help=api_base_help or "后端接口地址")
    parser.add_argument("--api-key", help=api_key_help or "直接传入 API Key")
    parser.add_argument("--api-key-env", help=api_key_env_help or "保存 API Key 的环境变量名")
    parser.add_argument("--llm-model", help=llm_model_help or "LLM 模型名")
    parser.add_argument("--embedding-model", help=embedding_model_help or "保留兼容字段；默认通常不使用")
    parser.add_argument("--timeout", type=int, default=180, help=timeout_help or "模型接口超时时间，默认 180 秒")
    parser.add_argument("--max-retries", type=int, help=max_retries_help or "大模型调用失败后的最大重试次数")
    parser.add_argument("--retry-delay", type=float, help=retry_delay_help or "每次重试前等待秒数")
    return parser


def resolve_backend_config(args: Any) -> BackendConfig:
    """Resolve a backend config from CLI arguments and optional JSON config file."""
    file_config: dict[str, Any] = {}
    backend_config_path = getattr(args, "backend_config", None)
    if backend_config_path:
        file_config = load_backend_config(Path(backend_config_path))

    cli_backend = getattr(args, "backend", None)
    name = str(file_config.get("name") or cli_backend or "deepseek")
    if cli_backend and cli_backend != "deepseek":
        name = cli_backend

    timeout_value = file_config.get("timeout_seconds", file_config.get("timeout", 180))
    cli_timeout = getattr(args, "timeout", 180)
    if cli_timeout != 180:
        timeout_value = cli_timeout

    max_retries_value = file_config.get("max_retries", 2)
    cli_max_retries = getattr(args, "max_retries", None)
    if cli_max_retries is not None:
        max_retries_value = cli_max_retries

    retry_delay_value = file_config.get("retry_delay_seconds", 1.0)
    cli_retry_delay = getattr(args, "retry_delay", None)
    if cli_retry_delay is not None:
        retry_delay_value = cli_retry_delay

    return BackendConfig(
        name=name,
        api_base=getattr(args, "api_base", None) or file_config.get("api_base"),
        api_key=getattr(args, "api_key", None) or file_config.get("api_key"),
        api_key_env=getattr(args, "api_key_env", None) or file_config.get("api_key_env"),
        llm_model=getattr(args, "llm_model", None) or file_config.get("llm_model"),
        embedding_model=getattr(args, "embedding_model", None) or file_config.get("embedding_model"),
        timeout_seconds=int(timeout_value),
        max_retries=int(max_retries_value),
        retry_delay_seconds=float(retry_delay_value),
    )


def load_backend_config(path: Path) -> dict[str, Any]:
    """Load a backend JSON config file."""
    if not path.exists():
        raise ValueError(f"配置文件不存在: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"配置文件不是合法 JSON: line {error.lineno} column {error.colno}") from error

    if not isinstance(data, dict):
        raise ValueError("后端配置文件顶层必须是 JSON 对象")
    return data


def generate_backend_config_template(path: Path, backend_config: BackendConfig) -> Path:
    """Generate a backend template JSON file."""
    if path.exists():
        raise ValueError(f"目标文件已存在: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = _build_backend_template_payload(backend_config)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def extract_backend_info(payload: dict[str, Any]) -> dict[str, Any]:
    """Extract backend metadata from a report payload."""
    return {
        "backend_name": payload.get("backend_name"),
        "llm_model": payload.get("llm_model"),
        "embedding_model": payload.get("embedding_model"),
        "api_base": payload.get("api_base"),
    }


def backend_info_from_config(config: BackendConfig) -> dict[str, Any]:
    """Build backend metadata from a resolved config."""
    return {
        "backend_name": config.name,
        "llm_model": config.llm_model,
        "embedding_model": config.embedding_model,
        "api_base": config.api_base,
    }


def _build_backend_template_payload(backend_config: BackendConfig) -> dict[str, Any]:
    defaults = {
        "deepseek": {
            "name": "deepseek",
            "api_base": backend_config.api_base or "https://api.deepseek.com",
            "api_key_env": backend_config.api_key_env or "DEEPSEEK_API_KEY",
            "llm_model": backend_config.llm_model or "deepseek-chat",
        },
        "qwen": {
            "name": "qwen",
            "api_base": backend_config.api_base or "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "api_key_env": backend_config.api_key_env or "DASHSCOPE_API_KEY",
            "llm_model": backend_config.llm_model or "qwen-plus",
        },
        "openai-compatible": {
            "name": "openai-compatible",
            "api_base": backend_config.api_base or "https://your-openai-compatible-endpoint/v1",
            "api_key_env": backend_config.api_key_env or "OPENAI_API_KEY",
            "llm_model": backend_config.llm_model or "your-model-name",
        },
    }
    payload = defaults.get(
        backend_config.name,
        {
            "name": backend_config.name,
            "api_base": backend_config.api_base or "https://your-openai-compatible-endpoint/v1",
            "api_key_env": backend_config.api_key_env or "OPENAI_API_KEY",
            "llm_model": backend_config.llm_model or "your-model-name",
        },
    )
    payload.update(
        {
            "embedding_model": backend_config.embedding_model,
            "timeout_seconds": backend_config.timeout_seconds,
            "max_retries": backend_config.max_retries,
            "retry_delay_seconds": backend_config.retry_delay_seconds,
        }
    )
    return payload


__all__ = [
    "add_backend_cli_arguments",
    "backend_info_from_config",
    "extract_backend_info",
    "generate_backend_config_template",
    "load_backend_config",
    "resolve_backend_config",
]

