"""FastAPI backend package for local evaluation services.

Public callers should continue to use `create_app()` or `app` as the stable
entrypoints. Internal implementation details are documented in
[eval_api/README.md](eval_api/README.md).
"""

from eval_api.app import app, create_app

__all__ = ["app", "create_app"]
