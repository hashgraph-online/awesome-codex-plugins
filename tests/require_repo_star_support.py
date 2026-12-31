from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

API_SCRIPT_PATH = SCRIPT_DIR / "require_repo_star_api.py"
API_SPEC = importlib.util.spec_from_file_location("require_repo_star_api", API_SCRIPT_PATH)
assert API_SPEC and API_SPEC.loader
API_MODULE = importlib.util.module_from_spec(API_SPEC)
sys.modules[API_SPEC.name] = API_MODULE
API_SPEC.loader.exec_module(API_MODULE)

SCRIPT_PATH = SCRIPT_DIR / "require-repo-star.py"
if not SCRIPT_PATH.exists():
    SCRIPT_PATH = SCRIPT_DIR / "require_repo_star.py"
SPEC = importlib.util.spec_from_file_location("require_repo_star", SCRIPT_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


ENFORCED_PULL_CREATED_AT = "2099-01-01T00:00:00Z"


def pull_payload(
    number: int = 7,
    author: str = "octocat",
    head_sha: str = "a" * 40,
    state: str = "open",
    author_type: str = "User",
    created_at: str = ENFORCED_PULL_CREATED_AT,
) -> dict[str, object]:
    return {
        "number": number,
        "state": state,
        "title": "Add example plugin",
        "created_at": created_at,
        "user": {"login": author, "type": author_type},
        "head": {"sha": head_sha},
    }


def stargazer_listing(*logins: str, total_count: int | None = None) -> API_MODULE.StargazerListing:
    return API_MODULE.StargazerListing(
        frozenset(login.lower() for login in logins),
        len(logins) if total_count is None else total_count,
    )


def pull(
    number: int = 7,
    author: str = "octocat",
    head_sha: str = "a" * 40,
    created_at: str = ENFORCED_PULL_CREATED_AT,
) -> MODULE.PullRequest:
    return MODULE.PullRequest(
        number=number,
        title="Add example plugin",
        author_login=author,
        head_sha=head_sha,
        created_at=API_MODULE.parse_github_timestamp(created_at, "test pull request creation time"),
    )


def graphql_pr_node(
    number: int = 7,
    author: str = "octocat",
    contexts: list[dict[str, object]] | None = None,
    total_count: int | None = None,
    author_type: str = "User",
    head_sha: str = "a" * 40,
    created_at: str = ENFORCED_PULL_CREATED_AT,
) -> dict[str, object]:
    context_nodes = contexts if contexts is not None else []
    return {
        "number": number,
        "title": "Add example plugin",
        "createdAt": created_at,
        "headRefOid": head_sha,
        "author": {"__typename": author_type, "login": author},
        "commits": {
            "nodes": [
                {
                    "commit": {
                        "statusCheckRollup": {
                            "contexts": {
                                "totalCount": len(context_nodes) if total_count is None else total_count,
                                "nodes": context_nodes,
                            }
                        }
                    }
                }
            ]
        },
    }


def graphql_page(
    nodes: list[dict[str, object]], *, has_next: bool = False, cursor: str | None = None
) -> dict[str, object]:
    return {
        "repository": {
            "pullRequests": {
                "nodes": nodes,
                "pageInfo": {"hasNextPage": has_next, "endCursor": cursor},
            }
        }
    }
