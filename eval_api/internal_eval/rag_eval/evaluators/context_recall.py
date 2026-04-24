"""Context recall evaluator aligned with RAGAS-style retrieval recall."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import ContextRecallResult, StatementCheck


def evaluate_context_recall(
    contexts: list[str],
    reference_answer: str | None,
    backend: EvaluationBackend,
) -> ContextRecallResult:
    """Measure whether retrieved contexts cover the facts required by the reference answer."""
    if not reference_answer:
        return ContextRecallResult(
            score=None,
            covered_statements=0,
            total_statements=0,
            statement_checks=[],
            note="未提供 reference_answer，无法计算 Context Recall。",
        )

    key_statements = backend.extract_key_statements(reference_answer)
    if not key_statements:
        return ContextRecallResult(
            score=None,
            covered_statements=0,
            total_statements=0,
            statement_checks=[],
            note="模型未抽取到 reference_answer 的关键陈述，无法稳定计算 Context Recall。",
        )

    checks: list[StatementCheck] = []
    covered = 0
    for statement in key_statements:
        supported, evidence, reason, similarity = backend.verify_statement(statement, contexts)
        if supported:
            covered += 1
        checks.append(
            StatementCheck(
                statement=statement,
                supported=supported,
                evidence=evidence,
                reason=reason,
                similarity=similarity,
            )
        )

    total = len(key_statements)
    score = covered / total if total else 0.0
    return ContextRecallResult(
        score=round(score, 4),
        covered_statements=covered,
        total_statements=total,
        statement_checks=checks,
    )

