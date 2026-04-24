"""Context precision evaluator aligned with RAGAS-style retrieval precision."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import ContextCheck, ContextPrecisionResult


def evaluate_context_precision(
    question: str,
    contexts: list[str],
    backend: EvaluationBackend,
    reference_answer: str | None = None,
) -> ContextPrecisionResult:
    """Measure how many retrieved contexts are truly useful for answering the question."""
    if not contexts:
        return ContextPrecisionResult(
            score=0.0,
            average_precision=0.0,
            relevant_contexts=0,
            total_contexts=0,
            context_checks=[],
        )

    checks: list[ContextCheck] = []
    relevant_count = 0
    precision_sum = 0.0
    for index, context in enumerate(contexts, start=1):
        relevant, similarity, reason = backend.judge_context_relevance(question, context, reference_answer)
        if relevant:
            relevant_count += 1
            precision_sum += relevant_count / index
        checks.append(
            ContextCheck(
                context=context,
                relevant=relevant,
                reason=reason,
                similarity=similarity,
            )
        )

    average_precision = precision_sum / relevant_count if relevant_count else 0.0
    return ContextPrecisionResult(
        score=round(average_precision, 4),
        average_precision=round(average_precision, 4),
        relevant_contexts=relevant_count,
        total_contexts=len(contexts),
        context_checks=checks,
    )

