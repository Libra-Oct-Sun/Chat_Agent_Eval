"""JSON parsing and formatting for test cases."""
from __future__ import annotations

import json
from typing import Any

from eval_api.internal_eval.multi_turn_eval.analytics.coverage import classify_scenarios
from eval_api.internal_eval.multi_turn_eval.domain.common import Err, Ok, ParseError, Result, ValidationError
from eval_api.internal_eval.multi_turn_eval.domain.test_cases import (
    Checkpoint,
    ConversationTurn,
    DialogTurn,
    ExceptionScenario,
    ExceptionType,
    FlowStep,
    ScenarioCategory,
    ScenarioCoverage,
    SlotMap,
    SuccessCriterion,
    TestCase,
    ToolCall,
    TurnRole,
)


def validate_dialog_turn(turn: Any) -> Result[DialogTurn, ValidationError]:
    """Validate a raw dialog-turn payload and convert it to a domain object."""
    if not isinstance(turn, dict):
        return Err(ValidationError(field="turn", reason="turn must be a dict"))

    required_fields: dict[str, type] = {
        "turn_id": int,
        "user_input": str,
        "expected_intent": str,
        "expected_slots": dict,
    }
    for field_name, expected_type in required_fields.items():
        if field_name not in turn:
            return Err(ValidationError(field=field_name, reason=f"missing required field: {field_name}"))
        if not isinstance(turn[field_name], expected_type):
            return Err(
                ValidationError(
                    field=field_name,
                    reason=f"expected {expected_type.__name__}, got {type(turn[field_name]).__name__}",
                )
            )

    recognized_intent = turn.get("recognized_intent", turn.get("predicted_intent"))
    return Ok(
        DialogTurn(
            turn_id=turn["turn_id"],
            user_input=turn["user_input"],
            expected_intent=turn["expected_intent"],
            expected_slots=turn["expected_slots"],
            system_reply=turn.get("system_reply"),
            recognized_intent=recognized_intent,
            actual_slots=turn.get("actual_slots"),
            response_latency_ms=turn.get("response_latency_ms"),
            reference_content=turn.get("reference_content"),
            actual_flow_step=turn.get("actual_flow_step"),
        )
    )


def format_test_case_json(test_case: TestCase) -> str:
    """Serialize a test case into pretty-printed JSON."""
    return json.dumps(_test_case_to_dict(test_case), indent=2, ensure_ascii=False)


