# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6"]
# ///
"""Where a run of this plugin made its agent struggle: the signals, the checked defects, and an issue to send.

    retro.py collect RUN [--transcript FILE ...] [--log FILE] --out SIGNALS.json [--md SIGNALS.md]
    retro.py check RETRO.yaml --signals SIGNALS.json
    retro.py issue RETRO.yaml --signals SIGNALS.json --out ISSUE.md

`collect` reads what the run left and, when given, the session's transcript (Claude Code's JSON lines, or the events
of Codex's `exec --json`) and a plain log the agent kept. Each signal has an id (G1, G2, ...), a kind, where it was seen and its evidence:

- failed_command   a command the run recorded with a non-zero exit, with the first lines of its error output
- interrupted      a command the run recorded as started and never finished
- run_issue        an issue the run recorded (other than a command's failure, which is failed_command)
- repeated_check   a stage's check written more than once (check.json, check.2.json ...): a contract it failed
- retried_workspace a workspace or brief built again (defender.2, SEAT.2)
- helper_script    a script inside the run folder, or one the agent wrote during the session: work our scripts
                   left to it
- dismissed        a flag a script raised and the stage dismissed, with the stage's reason: a false alarm
- stage_time       how long each stage took, from its begin to its finish
- tool_error       a tool call that failed in the transcript, with its command and the error's first lines
- busy             a command refused because another held the run ("Run is busy")
- log_line         a line of the agent's own log that names a struggle, a miss, a workaround or a false positive

It judges nothing. The agent reads the signals and writes RETRO.yaml: each defect with its kind, owner (a skill, or
a script under skills/), what happened, the signals and quotes that show it, its cost and the fix; every signal is
cited by a defect or listed in `not_defects` with why. `check` refuses a defect with no evidence, an owner that is
not one of the plugin's skills or scripts, a quote its file does not hold, or a signal accounted for nowhere.
`issue` writes the defects as one issue for the plugin's repository, grouped by owner, with no machine paths.
"""

from __future__ import annotations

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
        self.items.append({"id": f"G{len(self.items) + 1}", "kind": kind, "where": private(where),
                           "evidence": private(evidence), **extra})


def from_run(run: Path, out: Signals) -> dict:
    record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    for skill, entry in sorted((record.get("skills") or {}).items()):
        for c in entry.get("commands") or []:
            argv = " ".join(map(str, c.get("argv") or []))
            if c.get("state") == "interrupted" or (c.get("state") == "running" and c.get("exit_code") is None):
                out.add("interrupted", f"{skill} command {c.get('attempt')}", argv[:200], skill=skill)
            elif c.get("exit_code"):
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
            for p in sorted([*folder.glob("*"), *folder.glob("briefs/*")]):
                m = NUMBERED.match(p.name)
                if m and (p.parent / ((m.group("stem")) + (m.group("ext") or ""))).exists() and not p.name.startswith("check") \
                        and not _only_adds_answers(p, m):
                    out.add("retried_workspace", f"{skill}/{p.relative_to(folder).as_posix()}",
                            f"built again beside {m.group('stem')}{m.group('ext') or ''}", skill=skill)
            findings = folder / "findings.json"
            if findings.is_file():
                try:
                    data = json.loads(findings.read_text(encoding="utf-8"))
                except ValueError:
                    data = {}
                for d in (data.get("dismissed") or []) if isinstance(data, dict) else []:
                    what = d.get("message") or d.get("summary") or d.get("title") or d.get("finding") or d
                    why = d.get("reason") or d.get("why") or d.get("dismissed_because") or ""
                    out.add("dismissed", f"{skill}: {d.get('check') or d.get('source') or d.get('id') or 'flag'}",
                            f"{str(what)[:220]} — dismissed: {str(why)[:220]}", skill=skill)
    for p in sorted(run.rglob("*")):
        if p.is_file() and p.suffix in SCRIPT_SUFFIXES and "inputs" not in p.relative_to(run).parts:
            out.add("helper_script", p.relative_to(run).as_posix(),
                    f"{sum(1 for _ in p.open(encoding='utf-8', errors='replace'))} lines in the run folder")
    plugin = record.get("plugin") or {}
    return {"version": plugin.get("version"), "commit": plugin.get("commit")}


