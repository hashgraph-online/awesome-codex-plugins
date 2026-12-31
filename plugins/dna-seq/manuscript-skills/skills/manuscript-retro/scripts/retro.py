# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6"]
# ///
"""Where a run of this plugin made its agent struggle: the signals, the checked defects, and an issue to send.

    retro.py collect RUN [--transcript FILE ...] [--log FILE] --out SIGNALS.json [--md SIGNALS.md]
    retro.py check RETRO.yaml --signals SIGNALS.json
    retro.py issue RETRO.yaml --signals SIGNALS.json --out ISSUE.md

`collect` reads what the run left and, when given, the session's transcript (Claude Code's JSON lines, or the events
of Codex's `exec --json`) and a plain log the agent kept. Each signal has an id that stays the same when the run is
collected again (its kind and a short hash of where it was seen, `dismissed-3f2a1c`), a kind, where it was seen and
its evidence:

- failed_command   a command the run recorded with a non-zero exit, with the first lines of its error output
- interrupted      a command the run recorded as started and never finished
- run_issue        an issue the run recorded (other than a command's failure, which is failed_command)
- repeated_check   a stage's check written more than once (check.json, check.2.json ...): a contract it failed
- retried_workspace a workspace or brief built again (defender.2, SEAT.2) with nothing recorded between the attempts
- attempts_by_design numbered attempts with an edit, answer or command recorded between them, as the skills ask
                   (a check run again after edits, the second re-check): one line per stage, with the count
- seat_failed      a seat's session on another CLI that did not answer (its seat-run.json: failed, limited, stopped)
- helper_script    a script inside the run folder, or one the agent wrote during the session: work our scripts
                   left to it
- dismissed        a flag a script raised and the stage dismissed, with the stage's reason: a false alarm (read
                   from each stage's newest findings attempt; never the dashboard's merged inventory)
- stage_time       how long each stage took, from its begin to its finish, and each coordinator step (revise,
                   corrected, recheck) recorded under a stage
- agent_point      a point from the agent's own list (`--items FILE`, one a line or a YAML list)
- tool_error       a tool call that failed in the transcript, with its command and the error's first lines
- busy             a command refused because another held the run ("Run is busy")
- log_line         a line of the agent's own log that names a struggle, a miss, a workaround or a false positive

It judges nothing. The agent reads the signals and writes RETRO.yaml: each defect with its kind, owner (a skill, or
a script under skills/), what happened, the signals and quotes that show it, its cost and the fix; every signal is
cited by a defect or listed in `not_defects` with why (one entry may list several signals under one why), or, for a
point that could not be classified, in `not_classified` with the reason. `check` refuses a defect with no evidence, an owner that is
not one of the plugin's skills or scripts, a quote its file does not hold, or a signal accounted for nowhere.
`issue` writes the defects as one issue for the plugin's repository, grouped by owner, with no machine paths.
"""

from __future__ import annotations

import hashlib
import json
import getpass
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Optional

import typer
import yaml

app = typer.Typer(add_completion=False, no_args_is_help=True)
PLUGIN = Path(__file__).resolve().parents[3]
SKILLS = sorted(p.name for p in (PLUGIN / "skills").iterdir() if (p / "SKILL.md").is_file())
KINDS = ("blocked", "failed", "false-alarm", "missed", "manual-work", "unclear-instruction",
         "misleading-instruction", "slow", "other")
COSTS = ("blocks the run", "wrong result", "time", "confusion")
SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".js", ".ts", ".r", ".R"}
STRUGGLE = re.compile(r"\b(?:STRUGGLE|MISS(?:ED)?|work-?around|false positive|false alarm|fudge|by hand|"
                      r"wrote (?:a|my own|the) (?:script|generator|wrapper|helper)|refused|trap)\b", re.IGNORECASE)
NUMBERED = re.compile(r"^(?P<stem>.+?)\.(?P<n>\d+)(?P<ext>\.[A-Za-z0-9]+)?$")
# What a later attempt of a stage's findings may add by design (stage_findings.py answer: hand-off answers, changes).
ADDED_BY_DESIGN = ("answers", "changes")


def _only_adds_answers(path: Path, m: re.Match) -> bool:
    """Whether a numbered JSON file differs from the attempt before it only in what is added by design, so that it is
    no workspace built again (findings.2.json written by `stage_findings.py answer`)."""
    if (m.group("ext") or "") != ".json":
        return False
    n = int(m.group("n"))
    before = path.parent / (f"{m.group('stem')}.{n - 1}.json" if n > 2 else f"{m.group('stem')}.json")
    try:
        new, old = (json.loads(x.read_text(encoding="utf-8")) for x in (path, before))
    except (OSError, ValueError):
        return False
    if not isinstance(new, dict) or not isinstance(old, dict):
        return False
    strip = lambda d: {k: v for k, v in d.items() if k not in ADDED_BY_DESIGN}  # noqa: E731
    return strip(new) == strip(old)
