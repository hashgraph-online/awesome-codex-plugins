"""Shared schema, Git plumbing, CAS, brief, profile, and heartbeat store for team federation."""

from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import math
import os
import pathlib
import re
import secrets
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple, Union

from . import io_safety as _io
from . import ops as _ops

TEAM_REPO_ENV = "SWARM_IT_TEAM_REPO"
TEAM_SCHEMA = 1
PROTO_VERSION = 2
DEFAULT_REF = "refs/heads/main"
HEARTBEAT_REF = "refs/heads/team-heartbeats"
RESERVE_FLOOR_BP = 1000  # 10.00% hard floor (INV-3)
RESERVE_FLOOR_PCT = 10.0
DEFAULT_LEASE_SEC = 14400
MAX_LEASE_SEC = 86400
DEFAULT_CLOCK_SKEW_SEC = 300
DEFAULT_HEARTBEAT_TTL_SEC = 21600
DEFAULT_CACHE_STALE_SEC = 900
DEFAULT_AUTO_SYNC_SEC = 30.0
DEFAULT_FETCH_TIMEOUT_SEC = 5.0
DEFAULT_AUTO_FETCH_TIMEOUT_SEC = 3.0
DEFAULT_VERIFY_TIMEOUT_SEC = 60.0
HEARTBEAT_TIMEOUT_SEC = 3.0
HEARTBEAT_MAX_BYTES = 1024
HEARTBEAT_MAX_FILES = 200
HEARTBEAT_MAX_PER_CLAIM = 240
HEARTBEAT_MIN_GAP_SEC = 15.0
HEARTBEAT_PRUNE_SEC = 86400
MAX_JSON_BYTES = 65536
MAX_ALIGN_PACK_BYTES = 32768
MAX_BRIEF_BYTES = 65536
MAX_CHANGED_FILES = 200
MAX_CAS_TRIES = 8
MAX_BACKOFF_SEC = 4.0
DEFAULT_TASK_BUDGET_PCT = 5.0
DEFAULT_MAX_TASKS = 50
DEFAULT_MAX_CONCURRENT = 3
QA_MAX_QUESTIONS = 5
BLOCK_WINDOW_SEC = 86400
BLOCK_TOTAL_SEC = 172800
PROFILE_TAIL_BYTES = 8192
GIT_IDENTITY_NAME = "swarm-it-team"
GIT_IDENTITY_EMAIL = "noreply@localhost"

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_HEX_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_TOKEN_RE = re.compile(r"^[0-9a-f]{16,64}$")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")
_ASCII_STEP_RE = re.compile(r"^[\x20-\x7e]{1,120}$")
_IDX_SEG_RE = re.compile(r"\[\d+\]")
_FLAGSHIP_TOK_RE = re.compile(r"(?:opus|o3|o1|gpt-5|gemini-pro|flagship|codex|claude)", re.I)
_LEAN_TOK_RE = re.compile(r"(?:flash|lite|haiku|lean|mini|nano)", re.I)
_SAFE_ARG_RE = re.compile(r"^[A-Za-z0-9._:/@+\-=]+$")
_BARE_EXE_RE = re.compile(r"^[A-Za-z0-9._+\-]+$")
_LOCAL_QUOTA_SOURCES = frozenset({"codex_telemetry", "claude_telemetry"})
_TIERS = frozenset({"T1", "T2", "T3", "T4"})
_MODEL_TIERS = frozenset({"flagship", "standard", "lean"})
_SIZE_BUDGET_PCT = {"S": 2.0, "M": 5.0, "L": 10.0}
_CLAIM_STATES = frozenset({"active", "released", "done"})
_RESULT_STATUSES = frozenset({"completed", "failed", "blocked"})
_VERDICTS = frozenset({"PASS", "DRIFT", "BLOCK", "REQUEST_CHANGES"})
_CHECK_STATES = frozenset({"pass", "fail", "skipped"})
_HB_PHASES = frozenset({"claimed", "preparing", "coding", "testing", "pushing", "done", "failed", "blocked"})
_ISOLATION_LEVELS = frozenset({"full", "partial", "none"})
_CONTRACT_KEYS = frozenset({"expected_files", "min_bytes", "json_validate", "summary_field"})
_PROFILE_KEYS = frozenset({"argv", "timeout_sec", "repos", "gate_paths"})
_ACCEPT_KEYS = frozenset({"id", "text", "check"})
_WAIT_KEYS = frozenset({"qa_seq", "blocked_at"})
_QA_ITEM_KEYS = frozenset(
    {"qa_seq", "asked_by", "question", "options", "asked_at", "answered_by", "reply", "answered_at", "lease_revived"}
)
_TELEMETRY_KEYS = frozenset(
    {
        "wall_sec", "input_tokens", "cached_tokens", "output_tokens", "reasoning_tokens",
        "quota_pct_before", "quota_pct_after", "quota_delta_pct",
        "concurrent_sessions_detected", "quota_delta_confounded", "isolation",
    }
)
_ALIGN_FIELDS = ("base_oid", "goal", "acceptance", "non_goals", "brief_ref", "brief_sha256",
                 "verify_profile", "reviewers")
_V2_OPT_TASK_FIELDS = ("base_oid", "goal", "acceptance", "non_goals", "brief_ref", "brief_sha256",
                        "verify_profile", "reviewers")
_STR_LIMITS = {
    "tasks.goal": 600, "tasks.acceptance.text": 400, "verdicts.reason": 1000,
    "qa.items.question": 500, "qa.items.reply": 1000,
}

_TEAM_KEYS = frozenset(
    {
        "schema", "team_id", "ref", "reserve_floor_pct", "authorized_paid",
        "reset_policy", "default_lease_sec", "clock_skew_sec", "heartbeat_ttl_sec",
    }
)
_MEMBER_KEYS = frozenset(
    {
        "schema", "member_id", "epoch", "opt_in", "status", "authorized_paid",
        "updated_at", "max_tasks", "max_concurrent", "allowed_repos",
        "allowed_branch_prefixes", "quotas",
    }
)
_QUOTA_KEYS = frozenset(
    {
        "provider", "model_tier", "remaining_pct", "reserve_pct",
        "max_contribution_pct", "contributed_pct", "reset_at", "measured_at",
        "expires_at", "is_metered_paid", "authorized_paid",
    }
)
_TASK_KEYS = frozenset(
    {
        "schema", "task_id", "submitter", "repo", "base_ref", "branch_prefix",
        "write_scope", "depends_on", "tier", "priority", "size", "budget_pct",
        "prefer", "output_contract", "max_diff_lines", "brief_path", "summary",
        "allow_gitlinks", "created_at", *_ALIGN_FIELDS,
    }
)
_CLAIM_KEYS = frozenset(
    {
        "schema", "task_id", "claim_id", "epoch", "member_id", "member_epoch",
        "state", "claimed_at", "expires_at", "branch", "reserved_bp",
        "base_oid", "used_pct", "released_at", "completed_at",
        "lease_sec", "wait", "frozen_sec", "qa_seq", "used_bp_so_far",
        "prev_branch", "prev_commit_oid",
    }
)
_RESULT_KEYS = frozenset(
    {
        "schema", "task_id", "claim_id", "epoch", "member_id", "branch",
        "commit_oid", "base_oid", "status", "completed_at", "used_pct",
        "scope_verdict", "contract_ok", "changed_files", "changed_files_total",
        "summary", "telemetry", "profile_sha256",
    }
)
_VERDICT_KEYS = frozenset(
    {
        "schema", "task_id", "claim_id", "epoch", "commit_oid", "base_oid",
        "verifier", "verdict", "contract_ok", "changed_files",
        "changed_files_total", "verified_at", "reason", "checks", "attested", "diff_acked",
    }
)
_CAP_KEYS = frozenset({"schema", "member_id", "proto", "updated_at"})
_QA_KEYS = frozenset({"schema", "task_id", "claim_id", "epoch", "items"})
_HEARTBEAT_KEYS = frozenset(
    {
        "schema", "task_id", "claim_id", "epoch", "member_id", "phase", "seq",
        "elapsed_sec", "input_tokens", "output_tokens", "last_step", "updated_at",
    }
)
_BUCKET_KEYS = {
    "team": _TEAM_KEYS, "members": _MEMBER_KEYS, "tasks": _TASK_KEYS, "claims": _CLAIM_KEYS,
    "results": _RESULT_KEYS, "verdicts": _VERDICT_KEYS, "caps": _CAP_KEYS, "qa": _QA_KEYS,
}


class TeamError(RuntimeError):
    """Domain error mapped to a stable non-zero exit code."""

    def __init__(self, code: str, message: str, exit_code: int = 2) -> None:
        clean = _io.cjk_boundary_redact(str(message))[:240]
        super().__init__(clean)
        self.code = code
        self.message = clean
        self.exit_code = exit_code


# ---------------------------------------------------------------------------
# Time, validation, redaction, and quota math helpers
# ---------------------------------------------------------------------------

def _require(cond: Any, code: str, message: str, exit_code: int = 2) -> None:
    if not cond:
        raise TeamError(code, message, exit_code)


def _is_int(v: Any) -> bool:
    return type(v) is int


def _is_num(v: Any) -> bool:
    return type(v) in (int, float) and math.isfinite(float(v))


