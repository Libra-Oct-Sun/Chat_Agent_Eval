"""Launcher for the FastAPI evaluation backend."""
from __future__ import annotations

import sys
from importlib import import_module


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args == ["api"]:
        uvicorn = import_module("uvicorn")
        uvicorn.run("eval_api.app:app", host="127.0.0.1", port=8000, reload=False)
        return 0
    raise SystemExit("仅保留 API 形式。请使用: python -m eval_api 或 python -m eval_api api")


if __name__ == "__main__":
    raise SystemExit(main())