HOME = re.compile(r"(?:/home|/Users)/[^/\s]+|[A-Za-z]:\\\\Users\\\\[^\\\\\s]+")


# Mounts where a machine keeps people's own folders: the part after them names a person, a project or a host.
MOUNTS = re.compile(r"(?<![~\w.<>-])/(?:mnt|scratch|work|storage|media|Volumes|srv|gpfs|lustre|nfs|projects?|groups?)/[^\s\"'`)\]]+"
                    r"|/var/folders/[^\s\"'`)\]]+|/private/var/[^\s\"'`)\]]+")


def _account() -> str:
    try:
        return getpass.getuser()
    except Exception:  # no login name (a container): nothing to hide
        return ""


def private(text: str) -> str:
    """No machine paths in what a signal quotes: home folders become ~, data folders <data>, temp folders <tmp>,
    other mounts of people's folders <path>, and the account's name <user> wherever it is left."""
    text = HOME.sub("~", str(text))
    text = re.sub(r"/data/[^/\s\"']+", "<data>", text)  # a cluster's per-account data folder names the account
    text = re.sub(r"/tmp/[^\s\"']+", "<tmp>", text)
    text = MOUNTS.sub("<path>", text)
    if (user := _account()) and len(user) >= 3:
        text = re.sub(rf"(?<![\w-]){re.escape(user)}(?![\w-])", "<user>", text)
    return text


def first_lines(text: str, n: int = 3, width: int = 240) -> str:
    lines = [l.strip() for l in str(text).splitlines() if l.strip()]
    return private(" | ".join(lines[:n]))[:width]


def _when(stamp: Optional[str]) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")) if stamp else None
    except ValueError:
        return None


class Signals:
    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def add(self, kind: str, where: str, evidence: str, **extra: Any) -> None:
        # An id that does not move when the run is collected again: its kind and a hash of where it was seen (and of
        # its evidence, which tells apart two signals seen in one place).
        where, evidence = private(where), private(evidence)
        base = f"{kind.replace('_', '-')}-" + hashlib.sha1(f"{kind}\0{where}\0{evidence}".encode("utf-8")).hexdigest()[:6]
        sid, n = base, 1
        taken = {i["id"] for i in self.items}
        while sid in taken:
            n += 1
            sid = f"{base}-{n}"
        self.items.append({"id": sid, "kind": kind, "where": where, "evidence": evidence, **extra})


