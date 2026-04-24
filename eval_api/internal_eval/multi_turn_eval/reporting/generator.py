"""Report-generation services."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.domain.evaluations import TaskEvaluation
from eval_api.internal_eval.multi_turn_eval.domain.grading import Grade, GradeResult, ThresholdConfig
from eval_api.internal_eval.multi_turn_eval.reporting.models import (
    DialogLevelReport,
    Issue,
    SystemOverview,
    SystemReport,
    TaskLevelReport,
    TaskReport,
    TaskSummary,
    TurnLevelReport,
)
from eval_api.internal_eval.multi_turn_eval.thresholds import judge

_METRIC_EXTRACTORS: list[tuple[str, str, str]] = [
    ("turn_relevancy", "turn_relevancy", "score"),
    ("turn_faithfulness", "turn_faithfulness", "score"),
    ("intent_accuracy", "intent_accuracy", "accuracy"),
    ("slot_filling_rate", "slot_filling", "fill_rate"),
    ("knowledge_retention", "knowledge_retention", "score"),
    ("contextual_relevancy", "contextual_relevancy", "score"),
    ("dst_accuracy", "dst", "accuracy"),
    ("exception_handling_rate", "exception_handling", "coverage_rate"),
    ("conversation_completeness", "conversation_completeness", "score"),
    ("task_completion_rate", "completion_rate", "completion_rate"),
    ("csat", "csat", "composite_score"),
]


def generate_task_report(
    evaluation: TaskEvaluation,
    config: ThresholdConfig | None = None,
) -> TaskReport:
    """Generate a typed single-task report."""
    turn_level = TurnLevelReport(
        intent_accuracy=evaluation.intent_accuracy,
        slot_filling=evaluation.slot_filling,
        reply_quality=evaluation.reply_quality,
        turn_relevancy=evaluation.turn_relevancy,
        turn_faithfulness=evaluation.turn_faithfulness,
    )
    dialog_level = DialogLevelReport(
        dst=evaluation.dst,
        knowledge_retention=evaluation.knowledge_retention,
        contextual_relevancy=evaluation.contextual_relevancy,
        exception_handling=evaluation.exception_handling,
        flow_correctness=evaluation.flow_correctness,
    )
    task_level = TaskLevelReport(
        conversation_completeness=evaluation.conversation_completeness,
        completion_rate=evaluation.completion_rate,
        efficiency=evaluation.efficiency,
        csat=evaluation.csat,
    )

    grades = _collect_grades(evaluation, config)
    issues = _build_issues(grades)
    recommendations = [
        _build_recommendation(issue.category)
        for issue in issues
        if issue.severity == "critical"
    ]

    return TaskReport(
        task_id=evaluation.task_id,
        turn_level=turn_level,
        dialog_level=dialog_level,
        task_level=task_level,
        backend_name=evaluation.backend_name,
        api_base=evaluation.api_base,
        llm_model=evaluation.llm_model,
        embedding_model=evaluation.embedding_model,
        grades=grades,
        issues=issues,
        recommendations=recommendations,
    )


def generate_system_report(
    evaluations: list[TaskEvaluation],
    config: ThresholdConfig | None = None,
) -> SystemReport:
    """Generate a system-level report across multiple task evaluations."""
    metric_sums: dict[str, float] = {}
    metric_counts: dict[str, int] = {}

    for evaluation in evaluations:
        for metric_name, attr_name, value_attr in _METRIC_EXTRACTORS:
            result = getattr(evaluation, attr_name, None)
            if result is None:
                continue
            metric_sums[metric_name] = metric_sums.get(metric_name, 0.0) + getattr(result, value_attr)
            metric_counts[metric_name] = metric_counts.get(metric_name, 0) + 1

    average_metrics = {
        metric_name: metric_sums[metric_name] / metric_counts[metric_name]
        for metric_name in metric_sums
    }
    overall_grades = {
        metric_name: judge(metric_name, value, config)
        for metric_name, value in average_metrics.items()
    }

    task_comparison: list[TaskSummary] = []
    priority_optimizations: list[str] = []
    for evaluation in evaluations:
        key_metrics: dict[str, float] = {}
        grades: dict[str, Grade] = {}
        for metric_name, attr_name, value_attr in _METRIC_EXTRACTORS:
            result = getattr(evaluation, attr_name, None)
            if result is None:
                continue
            value = getattr(result, value_attr)
            key_metrics[metric_name] = value
            grades[metric_name] = judge(metric_name, value, config).grade

        needs_attention = any(grade == Grade.FAIL for grade in grades.values())
        if needs_attention:
            priority_optimizations.append(evaluation.task_id)

        task_comparison.append(
            TaskSummary(
                task_id=evaluation.task_id,
                key_metrics=key_metrics,
                grades=grades,
                needs_attention=needs_attention,
            )
        )

    overview = SystemOverview(
        total_tasks=len(evaluations),
        average_metrics=average_metrics,
        overall_grades=overall_grades,
    )
    return SystemReport(
        overview=overview,
        task_comparison=task_comparison,
        priority_optimizations=priority_optimizations,
    )


def _collect_grades(
    evaluation: TaskEvaluation,
    config: ThresholdConfig | None,
) -> dict[str, GradeResult]:
    grades: dict[str, GradeResult] = {}
    for metric_name, attr_name, value_attr in _METRIC_EXTRACTORS:
        result = getattr(evaluation, attr_name, None)
        if result is None:
            continue
        grades[metric_name] = judge(metric_name, getattr(result, value_attr), config)
    return grades


def _build_issues(grades: dict[str, GradeResult]) -> list[Issue]:
    issues: list[Issue] = []
    for metric_name, grade_result in grades.items():
        if grade_result.grade == Grade.FAIL:
            issues.append(Issue(severity="critical", category=metric_name, description=f"指标 {metric_name} 不及格"))
        elif grade_result.grade == Grade.PASS:
            issues.append(Issue(severity="warning", category=metric_name, description=f"指标 {metric_name} 仅及格"))
    return issues


def _build_recommendation(metric_name: str) -> str:
    recommendations = {
        "turn_relevancy": "建议优化轮次级提示词和追问策略，减少偏题回复。",
        "turn_faithfulness": "建议给回复增加更严格的依据约束，避免脱离参考信息作答。",
        "knowledge_retention": "建议增强会话记忆或状态管理，避免遗忘已收集的关键信息。",
        "contextual_relevancy": "建议优化检索召回条件，提升上下文与当前问题的匹配度。",
        "conversation_completeness": "建议围绕 expected_outcome 补强收尾与确认逻辑，确保目标闭环。",
    }
    return recommendations.get(metric_name, f"建议优化 {metric_name}，当前不及格")

