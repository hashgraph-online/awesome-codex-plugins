"""Durable atomic I/O, strict JSON, output contracts, adaptive window, and redaction."""

from __future__ import annotations

import collections
import contextlib
import json
import math
import os
import pathlib
import re
import subprocess
import tempfile
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple, Union

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows fallback
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX path
    msvcrt = None  # type: ignore[assignment]

WINDOWS_RESERVED_NAMES = frozenset(
    {
        "con", "prn", "aux", "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
)

# CJK-boundary-safe redaction patterns (works adjacent to non-ASCII text).
_CJK_SEP = r"(?<![A-Za-z0-9])"
_PK_HDR = "-" * 5 + "BEG" + "IN [A-Z0-9 ]*PRI" + "VATE KEY" + "-" * 5
_PK_FTR = "-" * 5 + "END [A-Z0-9 ]*PRI" + "VATE KEY" + "-" * 5
_HOME_RX = "(?:/" + "Us" + "ers|/" + "ho" + "me)" + r"/[^/\s\"'`,;:)]+"
_REDACT_RULES: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(_PK_HDR + r".*?" + _PK_FTR, re.S), "[REDACTED_KEY]"),
    (re.compile(_CJK_SEP + r"Bearer\s+[A-Za-z0-9._\-]{12,}", re.I), "Bearer [REDACTED]"),
    (
        re.compile(_CJK_SEP + r"(?:gh[op]_|github_pat_|xox[bpars]-|AIza|AKIA)[A-Za-z0-9_\-]{10,}"),
        "[REDACTED_CRED]",
    ),
    (re.compile(_CJK_SEP + r"sk-[A-Za-z0-9_\-]{16,}"), "[REDACTED_CRED]"),
    (re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), "[REDACTED_EMAIL]"),
    (re.compile(_HOME_RX), "[REDACTED_HOME]"),
    (re.compile(r"[A-Za-z]:\\" + "Users" + r"\\[^\\\s\"'`,;:)]+"), "[REDACTED_HOME]"),
)

_SENSITIVE_NAME_RE = re.compile(
    r"(?:^\.env(?:\.|$)|^\.netrc$|^\.git$|^\.ssh$|^id_(?:rsa|ed25519)$|\.(?:pem|key|p12|pfx)$|secret|credential)",
    re.I,
)


def cjk_boundary_redact(text: str) -> str:
    """Redact credentials, emails, and home paths safely even adjacent to CJK chars."""
    out = text
    for rx, repl in _REDACT_RULES:
        out = rx.sub(repl, out)
    return out


def is_sensitive_filename(name: str) -> bool:
    return bool(_SENSITIVE_NAME_RE.search(name))


def norm_rel_posix(raw: str) -> str:
    """Normalize slash direction, strip leading './', and collapse '..' without stripping dots."""
    s = raw.replace("\\", "/")
    lead = s.startswith("/")
    parts: List[str] = []
    for seg in s.split("/"):
        if not seg or seg == ".":
            continue
        if seg == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not lead:
                parts.append("..")
        else:
            parts.append(seg)
    return ("/" if lead else "") + "/".join(parts)


def is_safe_rel_path(rel_path: str, root_dir: Optional[pathlib.Path] = None) -> bool:
    """Reject traversal, absolute paths, drive letters, Windows reserved names, and symlinks."""
    if not rel_path or "\x00" in rel_path or "\\" in rel_path or ":" in rel_path:
        return False
    if rel_path.startswith("/") or rel_path.startswith("~"):
        return False
    parts = [p for p in rel_path.split("/") if p]
    if not parts:
        return False
    cur = root_dir
    for part in parts:
        if part in (".", ".."):
            return False
        stem = part.split(".", 1)[0].lower()
        if stem in WINDOWS_RESERVED_NAMES:
            return False
        if cur is not None:
            cur = cur / part
            try:
                if os.path.lexists(cur):
                    st = os.lstat(cur)
                    if os.path.islink(cur):
                        return False
                    win_attr = getattr(st, "st_file_attributes", 0)
                    if win_attr & 0x400:  # Windows reparse point
                        return False
            except OSError:
                return False
    return True


def _reject_dup_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    obj: Dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key: {k}")
        obj[k] = v
    return obj


def _reject_bad_constant(val: str) -> Any:
    raise ValueError(f"disallowed JSON constant: {val}")


def loads_json_strict(text: str) -> Any:
    """Parse JSON strictly: reject duplicate object keys and NaN/Infinity constants."""
    return json.loads(
        text,
        object_pairs_hook=_reject_dup_keys,
        parse_constant=_reject_bad_constant,
    )


def read_json_strict(path: str) -> Any:
    return loads_json_strict(pathlib.Path(path).read_text(encoding="utf-8"))


_WIN_CMD_META_RE = re.compile(r'[\s"&|<>^()]')


