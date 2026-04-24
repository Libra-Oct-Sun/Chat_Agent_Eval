"""Coverage analysis services."""
from __future__ import annotations

from dataclasses import dataclass

from eval_api.internal_eval.multi_turn_eval.config.coverage import (
    DEVIATION_THRESHOLD_PERCENTAGE_POINTS,
    RECOMMENDED_SCENARIO_DISTRIBUTION,
)
from eval_api.internal_eval.multi_turn_eval.domain.test_cases import ScenarioCategory, ScenarioCoverage, TestCase


@dataclass(slots=True, frozen=True)
class ScenarioCoverageEntry:
    category: ScenarioCategory
    count: int
    actual_percentage: float
    recommended_percentage: float


@dataclass(slots=True)
class CoverageResult:
    total_cases: int
    entries: list[ScenarioCoverageEntry]


@dataclass(slots=True, frozen=True)
class DeviationWarning:
    category: ScenarioCategory
    actual_percentage: float
    recommended_percentage: float
    deviation: float


def classify_scenarios(test_cases: list[TestCase]) -> ScenarioCoverage:
    """Count test cases by scenario category."""
    counts: ScenarioCoverage = {category: 0 for category in ScenarioCategory}
    for test_case in test_cases:
        counts[test_case.scenario_category] += 1
    return counts


def analyze_coverage(test_cases: list[TestCase]) -> CoverageResult:
    """Compute actual coverage percentages for each scenario category."""
    total_cases = len(test_cases)
    counts = classify_scenarios(test_cases)
    entries: list[ScenarioCoverageEntry] = []

    for category in ScenarioCategory:
        count = counts[category]
        actual_percentage = (count / total_cases * 100.0) if total_cases else 0.0
        entries.append(
            ScenarioCoverageEntry(
                category=category,
                count=count,
                actual_percentage=actual_percentage,
                recommended_percentage=RECOMMENDED_SCENARIO_DISTRIBUTION[category],
            )
        )

    return CoverageResult(total_cases=total_cases, entries=entries)


def check_coverage_deviations(coverage: CoverageResult) -> list[DeviationWarning]:
    """Return warnings for scenario percentages that diverge from recommendations."""
    warnings: list[DeviationWarning] = []
    for entry in coverage.entries:
        deviation = abs(entry.actual_percentage - entry.recommended_percentage)
        if deviation > DEVIATION_THRESHOLD_PERCENTAGE_POINTS:
            warnings.append(
                DeviationWarning(
                    category=entry.category,
                    actual_percentage=entry.actual_percentage,
                    recommended_percentage=entry.recommended_percentage,
                    deviation=deviation,
                )
            )
    return warnings

