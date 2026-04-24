"""Task-level evaluation services."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.domain.evaluations import (
    CompletionRateResult,
    CSATDimensionScores,
    CSATResult,
    EfficiencyResult,
    TaskFailure,
    TaskStatus,
)


def evaluate_completion_rate(tasks: list[TaskStatus]) -> CompletionRateResult:
    """Evaluate task completion based on success criteria."""
    if not tasks:
        return CompletionRateResult(
            completion_rate=0.0,
            total_tasks=0,
            completed_tasks=0,
            failed_tasks=[],
            message="无有效任务",
        )

    completed_tasks = 0
    failed_tasks: list[TaskFailure] = []

    for task in tasks:
        missing_criteria = [criterion.description for criterion in task.success_criteria if not criterion.met]
        if missing_criteria:
            failed_tasks.append(TaskFailure(task_id=task.task_id, missing_criteria=missing_criteria))
        else:
            completed_tasks += 1

    total_tasks = len(tasks)
    return CompletionRateResult(
        completion_rate=completed_tasks / total_tasks,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        failed_tasks=failed_tasks,
    )


def evaluate_dialog_efficiency(min_turns: int, actual_turns: int) -> EfficiencyResult:
    """Evaluate dialog efficiency by comparing actual turns with the expected minimum."""
    if actual_turns == 0:
        return EfficiencyResult(
            efficiency=0.0,
            min_turns=min_turns,
            actual_turns=0,
            needs_optimization=True,
            message="无有效轮次",
        )

    efficiency = min(min_turns / actual_turns, 1.0)
    return EfficiencyResult(
        efficiency=efficiency,
        min_turns=min_turns,
        actual_turns=actual_turns,
        needs_optimization=efficiency < 0.5,
    )


def evaluate_csat(scores: CSATDimensionScores) -> CSATResult:
    """Clamp dimension scores into the CSAT range and compute an average score."""
    clamp_warnings: list[str] = []
    dimensions = {
        "problem_resolution": scores.problem_resolution,
        "response_speed": scores.response_speed,
        "interaction_experience": scores.interaction_experience,
        "overall_satisfaction": scores.overall_satisfaction,
    }

    clamped: dict[str, float] = {}
    for name, value in dimensions.items():
        if value < 1.0:
            clamp_warnings.append(f"{name} 评分 {value} 低于下限 1.0，已截断为 1.0")
            clamped[name] = 1.0
        elif value > 5.0:
            clamp_warnings.append(f"{name} 评分 {value} 超过上限 5.0，已截断为 5.0")
            clamped[name] = 5.0
        else:
            clamped[name] = value

    dimensions_result = CSATDimensionScores(
        problem_resolution=clamped["problem_resolution"],
        response_speed=clamped["response_speed"],
        interaction_experience=clamped["interaction_experience"],
        overall_satisfaction=clamped["overall_satisfaction"],
    )
    return CSATResult(
        dimensions=dimensions_result,
        composite_score=sum(clamped.values()) / 4.0,
        clamp_warnings=clamp_warnings,
    )