def _blocks(entry: dict) -> list[dict]:
    content = (entry.get("message") or {}).get("content")
    return content if isinstance(content, list) else []


# A script written by a shell redirect (`cat >$T/decide.py <<PY`, `tee x.sh`): Codex agents write files this way.
REDIRECTED_SCRIPT = re.compile(r"(?:>{1,2}|\btee(?:\s+-a)?)\s*[\"']?([^\s\"'<>|;&()]+\.(?:py|sh|ps1|js|ts|[rR]))(?![\w.])")
SHELL_WRAP = re.compile(r"^\S*(?:bash|sh|zsh)\s+-l?c\s+(['\"])(?P<body>.*)\1$", re.DOTALL)


def _unwrapped(command: str) -> str:
    """A Codex command without the shell it was run under (`/usr/bin/bash -lc '...'`)."""
    m = SHELL_WRAP.match(command.strip())
    return (m.group("body") if m else command).strip()


def _wrote_script(path: Path, target: str, how: str, written: set[str], out: Signals) -> None:
    if "/skills/" not in target and target not in written:
        written.add(target)
        out.add("helper_script", f"{path.name}: {how}", f"the agent wrote {Path(target).name}", file=private(target))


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
    for m in REDIRECTED_SCRIPT.finditer(command):
        _wrote_script(path, m.group(1), "shell", state["written"], out)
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
    shown = " ".join(command.split()) if len(lines) <= 1 else "… " + lines[-1]
    return shown[:width]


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
                    _wrote_script(path, str(inp.get("file_path")), str(b.get("name")), written, out)
                if b.get("name") == "Bash":
                    cmd = str(inp.get("command", "")).strip()
                    seen_commands[cmd] = seen_commands.get(cmd, 0) + 1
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
                    out.add("tool_error", f"{path.name}: {call.get('name', 'tool')}",
                            f"{command[:160]} → {first_lines(text)}")
    for command in codex["open"].values():
        out.add("tool_error", f"{path.name}: command", f"{' '.join(command.split())[:160]} → never finished")
    seen_commands = {c: seen_commands.get(c, 0) + codex["seen"].get(c, 0) for c in {*seen_commands, *codex["seen"]}}
    for cmd, n in seen_commands.items():
        if n >= 3 and "until" not in cmd and "sleep" not in cmd:
            out.add("tool_error", f"{path.name}: Bash repeated", f"the same command {n} times: {cmd[:160]}", repeats=n)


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
    return (PLUGIN / owner).is_file() and owner.startswith("skills/")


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
            problems.append(f"{where}: owner '{owner}' is neither one of the plugin's skills nor a script under skills/")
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
            elif isinstance(e, dict) and e.get("quote") and e.get("file"):
                f = (root / str(e["file"])) if not Path(str(e["file"])).is_absolute() else Path(str(e["file"]))
                if not f.is_file():
                    problems.append(f"{where}: {e['file']} does not exist")
                elif str(e["quote"]) not in f.read_text(encoding="utf-8", errors="replace"):
                    problems.append(f"{where}: the quote is not in {e['file']}: {str(e['quote'])[:80]}")
            else:
                problems.append(f"{where}: each evidence entry is a signal id or {{quote, file}}")
        problems += _instruction_problems(d, where)
    for nd in retro.get("not_defects") or []:
        sid = str(nd.get("signal") if isinstance(nd, dict) else nd)
        if sid not in ids:
            problems.append(f"not_defects: {sid} is no signal")
        if not isinstance(nd, dict) or not str(nd.get("why") or "").strip():
            problems.append(f"not_defects: {sid} needs a why")
        cited.add(sid)
    for s in signals:
        if s["id"] not in cited and s["kind"] != "stage_time":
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


@app.command()
def issue(retro: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
          signals: Annotated[Path, typer.Option("--signals", exists=True, dir_okay=False)],
          out: Annotated[Path, typer.Option("--out")],
          root: Annotated[Path, typer.Option("--root")] = Path(".")) -> None:
    """The defects as one issue for the plugin's repository, grouped by owner, with no machine paths."""
    data, items, ran = _load(retro, signals)
    problems = problems_of(data, items, root)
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
                    lines.append(f"  - {by_id[e]['where']}: {by_id[e]['evidence']}")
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