def from_run(run: Path, out: Signals) -> dict:
    record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    for skill, entry in sorted((record.get("skills") or {}).items()):
        for c in entry.get("commands") or []:
            argv = " ".join(map(str, c.get("argv") or []))
            if c.get("state") == "interrupted" or (c.get("state") == "running" and c.get("exit_code") is None):
                out.add("interrupted", f"{skill} command {c.get('attempt')}", argv[:200], skill=skill)
            elif c.get("exit_code") and not c.get("listed"):  # a check that listed what it found did not fail
                texts = {rel.rsplit(".", 2)[-2]: (run / rel).read_text(encoding="utf-8", errors="replace")
                         for rel in c.get("outputs") or [] if (run / rel).is_file()}
                err = texts.get("stderr", "").strip() or texts.get("stdout", "")[-1200:]
                out.add("failed_command", f"{skill} command {c.get('attempt')} (exit {c.get('exit_code')})",
                        f"{argv[:200]} → {first_lines(err)}", skill=skill, exit_code=c.get("exit_code"))
        for issue in entry.get("issues") or []:
            if issue.get("kind") not in ("command_failure",):
                out.add("run_issue", f"{skill}: {issue.get('kind')}", str(issue.get("message", ""))[:300], skill=skill)
        start, end = _when(entry.get("started_at")), _when(entry.get("finished_at"))
        if start and end:
            out.add("stage_time", skill, f"{round((end - start).total_seconds() / 60, 1)} minutes, "
                    f"status {entry.get('status')}", skill=skill, minutes=round((end - start).total_seconds() / 60, 1))
        for step, sub in sorted((entry.get("stages") or {}).items()):  # the coordinator's own steps
            a, b = _when((sub or {}).get("started_at")), _when((sub or {}).get("finished_at"))
            if a and b:
                minutes = round((b - a).total_seconds() / 60, 1)
                out.add("stage_time", f"{skill} / {step}", f"{minutes} minutes, status {sub.get('status')}",
                        skill=skill, minutes=minutes)
        folder = run / skill
        if folder.is_dir():
            checks = sorted(p.name for p in folder.glob("check*.json"))
            groups: dict[str, list[str]] = {}
            for name in checks:
                m = NUMBERED.match(name.removesuffix(".json"))
                groups.setdefault(m.group("stem") if m else name.removesuffix(".json"), []).append(name)
            for stem, names in groups.items():
                if len(names) > 1:
                    out.add("repeated_check", f"{skill}/{stem}", f"{len(names)} attempts: {', '.join(names)}",
                            skill=skill, attempts=len(names))
            by_design = []
            for p in sorted([*folder.glob("*"), *folder.glob("briefs/*")]):
                m = NUMBERED.match(p.name)
                if m and (p.parent / ((m.group("stem")) + (m.group("ext") or ""))).exists() and not p.name.startswith("check") \
                        and not _only_adds_answers(p, m):
                    if _work_between(record, _previous_attempt(p, m), p):
                        by_design.append(p.relative_to(folder).as_posix())
                    elif p.suffix.lower() not in (".log", ".txt"):  # a numbered log is a command's output, no workspace
                        out.add("retried_workspace", f"{skill}/{p.relative_to(folder).as_posix()}",
                                f"built again beside {m.group('stem')}{m.group('ext') or ''}, nothing recorded between",
                                skill=skill)
            if by_design:
                out.add("attempts_by_design", skill, f"{len(by_design)} numbered attempts with an edit, answer or "
                        f"command recorded since the one before: {', '.join(by_design[:12])}"
                        + (" ..." if len(by_design) > 12 else ""), skill=skill, attempts=len(by_design))
            findings = _newest_attempt(folder / "findings.json")
            if skill != "manuscript-dashboard" and findings.is_file():  # the merged inventory repeats the stages' flags
                try:
                    data = json.loads(findings.read_text(encoding="utf-8"))
                except ValueError:
                    data = {}
                for d in (data.get("dismissed") or []) if isinstance(data, dict) else []:
                    what = d.get("message") or d.get("summary") or d.get("title") or d.get("finding") or d
                    why = d.get("reason") or d.get("why") or d.get("dismissed_because") or ""
                    out.add("dismissed", f"{skill}: {d.get('check') or d.get('source') or d.get('id') or 'flag'}",
                            f"{str(what)[:220]} — dismissed: {str(why)[:220]}", skill=skill)
    for p in sorted(run.rglob("seat-run*.json")):
        try:
            seat = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if isinstance(seat, dict) and seat.get("status") not in (None, "answered"):
            where = p.parent.relative_to(run)
            took = f" after {round(float(seat['seconds']))} s" if str(seat.get("seconds") or "").replace(".", "", 1).isdigit() else ""
            out.add("seat_failed", where.as_posix(), f"{seat['status']}{took}: {first_lines(str(seat.get('error') or ''))}",
                    skill=where.parts[0] if where.parts else "")
    for p in sorted(run.rglob("*")):
        if p.is_file() and p.suffix in SCRIPT_SUFFIXES and "inputs" not in p.relative_to(run).parts:
            out.add("helper_script", p.relative_to(run).as_posix(),
                    f"{sum(1 for _ in p.open(encoding='utf-8', errors='replace'))} lines in the run folder")
    plugin = record.get("plugin") or {}
    return {"version": plugin.get("version"), "commit": plugin.get("commit")}


def _previous_attempt(path: Path, m: re.Match) -> Path:
    n = int(m.group("n"))
    ext = m.group("ext") or ""
    return path.parent / (f"{m.group('stem')}.{n - 1}{ext}" if n > 2 else f"{m.group('stem')}{ext}")


def _newest_attempt(path: Path) -> Path:
    """findings.json, or its newest numbered attempt (findings.3.json), which holds the stage's last word."""
    numbered = [(int(m.group("n")), p) for p in path.parent.glob(f"{path.stem}.*{path.suffix}")
                if (m := NUMBERED.match(p.name)) and m.group("stem") == path.stem and (m.group("ext") or "") == path.suffix]
    return max(numbered)[1] if numbered else path


def _work_between(record: dict, before: Path, after: Path) -> bool:
    """Whether the run recorded an edit, an answer or a command between two attempts' writes: then the later one is
    an attempt the skills ask for (a check after a round of edits), not a workspace built again for nothing."""
    try:
        lo, hi = before.stat().st_mtime, after.stat().st_mtime
    except OSError:
        return False
    if hi <= lo:
        return False
    for entry in (record.get("skills") or {}).values():
        for item in [*(entry.get("changes") or []), *(entry.get("commands") or []), *(entry.get("artifacts") or [])]:
            when = _when(item.get("recorded_at") or item.get("finished_at"))
            if when and lo < when.timestamp() < hi:
                return True
    return False


def _blocks(entry: dict) -> list[dict]:
    content = (entry.get("message") or {}).get("content")
    return content if isinstance(content, list) else []


