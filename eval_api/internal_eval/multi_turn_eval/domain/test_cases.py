"""Domain models that describe test cases and dialog traces."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TypeAlias


class ScenarioCategory(str, Enum):
    STANDARD_FLOW = "standard_flow"
    MISSING_INFO = "missing_info"
    ABNORMAL_INPUT = "abnormal_input"
    INTENT_SWITCH = "intent_switch"
    MID_CANCEL = "mid_cancel"
    BOUNDARY = "boundary"


class ExceptionType(str, Enum):
    INVALID_VALUE = "invalid_value"
    MISSING_INFO = "missing_info"
    INTENT_SWITCH = "intent_switch"
    MID_CANCEL = "mid_cancel"
    EMOTION_ABNORMAL = "emotion_abnormal"


class TurnRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


SlotValue: TypeAlias = str | int | float | bool
SlotMap: TypeAlias = dict[str, SlotValue]
ScenarioCoverage: TypeAlias = dict[ScenarioCategory, int]


@dataclass(slots=True)
class ToolCall:
    name: str
    description: str | None = None
    input_parameters: dict[str, SlotValue] | None = None
    output: str | None = None


@dataclass(slots=True)
class ConversationTurn:
    role: TurnRole | str
    content: str
    turn_id: int | None = None
    retrieval_context: list[str] = field(default_factory=list)
    reference_content: str | None = None
    tools_called: list[ToolCall] = field(default_factory=list)
    additional_metadata: dict[str, SlotValue] = field(default_factory=dict)


@dataclass(slots=True)
class DialogTurn:
    turn_id: int
    user_input: str
    expected_intent: str
    expected_slots: SlotMap
    system_reply: str | None = None
    recognized_intent: str | None = None
    actual_slots: SlotMap | None = None
    response_latency_ms: float | None = None
    reference_content: str | None = None
    actual_flow_step: str | None = None


@dataclass(slots=True)
class ExceptionScenario:
    scenario_id: str
    type: ExceptionType | str
    description: str
    expected_handling: str


@dataclass(slots=True)
class SuccessCriterion:
    criterion_id: str
    description: str
    met: bool


@dataclass(slots=True)
class FlowStep:
    step_id: str
    step_name: str
    required: bool


@dataclass(slots=True)
class Checkpoint:
    checkpoint_id: str
    turn_id: int
    expected_state: SlotMap


@dataclass(slots=True)
class TestCase:
    task_id: str
    scenario_category: ScenarioCategory
    dialog_flow: list[DialogTurn]
    scenario: str | None = None
    expected_outcome: str | None = None
    user_description: str | None = None
    turns: list[ConversationTurn] = field(default_factory=list)
    exception_cases: list[ExceptionScenario] = field(default_factory=list)
    success_criteria: list[SuccessCriterion] = field(default_factory=list)
    expected_flow: list[FlowStep] = field(default_factory=list)
    checkpoints: list[Checkpoint] = field(default_factory=list)
    min_turns: int | None = None
    max_turns: int | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class StateRecord:
    turn_id: int
    state: SlotMap