def _win_cmd_quote(arg: str) -> str:
    if not arg:
        return '""'
    q = subprocess.list2cmdline([arg])
    if _WIN_CMD_META_RE.search(arg) and not q.startswith('"'):
        return '"' + re.sub(r"(\\+)$", r"\1\1", q) + '"'
    return q


def wrap_win_cmd(cmd: Sequence[str], *, is_windows: Optional[bool] = None) -> Union[List[str], str]:
    """Wrap Windows .cmd/.bat calls with COMSPEC /d /s /c to skip AutoRun hooks (stdin-safe)."""
    args = [str(x) for x in cmd]
    win = (os.name == "nt") if is_windows is None else is_windows
    if not win or not args or os.path.splitext(args[0])[1].lower() not in (".cmd", ".bat"):
        return args
    if any(ch in a for a in args for ch in ("\x00", "\r", "\n")):
        raise ValueError("control character disallowed in Windows command argument")
    comspec = (os.environ.get("COMSPEC") or "cmd.exe").strip('"')
    inner = " ".join(_win_cmd_quote(a) for a in args)
    return f'"{comspec}" /d /s /c "{inner}"'


def _fsync_dir(dir_path: pathlib.Path) -> None:
    if os.name == "nt":
        return
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        dfd = os.open(str(dir_path), flags)
    except OSError:
        return
    try:
        os.fsync(dfd)
    except OSError:
        pass
    finally:
        os.close(dfd)


def atomic_write_bytes(path: str, data: bytes, *, mode: int = 0o600) -> None:
    """Write bytes atomically with mkstemp + fsync + os.replace + parent dir fsync."""
    target = pathlib.Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp_name, mode)
        except OSError:
            pass
        os.replace(tmp_name, str(target))
        _fsync_dir(target.parent)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def atomic_write_text_durable(path: str, text: str, *, mode: int = 0o644) -> None:
    atomic_write_bytes(path, text.encode("utf-8"), mode=mode)


@contextlib.contextmanager
def file_lock(lock_path: str, *, timeout_sec: float = 5.0) -> Iterator[None]:
    """Call-scoped kernel file lock (auto-released on process exit; no stale lock files)."""
    lp = pathlib.Path(lock_path)
    lp.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lp, "a+b")
    acquired = False
    deadline = time.monotonic() + max(0.05, timeout_sec)
    try:
        while True:
            try:
                if fcntl is not None:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                elif msvcrt is not None:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                acquired = True
                break
            except (BlockingIOError, OSError):
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"lock timeout: {lp.name}")
                time.sleep(0.02)
        yield
    finally:
        if acquired:
            try:
                if fcntl is not None:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                elif msvcrt is not None:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        fh.close()


def append_jsonl_locked(path: str, lines: Sequence[str], *, timeout_sec: float = 5.0) -> None:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    lock_file = str(p) + ".lock"
    with file_lock(lock_file, timeout_sec=timeout_sec):
        with open(p, "a", encoding="utf-8") as f:
            for ln in lines:
                f.write(ln if ln.endswith("\n") else ln + "\n")
            f.flush()
            os.fsync(f.fileno())


def verify_output_contract(
    row: Dict[str, Any],
    *,
    base_dir: Optional[str] = None,
) -> Tuple[bool, str, str]:
    """Validate optional output_contract to prevent fake-complete outcomes."""
    contract = row.get("output_contract")
    if not isinstance(contract, dict):
        return (True, "ok", "")
    root = pathlib.Path(base_dir).resolve() if base_dir else None
    min_bytes = int(contract.get("min_bytes", 1) or 0)
    expected_files = contract.get("expected_files") or []
    json_validate = bool(contract.get("json_validate", False))
    summary_field = contract.get("summary_field")

    if isinstance(expected_files, list) and expected_files:
        if root is None:
            return (False, "invalid_output", "missing_base_dir_for_expected_files")
        for rel in expected_files:
            rel_s = str(rel)
            if not is_safe_rel_path(rel_s, root):
                return (False, "invalid_output", f"unsafe_expected_path:{rel_s}")
            fp = root / rel_s
            if not fp.is_file():
                return (False, "invalid_output", f"missing_file:{rel_s}")
            try:
                sz = fp.stat().st_size
            except OSError:
                return (False, "invalid_output", f"unreadable_file:{rel_s}")
            if sz < min_bytes:
                return (False, "invalid_output", f"file_too_small:{rel_s}")
            if json_validate and fp.suffix.lower() == ".json":
                try:
                    parsed = read_json_strict(str(fp))
                except (OSError, ValueError, UnicodeDecodeError) as exc:
                    return (False, "invalid_output", f"invalid_json:{rel_s}:{type(exc).__name__}")
                if summary_field and (not isinstance(parsed, dict) or not parsed.get(str(summary_field))):
                    return (False, "invalid_output", f"missing_summary_field:{summary_field}")

    if summary_field and not expected_files:
        payload = row.get("output") if isinstance(row.get("output"), dict) else row
        if not payload.get(str(summary_field)):
            return (False, "invalid_output", f"missing_summary_field:{summary_field}")
    return (True, "ok", "")