# A script written by a shell redirect (`cat >$T/decide.py <<PY`, `tee x.sh`), as Codex and Claude Code agents do.
REDIRECTED_SCRIPT = re.compile(r"(?:>{1,2}|\btee(?:\s+-a)?)\s*[\"']?([^\s\"'<>|;&()]+\.(?:py|sh|ps1|js|ts|[rR]))(?![\w.])")
SHELL_WRAP = re.compile(r"^\S*(?:bash|sh|zsh)\s+-l?c\s+(['\"])(?P<body>.*)\1$", re.DOTALL)


def _unwrapped(command: str) -> str:
    """A Codex command without the shell it was run under (`/usr/bin/bash -lc '...'`)."""
    m = SHELL_WRAP.match(command.strip())
    return (m.group("body") if m else command).strip()


# A heredoc's body: `cat > x.py <<'PY' ... PY`.
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", re.DOTALL)


def _wrote_script(path: Path, target: str, how: str, written: set[str], out: Signals, lines: int | None = None) -> None:
    """A script the agent wrote, once per file, with its length when it is known: a ten-line look at a file reads
    apart from a three-hundred-line generator."""
    if "/skills/" not in target and target not in written:
        written.add(target)
        size = f" ({lines} line{'' if lines == 1 else 's'})" if lines else ""
        out.add("helper_script", f"{path.name}: {how}", f"the agent wrote {Path(target).name}{size}",
                file=private(target), **({"lines": lines} if lines else {}))


def _shell_scripts(command: str, path: Path, written: set[str], out: Signals) -> None:
    """Scripts a shell command wrote by a redirect or tee, with the heredoc's length when it gives one."""
    bodies = [m.group(2) for m in HEREDOC.finditer(command)]
    for n, m in enumerate(REDIRECTED_SCRIPT.finditer(command)):
        lines = len(bodies[n].splitlines()) if n < len(bodies) else None
        _wrote_script(path, m.group(1), "shell", written, out, lines)


# runs.py's refusal as it prints it, at a line's start; the words inside source code or a search's output are not one.
BUSY = re.compile(r"^(?:Error: )?Run is busy: .*$", re.M)


def _codex_event(entry: dict, path: Path, state: dict, out: Signals) -> None:
    """One line of Codex's `exec --json` events, read for the signals a Claude transcript gives."""
    kind, item = entry.get("type"), entry.get("item") or {}
    if kind in ("error", "turn.failed"):
        message = entry.get("message") or (entry.get("error") or {}).get("message") or entry
        out.add("tool_error", f"{path.name}: {kind}", first_lines(str(message)))
        return
    if item.get("type") == "file_change" and kind == "item.completed":
        for change in item.get("changes") or []:
            target = str(change.get("path") or "")
            if Path(target).suffix in SCRIPT_SUFFIXES:
                _wrote_script(path, target, "patch", state["written"], out)
        return
    if item.get("type") != "command_execution":
        return
    command = _unwrapped(str(item.get("command") or ""))
    if kind == "item.started":
        state["open"][item.get("id")] = command
        return
    if kind != "item.completed":
        return
    state["open"].pop(item.get("id"), None)
    state["seen"][command] = state["seen"].get(command, 0) + 1
    _shell_scripts(command, path, state["written"], out)
    text = str(item.get("aggregated_output") or "")
    shown = _last_step(command)
    if BUSY.search(text):
        busy = BUSY.search(text).group(0)
        out.add("busy", f"{path.name}: command", f"{shown} → {first_lines(busy, 1)}")
    elif item.get("status") == "failed" or str(item.get("exit_code") or 0) not in ("0", "None"):
        # A script's error comes last in the joined output, after whatever its earlier steps printed.
        tail = "\n".join([l for l in text.splitlines() if l.strip()][-3:])
        out.add("tool_error", f"{path.name}: command (exit {item.get('exit_code')})", f"{shown} → {first_lines(tail)}")


def _last_step(command: str, width: int = 160) -> str:
    """The step a long shell script ended on (its last line that does something), not the preamble it opens with."""
    lines = [l.strip() for l in command.splitlines() if l.strip() and not l.strip().startswith("#")]
    if len(lines) <= 1:
        steps = [x.strip() for x in re.split(r"\s*(?:&&|\|\||;)\s*", " ".join(command.split())) if x.strip()]
        # A compound command: the step it ended on is the one that failed or printed last.
        return (" ".join(command.split()) if len(steps) <= 1 else f"… last step: {steps[-1]}")[:width]
    return ("… " + lines[-1])[:width]


