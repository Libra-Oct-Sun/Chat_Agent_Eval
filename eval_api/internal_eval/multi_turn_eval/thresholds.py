"""Threshold judging services."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.config.thresholds import DEFAULT_THRESHOLDS
from eval_api.internal_eval.multi_turn_eval.domain.grading import Grade, GradeResult, ThresholdConfig
from eval_api.internal_eval.shared_eval.common import ConfigError, Result
from eval_api.internal_eval.shared_eval.thresholds import judge_with_thresholds, validate_threshold_config


def judge(
    metric_name: str,
    value: float,
    config: ThresholdConfig | None = None,
) -> GradeResult:
    """Return a grade for a metric using default thresholds plus optional overrides."""
    return judge_with_thresholds(metric_name, value, DEFAULT_THRESHOLDS, config)


def validate_config(config: ThresholdConfig) -> Result[ThresholdConfig, ConfigError]:
    """Validate that threshold boundaries are monotonically increasing."""
    return validate_threshold_config(config)