def parse_test_case_json(raw: str) -> Result[TestCase, ParseError]:
    """Parse a JSON string into a test-case domain object."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        return Err(ParseError(reason=str(error), position=f"line {error.lineno} column {error.colno}"))

    if not isinstance(data, dict):
        return Err(ParseError(reason="top-level value must be a JSON object"))

    if _looks_like_conversational_case(data):
        return _parse_conversational_test_case(data)

    required_fields = ["task_id", "scenario_category", "dialog_flow", "exception_cases", "success_criteria"]
    for field_name in required_fields:
        if field_name not in data:
            return Err(ParseError(reason=f"missing required field: {field_name}"))

    try:
        scenario_category = ScenarioCategory(data["scenario_category"])
    except ValueError:
        return Err(
            ParseError(
                reason=(
                    f"invalid scenario_category: {data['scenario_category']!r}. "
                    f"Valid values: {[category.value for category in ScenarioCategory]}"
                )
            )
        )

    if not isinstance(data["dialog_flow"], list):
        return Err(ParseError(reason="dialog_flow must be a list"))
    dialog_flow: list[DialogTurn] = []
    for index, turn_data in enumerate(data["dialog_flow"]):
        turn_result = validate_dialog_turn(turn_data)
        if not turn_result.ok:
            assert isinstance(turn_result, Err)
            return Err(
                ParseError(
                    reason=(
                        f"dialog_flow[{index}]: {turn_result.error.field} - {turn_result.error.reason}"
                    )
                )
            )
        assert isinstance(turn_result, Ok)
        dialog_flow.append(turn_result.value)

    exception_cases = _build_list(
        field_name="exception_cases",
        raw_value=data["exception_cases"],
        builder=_build_exception_scenario,
    )
    if isinstance(exception_cases, Err):
        return exception_cases

    success_criteria = _build_list(
        field_name="success_criteria",
        raw_value=data["success_criteria"],
        builder=_build_success_criterion,
    )
    if isinstance(success_criteria, Err):
        return success_criteria

    expected_flow_result = _build_optional_list(
        field_name="expected_flow",
        raw_value=data.get("expected_flow", []),
        builder=_build_flow_step,
    )
    if isinstance(expected_flow_result, Err):
        return expected_flow_result

    checkpoints_result = _build_optional_list(
        field_name="checkpoints",
        raw_value=data.get("checkpoints", []),
        builder=_build_checkpoint,
    )
    if isinstance(checkpoints_result, Err):
        return checkpoints_result

    return Ok(
        TestCase(
            task_id=data["task_id"],
            scenario_category=scenario_category,
            dialog_flow=dialog_flow,
            scenario=data.get("scenario"),
            expected_outcome=data.get("expected_outcome") or _join_success_criteria(success_criteria),
            turns=_build_legacy_turns(dialog_flow),
            exception_cases=exception_cases,
            success_criteria=success_criteria,
            expected_flow=expected_flow_result,
            checkpoints=checkpoints_result,
            min_turns=data.get("min_turns"),
            max_turns=data.get("max_turns"),
            metadata=_stringify_metadata(data.get("metadata")),
        )
    )


def classify_test_case_scenarios(test_cases: list[TestCase]) -> ScenarioCoverage:
    """Compatibility helper around coverage classification."""
    return classify_scenarios(test_cases)


def _build_list(field_name: str, raw_value: Any, builder: Any) -> list[Any] | Err[ParseError]:
    if not isinstance(raw_value, list):
        return Err(ParseError(reason=f"{field_name} must be a list"))

    values: list[Any] = []
    for index, item in enumerate(raw_value):
        try:
            values.append(builder(item))
        except (KeyError, TypeError) as error:
            return Err(ParseError(reason=f"{field_name}[{index}]: {error}"))
    return values


def _build_optional_list(field_name: str, raw_value: Any, builder: Any) -> list[Any] | Err[ParseError]:
    return _build_list(field_name=field_name, raw_value=raw_value, builder=builder)


def _parse_exception_type(raw: str) -> ExceptionType | str:
    try:
        return ExceptionType(raw)
    except ValueError:
        return raw


def _build_exception_scenario(data: dict[str, Any]) -> ExceptionScenario:
    return ExceptionScenario(
        scenario_id=data["scenario_id"],
        type=_parse_exception_type(data["type"]),
        description=data["description"],
        expected_handling=data["expected_handling"],
    )


def _build_success_criterion(data: dict[str, Any]) -> SuccessCriterion:
    return SuccessCriterion(
        criterion_id=data["criterion_id"],
        description=data["description"],
        met=data["met"],
    )


def _build_flow_step(data: dict[str, Any]) -> FlowStep:
    return FlowStep(step_id=data["step_id"], step_name=data["step_name"], required=data["required"])


def _build_checkpoint(data: dict[str, Any]) -> Checkpoint:
    return Checkpoint(
        checkpoint_id=data["checkpoint_id"],
        turn_id=data["turn_id"],
        expected_state=data["expected_state"],
    )


def _test_case_to_dict(test_case: TestCase) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "task_id": test_case.task_id,
        "scenario_category": test_case.scenario_category.value,
        "dialog_flow": [_dialog_turn_to_dict(turn) for turn in test_case.dialog_flow],
        "exception_cases": [_exception_scenario_to_dict(item) for item in test_case.exception_cases],
        "success_criteria": [_success_criterion_to_dict(item) for item in test_case.success_criteria],
    }
    if test_case.scenario is not None:
        payload["scenario"] = test_case.scenario
    if test_case.expected_outcome is not None:
        payload["expected_outcome"] = test_case.expected_outcome
    if test_case.user_description is not None:
        payload["user_description"] = test_case.user_description
    if test_case.turns:
        payload["turns"] = [_conversation_turn_to_dict(turn) for turn in test_case.turns]
    if test_case.expected_flow:
        payload["expected_flow"] = [_flow_step_to_dict(item) for item in test_case.expected_flow]
    if test_case.checkpoints:
        payload["checkpoints"] = [_checkpoint_to_dict(item) for item in test_case.checkpoints]
    if test_case.min_turns is not None:
        payload["min_turns"] = test_case.min_turns
    if test_case.max_turns is not None:
        payload["max_turns"] = test_case.max_turns
    if test_case.metadata:
        payload["metadata"] = dict(test_case.metadata)
    return payload


def _dialog_turn_to_dict(turn: DialogTurn) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "turn_id": turn.turn_id,
        "user_input": turn.user_input,
        "expected_intent": turn.expected_intent,
        "expected_slots": dict(turn.expected_slots),
    }
    if turn.system_reply is not None:
        payload["system_reply"] = turn.system_reply
    if turn.recognized_intent is not None:
        payload["recognized_intent"] = turn.recognized_intent
    if turn.actual_slots is not None:
        payload["actual_slots"] = dict(turn.actual_slots)
    if turn.response_latency_ms is not None:
        payload["response_latency_ms"] = turn.response_latency_ms
    if turn.reference_content is not None:
        payload["reference_content"] = turn.reference_content
    if turn.actual_flow_step is not None:
        payload["actual_flow_step"] = turn.actual_flow_step
    return payload


def _exception_scenario_to_dict(item: ExceptionScenario) -> dict[str, Any]:
    scenario_type = item.type.value if isinstance(item.type, ExceptionType) else item.type
    return {
        "scenario_id": item.scenario_id,
        "type": scenario_type,
        "description": item.description,
        "expected_handling": item.expected_handling,
    }


def _success_criterion_to_dict(item: SuccessCriterion) -> dict[str, Any]:
    return {
        "criterion_id": item.criterion_id,
        "description": item.description,
        "met": item.met,
    }


def _flow_step_to_dict(item: FlowStep) -> dict[str, Any]:
    return {
        "step_id": item.step_id,
        "step_name": item.step_name,
        "required": item.required,
    }


def _checkpoint_to_dict(item: Checkpoint) -> dict[str, Any]:
    return {
        "checkpoint_id": item.checkpoint_id,
        "turn_id": item.turn_id,
        "expected_state": dict(item.expected_state),
    }


def _looks_like_conversational_case(data: dict[str, Any]) -> bool:
    return "turns" in data or ("scenario" in data and "expected_outcome" in data)


def _parse_conversational_test_case(data: dict[str, Any]) -> Result[TestCase, ParseError]:
    required_fields = ["task_id", "scenario", "expected_outcome", "turns"]
    for field_name in required_fields:
        if field_name not in data:
            return Err(ParseError(reason=f"missing required field: {field_name}"))

    turns_raw = data.get("turns")
    if not isinstance(turns_raw, list):
        return Err(ParseError(reason="turns must be a list"))

    turns: list[ConversationTurn] = []
    for index, item in enumerate(turns_raw):
        if not isinstance(item, dict):
            return Err(ParseError(reason=f"turns[{index}] must be an object"))
        role_value = item.get("role")
        content = item.get("content")
        if not isinstance(role_value, str):
            return Err(ParseError(reason=f"turns[{index}].role must be a string"))
        if not isinstance(content, str):
            return Err(ParseError(reason=f"turns[{index}].content must be a string"))

        role = _parse_turn_role(role_value)
        retrieval_context = item.get("retrieval_context", [])
        if not isinstance(retrieval_context, list) or not all(isinstance(value, str) for value in retrieval_context):
            return Err(ParseError(reason=f"turns[{index}].retrieval_context must be a list of strings"))

        tools_called_result = _build_optional_list(
            field_name=f"turns[{index}].tools_called",
            raw_value=item.get("tools_called", []),
            builder=_build_tool_call,
        )
        if isinstance(tools_called_result, Err):
            return tools_called_result

        additional_metadata = item.get("additional_metadata", {})
        if not isinstance(additional_metadata, dict):
            return Err(ParseError(reason=f"turns[{index}].additional_metadata must be an object"))

        turns.append(
            ConversationTurn(
                role=role,
                content=content,
                turn_id=item.get("turn_id", index + 1),
                retrieval_context=retrieval_context,
                reference_content=item.get("reference_content"),
                tools_called=tools_called_result,
                additional_metadata=additional_metadata,
            )
        )

    success_criteria_result = _build_optional_list(
        field_name="success_criteria",
        raw_value=data.get("success_criteria", []),
        builder=_build_success_criterion,
    )
    if isinstance(success_criteria_result, Err):
        return success_criteria_result

    dialog_flow = _conversation_turns_to_dialog_flow(turns)
    scenario_category = _infer_scenario_category(data.get("scenario_category"), data.get("scenario", ""))
    return Ok(
        TestCase(
            task_id=data["task_id"],
            scenario_category=scenario_category,
            dialog_flow=dialog_flow,
            scenario=data["scenario"],
            expected_outcome=data["expected_outcome"],
            user_description=data.get("user_description"),
            turns=turns,
            success_criteria=success_criteria_result,
            min_turns=data.get("min_turns"),
            max_turns=data.get("max_turns"),
            metadata=_stringify_metadata(data.get("metadata")),
        )
    )


def _build_legacy_turns(dialog_flow: list[DialogTurn]) -> list[ConversationTurn]:
    turns: list[ConversationTurn] = []
    sequence = 1
    for dialog_turn in dialog_flow:
        turns.append(
            ConversationTurn(
                role=TurnRole.USER,
                content=dialog_turn.user_input,
                turn_id=sequence,
                additional_metadata={"source_turn_id": dialog_turn.turn_id},
            )
        )
        sequence += 1
        if dialog_turn.system_reply is not None:
            turns.append(
                ConversationTurn(
                    role=TurnRole.ASSISTANT,
                    content=dialog_turn.system_reply,
                    turn_id=sequence,
                    reference_content=dialog_turn.reference_content,
                    additional_metadata={"source_turn_id": dialog_turn.turn_id},
                )
            )
            sequence += 1
    return turns


def _conversation_turns_to_dialog_flow(turns: list[ConversationTurn]) -> list[DialogTurn]:
    dialog_flow: list[DialogTurn] = []
    user_turns = [turn for turn in turns if _role_to_text(turn.role) == TurnRole.USER.value]
    assistant_turns = [turn for turn in turns if _role_to_text(turn.role) == TurnRole.ASSISTANT.value]
    assistant_index = 0

    for index, user_turn in enumerate(user_turns, start=1):
        assistant_turn = assistant_turns[assistant_index] if assistant_index < len(assistant_turns) else None
        if assistant_turn is not None:
            assistant_index += 1
        dialog_flow.append(
            DialogTurn(
                turn_id=index,
                user_input=user_turn.content,
                expected_intent="conversational_turn",
                expected_slots={},
                system_reply=assistant_turn.content if assistant_turn is not None else None,
                reference_content=assistant_turn.reference_content if assistant_turn is not None else None,
            )
        )
    return dialog_flow


def _conversation_turn_to_dict(turn: ConversationTurn) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "role": _role_to_text(turn.role),
        "content": turn.content,
    }
    if turn.turn_id is not None:
        payload["turn_id"] = turn.turn_id
    if turn.retrieval_context:
        payload["retrieval_context"] = list(turn.retrieval_context)
    if turn.reference_content is not None:
        payload["reference_content"] = turn.reference_content
    if turn.tools_called:
        payload["tools_called"] = [_tool_call_to_dict(item) for item in turn.tools_called]
    if turn.additional_metadata:
        payload["additional_metadata"] = dict(turn.additional_metadata)
    return payload


def _build_tool_call(data: dict[str, Any]) -> ToolCall:
    return ToolCall(
        name=data["name"],
        description=data.get("description"),
        input_parameters=data.get("input_parameters"),
        output=data.get("output"),
    )


def _tool_call_to_dict(item: ToolCall) -> dict[str, Any]:
    payload: dict[str, Any] = {"name": item.name}
    if item.description is not None:
        payload["description"] = item.description
    if item.input_parameters is not None:
        payload["input_parameters"] = dict(item.input_parameters)
    if item.output is not None:
        payload["output"] = item.output
    return payload


def _infer_scenario_category(raw_category: Any, scenario: str) -> ScenarioCategory:
    if isinstance(raw_category, str):
        try:
            return ScenarioCategory(raw_category)
        except ValueError:
            pass

    scenario_text = scenario.lower()
    if any(keyword in scenario_text for keyword in ("切换", "switch", "转而", "改问")):
        return ScenarioCategory.INTENT_SWITCH
    if any(keyword in scenario_text for keyword in ("取消", "cancel")):
        return ScenarioCategory.MID_CANCEL
    if any(keyword in scenario_text for keyword in ("异常", "报错", "激动", "愤怒")):
        return ScenarioCategory.ABNORMAL_INPUT
    if any(keyword in scenario_text for keyword in ("缺少", "补充", "澄清")):
        return ScenarioCategory.MISSING_INFO
    return ScenarioCategory.STANDARD_FLOW


def _join_success_criteria(success_criteria: list[SuccessCriterion]) -> str | None:
    descriptions = [item.description for item in success_criteria if item.description]
    return "；".join(descriptions) if descriptions else None


def _stringify_metadata(raw_metadata: Any) -> dict[str, str]:
    if not isinstance(raw_metadata, dict):
        return {}
    return {str(key): str(value) for key, value in raw_metadata.items()}


def _parse_turn_role(raw_role: str) -> TurnRole | str:
    try:
        return TurnRole(raw_role)
    except ValueError:
        return raw_role


def _role_to_text(role: TurnRole | str) -> str:
    return role.value if isinstance(role, TurnRole) else str(role)

