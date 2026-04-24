"""Shared domain primitives and error types."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar, Union

T = TypeVar("T")
E = TypeVar("E")


@dataclass(slots=True, frozen=True)
class Ok(Generic[T]):
    value: T
    ok: bool = True


@dataclass(slots=True, frozen=True)
class Err(Generic[E]):
    error: E
    ok: bool = False


Result = Union[Ok[T], Err[E]]


@dataclass(slots=True, frozen=True)
class ParseError:
    reason: str
    position: str | None = None


@dataclass(slots=True, frozen=True)
class ValidationError:
    field: str
    reason: str


@dataclass(slots=True, frozen=True)
class ConfigError:
    metric_name: str
    reason: str


__all__ = [
    "ConfigError",
    "Err",
    "Ok",
    "ParseError",
    "Result",
    "ValidationError",
]
