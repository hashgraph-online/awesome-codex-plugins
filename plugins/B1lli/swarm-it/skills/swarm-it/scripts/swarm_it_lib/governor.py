"""Swarm Governor control plane: pure CAS epoch fencing, 9-state FSM, zero-blind-retry."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import secrets
import subprocess
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .io_safety import atomic_write_bytes, cjk_boundary_redact, file_lock, loads_json_strict, norm_rel_posix

GOV_SCHEMA = "swarm-it.governor.v1"
REPORT_SCHEMA = "swarm-it.child-report.v1"
DECISION_SCHEMA = "swarm-it.governor-decision.v1"
HANDOFF_SCHEMA = "swarm-it.handoff.v1"

FANOUT_CAP = 5
WAVE0_CAP = 4
MAX_DEPTH = 2
TASK_CAP = 25
ATTEMPT_CAP = 3
MAX_BATCH_EVENTS = 64
MAX_WAIT_SEC = 3000
HANDOFF_DUE_REVS = 200
MAX_STATE_BYTES = 65536
MAX_REPORT_BYTES = 1536
MAX_HANDOFF_BYTES = 4096

EXIT_OK = 0
EXIT_BAD_INPUT = 2
EXIT_GUARD = 3
EXIT_FENCE = 4
EXIT_CORRUPT = 5
EXIT_WAKE = 10
EXIT_KEEPALIVE = 11

STATES = (
    "INIT",
    "WAVE0_IGNITED",
    "RAMPING",
    "STEERING",
    "DRAINING",
    "PAUSED",
    "HANDOFF_PENDING",
    "CLOSED",
    "ABORTED",
)
TERMINAL_STATES = frozenset({"CLOSED", "ABORTED"})
ACTIVE_ATTEMPT_STATES = frozenset({"intent", "active", "dispatch_unknown"})
TERMINAL_ATTEMPT_STATES = frozenset({"done", "failed", "blocked"})
DISPATCH_STATES = frozenset({"INIT", "WAVE0_IGNITED", "RAMPING", "STEERING"})

ALLOWED_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "INIT": ("WAVE0_IGNITED", "PAUSED", "HANDOFF_PENDING", "ABORTED"),
    "WAVE0_IGNITED": ("RAMPING", "DRAINING", "PAUSED", "HANDOFF_PENDING", "ABORTED"),
    "RAMPING": ("STEERING", "DRAINING", "PAUSED", "HANDOFF_PENDING", "ABORTED"),
    "STEERING": ("RAMPING", "DRAINING", "PAUSED", "HANDOFF_PENDING", "ABORTED"),
    "DRAINING": ("STEERING", "CLOSED", "PAUSED", "HANDOFF_PENDING", "ABORTED"),
    "PAUSED": ("DRAINING", "ABORTED", "HANDOFF_PENDING"),  # plus dynamic resume_to
    "HANDOFF_PENDING": ("ABORTED",),  # exited via handoff --accept
    "CLOSED": (),
    "ABORTED": (),
}

class GovError(Exception):
    def __init__(self, code: int, msg: str) -> None:
        super().__init__(msg)
        self.code = code
        self.msg = msg


def _hash_fence(fence: str) -> str:
    return hashlib.sha256(fence.encode("utf-8")).hexdigest()[:16]


def _make_dispatch_id(run_id: str, task_id: str, attempt_n: int) -> str:
    """Deliberately excludes epoch so successor governors cannot double-dispatch."""
    raw = f"{run_id}|{task_id}|{attempt_n}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _make_fence(epoch: int) -> str:
    return f"{epoch}.{secrets.token_hex(8)}"


def _git_baseline(cwd: Optional[str] = None) -> str:
    try:
        env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=1.0, cwd=cwd, env=env, check=False
        )
        stat = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, text=True, timeout=1.0, cwd=cwd, env=env, check=False
        )
        if head.returncode != 0:
            return ""
        raw = head.stdout.strip() + "|" + stat.stdout
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _repo_drift(baseline: str, cwd: Optional[str] = None) -> bool:
    if not baseline:
        return False
    curr = _git_baseline(cwd)
    return bool(curr) and curr != baseline


def _norm_write_prefix(raw: str) -> str:
    s = raw.strip().replace("\\", "/").lower()
    if ":" in s:
        repo, rest = s.split(":", 1)
        return f"{repo}:{norm_rel_posix(rest) or ('**' if rest.strip() else '')}"
    return norm_rel_posix(s) or ("**" if s else "")


def writes_collide(a: str, b: str) -> bool:
    """Case-insensitive prefix collision check: handles repo prefixes, '..', globs, and '.'."""
    na, nb = _norm_write_prefix(a), _norm_write_prefix(b)
    if not na or not nb:
        return False
    ra, na = na.split(":", 1) if ":" in na else ("", na)
    rb, nb = nb.split(":", 1) if ":" in nb else ("", nb)
    if ra and rb and ra != rb:
        return False
    wa, wb = "*" in na, "*" in nb
    pa = (na.split("*", 1)[0].rsplit("/", 1)[0] if "/" in na.split("*", 1)[0] else "") if wa else na
    pb = (nb.split("*", 1)[0].rsplit("/", 1)[0] if "/" in nb.split("*", 1)[0] else "") if wb else nb
    if (wa and not pa) or (wb and not pb):
        return True
    return bool(pa and pb and (pa == pb or pa.startswith(pb + "/") or pb.startswith(pa + "/")))


def _read_report_safe(rep_file: pathlib.Path) -> Dict[str, Any]:
    flags = (
        os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    )
    try:
        if os.path.islink(rep_file) or (
            os.name == "nt" and os.path.lexists(rep_file)
            and (getattr(os.lstat(rep_file), "st_file_attributes", 0) & 0x400)
        ):
            raise GovError(EXIT_BAD_INPUT, "symlinked report.json")
        fd = os.open(str(rep_file), flags)
        try:
            raw = os.read(fd, MAX_REPORT_BYTES + 1)
        finally:
            os.close(fd)
        if len(raw) > MAX_REPORT_BYTES:
            raise GovError(EXIT_BAD_INPUT, f"child report exceeds {MAX_REPORT_BYTES} bytes")
        rep = loads_json_strict(raw.decode("utf-8"))
    except GovError:
        raise
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise GovError(EXIT_BAD_INPUT, f"invalid report.json: {type(exc).__name__}")
    if not isinstance(rep, dict):
        raise GovError(EXIT_BAD_INPUT, "report.json must be an object")
    return rep


def _validate_report(rep: Dict[str, Any], dispatch_id: str) -> None:
    if not set(rep).issubset({"schema", "dispatch_id", "outcome", "summary", "files", "checks"}):
        raise GovError(EXIT_BAD_INPUT, "unexpected report fields")
    raw_s = json.dumps(rep, ensure_ascii=False)
    if len(raw_s.encode("utf-8")) > MAX_REPORT_BYTES or cjk_boundary_redact(raw_s) != raw_s:
        raise GovError(EXIT_BAD_INPUT, "report too large or contains secret, email, or path")
    if rep.get("schema") != REPORT_SCHEMA or rep.get("dispatch_id") != dispatch_id:
        raise GovError(EXIT_BAD_INPUT, "report schema or dispatch_id mismatch")
    if str(rep.get("outcome") or "") not in ("done", "blocked", "failed"):
        raise GovError(EXIT_BAD_INPUT, "report outcome must be done|blocked|failed (not dispatch_unknown)")
    summary = str(rep.get("summary") or "")
    if len(summary.encode("utf-8")) > 500 or "```" in summary:
        raise GovError(EXIT_BAD_INPUT, "report summary must be <=500 bytes with no code fences")


def _append_note(state: Dict[str, Any], kind: str, text: str) -> None:
    state["notes"] = (list(state.get("notes") or []) + [{"kind": kind, "text": text}])[-20:]


def _apply_report(state: Dict[str, Any], att: Dict[str, Any], rep: Dict[str, Any]) -> str:
    outcome = rep["outcome"]
    att["state"], att["report"], att["verified_epoch"] = outcome, rep, int(state["epoch"])
    if outcome == "done":
        state["tasks"][att["task"]]["state"] = "done"
    return outcome


def _must_reconcile(state: Dict[str, Any]) -> List[str]:
    epoch = int(state["epoch"])
    return sorted(did for did, a in _live_attempts(state).items() if int(a.get("verified_epoch", 0)) < epoch)


def _require_attempt(state: Dict[str, Any], ev: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    did = str(ev.get("dispatch_id") or "")
    if did not in state["attempts"]:
        raise GovError(EXIT_BAD_INPUT, f"unknown dispatch_id: {did}")
    return (did, state["attempts"][did])


def _load_state(run_dir: pathlib.Path) -> Dict[str, Any]:
    sp = run_dir / "state.json"
    if not sp.is_file():
        raise GovError(EXIT_CORRUPT, "missing state.json")
    try:
        st = loads_json_strict(sp.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise GovError(EXIT_CORRUPT, f"corrupt state.json: {type(exc).__name__}")
    if not isinstance(st, dict) or st.get("schema") != GOV_SCHEMA:
        raise GovError(EXIT_CORRUPT, "unknown governor state schema")
    return st


def _save_state(run_dir: pathlib.Path, state: Dict[str, Any], event_entry: Dict[str, Any]) -> None:
    payload = json.dumps(state, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(payload) > MAX_STATE_BYTES:
        raise GovError(EXIT_GUARD, f"state.json exceeds {MAX_STATE_BYTES} bytes")
    atomic_write_bytes(str(run_dir / "state.json"), payload + b"\n", mode=0o600)
    ev_line = (json.dumps(event_entry, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    with open(run_dir / "events.jsonl", "ab") as f:
        f.write(ev_line)
        f.flush()
        os.fsync(f.fileno())


def _commit_state(
    run_dir: pathlib.Path, state: Dict[str, Any], now: int, verb: str, **last_extra: Any
) -> None:
    state["rev"] = int(state["rev"]) + 1
    state["updated_at"] = now
    state["last"] = {"rev": state["rev"], "epoch": state["epoch"], "at": now, "verb": verb, **last_extra}
    _save_state(run_dir, state, state["last"])


def _check_fence(state: Dict[str, Any], fence: str) -> None:
    if not fence or _hash_fence(fence) != state.get("holder"):
        raise GovError(EXIT_FENCE, "stale or invalid fence")


def gov_decide(facts: Dict[str, Any]) -> Dict[str, Any]:
    """Quantified spawn-vs-degrade decision with nested_spawn capability capping."""
    tasks = int(facts.get("tasks", 1) or 1)
    writers = int(facts.get("writers", 0) or 0)
    wall_min = float(facts.get("wall_min", 0.0) or 0.0)
    max_task_min = float(facts.get("max_task_min", wall_min) or 0.0)
    steered_pools = int(facts.get("steered_pools", 1) or 1)
    domains = int(facts.get("domains", 1) or 1)
    user_req = bool(facts.get("user_requested", False))
    host = facts.get("host") if isinstance(facts.get("host"), dict) else {}

    reasons: List[str] = []
    if user_req:
        wanted, reasons = "dedicated", ["USER_REQUESTED"]
    elif tasks <= 1 or (tasks == 2 and wall_min <= 15.0) or (
        tasks <= FANOUT_CAP and writers == 0 and max_task_min <= 5.0
    ):
        wanted, reasons = "direct", ["MICRO"]
    elif wall_min > 15.0 and (tasks >= 3 or steered_pools >= 2):
        wanted = "dedicated"
        reasons = ([r for r, c in (("MULTI_POOL_STEERING", steered_pools >= 2), ("PARALLEL_GE_3", tasks >= 3)) if c])
    elif wall_min > 30.0 and tasks >= 2:
        wanted, reasons = "dedicated", ["LONG_PARALLEL"]
    else:
        wanted, reasons = "in_session", ["GRAY_BAND"]

    mode = wanted
    degraded = False
    if host.get("headless"):
        mode = "headless"
        degraded = wanted == "dedicated"
    elif wanted in ("dedicated", "in_session"):
        has_child = bool(host.get("native_child", True))
        has_detach = bool(host.get("detached_process", False))
        if not has_child and not has_detach:
            mode, degraded = "direct", True
            reasons.append("NO_CHILD_CAPABILITY")
        elif wanted == "dedicated":
            top_ok = bool(host.get("top_level_session", False))
            nest_ok = bool(host.get("nested_spawn", False)) or has_detach
            if not top_ok or not nest_ok:
                mode, degraded = "in_session", True
                reasons.append("CAP_TO_IN_SESSION")

    layout = "hierarchical" if (tasks > 15 or (tasks > FANOUT_CAP and domains >= 2)) else "flat"
    return {
        "schema": DECISION_SCHEMA,
        "mode": mode,
        "wanted": wanted,
        "degraded": degraded,
        "reasons": reasons,
        "layout": layout,
        "fanout_cap": FANOUT_CAP,
    }


def gov_init(
    run_dir: str,
    payload: Dict[str, Any],
    *,
    lang: str = "auto",
    repo_cwd: Optional[str] = None,
    now_ts: Optional[int] = None,
    sprint_marker: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Initialize a new governor run directory (refuses existing directory)."""
    rd = pathlib.Path(run_dir)
    if os.path.lexists(rd):
        raise GovError(EXIT_GUARD, "run_dir already exists")
    goal = str(payload.get("goal") or "").strip()
    if not goal or len(goal.encode("utf-8")) > 600:
        raise GovError(EXIT_BAD_INPUT, "goal must be non-empty and <=600 bytes")
    depth = int(payload.get("depth", 0) or 0)
    if depth >= MAX_DEPTH:
        raise GovError(EXIT_GUARD, "DEPTH_CAP")
    now = int(now_ts if now_ts is not None else time.time())
    run_id = rd.name or f"r{now}"
    fence = _make_fence(1)
    try:
        rd.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise GovError(EXIT_GUARD, "run_dir already exists")
    (rd / "attempts").mkdir(exist_ok=True)
    atomic_write_bytes(str(rd / ".gitignore"), b"*\n", mode=0o644)

    state: Dict[str, Any] = {
        "schema": GOV_SCHEMA,
        "run_id": run_id,
        "rev": 1,
        "epoch": 1,
        "epoch_rev": 1,
        "holder": _hash_fence(fence),
        "status": "INIT",
        "resume_to": None,
        "topology": str(payload.get("topology") or "dedicated"),
        "depth": depth,
        "parent": payload.get("parent"),
        "lang": lang or "auto",
        "goal": goal,
        "plan_digest": "",
        "target": FANOUT_CAP,
        "slots": {"code_edit": 3, "llm_io": 5},
        "limits_at": now,
        "pace": "ON_TRACK",
        "steer_sha": "",
        "baseline": _git_baseline(repo_cwd),
        "tasks": {},
        "attempts": {},
        "notes": [],
        "created_at": now,
        "updated_at": now,
        "last": {"rev": 1, "epoch": 1, "at": now, "verb": "init", "events": []},
    }
    if sprint_marker is not None:
        state["sprint"] = sprint_marker
    _save_state(rd, state, state["last"])
    return {"run_id": run_id, "epoch": 1, "rev": 1, "status": "INIT", "fence": fence}


