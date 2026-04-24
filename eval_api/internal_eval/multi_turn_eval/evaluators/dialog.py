"""Dialog-level evaluation services."""
from __future__ import annotations

from eval_api.internal_eval.multi_turn_eval.domain.evaluations import (
    CheckpointDetail,
    DSTResult,
    ExceptionDetail,
    ExceptionHandlingResult,
    FlowCorrectnessResult,
    HandlingResult,
    StateAnomaly,
)
from eval_api.internal_eval.multi_turn_eval.domain.test_cases import (
    Checkpoint,
    DialogTurn,
    ExceptionScenario,
    ExceptionType,
    FlowStep,
    StateRecord,
)


def evaluate_dst(checkpoints: list[Checkpoint], actual_states: list[StateRecord]) -> DSTResult:
    """Evaluate dialog-state tracking accuracy at configured checkpoints."""
    if not checkpoints:
        return DSTResult(
            accuracy=0.0,
            total_checkpoints=0,
            correct_checkpoints=0,
            anomalies=[],
            checkpoint_details=[],
            message="无有效检查点",
        )

    state_map = {record.turn_id: record.state for record in actual_states}
    checkpoint_details: list[CheckpointDetail] = []
    correct_checkpoints = 0

    for checkpoint in checkpoints:
        actual_state = state_map.get(checkpoint.turn_id, {})
        passed = checkpoint.turn_id in state_map and all(
            actual_state.get(key) == value
            for key, value in checkpoint.expected_state.items()
        )
        if passed:
            correct_checkpoints += 1
        checkpoint_details.append(
            CheckpointDetail(
                checkpoint_id=checkpoint.checkpoint_id,
                expected_state=checkpoint.expected_state,
                actual_state=actual_state,
                passed=passed,
            )
        )

    total_checkpoints = len(checkpoints)
    return DSTResult(
        accuracy=correct_checkpoints / total_checkpoints,
        total_checkpoints=total_checkpoints,
        correct_checkpoints=correct_checkpoints,
        anomalies=_detect_state_anomalies(checkpoints, actual_states),
        checkpoint_details=checkpoint_details,
    )


def _detect_state_anomalies(
    checkpoints: list[Checkpoint],
    actual_states: list[StateRecord],
) -> list[StateAnomaly]:
    """Detect missing state snapshots, lost information, confusion, and regression."""
    anomalies: list[StateAnomaly] = []
    if not actual_states:
        return anomalies

    sorted_states = sorted(actual_states, key=lambda record: record.turn_id)
    state_turn_ids = {record.turn_id for record in sorted_states}

    for checkpoint in checkpoints:
        if checkpoint.turn_id not in state_turn_ids:
            anomalies.append(
                StateAnomaly(
                    turn_id=checkpoint.turn_id,
                    type="state_jump",
                    affected_fields=list(checkpoint.expected_state.keys()),
                    description=(
                        f"检查点 {checkpoint.checkpoint_id} 引用的 turn_id={checkpoint.turn_id} "
                        "没有对应的状态记录"
                    ),
                )
            )

    for index in range(1, len(sorted_states)):
        previous_state = sorted_states[index - 1].state
        current_state = sorted_states[index].state
        current_turn_id = sorted_states[index].turn_id

        lost_keys = [key for key in previous_state if key not in current_state]
        if lost_keys:
            anomalies.append(
                StateAnomaly(
                    turn_id=current_turn_id,
                    type="info_loss",
                    affected_fields=lost_keys,
                    description=f"信息丢失：字段 {lost_keys} 在 turn_id={current_turn_id} 中消失",
                )
            )

        confused_keys = [
            key for key in previous_state
            if key in current_state and previous_state[key] != current_state[key]
        ]
        if confused_keys:
            anomalies.append(
                StateAnomaly(
                    turn_id=current_turn_id,
                    type="info_confusion",
                    affected_fields=confused_keys,
                    description=f"信息混淆：字段 {confused_keys} 在 turn_id={current_turn_id} 中值发生变化",
                )
            )

        if index < 2:
            continue

        for earlier_index in range(index - 1):
            earlier_state = sorted_states[earlier_index].state
            if current_state == earlier_state and current_state != previous_state:
                affected_fields = [
                    key for key in previous_state
                    if key not in current_state or previous_state[key] != current_state[key]
                ]
                if not affected_fields:
                    affected_fields = list(current_state.keys())
                anomalies.append(
                    StateAnomaly(
                        turn_id=current_turn_id,
                        type="state_regression",
                        affected_fields=affected_fields,
                        description=(
                            f"状态回退：turn_id={current_turn_id} 的状态回退到 "
                            f"turn_id={sorted_states[earlier_index].turn_id} 的状态"
                        ),
                    )
                )
                break

    return anomalies


