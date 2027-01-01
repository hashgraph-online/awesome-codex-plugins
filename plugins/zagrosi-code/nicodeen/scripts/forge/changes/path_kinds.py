"""What a changed file is to the person who reads the change, and what a mistake in it would touch, as far as its path tells."""

from __future__ import annotations

from pathlib import PurePosixPath
import re

from ..core import recognize_tests as _recognize_tests
from ..hooks import finish_check as _finish_check
from . import changed_file as _changed_file
from . import whose_files as _whose_files

SCHEMA = "database schema"
# Paths where a mistake costs most, so a person reads them first. A word counts only where it stands alone: the tokens of a theme are no sign-in.
RISKS = {
    "sign-in or permissions": r"(?<![a-z0-9])(?:auth(?!or(?!i[sz]))[a-z]*|log[_-]?(?:in|out)|sign[_-]?(?:in|out|up)|sessions?|permissions?|polic(?:y|ies)|rbac|acls?|oauth|saml|sso"
                              r"|jwt|token|(?:access|api|csrf|refresh)[_-]?tokens|password(?:s|less)?|credentials?|security)(?![a-z])",
    "payments": r"(?<![a-z0-9])(?:payments?|billing|checkouts?|invoic(?:es?|ing)|stripe|subscriptions?|refunds?)(?![a-z])",
    SCHEMA: r"(?:^|/)(?:migrations?|db/(?:migrate|changelog)|alembic/versions|drizzle)/|(?:^|/)(?:schema\.\w+|structure\.sql)$",
    "CI or deployment": r"^\.github/|^\.gitlab-ci|(?:^|/)(?:Dockerfile|docker-compose[^/]*|[^/]+\.tf|helm/|k8s/)",
    "dependencies": r"(?:^|/)(?:package\.json|requirements[\w.-]*\.txt|pyproject\.toml|Cargo\.toml|go\.mod|Gemfile)$",
}


def risks_of(path: str) -> list[str]:
    """The kinds of care that a path asks for, by the words in it, which createPayment.ts and create_payment.py both hold."""
    apart = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "-", path)
    return [kind for kind, pattern in RISKS.items() if any(re.search(pattern, name, re.IGNORECASE) for name in (path, apart))]


def kind(path: str, others: _whose_files.Others, signed: bool = False) -> str:
    """Generated, tests, code, docs or other; `signed` says that a tool left its header in the file."""
    suffix = PurePosixPath(path).suffix.lower()
    return ("generated" if signed or path in others else "tests" if _recognize_tests.is_test_path(path)
            else "code" if suffix in _changed_file.HASH or suffix in _changed_file.SLASH else "docs" if suffix in _finish_check.DOCS else "other")
