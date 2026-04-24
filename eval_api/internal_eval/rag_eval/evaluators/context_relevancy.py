"""Context relevancy evaluator aligned with RAGAS-style retrieval relevancy."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import ContextCheck, ContextRelevancyResult


def evaluate_context_relevancy(
    question: str,
    contexts: list[str],
    backend: EvaluationBackend,
) -> ContextRelevancyResult:
    """Measure how relevant retrieved contexts are to the user question overall."""
    if not contexts:
        return ContextRelevancyResult(
            score=0.0,
            relevant_contexts=0,
            total_contexts=0,
            context_checks=[],
        )

    checks: list[ContextCheck] = []
    relevant_count = 0
    for context in contexts:
        relevant, similarity, reason = backend.judge_context_relevance(question, context)
        if relevant:
            relevant_count += 1
        checks.append(
            ContextCheck(
                context=context,
                relevant=relevant,
                reason=reason,
                similarity=similarity,
            )
        )

    score = relevant_count / len(contexts)
    return ContextRelevancyResult(
        score=round(score, 4),
        relevant_contexts=relevant_count,
        total_contexts=len(contexts),
        context_checks=checks,
    )

