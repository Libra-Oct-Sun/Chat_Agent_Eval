"""Static coverage recommendations."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.domain.test_cases import ScenarioCategory

RECOMMENDED_SCENARIO_DISTRIBUTION: dict[ScenarioCategory, float] = {
    ScenarioCategory.STANDARD_FLOW: 40.0,
    ScenarioCategory.MISSING_INFO: 20.0,
    ScenarioCategory.ABNORMAL_INPUT: 15.0,
    ScenarioCategory.INTENT_SWITCH: 10.0,
    ScenarioCategory.MID_CANCEL: 10.0,
    ScenarioCategory.BOUNDARY: 5.0,
}

DEVIATION_THRESHOLD_PERCENTAGE_POINTS = 10.0

