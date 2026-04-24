"""HTML rendering helpers for local evaluation reports."""
from __future__ import annotations

from html import escape
from typing import Any


def render_report_html(payload: dict[str, Any]) -> str:
    """Render a task-report payload or parse-error payload into readable HTML."""
    if payload.get("status") == "parse_error":
        return _render_parse_error_html(payload)
    return _render_task_report_html(payload)


def render_batch_index_html(
  entries: list[dict[str, Any]],
  title: str = "批量评估汇总",
  backend_info: dict[str, Any] | None = None,
) -> str:
    """Render an HTML summary page for a batch evaluation run."""
    total = len(entries)
    success_count = sum(1 for entry in entries if entry.get("status") == "success")
    error_count = total - success_count
    high_risk_count = sum(1 for entry in entries if entry.get("risk_level") in {"high", "critical"})
    resolved_backend = backend_info or {}

    cards = [
        _dashboard_card("总文件数", str(total), "本次批量评估扫描并处理的测试文件数量。"),
        _dashboard_card("成功评估", str(success_count), "成功生成 JSON 和 HTML 报告的文件数。"),
        _dashboard_card("解析失败", str(error_count), "输入文件无法进入评估流程的数量。"),
        _dashboard_card("高风险任务", str(high_risk_count), "存在明显风险或不及格指标的任务数。"),
    ]

    rows = []
    for entry in entries:
        status = entry.get("status", "unknown")
        risk_level = entry.get("risk_level", "neutral")
        rows.append(
            "<tr>"
            f"<td>{escape(str(entry.get('task_id', entry.get('input_name', '-'))))}</td>"
            f"<td><span class=\"chip {escape(risk_level)}\">{escape(str(entry.get('risk_label', '-')))}</span></td>"
            f"<td>{escape(str(entry.get('summary', '-')))}</td>"
            f"<td>{escape(str(entry.get('issue_count', 0)))}</td>"
            f"<td>{escape(str(entry.get('recommendation_count', 0)))}</td>"
            f"<td>{escape(str(status))}</td>"
            f"<td><a href=\"{escape(str(entry.get('html_file', '#')))}\">HTML</a> / <a href=\"{escape(str(entry.get('json_file', '#')))}\">JSON</a></td>"
            "</tr>"
        )

    focus_cards = []
    for entry in entries:
        if entry.get("risk_level") not in {"high", "critical"}:
            continue
        focus_cards.append(
            f'<div class="focus-card {escape(str(entry.get("risk_level", "high")))}">'
            f'<h3>{escape(str(entry.get("task_id", entry.get("input_name", "-"))))}</h3>'
            f'<p>{escape(str(entry.get("summary", "-")))}</p>'
            f'<p class="muted">问题数：{escape(str(entry.get("issue_count", 0)))}，建议数：{escape(str(entry.get("recommendation_count", 0)))}</p>'
            f'<a href="{escape(str(entry.get("html_file", "#")))}">打开报告</a>'
            "</div>"
        )

    focus_section = (
        '<section class="panel"><h2>重点风险任务</h2><div class="focus-grid">' + ''.join(focus_cards) + '</div></section>'
        if focus_cards
        else '<section class="panel"><h2>重点风险任务</h2><p class="muted">本次批量结果中没有检测到高风险任务。</p></section>'
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    {_base_styles()}
    .hero {{ background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 100%); color: #fff; }}
    .hero p {{ color: rgba(255,255,255,.84); }}
    .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-top: 18px; }}
    .dashboard-card {{ background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.14); border-radius: 16px; padding: 18px; }}
    .dashboard-card .label {{ font-size: 13px; color: rgba(255,255,255,.72); }}
    .dashboard-card .value {{ font-size: 34px; font-weight: 800; margin: 6px 0; }}
    .focus-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }}
    .focus-card {{ border-radius: 14px; padding: 16px; border: 1px solid var(--border); }}
    .focus-card.high {{ background: #fff7ed; border-color: #fdba74; }}
    .focus-card.critical {{ background: #fef2f2; border-color: #fca5a5; }}
  </style>
</head>
<body>
  <div class="container">
    <section class="hero panel">
      <h1>{escape(title)}</h1>
      <p>这是批量评估的总览页。你可以先看整体风险分布，再点击进入每个任务的详细 HTML 报告。</p>
      <div class="summary-grid">{''.join(cards)}</div>
    </section>
    {focus_section}
    <section class="panel">
      <h2>本批次模型与后端信息</h2>
      <div class="metric-list">
        <div class="metric-row"><strong>评估后端</strong> {escape(str(resolved_backend.get('backend_name') or '-'))}</div>
        <div class="metric-row"><strong>LLM 模型</strong> {escape(str(resolved_backend.get('llm_model') or '未配置'))}</div>
        <div class="metric-row"><strong>Embedding 模型</strong> {escape(str(resolved_backend.get('embedding_model') or '未使用'))}</div>
        <div class="metric-row"><strong>接口地址</strong> {escape(str(resolved_backend.get('api_base') or '未配置'))}</div>
      </div>
    </section>
    <section class="panel">
      <h2>任务清单</h2>
      <table>
        <thead>
          <tr>
            <th>任务</th>
            <th>风险等级</th>
            <th>结论摘要</th>
            <th>问题数</th>
            <th>建议数</th>
            <th>状态</th>
            <th>报告</th>
          </tr>
        </thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </section>
  </div>
</body>
</html>"""


def summarize_report_for_index(payload: dict[str, Any], *, input_name: str, json_file: str, html_file: str) -> dict[str, Any]:
    """Build a compact summary row for the batch index page."""
    if payload.get("status") == "parse_error":
        return {
            "input_name": input_name,
            "task_id": input_name,
            "status": "parse_error",
            "risk_level": "critical",
            "risk_label": "解析失败",
            "summary": payload.get("reason", "输入文件无法解析"),
            "issue_count": 1,
            "recommendation_count": 0,
            "json_file": json_file,
            "html_file": html_file,
        }

    grades = payload.get("grades", {})
    issues = payload.get("issues", [])
    recommendations = payload.get("recommendations", [])
    risk_level, risk_label = _detect_risk(grades, issues)
    summary = _build_summary_text(payload, risk_label)
    return {
        "input_name": input_name,
        "task_id": payload.get("task_id", input_name),
        "status": "success",
        "risk_level": risk_level,
        "risk_label": risk_label,
        "summary": summary,
        "issue_count": len(issues),
        "recommendation_count": len(recommendations),
        "json_file": json_file,
        "html_file": html_file,
    }


def _render_task_report_html(report: dict[str, Any]) -> str:
    task_id = str(report.get("task_id", "未知任务"))
    grades = report.get("grades", {})
    issues = report.get("issues", [])
    recommendations = report.get("recommendations", [])
    turn_level = report.get("turn_level", {})
    dialog_level = report.get("dialog_level", {})
    task_level = report.get("task_level", {})
    risk_level, risk_label = _detect_risk(grades, issues)
    summary_text = _build_summary_text(report, risk_label)
    backend_info = {
      "backend_name": report.get("backend_name"),
      "llm_model": report.get("llm_model"),
      "embedding_model": report.get("embedding_model"),
      "api_base": report.get("api_base"),
    }

    summary_cards = [
        _metric_card(
        "Turn Relevancy",
        _value_or_placeholder(turn_level.get("turn_relevancy"), "score", percentage=True),
        "表示每轮 assistant 回复是否紧扣当前对话目标。",
        tone=_metric_tone_by_grade(grades.get("turn_relevancy", {}).get("grade")),
        ),
        _metric_card(
        "Knowledge Retention",
        _value_or_placeholder(dialog_level.get("knowledge_retention"), "score", percentage=True),
        "表示系统是否持续记住前文已提到的关键信息。",
        tone=_metric_tone_by_grade(grades.get("knowledge_retention", {}).get("grade")),
        ),
        _metric_card(
        "Turn Faithfulness",
        _value_or_placeholder(turn_level.get("turn_faithfulness"), "score", percentage=True),
        "表示回复是否忠实于参考内容或检索上下文。",
        tone=_metric_tone_by_grade(grades.get("turn_faithfulness", {}).get("grade")),
        ),
        _metric_card(
        "Conversation Completeness",
        _value_or_placeholder(task_level.get("conversation_completeness"), "score", percentage=True),
        "表示对话是否真正达到 expected_outcome。",
        tone=_metric_tone_by_grade(grades.get("conversation_completeness", {}).get("grade")),
        ),
    ]

    risk_banner = f"""
    <section class="risk-banner {escape(risk_level)}">
      <div>
        <div class="eyebrow">风险提示</div>
        <h2>{escape(risk_label)}</h2>
        <p>{escape(summary_text)}</p>
      </div>
    </section>
    """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(task_id)} - 评估报告</title>
  <style>
    {_base_styles()}
    .hero {{ background: linear-gradient(135deg, #111827 0%, #1d4ed8 50%, #0ea5e9 100%); color: #fff; }}
    .hero p {{ color: rgba(255,255,255,.84); }}
    .hero-top {{ display: flex; justify-content: space-between; gap: 20px; align-items: flex-start; }}
    .title-block {{ max-width: 760px; }}
    .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-top: 18px; }}
    .hero .metric-card {{ color: #0f172a; box-shadow: 0 16px 30px rgba(15,23,42,.18); }}
    .hero .metric-card .label {{ color: #334155; font-weight: 700; }}
    .hero .metric-card .value {{ color: #0f172a; text-shadow: none; }}
    .hero .metric-card.good .value {{ color: #166534; }}
    .hero .metric-card.warning .value {{ color: #b45309; }}
    .hero .metric-card.critical .value {{ color: #b91c1c; }}
    .hero .metric-card .muted {{ color: #334155; }}
    .hero code {{
      background: rgba(255, 255, 255, 0.92);
      color: #b91c1c;
      border: 1px solid rgba(248, 113, 113, 0.75);
      font-weight: 800;
      padding: 2px 8px;
    }}
    .risk-banner {{ display: flex; align-items: center; gap: 16px; border-left: 8px solid; padding: 20px 22px; border-radius: 16px; margin-top: 20px; box-shadow: 0 10px 24px rgba(15,23,42,.06); }}
    .risk-banner.low {{ background: #eff6ff; border-color: #3b82f6; }}
    .risk-banner.medium {{ background: #fffbeb; border-color: #f59e0b; }}
    .risk-banner.high {{ background: #fff7ed; border-color: #ea580c; }}
    .risk-banner.critical {{ background: #fef2f2; border-color: #dc2626; }}
    .eyebrow {{ text-transform: uppercase; letter-spacing: .08em; font-size: 12px; color: var(--muted); font-weight: 700; }}
    .section-title {{ display: flex; align-items: center; justify-content: space-between; gap: 14px; }}
    .section-title .desc {{ color: var(--muted); font-size: 14px; }}
    .section.turn {{ border-top: 6px solid #2563eb; }}
    .section.dialog {{ border-top: 6px solid #ea580c; }}
    .section.task {{ border-top: 6px solid #059669; }}
  </style>
</head>
<body>
  <div class="container">
    <section class="hero panel">
      <div class="hero-top">
        <div class="title-block">
          <div class="eyebrow">本地评估工具 / 单任务报告</div>
          <h1>评估报告：{escape(task_id)}</h1>
          <p>这份 HTML 报告重点解释“结果意味着什么”。一般来说，比例型指标越高越好；如果出现 <code>fail</code>、严重问题或高风险提示，表示该项值得优先关注。</p>
        </div>
        <div>
          <span class="chip {escape(risk_level)}">{escape(risk_label)}</span>
        </div>
      </div>
      <div class="summary-grid">{''.join(summary_cards)}</div>
    </section>

    {risk_banner}

    <section class="panel">
      <div class="section-title">
        <h2>模型与后端信息</h2>
        <div class="desc">所有需要 LLM 判分的指标都通过这里配置的评估模型完成。</div>
      </div>
      <div class="metric-list">
        <div class="metric-row"><div><strong>评估后端</strong> {escape(str(backend_info.get('backend_name') or '-'))}</div></div>
        <div class="metric-row"><div><strong>LLM 模型</strong> {escape(str(backend_info.get('llm_model') or '未配置'))}</div></div>
        <div class="metric-row"><div><strong>Embedding 模型</strong> {escape(str(backend_info.get('embedding_model') or '未使用'))}</div></div>
        <div class="metric-row"><div><strong>接口地址</strong> {escape(str(backend_info.get('api_base') or '未配置'))}</div></div>
      </div>
    </section>

    <section class="panel">
      <div class="section-title">
        <h2>等级概览</h2>
        <div class="desc">等级越低，越说明该项存在维护或稳定性风险。</div>
      </div>
      {_render_grades_table(grades)}
    </section>

    <section class="panel section turn">
      <div class="section-title">
        <h2>轮次级结果</h2>
        <div class="desc">关注单轮理解、信息提取和回复质量。</div>
      </div>
      {_render_turn_level(turn_level)}
    </section>

    <section class="panel section dialog">
      <div class="section-title">
        <h2>对话级结果</h2>
        <div class="desc">关注上下文状态维护、流程推进和异常场景处理。</div>
      </div>
      {_render_dialog_level(dialog_level)}
    </section>

    <section class="panel section task">
      <div class="section-title">
        <h2>任务级结果</h2>
        <div class="desc">关注任务是否达成、是否高效、用户是否满意。</div>
      </div>
      {_render_task_level(task_level)}
    </section>

    <section class="panel two-col">
      <div>
        <h2>问题说明</h2>
        {_render_issues(issues)}
      </div>
      <div>
        <h2>建议</h2>
        {_render_recommendations(recommendations)}
      </div>
    </section>
  </div>
</body>
</html>"""


def _render_parse_error_html(payload: dict[str, Any]) -> str:
    input_file = escape(str(payload.get("input_file", "未知文件")))
    reason = escape(str(payload.get("reason", "未知错误")))
    position = escape(str(payload.get("position") or "未提供位置"))
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>解析失败报告</title>
  <style>
    {_base_styles()}
    body {{ background: #fff7f7; }}
    .panel {{ max-width: 800px; margin: 40px auto; }}
  </style>
</head>
<body>
  <div class="container">
    <section class="panel">
      <div class="risk-banner critical">
        <div>
          <div class="eyebrow">风险提示</div>
          <h2>评估失败：输入文件无法解析</h2>
          <p>这表示输入 JSON 格式有误或缺少必需字段，评估流程尚未开始。</p>
        </div>
      </div>
      <div class="metric-list" style="margin-top:16px;">
        <div class="metric-row"><div><strong>输入文件</strong> {input_file}</div></div>
        <div class="metric-row"><div><strong>错误原因</strong> {reason}</div></div>
        <div class="metric-row"><div><strong>错误位置</strong> {position}</div></div>
      </div>
    </section>
  </div>
</body>
</html>"""


def _base_styles() -> str:
    return """
    :root {
      --bg: #f5f7fb;
      --panel: #ffffff;
      --text: #1f2937;
      --muted: #6b7280;
      --border: #e5e7eb;
    }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: "Segoe UI", Arial, sans-serif; background: var(--bg); color: var(--text); }
    a { color: #2563eb; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .container { max-width: 1220px; margin: 0 auto; padding: 24px; }
    .panel { background: var(--panel); border: 1px solid var(--border); border-radius: 18px; box-shadow: 0 12px 30px rgba(15,23,42,.06); padding: 22px; margin-top: 20px; }
    h1, h2, h3 { margin-top: 0; }
    h1 { font-size: 30px; }
    h2 { font-size: 24px; margin-bottom: 14px; }
    h3 { font-size: 18px; margin-bottom: 10px; }
    p { line-height: 1.65; }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    .metric-list { display: grid; gap: 12px; }
    .metric-row { padding: 14px; border: 1px solid var(--border); border-radius: 12px; background: #fafafa; }
    .metric-row strong { display: inline-block; min-width: 180px; }
    .muted { color: var(--muted); }
    .chip, .badge { display: inline-block; padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: .03em; }
    .chip.low, .badge.good { background: #dbeafe; color: #1d4ed8; }
    .chip.medium, .badge.pass { background: #fef3c7; color: #b45309; }
    .chip.high { background: #ffedd5; color: #c2410c; }
    .chip.critical, .badge.fail { background: #fee2e2; color: #b91c1c; }
    .badge.excellent { background: #dcfce7; color: #166534; }
    .issue { padding: 14px; border-radius: 12px; margin-bottom: 12px; border: 1px solid var(--border); }
    .issue.critical { background: #fef2f2; border-color: #fecaca; }
    .issue.warning { background: #fffbeb; border-color: #fde68a; }
    .issue.info { background: #eff6ff; border-color: #bfdbfe; }
    .metric-card { padding: 18px; border-radius: 16px; border: 1px solid var(--border); background: #fff; box-shadow: inset 0 1px 0 rgba(255,255,255,.7); position: relative; overflow: hidden; }
    .metric-card::before { content: ""; position: absolute; left: 0; top: 0; width: 100%; height: 5px; background: #60a5fa; }
    .metric-card.good { background: linear-gradient(180deg, #f0fdf4 0%, #ffffff 100%); border-color: #86efac; }
    .metric-card.good::before { background: linear-gradient(90deg, #22c55e 0%, #16a34a 100%); }
    .metric-card.warning { background: linear-gradient(180deg, #fffbeb 0%, #ffffff 100%); border-color: #fcd34d; }
    .metric-card.warning::before { background: linear-gradient(90deg, #f59e0b 0%, #d97706 100%); }
    .metric-card.critical { background: linear-gradient(180deg, #fef2f2 0%, #ffffff 100%); border-color: #fca5a5; }
    .metric-card.critical::before { background: linear-gradient(90deg, #ef4444 0%, #dc2626 100%); }
    .metric-card.neutral { background: linear-gradient(180deg, #eff6ff 0%, #ffffff 100%); border-color: #93c5fd; }
    .metric-card.neutral::before { background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%); }
    .metric-card .label { color: var(--muted); font-size: 13px; margin-bottom: 8px; }
    .metric-card .value { font-size: 30px; font-weight: 800; margin-bottom: 8px; color: #0f172a; }
    table { width: 100%; border-collapse: collapse; overflow: hidden; border-radius: 14px; }
    th, td { padding: 12px 14px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
    th { background: #f8fafc; }
    ul { margin: 8px 0 0 20px; }
    code { background: #eef2ff; padding: 2px 6px; border-radius: 6px; }
    .risk-banner { display: flex; align-items: center; gap: 16px; border-left: 8px solid; padding: 20px 22px; border-radius: 16px; margin-top: 20px; box-shadow: 0 10px 24px rgba(15,23,42,.06); }
    .risk-banner.low { background: #eff6ff; border-color: #3b82f6; }
    .risk-banner.medium { background: #fffbeb; border-color: #f59e0b; }
    .risk-banner.high { background: #fff7ed; border-color: #ea580c; }
    .risk-banner.critical { background: #fef2f2; border-color: #dc2626; }
    .risk-banner h2 { margin-bottom: 8px; }
    .risk-banner p { margin: 0; font-size: 16px; }
    .eyebrow { text-transform: uppercase; letter-spacing: .08em; font-size: 12px; color: var(--muted); font-weight: 700; }
    @media (max-width: 900px) {
      .two-col { grid-template-columns: 1fr; }
      .metric-row strong { min-width: 120px; }
    }
    """


def _metric_card(title: str, value: str, meaning: str, *, tone: str = "neutral") -> str:
    return (
        f'<div class="metric-card {escape(tone)}">'
        f'<div class="label">{escape(title)}</div>'
        f'<div class="value">{escape(value)}</div>'
        f'<div class="muted">{escape(meaning)}</div>'
        '</div>'
    )


def _dashboard_card(title: str, value: str, meaning: str) -> str:
    return (
        '<div class="dashboard-card">'
        f'<div class="label">{escape(title)}</div>'
        f'<div class="value">{escape(value)}</div>'
        f'<div>{escape(meaning)}</div>'
        '</div>'
    )


def _render_grades_table(grades: dict[str, Any]) -> str:
    if not grades:
        return '<p class="muted">没有可用的等级信息。</p>'
    rows = []
    for metric_name, grade_info in grades.items():
        grade = str(grade_info.get("grade", "-")).lower()
        thresholds = grade_info.get("thresholds", {})
        rows.append(
            "<tr>"
            f"<td>{escape(metric_name)}</td>"
            f"<td><span class=\"badge {escape(grade)}\">{escape(grade)}</span></td>"
            f"<td>{escape(_format_number(grade_info.get('value')))}</td>"
            f"<td>pass ≥ {escape(_format_number(thresholds.get('pass_')))} / good ≥ {escape(_format_number(thresholds.get('good')))} / excellent ≥ {escape(_format_number(thresholds.get('excellent')))}</td>"
            "</tr>"
        )
    return "<table><thead><tr><th>指标</th><th>等级</th><th>得分</th><th>阈值说明</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"


def _render_turn_level(turn_level: dict[str, Any]) -> str:
    intent = turn_level.get("intent_accuracy")
    slot = turn_level.get("slot_filling")
    reply = turn_level.get("reply_quality")
    relevancy = turn_level.get("turn_relevancy")
    faithfulness = turn_level.get("turn_faithfulness")
    sections = [_render_metric_list([
        ("Turn Relevancy", _value_or_placeholder(relevancy, "score", percentage=True), "表示 assistant 回复是否与当前目标相关。"),
        ("相关回复轮数", _format_number(relevancy.get("relevant_turns")) if relevancy else "未评估", "表示被判定为相关的 assistant 轮次数量。"),
        ("Turn Faithfulness", _value_or_placeholder(faithfulness, "score", percentage=True), "表示回复是否贴合 reference_content 或 retrieval_context。"),
        ("有依据轮数", _format_number(faithfulness.get("grounded_turns")) if faithfulness else "未评估", "表示有显式依据支撑的回复轮次数量。"),
        ("意图识别准确率", _value_or_placeholder(intent, "accuracy", percentage=True), "表示意图判断正确的比例。"),
        ("意图识别错误数", str(len(intent.get("errors", []))) if intent else "未评估", "表示识别错的轮次数量。"),
        ("槽位填充率", _value_or_placeholder(slot, "fill_rate", percentage=True), "表示必需信息收集完成的比例。"),
        ("槽位准确率", _value_or_placeholder(slot, "accuracy_rate", percentage=True), "表示已收集信息中值也正确的比例。"),
        ("回复相关性", _value_or_placeholder(reply, "relevance", percentage=True), "表示回复与上下文是否相关。"),
        ("回复忠实度", _value_or_placeholder(reply, "faithfulness", percentage=True), "表示回复是否贴合参考内容。"),
        ("响应延迟", _format_latency(reply.get("latency_ms")) if reply else "未评估", "表示系统回复速度。"),
    ])]
    if relevancy and relevancy.get("details"):
        rows = []
        for detail in relevancy["details"]:
            rows.append(
                "<tr>"
                f"<td>{escape(str(detail.get('turn_id', '-')))}</td>"
                f"<td>{escape(_format_number(detail.get('score'), percentage=True))}</td>"
                f"<td>{escape(_format_bool(detail.get('passed')))}</td>"
                f"<td>{escape(str(detail.get('reason', '-')))}</td>"
                "</tr>"
            )
        sections.append(
            "<h3>Turn Relevancy 明细</h3>"
            "<table><thead><tr><th>轮次</th><th>得分</th><th>是否相关</th><th>说明</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table>"
        )
    if faithfulness and faithfulness.get("details"):
        rows = []
        for detail in faithfulness["details"]:
            rows.append(
                "<tr>"
                f"<td>{escape(str(detail.get('turn_id', '-')))}</td>"
                f"<td>{escape(_format_number(detail.get('score'), percentage=True))}</td>"
                f"<td>{escape(_format_bool(detail.get('grounded')))}</td>"
                f"<td>{escape(str(detail.get('reason', '-')))}</td>"
                "</tr>"
            )
        sections.append(
            "<h3>Turn Faithfulness 明细</h3>"
            "<table><thead><tr><th>轮次</th><th>得分</th><th>是否有依据</th><th>说明</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table>"
        )
    return "".join(sections)


def _render_dialog_level(dialog_level: dict[str, Any]) -> str:
    dst = dialog_level.get("dst")
    flow = dialog_level.get("flow_correctness")
    exception_handling = dialog_level.get("exception_handling")
    retention = dialog_level.get("knowledge_retention")
    contextual_relevancy = dialog_level.get("contextual_relevancy")
    sections = [
        _render_metric_list([
            ("Knowledge Retention", _value_or_placeholder(retention, "score", percentage=True), "表示是否记住了前文提到的重要信息。"),
            ("已保留记忆项", _format_number(retention.get("retained_items")) if retention else "未评估", "表示后续轮次仍被正确引用的记忆项数量。"),
            ("Contextual Relevancy", _value_or_placeholder(contextual_relevancy, "score", percentage=True), "表示 retrieval_context 与当前问题的匹配度。"),
            ("相关上下文数", _format_number(contextual_relevancy.get("relevant_contexts")) if contextual_relevancy else "未评估", "表示被判定为相关的上下文条数。"),
            ("DST 准确率", _value_or_placeholder(dst, "accuracy", percentage=True), "表示多轮状态维护是否稳定。"),
            ("状态异常数", str(len(dst.get("anomalies", []))) if dst else "未评估", "表示检测到的信息丢失、混淆、回退等问题数量。"),
            ("流程顺序正确", _format_bool(flow.get("order_correct")) if flow else "未评估", "表示业务步骤出现顺序是否正确。"),
            ("结束条件满足", _format_bool(flow.get("end_condition_met")) if flow else "未评估", "表示流程是否走到预期结束。"),
            ("必需步骤完成度", _value_or_placeholder(flow, "required_steps_completion", percentage=True), "表示关键流程步骤是否覆盖完整。"),
            ("异常处理覆盖率", _value_or_placeholder(exception_handling, "coverage_rate", percentage=True), "表示异常场景是否被正确处理。"),
        ])
    ]

    if retention and retention.get("details"):
        items = "".join(
            f"<li>{escape(str(item.get('item', '-')))}：{escape('已保留' if item.get('retained') else '未保留')}"
            f"{'' if item.get('evidence_turn_id') is None else '（证据轮次 ' + escape(str(item.get('evidence_turn_id'))) + '）'}"
            f"{'' if not item.get('evidence_text') else '；证据：' + escape(str(item.get('evidence_text')))}"
            f"{'' if not item.get('reason') else '；说明：' + escape(str(item.get('reason')))}</li>"
            for item in retention["details"]
        )
        sections.append(f"<h3>记忆项明细</h3><ul>{items}</ul>")

    if contextual_relevancy and contextual_relevancy.get("details"):
        rows = []
        for detail in contextual_relevancy["details"]:
            rows.append(
                "<tr>"
                f"<td>{escape(str(detail.get('turn_id', '-')))}</td>"
                f"<td>{escape(str(detail.get('context', '-')))}</td>"
                f"<td>{escape(_format_number(detail.get('score'), percentage=True))}</td>"
                f"<td>{escape(_format_bool(detail.get('relevant')))}</td>"
                "</tr>"
            )
        sections.append(
            "<h3>Contextual Relevancy 明细</h3>"
            "<table><thead><tr><th>轮次</th><th>上下文</th><th>得分</th><th>是否相关</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table>"
        )

    if dst and dst.get("anomalies"):
        items = "".join(
            f"<li><strong>{escape(str(item.get('type', '-')))}</strong>：{escape(str(item.get('description', '-')))}</li>"
            for item in dst["anomalies"]
        )
        sections.append(f"<h3>状态异常</h3><ul>{items}</ul>")

    checkpoint_details = dst.get("checkpoint_details", []) if dst else []
    if checkpoint_details:
        rows = []
        for detail in checkpoint_details:
            rows.append(
                "<tr>"
                f"<td>{escape(str(detail.get('checkpoint_id', '-')))}</td>"
                f"<td>{escape(_format_bool(detail.get('passed')))}</td>"
                f"<td><code>{escape(str(detail.get('expected_state', {})))}</code></td>"
                f"<td><code>{escape(str(detail.get('actual_state', {})))}</code></td>"
                "</tr>"
            )
        sections.append(
            "<h3>检查点详情</h3>"
            "<table><thead><tr><th>检查点</th><th>是否通过</th><th>预期状态</th><th>实际状态</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table>"
        )

    if flow and flow.get("redundant_turns"):
        turns = ", ".join(str(turn_id) for turn_id in flow["redundant_turns"])
        sections.append(f"<h3>冗余轮次</h3><p>以下轮次被识别为重复追问或重复步骤：{escape(turns)}</p>")
    if flow and flow.get("missing_steps"):
        items = "".join(f"<li>{escape(str(item))}</li>" for item in flow["missing_steps"])
        sections.append(f"<h3>缺失步骤</h3><ul>{items}</ul>")
    return "".join(sections)


def _render_task_level(task_level: dict[str, Any]) -> str:
    conversation_completeness = task_level.get("conversation_completeness")
    completion = task_level.get("completion_rate")
    efficiency = task_level.get("efficiency")
    csat = task_level.get("csat")
    content = _render_metric_list([
        ("Conversation Completeness", _value_or_placeholder(conversation_completeness, "score", percentage=True), "表示对话是否真正达到 expected_outcome。"),
        ("目标已达成", _format_bool(conversation_completeness.get("completed")) if conversation_completeness else "未评估", "若为否，说明对话虽结束但目标未闭环。"),
        ("任务完成率", _value_or_placeholder(completion, "completion_rate", percentage=True), "表示目标任务最终是否完成。"),
        ("对话效率", _value_or_placeholder(efficiency, "efficiency", percentage=True), "表示实际轮数是否接近理想最少轮数。"),
        ("需要优化", _format_bool(efficiency.get("needs_optimization")) if efficiency else "未评估", "若为是，通常说明轮次偏多。"),
        ("CSAT 综合分", _value_or_placeholder(csat, "composite_score"), "表示用户满意度综合评分，通常越高越好。"),
    ])
    if conversation_completeness and (conversation_completeness.get("matched_signals") or conversation_completeness.get("missing_signals")):
        matched = "、".join(str(item) for item in conversation_completeness.get("matched_signals", [])) or "无"
        missing = "、".join(str(item) for item in conversation_completeness.get("missing_signals", [])) or "无"
        content += (
            "<h3>目标达成信号</h3>"
            f'<div class="metric-list"><div class="metric-row"><div><strong>已覆盖</strong> {escape(matched)}</div></div>'
            f'<div class="metric-row"><div><strong>缺失</strong> {escape(missing)}</div></div></div>'
        )
    if csat and csat.get("clamp_warnings"):
        items = "".join(f"<li>{escape(str(item))}</li>" for item in csat["clamp_warnings"])
        content += f"<h3>CSAT 提示</h3><ul>{items}</ul>"
    return content


def _render_metric_list(items: list[tuple[str, str, str]]) -> str:
    rows = []
    for name, value, meaning in items:
        rows.append(
            '<div class="metric-row">'
            f'<div><strong>{escape(name)}</strong> {escape(value)}</div>'
            f'<div class="muted">{escape(meaning)}</div>'
            '</div>'
        )
    return '<div class="metric-list">' + ''.join(rows) + '</div>'


def _render_issues(issues: list[dict[str, Any]]) -> str:
    if not issues:
        return '<p class="muted">没有检测到需要特别提醒的问题。</p>'
    parts = []
    for issue in issues:
        severity = str(issue.get("severity", "info"))
        parts.append(
            f'<div class="issue {escape(severity)}">'
            f'<strong>{escape(str(issue.get("category", "-")))}</strong><br>'
            f'{escape(str(issue.get("description", "-")))}'
            '</div>'
        )
    return ''.join(parts)


def _render_recommendations(recommendations: list[str]) -> str:
    if not recommendations:
        return '<p class="muted">当前没有额外的优化建议。</p>'
    items = ''.join(f'<li>{escape(item)}</li>' for item in recommendations)
    return f'<ul>{items}</ul>'


def _detect_risk(grades: dict[str, Any], issues: list[dict[str, Any]]) -> tuple[str, str]:
    if any(str(issue.get("severity")) == "critical" for issue in issues):
        return "critical", "高风险：存在严重问题"
    if any(str(grade.get("grade")) == "fail" for grade in grades.values()):
        return "critical", "高风险：存在不及格指标"
    if any(str(issue.get("severity")) == "warning" for issue in issues):
        return "high", "中高风险：存在边缘指标"
    if any(str(grade.get("grade")) == "pass" for grade in grades.values()):
        return "medium", "中等风险：结果可用但不稳"
    return "low", "低风险：整体表现稳定"


def _build_summary_text(report: dict[str, Any], risk_label: str) -> str:
    grades = report.get("grades", {})
    task_completion = report.get("task_level", {}).get("completion_rate", {})
    conversation_completeness = report.get("task_level", {}).get("conversation_completeness", {})
    dst_grade = grades.get("dst_accuracy", {}).get("grade")
    completion_rate = task_completion.get("completion_rate")
    completeness_score = conversation_completeness.get("score")

    if dst_grade == "fail" and completion_rate == 1.0:
        return "任务表面完成，但状态跟踪能力较弱，复杂场景下容易出错。"
    if completeness_score is not None and completeness_score < 0.7:
        return "对话没有稳定达到 expected_outcome，建议优先查看收尾与闭环能力。"
    if completion_rate is not None and completion_rate < 1.0:
        return "任务完成率不足，说明业务目标并未稳定达成。"
    if risk_label.startswith("低风险"):
        return "整体表现稳定，当前没有明显高优先级风险。"
    return "当前结果存在值得关注的风险项，建议优先查看问题说明和建议。"


def _metric_tone_by_grade(grade: Any) -> str:
    grade_text = str(grade or "").lower()
    if grade_text in {"excellent", "good"}:
        return "good"
    if grade_text == "pass":
        return "warning"
    if grade_text == "fail":
        return "critical"
    return "neutral"


def _value_or_placeholder(data: dict[str, Any] | None, key: str, *, percentage: bool = False) -> str:
    if not data:
        return "未评估"
    return _format_number(data.get(key), percentage=percentage)


def _format_number(value: Any, *, percentage: bool = False) -> str:
    if value is None:
        return "未评估"
    if isinstance(value, bool):
        return _format_bool(value)
    if isinstance(value, int):
        return f"{value}"
    if isinstance(value, float):
        if percentage and 0.0 <= value <= 1.0:
            return f"{value * 100:.1f}%"
        return f"{value:.2f}"
    return str(value)


def _format_bool(value: Any) -> str:
    return "是" if bool(value) else "否"


def _format_latency(value: Any) -> str:
    if value is None:
        return "未评估"
    if isinstance(value, (int, float)):
        return f"{value:.1f} ms"
    return str(value)


__all__ = ["render_batch_index_html", "render_report_html", "summarize_report_for_index"]