def xdg_cache_dir() -> pathlib.Path:
    override = os.environ.get("SWARM_IT_HOME")
    if override:
        return pathlib.Path(os.path.expanduser(override)) / "cache"
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return pathlib.Path(base) / "swarm-it"


def xdg_data_dir() -> pathlib.Path:
    override = os.environ.get("SWARM_IT_HOME")
    if override:
        return pathlib.Path(os.path.expanduser(override)) / "data"
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return pathlib.Path(base) / "swarm-it"


def default_run_dir(run_id: str) -> pathlib.Path:
    safe_id = re.sub(r"[^A-Za-z0-9_.\-]", "-", run_id.strip())[:64] or "default"
    return xdg_cache_dir() / "runs" / safe_id


def default_ledger_path() -> pathlib.Path:
    return xdg_data_dir() / "ledger.jsonl"


class AdaptiveWindow:
    """Thread-safe gentle 0.8x backoff concurrency window with explicit max_limit."""

    def __init__(
        self,
        initial: float,
        max_limit: float,
        *,
        min_limit: float = 1.0,
        backoff_factor: float = 0.8,
        recover_after: int = 10,
        cooldown_sec: float = 15.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_limit < 1.0:
            raise ValueError("max_limit must be >= 1.0")
        if not (0.5 <= backoff_factor < 1.0):
            raise ValueError("backoff_factor must be in [0.5, 1.0) to prevent cliff drops")
        self._lock = threading.Lock()
        self.min_limit = float(min_limit)
        self.max_limit = float(max_limit)
        self.limit = max(self.min_limit, min(self.max_limit, float(initial)))
        self.backoff_factor = float(backoff_factor)
        self.recover_after = max(1, int(recover_after))
        self.cooldown_sec = max(0.0, float(cooldown_sec))
        self._clock = clock
        self._clean_streak = 0
        self._last_backoff_at = -1e9
        self._backoffs = 0

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "limit_float": round(self.limit, 4),
                "effective_slots": max(1, int(math.floor(self.limit + 1e-9))),
                "max_limit": self.max_limit,
                "backoff_factor": self.backoff_factor,
                "clean_streak": self._clean_streak,
                "backoffs": self._backoffs,
            }

    def record_success(self) -> float:
        with self._lock:
            self._clean_streak += 1
            if self._clean_streak >= self.recover_after:
                self._clean_streak = 0
                self.limit = min(self.max_limit, self.limit + 1.0)
            return self.limit

    def record_throttle(self, *, force: bool = False) -> float:
        with self._lock:
            now = self._clock()
            self._clean_streak = 0
            if not force and (now - self._last_backoff_at) < self.cooldown_sec:
                return self.limit
            self._last_backoff_at = now
            self._backoffs += 1
            self.limit = max(self.min_limit, round(self.limit * self.backoff_factor, 4))
            return self.limit


def run_dual_lane_stream(
    items: Sequence[Any],
    worker: Callable[[Any], Any],
    is_tail: Callable[[Any], bool],
    *,
    fast_limit: int = 4,
    tail_limit: int = 1,
) -> List[Any]:
    """Execute fast and tail items concurrently in separate lanes so tails never starve fast items."""
    fast_q: "collections.deque[Tuple[int, Any]]" = collections.deque()
    tail_q: "collections.deque[Tuple[int, Any]]" = collections.deque()
    for idx, item in enumerate(items):
        (tail_q if is_tail(item) else fast_q).append((idx, item))

    results: List[Any] = [None] * len(items)
    errors: List[Tuple[int, BaseException]] = []
    err_lock = threading.Lock()

    def _drain(q: "collections.deque[Tuple[int, Any]]", conc: int) -> None:
        qlock = threading.Lock()

        def _loop() -> None:
            while True:
                with qlock:
                    if not q:
                        return
                    idx, it = q.popleft()
                try:
                    results[idx] = worker(it)
                except BaseException as exc:  # pragma: no cover - surfaced below
                    with err_lock:
                        errors.append((idx, exc))

        threads = [threading.Thread(target=_loop, daemon=True) for _ in range(max(1, min(conc, len(q))))]
        for th in threads:
            th.start()
        for th in threads:
            th.join()

    t_fast = threading.Thread(target=_drain, args=(fast_q, fast_limit), daemon=True)
    t_tail = threading.Thread(target=_drain, args=(tail_q, tail_limit), daemon=True)
    if fast_q:
        t_fast.start()
    if tail_q:
        t_tail.start()
    if fast_q:
        t_fast.join()
    if tail_q:
        t_tail.join()
    if errors:
        errors.sort(key=lambda x: x[0])
        raise errors[0][1]
    return results
