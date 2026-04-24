"""HTML rendering helpers for RAG evaluation reports."""
from __future__ import annotations

from html import escape
from typing import Any


def render_report_html(payload: dict[str, Any]) -> str:
    if payload.get("status") == "parse_error":
        return _render_parse_error_html(payload)
    return _render_task_report_html(payload)


def render_batch_index_html(
    entries: list[dict[str, Any]],
    title: str = "RAG 批量评估汇总",
    backend_info: dict[str, Any] | None = None,
) -> str:
    total = len(entries)
    success_count = sum(1 for entry in entries if entry.get("status") == "success")
    high_risk_count = sum(1 for entry in entries if entry.get("risk_level") in {"high", "critical"})
    resolved_backend = backend_info or {}
    success_entries = [entry for entry in entries if entry.get("status") == "success"]
    avg_faithfulness = _average_metric(success_entries, "faithfulness_score")
    avg_relevance = _average_metric(success_entries, "answer_relevance_score")
    avg_correctness = _average_metric(success_entries, "answer_correctness_score")

    rows = []
    for entry in entries:
        rows.append(
            "<tr>"
            f"<td>{escape(str(entry.get('task_id', '-')))}</td>"
            f"<td><span class=\"chip {escape(str(entry.get('risk_level', 'low')))}\">{escape(str(entry.get('risk_label', '-')))}</span></td>"
            f"<td>{escape(str(entry.get('summary', '-')))}</td>"
        f"<td>{escape(_format_decimal_score(entry.get('faithfulness_score')))}</td>"
        f"<td>{escape(_format_decimal_score(entry.get('answer_relevance_score')))}</td>"
        f"<td>{escape(_format_decimal_score(entry.get('answer_correctness_score')))}</td>"
            f"<td>{escape(str(entry.get('issue_count', 0)))}</td>"
            f"<td><a href=\"{escape(str(entry.get('html_file', '#')))}\">HTML</a> / <a href=\"{escape(str(entry.get('json_file', '#')))}\">JSON</a></td>"
            "</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>{_base_styles()}</style>
</head>
<body>
  <div class="container">
    <section class="panel hero">
      <div class="eyebrow">RAG 评估工具 / 批量总览</div>
      <h1>{escape(title)}</h1>
      <p>先看整体风险分布，再点击进入单任务详细报告。</p>
      <div class="summary-grid batch-summary-grid">
        {_metric_card('总任务数', str(total), '本次运行中评估的样例数量。', tone='neutral')}
        {_metric_card('成功评估', str(success_count), '成功生成 JSON / HTML 的样例数。', tone='good')}
        {_metric_card('高风险任务', str(high_risk_count), '包含 fail 或严重问题的任务数。', tone='critical' if high_risk_count else 'good')}
        {_metric_card('平均 Faithfulness', _format_decimal_score(avg_faithfulness), '本批次答案忠实于检索上下文的平均表现。', tone='neutral')}
        {_metric_card('平均 Relevance', _format_decimal_score(avg_relevance), '本批次答案切题程度的平均表现。', tone='neutral')}
        {_metric_card('平均 Correctness', _format_decimal_score(avg_correctness), '本批次答案与标准答案一致性的平均表现。', tone='neutral')}
      </div>
    </section>
    <section class="panel section purple">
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
        <thead><tr><th>任务</th><th>风险等级</th><th>结论摘要</th><th>Faithfulness</th><th>Relevance</th><th>Correctness</th><th>问题数</th><th>报告</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </section>
  </div>
</body>
</html>"""


def summarize_report_for_index(payload: dict[str, Any], *, input_name: str, json_file: str, html_file: str) -> dict[str, Any]:
    if payload.get("status") == "parse_error":
        return {
            "input_name": input_name,
            "task_id": input_name,
            "status": "parse_error",
            "risk_level": "critical",
            "risk_label": "解析失败",
            "summary": payload.get("reason", "输入文件无法解析"),
            "issue_count": 1,
            "json_file": json_file,
            "html_file": html_file,
        }

    grades = payload.get("grades", {})
    issues = payload.get("issues", [])
    risk_level, risk_label = _detect_risk(grades, issues)
    return {
        "input_name": input_name,
        "task_id": payload.get("task_id", input_name),
        "status": "success",
        "faithfulness_score": payload.get("metrics", {}).get("faithfulness", {}).get("score"),
        "answer_relevance_score": payload.get("metrics", {}).get("answer_relevance", {}).get("score"),
        "answer_correctness_score": payload.get("metrics", {}).get("answer_correctness", {}).get("score"),
        "risk_level": risk_level,
        "risk_label": risk_label,
        "summary": _summary_text(payload, risk_label),
        "issue_count": len(issues),
        "json_file": json_file,
        "html_file": html_file,
    }


def _render_task_report_html(report: dict[str, Any]) -> str:
    metrics = report.get("metrics", {})
    grades = report.get("grades", {})
    issues = report.get("issues", [])
    recommendations = report.get("recommendations", [])
    risk_level, risk_label = _detect_risk(grades, issues)

    faithfulness = metrics.get("faithfulness", {})
    relevance = metrics.get("answer_relevance", {})
    context_precision = metrics.get("context_precision", {})
    context_recall = metrics.get("context_recall", {})
    context_relevancy = metrics.get("context_relevancy", {})
    answer_similarity = metrics.get("answer_similarity", {})
    correctness = metrics.get("answer_correctness", {})

    cards = [
        _metric_card(
            "Faithfulness",
            _format_score(faithfulness.get("score")),
            "答案陈述是否都能从检索上下文中找到支持。",
            tone=_tone_by_grade(grades.get("faithfulness", {}).get("grade")),
        ),
        _metric_card(
          "Answer Relevancy",
            _format_score(relevance.get("score")),
            "答案是否切题回答了原始问题。",
            tone=_tone_by_grade(grades.get("answer_relevance", {}).get("grade")),
        ),
        _metric_card(
          "Context Precision",
          _format_score(context_precision.get("score")),
          "检索结果中有多少上下文是真正有用的。",
          tone=_tone_by_grade(grades.get("context_precision", {}).get("grade")),
        ),
        _metric_card(
          "Context Recall",
          _format_score(context_recall.get("score")),
          "检索结果是否覆盖了标准答案需要的关键证据。",
          tone=_tone_by_grade(grades.get("context_recall", {}).get("grade")),
        ),
        _metric_card(
          "Context Relevancy",
          _format_score(context_relevancy.get("score")),
          "检索到的上下文整体是否和问题相关。",
          tone=_tone_by_grade(grades.get("context_relevancy", {}).get("grade")),
        ),
        _metric_card(
          "Answer Similarity",
          _format_score(answer_similarity.get("score")),
          "生成答案与标准答案的整体语义相似程度。",
          tone=_tone_by_grade(grades.get("answer_similarity", {}).get("grade")),
        ),
        _metric_card(
            "Answer Correctness",
            _format_score(correctness.get("score")),
            "答案和标准答案是否一致且完整。",
            tone=_tone_by_grade(grades.get("answer_correctness", {}).get("grade")),
        ),
    ]

    reverse_questions = ''.join(
        f"<tr><td>{escape(str(item.get('question', '-')))}</td><td>{escape(_format_score(item.get('similarity')))}</td></tr>"
        for item in relevance.get("reverse_questions", [])
    ) or '<tr><td colspan="2">没有可用的反推问题。</td></tr>'

    context_precision_rows = ''.join(
      "<tr>"
      f"<td>{escape(str(item.get('context', '-')))}</td>"
      f"<td>{escape('相关' if item.get('relevant') else '不相关')}</td>"
      f"<td>{escape(_format_score(item.get('similarity')))}</td>"
      f"<td>{escape(str(item.get('reason') or '-'))}</td>"
      "</tr>"
      for item in context_precision.get("context_checks", [])
    ) or '<tr><td colspan="4">没有检索上下文可评估。</td></tr>'

    context_relevancy_rows = ''.join(
      "<tr>"
      f"<td>{escape(str(item.get('context', '-')))}</td>"
      f"<td>{escape('相关' if item.get('relevant') else '不相关')}</td>"
      f"<td>{escape(_format_score(item.get('similarity')))}</td>"
      f"<td>{escape(str(item.get('reason') or '-'))}</td>"
      "</tr>"
      for item in context_relevancy.get("context_checks", [])
    ) or '<tr><td colspan="4">没有检索上下文可评估。</td></tr>'

    context_recall_rows = ''.join(
      "<tr>"
      f"<td>{escape(str(item.get('statement', '-')))}</td>"
      f"<td>{escape('已覆盖' if item.get('supported') else '未覆盖')}</td>"
      f"<td>{escape(str(item.get('evidence') or '-'))}</td>"
      f"<td>{escape(str(item.get('reason') or '-'))}</td>"
      "</tr>"
      for item in context_recall.get("statement_checks", [])
    ) or '<tr><td colspan="4">没有标准答案关键陈述明细。</td></tr>'

    statement_rows = []
    for item in faithfulness.get("statement_checks", []):
        statement_rows.append(
            "<tr>"
            f"<td>{escape(str(item.get('statement', '-')))}</td>"
            f"<td>{escape('支持' if item.get('supported') else '不支持')}</td>"
            f"<td>{escape(str(item.get('evidence') or '-'))}</td>"
            f"<td>{escape(str(item.get('reason') or '-'))}</td>"
            "</tr>"
        )
    faithfulness_table = ''.join(statement_rows) or '<tr><td colspan="4">没有可用陈述。</td></tr>'

    correctness_rows = []
    for item in correctness.get("key_statement_checks", []):
        correctness_rows.append(
            "<tr>"
            f"<td>{escape(str(item.get('statement', '-')))}</td>"
            f"<td>{escape('已覆盖' if item.get('supported') else '未覆盖')}</td>"
            f"<td>{escape(_format_score(item.get('similarity')))}</td>"
            f"<td>{escape(str(item.get('evidence') or '-'))}</td>"
            "</tr>"
        )
    correctness_table = ''.join(correctness_rows) or '<tr><td colspan="4">没有标准答案陈述明细。</td></tr>'

    issue_html = ''.join(
        f'<div class="issue {escape(str(issue.get("severity", "info")))}"><strong>{escape(str(issue.get("category", "-")))}</strong><br>{escape(str(issue.get("description", "-")))}</div>'
        for issue in issues
    ) or '<p class="muted">当前没有额外问题。</p>'

    recommendation_html = ''.join(f'<li>{escape(str(item))}</li>' for item in recommendations)
    if recommendation_html:
        recommendation_html = f'<ul>{recommendation_html}</ul>'
    else:
        recommendation_html = '<p class="muted">当前没有额外建议。</p>'

    contexts = report.get("contexts", [])
    if contexts:
      context_items = ''.join(f'<li>{escape(str(item))}</li>' for item in contexts)
      contexts_html = f'<ul>{context_items}</ul>'
    else:
      contexts_html = '<span class="muted">未提供</span>'

    backend_info = f"""
    <section class="panel section purple">
      <h2>模型与后端信息</h2>
      <div class="metric-list">
        <div class="metric-row"><strong>评估后端</strong> {escape(str(report.get('backend_name', '-')))}</div>
        <div class="metric-row"><strong>LLM 模型</strong> {escape(str(report.get('llm_model') or '未配置'))}</div>
        <div class="metric-row"><strong>Embedding 模型</strong> {escape(str(report.get('embedding_model') or '未使用'))}</div>
        <div class="metric-row"><strong>接口地址</strong> {escape(str(report.get('api_base') or '未配置'))}</div>
      </div>
    </section>
    """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(str(report.get('task_id', 'RAG 报告')))} - RAG 评估报告</title>
  <style>{_base_styles()}</style>
</head>
<body>
  <div class="container">
    <section class="panel hero">
      <div class="hero-top">
        <div>
          <div class="eyebrow">RAG 评估工具 / 单任务报告</div>
          <h1>{escape(str(report.get('task_id', '未知任务')))}</h1>
          <p>本报告重点解释答案是否忠实于上下文、是否切题、以及是否接近标准答案。</p>
        </div>
        <span class="chip {escape(risk_level)}">{escape(risk_label)}</span>
      </div>
      <div class="summary-grid">{''.join(cards)}</div>
    </section>
    <section class="risk-banner {escape(risk_level)}">
      <div>
        <div class="eyebrow">风险提示</div>
        <h2>{escape(risk_label)}</h2>
        <p>{escape(_summary_text(report, risk_label))}</p>
      </div>
    </section>
    <section class="panel">
      <h2>输入摘要</h2>
      <div class="metric-list">
        <div class="metric-row"><strong>问题</strong> {escape(str(report.get('question', '-')))}</div>
        <div class="metric-row"><strong>answer（生成模型回复）</strong> {escape(str(report.get('answer', '-')))}</div>
        <div class="metric-row"><strong>contexts（检索系统返回文档）</strong> {contexts_html}</div>
        <div class="metric-row"><strong>reference_answer（人工标注答案）</strong> {escape(str(report.get('reference_answer') or '未提供'))}</div>
        <div class="metric-row"><strong>评估后端</strong> {escape(str(report.get('backend_name', '-')))}</div>
      </div>
    </section>
    {backend_info}
    <section class="panel section blue">
      <h2>Faithfulness 明细</h2>
      <p class="muted">先把生成模型输出的 answer 拆成多个陈述，再逐条检查是否能从检索系统返回的 contexts 中得到支持。</p>
      <table>
        <thead><tr><th>陈述</th><th>是否支持</th><th>证据片段</th><th>说明</th></tr></thead>
        <tbody>{faithfulness_table}</tbody>
      </table>
    </section>
    <section class="panel section amber">
      <h2>Answer Relevancy 明细</h2>
      <p class="muted">基于生成模型输出的 answer 反推问题，再和原始用户问题做相似度比较。</p>
      <table>
        <thead><tr><th>反推问题</th><th>相似度</th></tr></thead>
        <tbody>{reverse_questions}</tbody>
      </table>
    </section>
    <section class="panel section purple">
      <h2>Context Precision 明细</h2>
      <p class="muted">按检索顺序检查每段 contexts 是否真正有助于回答问题，并计算平均精度。</p>
      <div class="metric-list">
        <div class="metric-row"><strong>Precision 分数</strong> {_format_score(context_precision.get('score'))}</div>
        <div class="metric-row"><strong>有效上下文 / 总上下文</strong> {escape(str(context_precision.get('relevant_contexts', 0)))} / {escape(str(context_precision.get('total_contexts', 0)))}</div>
      </div>
      <table>
        <thead><tr><th>上下文片段</th><th>是否有效</th><th>模型判定分数</th><th>说明</th></tr></thead>
        <tbody>{context_precision_rows}</tbody>
      </table>
    </section>
    <section class="panel section blue">
      <h2>Context Recall 明细</h2>
      <p class="muted">从标准答案抽取关键陈述，检查当前检索到的 contexts 是否覆盖这些关键证据。</p>
      <div class="metric-list">
        <div class="metric-row"><strong>Recall 分数</strong> {_format_score(context_recall.get('score'))}</div>
        <div class="metric-row"><strong>已覆盖关键陈述 / 总关键陈述</strong> {escape(str(context_recall.get('covered_statements', 0)))} / {escape(str(context_recall.get('total_statements', 0)))}</div>
        <div class="metric-row"><strong>备注</strong> {escape(str(context_recall.get('note') or '-'))}</div>
      </div>
      <table>
        <thead><tr><th>关键陈述</th><th>是否覆盖</th><th>证据片段</th><th>说明</th></tr></thead>
        <tbody>{context_recall_rows}</tbody>
      </table>
    </section>
    <section class="panel section amber">
      <h2>Context Relevancy 明细</h2>
      <p class="muted">检查每段 contexts 与问题是否直接相关，衡量整体召回内容的相关性。</p>
      <div class="metric-list">
        <div class="metric-row"><strong>Relevancy 分数</strong> {_format_score(context_relevancy.get('score'))}</div>
        <div class="metric-row"><strong>相关上下文 / 总上下文</strong> {escape(str(context_relevancy.get('relevant_contexts', 0)))} / {escape(str(context_relevancy.get('total_contexts', 0)))}</div>
      </div>
      <table>
        <thead><tr><th>上下文片段</th><th>是否相关</th><th>模型判定分数</th><th>说明</th></tr></thead>
        <tbody>{context_relevancy_rows}</tbody>
      </table>
    </section>
    <section class="panel section green">
      <h2>Answer Correctness 明细</h2>
      <p class="muted">从人工标注的 reference_answer 抽取关键陈述，检查生成模型输出的 answer 是否完整覆盖。</p>
      <div class="metric-list">
        <div class="metric-row"><strong>Answer Similarity</strong> {_format_score(answer_similarity.get('score'))}</div>
        <div class="metric-row"><strong>相似度备注</strong> {escape(str(answer_similarity.get('note') or '-'))}</div>
        <div class="metric-row"><strong>语义相似度</strong> {_format_score(correctness.get('semantic_similarity'))}</div>
        <div class="metric-row"><strong>陈述覆盖度</strong> {_format_score(correctness.get('statement_coverage'))}</div>
        <div class="metric-row"><strong>TP / FP / FN</strong> {escape(str(correctness.get('true_positives', 0)))} / {escape(str(correctness.get('false_positives', 0)))} / {escape(str(correctness.get('false_negatives', 0)))}</div>
        <div class="metric-row"><strong>备注</strong> {escape(str(correctness.get('note') or '-'))}</div>
      </div>
      <table>
        <thead><tr><th>关键陈述</th><th>是否覆盖</th><th>相似度</th><th>命中内容</th></tr></thead>
        <tbody>{correctness_table}</tbody>
      </table>
    </section>
    <section class="panel two-col">
      <div><h2>问题说明</h2>{issue_html}</div>
      <div><h2>建议</h2>{recommendation_html}</div>
    </section>
  </div>
</body>
</html>"""


def _average_metric(entries: list[dict[str, Any]], key: str) -> float | None:
  values = [float(value) for entry in entries if (value := entry.get(key)) is not None]
  if not values:
    return None
  return sum(values) / len(values)


def _render_parse_error_html(payload: dict[str, Any]) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>解析失败</title><style>{_base_styles()}</style></head>
<body>
  <div class="container">
    <section class="panel">
      <div class="risk-banner critical">
        <div>
          <div class="eyebrow">风险提示</div>
          <h2>输入文件解析失败</h2>
          <p>{escape(str(payload.get('reason', '未知错误')))}</p>
        </div>
      </div>
    </section>
  </div>
</body>
</html>"""


def _base_styles() -> str:
    return """
    :root { --bg:#f5f7fb; --panel:#fff; --text:#1f2937; --muted:#6b7280; --border:#e5e7eb; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:"Segoe UI", Arial, sans-serif; background:var(--bg); color:var(--text); }
    .container { max-width:1220px; margin:0 auto; padding:24px; }
    .panel { background:var(--panel); border:1px solid var(--border); border-radius:18px; box-shadow:0 12px 30px rgba(15,23,42,.06); padding:22px; margin-top:20px; }
    .hero { background:linear-gradient(135deg,#111827 0%,#1d4ed8 55%,#0ea5e9 100%); color:#fff; }
    .hero p { color:rgba(255,255,255,.84); }
    .hero-top { display:flex; justify-content:space-between; gap:20px; align-items:flex-start; }
    .summary-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:16px; margin-top:18px; }
    .batch-summary-grid { grid-template-columns:repeat(3,minmax(0,1fr)); }
    .metric-card { padding:18px; border-radius:16px; border:1px solid var(--border); position:relative; overflow:hidden; background:#fff; }
    .metric-card::before { content:""; position:absolute; left:0; top:0; width:100%; height:5px; background:#60a5fa; }
    .metric-card.good { background:linear-gradient(180deg,#f0fdf4 0%,#fff 100%); border-color:#86efac; }
    .metric-card.good::before { background:linear-gradient(90deg,#22c55e 0%,#16a34a 100%); }
    .metric-card.warning { background:linear-gradient(180deg,#fffbeb 0%,#fff 100%); border-color:#fcd34d; }
    .metric-card.warning::before { background:linear-gradient(90deg,#f59e0b 0%,#d97706 100%); }
    .metric-card.critical { background:linear-gradient(180deg,#fef2f2 0%,#fff 100%); border-color:#fca5a5; }
    .metric-card.critical::before { background:linear-gradient(90deg,#ef4444 0%,#dc2626 100%); }
    .metric-card.neutral { background:linear-gradient(180deg,#eff6ff 0%,#fff 100%); border-color:#93c5fd; }
    .metric-card.neutral::before { background:linear-gradient(90deg,#3b82f6 0%,#2563eb 100%); }
    .metric-card .label { color:#334155; font-size:13px; font-weight:700; margin-bottom:8px; }
    .metric-card .value { color:#0f172a; font-size:30px; font-weight:800; margin-bottom:8px; }
    .metric-card .muted { color:#334155; }
    h1,h2,h3 { margin-top:0; }
    h1 { font-size:30px; }
    h2 { font-size:24px; margin-bottom:14px; }
    .eyebrow { text-transform:uppercase; letter-spacing:.08em; font-size:12px; color:var(--muted); font-weight:700; }
    .hero .eyebrow { color:rgba(255,255,255,.75); }
    .chip { display:inline-block; padding:6px 12px; border-radius:999px; font-size:12px; font-weight:800; text-transform:uppercase; }
    .chip.low { background:#dbeafe; color:#1d4ed8; }
    .chip.medium { background:#fef3c7; color:#b45309; }
    .chip.high { background:#ffedd5; color:#c2410c; }
    .chip.critical { background:#fee2e2; color:#b91c1c; }
    .risk-banner { display:flex; align-items:center; gap:16px; border-left:8px solid; padding:20px 22px; border-radius:16px; margin-top:20px; box-shadow:0 10px 24px rgba(15,23,42,.06); }
    .risk-banner.low { background:#eff6ff; border-color:#3b82f6; }
    .risk-banner.medium { background:#fffbeb; border-color:#f59e0b; }
    .risk-banner.high { background:#fff7ed; border-color:#ea580c; }
    .risk-banner.critical { background:#fef2f2; border-color:#dc2626; }
    .metric-list { display:grid; gap:12px; }
    .metric-row { padding:14px; border:1px solid var(--border); border-radius:12px; background:#fafafa; }
    .section.blue { border-top:6px solid #2563eb; }
    .section.amber { border-top:6px solid #d97706; }
    .section.green { border-top:6px solid #059669; }
    .section.purple { border-top:6px solid #7c3aed; }
    table { width:100%; border-collapse:collapse; border-radius:14px; overflow:hidden; }
    th,td { padding:12px 14px; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; }
    th { background:#f8fafc; }
    .issue { padding:14px; border-radius:12px; margin-bottom:12px; border:1px solid var(--border); }
    .issue.critical { background:#fef2f2; border-color:#fecaca; }
    .issue.warning { background:#fffbeb; border-color:#fde68a; }
    .issue.info { background:#eff6ff; border-color:#bfdbfe; }
    .two-col { display:grid; grid-template-columns:1fr 1fr; gap:20px; }
    .muted { color:var(--muted); }
    @media (max-width:900px) { .two-col { grid-template-columns:1fr; } .hero-top { flex-direction:column; } .batch-summary-grid { grid-template-columns:1fr; } }
    """


def _metric_card(title: str, value: str, meaning: str, *, tone: str = "neutral") -> str:
    return (
        f'<div class="metric-card {escape(tone)}">'
        f'<div class="label">{escape(title)}</div>'
        f'<div class="value">{escape(value)}</div>'
        f'<div class="muted">{escape(meaning)}</div>'
        '</div>'
    )


def _detect_risk(grades: dict[str, Any], issues: list[dict[str, Any]]) -> tuple[str, str]:
    if any(str(issue.get("severity")) == "critical" for issue in issues):
        return "critical", "高风险：存在严重问题"
    if any(str(grade.get("grade")) == "fail" for grade in grades.values()):
        return "critical", "高风险：存在不及格指标"
    if any(str(issue.get("severity")) == "warning" for issue in issues):
        return "high", "中高风险：存在边缘问题"
    if any(str(grade.get("grade")) == "pass" for grade in grades.values()):
        return "medium", "中等风险：结果可用但不稳"
    return "low", "低风险：整体表现稳定"


def _summary_text(report: dict[str, Any], risk_label: str) -> str:
    metrics = report.get("metrics", {})
    faithfulness = metrics.get("faithfulness", {})
    correctness = metrics.get("answer_correctness", {})
    unsupported = int(faithfulness.get("unsupported_statements", 0) or 0)
    false_negatives = int(correctness.get("false_negatives", 0) or 0)
    if unsupported > 0:
        return f"答案中有 {unsupported} 条陈述缺乏上下文证据，存在幻觉风险。"
    if correctness.get("score") is None:
        return "未提供标准答案，因此当前只能评估忠实度和切题性。"
    if false_negatives > 0:
        return f"答案遗漏了 {false_negatives} 条标准答案中的关键事实。"
    if risk_label.startswith("低风险"):
        return "当前答案整体忠实、切题且与标准答案较接近。"
    return "当前结果存在需要关注的风险项，建议优先查看问题说明。"


def _tone_by_grade(grade: Any) -> str:
    grade_text = str(grade or "").lower()
    if grade_text in {"excellent", "good"}:
        return "good"
    if grade_text == "pass":
        return "warning"
    if grade_text == "fail":
        return "critical"
    return "neutral"


def _format_score(value: Any) -> str:
    if value is None:
        return "未评估"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _format_decimal_score(value: Any) -> str:
    if value is None:
        return "未评估"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{number:.2f}"

