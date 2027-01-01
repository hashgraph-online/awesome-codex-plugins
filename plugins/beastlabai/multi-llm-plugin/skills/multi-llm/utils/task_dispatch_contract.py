"""Checked materialized-task entry into the legacy dispatcher."""
from typing import Callable, Optional

from . import task_dispatch
from .task_types import TaskRecord
from .task_outcome import Attempt, TaskOutcome


def dispatch_record(task: TaskRecord, *, phase_dir: str, runner: str,
                    anchor: Optional[str], cwd: Optional[str],
                    timeout: Optional[int] = None, retries: Optional[int] = None,
                    before_attempt: Optional[Callable[[dict[str, object]], None]] = None,
                    after_attempt: Optional[Callable[[Attempt], None]] = None) -> TaskOutcome:
    """Dispatch a schema-validated record and retain its identity in the result."""
    result = task_dispatch.dispatch_task(dict(task.document), phase_dir=phase_dir,
                                         runner=runner, anchor=anchor, cwd=cwd,
                                         timeout=timeout, retries=retries,
                                         before_attempt=before_attempt, after_attempt=after_attempt)
    if result.task_id != task.task_id or result.kind != task.kind:
        raise ValueError('Dispatch result identity differs from the validated task')
    return result