def from_transcript(path: Path, out: Signals) -> None:
    """A Claude Code transcript, or Codex's `exec --json` events (told apart line by line)."""
    codex: dict[str, Any] = {"open": {}, "seen": {}, "written": set()}
    calls: dict[str, dict] = {}
    seen_commands: dict[str, int] = {}
    written: set[str] = set()
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        if "item" in entry or str(entry.get("type", "")).startswith(("thread.", "turn.")) or entry.get("type") == "error":
            _codex_event(entry, path, codex, out)
            continue
        for b in _blocks(entry):
            if b.get("type") == "tool_use":
                calls[b.get("id", "")] = b
                inp = b.get("input") or {}
                if b.get("name") in ("Write", "Edit") and Path(str(inp.get("file_path", ""))).suffix in SCRIPT_SUFFIXES:
                    content = inp.get("content") if b.get("name") == "Write" else None
                    _wrote_script(path, str(inp.get("file_path")), str(b.get("name")), written, out,
                                  len(str(content).splitlines()) if content else None)
                if b.get("name") == "Bash":
                    cmd = str(inp.get("command", "")).strip()
                    seen_commands[cmd] = seen_commands.get(cmd, 0) + 1
                    _shell_scripts(cmd, path, written, out)  # Claude Code agents write scripts through the shell too
            elif b.get("type") == "tool_result":
                text = b.get("content")
                if isinstance(text, list):
                    text = " ".join(str(x.get("text", "")) for x in text if isinstance(x, dict))
                text = str(text or "")
                call = calls.get(b.get("tool_use_id", ""), {})
                command = str((call.get("input") or {}).get("command") or (call.get("input") or {}).get("file_path") or "")
                if BUSY.search(text):
                    out.add("busy", f"{path.name}: {call.get('name', 'tool')}", f"{command[:160]} → {first_lines(text, 1)}")
                elif str(b.get("is_error")).lower() == "true":
                    shown = _last_step(command) if call.get("name") == "Bash" else command[:160]
                    out.add("tool_error", f"{path.name}: {call.get('name', 'tool')}", f"{shown} → {first_lines(text)}")
    for command in codex["open"].values():
        out.add("tool_error", f"{path.name}: command", f"{' '.join(command.split())[:160]} → never finished")
    seen_commands = {c: seen_commands.get(c, 0) + codex["seen"].get(c, 0) for c in {*seen_commands, *codex["seen"]}}
    for cmd, n in seen_commands.items():
        if n >= 3 and "until" not in cmd and "sleep" not in cmd:
            out.add("tool_error", f"{path.name}: Bash repeated", f"the same command {n} times: {cmd[:160]}", repeats=n)


def from_items(path: Path, out: Signals) -> None:
    """The agent's own list of points (a YAML list of strings or of {point, where}, else one point a line), one signal
    each, so a point that is no defect, or that could not be classified, has a place in RETRO.yaml."""
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        data = None
    if isinstance(data, dict):
        data = data.get("items") or data.get("points")
    if not isinstance(data, list):
        data = [line.strip().lstrip("-*0123456789.) ").strip() for line in text.splitlines()]
    for n, item in enumerate((x for x in data if x), 1):
        point = item.get("point") or item.get("what") or "" if isinstance(item, dict) else str(item)
        where = item.get("where") if isinstance(item, dict) and item.get("where") else f"{path.name} item {n}"
        if str(point).strip():
            out.add("agent_point", str(where), str(point).strip()[:300])


def from_log(path: Path, out: Signals) -> None:
    for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if STRUGGLE.search(line):
            out.add("log_line", f"{path.name}:{n}", line.strip()[:300])


def markdown(signals: list[dict], run: str) -> str:
    lines = [f"# Where the run struggled: the signals ({run})", "",
             "What the run left, read by `retro.py collect`. Nothing here is judged yet: each signal becomes a defect in "
             "RETRO.yaml, or goes to `not_defects` with why.", ""]
    kinds: dict[str, list[dict]] = {}
    for s in signals:
        kinds.setdefault(s["kind"], []).append(s)
    lines += ["| Kind | Count |", "|---|---|", *[f"| {k} | {len(v)} |" for k, v in kinds.items()], ""]
    for kind, items in kinds.items():
        lines += [f"## {kind}", ""]
        lines += [f"- **{s['id']}** {s['where']}: {s['evidence']}" for s in items]
        lines.append("")
    return "\n".join(lines)


@app.command()
def collect(run: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="The run folder (holds run.json)")],
            out: Annotated[Path, typer.Option("--out", help="SIGNALS.json")],
            transcript: Annotated[Optional[list[Path]], typer.Option("--transcript", exists=True, dir_okay=False,
                                                                     help="A session transcript: Claude Code's JSON lines or Codex's exec --json events")] = None,
            log: Annotated[Optional[Path], typer.Option("--log", exists=True, dir_okay=False,
                                                        help="A plain log the agent kept")] = None,
            items: Annotated[Optional[Path], typer.Option("--items", exists=True, dir_okay=False,
                                                          help="The agent's own list of points, one signal each")] = None,
            md: Annotated[Optional[Path], typer.Option("--md")] = None) -> None:
    """Gather the signals of a run, its transcripts and its log."""
    if not (run / "run.json").is_file():
        raise typer.BadParameter(f"{run} holds no run.json.")
    signals = Signals()
    plugin = from_run(run, signals)
    for t in transcript or []:
        from_transcript(t, signals)
    if log:
        from_log(log, signals)
    if items:
        from_items(items, signals)
    result = {"run": run.name, "plugin": plugin, "signals": signals.items}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if md:
        md.write_text(markdown(signals.items, run.name), encoding="utf-8")
    counts: dict[str, int] = {}
    for s in signals.items:
        counts[s["kind"]] = counts.get(s["kind"], 0) + 1
    typer.echo(json.dumps({"signals": len(signals.items), "by_kind": counts, "out": str(out)}, indent=2))


