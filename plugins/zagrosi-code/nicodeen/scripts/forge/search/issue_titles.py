"""The same past changes in the words of the issues they closed, as GitHub knows them: how people ask who do not know the code."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..pull_requests import pull_requests as _pull_requests
from . import replay as _replay
from .replay import Replay, Score
from .request_words import asked

AT_ONCE = 50  # Commits in one question; GitHub refuses one that asks for too much.
CLOSED = "object(oid: \"%s\") { ... on Commit { associatedPullRequests(first: 1) { nodes { closingIssuesReferences(first: 1) { nodes { title } } } } } }"


def _titles(root: Path, done: Replay) -> dict[str, str]:
    """The title of the issue that each change closed, by the start of the commit's name."""
    whole, found = {commit.sha[:12]: commit.sha for commit in done.history.commits}, {}
    try:
        place = _pull_requests.repositories(root, None)[0]
    except ValueError as exc:  # It tells of an option that agent-ready doesn't have.
        raise ValueError(str(exc).replace("; name it with --repo OWNER/NAME", "")) from exc
    for at in range(0, len(done.changes), AT_ONCE):
        fields = " ".join(f"c{change.sha}: {CLOSED % whole[change.sha]}" for change in done.changes[at:at + AT_ONCE])
        answer = _pull_requests._query(place, f"query($owner: String!, $name: String!) {{ repository(owner: $owner, name: $name) {{ {fields} }} }}")
        for field, commit in answer.items():
            for pull in _nodes(commit, "associatedPullRequests"):
                found |= {field[1:]: issue["title"] for issue in _nodes(pull, "closingIssuesReferences")}
    return found


def _nodes(held: dict[str, Any] | None, name: str) -> list[dict[str, Any]]:
    """What GitHub lists under a name, without what this account may not see."""
    return [node for node in ((held or {}).get(name) or {}).get("nodes") or [] if node]


def measure(root: Path, done: Replay) -> dict[str, Any]:
    """How the changes whose issue is known come out in the words of its title, next to those of their commits."""
    said = {sha: title for sha, title in _titles(root, done).items() if len(asked(title)) > 1}
    _, again = _replay.judged(root, done.sources, done.history, pinned=said, said=said)
    known = {change.sha for change in again.changes}
    before, score = Score.sum([found for change, found in zip(done.changes, done.found) if change.sha in known]), again.score
    answer = (f"{score.of} of these changes closed an issue. In the words of its title a search finds {score.within} of them in time, in the words of the commit {before.within}."
              if score.of else "GitHub knows of no issue that these changes closed.")
    return {"changes": score.of, **score.as_dict(), "by_commit": before.as_dict(), "answer": answer}
