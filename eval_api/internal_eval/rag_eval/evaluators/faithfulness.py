"""Faithfulness metric evaluator.

`contexts` 表示检索系统返回的文档片段，`answer` 表示生成模型给出的最终回复。
Faithfulness 只评估“生成回复里的陈述，是否能被检索文档支持”。
"""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import EvaluationBackend
from eval_api.internal_eval.rag_eval.domain.models import FaithfulnessResult, StatementCheck


def evaluate_faithfulness(answer: str, contexts: list[str], backend: EvaluationBackend) -> FaithfulnessResult:
    """Evaluate whether the generated answer is grounded in retrieved contexts."""
    statements = backend.decompose_statements(answer)
    if not statements:
        return FaithfulnessResult(
            score=0.0,
            total_statements=0,
            supported_statements=0,
            unsupported_statements=0,
            statement_checks=[],
        )

    checks: list[StatementCheck] = []
    supported_count = 0
    for statement in statements:
        supported, evidence, reason, similarity = backend.verify_statement(statement, contexts)
        if supported:
            supported_count += 1
        checks.append(
            StatementCheck(
                statement=statement,
                supported=supported,
                evidence=evidence,
                reason=reason,
                similarity=similarity,
            )
        )

    total = len(checks)
    score = supported_count / total if total else 0.0
    return FaithfulnessResult(
        score=round(score, 4),
        total_statements=total,
        supported_statements=supported_count,
        unsupported_statements=total - supported_count,
        statement_checks=checks,
    )