def _owner_ok(owner: str) -> bool:
    if owner in SKILLS:
        return True
    # Any file of the plugin: a skill's script, or the progress pane and its tools under hooks/.
    return ".." not in Path(owner).parts and (PLUGIN / owner).is_file()


def problems_of(retro: dict, signals: list[dict], root: Path) -> list[str]:
    problems: list[str] = []
    ids = {s["id"] for s in signals}
    cited: set[str] = set()
    defects = retro.get("defects") or []
    if not defects and not retro.get("not_defects"):
        problems.append("No defects and no not_defects: say what each signal was.")
    seen = set()
    for n, d in enumerate(defects, 1):
        did = str(d.get("id") or "")
        where = did or f"defect {n}"
        if not re.fullmatch(r"R\d+", did) or did in seen:
            problems.append(f"{where}: needs a unique id R1, R2, ...")
        seen.add(did)
        if d.get("kind") not in KINDS:
            problems.append(f"{where}: kind is one of {', '.join(KINDS)}")
        if d.get("cost") not in COSTS:
            problems.append(f"{where}: cost is one of {', '.join(COSTS)}")
        owner = str(d.get("owner") or "")
        if not _owner_ok(owner):
            problems.append(f"{where}: owner '{owner}' is neither one of the plugin's skills nor a file of the plugin")
        for field in ("what", "fix"):
            if not str(d.get(field) or "").strip():
                problems.append(f"{where}: needs `{field}`")
        evidence = d.get("evidence") or []
        if not evidence:
            problems.append(f"{where}: needs evidence (signals, or a quote with its file)")
        for e in evidence:
            if isinstance(e, str):
                if e not in ids:
                    problems.append(f"{where}: cites {e}, which is no signal")
                cited.add(e)
            elif isinstance(e, dict) and e.get("signal") and str(e.get("say") or "").strip():
                if str(e["signal"]) not in ids:
                    problems.append(f"{where}: cites {e['signal']}, which is no signal")
                cited.add(str(e["signal"]))
            elif isinstance(e, dict) and e.get("quote") and e.get("file"):
                f = (root / str(e["file"])) if not Path(str(e["file"])).is_absolute() else Path(str(e["file"]))
                if not f.is_file():
                    problems.append(f"{where}: {e['file']} does not exist")
                elif " ".join(str(e["quote"]).split()) not in " ".join(
                        f.read_text(encoding="utf-8", errors="replace").split()):  # notes are wrapped
                    problems.append(f"{where}: the quote is not in {e['file']}: {str(e['quote'])[:80]}")
            else:
                problems.append(f"{where}: each evidence entry is a signal id, {{signal, say}} or {{quote, file}}")
        problems += _instruction_problems(d, where)
    for nd in retro.get("not_defects") or []:
        # One entry may set several signals aside with one reason: {signals: [G3, G4], why: ...}.
        sids = ([str(x) for x in nd.get("signals") or []] if isinstance(nd, dict) and nd.get("signals")
                else [str(nd.get("signal") if isinstance(nd, dict) else nd)])
        for sid in sids:
            if sid not in ids:
                problems.append(f"not_defects: {sid} is no signal")
            cited.add(sid)
        if not isinstance(nd, dict) or not str(nd.get("why") or "").strip():
            problems.append(f"not_defects: {', '.join(sids)} needs a why")
    for nc in retro.get("not_classified") or []:
        sids = ([str(x) for x in nc.get("signals") or []] if isinstance(nc, dict) and nc.get("signals")
                else [str(nc.get("signal") if isinstance(nc, dict) else nc)])
        for sid in sids:
            if sid not in ids:
                problems.append(f"not_classified: {sid} is no signal")
            cited.add(sid)
        if not isinstance(nc, dict) or not str(nc.get("reason") or nc.get("why") or "").strip():
            problems.append(f"not_classified: {', '.join(sids)} needs a reason (why it could not be classified)")
    for s in signals:
        if s["id"] not in cited and s["kind"] not in ("stage_time", "attempts_by_design"):
            problems.append(f"{s['id']} ({s['kind']}, {s['where']}) is accounted for nowhere: cite it in a defect or "
                            "list it in not_defects with why")
    return problems


