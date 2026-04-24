"""Artifact and summary builders used by the service layer.

This module keeps HTML/CSV rendering and artifact assembly out of the main
orchestration flow so the evaluation logic stays readable.
"""
from __future__ import annotations

import json
from html import escape
from typing import Any, Callable


ArtifactPayload = dict[str, str]
ReportPayload = dict[str, Any]
IndexEntryBuilder = Callable[..., dict[str, Any]]
SingleReportRenderer = Callable[[ReportPayload], str]
BatchIndexRenderer = Callable[[list[dict[str, Any]], str, dict[str, Any] | None], str]


def build_artifact(name: str, content: str, media_type: str) -> ArtifactPayload:
    """Build the normalized artifact payload consumed by the storage layer."""
    return {"name": name, "content": content, "media_type": media_type}


def summarize_statuses(payloads: list[ReportPayload]) -> dict[str, int]:
    """Summarize completed vs parse-error counts for batch responses."""
    success_count = sum(1 for payload in payloads if payload.get("status") != "parse_error")
    return {
        "total": len(payloads),
        "completed": success_count,
        "parse_errors": len(payloads) - success_count,
    }


def build_mode_batch_result(
    *,
    evaluation_id: str,
    mode: str,
    batch_name: str | None,
    payloads: list[ReportPayload],
    single_report_renderer: SingleReportRenderer,
    batch_index_renderer: BatchIndexRenderer,
    index_entry_builder: IndexEntryBuilder,
    backend_info_extractor: Callable[[ReportPayload], dict[str, Any]],
) -> tuple[ReportPayload, list[ArtifactPayload]]:
    """Build batch result payload and artifacts for a single evaluation mode."""
    entries: list[dict[str, Any]] = []
    artifacts: list[ArtifactPayload] = []
    backend_info: dict[str, Any] | None = None
    items: list[dict[str, Any]] = []

    for index, payload in enumerate(payloads, start=1):
        item_name = payload.get("task_id") or f"item_{index}"
        slug = _slugify(item_name)
        json_name = f"items/{index:03d}-{slug}.json"
        html_name = f"items/{index:03d}-{slug}.html"
        artifacts.append(build_artifact(json_name, json.dumps(payload, ensure_ascii=False, indent=2), "application/json"))
        artifacts.append(build_artifact(html_name, single_report_renderer(payload), "text/html; charset=utf-8"))
        entries.append(
            index_entry_builder(
                payload,
                input_name=item_name,
                json_file=f"/api/v1/evaluations/{evaluation_id}/artifacts/{json_name}",
                html_file=f"/api/v1/evaluations/{evaluation_id}/artifacts/{html_name}",
            )
        )
        items.append({"name": item_name, "result": payload})
        if backend_info is None and payload.get("status") != "parse_error":
            backend_info = backend_info_extractor(payload)

    title = batch_name or ("多轮批量评测" if mode == "multi_turn" else "RAG 批量评测")
    artifacts.append(
        build_artifact(
            "index.html",
            batch_index_renderer(entries, title=title, backend_info=backend_info),
            "text/html; charset=utf-8",
        )
    )
    return {
        "mode": mode,
        "batch": True,
        "items": items,
        "summary": summarize_statuses(payloads),
    }, artifacts


def build_combined_single_artifacts(
    *,
    evaluation_id: str,
    multi_turn_payload: ReportPayload,
    rag_payload: ReportPayload,
    multi_turn_report_renderer: SingleReportRenderer,
    rag_report_renderer: SingleReportRenderer,
) -> list[ArtifactPayload]:
    """Build artifacts for a single combined evaluation response."""
    return [
        build_artifact("multi-turn-report.html", multi_turn_report_renderer(multi_turn_payload), "text/html; charset=utf-8"),
        build_artifact("rag-report.html", rag_report_renderer(rag_payload), "text/html; charset=utf-8"),
        build_artifact(
            "index.html",
            _render_combined_report_html(evaluation_id, multi_turn_payload, rag_payload),
            "text/html; charset=utf-8",
        ),
    ]


