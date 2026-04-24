"""Coverage analysis exports."""
from .coverage import (
    CoverageResult,
    DeviationWarning,
    ScenarioCoverageEntry,
    analyze_coverage,
    check_coverage_deviations,
    classify_scenarios,
)

__all__ = [
    "CoverageResult",
    "DeviationWarning",
    "ScenarioCoverageEntry",
    "analyze_coverage",
    "check_coverage_deviations",
    "classify_scenarios",
]

