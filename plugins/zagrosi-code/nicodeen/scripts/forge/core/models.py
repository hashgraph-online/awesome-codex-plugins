"""Record types and errors that modules share: findings, project input and the failure payloads of detached mode."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


class PlanningDepthError(ValueError):
    """A saved implementation depth cannot be interpreted safely."""


@dataclass(frozen=True, slots=True)
class Finding:
    severity: str
    code: str
    message: str
    path: str | None = None
    recommendation: str | None = None
    category: str = "general"

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "category": self.category,
        }
        if self.path:
            payload["path"] = self.path
        if self.recommendation:
            payload["recommendation"] = self.recommendation
        return payload


@dataclass(frozen=True, slots=True)
class ProjectInput:
    planning_dir: Path
    input_file: Path | None
    input_mode: str
    generated_file: bool
    brief_word_count: int
    warnings: tuple[str, ...] = ()


class AmbiguousProgressError(ValueError):
    """Both progress names exist; choosing either could split or drop saved events."""

    code = "ambiguous-progress"

    def __init__(self, directory: Path | str, names: tuple[str, ...]) -> None:
        super().__init__(f"{directory} holds both {' and '.join(names)}; keep the file with this run's events "
                         "and move the other aside.")


class AmbiguousStateError(ValueError):
    """Both state directory names hold a plan's outputs; writing to either would split them further."""

    code = "ambiguous-state"

    def __init__(self, planning_dir: Path | str, names: list[str]) -> None:
        super().__init__(f"{planning_dir} holds plan outputs in both {' and '.join(names)}; move them into one "
                         "and remove the other.")


class DetachedImplementationError(ValueError):
    def __init__(self, code: str, message: str, **details: Any) -> None:
        super().__init__(message)
        self.code = code
        self.details = details


def detached_error_payload(exc: DetachedImplementationError, **extras: Any) -> dict[str, Any]:
    return {
        "success": False,
        "error_code": exc.code,
        "error": str(exc),
        **extras,
        **exc.details,
    }


def detached_io_error_payload(exc: OSError, **extras: Any) -> dict[str, Any]:
    return {
        "success": False,
        "error_code": "detached-io-failure",
        "error": f"Detached implementation I/O failed closed: {exc.__class__.__name__}",
        **extras,
    }


class MutableStateError(ValueError):
    """Saved mutable workflow data cannot safely be read or replaced."""


class TeamError(Exception):
    def __init__(self, code: str, message: str, **details):
        super().__init__(message)
        self.code, self.details = code, details