def _instruction_problems(d: dict, where: str) -> list[str]:
    """`instruction`: the plugin's written text the agent was following when the defect happened ({file, quote}, the
    file under skills/). Required on a misleading-instruction defect, whose fix then changes that text."""
    ins = d.get("instruction")
    if ins is None:
        return [f"{where}: a misleading-instruction defect needs `instruction: {{file, quote}}`, the plugin text the "
                "agent followed"] if d.get("kind") == "misleading-instruction" else []
    if not isinstance(ins, dict) or not ins.get("file") or not ins.get("quote"):
        return [f"{where}: `instruction` is {{file, quote}}"]
    rel = str(ins["file"]).replace("\\", "/")
    f = PLUGIN / rel
    if not rel.startswith("skills/") or not f.is_file():
        return [f"{where}: instruction file {rel} is no file under skills/"]
    if " ".join(str(ins["quote"]).split()) not in " ".join(f.read_text(encoding="utf-8", errors="replace").split()):
        return [f"{where}: the instruction quote is not in {rel}: {str(ins['quote'])[:80]}"]
    return []


def _load(retro: Path, signals: Path) -> tuple[dict, list[dict], dict]:
    data = yaml.safe_load(retro.read_text(encoding="utf-8")) or {}
    collected = json.loads(signals.read_text(encoding="utf-8"))
    return data, collected.get("signals") or [], collected.get("plugin") or {}


@app.command()
def check(retro: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
          signals: Annotated[Path, typer.Option("--signals", exists=True, dir_okay=False)],
          root: Annotated[Path, typer.Option("--root", help="Where evidence file paths start")] = Path(".")) -> None:
    """Refuse a defect with no evidence or no owner, a quote its file lacks, and a signal accounted for nowhere."""
    data, items, _ = _load(retro, signals)
    problems = problems_of(data, items, root)
    typer.echo("\n".join(f"- {p}" for p in problems) if problems else "No problem")
    raise typer.Exit(1 if problems else 0)


# What a signal's own line may say in an issue: these kinds carry only names, counts and times. The others carry the
# run's text (a dismissed flag's message and reason, a command's output, a run issue's words, a log line), which
# may hold the paper's sentences or the authors' notes: the issue names only what raised them, unless the defect
# gives that signal a line of its own ({signal, say}) or quotes it ({quote, file}).
NAMES_ONLY = {"stage_time", "repeated_check", "retried_workspace", "helper_script", "attempts_by_design"}
SAYS = {"dismissed": "a flag the stage dismissed", "run_issue": "an issue the run recorded",
        "tool_error": "a tool call that failed", "busy": "a command refused while the run was busy",
        "log_line": "a line of the agent's log", "seat_failed": "a seat's session that did not answer", "interrupted": "a command that never finished",
        "failed_command": "a command that failed", "agent_point": "a point of the agent's own list"}


def mask_runs(text: str) -> str:
    """A run's path, or a project's folder after a masked root, as RUN/... or <path>: no project name stays."""
    text = re.sub(r"(?:<data>|<path>|~)(?:/[^\s\"'/]+)+/(?=\d{8}T\d{6}Z)", "", text)
    return re.sub(r"(?:<data>|<path>|~)(?:/[^\s\"'/]+)+", "<path>", text)


def public_line(signal: dict) -> str:
    """A cited signal as an issue may print it: its kind, where it was seen, and for a command the scripts it ran
    with their exit code; never the text it quoted."""
    where = mask_runs(str(signal["where"]))
    if signal["kind"] in NAMES_ONLY:
        return f"{where}: {mask_runs(str(signal['evidence']))}"
    said = SAYS.get(signal["kind"], signal["kind"].replace("_", " "))
    if signal["kind"] in ("failed_command", "interrupted"):
        scripts = sorted({Path(t).name for t in str(signal["evidence"]).split() if t.endswith((".py", ".sh"))})
        said += f" ({', '.join(scripts)})" if scripts else ""
    return f"{where}: {said}"


PAPER_RUN = 8  # this many words in a row from the manuscript is its sentence, not a description of a defect
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")
PAPER_SUFFIXES = (".md", ".markdown", ".tex", ".txt", ".qmd", ".rmd")


def _words(text: str) -> list[str]:
    return [w.lower() for w in WORD.findall(text)]


