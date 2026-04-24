"""Static threshold configuration for RAG metrics."""
from __future__ import annotations

from eval_api.internal_eval.rag_eval.domain.grading import ThresholdConfig, ThresholdEntry

DEFAULT_THRESHOLDS: ThresholdConfig = {
    "faithfulness": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.95),
    "answer_relevance": ThresholdEntry(pass_=0.65, good=0.80, excellent=0.90),
    "context_precision": ThresholdEntry(pass_=0.60, good=0.75, excellent=0.90),
    "context_recall": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.95),
    "context_relevancy": ThresholdEntry(pass_=0.65, good=0.80, excellent=0.90),
    "answer_similarity": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.95),
    "answer_correctness": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.95),
}

