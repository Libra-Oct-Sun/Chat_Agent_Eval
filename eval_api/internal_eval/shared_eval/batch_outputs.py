"""Shared helpers for report output paths and batch index generation."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable


def build_output_path(input_path: Path, output_dir: Path) -> Path:
    """Build the standard report JSON path for an input case file."""
    return output_dir / f"{input_path.stem}_report.json"


def build_run_output_dir(base_output_dir: Path, input_path: Path) -> Path:
    """Build a timestamped run directory for either a file or directory input."""
    run_label = input_path.stem if input_path.is_file() else input_path.name
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return base_output_dir / f"{run_label}_{timestamp}"


def write_report_outputs(
    *,
    payload: dict[str, Any],
    output_path: Path,
    indent: int,
    render_report_html: Callable[[dict[str, Any]], str],
) -> Path:
    """Write JSON and HTML report files for a single payload."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=indent), encoding="utf-8")
    html_path = output_path.with_suffix(".html")
    html_path.write_text(render_report_html(payload), encoding="utf-8")
    return html_path


def write_batch_index(
    *,
    output_dir: Path,
    entries: list[dict[str, Any]],
    title: str,
    render_batch_index_html: Callable[..., str],
    backend_info: dict[str, Any] | None = None,
) -> Path:
    """Write the batch index HTML file and return its path."""
    index_path = output_dir / "index.html"
    if backend_info is None:
        html = render_batch_index_html(entries, title=title)
    else:
        html = render_batch_index_html(entries, title=title, backend_info=backend_info)
    index_path.write_text(html, encoding="utf-8")
    return index_path


__all__ = [
    "build_output_path",
    "build_run_output_dir",
    "write_batch_index",
    "write_report_outputs",
]

