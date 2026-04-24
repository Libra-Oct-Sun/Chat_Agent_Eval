"""Configuration management routes."""
from __future__ import annotations

from typing import Any

from eval_api.config import get_config, reload_config
from eval_api.llm_client import get_llm_client, reload_clients


def register_config_routes(app: Any, *, http_exception_cls: type) -> None:
    """Attach configuration management endpoints."""

    @app.get("/api/v1/config")
    def get_configuration() -> dict[str, Any]:
        """Get current configuration (with sensitive data masked)."""
        config = get_config()
        config_dict = config.to_dict()
        
        # Mask sensitive data
        masked_config = _mask_sensitive_data(config_dict)
        return masked_config

    @app.put("/api/v1/config")
    def update_configuration(updates: dict[str, Any]) -> dict[str, str]:
        """Update configuration."""
        config = get_config()
        config.update(updates)
        config.save()
        reload_clients()  # Reload LLM clients with new config
        return {"message": "配置已更新"}

    @app.post("/api/v1/config/reload")
    def reload_configuration() -> dict[str, str]:
        """Reload configuration from file."""
        reload_config()
        reload_clients()  # Reload LLM clients with new config
        return {"message": "配置已重新加载"}

    @app.get("/api/v1/config/llm")
    def get_llm_config() -> dict[str, Any]:
        """Get LLM configuration (with API key masked)."""
        config = get_config()
        llm_config = config.get_llm_config()
        return _mask_api_key(llm_config)

    @app.put("/api/v1/config/llm")
    def update_llm_config(updates: dict[str, Any]) -> dict[str, str]:
        """Update LLM configuration."""
        config = get_config()
        llm_config = config.get_llm_config()
        llm_config.update(updates)
        config.set("llm", llm_config)
        config.save()
        reload_clients()  # Reload LLM clients with new config
        return {"message": "LLM 配置已更新"}

    @app.get("/api/v1/config/embedding")
    def get_embedding_config() -> dict[str, Any]:
        """Get embedding configuration (with API key masked)."""
        config = get_config()
        embedding_config = config.get_embedding_config()
        return _mask_api_key(embedding_config)

    @app.put("/api/v1/config/embedding")
    def update_embedding_config(updates: dict[str, Any]) -> dict[str, str]:
        """Update embedding configuration."""
        config = get_config()
        embedding_config = config.get_embedding_config()
        embedding_config.update(updates)
        config.set("embedding", embedding_config)
        config.save()
        reload_clients()  # Reload LLM clients with new config
        return {"message": "Embedding 配置已更新"}

    @app.post("/api/v1/config/test-llm")
    def test_llm_connection() -> dict[str, Any]:
        """Test LLM connection with current configuration."""
        try:
            llm_client = get_llm_client()
            response = llm_client.get_completion_text(
                messages=[
                    {"role": "system", "content": "You are a helpful assistant"},
                    {"role": "user", "content": "Say 'Hello' in one word."},
                ]
            )
            return {
                "success": True,
                "message": "LLM 连接成功",
                "response": response,
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"LLM 连接失败: {str(e)}",
                "error": str(e),
            }


def _mask_api_key(config: dict[str, Any]) -> dict[str, Any]:
    """Mask API key in configuration."""
    masked = config.copy()
    if "api_key" in masked and masked["api_key"]:
        key = masked["api_key"]
        if len(key) > 8:
            masked["api_key"] = key[:4] + "*" * (len(key) - 8) + key[-4:]
        else:
            masked["api_key"] = "****"
    return masked


def _mask_sensitive_data(config: dict[str, Any]) -> dict[str, Any]:
    """Recursively mask sensitive data in configuration."""
    masked = {}
    for key, value in config.items():
        if isinstance(value, dict):
            masked[key] = _mask_sensitive_data(value)
        elif key in ("api_key", "password", "secret", "token"):
            if value and isinstance(value, str):
                if len(value) > 8:
                    masked[key] = value[:4] + "*" * (len(value) - 8) + value[-4:]
                else:
                    masked[key] = "****"
            else:
                masked[key] = value
        else:
            masked[key] = value
    return masked