def build_combined_batch_result(
    *,
    evaluation_id: str,
    batch_name: str | None,
    items: list[ReportPayload],
) -> tuple[ReportPayload, list[ArtifactPayload]]:
    """Build the result payload and export artifacts for combined batch mode."""
    statuses: list[ReportPayload] = []
    for item in items:
        statuses.extend([item["multi_turn"], item["rag"]])

    result_payload = {
        "mode": "combined",
        "batch": True,
        "items": items,
        "summary": summarize_statuses(statuses),
    }
    export_json_name = "exports/summary.json"
    export_csv_name = "exports/summary.csv"
    artifacts = [
        build_artifact(export_json_name, json.dumps(items, ensure_ascii=False, indent=2), "application/json"),
        build_artifact(export_csv_name, _render_combined_batch_csv(items), "text/csv; charset=utf-8"),
        build_artifact(
            "index.html",
            _render_combined_batch_html(
                items,
                batch_name or "组合批量评估",
                export_json_url=f"/api/v1/evaluations/{evaluation_id}/artifacts/{export_json_name}",
                export_csv_url=f"/api/v1/evaluations/{evaluation_id}/artifacts/{export_csv_name}",
            ),
            "text/html; charset=utf-8",
        ),
    ]
    return result_payload, artifacts


def _render_combined_report_html(
    evaluation_id: str,
    multi_turn_payload: ReportPayload,
    rag_payload: ReportPayload,
) -> str:
    mt_link = f"/api/v1/evaluations/{evaluation_id}/artifacts/multi-turn-report.html"
    rag_link = f"/api/v1/evaluations/{evaluation_id}/artifacts/rag-report.html"
    return f"""<!DOCTYPE html>
<html lang=\"zh-CN\">
<head>
  <meta charset=\"utf-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>组合评测报告</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; background: #f8fafc; color: #0f172a; }}
    .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 20px; margin-bottom: 18px; }}
    .status {{ display: inline-block; padding: 4px 10px; border-radius: 999px; background: #dbeafe; color: #1d4ed8; font-weight: 700; }}
    a {{ color: #2563eb; text-decoration: none; }}
    ul {{ line-height: 1.8; }}
  </style>
</head>
<body>
  <div class=\"card\">
    <h1>组合评测报告</h1>
    <p>该结果同时包含多轮评测与 RAG 评测两部分。</p>
    <ul>
      <li>多轮状态：<span class=\"status\">{escape(str(multi_turn_payload.get('status', 'completed')))}</span></li>
      <li>RAG 状态：<span class=\"status\">{escape(str(rag_payload.get('status', 'completed')))}</span></li>
    </ul>
  </div>
  <div class=\"card\">
    <h2>子报告下载</h2>
    <ul>
      <li><a href=\"{escape(mt_link)}\">打开多轮 HTML 报告</a></li>
      <li><a href=\"{escape(rag_link)}\">打开 RAG HTML 报告</a></li>
    </ul>
  </div>
</body>
</html>"""


def _render_combined_batch_csv(items: list[ReportPayload]) -> str:
    rows = [["name", "status", "multi_turn_status", "multi_turn_task_id", "rag_status", "rag_task_id"]]
    for item in items:
        rows.append(
            [
                str(item.get("name", "")),
                str(item.get("status", "")),
                str(item.get("multi_turn_status", "")),
                str(item.get("multi_turn_task_id", "")),
                str(item.get("rag_status", "")),
                str(item.get("rag_task_id", "")),
            ]
        )
    return "\n".join(",".join('"' + cell.replace('"', '""') + '"' for cell in row) for row in rows)


