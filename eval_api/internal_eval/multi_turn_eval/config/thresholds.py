"""Static threshold configuration."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.domain.grading import ThresholdConfig, ThresholdEntry

DEFAULT_THRESHOLDS: ThresholdConfig = {
    "turn_relevancy": ThresholdEntry(pass_=0.50, good=0.70, excellent=0.85),
    "turn_faithfulness": ThresholdEntry(pass_=0.80, good=0.90, excellent=0.95),
    "intent_accuracy": ThresholdEntry(pass_=0.85, good=0.90, excellent=0.95),
    "slot_filling_rate": ThresholdEntry(pass_=0.75, good=0.85, excellent=0.90),
    "knowledge_retention": ThresholdEntry(pass_=0.60, good=0.75, excellent=0.90),
    "contextual_relevancy": ThresholdEntry(pass_=0.70, good=0.80, excellent=0.90),
    "dst_accuracy": ThresholdEntry(pass_=0.80, good=0.88, excellent=0.95),
    "exception_handling_rate": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.95),
    "conversation_completeness": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.95),
    "task_completion_rate": ThresholdEntry(pass_=0.70, good=0.85, excellent=0.90),
    "csat": ThresholdEntry(pass_=3.5, good=4.0, excellent=4.5),
}