def _live_attempts(state: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {did: a for did, a in state["attempts"].items() if a["state"] in ACTIVE_ATTEMPT_STATES}


def _apply_one_event(
    rd: pathlib.Path,
    state: Dict[str, Any],
    ev: Dict[str, Any],
    now: int,
    repo_cwd: Optional[str],
    pending_voids: List[pathlib.Path],
) -> Dict[str, Any]:
    etype = str(ev.get("type") or "")
    if etype == "set":
        allowed = {"plan_digest", "target", "slots", "limits_at", "pace", "steer_sha", "lang"}
        k = str(ev.get("field") or "")
        if k not in allowed:
            raise GovError(EXIT_BAD_INPUT, f"disallowed set field: {k}")
        state[k] = ev.get("value")
        if k == "slots":
            state["limits_at"] = now
        return {"type": "set", "field": k}

    if etype == "note":
        kind = str(ev.get("kind") or "next")
        if kind not in ("next", "decision", "risk", "drift"):
            raise GovError(EXIT_BAD_INPUT, "invalid note kind")
        _append_note(state, kind, str(ev.get("text") or "").strip()[:300])
        return {"type": "note", "kind": kind}

    if etype == "task":
        tid = str(ev.get("id") or "").strip()
        if not tid or len(tid.encode("utf-8")) > 64:
            raise GovError(EXIT_BAD_INPUT, "task id must be 1..64 bytes")
        if tid not in state["tasks"] and len(state["tasks"]) >= TASK_CAP:
            raise GovError(EXIT_GUARD, "TASK_CAP")
        grant = ev.get("grant")
        if grant is not None:
            if not isinstance(grant, dict):
                raise GovError(EXIT_BAD_INPUT, "grant must be object")
            sum_g = sum(
                int((t.get("grant") or {}).get("slots", 0))
                for k, t in state["tasks"].items()
                if k != tid and isinstance(t.get("grant"), dict) and t.get("state") == "open"
            )
            root_slots = int(state.get("target", FANOUT_CAP))
            if sum_g + int(grant.get("slots", 0)) > root_slots:
                raise GovError(EXIT_GUARD, "GRANT_OVERALLOC")
        spec = {
            "wave": int(ev.get("wave", 0) or 0),
            "class": str(ev.get("class") or "code_edit"),
            "pool": str(ev.get("pool") or "default"),
            "claim": str(ev.get("claim") or "wrapper"),
            "writes": list(ev.get("writes") or []),
            "deps": list(ev.get("deps") or []),
            "gates": list(ev.get("gates") or []),
            "soft_s": int(ev.get("soft_s", 1800) or 1800),
            "hard_s": int(ev.get("hard_s", 5400) or 5400),
            "grant": grant,
            "state": "open",
        }
        prev_t = state["tasks"].get(tid)
        if prev_t is not None:
            if prev_t == spec:
                return {"type": "task", "id": tid, "duplicate": True}
            if prev_t["state"] != "open" or any(a["task"] == tid for a in state["attempts"].values()):
                raise GovError(EXIT_GUARD, f"TASK_ALREADY_EXISTS:{tid}")
        state["tasks"][tid] = spec
        return {"type": "task", "id": tid}

    if etype == "drop":
        tid = str(ev.get("id") or "")
        if tid not in state["tasks"]:
            raise GovError(EXIT_BAD_INPUT, f"unknown task: {tid}")
        state["tasks"][tid]["state"] = "dropped"
        return {"type": "drop", "id": tid}

    if etype == "dispatch":
        if state["status"] not in DISPATCH_STATES:
            raise GovError(EXIT_GUARD, f"dispatch disallowed in {state['status']}")
        tid = str(ev.get("task") or "")
        if tid not in state["tasks"]:
            raise GovError(EXIT_BAD_INPUT, f"unknown task: {tid}")
        t = state["tasks"][tid]
        if t["state"] != "open":
            raise GovError(EXIT_GUARD, f"task not open: {t['state']}")
        for dep in t.get("deps") or []:
            if state["tasks"].get(dep, {}).get("state") != "done":
                raise GovError(EXIT_GUARD, f"DEP_NOT_DONE:{dep}")
        # Must reconcile all prior-epoch live attempts before any new dispatch
        epoch = int(state["epoch"])
        if _must_reconcile(state):
            raise GovError(EXIT_GUARD, "RECONCILE_FIRST")
        # Stale slots guard (>900s)
        if now - int(state.get("limits_at", now)) > 900:
            raise GovError(EXIT_GUARD, "STALE_SLOTS")

        prior = [a for a in state["attempts"].values() if a["task"] == tid]
        # Idempotent duplicate check for active or completed attempt
        active_same = [
            did for did, a in state["attempts"].items()
            if a["task"] == tid and a["state"] in ACTIVE_ATTEMPT_STATES
        ]
        if active_same:
            return {"type": "dispatch", "spawn": False, "duplicate": True, "dispatch_id": active_same[0]}
        attempt_n = int(ev.get("attempt") or (len(prior) + 1))
        if attempt_n > ATTEMPT_CAP:
            raise GovError(EXIT_GUARD, "ATTEMPT_CAP")
        did = _make_dispatch_id(state["run_id"], tid, attempt_n)
        if did in state["attempts"]:
            return {"type": "dispatch", "spawn": False, "duplicate": True, "dispatch_id": did}

        # Fanout caps
        live = _live_attempts(state)
        cap = WAVE0_CAP if state["status"] == "INIT" else FANOUT_CAP
        if len(live) >= cap:
            raise GovError(EXIT_GUARD, "FANOUT_CAP")
        # Write-scope collision against all live and blocked (dirty_unknown) attempts
        held_tasks = [
            a["task"]
            for a in state["attempts"].values()
            if a["state"] in ACTIVE_ATTEMPT_STATES or a["state"] == "blocked"
        ]
        for ht in held_tasks:
            if any(writes_collide(wa, wb) for wa in t["writes"] for wb in state["tasks"][ht]["writes"]):
                raise GovError(EXIT_GUARD, f"WRITE_COLLISION:{ht}")

        state["attempts"][did] = {
            "task": tid,
            "n": attempt_n,
            "state": "intent",
            "epoch": epoch,
            "verified_epoch": epoch,
            "at": now,
            "due": now + int(t["soft_s"]),
            "handle": None,
            "report": None,
        }
        return {"type": "dispatch", "spawn": True, "duplicate": False, "dispatch_id": did}

    if etype == "ack":
        did, att = _require_attempt(state, ev)
        if att["state"] in TERMINAL_ATTEMPT_STATES:
            raise GovError(EXIT_GUARD, f"ATTEMPT_TERMINAL:{att['state']}")
        res = str(ev.get("result") or "active")
        if res not in ("active", "unknown"):
            raise GovError(EXIT_BAD_INPUT, "ack result must be active|unknown")
        att["state"] = "dispatch_unknown" if res == "unknown" else "active"
        if res == "active":
            att["handle"] = ev.get("handle")
        att["verified_epoch"] = int(state["epoch"])
        return {"type": "ack", "dispatch_id": did, "state": att["state"]}

    if etype == "report":
        did, att = _require_attempt(state, ev)
        rep = ev.get("report")
        if not isinstance(rep, dict):
            raise GovError(EXIT_BAD_INPUT, "report object required")
        _validate_report(rep, did)
        if att["state"] in TERMINAL_ATTEMPT_STATES:
            if att["state"] == rep["outcome"]:
                return {"type": "report", "dispatch_id": did, "outcome": att["state"], "duplicate": True}
            raise GovError(EXIT_GUARD, f"ATTEMPT_TERMINAL:{att['state']}")
        return {"type": "report", "dispatch_id": did, "outcome": _apply_report(state, att, rep)}

    if etype == "reconcile":
        did, att = _require_attempt(state, ev)
        if att["state"] in TERMINAL_ATTEMPT_STATES:
            return {"type": "reconcile", "dispatch_id": did, "resolution": "already_terminal"}
        t = state["tasks"][att["task"]]
        obs = str(ev.get("observed") or "").lower()
        dirty = bool(ev.get("worktree_dirty", state.get("sprint") is not None))
        att_dir = rd / "attempts" / did
        rep_file, exit_file, void_file = att_dir / "report.json", att_dir / "exit", att_dir / "void"
        if any(os.path.islink(p) for p in (rd / "attempts", att_dir, exit_file)):
            raise GovError(EXIT_BAD_INPUT, "symlinked attempt path")

        # Priority 1: report.json always wins (O_NOFOLLOW + size cap; skipped on sprint runs)
        if state.get("sprint") is None and os.path.lexists(rep_file):
            rep = _read_report_safe(rep_file)
            _validate_report(rep, did)
            _apply_report(state, att, rep)
            return {"type": "reconcile", "dispatch_id": did, "resolution": "report"}

        # Priority 2: recognize existing void tombstone or queue deferred write
        epoch = int(state["epoch"])
        claim = t.get("claim", "wrapper")
        can_void = not dirty and (claim == "wrapper" or (claim == "prompt" and obs in ("absent", "dead")))
        if (void_file.is_file() and not os.path.islink(void_file)) or (can_void and not os.path.lexists(att_dir)):
            if not (void_file.is_file() and not os.path.islink(void_file)):
                pending_voids.append(att_dir)
            att["state"], att["verified_epoch"] = "failed", epoch
            return {"type": "reconcile", "dispatch_id": did, "resolution": "void_tombstone"}

        # Priority 3: exit file or dead observation (dirty worktree stays blocked holding lock!)
        if exit_file.is_file() or obs == "dead":
            att["state"], att["verified_epoch"] = ("blocked" if dirty else "failed"), epoch
            res = "dirty_blocked" if dirty else "lost_failed"
        elif obs == "alive":
            att["state"], att["due"], att["verified_epoch"] = "active", now + int(t["soft_s"]), epoch
            res = "alive"
        else:
            att["state"], att["verified_epoch"] = "dispatch_unknown", epoch
            res = "stay_unknown"
        return {"type": "reconcile", "dispatch_id": did, "resolution": res}

    if etype == "transition":
        to_st = str(ev.get("to") or "")
        cur = state["status"]
        if to_st not in STATES:
            raise GovError(EXIT_BAD_INPUT, f"invalid state: {to_st}")
        allowed = set(ALLOWED_TRANSITIONS.get(cur, ()))
        if cur == "PAUSED" and state.get("resume_to"):
            allowed.add(str(state["resume_to"]))
        if to_st not in allowed:
            raise GovError(EXIT_GUARD, f"invalid transition {cur}->{to_st}")

        if to_st == "WAVE0_IGNITED":
            if not any(a["state"] in ("active", "done") for a in state["attempts"].values()):
                raise GovError(EXIT_GUARD, "WAVE0_REQUIRES_ACTIVE_OR_DONE")
        elif to_st == "RAMPING":
            if not state.get("plan_digest"):
                raise GovError(EXIT_GUARD, "PLAN_DIGEST_REQUIRED")
            if any(a["state"] == "dispatch_unknown" for a in state["attempts"].values()):
                raise GovError(EXIT_GUARD, "DISPATCH_UNKNOWN_PRESENT")
        elif to_st == "CLOSED":
            if any(t["state"] == "open" for t in state["tasks"].values()):
                raise GovError(EXIT_GUARD, "OPEN_TASKS_REMAIN")
            if _live_attempts(state):
                raise GovError(EXIT_GUARD, "LIVE_ATTEMPTS_REMAIN")
            drift = _repo_drift(str(state.get("baseline") or ""), repo_cwd)
            has_drift_note = any(n.get("kind") == "drift" for n in (state.get("notes") or []))
            if drift and not has_drift_note:
                raise GovError(EXIT_GUARD, "UNEXPLAINED_REPO_DRIFT")

        if to_st in ("PAUSED", "HANDOFF_PENDING") and cur not in ("PAUSED", "HANDOFF_PENDING"):
            state["resume_to"] = cur
        if cur == "PAUSED" and to_st != "HANDOFF_PENDING":
            state["resume_to"] = None
        state["status"] = to_st
        return {"type": "transition", "from": cur, "to": to_st}

    raise GovError(EXIT_BAD_INPUT, f"unknown event type: {etype}")


def _apply_locked(
    rd: pathlib.Path,
    state: Dict[str, Any],
    fence: str,
    events: Sequence[Dict[str, Any]],
    *,
    repo_cwd: Optional[str] = None,
    now: int,
    allow_sprint: bool = False,
    pre_commit: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    _check_fence(state, fence)
    if state.get("sprint") is not None and not allow_sprint:
        raise GovError(EXIT_GUARD, "SPRINT_MANAGED_RUN")
    # All-or-nothing: work on deep copy and defer void writes until batch validates
    draft = json.loads(json.dumps(state))
    pending_voids: List[pathlib.Path] = []
    results = [_apply_one_event(rd, draft, ev, now, repo_cwd, pending_voids) for ev in events]
    if pre_commit is not None:
        pre_commit(draft)
    for att_dir in pending_voids:
        try:
            att_dir.mkdir(parents=True, exist_ok=False)
            atomic_write_bytes(str(att_dir / "void"), b"void\n", mode=0o644)
        except FileExistsError:
            if not (att_dir / "void").is_file():
                raise GovError(EXIT_GUARD, f"RECONCILE_RACE:{att_dir.name}")
    draft["epoch_rev"] = int(state["epoch_rev"]) + 1
    _commit_state(rd, draft, now, "apply", events=results)
    return {"rev": draft["rev"], "status": draft["status"], "results": results}


def gov_apply(
    run_dir: str,
    fence: str,
    events: Sequence[Dict[str, Any]],
    *,
    repo_cwd: Optional[str] = None,
    now_ts: Optional[int] = None,
) -> Dict[str, Any]:
    """Atomically apply 1..64 events under call-scoped kernel lock and fence CAS."""
    if not events or len(events) > MAX_BATCH_EVENTS:
        raise GovError(EXIT_BAD_INPUT, f"events batch must have 1..{MAX_BATCH_EVENTS} items")
    rd = pathlib.Path(run_dir)
    now = int(now_ts if now_ts is not None else time.time())
    with file_lock(str(rd / "lock")):
        return _apply_locked(rd, _load_state(rd), fence, events, repo_cwd=repo_cwd, now=now)


def _clip_utf8(text: str, max_bytes: int) -> str:
    return text.encode("utf-8")[:max(0, max_bytes)].decode("utf-8", errors="ignore")


def render_handoff_md(state: Dict[str, Any]) -> str:
    """Render <= 4,096 B UTF-8 HANDOFF.md preserving JSON header + up to 5 in-flight rows."""
    live = [
        {"d": did, "t": _clip_utf8(str(a["task"]), 64), "n": a["n"], "s": a["state"]}
        for did, a in sorted(state["attempts"].items())
        if a["state"] in ACTIVE_ATTEMPT_STATES
    ][:5]
    counts = {"open": 0, "done": 0, "dropped": 0}
    for t in state["tasks"].values():
        k = t["state"] if t["state"] in counts else "open"
        counts[k] += 1
    hdr_obj = {
        "schema": HANDOFF_SCHEMA,
        "run_id": _clip_utf8(str(state["run_id"]), 64),
        "epoch": state["epoch"],
        "rev": state["rev"],
        "resume_to": state.get("resume_to") or state["status"],
        "lang": state.get("lang", "auto"),
        "in_flight": live,
        "tasks": counts,
    }
    header = "```json\n" + json.dumps(hdr_obj, ensure_ascii=False, separators=(",", ":")) + "\n```\n\n"
    rem = MAX_HANDOFF_BYTES - len(header.encode("utf-8"))
    goal_body = _clip_utf8(str(state.get("goal") or ""), min(600, max(0, rem - 16)))
    out = _clip_utf8(header + f"## goal\n{goal_body}\n", MAX_HANDOFF_BYTES)

    notes_by_kind: Dict[str, List[str]] = {"next": [], "decision": [], "risk": [], "drift": []}
    for n in state.get("notes") or []:
        k = str(n.get("kind") or "next")
        if k in notes_by_kind:
            notes_by_kind[k].append(str(n.get("text") or ""))

    for kind in ("next", "decision", "risk", "drift"):
        if not notes_by_kind[kind]:
            continue
        sec = f"\n## {kind}\n" + "\n".join(f"- {x}" for x in notes_by_kind[kind]) + "\n"
        if len((out + sec).encode("utf-8")) <= MAX_HANDOFF_BYTES:
            out += sec
        else:
            avail = MAX_HANDOFF_BYTES - len(out.encode("utf-8")) - 16
            if avail > 16:
                out += _clip_utf8(sec, avail) + "\n[truncated]\n"
            break
    return _clip_utf8(out, MAX_HANDOFF_BYTES)


def gov_handoff(
    run_dir: str,
    *,
    fence: Optional[str] = None,
    accept_epoch: Optional[int] = None,
    takeover_reason: Optional[str] = None,
    now_ts: Optional[int] = None,
) -> Dict[str, Any]:
    """Offer HANDOFF.md or accept CAS succession (epoch+1, rotates fence)."""
    rd = pathlib.Path(run_dir)
    now = int(now_ts if now_ts is not None else time.time())
    with file_lock(str(rd / "lock")):
        state = _load_state(rd)
        if accept_epoch is None:
            _check_fence(state, fence or "")
            if state["status"] in TERMINAL_STATES:
                raise GovError(EXIT_GUARD, "terminal state cannot hand off")
            if state["status"] != "HANDOFF_PENDING":
                if state["status"] == "PAUSED":
                    state["paused_from"] = state.get("resume_to")
                state["resume_to"], state["status"] = state["status"], "HANDOFF_PENDING"
            md = render_handoff_md(state)
            atomic_write_bytes(str(rd / "HANDOFF.md"), md.encode("utf-8"), mode=0o644)
            _commit_state(rd, state, now, "handoff_offer")
            return {"status": state["status"], "epoch": state["epoch"], "handoff_bytes": len(md.encode("utf-8"))}

        if int(state["epoch"]) != int(accept_epoch):
            raise GovError(EXIT_FENCE, f"CAS epoch mismatch: expected {state['epoch']}, got {accept_epoch}")
        if state["status"] != "HANDOFF_PENDING" and not takeover_reason:
            raise GovError(EXIT_GUARD, "not in HANDOFF_PENDING; pass --takeover REASON only if dead")
        if state["status"] in TERMINAL_STATES:
            raise GovError(EXIT_GUARD, "terminal state cannot be taken over")

        new_epoch = int(state["epoch"]) + 1
        new_fence = _make_fence(new_epoch)
        state["epoch"], state["epoch_rev"], state["holder"] = new_epoch, 0, _hash_fence(new_fence)
        state["status"] = str(
            state.get("resume_to")
            or (state["status"] if state.get("sprint") and state["status"] != "HANDOFF_PENDING" else "INIT")
        )
        state["resume_to"] = state.pop("paused_from", None) if state["status"] == "PAUSED" else None
        if takeover_reason:
            _append_note(state, "decision", f"takeover:{takeover_reason[:120]}")
        _commit_state(rd, state, now, "handoff_accept", takeover=bool(takeover_reason))
        return {
            "run_id": state["run_id"],
            "epoch": new_epoch,
            "status": state["status"],
            "fence": new_fence,
            "must_reconcile": _must_reconcile(state),
        }


def gov_status(
    run_dir: str,
    *,
    fence: Optional[str] = None,
    wait_sec: int = 0,
    poll_sec: float = 15.0,
    probe_interval_sec: float = 300.0,
    probe_cb: Optional[Callable[[], Optional[str]]] = None,
    repo_cwd: Optional[str] = None,
) -> Tuple[int, Dict[str, Any]]:
    """Read-only status with optional 0-token wait loop (<=3000s prevents 60m cache cliff)."""
    if wait_sec < 0 or wait_sec > MAX_WAIT_SEC:
        raise GovError(EXIT_BAD_INPUT, f"--wait must be in 0..{MAX_WAIT_SEC} (<=50m prevents 60m cache cliff)")
    rd = pathlib.Path(run_dir)

    def _inspect(probe_wake: Optional[str] = None) -> Tuple[int, Dict[str, Any]]:
        state = _load_state(rd)
        if fence is not None:
            _check_fence(state, fence)
        wake: List[str] = []
        must_rec = _must_reconcile(state)
        for did, a in state["attempts"].items():
            if a["state"] == "dispatch_unknown":
                wake.append(f"unknown:{did}")
            elif (rd / "attempts" / did / "report.json").is_file() and a["state"] in ACTIVE_ATTEMPT_STATES:
                wake.append(f"report:{did}")
        steer_file = rd / "steer.txt"
        steer_sha = ""
        if steer_file.is_file():
            raw = steer_file.read_bytes()[:1024]
            steer_sha = hashlib.sha256(raw).hexdigest()[:16]
            if steer_sha != str(state.get("steer_sha") or ""):
                wake.append("steer")
        if probe_wake:
            wake.append(probe_wake)
        summary = {
            "schema": GOV_SCHEMA,
            "run_id": state["run_id"],
            "rev": state["rev"],
            "epoch": state["epoch"],
            "status": state["status"],
            "lang": state.get("lang", "auto"),
            "live_attempts": len(_live_attempts(state)),
            "must_reconcile": must_rec,
            "handoff_due": int(state["epoch_rev"]) >= HANDOFF_DUE_REVS,
            "repo_drift": _repo_drift(str(state.get("baseline") or ""), repo_cwd),
            "steer_sha": steer_sha,
            "wake": sorted(set(wake)),
        }
        return (EXIT_WAKE if wake else EXIT_OK, summary)

    if wait_sec == 0:
        return _inspect()

    start = time.monotonic()
    last_probe = start
    last_hit: Optional[str] = None
    while True:
        now_m = time.monotonic()
        probe_wake = None
        if probe_cb is not None and (now_m - last_probe) >= probe_interval_sec:
            last_probe = now_m
            sig = probe_cb()
            if sig and sig == last_hit:
                probe_wake = f"probe:{sig}"
            last_hit = sig
        rc, snap = _inspect(probe_wake)
        if rc == EXIT_WAKE:
            return (EXIT_WAKE, snap)
        left = wait_sec - (time.monotonic() - start)
        if left <= 0:
            return (EXIT_KEEPALIVE, snap)
        time.sleep(min(poll_sec, left))
