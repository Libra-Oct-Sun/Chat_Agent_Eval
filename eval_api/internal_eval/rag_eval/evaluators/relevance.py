"""Answer relevance metric evaluator.

`answer` 表示生成模型回复，`question` 表示原始用户问题。
Answer Relevance 只评估“生成回复是否切题回答了原问题”。
"""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import AnswerRelevanceResult, ReverseQuestionCandidate


def evaluate_answer_relevance(question: str, answer: str, backend: EvaluationBackend) -> AnswerRelevanceResult:
    """Evaluate whether the generated answer directly addresses the user question."""
    reverse_questions = backend.generate_reverse_questions(answer)
    candidates: list[ReverseQuestionCandidate] = []
    for generated_question in reverse_questions:
        candidates.append(
            ReverseQuestionCandidate(
                question=generated_question,
                similarity=backend.semantic_similarity(question, generated_question),
            )
        )

    score = 0.0
    if candidates:
        score = sum(candidate.similarity for candidate in candidates) / len(candidates)

    return AnswerRelevanceResult(score=round(score, 4), reverse_questions=candidates)