def run_inputs(run: Path) -> list[Path]:
    """The manuscript files the run read: run.json's `inputs` snapshots (text formats only)."""
    try:
        data = json.loads((run / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    files = [run / str(i.get("snapshot") or "") for i in data.get("inputs") or [] if isinstance(i, dict)]
    return [f for f in files if f.is_file() and f.suffix.lower() in PAPER_SUFFIXES]


def paper_text_problems(retro: dict, papers: list[Path], run_of: int = PAPER_RUN) -> list[str]:
    """Each field the issue prints from the agent's own words (the summary, a defect's what and fix, a signal's
    `say`, a quote) that repeats `run_of` or more words in a row of the manuscript. The issue goes to a public
    tracker; the paper's sentences may be unpublished. The instruction quote is the plugin's own text, never read."""
    grams: set[tuple[str, ...]] = set()
    for p in papers:
        w = _words(p.read_text(encoding="utf-8", errors="replace"))
        grams.update(tuple(w[i:i + run_of]) for i in range(len(w) - run_of + 1))
    if not grams:
        return []

    def holds(text: str) -> str | None:
        w = _words(text)
        for i in range(len(w) - run_of + 1):
            if tuple(w[i:i + run_of]) in grams:
                return " ".join(w[i:i + run_of])
        return None

    fields: list[tuple[str, str]] = [("summary", str(retro.get("summary") or ""))]
    for n, d in enumerate(retro.get("defects") or [], 1):
        did = str(d.get("id") or f"defect {n}")
        fields += [(f"{did} what", str(d.get("what") or "")), (f"{did} fix", str(d.get("fix") or ""))]
        for e in d.get("evidence") or []:
            if isinstance(e, dict) and e.get("say"):
                fields.append((f"{did} say on {e.get('signal')}", str(e["say"])))
            elif isinstance(e, dict) and e.get("quote"):
                fields.append((f"{did} quote from {Path(str(e.get('file') or '')).name}", str(e["quote"])))
    problems = []
    for name, text in fields:
        if found := holds(text):
            problems.append(f"{name} repeats the manuscript's words (\"{found[:60]}…\"): describe the passage "
                            "(its section, what kind of sentence) instead of quoting it")
    return problems


@app.command()
def issue(retro: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
          signals: Annotated[Path, typer.Option("--signals", exists=True, dir_okay=False)],
          out: Annotated[Path, typer.Option("--out")],
          root: Annotated[Path, typer.Option("--root")] = Path("."),
          run: Annotated[Optional[Path], typer.Option(
              "--run", exists=True, file_okay=False,
              help="The run folder, to refuse the manuscript's sentences (default: the folder above the signals' "
                   "folder when it holds run.json)")] = None,
          paper: Annotated[Optional[list[Path]], typer.Option(
              "--paper", exists=True, dir_okay=False, help="A manuscript file to check against; repeat")] = None) -> None:
    """The defects as one issue for the plugin's repository, grouped by owner, with no machine paths and none of the
    manuscript's sentences."""
    data, items, ran = _load(retro, signals)
    problems = problems_of(data, items, root)
    if run is None and (signals.resolve().parent.parent / "run.json").is_file():
        run = signals.resolve().parent.parent
    papers = [*(run_inputs(run) if run else []), *(paper or [])]
    problems += paper_text_problems(data, papers)
    if problems:
        typer.echo("Run `check` first; it finds:\n" + "\n".join(f"- {p}" for p in problems), err=True)
        raise typer.Exit(1)
    by_id = {s["id"]: s for s in items}
    plugin = ran.get("version") or "?"
    commit = f" ({str(ran['commit'])[:7]})" if ran.get("commit") else ""
    defects = data.get("defects") or []
    lines = [f"Where a run of manuscript-skills {plugin}{commit} made its agent struggle: {len(defects)} defects, from "
             f"`retro.py` (manuscript-retro). {str(data.get('summary') or '').strip()}".strip(), ""]
    owners: dict[str, list[dict]] = {}
    for d in defects:
        owners.setdefault(str(d["owner"]), []).append(d)
    for owner, ds in sorted(owners.items()):
        lines += [f"## {owner}", ""]
        for d in ds:
            lines.append(f"- **{d['id']} ({d['kind']}, {d['cost']}).** {private(d['what']).strip()} Fix: "
                         f"{private(d['fix']).strip()}")
            ins = d.get("instruction")
            if isinstance(ins, dict) and ins.get("quote"):
                lines.append(f"  - The instruction it followed, {ins.get('file')}: \"{str(ins['quote']).strip()}\"")
            for e in d.get("evidence") or []:
                if isinstance(e, str) and e in by_id:
                    lines.append(f"  - {public_line(by_id[e])}")
                elif isinstance(e, dict) and e.get("signal") in by_id:
                    lines.append(f"  - {mask_runs(by_id[e['signal']]['where'])}: {private(str(e['say']).strip())}")
                elif isinstance(e, dict):
                    lines.append(f"  - {Path(str(e['file'])).name}: “{private(str(e['quote']))[:240]}”")
        lines.append("")
    out.write_text(private("\n".join(lines)).rstrip() + "\n", encoding="utf-8")
    typer.echo(str(out))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
