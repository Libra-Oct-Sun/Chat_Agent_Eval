"""Answer similarity evaluator aligned with RAGAS-style semantic answer similarity."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import AnswerSimilarityResult


def evaluate_answer_similarity(
    answer: str,
    reference_answer: str | None,
    backend: EvaluationBackend,
) -> AnswerSimilarityResult:
    """Measure semantic similarity between the generated answer and the reference answer."""
    if not reference_answer:
        return AnswerSimilarityResult(score=None, note="未提供 reference_answer，无法计算 Answer Similarity。")

    score = backend.semantic_similarity(answer, reference_answer)
    return AnswerSimilarityResult(score=round(score, 4), note=None)

