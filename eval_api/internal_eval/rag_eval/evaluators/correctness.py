"""Answer correctness metric evaluator.

`reference_answer` 表示人工标注的标准答案。
Answer Correctness 评估“生成模型回复与人工标准答案的一致性和完整性”，
不直接依赖 `contexts`。
"""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import AnswerCorrectnessResult, StatementCheck


def evaluate_answer_correctness(
    answer: str,
    reference_answer: str | None,
    backend: EvaluationBackend,
) -> AnswerCorrectnessResult:
    """Evaluate correctness against the human-annotated reference answer."""
    if not reference_answer:
        return AnswerCorrectnessResult(
            score=None,
            semantic_similarity=None,
            statement_coverage=None,
            true_positives=0,
            false_positives=0,
            false_negatives=0,
            key_statement_checks=[],
            note="未提供 reference_answer，无法计算 Answer Correctness。",
        )

    key_statements = backend.extract_key_statements(reference_answer)
    if not key_statements:
        return AnswerCorrectnessResult(
            score=None,
            semantic_similarity=None,
            statement_coverage=None,
            true_positives=0,
            false_positives=0,
            false_negatives=0,
            key_statement_checks=[],
            note="模型未抽取到 reference_answer 的关键陈述，无法稳定计算 Answer Correctness。",
        )

    checks: list[StatementCheck] = []
    tp = 0
    fn = 0
    for statement in key_statements:
        present, similarity, matched_text = backend.statement_present(statement, answer)
        if present:
            tp += 1
        else:
            fn += 1
        checks.append(
            StatementCheck(
                statement=statement,
                supported=present,
                evidence=matched_text,
                reason="答案覆盖了该关键陈述" if present else "答案未覆盖该关键陈述",
                similarity=similarity,
            )
        )

    answer_statements = backend.decompose_statements(answer)
    fp = 0
    for statement in answer_statements:
        matched_any = any(backend.semantic_similarity(statement, key_statement) >= 0.55 for key_statement in key_statements)
        if not matched_any:
            fp += 1

    semantic_similarity = backend.semantic_similarity(answer, reference_answer)
    denominator = tp + fn
    statement_coverage = 1.0 if denominator == 0 else tp / denominator
    score = (semantic_similarity * 0.5) + (statement_coverage * 0.5)

    return AnswerCorrectnessResult(
        score=round(score, 4),
        semantic_similarity=round(semantic_similarity, 4),
        statement_coverage=round(statement_coverage, 4),
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        key_statement_checks=checks,
    )

