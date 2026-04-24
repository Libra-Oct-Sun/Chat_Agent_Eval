"""Configuration management for the evaluation API."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


class Config:
    """Configuration manager for API keys and settings."""

    def __init__(self, config_path: Path | None = None):
        if config_path is None:
            # Default to eval_api/config.yaml
            config_path = Path(__file__).parent / "config.yaml"
        
        self.config_path = config_path
        self._config: dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load configuration from YAML file."""
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = self._get_default_config()
            self.save()

    def save(self) -> None:
        """Save configuration to YAML file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)

    def _get_default_config(self) -> dict[str, Any]:
        """Get default configuration."""
        return {
            "llm": {
                "provider": "openai",  # openai, azure, anthropic, etc.
                "api_key": os.environ.get("OPENAI_API_KEY", ""),
                "api_base": os.environ.get("OPENAI_API_BASE", ""),
                "model": "gpt-4",
                "temperature": 0.7,
                "max_tokens": 2000,
            },
            "embedding": {
                "provider": "openai",
                "api_key": os.environ.get("OPENAI_API_KEY", ""),
                "api_base": os.environ.get("OPENAI_API_BASE", ""),
                "model": "text-embedding-ada-002",
            },
            "storage": {
                "root_dir": os.environ.get("EVAL_API_STORAGE_DIR", "eval_api/storage_data/api_runs"),
            },
            "server": {
                "host": "127.0.0.1",
                "port": 8000,
                "reload": False,
            },
        }

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-separated key."""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """Set configuration value by dot-separated key."""
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    def get_llm_config(self) -> dict[str, Any]:
        """Get LLM configuration."""
        return self._config.get("llm", {})

    def get_embedding_config(self) -> dict[str, Any]:
        """Get embedding configuration."""
        return self._config.get("embedding", {})

    def get_storage_config(self) -> dict[str, Any]:
        """Get storage configuration."""
        return self._config.get("storage", {})

    def get_server_config(self) -> dict[str, Any]:
        """Get server configuration."""
        return self._config.get("server", {})

    def to_dict(self) -> dict[str, Any]:
        """Get all configuration as dictionary."""
        return self._config.copy()

    def update(self, config: dict[str, Any]) -> None:
        """Update configuration with new values."""
        self._deep_update(self._config, config)

    def _deep_update(self, target: dict, source: dict) -> None:
        """Deep update target dict with source dict."""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._deep_update(target[key], value)
            else:
                target[key] = value


# Global config instance
_config: Config | None = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config


def reload_config() -> Config:
    """Reload configuration from file."""
    global _config
    _config = Config()
    return _config
