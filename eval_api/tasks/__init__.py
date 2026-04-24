"""Public tasks package.

Importing `eval_api.tasks` continues to work after the module-to-package move.
"""

from eval_api.tasks.manager import AsyncEvaluationTaskManager

__all__ = ["AsyncEvaluationTaskManager"]
