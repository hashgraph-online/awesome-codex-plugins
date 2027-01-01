"""What a parallel build took: the time, tokens and price of its agents, with each conversation counted once, however often it was taken up again."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
import sys
from typing import Any

from ..core import policy as _policy
from ..core import wording as _wording
from ..implement import build_measurements as _measurements
from ..implement import session_links as _session_links
from ..implement import usage as _usage
from . import parallel_hosts as _hosts
from . import parallel_ledger as _ledger
from . import parallel_worker as _worker


def spent(run: _ledger.Run, worker: _ledger.Worker) -> dict[str, Any]:
    """The time, tokens and price of all attempts at a section, the models that worked on it, and the hosts that name no price."""
    if worker.spent:
        return worker.spent
    minutes, cost, tokens = 0.0, None, {"read": 0, "cached": 0, "wrote": 0}
    models: list[str] = []
    talks: dict[tuple[str, str], list[_hosts.Told]] = {}
    for attempt in worker.attempts:
        said = _worker.told(run, worker, attempt)
        minutes += _worker.minutes(run, worker, attempt)
        models += [name for name in (said.model or attempt.model,) if name and name not in models]
        talks.setdefault((attempt.host, said.session or attempt.session or attempt.started_at), []).append(said)
    unpriced = []
    for (host, session), told in talks.items():
        counts = _logged(host, session) or _printed(host, told)
        tokens = {name: tokens[name] + counts[name] for name in tokens}
        price = next((said.cost for said in reversed(told) if said.cost), None)  # A host gives it for the whole conversation, too.
        cost = cost if price is None else (cost or 0.0) + price
        unpriced += [host] if price is None and counts["read"] and host not in unpriced else []
    return {"minutes": round(minutes, 1), **tokens, "cost": cost, "models": models, "unpriced": unpriced}


def _logged(host: str, session: str) -> dict[str, int] | None:
    """What a host's own log of a conversation counts, or None without one. It also has the calls that were cut short, of which nothing is printed."""
    if host not in _session_links.SESSION_VARIABLES or not _session_links.SESSION_RE.fullmatch(session):
        return None
    rows: dict[Any, Any] = {}
    try:
        for _, _, path in _usage._transcripts([(host, session)], datetime.now().timestamp())[0]:  # Older ones are only looked at for this session.
            _measurements.merge_requests(rows, _measurements.transcript_requests(path, host)[0])
    except _session_links.DATA_ERRORS:
        return None
    used = {name: sum(row.counts[key] for row in rows.values()) for name, key in zip(("read", "cached", "wrote"), _measurements.TOKENS, strict=True)}
    return used if used["read"] else None


def _printed(host: str, told: list[_hosts.Told]) -> dict[str, int]:
    """What the calls of a conversation print of their tokens: Codex each time of all of it, the others of the call alone."""
    counts = max if host == _hosts.CODEX else sum
    return {name: counts(getattr(said, name) for said in told) for name in ("read", "cached", "wrote")}


def link(host: str, session: str, planning: Path) -> None:
    """Count a worker's tokens in the usage of the plan it builds. What keeps that from working keeps nothing else from it."""
    try:
        if host in _session_links.SESSION_VARIABLES and _session_links.SESSION_RE.fullmatch(session) and (store := _session_links.link_store(planning, None)):
            _session_links._add(store, planning, (host, session))
    except _session_links.DATA_ERRORS as exc:
        print(f"{_policy.PRODUCT}: usage link skipped: {exc}", file=sys.stderr)


def _amount(count: int) -> str:
    return f"{count / 1e6:.1f}M" if count >= 1e6 else f"{count / 1e3:.0f}k" if count >= 1e3 else str(count)


def words(spent: Iterable[dict[str, Any]]) -> str:
    """Time, tokens and price of some work, in words."""
    spent = list(spent)
    total = {name: sum(item.get(name) or 0 for item in spent) for name in ("minutes", "read", "cached", "wrote", "cost")}
    unpriced = list(dict.fromkeys(_hosts.NAMES[host] for item in spent for host in item.get("unpriced", [])))
    parts = [_wording.plural(round(total["minutes"]), "agent minute")] if total["minutes"] >= 1 else []
    if total["read"]:
        parts.append(f"{_amount(total['read'])} tokens in ({100 * total['cached'] // total['read']}% cached) and {_amount(total['wrote'])} out")
    if total["cost"]:
        parts.append(f"{'at least ' if unpriced else ''}${total['cost']:.2f} at API prices" + (f" (no price from {_wording.some(unpriced)})" if unpriced else ""))
    return ", ".join(parts)