def evaluate_exception_handling(
    scenarios: list[ExceptionScenario],
    results: list[HandlingResult],
) -> ExceptionHandlingResult:
    """Evaluate exception-handling coverage from explicit handling results."""
    if not scenarios:
        return ExceptionHandlingResult(
            coverage_rate=0.0,
            total_scenarios=0,
            handled_scenarios=0,
            details=[],
            message="无异常测试场景",
        )

    result_map = {result.scenario_id: result for result in results}
    details: list[ExceptionDetail] = []
    handled_scenarios = 0

    for scenario in scenarios:
        result = result_map.get(scenario.scenario_id)
        handled = result.handled if result else False
        failure_reason = None
        if result and not result.handled:
            failure_reason = result.failure_reason
        elif result is None:
            failure_reason = f"场景 {scenario.scenario_id} 没有对应的处理结果"

        if handled:
            handled_scenarios += 1

        scenario_type = scenario.type
        if isinstance(scenario_type, str):
            try:
                scenario_type = ExceptionType(scenario_type)
            except ValueError:
                pass

        details.append(
            ExceptionDetail(
                scenario_id=scenario.scenario_id,
                type=scenario_type,
                handled=handled,
                failure_reason=failure_reason,
            )
        )

    total_scenarios = len(scenarios)
    return ExceptionHandlingResult(
        coverage_rate=handled_scenarios / total_scenarios,
        total_scenarios=total_scenarios,
        handled_scenarios=handled_scenarios,
        details=details,
    )


def evaluate_flow_correctness(
    expected_flow: list[FlowStep],
    actual_dialog: list[DialogTurn],
) -> FlowCorrectnessResult:
    """Evaluate whether observed flow steps follow the expected business flow."""
    if not expected_flow:
        return FlowCorrectnessResult(
            order_correct=True,
            missing_steps=[],
            redundant_turns=[],
            end_condition_met=True,
            required_steps_completion=1.0,
        )

    step_order = {step.step_name: index for index, step in enumerate(expected_flow)}
    matched_indices: list[int] = []
    observed_steps: set[str] = set()
    redundant_turns: list[int] = []

    for turn in actual_dialog:
        step_name = turn.actual_flow_step or turn.recognized_intent
        if step_name is None or step_name not in step_order:
            continue
        if step_name in observed_steps:
            redundant_turns.append(turn.turn_id)
            continue
        observed_steps.add(step_name)
        matched_indices.append(step_order[step_name])

    order_correct = all(
        matched_indices[index] < matched_indices[index + 1]
        for index in range(len(matched_indices) - 1)
    )

    required_steps = [step for step in expected_flow if step.required]
    missing_steps = [
        step.step_name for step in required_steps if step.step_name not in observed_steps
    ]
    last_step = expected_flow[-1]
    end_condition_met = last_step.step_name in observed_steps
    completed_required_steps = len(required_steps) - len(missing_steps)
    required_steps_completion = (
        completed_required_steps / len(required_steps)
        if required_steps
        else 1.0
    )

    return FlowCorrectnessResult(
        order_correct=order_correct,
        missing_steps=missing_steps,
        redundant_turns=redundant_turns,
        end_condition_met=end_condition_met,
        required_steps_completion=required_steps_completion,
    )

