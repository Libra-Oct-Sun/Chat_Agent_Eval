"""Shared grading models used by both evaluation tools."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Grade(str, Enum):
    EXCELLENT = "excellent"
    GOOD = "good"
    PASS = "pass"
    FAIL = "fail"


@dataclass(slots=True, frozen=True)
class ThresholdEntry:
    pass_: float
    good: float
    excellent: float


ThresholdConfig = dict[str, ThresholdEntry]


@dataclass(slots=True, frozen=True)
class GradeResult:
    grade: Grade
    value: float
    thresholds: ThresholdEntry


__all__ = ["Grade", "GradeResult", "ThresholdConfig", "ThresholdEntry"]
