"""Shared CLI execution helpers for input preparation and report flows."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Callable

from eval_api.internal_eval.shared_eval.backends import BackendExecutionError
from eval_api.internal_eval.shared_eval.batch_outputs import (
    build_output_path,
    build_run_output_dir,
    write_batch_index,
    write_report_outputs,
)
from eval_api.internal_eval.shared_eval.cli_backend import (
    backend_info_from_config,
    extract_backend_info,
    generate_backend_config_template,
    resolve_backend_config,
)
from eval_api.internal_eval.shared_eval.json_utils import to_jsonable


@dataclass(frozen=True)
class PreparedCliInput:
    """Normalized CLI input information shared by both tools."""

    input_path: Path
    batch_output_dir: Path | None


@dataclass(frozen=True)
class BatchRunSummary:
    """Shared summary values for a completed batch run."""

    total: int
    succeeded: int
    failed: int
    index_path: Path


@dataclass(frozen=True)
class PreparedCliExecution:
    """Shared preparation result for CLI execution."""

    backend_config: Any
    prepared_input: PreparedCliInput


def iter_case_files(
    input_dir: Path,
    *,
    excluded_suffixes: Iterable[str] = (),
    excluded_exact_names: Iterable[str] = (),
) -> Iterable[Path]:
    """Yield candidate case JSON files while applying configurable exclusions."""
    normalized_suffixes = tuple(suffix.lower() for suffix in excluded_suffixes)
    normalized_exact_names = {name.lower() for name in excluded_exact_names}
    for path in sorted(input_dir.rglob("*.json")):
        name = path.name.lower()
        if name in normalized_exact_names:
            continue
        if any(name.endswith(suffix) for suffix in normalized_suffixes):
            continue
        yield path


def add_common_report_cli_arguments(
    parser: argparse.ArgumentParser,
    *,
    input_help: str,
    output_help: str = "单文件模式下，将评估结果写入指定 JSON 文件",
    output_dir_help: str = "将结果写入指定目录；目录模式下默认使用 output/",
    indent_help: str = "输出 JSON 缩进，默认 2",
) -> argparse.ArgumentParser:
    """Add the common input/output report arguments shared by both CLIs."""
    parser.add_argument("input", nargs="?", help=input_help)
    parser.add_argument("-o", "--output", help=output_help)
    parser.add_argument("--output-dir", help=output_dir_help)
    parser.add_argument("--indent", type=int, default=2, help=indent_help)
    return parser


def build_parse_error_payload(parse_error: Any, input_path: Path) -> dict[str, Any]:
    """Convert a parse error object into a standard payload shape."""
    return {
        "input_file": str(input_path),
        "status": "parse_error",
        "reason": parse_error.reason,
        "position": parse_error.position,
    }


def configure_cli_logging() -> None:
    """Apply the shared logging setup used by both CLI entrypoints."""
    logging.basicConfig(level=logging.ERROR, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def get_parse_error_reason(report: Any, parse_error_type: type[Any]) -> str | None:
    """Extract a parse error reason for single-file CLI handling."""
    if isinstance(report, parse_error_type):
        return report.reason
    return None


def serialize_report_payload(report: Any, input_path: Path, parse_error_type: type[Any]) -> dict[str, Any]:
    """Convert a report or parse error into the standard JSON payload shape."""
    if isinstance(report, parse_error_type):
        return build_parse_error_payload(report, input_path)
    return to_jsonable(report)


def prepare_cli_input(
    *,
    parser: Any,
    input_value: str | None,
    output: str | None,
    output_dir: str | None,
) -> PreparedCliInput | None:
    """Validate the CLI input path and derive shared batch output settings."""
    if not input_value:
        parser.error("缺少 input；如果只想生成配置模板，请使用 --generate-backend-config")

    input_path = Path(input_value)
    if not input_path.exists():
        print(f"输入路径不存在: {input_path}")
        return None

    if input_path.is_dir() and output:
        parser.error("目录模式下不能使用 --output，请改用 --output-dir")

    batch_output_dir = None
    if input_path.is_dir():
        output_base_dir = Path(output_dir) if output_dir else Path("output")
        batch_output_dir = build_run_output_dir(output_base_dir, input_path)

    return PreparedCliInput(input_path=input_path, batch_output_dir=batch_output_dir)


def prepare_cli_execution(
    *,
    parser: argparse.ArgumentParser,
    args: Any,
) -> PreparedCliExecution | int:
    """Resolve backend settings, optional template generation, and input validation."""
    try:
        backend_config = resolve_backend_config(args)
    except ValueError as error:
        print(f"后端配置错误: {error}")
        return 2

    if getattr(args, "generate_backend_config", None):
        try:
            generated_path = generate_backend_config_template(Path(args.generate_backend_config), backend_config)
        except ValueError as error:
            print(f"生成配置模板失败: {error}")
            return 2
        print(f"后端配置模板已生成: {generated_path}")
        return 0

    prepared_input = prepare_cli_input(
        parser=parser,
        input_value=getattr(args, "input", None),
        output=getattr(args, "output", None),
        output_dir=getattr(args, "output_dir", None),
    )
    if prepared_input is None:
        return 2

    return PreparedCliExecution(backend_config=backend_config, prepared_input=prepared_input)


def run_single_file_evaluation(
    *,
    input_path: Path,
    output: str | None,
    output_dir: str | None,
    indent: int,
    run_pipeline: Callable[[str], Any],
    serialize_report: Callable[[Any], dict[str, Any]],
    parse_error_message: Callable[[Any], str | None],
    render_report_html: Callable[[dict[str, Any]], str],
    logger: logging.Logger,
) -> int:
    """Run a single-file evaluation and handle shared output behavior."""
    try:
        report = run_pipeline(input_path.read_text(encoding="utf-8"))
    except BackendExecutionError as error:
        logger.error("评估终止：%s", error)
        print(f"评估终止: {error}", file=sys.stderr)
        return 1

    error_message = parse_error_message(report)
    if error_message is not None:
        print(f"解析失败: {error_message}")
        return 2

    payload = serialize_report(report)
    serialized = json.dumps(payload, ensure_ascii=False, indent=indent)
    if output:
        output_path = Path(output)
        write_report_outputs(
            payload=payload,
            output_path=output_path,
            indent=indent,
            render_report_html=render_report_html,
        )
        print(f"评估完成，结果已写入: {output_path}")
    elif output_dir:
        resolved_output_dir = build_run_output_dir(Path(output_dir), input_path)
        output_path = build_output_path(input_path, resolved_output_dir)
        write_report_outputs(
            payload=payload,
            output_path=output_path,
            indent=indent,
            render_report_html=render_report_html,
        )
        print(f"评估完成，结果已写入: {output_path}")
    else:
        print(serialized)
    return 0


def run_batch_evaluation(
    *,
    input_dir: Path,
    output_dir: Path,
    indent: int,
    backend_config: Any,
    case_files: Iterable[Path],
    run_pipeline_for_file: Callable[[Path], Any],
    build_payload: Callable[[Any, Path], dict[str, Any]],
    is_failure_report: Callable[[Any, dict[str, Any]], bool],
    render_report_html: Callable[[dict[str, Any]], str],
    render_batch_index_html: Callable[..., str],
    summarize_report_for_index: Callable[..., dict[str, Any]],
    batch_title: str,
    logger: logging.Logger,
) -> int:
    """Run a batch evaluation with shared loop, counting, and index writing."""
    output_dir.mkdir(parents=True, exist_ok=True)
    resolved_case_files = list(case_files)
    if not resolved_case_files:
        print(f"未找到可评估的测试用例文件: {input_dir}")
        return 2

    succeeded = 0
    failed = 0
    index_entries: list[dict[str, Any]] = []
    batch_backend_info: dict[str, Any] | None = None

    for case_file in resolved_case_files:
        try:
            report = run_pipeline_for_file(case_file)
        except BackendExecutionError as error:
            logger.error("批量评估终止，失败文件=%s，原因=%s", case_file, error)
            print(f"批量评估终止: {case_file} -> {error}", file=sys.stderr)
            return 1

        payload = build_payload(report, case_file)
        if batch_backend_info is None and payload.get("status") != "parse_error":
            batch_backend_info = extract_backend_info(payload)

        output_path = build_output_path(case_file, output_dir)
        html_path = write_report_outputs(
            payload=payload,
            output_path=output_path,
            indent=indent,
            render_report_html=render_report_html,
        )
        index_entries.append(
            summarize_report_for_index(
                payload,
                input_name=case_file.name,
                json_file=output_path.name,
                html_file=html_path.name,
            )
        )

        if is_failure_report(report, payload):
            failed += 1
        else:
            succeeded += 1

        print(f"已处理: {case_file.name} -> {output_path}")

    summary = finalize_batch_run(
        output_dir=output_dir,
        entries=index_entries,
        batch_title=batch_title,
        render_batch_index_html=render_batch_index_html,
        backend_info=batch_backend_info or backend_info_from_config(backend_config),
        total=len(resolved_case_files),
        succeeded=succeeded,
        failed=failed,
    )
    print(f"批量评估完成，共 {summary.total} 个文件，成功 {summary.succeeded} 个，失败 {summary.failed} 个")
    print(f"批量总览页已生成: {summary.index_path}")
    return 0 if summary.failed == 0 else 1


def finalize_batch_run(
    *,
    output_dir: Path,
    entries: list[dict[str, Any]],
    batch_title: str,
    render_batch_index_html: Callable[..., str],
    backend_info: dict[str, Any] | None,
    total: int,
    succeeded: int,
    failed: int,
) -> BatchRunSummary:
    """Write the shared batch index and return aggregated counts."""
    index_path = write_batch_index(
        output_dir=output_dir,
        entries=entries,
        title=batch_title,
        render_batch_index_html=render_batch_index_html,
        backend_info=backend_info,
    )
    return BatchRunSummary(
        total=total,
        succeeded=succeeded,
        failed=failed,
        index_path=index_path,
    )


__all__ = [
    "add_common_report_cli_arguments",
    "BatchRunSummary",
    "PreparedCliExecution",
    "PreparedCliInput",
    "build_parse_error_payload",
    "configure_cli_logging",
    "finalize_batch_run",
    "get_parse_error_reason",
    "iter_case_files",
    "prepare_cli_execution",
    "prepare_cli_input",
    "run_batch_evaluation",
    "run_single_file_evaluation",
    "serialize_report_payload",
]
