"""LLM client wrapper for different providers."""
from __future__ import annotations

import os
from typing import Any

from openai import OpenAI

from eval_api.config import get_config


class LLMClient:
    """Unified LLM client that works with different providers."""

    def __init__(self):
        self.config = get_config()
        self._client = None

    def _get_client(self) -> OpenAI:
        """Get or create OpenAI client based on configuration."""
        if self._client is None:
            llm_config = self.config.get_llm_config()
            
            api_key = llm_config.get("api_key") or os.environ.get("OPENAI_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
            api_base = llm_config.get("api_base") or os.environ.get("OPENAI_API_BASE")
            
            if not api_key:
                raise ValueError("LLM API key not configured. Please set it in config.yaml or environment variables.")
            
            kwargs = {"api_key": api_key}
            if api_base:
                kwargs["base_url"] = api_base
            
            self._client = OpenAI(**kwargs)
        
        return self._client

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Any:
        """
        Create a chat completion.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name (defaults to config)
            temperature: Temperature (defaults to config)
            max_tokens: Max tokens (defaults to config)
            stream: Whether to stream the response
            **kwargs: Additional arguments to pass to the API
        
        Returns:
            Chat completion response
        """
        client = self._get_client()
        llm_config = self.config.get_llm_config()
        
        # Use provided values or fall back to config
        model = model or llm_config.get("model", "gpt-4")
        temperature = temperature if temperature is not None else llm_config.get("temperature", 0.7)
        max_tokens = max_tokens or llm_config.get("max_tokens", 2000)
        
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            **kwargs,
        )
        
        return response

    def get_completion_text(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """
        Get completion text directly.
        
        Args:
            messages: List of message dicts
            **kwargs: Additional arguments
        
        Returns:
            Completion text
        """
        response = self.chat_completion(messages, stream=False, **kwargs)
        return response.choices[0].message.content

    def reload_config(self) -> None:
        """Reload configuration and reset client."""
        self.config.load()
        self._client = None


class EmbeddingClient:
    """Unified embedding client that works with different providers."""

    def __init__(self):
        self.config = get_config()
        self._client = None

    def _get_client(self) -> OpenAI:
        """Get or create OpenAI client based on configuration."""
        if self._client is None:
            embedding_config = self.config.get_embedding_config()
            
            api_key = embedding_config.get("api_key") or os.environ.get("OPENAI_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
            api_base = embedding_config.get("api_base") or os.environ.get("OPENAI_API_BASE")
            
            if not api_key:
                raise ValueError("Embedding API key not configured. Please set it in config.yaml or environment variables.")
            
            kwargs = {"api_key": api_key}
            if api_base:
                kwargs["base_url"] = api_base
            
            self._client = OpenAI(**kwargs)
        
        return self._client

    def create_embedding(
        self,
        text: str | list[str],
        model: str | None = None,
        **kwargs: Any,
    ) -> Any:
        """
        Create embeddings for text.
        
        Args:
            text: Text or list of texts to embed
            model: Model name (defaults to config)
            **kwargs: Additional arguments
        
        Returns:
            Embedding response
        """
        client = self._get_client()
        embedding_config = self.config.get_embedding_config()
        
        model = model or embedding_config.get("model", "text-embedding-ada-002")
        
        if isinstance(text, str):
            text = [text]
        
        response = client.embeddings.create(
            model=model,
            input=text,
            **kwargs,
        )
        
        return response

    def get_embeddings(self, text: str | list[str], **kwargs: Any) -> list[list[float]]:
        """
        Get embedding vectors directly.
        
        Args:
            text: Text or list of texts
            **kwargs: Additional arguments
        
        Returns:
            List of embedding vectors
        """
        response = self.create_embedding(text, **kwargs)
        return [item.embedding for item in response.data]

    def reload_config(self) -> None:
        """Reload configuration and reset client."""
        self.config.load()
        self._client = None


# Global instances
_llm_client: LLMClient | None = None
_embedding_client: EmbeddingClient | None = None


def get_llm_client() -> LLMClient:
    """Get global LLM client instance."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


def get_embedding_client() -> EmbeddingClient:
    """Get global embedding client instance."""
    global _embedding_client
    if _embedding_client is None:
        _embedding_client = EmbeddingClient()
    return _embedding_client


def reload_clients() -> None:
    """Reload all clients with new configuration."""
    global _llm_client, _embedding_client
    if _llm_client:
        _llm_client.reload_config()
    if _embedding_client:
        _embedding_client.reload_config()
