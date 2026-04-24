"""Report generation services for RAG evaluation."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.domain.grading import Grade, GradeResult, ThresholdConfig
from eval_api.internal_eval.rag_eval.domain.models import RAGEvaluation
from eval_api.internal_eval.rag_eval.reporting.models import BatchOverview, BatchReport, Issue, RAGMetricReport, RAGTaskReport, TaskSummary
from eval_api.internal_eval.rag_eval.thresholds import judge

_METRIC_VALUES: list[tuple[str, str]] = [
    ("faithfulness", "score"),
    ("answer_relevance", "score"),
    ("context_precision", "score"),
    ("context_recall", "score"),
    ("context_relevancy", "score"),
    ("answer_similarity", "score"),
    ("answer_correctness", "score"),
]


def generate_task_report(evaluation: RAGEvaluation, config: ThresholdConfig | None = None) -> RAGTaskReport:
    metrics = RAGMetricReport(
        faithfulness=evaluation.faithfulness,
        answer_relevance=evaluation.answer_relevance,
        context_precision=evaluation.context_precision,
        context_recall=evaluation.context_recall,
        context_relevancy=evaluation.context_relevancy,
        answer_similarity=evaluation.answer_similarity,
        answer_correctness=evaluation.answer_correctness,
    )
    grades = _collect_grades(evaluation, config)
    issues = _build_issues(evaluation, grades)
    recommendations = _build_recommendations(evaluation, grades)
    return RAGTaskReport(
        task_id=evaluation.task_id,
        question=evaluation.question,
        answer=evaluation.answer,
        contexts=evaluation.contexts,
        reference_answer=evaluation.reference_answer,
        backend_name=evaluation.backend_name,
        api_base=evaluation.api_base,
        llm_model=evaluation.llm_model,
        embedding_model=evaluation.embedding_model,
        metrics=metrics,
        grades=grades,
        issues=issues,
        recommendations=recommendations,
        metadata=evaluation.metadata,
    )


def generate_batch_report(reports: list[RAGTaskReport], config: ThresholdConfig | None = None) -> BatchReport:
    metric_sums: dict[str, float] = {}
    metric_counts: dict[str, int] = {}

    for report in reports:
        for metric_name, value in _iter_metric_values(report):
            metric_sums[metric_name] = metric_sums.get(metric_name, 0.0) + value
            metric_counts[metric_name] = metric_counts.get(metric_name, 0) + 1

    average_metrics = {
        metric_name: metric_sums[metric_name] / metric_counts[metric_name]
        for metric_name in metric_sums
        if metric_counts[metric_name] > 0
    }
    overall_grades = {metric_name: judge(metric_name, value, config) for metric_name, value in average_metrics.items()}

    task_comparison: list[TaskSummary] = []
    priority_optimizations: list[str] = []
    for report in reports:
        key_metrics = {metric_name: value for metric_name, value in _iter_metric_values(report)}
        task_grades = {metric_name: grade.grade for metric_name, grade in report.grades.items()}
        needs_attention = any(grade == Grade.FAIL for grade in task_grades.values())
        if needs_attention:
            priority_optimizations.append(report.task_id)
        task_comparison.append(
            TaskSummary(
                task_id=report.task_id,
                key_metrics=key_metrics,
                grades=task_grades,
                needs_attention=needs_attention,
            )
        )

    overview = BatchOverview(
        total_tasks=len(reports),
        average_metrics=average_metrics,
        overall_grades=overall_grades,
    )
    return BatchReport(
        overview=overview,
        task_comparison=task_comparison,
        priority_optimizations=priority_optimizations,
    )


def _collect_grades(evaluation: RAGEvaluation, config: ThresholdConfig | None) -> dict[str, GradeResult]:
    grades: dict[str, GradeResult] = {}
    metric_map = {
        "faithfulness": evaluation.faithfulness.score,
        "answer_relevance": evaluation.answer_relevance.score,
        "context_precision": evaluation.context_precision.score,
        "context_relevancy": evaluation.context_relevancy.score,
    }
    if evaluation.context_recall.score is not None:
        metric_map["context_recall"] = evaluation.context_recall.score
    if evaluation.answer_similarity.score is not None:
        metric_map["answer_similarity"] = evaluation.answer_similarity.score
    if evaluation.answer_correctness.score is not None:
        metric_map["answer_correctness"] = evaluation.answer_correctness.score

    for metric_name, value in metric_map.items():
        grades[metric_name] = judge(metric_name, value, config)
    return grades


def _build_issues(evaluation: RAGEvaluation, grades: dict[str, GradeResult]) -> list[Issue]:
    issues: list[Issue] = []
    faithfulness = evaluation.faithfulness
    if faithfulness.unsupported_statements > 0:
        issues.append(
            Issue(
                severity="critical" if faithfulness.score < 0.7 else "warning",
                category="faithfulness",
                description=f"发现 {faithfulness.unsupported_statements} 条缺乏上下文支持的陈述，存在幻觉风险",
            )
        )

    context_precision = evaluation.context_precision
    if context_precision.total_contexts > 0 and context_precision.relevant_contexts < context_precision.total_contexts:
        issues.append(
            Issue(
                severity="warning" if context_precision.score >= 0.7 else "critical",
                category="context_precision",
                description=(
                    f"检索到的上下文中仅有 {context_precision.relevant_contexts}/{context_precision.total_contexts} 段被判定为有效"
                ),
            )
        )

    context_recall = evaluation.context_recall
    if context_recall.score is None:
        issues.append(Issue(severity="info", category="context_recall", description="未提供标准答案，Context Recall 未评估"))
    elif context_recall.covered_statements < context_recall.total_statements:
        issues.append(
            Issue(
                severity="warning" if context_recall.score >= 0.7 else "critical",
                category="context_recall",
                description=(
                    f"检索上下文仅覆盖 {context_recall.covered_statements}/{context_recall.total_statements} 条标准答案关键陈述"
                ),
            )
        )

    context_relevancy = evaluation.context_relevancy
    if context_relevancy.total_contexts > 0 and context_relevancy.relevant_contexts < context_relevancy.total_contexts:
        issues.append(
            Issue(
                severity="warning" if context_relevancy.score >= 0.7 else "critical",
                category="context_relevancy",
                description=(
                    f"检索上下文与问题的相关段仅有 {context_relevancy.relevant_contexts}/{context_relevancy.total_contexts} 段"
                ),
            )
        )

    for metric_name, grade_result in grades.items():
        if grade_result.grade == Grade.FAIL:
            issues.append(Issue(severity="critical", category=metric_name, description=f"指标 {metric_name} 不及格"))
        elif grade_result.grade == Grade.PASS:
            issues.append(Issue(severity="warning", category=metric_name, description=f"指标 {metric_name} 仅及格"))

    correctness = evaluation.answer_correctness
    answer_similarity = evaluation.answer_similarity
    if answer_similarity.score is None:
        issues.append(Issue(severity="info", category="answer_similarity", description="未提供标准答案，Answer Similarity 未评估"))
    if correctness.score is None:
        issues.append(Issue(severity="info", category="answer_correctness", description="未提供标准答案，Correctness 未评估"))
    elif correctness.false_negatives > 0:
        issues.append(
            Issue(
                severity="warning",
                category="answer_correctness",
                description=f"答案遗漏了 {correctness.false_negatives} 条标准答案关键陈述",
            )
        )
    return issues


def _build_recommendations(evaluation: RAGEvaluation, grades: dict[str, GradeResult]) -> list[str]:
    recommendations: list[str] = []
    if evaluation.faithfulness.unsupported_statements > 0:
        recommendations.append("优先排查检索上下文覆盖范围，减少答案中缺乏证据支持的陈述。")
    if grades.get("answer_relevance") and grades["answer_relevance"].grade in {Grade.FAIL, Grade.PASS}:
        recommendations.append("优化提示词或生成策略，确保答案直接回应用户问题。")
    if grades.get("context_precision") and grades["context_precision"].grade in {Grade.FAIL, Grade.PASS}:
        recommendations.append("清理检索噪声，优先返回真正有助于回答问题的上下文片段。")
    if grades.get("context_relevancy") and grades["context_relevancy"].grade in {Grade.FAIL, Grade.PASS}:
        recommendations.append("优化召回查询或重排策略，提升检索结果与问题的直接相关性。")
    if grades.get("context_recall") and grades["context_recall"].grade in {Grade.FAIL, Grade.PASS}:
        recommendations.append("补强召回覆盖面，确保标准答案所需证据能够被检索到。")
    correctness = evaluation.answer_correctness
    if grades.get("answer_similarity") and grades["answer_similarity"].grade in {Grade.FAIL, Grade.PASS}:
        recommendations.append("收紧生成表达与标准答案的语义偏差，减少措辞漂移。")
    if correctness.score is None:
        recommendations.append("补充 reference_answer，可启用 Answer Correctness 评估。")
    elif correctness.false_negatives > 0:
        recommendations.append("对照标准答案补齐遗漏事实，提升答案完整性。")
    return recommendations


def _iter_metric_values(report: RAGTaskReport) -> list[tuple[str, float]]:
    values = [
        ("faithfulness", report.metrics.faithfulness.score),
        ("answer_relevance", report.metrics.answer_relevance.score),
        ("context_precision", report.metrics.context_precision.score),
        ("context_relevancy", report.metrics.context_relevancy.score),
    ]
    if report.metrics.context_recall.score is not None:
        values.append(("context_recall", report.metrics.context_recall.score))
    if report.metrics.answer_similarity.score is not None:
        values.append(("answer_similarity", report.metrics.answer_similarity.score))
    if report.metrics.answer_correctness.score is not None:
        values.append(("answer_correctness", report.metrics.answer_correctness.score))
    return values

