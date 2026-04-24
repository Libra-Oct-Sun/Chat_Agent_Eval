"""Application pipeline for the RAG evaluation tool."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.backends import BackendConfig, create_backend
from eval_api.internal_eval.rag_eval.domain.common import Err, ParseError
from eval_api.internal_eval.rag_eval.domain.models import RAGEvaluation
from eval_api.internal_eval.rag_eval.evaluators import (
    evaluate_answer_correctness,
    evaluate_answer_relevance,
    evaluate_answer_similarity,
    evaluate_context_precision,
    evaluate_context_recall,
    evaluate_context_relevancy,
    evaluate_faithfulness,
)
from eval_api.internal_eval.rag_eval.infra import parse_case_json
from eval_api.internal_eval.rag_eval.reporting.generator import generate_task_report
from eval_api.internal_eval.rag_eval.reporting.models import RAGTaskReport


def run_evaluation_pipeline(raw_json: str, *, backend_config: BackendConfig | None = None) -> RAGTaskReport | ParseError:
    parsed = parse_case_json(raw_json)
    if not parsed.ok:
        assert isinstance(parsed, Err)
        return parsed.error

    try:
        backend = create_backend(backend_config or BackendConfig())
    except ValueError as error:
        return ParseError(reason=str(error))

    case = parsed.value
    evaluation = RAGEvaluation(
        task_id=case.task_id,
        question=case.question,
        answer=case.answer,
        contexts=case.contexts,
        reference_answer=case.reference_answer,
        faithfulness=evaluate_faithfulness(case.answer, case.contexts, backend),
        answer_relevance=evaluate_answer_relevance(case.question, case.answer, backend),
        context_precision=evaluate_context_precision(case.question, case.contexts, backend, case.reference_answer),
        context_recall=evaluate_context_recall(case.contexts, case.reference_answer, backend),
        context_relevancy=evaluate_context_relevancy(case.question, case.contexts, backend),
        answer_similarity=evaluate_answer_similarity(case.answer, case.reference_answer, backend),
        answer_correctness=evaluate_answer_correctness(case.answer, case.reference_answer, backend),
        backend_name=backend.name,
        api_base=getattr(backend, "api_base", None),
        llm_model=getattr(backend, "llm_model", None),
        embedding_model=getattr(backend, "embedding_model", None),
        metadata=case.metadata,
    )
    return generate_task_report(evaluation)