def _render_combined_batch_html(
    items: list[ReportPayload],
    title: str,
    *,
    export_json_url: str | None = None,
    export_csv_url: str | None = None,
) -> str:
    total = len(items)
    completed = sum(1 for item in items if item.get("status") == "completed")
    partial = sum(1 for item in items if item.get("status") == "partial_success")
    failed = sum(1 for item in items if item.get("status") == "parse_error")
    mt_success = sum(1 for item in items if item.get("multi_turn_status") != "parse_error")
    rag_success = sum(1 for item in items if item.get("rag_status") != "parse_error")
    rows = []
    for item in items:
        mt_link = item.get("multi_turn_html")
        rag_link = item.get("rag_html")
        mt_task_id = item.get("multi_turn_task_id") or "-"
        rag_task_id = item.get("rag_task_id") or "-"
        rows.append(
            f"<tr data-status=\"{escape(str(item.get('status', '-')))}\">"
            f"<td>{escape(str(item.get('name', '-')))}</td>"
            f"<td>{escape(str(item.get('status', '-')))}</td>"
            f"<td>{escape(str(item.get('multi_turn_status', '-')))}</td>"
            f"<td>{escape(str(mt_task_id))}</td>"
            f"<td>{('<a href=\"' + escape(str(mt_link)) + '\">HTML</a>') if mt_link else '-'}</td>"
            f"<td>{escape(str(item.get('rag_status', '-')))}</td>"
            f"<td>{escape(str(rag_task_id))}</td>"
            f"<td>{('<a href=\"' + escape(str(rag_link)) + '\">HTML</a>') if rag_link else '-'}</td>"
            "</tr>"
        )
    return f"""<!DOCTYPE html>
<html lang=\"zh-CN\">
<head>
    <meta charset=\"utf-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
    <title>{escape(title)}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 32px; background: #f8fafc; color: #0f172a; }}
        .panel {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 20px; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 20px; }}
        .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 16px; }}
        .card .value {{ font-size: 30px; font-weight: 800; margin-top: 8px; }}
        .charts {{ display: grid; grid-template-columns: 1.2fr .8fr; gap: 16px; margin-bottom: 20px; }}
        .chart-card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 16px; }}
        .bar-group {{ display: grid; gap: 12px; }}
        .bar-row {{ display: grid; grid-template-columns: 120px 1fr 56px; gap: 12px; align-items: center; }}
        .bar-track {{ background: #e2e8f0; border-radius: 999px; overflow: hidden; height: 12px; }}
        .bar-fill {{ height: 12px; border-radius: 999px; }}
        .fill-completed {{ background: #10b981; }}
        .fill-partial {{ background: #f59e0b; }}
        .fill-failed {{ background: #ef4444; }}
        .fill-mt {{ background: #2563eb; }}
        .fill-rag {{ background: #7c3aed; }}
        .toolbar {{ display: flex; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 16px; flex-wrap: wrap; }}
        .toolbar-left, .toolbar-right {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
        .toolbar select, .toolbar input {{ padding: 10px 12px; border-radius: 10px; border: 1px solid #cbd5e1; background: #fff; min-width: 180px; }}
        .btn {{ display: inline-flex; align-items: center; justify-content: center; padding: 10px 14px; border-radius: 10px; border: 1px solid #cbd5e1; background: #fff; color: #0f172a; cursor: pointer; text-decoration: none; font-weight: 600; }}
        .btn-primary {{ background: #fee2e2; border-color: #fecaca; color: #b91c1c; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ border-bottom: 1px solid #e2e8f0; padding: 12px; text-align: left; }}
        th {{ white-space: nowrap; }}
        a {{ color: #2563eb; text-decoration: none; }}
    </style>
</head>
<body>
    <div class=\"panel\">
        <h1>{escape(title)}</h1>
        <div class=\"summary\">
            <div class=\"card\"><div>总条目</div><div class=\"value\">{total}</div></div>
            <div class=\"card\"><div>全部成功</div><div class=\"value\">{completed}</div></div>
            <div class=\"card\"><div>部分成功</div><div class=\"value\">{partial}</div></div>
            <div class=\"card\"><div>全部失败</div><div class=\"value\">{failed}</div></div>
        </div>
        <div class=\"charts\">
            <div class=\"chart-card\">
                <h2>状态统计图卡</h2>
                <div class=\"bar-group\">
                    <div class=\"bar-row\"><span>全部成功</span><div class=\"bar-track\"><div class=\"bar-fill fill-completed\" style=\"width:{(completed / total * 100) if total else 0:.2f}%\"></div></div><span>{completed}</span></div>
                    <div class=\"bar-row\"><span>部分成功</span><div class=\"bar-track\"><div class=\"bar-fill fill-partial\" style=\"width:{(partial / total * 100) if total else 0:.2f}%\"></div></div><span>{partial}</span></div>
                    <div class=\"bar-row\"><span>全部失败</span><div class=\"bar-track\"><div class=\"bar-fill fill-failed\" style=\"width:{(failed / total * 100) if total else 0:.2f}%\"></div></div><span>{failed}</span></div>
                </div>
            </div>
            <div class=\"chart-card\">
                <h2>子能力成功率</h2>
                <div class=\"bar-group\">
                    <div class=\"bar-row\"><span>多轮成功</span><div class=\"bar-track\"><div class=\"bar-fill fill-mt\" style=\"width:{(mt_success / total * 100) if total else 0:.2f}%\"></div></div><span>{mt_success}</span></div>
                    <div class=\"bar-row\"><span>RAG 成功</span><div class=\"bar-track\"><div class=\"bar-fill fill-rag\" style=\"width:{(rag_success / total * 100) if total else 0:.2f}%\"></div></div><span>{rag_success}</span></div>
                </div>
            </div>
        </div>
        <div class=\"toolbar\">
            <div class=\"toolbar-left\">
                <button class=\"btn btn-primary\" type=\"button\" onclick=\"showFailuresOnly()\">只看失败项</button>
                <button class=\"btn\" type=\"button\" onclick=\"resetFilters()\">重置筛选</button>
                <select id=\"statusFilter\">
                    <option value=\"all\">全部</option>
                    <option value=\"completed\">全部成功</option>
                    <option value=\"partial_success\">部分成功</option>
                    <option value=\"parse_error\">全部失败</option>
                </select>
            </div>
            <div class=\"toolbar-right\">
                <input id=\"searchInput\" type=\"search\" placeholder=\"输入任务名关键字\">
                {('<a class=\"btn\" href=\"' + escape(export_json_url) + '\">导出 JSON</a>') if export_json_url else ''}
                {('<a class=\"btn\" href=\"' + escape(export_csv_url) + '\">导出 CSV</a>') if export_csv_url else ''}
            </div>
        </div>
        <table>
            <thead><tr><th>任务</th><th>组合状态</th><th>多轮状态</th><th>多轮任务ID</th><th>多轮报告</th><th>RAG 状态</th><th>RAG 任务ID</th><th>RAG 报告</th></tr></thead>
            <tbody id=\"resultRows\">{''.join(rows)}</tbody>
        </table>
    </div>
    <script>
        const statusFilter = document.getElementById('statusFilter');
        const searchInput = document.getElementById('searchInput');
        const rows = Array.from(document.querySelectorAll('#resultRows tr'));

        function applyFilters() {{
            const wantedStatus = statusFilter.value;
            const keyword = searchInput.value.trim().toLowerCase();
            rows.forEach((row) => {{
                const cells = row.querySelectorAll('td');
                const name = (cells[0]?.textContent || '').toLowerCase();
                const status = row.getAttribute('data-status') || '';
                const statusMatch = wantedStatus === 'all' || status === wantedStatus;
                const keywordMatch = !keyword || name.includes(keyword);
                row.style.display = statusMatch && keywordMatch ? '' : 'none';
            }});
        }}

        function showFailuresOnly() {{
            statusFilter.value = 'all';
            const keyword = searchInput.value.trim().toLowerCase();
            rows.forEach((row) => {{
                const cells = row.querySelectorAll('td');
                const name = (cells[0]?.textContent || '').toLowerCase();
                const status = row.getAttribute('data-status') || '';
                const keywordMatch = !keyword || name.includes(keyword);
                row.style.display = status !== 'completed' && keywordMatch ? '' : 'none';
            }});
        }}

        function resetFilters() {{
            statusFilter.value = 'all';
            searchInput.value = '';
            applyFilters();
        }}

        statusFilter.addEventListener('change', applyFilters);
        searchInput.addEventListener('input', applyFilters);
    </script>
</body>
</html>"""


def _slugify(value: str) -> str:
    lowered = ''.join(ch.lower() if ch.isalnum() else '-' for ch in value).strip('-')
    return lowered or 'item'
