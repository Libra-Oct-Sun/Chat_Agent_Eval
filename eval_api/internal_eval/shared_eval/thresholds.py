"""Shared threshold judging helpers."""
from __future__ import annotations

from eval_api.internal_eval.shared_eval.common import ConfigError, Err, Ok, Result
from eval_api.internal_eval.shared_eval.grading import Grade, GradeResult, ThresholdConfig


def judge_with_thresholds(
    metric_name: str,
    value: float,
    default_thresholds: ThresholdConfig,
    config: ThresholdConfig | None = None,
) -> GradeResult:
    """Return a grade using tool-specific defaults plus optional overrides."""
    merged: ThresholdConfig = {**default_thresholds}
    if config is not None:
        merged.update(config)

    thresholds = merged[metric_name]
    if value >= thresholds.excellent:
        grade = Grade.EXCELLENT
    elif value >= thresholds.good:
        grade = Grade.GOOD
    elif value >= thresholds.pass_:
        grade = Grade.PASS
    else:
        grade = Grade.FAIL
    return GradeResult(grade=grade, value=value, thresholds=thresholds)


def validate_threshold_config(config: ThresholdConfig) -> Result[ThresholdConfig, ConfigError]:
    """Validate that threshold boundaries are monotonically increasing."""
    for metric_name, entry in config.items():
        if entry.pass_ > entry.good:
            return Err(ConfigError(metric_name=metric_name, reason=f"pass_({entry.pass_}) > good({entry.good})"))
        if entry.good > entry.excellent:
            return Err(
                ConfigError(metric_name=metric_name, reason=f"good({entry.good}) > excellent({entry.excellent})")
            )
    return Ok(config)


__all__ = ["judge_with_thresholds", "validate_threshold_config"]
