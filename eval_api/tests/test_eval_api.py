from __future__ import annotations

import json
import time
from importlib import import_module
from pathlib import Path


def _build_client(tmp_path, monkeypatch):
    from eval_api.app import create_app
    from eval_api.storage import LocalEvaluationStore
    import eval_api.services as service

    def fake_multi_turn_pipeline(*args, **kwargs):
        return {
            "task_id": "mt-demo",
            "turn_level": {},
            "dialog_level": {},
            "task_level": {},
            "grades": {},
            "issues": [],
            "recommendations": [],
        }

    def fake_rag_pipeline(*args, **kwargs):
        return {
            "task_id": "rag-demo",
            "question": "q",
            "answer": "a",
            "contexts": ["ctx"],
            "reference_answer": None,
            "metrics": {},
            "grades": {},
            "issues": [],
            "recommendations": [],
        }

    monkeypatch.setattr(service, "run_multi_turn_pipeline", fake_multi_turn_pipeline)
    monkeypatch.setattr(service, "run_rag_pipeline", fake_rag_pipeline)

    store = LocalEvaluationStore(tmp_path / "api_runs")
    app = create_app(store=store)
    testclient_module = import_module("fastapi.testclient")
    client = testclient_module.TestClient(app)
    return client


def test_multi_turn_evaluation_downloads_html(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "demo_case.json").read_text(encoding="utf-8"))
    response = client.post("/api/v1/evaluations/multi-turn", json={"case_data": payload, "persist": True})
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "multi_turn"
    artifact = next(item for item in body["artifacts"] if item["name"] == "report.html")
    html_response = client.get(artifact["download_url"])
    assert html_response.status_code == 200
    assert "评估报告" in html_response.text


def test_rag_batch_evaluation_creates_index_artifact(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "rag_demo_case.json").read_text(encoding="utf-8"))
    response = client.post(
        "/api/v1/evaluations/rag/batch",
        json={"items": [{"case_data": payload}, {"case_data": payload}], "persist": True},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"]["batch"] is True
    assert body["result"]["summary"]["total"] == 2
    artifact = next(item for item in body["artifacts"] if item["name"] == "index.html")
    index_response = client.get(artifact["download_url"])
    assert index_response.status_code == 200
    assert "批量" in index_response.text


def test_async_combined_task_polling(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    multi_turn_payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "demo_case.json").read_text(encoding="utf-8"))
    rag_payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "rag_demo_case.json").read_text(encoding="utf-8"))

    response = client.post(
        "/api/v1/tasks/combined",
        json={"multi_turn_case": multi_turn_payload, "rag_case": rag_payload, "persist": True},
    )
    assert response.status_code == 200
    task = response.json()
    assert task["status"] in {"pending", "running", "completed"}
    assert task["progress_total"] == 1
    assert task["cancellable"] is True
    assert task["started_at"] is None
    assert task["finished_at"] is None

    for _ in range(40):
        polled = client.get(f"/api/v1/tasks/{task['task_id']}")
        assert polled.status_code == 200
        task_body = polled.json()
        if task_body["status"] == "completed":
            assert task_body["evaluation_id"]
            assert task_body["progress_percent"] == 100.0
            assert task_body["cancellable"] is False
            assert task_body["started_at"]
            assert task_body["finished_at"]
            break
        time.sleep(0.05)
    else:
        raise AssertionError("async task did not complete in time")


def test_cancel_unknown_task_returns_404(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    response = client.post("/api/v1/tasks/not-found/cancel")
    assert response.status_code == 404


def test_batch_task_exposes_progress_fields(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "rag_demo_case.json").read_text(encoding="utf-8"))
    response = client.post(
        "/api/v1/tasks/rag/batch",
        json={"items": [{"name": "rag-a", "case_data": payload}, {"name": "rag-b", "case_data": payload}], "persist": True},
    )
    assert response.status_code == 200
    task = response.json()
    assert task["progress_total"] == 2
    assert task["cancel_reason"]
    assert len(task["progress_items"]) == 2
    assert task["progress_items"][0]["name"] == "rag-a"

    for _ in range(40):
        polled = client.get(f"/api/v1/tasks/{task['task_id']}")
        assert polled.status_code == 200
        task_body = polled.json()
        if task_body["status"] == "completed":
            assert task_body["started_at"]
            assert task_body["finished_at"]
            assert task_body["progress_completed"] == 2
            assert all(item["status"] == "completed" for item in task_body["progress_items"])
            assert all(item["finished_at"] for item in task_body["progress_items"])
            assert all(item["result_status"] == "completed" for item in task_body["progress_items"])
            break
        time.sleep(0.05)
    else:
        raise AssertionError("batch async task did not complete in time")


def test_combined_batch_index_includes_failure_filter_and_export_links(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    multi_turn_payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "demo_case.json").read_text(encoding="utf-8"))
    rag_payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "rag_demo_case.json").read_text(encoding="utf-8"))

    response = client.post(
        "/api/v1/evaluations/combined/batch",
        json={
            "items": [
                {"name": "case-a", "multi_turn_case": multi_turn_payload, "rag_case": rag_payload},
                {"name": "case-b", "multi_turn_case": multi_turn_payload, "rag_case": rag_payload},
            ],
            "persist": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    artifact = next(item for item in body["artifacts"] if item["name"] == "index.html")
    html_response = client.get(artifact["download_url"])
    assert html_response.status_code == 200
    assert "只看失败项" in html_response.text
    assert "导出 CSV" in html_response.text
    assert "导出 JSON" in html_response.text
    assert "case-a" in html_response.text
    assert "case-b" in html_response.text

    export_json = next(item for item in body["artifacts"] if item["name"] == "exports/summary.json")
    export_csv = next(item for item in body["artifacts"] if item["name"] == "exports/summary.csv")
    json_response = client.get(export_json["download_url"])
    csv_response = client.get(export_csv["download_url"])
    assert json_response.status_code == 200
    assert csv_response.status_code == 200
    assert "case-a" in json_response.text
    assert "case-b" in json_response.text
    assert '"case-a"' in csv_response.text
    assert '"case-b"' in csv_response.text


def test_list_evaluations_returns_saved_records(tmp_path, monkeypatch):
    client = _build_client(tmp_path, monkeypatch)
    payload = json.loads((Path(__file__).resolve().parent.parent.parent / "examples" / "rag_demo_case.json").read_text(encoding="utf-8"))
    client.post("/api/v1/evaluations/rag", json={"case_data": payload, "persist": True})
    response = client.get("/api/v1/evaluations")
    assert response.status_code == 200
    items = response.json()
    assert len(items) >= 1
    assert items[0]["mode"] in {"rag", "multi_turn", "combined"}