def _is_str_list(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _is_match(v: Any, rx: "re.Pattern[str]") -> bool:
    return isinstance(v, str) and bool(rx.match(v))


def _opt_ok(v: Any, pred: Callable[[Any], bool]) -> bool:
    return v is None or pred(v)


def _now_ts(now_override: Optional[str] = None) -> float:
    if now_override:
        ts = _parse_ts(now_override)
        if ts is None:
            raise TeamError("BAD_TIMESTAMP", "invalid --now timestamp")
        return ts
    return dt.datetime.now(dt.timezone.utc).timestamp()


def _parse_ts(val: Any) -> Optional[float]:
    if not isinstance(val, str) or not val.strip():
        return None
    s = val.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.timestamp()


def _fmt_iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _to_bp(val: Any, name: str, *, lo: int = 0, hi: int = 10000, mode: str = "nearest") -> int:
    if not _is_num(val):
        raise TeamError("BAD_NUMBER", f"{name} must be a finite number")
    f = float(val)
    if f < (lo / 100.0) or f > (hi / 100.0):
        raise TeamError("OUT_OF_RANGE", f"{name} must be in [{lo / 100.0}, {hi / 100.0}]")
    scaled = f * 100.0
    bp = int(math.floor(scaled + 1e-9)) if mode == "floor" else (
        int(math.ceil(scaled - 1e-9)) if mode == "ceil" else int(round(scaled))
    )
    if bp < lo or bp > hi:
        raise TeamError("OUT_OF_RANGE", f"{name} must be in [{lo / 100.0}, {hi / 100.0}]")
    return bp


def _check_id(raw: Any, label: str = "id") -> str:
    _require(isinstance(raw, str) and _ID_RE.match(raw) and ".." not in raw, "BAD_ID", f"invalid {label}")
    return raw


def _check_clean_str(raw: Any, label: str, max_len: int = 240, *, allow_empty: bool = False) -> str:
    _require(isinstance(raw, str) and not _CTRL_RE.search(raw), "BAD_INPUT", f"{label} must be clean string")
    s = raw.strip()
    _require((allow_empty or s) and len(s) <= max_len, "BAD_INPUT", f"{label} empty or exceeds {max_len} chars")
    _require(_io.cjk_boundary_redact(s) == s, "LEAK_BLOCKED",
             f"{label} contains sensitive data (secret, email, or home path)", 3)
    return s


def _sanitize_text(raw: str, max_len: int = 200) -> str:
    return _io.cjk_boundary_redact(_CTRL_RE.sub(" ", str(raw))).strip()[:max_len]


def _check_keys(obj: Any, allowed: Union[Set[str], FrozenSet[str]], label: str) -> Dict[str, Any]:
    if not isinstance(obj, dict):
        raise TeamError("BAD_SCHEMA", f"{label} must be a JSON object")
    extra = sorted(set(obj.keys()) - set(allowed))
    if extra:
        raise TeamError("UNKNOWN_KEY", f"{label} has unexpected keys: {extra}")
    return obj


def _is_valid_branch_name(branch: str) -> bool:
    if (
        not branch or len(branch) > 200 or branch.startswith("-") or branch in ("HEAD", "@")
        or "@{" in branch or _CTRL_RE.search(branch)
    ):
        return False
    try:
        proc = subprocess.run(
            ["git", "check-ref-format", f"refs/heads/{branch}"],
            capture_output=True, text=True, env=_safe_git_env(), timeout=2.0, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def _check_branch_prefix(prefix: str) -> str:
    _require(not _CTRL_RE.search(prefix) and isinstance(prefix, str) and len(prefix) <= 120 and prefix.endswith("/"),
             "BAD_PREFIX", "branch prefix must be <=120 chars and end with '/'")
    _require(not (prefix.startswith(("-", "/")) or ".." in prefix or "\\" in prefix or "*" in prefix
                  or "@{" in prefix or not _is_valid_branch_name(prefix + "probe")),
             "BAD_PREFIX", "unsafe or invalid branch prefix")
    return prefix


def _check_branch_name(branch: str) -> str:
    _require(isinstance(branch, str) and _is_valid_branch_name(branch), "BAD_BRANCH", "invalid branch name")
    return branch


def _check_oid_or_ref(val: str, label: str = "base_ref") -> str:
    s = _check_clean_str(val, label, 128)
    _require(not (s in ("HEAD", "@") or "@{" in s or s.startswith("-") or "\\" in s or ".." in s),
             "BAD_REF", f"ambiguous or unsafe {label}")
    _require(_HEX_RE.match(s) or _is_valid_branch_name(s), "BAD_REF", f"invalid {label}")
    return s


def _has_sensitive_segment(path_str: str) -> bool:
    return any(_io.is_sensitive_filename(seg) for seg in path_str.replace("\\", "/").split("/") if seg)


def _parse_scope(raw: str, default_repo: str) -> Tuple[str, str]:
    """Canonicalize 'repo:path' or bare 'path' into (repo_id, norm_rel_path)."""
    if not isinstance(raw, str) or len(raw) > 220 or _CTRL_RE.search(raw) or "\\" in raw:
        raise TeamError("BAD_SCOPE", "unsafe write_scope entry")
    s = raw.strip()
    repo_part, path_part = s.split(":", 1) if ":" in s else (default_repo, s)
    repo_id = _check_id(repo_part, "scope repo")
    p = path_part.strip()
    if p in ("", ".", "*", "**"):
        return (repo_id, "")
    while p.startswith("./"):
        p = p[2:]
    if p.endswith("/**"):
        p = p[:-3]
    elif p.endswith("/*"):
        p = p[:-2]
    p = p.rstrip("/")
    if not p or p in (".", "*", "**"):
        return (repo_id, "")
    if any(ch in p for ch in ("*", "?", "[", "]")):
        raise TeamError("BAD_SCOPE", "glob wildcards are not allowed inside write_scope paths")
    if not _io.is_safe_rel_path(p):
        raise TeamError("BAD_SCOPE", "traversal or unsafe path in write_scope")
    norm = _io.norm_rel_posix(p).rstrip("/")
    if not norm or norm == ".." or norm.startswith("../") or "/../" in norm:
        raise TeamError("BAD_SCOPE", "escaped path in write_scope")
    if _has_sensitive_segment(norm):
        raise TeamError("SENSITIVE_SCOPE", "sensitive path rejected in write_scope", 3)
    return (repo_id, norm)


def _canonical_scope_str(raw: str, default_repo: str) -> str:
    repo_id, path = _parse_scope(raw, default_repo)
    out = f"{repo_id}:{path}" if path else f"{repo_id}:"
    if len(out) > 220:
        raise TeamError("BAD_SCOPE", "write_scope exceeds 220 chars")
    return out


def _scopes_collide(a: Tuple[str, str], b: Tuple[str, str]) -> bool:
    if a[0] != b[0]:
        return False
    pa, pb = a[1], b[1]
    return not pa or not pb or pa == pb or pa.startswith(pb + "/") or pb.startswith(pa + "/")


def _any_scope_collision(
    scopes_a: Sequence[Tuple[str, str]], scopes_b: Sequence[Tuple[str, str]]
) -> Optional[str]:
    for sa in scopes_a:
        for sb in scopes_b:
            if _scopes_collide(sa, sb):
                return f"{sa[0]}:{sa[1]}"
    return None


def _check_dag_acyclic(tasks: Dict[str, Dict[str, Any]]) -> None:
    indeg: Dict[str, int] = {tid: 0 for tid in tasks}
    adj: Dict[str, List[str]] = {tid: [] for tid in tasks}
    for tid, task in tasks.items():
        for dep in task.get("depends_on") or []:
            if dep in tasks:
                adj[dep].append(tid)
                indeg[tid] += 1
    q = collections.deque(sorted(tid for tid, d in indeg.items() if d == 0))
    seen = 0
    while q:
        u = q.popleft()
        seen += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    if seen != len(tasks):
        cyc = sorted(tid for tid, d in indeg.items() if d > 0)
        raise TeamError("DAG_CYCLE", f"dependency cycle detected involving {cyc[0]}", 3)


def _compute_quota_bp(
    quota: Dict[str, Any], *, outstanding_bp: int = 0, floor_bp: int = RESERVE_FLOOR_BP
) -> Tuple[int, int, int, int, List[str]]:
    reasons: List[str] = []
    if bool(quota.get("is_metered_paid")) or bool(quota.get("authorized_paid")):
        reasons.append("paid_not_allowed")
    rem_bp = _to_bp(quota.get("remaining_pct", 0.0), "remaining_pct", mode="floor")
    raw_res_bp = _to_bp(quota.get("reserve_pct", RESERVE_FLOOR_PCT), "reserve_pct", mode="ceil")
    res_bp = max(RESERVE_FLOOR_BP, floor_bp, raw_res_bp)
    max_c_bp = _to_bp(quota.get("max_contribution_pct", 0.0), "max_contribution_pct", mode="floor")
    contrib_bp = _to_bp(quota.get("contributed_pct", 0.0), "contributed_pct", mode="ceil")
    rem_avail_bp, cap_avail_bp = max(0, rem_bp - res_bp), max(0, max_c_bp - contrib_bp)
    usable_bp = max(0, min(rem_avail_bp, cap_avail_bp) - max(0, outstanding_bp))
    if rem_avail_bp <= 0:
        reasons.append("at_or_below_reserve")
    elif cap_avail_bp <= 0:
        reasons.append("contribution_cap_reached")
    elif usable_bp <= 0:
        reasons.append("reserved_by_inflight")
    if "paid_not_allowed" in reasons:
        usable_bp = 0
    return (rem_bp, res_bp, cap_avail_bp, usable_bp, reasons)


def _claim_blocks_others(claim: Dict[str, Any], now: float, skew_sec: int) -> bool:
    if claim.get("state") != "active":
        return False
    exp_ts = _parse_ts(claim.get("expires_at"))
    return exp_ts is not None and now <= (exp_ts + skew_sec)


def _member_outstanding_bp(claims: Dict[str, Dict[str, Any]], member_id: str, now: float, skew_sec: int) -> int:
    return sum(
        int(c["reserved_bp"]) for c in claims.values()
        if c.get("member_id") == member_id and _claim_blocks_others(c, now, skew_sec)
    )


def _member_task_counts(
    claims: Dict[str, Dict[str, Any]], member_id: str, now: float, skew_sec: int
) -> Tuple[int, int]:
    active = total = 0
    for c in claims.values():
        if c.get("member_id") != member_id:
            continue
        if _claim_blocks_others(c, now, skew_sec):
            active += 1
            total += 1
        elif c.get("state") == "done":
            total += 1
    return (active, total)


def _redact_json_strings(obj: Any, label: str) -> None:
    if isinstance(obj, str):
        norm_key = _IDX_SEG_RE.sub("", label)
        _check_clean_str(obj, label, max_len=_STR_LIMITS.get(norm_key, 240), allow_empty=True)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _redact_json_strings(item, f"{label}[{idx}]")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _redact_json_strings(str(k), f"{label}.key")
            _redact_json_strings(v, f"{label}.{k}")


def _public_provider_label(raw_prov: str, model_tier: str) -> str:
    if model_tier == "lean":
        base = re.sub(r"-+", "-", _FLAGSHIP_TOK_RE.sub("", raw_prov)).strip("-._") or "team"
        return base if _LEAN_TOK_RE.search(base) else f"{base}-lean"
    if model_tier == "standard":
        base = re.sub(r"-+", "-", _LEAN_TOK_RE.sub("", _FLAGSHIP_TOK_RE.sub("", raw_prov))).strip("-._") or "team"
        return base if "sonnet" in base.lower() else f"{base}-sonnet"
    return raw_prov


def task_has_v2_fields(task: Dict[str, Any]) -> bool:
    return any(task.get(k) not in (None, [], "") for k in _V2_OPT_TASK_FIELDS)


def _require_v2_peers(state: Dict[str, Any]) -> None:
    missing = [
        mid for mid in sorted(state["members"])
        if state["members"][mid].get("opt_in") and state["members"][mid].get("status") == "active"
        and int((state.get("caps", {}).get(mid) or {}).get("proto", 1)) < PROTO_VERSION
    ]
    if missing:
        raise TeamError("PEER_UPGRADE_REQUIRED", f"upgrade peers to proto>={PROTO_VERSION}: {','.join(missing)}", 3)


def make_cap_record(member_id: str, now_iso: str) -> Dict[str, Any]:
    return {"schema": TEAM_SCHEMA, "member_id": member_id, "proto": PROTO_VERSION, "updated_at": now_iso}


# ---------------------------------------------------------------------------
# Hardened Git plumbing & local file paths
# ---------------------------------------------------------------------------

def _safe_git_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    keep = (
        "PATH", "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "LANG", "LC_ALL",
        "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "COMSPEC", "PATHEXT",
        "APPDATA", "LOCALAPPDATA", "SSH_AUTH_SOCK",
    )
    env = {k: os.environ[k] for k in keep if k in os.environ}
    env.update(
        {
            "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "GIT_LITERAL_PATHSPECS": "1",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "https:ssh:file",
            "GIT_AUTHOR_NAME": GIT_IDENTITY_NAME, "GIT_AUTHOR_EMAIL": GIT_IDENTITY_EMAIL,
            "GIT_COMMITTER_NAME": GIT_IDENTITY_NAME, "GIT_COMMITTER_EMAIL": GIT_IDENTITY_EMAIL,
        }
    )
    if extra:
        env.update(extra)
    return env


def _git(
    git_dir: Optional[pathlib.Path], args: Sequence[str], *, input_bytes: Optional[bytes] = None,
    timeout_sec: float = 10.0, work_tree: Optional[pathlib.Path] = None,
    extra_env: Optional[Dict[str, str]] = None, check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    cmd = [
        "git", "-c", "core.hooksPath=/dev/null", "-c", "core.quotepath=false",
        "-c", "submodule.recurse=false", "-c", "core.fsmonitor=false",
        "-c", "diff.external=", "-c", "diff.ignoreSubmodules=none",
    ]
    if work_tree is not None:
        cmd.extend(["-C", str(work_tree)])
    elif git_dir is not None:
        cmd.extend(["--git-dir", str(git_dir)])
    cmd.extend(args)
    try:
        proc = subprocess.run(
            cmd, input=input_bytes, capture_output=True, timeout=timeout_sec,
            env=_safe_git_env(extra_env), check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise TeamError("GIT_TIMEOUT", f"git {args[0]} timed out", 4) from exc
    except OSError as exc:
        raise TeamError("GIT_ERROR", f"git invocation failed: {type(exc).__name__}", 4) from exc
    if check and proc.returncode != 0:
        err = _sanitize_text(proc.stderr.decode("utf-8", errors="replace"), 200)
        raise TeamError("GIT_ERROR", f"git {args[0]} failed: {err}", 4)
    return proc


def _resolve_git_dir(repo_path: pathlib.Path) -> pathlib.Path:
    rp = repo_path.expanduser().resolve()
    if not rp.exists():
        raise TeamError("REPO_MISSING", f"team repo not found: {rp.name}", 2)
    if (rp / "HEAD").is_file() and (rp / "objects").is_dir():
        return rp
    dot_git = rp / ".git"
    if dot_git.is_dir():
        return dot_git
    if dot_git.is_file():
        out = _git(None, ["rev-parse", "--git-dir"], work_tree=rp, check=True).stdout.decode("utf-8").strip()
        p = pathlib.Path(out)
        return p if p.is_absolute() else (rp / p).resolve()
    raise TeamError("BAD_REPO", f"not a git repository: {rp.name}", 2)


def _local_dir(git_dir: pathlib.Path) -> pathlib.Path:
    return git_dir / "swarm-team"


def _policy_path(git_dir: pathlib.Path) -> pathlib.Path:
    return _local_dir(git_dir) / "policy.json"


def _withdrawn_flag(git_dir: pathlib.Path) -> pathlib.Path:
    return _local_dir(git_dir) / "WITHDRAWN"


def _sync_meta_path(git_dir: pathlib.Path) -> pathlib.Path:
    return _local_dir(git_dir) / "last_sync.json"


def _receipt_path(git_dir: pathlib.Path, task_id: str, *, pending: bool = False) -> pathlib.Path:
    suf = ".pending.json" if pending else ".json"
    return _local_dir(git_dir) / "receipts" / f"{_check_id(task_id, 'task_id')}{suf}"


def review_receipt_path(git_dir: pathlib.Path, task_id: str, epoch: int) -> pathlib.Path:
    return _local_dir(git_dir) / "reviews" / f"{_check_id(task_id, 'task_id')}-e{int(epoch)}.json"


def run_receipt_path(git_dir: pathlib.Path, task_id: str) -> pathlib.Path:
    return _local_dir(git_dir) / "runs" / f"{_check_id(task_id, 'task_id')}.json"


def verify_profiles_path(git_dir: pathlib.Path) -> pathlib.Path:
    return _local_dir(git_dir) / "verify_profiles.json"


def heartbeat_lock_path(git_dir: pathlib.Path) -> pathlib.Path:
    return _local_dir(git_dir) / "heartbeat.lock"


def runner_lock_path(git_dir: pathlib.Path) -> pathlib.Path:
    return _local_dir(git_dir) / "runner.lock"


def _validate_ref_full(raw: Any) -> str:
    if not isinstance(raw, str) or not raw.startswith("refs/heads/"):
        raise TeamError("BAD_REF", "invalid coordination ref", 2)
    return f"refs/heads/{_check_branch_name(raw[len('refs/heads/'):])}"


def _read_json_opt(path: pathlib.Path) -> Optional[Dict[str, Any]]:
    if not path.is_file() or path.is_symlink():
        return None
    try:
        data = _io.read_json_strict(str(path))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _load_policy(git_dir: pathlib.Path) -> Dict[str, Any]:
    pp = _policy_path(git_dir)
    if not pp.is_file() or pp.is_symlink():
        raise TeamError("NOT_INITIALIZED", "local team policy missing; run init first", 2)
    data = _io.read_json_strict(str(pp))
    if not isinstance(data, dict):
        raise TeamError("BAD_POLICY", "policy.json must be an object", 2)
    if data.get("ref") is not None:
        data["ref"] = _validate_ref_full(data["ref"])
    return data


def _unlink_quiet(path: pathlib.Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def _default_team_repo() -> pathlib.Path:
    return _io.xdg_data_dir() / "team" / "default.git"


def _resolve_repo_arg(team_repo: Optional[str]) -> pathlib.Path:
    raw = team_repo or os.environ.get(TEAM_REPO_ENV, "")
    return pathlib.Path(raw) if raw else _default_team_repo()


def _resolve_ctx(
    team_repo: Optional[str], member_override: Optional[str] = None, *, key: str = "member_id"
) -> Tuple[pathlib.Path, Dict[str, Any], str, str]:
    git_dir = _resolve_git_dir(_resolve_repo_arg(team_repo))
    pol = _load_policy(git_dir)
    return (git_dir, pol, _check_id(member_override or pol.get("member_id"), key), str(pol.get("ref") or DEFAULT_REF))


def _save_policy(git_dir: pathlib.Path, policy: Dict[str, Any]) -> None:
    _io.atomic_write_text_durable(str(_policy_path(git_dir)), json.dumps(policy, indent=2) + "\n", mode=0o600)


def _record_sync_meta(
    git_dir: pathlib.Path, ref: str, tip: Optional[str], *, polled: bool = False, auth_ref: Optional[str] = None
) -> None:
    pol = _read_json_opt(_policy_path(git_dir)) or {}
    eff_auth = auth_ref or str(pol.get("ref") or DEFAULT_REF)
    if ref != eff_auth or ref == HEARTBEAT_REF:
        return
    prev = _read_json_opt(_sync_meta_path(git_dir)) or {}
    now = time.time()
    meta: Dict[str, Any] = {"ref": ref, "tip": tip, "synced_at": now}
    if polled:
        meta["polled_at"] = now
    elif prev.get("ref") == ref and _is_num(prev.get("polled_at")):
        meta["polled_at"] = float(prev["polled_at"])
    _io.atomic_write_text_durable(str(_sync_meta_path(git_dir)), json.dumps(meta) + "\n", mode=0o600)


def _sync_age_sec(
    git_dir: pathlib.Path, ref: str, *, expected_tip: Optional[str] = None,
    check_tip: bool = False, polled: bool = False,
) -> Optional[float]:
    meta = _read_json_opt(_sync_meta_path(git_dir))
    if not meta or meta.get("ref") != ref or (check_tip and meta.get("tip") != expected_tip):
        return None
    st, pt = meta.get("synced_at"), meta.get("polled_at")
    if polled:
        if not _is_num(pt):
            return None
        ts = min(float(pt), float(st)) if _is_num(st) else float(pt)
    else:
        ts = float(st) if _is_num(st) else None
    return max(0.0, time.time() - ts) if ts is not None else None


def _has_origin(git_dir: pathlib.Path) -> bool:
    proc = _git(git_dir, ["remote", "get-url", "origin"], check=False)
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _is_sync_cache_stale(git_dir: pathlib.Path, ref: str, tip: Optional[str]) -> bool:
    if not _has_origin(git_dir):
        return False
    age = _sync_age_sec(git_dir, ref, expected_tip=tip, check_tip=True)
    return age is None or age > DEFAULT_CACHE_STALE_SEC


def _tracking_ref(ref: str) -> str:
    full = _validate_ref_full(ref)
    return f"refs/remotes/origin/{full[len('refs/heads/'):]}"


def _local_tip(git_dir: pathlib.Path, ref: str) -> Optional[str]:
    tref = _tracking_ref(ref) if _has_origin(git_dir) else _validate_ref_full(ref)
    proc = _git(git_dir, ["rev-parse", "--verify", tref], check=False)
    if proc.returncode != 0:
        return None
    oid = proc.stdout.decode("utf-8").strip()
    return oid if _HEX_RE.match(oid) else None


def _fetch_tip(
    git_dir: pathlib.Path, ref: str, *, timeout_sec: float = DEFAULT_FETCH_TIMEOUT_SEC,
    record_sync: bool = True, polled: bool = False,
) -> Optional[str]:
    full = _validate_ref_full(ref)
    if not _has_origin(git_dir):
        return _local_tip(git_dir, full)
    deadline = time.monotonic() + timeout_sec
    ls_out = _git(git_dir, ["ls-remote", "--heads", "origin", "--", full], timeout_sec=timeout_sec, check=True)
    if not ls_out.stdout.strip():
        if _local_tip(git_dir, full) is not None:
            raise TeamError("REWIND_OR_FETCH", "remote ref disappeared (possible history wipe)", 4)
        return None
    tref = _tracking_ref(full)
    rem_t = max(0.2, deadline - time.monotonic())
    proc = _git(git_dir, ["fetch", "--no-tags", "origin", f"{full}:{tref}"], timeout_sec=rem_t, check=False)
    if proc.returncode != 0:
        err = _sanitize_text(proc.stderr.decode("utf-8", errors="replace"), 200)
        raise TeamError("REWIND_OR_FETCH", f"fetch failed closed (possible rewind): {err}", 4)
    oid = _git(git_dir, ["rev-parse", "--verify", tref], check=True).stdout.decode("utf-8").strip()
    if not _HEX_RE.match(oid):
        raise TeamError("BAD_OID", "invalid fetched tip OID", 4)
    if record_sync:
        _record_sync_meta(git_dir, full, oid, polled=polled)
    return oid


def _fetch_tip_locked(
    git_dir: pathlib.Path, ref: str, *, timeout_sec: float = DEFAULT_FETCH_TIMEOUT_SEC,
    lock_timeout_sec: float = 10.0, polled: bool = False,
) -> Optional[str]:
    with _io.file_lock(str(_local_dir(git_dir) / "team.lock"), timeout_sec=lock_timeout_sec):
        return _fetch_tip(git_dir, ref, timeout_sec=timeout_sec, polled=polled)


def _is_ancestor(git_dir: pathlib.Path, anc: str, desc: str) -> bool:
    return bool(_HEX_RE.match(anc) and _HEX_RE.match(desc) and
                _git(git_dir, ["merge-base", "--is-ancestor", anc, desc], check=False).returncode == 0)


def _known_coord_path(rel: str) -> Optional[Tuple[str, str]]:
    if rel == "team.json":
        return ("team", "team")
    parts = rel.split("/")
    if len(parts) != 2 or not parts[1].endswith(".json"):
        return None
    bucket, fname = parts[0], parts[1][:-5]
    if bucket not in ("members", "tasks", "claims", "results", "verdicts", "caps", "qa"):
        return None
    return (bucket, fname) if (_ID_RE.match(fname) and ".." not in fname) else None


def _read_blobs(git_dir: pathlib.Path, oids: Sequence[str], *, max_bytes: int = MAX_JSON_BYTES) -> Dict[str, bytes]:
    if not oids:
        return {}
    uniq = sorted(set(oids))
    proc = _git(git_dir, ["cat-file", "--batch"], input_bytes=("\n".join(uniq) + "\n").encode("ascii"), check=True)
    out: Dict[str, bytes] = {}
    buf, pos = proc.stdout, 0
    for _ in uniq:
        nl = buf.find(b"\n", pos)
        if nl < 0:
            break
        hdr = buf[pos:nl].decode("ascii", errors="replace").split()
        pos = nl + 1
        if len(hdr) < 2 or hdr[1] == "missing":
            continue
        if len(hdr) < 3 or not hdr[2].isdigit():
            break
        oid, otype, sz = hdr[0], hdr[1], int(hdr[2])
        if pos + sz > len(buf):
            break
        if otype == "blob" and 0 <= sz <= max_bytes:
            out[oid] = buf[pos : pos + sz]
        pos += sz + 1
    return out


def _validate_telemetry(tel: Any) -> bool:
    if not isinstance(tel, dict) or (set(tel.keys()) - _TELEMETRY_KEYS):
        return False
    for k, v in tel.items():
        if v is None:
            continue
        if k == "isolation":
            if v not in _ISOLATION_LEVELS:
                return False
        elif k == "quota_delta_confounded":
            if type(v) is not bool:
                return False
        elif k == "concurrent_sessions_detected":
            if not _is_int(v) or v < 0:
                return False
        elif not _is_num(v):
            return False
    return True


def _validate_acceptance(acc: Any) -> bool:
    if not isinstance(acc, list) or len(acc) > 12:
        return False
    seen: Set[str] = set()
    for it in acc:
        if not isinstance(it, dict) or (set(it.keys()) - _ACCEPT_KEYS):
            return False
        aid, txt, chk = it.get("id"), it.get("text"), it.get("check")
        if not isinstance(aid, str) or not _ID_RE.match(aid) or aid in seen or not isinstance(txt, str) or not txt:
            return False
        if chk is not None and (not isinstance(chk, str) or not _ID_RE.match(chk)):
            return False
        seen.add(aid)
    return True


def _validate_loaded_record(bucket: str, name: str, obj: Dict[str, Any]) -> bool:
    if not isinstance(obj, dict) or type(obj.get("schema")) is not int or obj.get("schema") != TEAM_SCHEMA:
        return False
    if set(obj.keys()) - _BUCKET_KEYS[bucket]:
        return False
    id_field = {"members": "member_id", "tasks": "task_id", "claims": "task_id", "results": "task_id",
                "verdicts": "task_id", "caps": "member_id", "qa": "task_id"}.get(bucket)
    if id_field and obj.get(id_field) != name:
        return False
    try:
        _redact_json_strings(obj, bucket)
    except TeamError:
        return False
    if bucket == "team":
        return bool(
            _is_match(obj.get("team_id"), _ID_RE) and _is_num(obj.get("reserve_floor_pct"))
            and type(obj.get("authorized_paid")) is bool and obj.get("reset_policy") == "NO_RESET_FOREVER"
            and all(_is_int(obj.get(k)) for k in ("default_lease_sec", "clock_skew_sec", "heartbeat_ttl_sec"))
        )
    if bucket == "caps":
        return bool(_is_int(obj.get("proto")) and obj["proto"] >= 1
                    and _parse_ts(obj.get("updated_at")) is not None)
    if bucket == "members":
        return bool(
            _is_int(obj.get("epoch")) and obj["epoch"] >= 1 and type(obj.get("opt_in")) is bool
            and obj.get("status") in ("active", "withdrawn") and type(obj.get("authorized_paid")) is bool
            and _parse_ts(obj.get("updated_at")) is not None
            and _is_int(obj.get("max_tasks")) and obj["max_tasks"] >= 0
            and _is_int(obj.get("max_concurrent")) and obj["max_concurrent"] >= 0
            and _is_str_list(obj.get("allowed_repos")) and _is_str_list(obj.get("allowed_branch_prefixes"))
            and isinstance(obj.get("quotas"), list)
            and all(
                isinstance(q, dict) and not (set(q.keys()) - _QUOTA_KEYS)
                and isinstance(q.get("provider"), str) and q.get("model_tier") in _MODEL_TIERS
                and all(_is_num(q.get(k)) for k in ("remaining_pct", "reserve_pct",
                                                    "max_contribution_pct", "contributed_pct"))
                for q in obj["quotas"]
            )
        )
    if bucket == "tasks":
        b_ref, b_sha = obj.get("brief_ref"), obj.get("brief_sha256")
        return bool(
            _is_match(obj.get("repo"), _ID_RE) and _is_match(obj.get("submitter"), _ID_RE)
            and isinstance(obj.get("base_ref"), str) and isinstance(obj.get("branch_prefix"), str)
            and (_is_match(obj["base_ref"], _HEX_RE) or _is_valid_branch_name(obj["base_ref"]))
            and obj["branch_prefix"].endswith("/") and _is_valid_branch_name(obj["branch_prefix"] + "p")
            and _is_str_list(obj.get("write_scope")) and _is_str_list(obj.get("depends_on"))
            and obj.get("tier") in _TIERS and _is_int(obj.get("priority")) and _is_num(obj.get("budget_pct"))
            and _opt_ok(obj.get("base_oid"), lambda v: _is_match(v, _HEX_RE))
            and _opt_ok(obj.get("acceptance"), _validate_acceptance)
            and _opt_ok(obj.get("non_goals"), lambda v: _is_str_list(v) and len(v) <= 8)
            and (b_ref is not None) == (b_sha is not None)
            and (b_ref is None or (_is_match(b_ref, _HEX_RE) and _is_match(b_sha, _SHA256_RE)
                                   and bool(obj.get("brief_path"))))
            and _opt_ok(obj.get("verify_profile"), lambda v: _is_match(v, _ID_RE))
            and _opt_ok(obj.get("reviewers"), lambda v: isinstance(v, list) and len(v) <= 3
                        and all(_is_match(r, _ID_RE) for r in v))
        )
    if bucket == "claims":
        rb, w = obj.get("reserved_bp"), obj.get("wait")
        return bool(
            obj.get("state") in _CLAIM_STATES and _is_int(obj.get("epoch")) and obj["epoch"] >= 1
            and _is_int(rb) and 0 <= rb <= 10000 and _is_match(obj.get("claim_id"), _TOKEN_RE)
            and _is_match(obj.get("member_id"), _ID_RE) and isinstance(obj.get("branch"), str)
            and _is_valid_branch_name(obj["branch"])
            and _parse_ts(obj.get("expires_at")) is not None
            and _opt_ok(w, lambda v: isinstance(v, dict) and not (set(v.keys()) - _WAIT_KEYS)
                        and _is_int(v.get("qa_seq")) and _parse_ts(v.get("blocked_at")) is not None)
            and _opt_ok(obj.get("prev_commit_oid"), lambda v: _is_match(v, _HEX_RE))
        )
    if bucket == "results":
        return bool(
            obj.get("status") in _RESULT_STATUSES and _is_int(obj.get("epoch")) and obj["epoch"] >= 1
            and _is_match(obj.get("claim_id"), _TOKEN_RE) and _is_match(obj.get("member_id"), _ID_RE)
            and _is_match(obj.get("commit_oid"), _HEX_RE)
            and _opt_ok(obj.get("telemetry"), _validate_telemetry)
            and _opt_ok(obj.get("profile_sha256"), lambda v: _is_match(v, _SHA256_RE))
        )
    if bucket == "verdicts":
        return bool(
            obj.get("verdict") in _VERDICTS and type(obj.get("contract_ok")) is bool
            and _is_int(obj.get("epoch")) and obj["epoch"] >= 1
            and _is_match(obj.get("claim_id"), _TOKEN_RE) and _is_match(obj.get("commit_oid"), _HEX_RE)
            and _is_match(obj.get("verifier"), _ID_RE)
            and _opt_ok(obj.get("checks"), lambda v: isinstance(v, dict)
                        and all(isinstance(k, str) and x in _CHECK_STATES for k, x in v.items()))
            and _opt_ok(obj.get("attested"), _is_str_list)
        )
    if bucket == "qa":
        items = obj.get("items")
        return bool(
            _is_match(obj.get("claim_id"), _TOKEN_RE) and _is_int(obj.get("epoch")) and obj["epoch"] >= 1
            and isinstance(items, list) and len(items) <= QA_MAX_QUESTIONS
            and all(
                isinstance(it, dict) and not (set(it.keys()) - _QA_ITEM_KEYS)
                and _is_int(it.get("qa_seq")) and it["qa_seq"] >= 1
                and _is_match(it.get("asked_by"), _ID_RE)
                and isinstance(it.get("question"), str) and _parse_ts(it.get("asked_at")) is not None
                and _opt_ok(it.get("options"), lambda o: _is_str_list(o) and len(o) <= 6)
                for it in items
            )
        )
    return False


def _load_state(git_dir: pathlib.Path, tip: Optional[str]) -> Dict[str, Any]:
    state: Dict[str, Any] = {
        "team": None, "members": {}, "tasks": {}, "claims": {}, "results": {}, "verdicts": {},
        "caps": {}, "qa": {}, "ignored": [], "unknown_files": [],
    }
    if not tip:
        return state
    proc = _git(git_dir, ["ls-tree", "-r", "-z", "-l", tip], check=True)
    entries: List[Tuple[str, str, str]] = []
    for rec in proc.stdout.split(b"\x00"):
        if not rec or b"\t" not in rec:
            continue
        meta, raw_path = rec.split(b"\t", 1)
        rel = raw_path.decode("utf-8", errors="replace")
        parts = meta.decode("ascii", errors="replace").split()
        slot = _known_coord_path(rel)
        if slot is None:
            state["unknown_files"].append(rel)
            continue
        if (
            len(parts) < 4 or parts[0] != "100644" or parts[1] != "blob"
            or not parts[3].isdigit() or int(parts[3]) > MAX_JSON_BYTES
        ):
            state["ignored"].append(rel)
            continue
        entries.append((slot[0], slot[1], parts[2]))
    blobs = _read_blobs(git_dir, [e[2] for e in entries])
    for bucket, name, oid in entries:
        rel = "team.json" if bucket == "team" else f"{bucket}/{name}.json"
        raw = blobs.get(oid)
        if raw is None:
            state["ignored"].append(rel)
            continue
        try:
            obj = _io.loads_json_strict(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            state["ignored"].append(rel)
            continue
        if not isinstance(obj, dict) or not _validate_loaded_record(bucket, name, obj):
            state["ignored"].append(rel)
            continue
        if bucket == "team":
            state["team"] = obj
        else:
            state[bucket][name] = obj
    return state


def _encode_json(obj: Dict[str, Any], *, bucket: Optional[str] = None, name: Optional[str] = None) -> bytes:
    if bucket is not None and name is not None and not _validate_loaded_record(bucket, name, obj):
        raise TeamError("SCHEMA_WRITE_REJECT", f"refusing to write unreadable {bucket}/{name}", 3)
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _build_commit(
    git_dir: pathlib.Path, parent: Optional[str], updates: Dict[str, Optional[bytes]], message: str
) -> str:
    with tempfile.TemporaryDirectory(prefix="swarm-team-idx-") as tmp:
        idx_env = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
        if parent:
            _git(git_dir, ["read-tree", parent], extra_env=idx_env, check=True)
        for rel, data in sorted(updates.items()):
            slot = _known_coord_path(rel)
            if slot is None:
                raise TeamError("BAD_COORD_PATH", f"refusing to write unexpected path: {rel}", 3)
            if data is None:
                _git(git_dir, ["update-index", "--force-remove", "--", rel], extra_env=idx_env, check=True)
            else:
                if len(data) > MAX_JSON_BYTES:
                    raise TeamError("OVERSIZE_JSON", f"payload exceeds {MAX_JSON_BYTES} bytes: {rel}", 2)
                parsed = _io.loads_json_strict(data.decode("utf-8"))
                if not _validate_loaded_record(slot[0], slot[1], parsed):
                    raise TeamError("SCHEMA_WRITE_REJECT", f"record failed write-time validation: {rel}", 3)
                h = _git(git_dir, ["hash-object", "-w", "--stdin"], input_bytes=data, extra_env=idx_env, check=True)
                oid = h.stdout.decode("ascii").strip()
                _git(
                    git_dir, ["update-index", "--add", "--cacheinfo", f"100644,{oid},{rel}"],
                    extra_env=idx_env, check=True,
                )
        tree_oid = _git(git_dir, ["write-tree"], extra_env=idx_env, check=True).stdout.decode("ascii").strip()
    args = ["commit-tree", tree_oid, *(["-p", parent] if parent else []), "-m", message]
    return _git(git_dir, args, check=True).stdout.decode("ascii").strip()


def _push_cas(git_dir: pathlib.Path, new_commit: str, expected_parent: Optional[str], ref: str) -> bool:
    full = _validate_ref_full(ref)
    if not _has_origin(git_dir):
        old_oid = expected_parent if expected_parent else ("0" * len(new_commit))
        return _git(git_dir, ["update-ref", full, new_commit, old_oid], check=False).returncode == 0
    err_txt = ""
    try:
        proc = _git(git_dir, ["push", "origin", "--", f"{new_commit}:{full}"], timeout_sec=10.0, check=False)
        if proc.returncode == 0:
            _git(git_dir, ["update-ref", _tracking_ref(full), new_commit], check=False)
            return True
        err_txt = _sanitize_text(proc.stderr.decode("utf-8", errors="replace"), 200)
    except TeamError as exc:
        if exc.code != "GIT_TIMEOUT":
            raise
        err_txt = exc.message
    try:
        remote_tip = _fetch_tip(git_dir, full, record_sync=False)
    except TeamError:
        raise TeamError("GIT_ERROR", f"push uncertain and refetch failed: {err_txt}", 4)
    if remote_tip and _is_ancestor(git_dir, new_commit, remote_tip):
        return True
    if remote_tip == expected_parent:
        raise TeamError("GIT_ERROR", f"push rejected without tip advance: {err_txt}", 4)
    return False


def _transact(
    git_dir: pathlib.Path, ref: str,
    mutate: Callable[[Dict[str, Any]], Tuple[Dict[str, Optional[bytes]], Any]], message: str,
    *, max_tries: int = MAX_CAS_TRIES, pre_push: Optional[Callable[[Any], None]] = None,
    on_commit: Optional[Callable[[Any], None]] = None, allow_corrupt: bool = False,
) -> Tuple[Optional[str], Any]:
    with _io.file_lock(str(_local_dir(git_dir) / "team.lock"), timeout_sec=15.0):
        for attempt in range(max_tries):
            tip = _fetch_tip(git_dir, ref, record_sync=False)
            state = _load_state(git_dir, tip)
            if not allow_corrupt and state["ignored"]:
                raise TeamError("CORRUPT_COORD_STATE", f"unreadable record blocks mutation: {state['ignored'][0]}", 4)
            updates, meta = mutate(state)
            if not updates:
                if on_commit:
                    on_commit(meta)
                return (tip, meta)
            new_commit = _build_commit(git_dir, tip, updates, message)
            if pre_push:
                pre_push(meta)
            if _push_cas(git_dir, new_commit, tip, ref):
                if on_commit:
                    on_commit(meta)
                return (new_commit, meta)
            time.sleep((secrets.randbelow(1000) / 1000.0) * min(MAX_BACKOFF_SEC, 0.08 * (2 ** attempt)))
    raise TeamError("CAS_CONTENTION", "CAS push contention exhausted retries; do not start work", 4)


def _write_receipt(git_dir: pathlib.Path, task_id: str, receipt: Dict[str, Any], *, pending: bool = False) -> None:
    _io.atomic_write_text_durable(
        str(_receipt_path(git_dir, task_id, pending=pending)), json.dumps(receipt, indent=2) + "\n", mode=0o600
    )


def _read_receipt(git_dir: pathlib.Path, task_id: str, *, pending: bool = False) -> Optional[Dict[str, Any]]:
    return _read_json_opt(_receipt_path(git_dir, task_id, pending=pending))


def _promote_pending_receipt(git_dir: pathlib.Path, task_id: str, receipt: Dict[str, Any]) -> None:
    _write_receipt(git_dir, task_id, receipt, pending=False)
    _unlink_quiet(_receipt_path(git_dir, task_id, pending=True))


# ---------------------------------------------------------------------------
# Brief verification (Git object only, never working tree)
# ---------------------------------------------------------------------------

def read_brief_object(
    repo_dir: pathlib.Path, ref_oid: str, brief_path: str,
    *, expected_sha256: Optional[str] = None, max_bytes: int = MAX_BRIEF_BYTES,
) -> Tuple[str, str]:
    _require(_HEX_RE.match(ref_oid), "BAD_OID", "brief_ref must be a full hex commit OID")
    _require(_io.is_safe_rel_path(brief_path) and not _has_sensitive_segment(brief_path),
             "BAD_BRIEF_PATH", "unsafe brief_path")
    proc = _git(None, ["ls-tree", "-l", "-z", ref_oid, "--", brief_path], work_tree=repo_dir, check=False)
    _require(proc.returncode == 0 and proc.stdout.strip(), "BRIEF_MISSING",
             f"brief not found in {ref_oid[:12]}:{brief_path}", 3)
    parts = proc.stdout.split(b"\x00", 1)[0].split(b"\t", 1)[0].decode("ascii", errors="replace").split()
    _require(len(parts) >= 4 and parts[0] in ("100644", "100755") and parts[1] == "blob" and parts[3].isdigit(),
             "BRIEF_INVALID", "brief must be a regular Git blob", 3)
    _require(int(parts[3]) <= max_bytes, "BRIEF_TOO_LARGE", f"brief exceeds {max_bytes} bytes", 3)
    raw = _git(None, ["cat-file", "blob", parts[2]], work_tree=repo_dir, check=True).stdout
    digest = hashlib.sha256(raw).hexdigest()
    _require(not expected_sha256 or digest == expected_sha256,
             "BRIEF_HASH_MISMATCH", f"brief SHA-256 mismatch for {brief_path}", 3)
    txt = _io.cjk_boundary_redact(raw.decode("utf-8", errors="replace"))
    return (digest, txt if len(txt) <= 4096 else txt[:4096] + "\n[TRUNCATED]")


def resolve_base_oid_for_submit(repo_dir: pathlib.Path, base_ref: str) -> str:
    _require(repo_dir.is_dir(), "REPO_MISSING", f"repo_dir not found: {repo_dir.name}")
    spec = f"{base_ref}^{{commit}}" if _HEX_RE.match(base_ref) else f"refs/remotes/origin/{base_ref}^{{commit}}"
    proc = _git(None, ["rev-parse", "--verify", spec], work_tree=repo_dir, check=False)
    _require(proc.returncode == 0, "BASE_REF_MISSING", f"cannot lock base_oid from {spec}", 3)
    oid = proc.stdout.decode("ascii").strip()
    _require(_HEX_RE.match(oid), "BAD_OID", "resolved base_oid invalid", 3)
    return oid


def verify_base_oid_trusted(repo_dir: pathlib.Path, base_ref: str, base_oid: str) -> bool:
    if not _HEX_RE.match(base_oid):
        return False
    if _HEX_RE.match(base_ref):
        return base_oid == base_ref
    orig_p = _git(None, ["rev-parse", "--verify", f"refs/remotes/origin/{base_ref}^{{commit}}"],
                  work_tree=repo_dir, check=False)
    if orig_p.returncode == 0:
        tip = orig_p.stdout.decode("ascii").strip()
    elif _git(None, ["remote", "get-url", "origin"], work_tree=repo_dir, check=False).returncode == 0:
        return False
    else:
        loc_p = _git(None, ["rev-parse", "--verify", f"refs/heads/{base_ref}^{{commit}}"],
                     work_tree=repo_dir, check=False)
        if loc_p.returncode != 0:
            return False
        tip = loc_p.stdout.decode("ascii").strip()
    return _git(None, ["merge-base", "--is-ancestor", base_oid, tip], work_tree=repo_dir, check=False).returncode == 0


_CORE_GATE_PREFIXES = (
    "tests/", "setup.py", "pyproject.toml",
    "skills/swarm-it/scripts/swarm_it_lib/ops.py",
    "skills/swarm-it/scripts/swarm_it_lib/io_safety.py",
)


def _task_repo_and_scopes(task: Dict[str, Any]) -> Tuple[str, List[Tuple[str, str]]]:
    repo_id = _check_id(task.get("repo"), "task.repo")
    raw_scopes = task.get("write_scope") or []
    _require(isinstance(raw_scopes, list), "BAD_SCHEMA", "write_scope must be a list")
    return (repo_id, [_parse_scope(str(s), repo_id) for s in raw_scopes])


def _strip_repo_scopes(task: Dict[str, Any]) -> List[str]:
    repo_id, scopes = _task_repo_and_scopes(task)
    return [sp if sp else "." for sr, sp in scopes if sr == repo_id]


def run_verify_scope_scrubbed(
    wt_path: str, allowed_scopes: Sequence[str], *, base_ref: str, max_diff_lines: Optional[int]
) -> Dict[str, Any]:
    saved = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("GIT_")}
    try:
        return _ops.run_verify_scope(wt_path, allowed_scopes, base_ref=base_ref, max_diff_lines=max_diff_lines)
    finally:
        os.environ.update(saved)


def diff_risk_reasons(
    repo_dir: pathlib.Path, base_oid: str, commit_oid: str, gate_paths: Sequence[str], raw_parts: List[bytes]
) -> List[str]:
    reasons: List[str] = []
    gates = tuple(g.strip("/").lower() + "/" if g.endswith("/") else g.strip("/").lower()
                  for g in (*_CORE_GATE_PREFIXES, *gate_paths) if g)
    idx = 0
    while idx + 1 < len(raw_parts):
        meta = raw_parts[idx].decode("ascii", errors="replace").split()
        rel = raw_parts[idx + 1].decode("utf-8", errors="replace")
        low, idx = rel.lower(), idx + 2
        if len(meta) >= 5 and meta[1] == "100755" and meta[0].lstrip(":") != "100755":
            reasons.append(f"new_exec:{rel}")
        if any((low.startswith(g) if g.endswith("/") else (low == g or low.startswith(g + "/"))) for g in gates):
            reasons.append(f"gate_path:{rel}")
    num_p = _git(None, ["diff", "--numstat", "--no-renames", "-z", base_oid, commit_oid, "--"],
                 work_tree=repo_dir, check=False)
    lines_changed = sum(
        int(c[0]) + int(c[1])
        for ln in (num_p.stdout.decode("utf-8", errors="replace").split("\x00") if num_p.returncode == 0 else ())
        for c in (ln.split("\t", 2),) if len(c) >= 2 and c[0].isdigit() and c[1].isdigit()
    )
    if lines_changed > 200:
        reasons.append(f"large_diff:{lines_changed}")
    hist_p = _git(None, ["log", "--format=", "--name-only", "-z", f"{base_oid}..{commit_oid}"],
                  work_tree=repo_dir, check=False)
    if hist_p.returncode == 0 and any(
        rf and _has_sensitive_segment(rf.decode("utf-8", errors="replace")) for rf in hist_p.stdout.split(b"\x00")
    ):
        reasons.append("intermediate_sensitive_path")
    return sorted(set(reasons))


def verify_commit_in_repo(
    repo_dir: pathlib.Path, task: Dict[str, Any], commit_oid: str,
    *, pinned_base_oid: Optional[str] = None, allow_gitlinks: bool = False,
) -> Tuple[str, bool, List[str], int, str, str]:
    _require(repo_dir.is_dir(), "VERIFY_ENV_ERROR", "repo_dir does not exist", 4)
    if not _HEX_RE.match(commit_oid):
        return ("BLOCK", False, [], 0, "invalid_commit_oid", "")
    locked_base = task.get("base_oid")
    if locked_base and pinned_base_oid and pinned_base_oid != locked_base:
        return ("BLOCK", False, [], 0, "base_oid_mismatch", locked_base)
    eff_base = locked_base or pinned_base_oid
    if eff_base:
        if not _HEX_RE.match(eff_base):
            return ("BLOCK", False, [], 0, "invalid_base_oid", "")
        if not locked_base and not verify_base_oid_trusted(repo_dir, str(task.get("base_ref") or ""), eff_base):
            return ("BLOCK", False, [], 0, "base_oid_not_on_base_ref", eff_base)
        base_spec = eff_base
    else:
        try:
            base_spec = _check_oid_or_ref(str(task.get("base_ref") or ""), "base_ref")
        except TeamError:
            return ("BLOCK", False, [], 0, "ambiguous_base_ref", "")
    bp = _git(None, ["rev-parse", "--verify", f"{base_spec}^{{commit}}"], work_tree=repo_dir, check=False)
    _require(bp.returncode == 0, "VERIFY_ENV_ERROR", "base_ref not found in verifier repo", 4)
    base_oid = bp.stdout.decode("ascii").strip()
    cp = _git(None, ["rev-parse", "--verify", f"{commit_oid}^{{commit}}"], work_tree=repo_dir, check=False)
    _require(cp.returncode == 0, "VERIFY_ENV_ERROR",
             "commit_oid not found in verifier repo; run 'git fetch origin' first", 4)
    ap = _git(None, ["merge-base", "--is-ancestor", base_oid, commit_oid], work_tree=repo_dir, check=False)
    _require(ap.returncode <= 1, "VERIFY_ENV_ERROR", "git merge-base error", 4)
    if ap.returncode != 0:
        return ("BLOCK", False, [], 0, "commit_not_descendant_of_base", base_oid)
    rd = _git(None, ["diff", "--raw", "-z", "--no-renames", "--ignore-submodules=none", base_oid, commit_oid, "--"],
              work_tree=repo_dir, timeout_sec=DEFAULT_VERIFY_TIMEOUT_SEC, check=False)
    _require(rd.returncode == 0, "VERIFY_ENV_ERROR", "git diff failed in verifier repo", 4)
    parts, changed, idx = [p for p in rd.stdout.split(b"\x00") if p], [], 0
    while idx + 1 < len(parts):
        meta = parts[idx].decode("ascii", errors="replace").split()
        rel = parts[idx + 1].decode("utf-8", errors="replace")
        idx += 2
        if len(meta) >= 5 and meta[1] == "120000":
            return ("BLOCK", False, [_sanitize_text(rel)], 1, "symlink_rejected", base_oid)
        if len(meta) >= 5 and meta[1] == "160000" and not allow_gitlinks:
            return ("BLOCK", False, [_sanitize_text(rel)], 1, "gitlink_rejected", base_oid)
        if _has_sensitive_segment(rel):
            return ("BLOCK", False, [_sanitize_text(rel)], 1, "sensitive_path_rejected", base_oid)
        changed.append(rel)
    if base_oid == commit_oid or (not changed and bool(task.get("write_scope"))):
        return ("BLOCK", False, [], 0, "empty_diff", base_oid)
    created_wt = False
    with tempfile.TemporaryDirectory(prefix="swarm-team-wt-") as wt_tmp:
        wt_p = pathlib.Path(wt_tmp) / "wt"
        try:
            add_p = _git(None, ["worktree", "add", "--detach", "--", str(wt_p), commit_oid],
                         work_tree=repo_dir, timeout_sec=DEFAULT_VERIFY_TIMEOUT_SEC, check=False)
            _require(add_p.returncode == 0, "VERIFY_ENV_ERROR", "worktree checkout failed", 4)
            created_wt = True
            vs = run_verify_scope_scrubbed(str(wt_p), _strip_repo_scopes(task), base_ref=base_oid,
                                           max_diff_lines=task.get("max_diff_lines"))
            verdict = str(vs.get("verdict") or "BLOCK")
            reason = "ok" if verdict == "PASS" else str(vs.get("reason") or verdict.lower())
            contract_ok = True
            if task.get("output_contract"):
                c_ok, _, c_reason = _io.verify_output_contract(task, base_dir=str(wt_p))
                contract_ok = bool(c_ok)
                if not contract_ok:
                    reason, verdict = c_reason, ("BLOCK" if verdict == "PASS" else verdict)
            return (verdict, contract_ok, [_sanitize_text(p) for p in sorted(changed)[:MAX_CHANGED_FILES]],
                    len(changed), _sanitize_text(reason, 160), base_oid)
        finally:
            if created_wt:
                try:
                    _git(None, ["worktree", "remove", "--force", "--force", "--", str(wt_p)],
                         work_tree=repo_dir, timeout_sec=15.0, check=False)
                except TeamError:
                    pass


# ---------------------------------------------------------------------------
# Local 0600 verify_profiles.json store and runner
# ---------------------------------------------------------------------------

def load_verify_profiles(git_dir: pathlib.Path) -> Dict[str, Dict[str, Any]]:
    pp = verify_profiles_path(git_dir)
    if not pp.exists() and not pp.is_symlink():
        return {}
    _require(not pp.is_symlink() and pp.is_file(), "PROFILE_STORE_UNSAFE",
             "verify_profiles.json must be a regular file", 3)
    st = os.lstat(pp)
    _require(os.name == "nt" or (st.st_uid == os.getuid() and (st.st_mode & 0o077) == 0),
             "PROFILE_STORE_UNSAFE", "verify_profiles.json must be owned by you with mode 0600", 3)
    doc = _io.read_json_strict(str(pp))
    _require(isinstance(doc, dict) and doc.get("schema") == TEAM_SCHEMA and isinstance(doc.get("profiles"), dict),
             "PROFILE_STORE_UNSAFE", "invalid verify_profiles.json schema", 3)
    out: Dict[str, Dict[str, Any]] = {}
    for name, cfg in doc["profiles"].items():
        pid = _check_id(name, "profile name")
        _check_keys(cfg, _PROFILE_KEYS, f"profile.{pid}")
        argv = cfg.get("argv")
        _require(isinstance(argv, list) and argv and all(isinstance(x, str) and x for x in argv),
                 "PROFILE_INVALID", f"profile {pid}: argv must be non-empty string list")
        exe, t_sec = argv[0], cfg.get("timeout_sec", 300)
        _require(exe == "{python}" or os.path.isabs(exe) or _BARE_EXE_RE.match(exe),
                 "PROFILE_INVALID", f"profile {pid}: argv[0] cannot be relative slash path", 3)
        _require(_is_int(t_sec) and 1 <= t_sec <= 3600,
                 "PROFILE_INVALID", f"profile {pid}: timeout_sec must be int in [1, 3600]")
        repos, gates = cfg.get("repos") or [], cfg.get("gate_paths") or []
        _require(_is_str_list(repos) and _is_str_list(gates),
                 "PROFILE_INVALID", f"profile {pid}: repos/gate_paths must be string lists")
        norm = {"argv": list(argv), "timeout_sec": t_sec, "repos": list(repos), "gate_paths": list(gates)}
        canon = json.dumps(norm, sort_keys=True, separators=(",", ":")).encode("utf-8")
        out[pid] = {**norm, "profile_sha256": hashlib.sha256(canon).hexdigest()}
    return out


def run_verify_profile(
    profile: Dict[str, Any], repo_id: str, wt_path: pathlib.Path
) -> Dict[str, Any]:
    allowed_repos = profile.get("repos") or []
    if allowed_repos and repo_id not in allowed_repos:
        raise TeamError("PROFILE_REPO_DENIED", f"profile not allowed for repo {repo_id}", 3)
    argv = [sys.executable if a == "{python}" else a for a in profile["argv"]]
    cwd = str(wt_path.resolve())
    with tempfile.TemporaryDirectory(prefix="swarm-prof-home-") as empty_home:
        keep_k = ("PATH", "LANG", "LC_ALL", "TMPDIR", "SYSTEMROOT", "TEMP", "TMP", "COMSPEC", "PATHEXT")
        env = {k: os.environ[k] for k in keep_k if k in os.environ}
        env.update({"HOME": empty_home, "USERPROFILE": empty_home, "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            proc = subprocess.Popen(
                _io.wrap_win_cmd(argv), cwd=cwd, env=env, shell=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                start_new_session=(os.name != "nt"),
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            )
            try:
                out_b, _ = proc.communicate(timeout=float(profile["timeout_sec"]))
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                if os.name != "nt":
                    try:
                        os.killpg(proc.pid, 9)
                    except OSError:
                        pass
                else:
                    proc.kill()
                out_b, _ = proc.communicate()
                rc = 124
        except OSError as exc:
            return {"status": "fail", "exit_code": 127, "tail": _sanitize_text(str(exc), 400),
                    "profile_sha256": profile["profile_sha256"]}
    tail_raw = (out_b or b"")[-PROFILE_TAIL_BYTES:].decode("utf-8", errors="replace")
    return {
        "status": "pass" if rc == 0 else "fail", "exit_code": rc,
        "tail": _io.cjk_boundary_redact(tail_raw), "profile_sha256": profile["profile_sha256"],
    }


# ---------------------------------------------------------------------------
# Separate branch heartbeats (refs/heads/team-heartbeats, append-only CAS)
# ---------------------------------------------------------------------------

def validate_heartbeat(obj: Dict[str, Any]) -> bool:
    if not isinstance(obj, dict) or obj.get("schema") != TEAM_SCHEMA or (set(obj.keys()) - _HEARTBEAT_KEYS):
        return False
    if not (
        isinstance(obj.get("task_id"), str) and _ID_RE.match(obj["task_id"])
        and isinstance(obj.get("claim_id"), str) and _TOKEN_RE.match(obj["claim_id"])
        and _is_int(obj.get("epoch")) and obj["epoch"] >= 1
        and isinstance(obj.get("member_id"), str) and _ID_RE.match(obj["member_id"])
        and obj.get("phase") in _HB_PHASES and _is_int(obj.get("seq")) and 1 <= obj["seq"] <= HEARTBEAT_MAX_PER_CLAIM
        and _is_num(obj.get("elapsed_sec")) and float(obj["elapsed_sec"]) >= 0
        and (obj.get("input_tokens") is None or (_is_int(obj["input_tokens"]) and obj["input_tokens"] >= 0))
        and (obj.get("output_tokens") is None or (_is_int(obj["output_tokens"]) and obj["output_tokens"] >= 0))
        and isinstance(obj.get("last_step"), str) and _ASCII_STEP_RE.match(obj["last_step"])
        and _parse_ts(obj.get("updated_at")) is not None
    ):
        return False
    enc = (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    return len(enc) <= HEARTBEAT_MAX_BYTES


def push_heartbeat(git_dir: pathlib.Path, hb_obj: Dict[str, Any], *, now_ts: Optional[float] = None) -> bool:
    if not validate_heartbeat(hb_obj):
        return False
    now = now_ts if now_ts is not None else time.time()
    payload = (json.dumps(hb_obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    tid = str(hb_obj["task_id"])
    try:
        with _io.file_lock(str(heartbeat_lock_path(git_dir)), timeout_sec=HEARTBEAT_TIMEOUT_SEC):
            for _ in range(2):
                try:
                    tip = _fetch_tip(git_dir, HEARTBEAT_REF, timeout_sec=HEARTBEAT_TIMEOUT_SEC, record_sync=False)
                except TeamError:
                    return False
                existing = _load_hb_map(git_dir, tip)
                keep = {
                    k: v for k, v in existing.items()
                    if not (v.get("phase") in ("done", "failed")
                            and (_parse_ts(v.get("updated_at")) or 0.0) < now - HEARTBEAT_PRUNE_SEC)
                }
                if tid not in keep and len(keep) >= HEARTBEAT_MAX_FILES:
                    oldest = min(keep, key=lambda k: _parse_ts(keep[k].get("updated_at")) or 0.0)
                    keep.pop(oldest, None)
                with tempfile.TemporaryDirectory(prefix="swarm-hb-idx-") as tmp:
                    idx_env = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
                    for k, v in sorted(keep.items()):
                        if k == tid:
                            continue
                        b = (json.dumps(v, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
                        ho = _git(git_dir, ["hash-object", "-w", "--stdin"], input_bytes=b,
                                  extra_env=idx_env, check=True).stdout.decode("ascii").strip()
                        _git(git_dir, ["update-index", "--add", "--cacheinfo", f"100644,{ho},heartbeats/{k}.json"],
                             extra_env=idx_env, check=True)
                    ho = _git(git_dir, ["hash-object", "-w", "--stdin"], input_bytes=payload,
                              extra_env=idx_env, check=True).stdout.decode("ascii").strip()
                    _git(git_dir, ["update-index", "--add", "--cacheinfo", f"100644,{ho},heartbeats/{tid}.json"],
                         extra_env=idx_env, check=True)
                    tree = _git(git_dir, ["write-tree"], extra_env=idx_env, check=True).stdout.decode("ascii").strip()
                args = ["commit-tree", tree, *(["-p", tip] if tip else []), "-m", f"hb: {tid} {hb_obj['phase']}"]
                new_c = _git(git_dir, args, check=True).stdout.decode("ascii").strip()
                if _push_cas(git_dir, new_c, tip, HEARTBEAT_REF):
                    return True
    except (TeamError, TimeoutError, OSError):
        return False
    return False


def _load_hb_map(git_dir: pathlib.Path, tip: Optional[str]) -> Dict[str, Dict[str, Any]]:
    if not tip:
        return {}
    proc = _git(git_dir, ["ls-tree", "-r", "-z", "-l", tip], check=False)
    if proc.returncode != 0:
        return {}
    entries: List[Tuple[str, str]] = []
    for rec in proc.stdout.split(b"\x00"):
        if not rec or b"\t" not in rec:
            continue
        meta, raw_p = rec.split(b"\t", 1)
        rel = raw_p.decode("utf-8", errors="replace")
        parts = meta.decode("ascii", errors="replace").split()
        if (
            rel.startswith("heartbeats/") and rel.endswith(".json") and len(rel.split("/")) == 2
            and len(parts) >= 4 and parts[0] == "100644" and parts[1] == "blob"
            and parts[3].isdigit() and int(parts[3]) <= HEARTBEAT_MAX_BYTES
        ):
            tid = rel[len("heartbeats/"):-5]
            if _ID_RE.match(tid) and ".." not in tid:
                entries.append((tid, parts[2]))
    blobs = _read_blobs(git_dir, [e[1] for e in entries], max_bytes=HEARTBEAT_MAX_BYTES)
    out: Dict[str, Dict[str, Any]] = {}
    for tid, oid in entries:
        raw = blobs.get(oid)
        if raw is None:
            continue
        try:
            obj = _io.loads_json_strict(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(obj, dict) and obj.get("task_id") == tid and validate_heartbeat(obj):
            out[tid] = obj
    return out


def read_heartbeats(
    git_dir: pathlib.Path, claims: Dict[str, Dict[str, Any]], *, sync: bool = False,
    timeout_sec: float = HEARTBEAT_TIMEOUT_SEC,
) -> Tuple[List[Dict[str, Any]], str]:
    tip: Optional[str] = None
    note = "ok"
    if sync and _has_origin(git_dir):
        try:
            tip = _fetch_tip(git_dir, HEARTBEAT_REF, timeout_sec=timeout_sec, record_sync=False)
            if tip is None:
                return ([], "missing")
        except TeamError as exc:
            note = "timeout" if exc.code == "GIT_TIMEOUT" else "rewind"
            tip = _local_tip(git_dir, HEARTBEAT_REF)
    else:
        tip = _local_tip(git_dir, HEARTBEAT_REF)
        if tip is None:
            return ([], "missing")
    hb_map = _load_hb_map(git_dir, tip)
    out: List[Dict[str, Any]] = []
    for tid in sorted(hb_map):
        hb = dict(hb_map[tid])
        cl = claims.get(tid)
        hb["stale"] = not (
            cl and cl.get("claim_id") == hb.get("claim_id")
            and int(cl.get("epoch", -1)) == int(hb.get("epoch", -2))
            and cl.get("member_id") == hb.get("member_id")
        )
        out.append(hb)
    return (out, note)
