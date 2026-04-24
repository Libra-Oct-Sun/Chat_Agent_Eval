from __future__ import annotations

import pytest

import main


class _FakeUvicorn:
    def __init__(self):
        self.calls: list[tuple[str, str, int, bool]] = []

    def run(self, app: str, host: str, port: int, reload: bool) -> None:
        self.calls.append((app, host, port, reload))


def test_main_without_args_starts_api(monkeypatch):
    fake = _FakeUvicorn()
    monkeypatch.setattr(main, "import_module", lambda name: fake)

    result = main.main([])

    assert result == 0
    assert fake.calls == [("eval_api.app:app", "127.0.0.1", 8000, False)]


def test_main_with_api_arg_starts_api(monkeypatch):
    fake = _FakeUvicorn()
    monkeypatch.setattr(main, "import_module", lambda name: fake)

    result = main.main(["api"])

    assert result == 0
    assert fake.calls == [("eval_api.app:app", "127.0.0.1", 8000, False)]


def test_main_rejects_non_api_modes():
    with pytest.raises(SystemExit, match="仅保留 API 形式"):
        main.main(["rag_eval"])
