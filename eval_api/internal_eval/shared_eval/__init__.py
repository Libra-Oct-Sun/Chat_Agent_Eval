"""Shared infrastructure used by both evaluation tools."""

from eval_api.internal_eval.shared_eval.backends import (
    BackendConfig,
    BackendExecutionError,
    EvaluationBackend,
    MultiTurnEvaluationBackend,
    OpenAICompatibleBackend,
    SharedEvaluationBackend,
    create_backend,
)
from eval_api.internal_eval.shared_eval.common import ConfigError, Err, Ok, ParseError, Result, ValidationError
from eval_api.internal_eval.shared_eval.grading import Grade, GradeResult, ThresholdConfig, ThresholdEntry
from eval_api.internal_eval.shared_eval.batch_outputs import (
    build_output_path,
    build_run_output_dir,
    write_batch_index,
    write_report_outputs,
)
from eval_api.internal_eval.shared_eval.cli_backend import (
    add_backend_cli_arguments,
    backend_info_from_config,
    extract_backend_info,
    generate_backend_config_template,
    load_backend_config,
    resolve_backend_config,
)
from eval_api.internal_eval.shared_eval.cli_runner import (
    add_common_report_cli_arguments,
    BatchRunSummary,
    PreparedCliExecution,
    PreparedCliInput,
    build_parse_error_payload,
    configure_cli_logging,
    finalize_batch_run,
    get_parse_error_reason,
    iter_case_files,
    prepare_cli_execution,
    prepare_cli_input,
    run_batch_evaluation,
    run_single_file_evaluation,
    serialize_report_payload,
)
from eval_api.internal_eval.shared_eval.json_utils import to_jsonable
from eval_api.internal_eval.shared_eval.thresholds import judge_with_thresholds, validate_threshold_config

__all__ = [
    "BackendConfig",
    "BackendExecutionError",
    "ConfigError",
    "Err",
    "EvaluationBackend",
    "Grade",
    "GradeResult",
    "MultiTurnEvaluationBackend",
    "OpenAICompatibleBackend",
    "Ok",
    "ParseError",
    "BatchRunSummary",
    "PreparedCliExecution",
    "PreparedCliInput",
    "Result",
    "SharedEvaluationBackend",
    "ThresholdConfig",
    "ThresholdEntry",
    "ValidationError",
    "add_common_report_cli_arguments",
    "add_backend_cli_arguments",
    "backend_info_from_config",
    "build_parse_error_payload",
    "configure_cli_logging",
    "build_output_path",
    "build_run_output_dir",
    "create_backend",
    "extract_backend_info",
    "finalize_batch_run",
    "get_parse_error_reason",
    "generate_backend_config_template",
    "iter_case_files",
    "judge_with_thresholds",
    "load_backend_config",
    "prepare_cli_execution",
    "prepare_cli_input",
    "resolve_backend_config",
    "run_batch_evaluation",
    "run_single_file_evaluation",
    "serialize_report_payload",
    "to_jsonable",
    "validate_threshold_config",
    "write_batch_index",
    "write_report_outputs",
]

