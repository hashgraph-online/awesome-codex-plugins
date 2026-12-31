#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6", "filelock>=3", "httpx>=0.27"]  # httpx: `words` reads effort.py, whose venue module needs it
# ///
"""Inspectable skill runs: source hashes, per-skill evidence, failures and delivery checks.

Use start once, reuse the returned run directory across companion skills, and add new evidence without
overwriting earlier attempts. exec captures a real command's stdout, stderr and exit status. A successful
command does not establish scientific support. validate checks artifacts, not the truth of a report or
whether an agent really showed a passage in chat. validate --final accepts a consequential edit nobody
acknowledged as shown in chat when the newest rendered dashboard shows it (its before/after record, unchanged,
is among the dashboard's evidence), and lists those edits under shown_in_dashboard: in a run the authors were
not present for, the dashboard handed over to them is where they see each edit.

A connected (remote) manuscript is snapshotted through its local reading copy: start --reading-copy FILE
[--connected-version ID], or the reading copy saved with project.py configure. Without one for the main
manuscript, start refuses (exit 3) and creates no run.

validate --final also checks what a finished stage owes the dashboard and the authors: every finding-producing
stage that completed (or partly completed) has RUN/<skill>/findings.json with a `findings` list (an empty list
is valid); manuscript-dashboard, manuscript-other-models, manuscript-mark-people and the coordinator
manuscript-improve write none. A run with manuscript-improve also has the adjudicated inventory
(manuscript-dashboard/findings*.json), the corrected version (manuscript-improve/revision*/proposed*), the
dashboard and its Word version, unless the dashboard or improve stage was finished partial, blocked or not
run with its reason.

A step done again goes to a numbered name (revision.2/, dashboard.2/, findings.2.json), never over the first;
handover and pack take the newest attempt (the highest number, then the newest file).

The run follows the edits and versions settings it started with. Report only (edits: none): change refuses to
record an edit, version refuses to make one, validate fails when a manuscript changed, and an improvement run owes
no corrected version. Immutable versions (versions: immutable): version makes the new file the run's edits go into
(paper_v2.docx -> paper_v3.docx, paper.md -> paper_v2.md, never over an existing file) and names it in the
project's mapping, so the next run reads it; validate fails when an earlier version changed; handover writes a
dated copy beside any different file already there, the dashboard included, and refuses the --replace options.

handover copies the newest dashboard, its Word version, the changes workbook and the corrected version beside the
manuscript as STEM.dashboard.html, STEM.review.docx, STEM.changes.xlsx and STEM.proposed<suffix>; --report SKILL adds a focused run's report
as STEM.<skill without "manuscript-">.md. The dashboard is replaced every run. Any other copy that already
exists and differs (the authors may have worked in it) is kept as it is, and this run's goes beside it under
a dated name (STEM.review.20261024.docx, then -2, -3); --replace-docx, --replace-proposed or --replace
replace it instead. Every copy written is recorded in the manifest.

When the project's `keep` setting is `results`, pack is the run's last step: it moves everything except the
run index, the skills' READMEs and reports, the newest dashboard and Word file and the newest corrected
version into evidence.zip, verifies the archive and only then removes the loose copies; validate checks each
packed file inside the archive, and unpack restores them before a run continues.

Progress records, all optional (a run without them still validates): a stage's entry gets started_at when it
is created (begin RUN --skill NAME creates it before the stage records anything) and finished_at and counts
(findings, proposals, decisions from its newest findings.json) from finish; start --plan writes the stages the
run means to run; stage RUN --name revise|corrected|recheck|handover records the coordinator's own steps under
skills.manuscript-improve.stages; wait RUN --question TEXT says the run stops for the authors, resume that it
goes on.

Exit codes: 0 done; 1 a check failed (validate, finish, pack) or nothing to hand over; 2 a bad option, an
unreadable project file, or an edit, a new version or a replacement the run's settings rule out;
3 the run is busy or packed, or start has no ready project or no reading copy; exec returns its command's.
"""

from __future__ import annotations

import ast
import glob
import hashlib
import importlib.util
import inspect
import itertools
import json
import posixpath
import re
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from collections import Counter
from fnmatch import fnmatch
from enum import Enum
from functools import wraps
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Callable, ParamSpec, TypeVar
from uuid import uuid4

import typer
from filelock import FileLock, Timeout

sys.path.insert(0, str(Path(__file__).resolve().parent))  # siblings import even under PYTHONSAFEPATH=1 (python -P)
import project as projects  # noqa: E402

app = typer.Typer(add_completion=False, no_args_is_help=True)
TERMINAL = {"completed", "partial", "blocked", "not_run", "reused"}
class Role(str, Enum):
    report = 'report'
    reader = 'reader'
    referee = 'referee'
    seat = 'seat'
    defence = 'defence'
    critic = 'critic'  # the deslop reflection loop's critic, a seat like the others
    adjudication = 'adjudication'
    check = 'check'
    comparison = 'comparison'
    failure = 'failure'
    contradiction = 'contradiction'
    input = 'input'
    brief = 'brief'  # a seat's, reader's or the defender's brief, registered as the workflow says
    other = 'other'


ROLES = {role.value for role in Role}
# Outputs of a simulated reader, referee, quick-pass seat or defender: each records how it ran (project-workflow.md,
# "Independent readers and referees").
PANEL = {'reader', 'referee', 'seat', 'defence', 'critic'}
# A stage's report: stage-report.md (Claude Code refuses a delegated agent's Write of a Markdown file whose
# name starts with "report"), report.md in older runs.
REPORT_NAMES = ('stage-report.md', 'report.md')


class Isolation(str, Enum):
    fresh_agent = 'fresh-agent'  # a new agent whose whole context was its brief
    one_agent = 'one-agent'  # the fallback: one agent read as each seat in turn; not independent


ISOLATION_LABEL = {'fresh-agent': 'fresh agent', 'one-agent': 'one agent in turn, not independent'}


class Step(str, Enum):
    """The coordinator's own stages, which no other skill records: recorded with `stage` under manuscript-improve."""
    revise = 'revise'  # the review stages' proposals applied to the working copy
    corrected = 'corrected'  # the corrected version built and verified (revise.py into revision/)
    recheck = 'recheck'  # the independent re-check of the corrected version
    handover = 'handover'  # the deliverables copied beside the manuscript


class StepStatus(str, Enum):
    running = 'running'
    completed = 'completed'
    partial = 'partial'
    blocked = 'blocked'
    not_run = 'not_run'


SKILLS = Path(__file__).resolve().parents[2]
ARCHIVE = 'evidence.zip'
# What the authors open after a run (fnmatch patterns; * crosses folders). A step done again writes a numbered
# attempt (revision.2/, dashboard.2/, findings.2.json); the newest attempt of each is the one that counts.
DASHBOARD = 'manuscript-dashboard/*manuscript-dashboard*.html'
WORD = 'manuscript-dashboard/*.docx'
WORKBOOK = 'manuscript-dashboard/*changes*.xlsx'  # the changes workbook export_changes.py writes
CORRECTED = 'manuscript-improve/revision*/proposed*'  # proposed.md, or proposed.tex for a LaTeX manuscript
SUPPLEMENT_CORRECTED = 'manuscript-improve/revision*/supplement-proposed*'  # the supplement's, when revise.py built it
INVENTORY = 'manuscript-dashboard/findings*.json'  # the adjudicated inventory collect.py writes
# Commands that may run on a packed run; every other writer needs the files back first.
WHEN_PACKED = {'validate', 'pack', 'unpack', 'handover'}
# The deliverables handed over beside the manuscript as STEM + label + the file's own suffix:
# kind -> (pattern in the run, label, whether a different copy already there is simply replaced).
HANDOVER = {'dashboard': (DASHBOARD, '.dashboard', True),  # regenerated each run; nobody writes in it
            'docx': (WORD, '.review', False),  # the authors may have commented in it
            'changes': (WORKBOOK, '.changes', False),  # the authors may have filtered or annotated it
            'corrected': (CORRECTED, '.proposed', False)}  # the authors may have edited it
# Stages that write no findings.json (stage-findings.md): the dashboard reads them (manuscript-visualize is its
# name in older runs), other-models' seats report into the panel that ran them, mark-people writes a people list,
# and the coordinator's findings are the dashboard's adjudicated inventory, which final validation requires.
NO_FINDINGS = {'manuscript-dashboard', 'manuscript-visualize', 'manuscript-other-models', 'manuscript-mark-people',
               'manuscript-write', 'manuscript-retro',
               'manuscript-improve'}
# A stage finished with one of these, and its reason, is the recorded reason an improvement run lacks a deliverable.
EXCUSED = {'partial', 'blocked', 'not_run'}
# The authors' own version number at the end of a file name: paper_v2, Paper-Rev-04, paper version 3, v7.
VERSION = re.compile(r'(?P<base>(?:.*[\s_.-])?)(?P<tag>v|rev|version)(?P<sep>[\s_.-]?)(?P<number>\d+)', re.IGNORECASE)
P = ParamSpec('P')
T = TypeVar('T')


# How long a write waits for another stage's: review stages run side by side and register files constantly, and a
# lock that gave up at once made every stage agent retry by hand.
LOCK_WAIT = 60


class writer_lock:
    """The run's writer lock, held only while the manifest is read and written. Waits up to LOCK_WAIT seconds for a
    concurrent writer; never loses a manifest update or overwrites an attempt."""

    def __init__(self, run: Path, name: str):
        self.run, self.name = run, name
        self.lock = FileLock(run / '.writer.lock', timeout=LOCK_WAIT)

    def __enter__(self) -> None:
        try:
            self.lock.acquire()
        except Timeout as exc:
            typer.echo(f"Run is busy: {self.run}. Another writer held it for {LOCK_WAIT} s; retry once it finishes. "
                       "No evidence was overwritten.", err=True)
            raise typer.Exit(3) from exc
        if self.name not in WHEN_PACKED and read(self.run).get('packed'):
            self.lock.release()
            typer.echo(f"This run's evidence is packed in {ARCHIVE}; run `runs.py unpack {self.run}` before "
                       "adding to it. Nothing was changed.", err=True)
            raise typer.Exit(3)

    def __exit__(self, *exc: object) -> None:
        self.lock.release()


def serialized(function: Callable[P, T]) -> Callable[P, T]:
    """Run the whole command under the run's writer lock (a manifest write; `exec` takes the lock itself, only
    around its two writes, so a long command never blocks the run)."""
    @wraps(function)
    def call(*args: P.args, **kwargs: P.kwargs) -> T:
        arguments = inspect.signature(function).bind(*args, **kwargs).arguments
        with writer_lock(arguments['run'].resolve(), function.__name__):
            return function(*args, **kwargs)
    return call


def _pid_namespace() -> str | None:
    """This process's PID namespace, where the system shows one: two shells of one agent host can live in different
    namespaces, and a process of one is invisible to the other."""
    try:
        return os.readlink('/proc/self/ns/pid')
    except OSError:
        return None


UNSEEN_GRACE = 12 * 3600  # seconds a command started in another PID namespace is taken as still running


def _alive_here(command: dict) -> bool:
    """Whether a command another `exec` recorded as running is still running on this machine. One started in another
    PID namespace cannot be seen from here, so it counts as running until UNSEEN_GRACE has passed since it started."""
    if command.get('host') != socket.gethostname() or not command.get('pid'):
        return False
    if command.get('pid_namespace') and command.get('pid_namespace') != _pid_namespace():
        try:
            started = datetime.fromisoformat(str(command.get('recorded_at'))).timestamp()
        except ValueError:
            return True
        return time.time() - started < UNSEEN_GRACE
    try:
        os.kill(int(command['pid']), 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError, ValueError, OverflowError):
        return True
    return True


PLUGIN_ROOT = Path(__file__).resolve().parents[3]


def plugin_state() -> dict[str, Any]:
    """Which plugin this run's scripts come from: its version, and in a git checkout its commit and whether files
    differ from it (`dirty`, a hash of the differences). A checkout other sessions commit to can change under a
    running run; finish compares and records it."""
    try:
        version = json.loads((PLUGIN_ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
    except (OSError, ValueError, KeyError):
        version = None
    state: dict[str, Any] = {'version': version, 'path': PLUGIN_ROOT.as_posix()}

    def git(*args: str) -> str | None:
        try:
            done = subprocess.run(['git', '-C', str(PLUGIN_ROOT), *args], capture_output=True, text=True, encoding='utf-8',
                                  errors='replace', timeout=20, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return done.stdout if done.returncode == 0 else None

    if (commit := git('rev-parse', 'HEAD')) is not None:
        changed = (git('status', '--porcelain', '--untracked-files=no', '--', 'skills') or '') + \
            (git('diff', 'HEAD', '--', 'skills') or '')
        state |= {'commit': commit.strip(), 'dirty': hashlib.sha256(changed.encode()).hexdigest()[:12] if changed else None}
    return state


def plugin_moved(data: dict[str, Any]) -> str | None:
    """Why the plugin now differs from the one the run started on; None when it does not, or was not recorded."""
    then, current = data.get('plugin'), plugin_state()
    keys = ('version', 'commit', 'dirty')
    if not then or {k: then.get(k) for k in keys} == {k: current.get(k) for k in keys}:
        return None

    def name(state: dict[str, Any]) -> str:
        label = str(state.get('version'))
        if state.get('commit'):
            label += f" ({state['commit'][:7]}{', with uncommitted changes' if state.get('dirty') else ''})"
        return label

    return (f"The plugin changed while this run was going: it started on {name(then)} and this stage finished on "
            f"{name(current)}, at {current['path']}. Stages before and after may have followed different rules or "
            "scripts; run a whole run from one installed or tagged copy, and change the plugin in another checkout.")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(run: Path) -> dict[str, Any]:
    return json.loads((run / "run.json").read_text(encoding="utf-8"))


def within(run: Path, relative: str) -> Path:
    path = (run / relative).resolve()
    if not path.is_relative_to(run.resolve()) or path == run.resolve():
        raise ValueError("Evidence paths must stay inside the run directory.")
    return path


# Skills that were renamed: older runs keep the former name, and new records may still be added under it.
FORMER_NAMES = {"manuscript-visualize": "manuscript-dashboard"}


DEFAULT_READERS = {'skimmer', 'potential-user', 'informed-outsider'}


def expected_readers(data: dict[str, Any]) -> set[str]:
    """The story panel's seats: the readers saved for the project when the run started, else the default three."""
    project = data.get('context', {}).get('project')
    saved = project.get('readers') if isinstance(project, dict) else None
    return {re.sub(r"[^a-z0-9]+", "-", str(r).split(":")[0].strip().lower()).strip("-") for r in saved} if saved else DEFAULT_READERS


def skill_name(name: str) -> str:
    if name in FORMER_NAMES:
        return name
    if not re.fullmatch(r"manuscript-[a-z-]+", name) or not (SKILLS / name / "SKILL.md").is_file():
        raise ValueError(f"Unknown manuscript skill: {name}")
    return name


LARGE_FILE = 50 * 1024 * 1024  # a forge refuses files of about 100 MB and warns from 50 MB
IGNORE_HEAD = ("# Written by runs.py: files of this run over 50 MB, left out of a commit of the run folder\n"
               "# (a forge refuses them). The record keeps each one's hash; keep the file itself elsewhere.\n")


def ignore_large(run: Path) -> list[str]:
    """RUN/.gitignore listing the run's files over LARGE_FILE, so committing the run folder never fails on one;
    written only when the list changes. Returns the list."""
    large = []
    for folder, _, files in os.walk(run):
        for name in files:
            path = Path(folder) / name
            try:
                if path.stat().st_size > LARGE_FILE:
                    large.append('/' + path.relative_to(run).as_posix())
            except OSError:
                continue
    target = run / '.gitignore'
    text = IGNORE_HEAD + ''.join(f"{p}\n" for p in sorted(large)) if large else ''
    current = target.read_text(encoding='utf-8') if target.is_file() else ''
    if text != current and (large or current.startswith(IGNORE_HEAD)):
        target.write_text(text, encoding='utf-8', newline='')
    return sorted(large)


def save(run: Path, data: dict[str, Any]) -> None:
    ignore_large(run)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=run, delete=False, prefix=".run-") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    Path(handle.name).replace(run / "run.json")
    index = [f"# Manuscript skill run {data['run_id']}", "", f"Started: {data['started_at']}", "",
             "Command exit status and scientific adjudication are separate. Partial and unrun work remains visible.", ""]
    if chosen(data, 'edits') == 'none':
        index.extend(["Report only (edits: none): this run changes no file of the authors.", ""])
    if waiting := data.get('waiting'):
        index.extend([f"**Waiting for the authors** since {waiting['since']}:", "",
                      *(f"- {question}" for question in waiting['questions']), ""])
    if data.get('plan'):
        index.extend([f"Planned stages: {', '.join(data['plan'])}.", ""])
    packed = (data.get('packed') or {}).get('files', {})

    def link(name: str, path: str, text: str | None = None) -> str:
        """A skill README's link to one of its files, or where it is when the run is packed."""
        relative = Path(path).relative_to(name).as_posix()
        return f"{text or relative} (in [{ARCHIVE}](../{ARCHIVE}))" if path in packed else f"[{text or relative}]({relative})"

    for name, seat in data["skills"].items():
        folder = run / name
        folder.mkdir(exist_ok=True)
        lines = [f"# {name}", "", f"Status: **{seat['status']}**. {seat.get('reason', '')}", ""]
        if seat.get('length'):
            lines.extend([f"Length after this stage: {length_line(data, seat['length'])}.", ""])
        if name == 'manuscript-peer-review':
            lines.append(f"Review mode: {seat.get('review_mode', 'full')}.\n")
        for step, record in seat.get('stages', {}).items():
            lines.append(f"- Stage {step}: **{record['status']}**" + (f". {record['reason']}" if record.get('reason') else "")
                         + (f" Length after it: {length_line(data, record['length'])}." if record.get('length') else ""))
        if seat.get('stages'):
            lines.append("")
        for item in seat["artifacts"]:
            lines.append(f"- {item['role']}: {link(name, item['path'])}" + (f" — seat: {item['seat']}" if item.get('seat') else "")
                         + (f" ({ISOLATION_LABEL[item['isolation']]})" if item.get('isolation') in ISOLATION_LABEL else "")
                         + (f", on {item['model']}" if item.get('model') else ""))
        for issue in seat["issues"]:
            lines.extend(["", f"- **{issue['kind']}**: {issue['message']}"])
        for number, command in enumerate(seat['commands'], 1):
            links = ', '.join(link(name, p, Path(p).name) for p in command['outputs'])
            lines.extend(['', f"- Command {command.get('attempt', number)}: {command.get('state', 'finished')}, exit {command['exit_code']}; {links}"])
        for item in seat.get('written_outside') or []:
            lines.extend(["", f"- Written outside the run: `{item['path']}` ({item['why']})."])
        for change in seat["changes"]:
            lines.extend(["", f"- Change: {link(name, change['path'], change['section'])}; "
                          f"shown in chat: {change['shown_in_chat']} (agent attestation)."])
        (folder / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
        counted = seat.get('counts')
        index.append(f"- [{name}]({name}/README.md): **{seat['status']}**; {len(seat['issues'])} recorded issue(s)."
                     + (f" {counted['findings']} finding(s), {counted['proposals']} proposal(s), {counted['decisions']} "
                        "decision(s) for the authors." if counted else "")
                     + (f" Length after it: {length_line(data, seat['length'])}." if seat.get('length') else ""))
    for item in data.get('versions', []):
        index.extend(["", f"New version: {item['new']}, made from {item['previous']}, which is kept as it was."])
    for location in data.get('not_snapshotted', []):
        index.extend(["", f"Not snapshotted: {location}, a connected document with no local reading copy in this run."])
    for item in data.get('handover', []):
        kept = (f"; the different {Path(item['kept']).name} already there was kept as it was" if item.get('kept') else "")
        index.extend(["", f"Handed over beside the manuscript: {item['path']} (from {item['from']}, {item['handed_over_at']}{kept})."])
    if packed:
        index.extend(["", (f"The evidence ({len(packed)} files) is packed in [{ARCHIVE}]({ARCHIVE}), as the project's "
                           "`keep` setting asks; `runs.py unpack` restores it.")])
    index.extend(["", "[Run manifest](run.json) contains effective settings, source hashes and all recorded attempts."])
    (run / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8", newline="")


def chosen(data: dict[str, Any], key: str) -> str | None:
    """The run's effective setting, as start resolved it (None in a run from before the setting existed)."""
    return data.get('context', {}).get('effective', {}).get(key)


def ensure_skill(data: dict[str, Any], name: str, at: str | None = None) -> dict[str, Any]:
    """A stage's entry; one created now starts now (at AT when given), so the progress view can time it."""
    skill_name(name)
    if name not in data["skills"]:
        data["skills"][name] = {"status": "running", "started_at": at or now(), "artifacts": [], "issues": [],
                                "changes": [], "commands": []}
    return data["skills"][name]


def planned(names: list[str]) -> list[str]:
    """The stages a run means to run, in order: skills, and the coordinator's own steps (revise, corrected, ...)."""
    for name in names:
        if name not in {step.value for step in Step}:
            try:
                skill_name(name)
            except ValueError as exc:
                raise typer.BadParameter(f"{exc}; a planned stage is a manuscript skill or one of the coordinator's "
                                         f"steps ({', '.join(step.value for step in Step)}).") from exc
    return list(dict.fromkeys(names))


def artifact(run: Path, data: dict[str, Any], name: str, source: Path, role: str,
             destination: str | None = None, seat: str | None = None, allow_empty: bool = False,
             isolation: str | None = None, model: str | None = None) -> dict[str, Any]:
    if role not in ROLES:
        raise ValueError(f"Unknown evidence role: {role}")
    if role in PANEL and isolation not in ISOLATION_LABEL:
        raise ValueError(f"A {role} output records how it ran: --isolation fresh-agent (a new agent whose only context "
                         "was its brief) or --isolation one-agent (the fallback when the host cannot start agents).")
    if not source.is_file() or (not allow_empty and not source.stat().st_size):
        raise ValueError("Evidence must be a non-empty file.")
    if destination is not None and (problem := destination_problem(destination, source)):
        raise ValueError(problem)
    entry = ensure_skill(data, name)
    target = within(run, f"{name}/{destination or source.name}")
    if (role in PANEL or seat) and STAGE_OWN.fullmatch(target.relative_to((run / name).resolve()).as_posix()) \
            and target != source.resolve():
        raise ValueError(f"{target.name} in the stage's folder is the stage's own file, not a seat's: give the "
                         f"{seat or role}'s copy its own path with --name (seats/{seat or role}/{source.name}).")
    if not target.is_relative_to((run / name).resolve()) or target == (run / name / "README.md").resolve():
        raise ValueError("Use an evidence filename inside its skill folder; its root README.md is the generated status index.")
    if any(item['path'] == (relative := target.relative_to(run.resolve()).as_posix()) for item in entry['artifacts']):
        raise ValueError(f"{relative} is already registered; give this file its own path in the skill's folder with "
                         "--name (figures/figure-3/view.png), or save the next attempt under a new filename.")
    if target != source.resolve():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output, source.open("rb") as original:
            shutil.copyfileobj(original, output)
    item = {"path": target.relative_to(run.resolve()).as_posix(), "role": role, "seat": seat,
            "sha256": digest(target), "recorded_at": now()}
    if model:  # the model that produced it, as manuscript-other-models names it: codex/gpt-6.1-sol
        item["model"] = model
    if role in PANEL:
        item["isolation"] = isolation
        if isolation == 'one-agent':
            entry['issues'].append({'kind': 'not_independent', 'recorded_at': now(), 'message':
                f"{seat or role}: read by one agent in turn, not independent; its agreement with other seats is not corroboration."})
    entry['artifacts'].append(item)
    if os.name != 'nt':  # an agent given up on can wake hours later and write over it; on Windows this would stop a delete
        target.chmod(target.stat().st_mode & ~0o222)
    return item


# The stage's own report and findings at the top of its folder: what stage_findings.py writes and finish reads.
STAGE_OWN = re.compile(r"(?:findings|stage-report)(?:\.\d+)?\.(?:json|md)")


def destination_problem(destination: str, source: Path) -> str | None:
    """Why --name is no file name: it is the registered file's path inside the stage's folder, never a label."""
    last = destination.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
    hint = (f"--name is the file's path inside the stage's folder ({source.name}, seats/skeptic/{source.name}), "
            "not a label; say who wrote it with --seat and what it is with --role")
    if any(ch in destination for ch in ':*?"<>|') or "\n" in destination:
        return f"--name {destination!r} holds a character no file name may: {hint}."
    if source.suffix and not Path(last).suffix:
        return f"--name {destination!r} has no extension ({source.suffix}): {hint}."
    return None


def archived(run: Path, data: dict[str, Any]) -> dict[str, str]:
    """In a packed run, the sha256 of every file in its archive, read back from the archive itself."""
    packed = data.get('packed')
    path = within(run, packed['archive']) if packed else None
    if path is None or not path.is_file():
        return {}
    try:
        with zipfile.ZipFile(path) as archive:
            return {name: hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}
    except (zipfile.BadZipFile, OSError):
        return {}


def stored_body(run: Path, data: dict[str, Any], relative: str) -> bytes | None:
    """A file of the run, from disk or from the evidence archive of a packed run; None when it is in neither."""
    path = run / relative
    if path.is_file():
        return path.read_bytes()
    packed = data.get('packed')
    if packed and relative in packed.get('files', {}):
        try:
            with zipfile.ZipFile(within(run, packed['archive'])) as archive:
                return archive.read(relative)
        except (zipfile.BadZipFile, KeyError, OSError):
            return None
    return None


ATTEMPT = re.compile(r"[.-](\d{1,3})$")  # revision.2, dashboard-3; never a date such as 20261024
EXTENSION = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,4}$")


def attempt(relative: str) -> int:
    """The attempt a run file belongs to: the largest number that ends a folder or file name on its path
    (revision.2/proposed.md, manuscript-dashboard.2.html, findings.2.json); 1 when none does."""
    numbers = [1]
    for part in PurePosixPath(relative).parts:
        while EXTENSION.search(part):
            part = EXTENSION.sub('', part)
        if match := ATTEMPT.search(part):
            numbers.append(int(match.group(1)))
    return max(numbers)


def matching(run: Path, pattern: str, data: dict[str, Any] | None = None) -> list[str]:
    """The run's files matching pattern, oldest attempt first (the attempt number, then the time written); with
    data, the files packed in the evidence archive count too, as older than any file on disk of their attempt."""
    found = {p.relative_to(run).as_posix(): p.stat().st_mtime_ns for p in run.rglob('*') if p.is_file()}
    found = {relative: when for relative, when in found.items() if fnmatch(relative, pattern)}
    for relative in ((data or {}).get('packed') or {}).get('files', {}):
        if fnmatch(relative, pattern):
            found.setdefault(relative, -1)
    return sorted(found, key=lambda relative: (attempt(relative), found[relative], relative))


def latest(run: Path, pattern: str) -> Path | None:
    """The newest attempt on disk matching pattern: a re-render goes to a numbered folder or name."""
    found = matching(run, pattern)
    return run / found[-1] if found else None


def newest_deliverables(run: Path) -> set[str]:
    """The files pack leaves in place for the authors: the newest dashboard, the newest Word file and changes
    workbook, and the corrected version and its track changes from the newest revision attempt."""
    keep = {found[-1] for pattern in (DASHBOARD, WORD, WORKBOOK) if (found := matching(run, pattern))}
    if corrected := matching(run, CORRECTED):
        folder = PurePosixPath(corrected[-1]).parent
        keep |= {corrected[-1], (folder / 'changes.md').as_posix()}
    return keep


FINDINGS_FILE = re.compile(r"findings(?:\.\d{1,3})?\.json$")  # findings.json, findings.2.json; never findings.draft.json


def findings_files(run: Path, data: dict[str, Any], folder: str) -> list[str]:
    """A stage's findings.json attempts directly in its folder, oldest first."""
    return [relative for relative in matching(run, f'{folder}/findings*.json', data)
            if PurePosixPath(relative).parent.as_posix() == folder and FINDINGS_FILE.fullmatch(PurePosixPath(relative).name)]


def newest_findings(run: Path, data: dict[str, Any], name: str) -> dict[str, Any] | str:
    """A stage's newest findings.json, read; or, as a string, why it cannot be counted."""
    attempts = findings_files(run, data, name)
    body = stored_body(run, data, attempts[-1] if attempts else f'{name}/findings.json')
    if body is None:
        return (f"{name}: no findings.json beside its report; write it even when nothing was found (an empty "
                "findings list, with what could not be checked under not_checked)")
    try:
        record = json.loads(body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return f"{name}: findings.json is not valid JSON ({exc})"
    if not isinstance(record, dict) or not isinstance(record.get('findings'), list):
        return f"{name}: findings.json has no findings list (an empty list is valid)"
    return record


STAGE_CHECK = Path(__file__).resolve().parents[2] / 'manuscript-dashboard' / 'scripts' / 'stage_check.py'


def stage_check_module() -> Any:
    """manuscript-dashboard's stage_check.py (stdlib only), loaded once."""
    if 'runs_stage_check' not in sys.modules:
        spec = importlib.util.spec_from_file_location('runs_stage_check', STAGE_CHECK)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules['runs_stage_check'] = module
        spec.loader.exec_module(module)
    return sys.modules['runs_stage_check']


def input_document(data: dict[str, Any], document: str) -> str | None:
    """The file name of the run's input that --document names, by its file name or by its path as the project lists
    it (supplementary/x.md): the name change records keep. None when it names no input."""
    return stage_check_module().input_named(document, [str(source['original']) for source in data['inputs']])


def contract_problems(run: Path, data: dict[str, Any], name: str) -> list[str]:
    """What in a finishing stage's newest findings.json the dashboard could not use, from manuscript-dashboard's
    stage_check.py, so that the stage fixes its own records while it can: collect reads them only when the run is
    assembled. Each line names the file, the record and the field."""
    check = stage_check_module()
    attempts = findings_files(run, data, name)
    doc = newest_findings(run, data, name)
    label = PurePosixPath(attempts[-1]).name if attempts else 'findings.json'
    return [f"{name}/{label}: {problem}" for problem in
            check.problems(doc, name, run / name, check.input_texts(run, data))]


def findings_problem(run: Path, data: dict[str, Any], name: str) -> str | None:
    """Why a finished stage's newest findings.json cannot be counted; None when it holds a findings list."""
    found = newest_findings(run, data, name)
    return found if isinstance(found, str) else None


def findings_counts(run: Path, data: dict[str, Any], name: str) -> dict[str, int] | None:
    """What a stage's newest findings.json holds, as the progress view counts it: its findings, its proposals
    (`changes`) and the findings only the authors can decide (`decision: true`); None without a readable one."""
    found = newest_findings(run, data, name)
    if isinstance(found, str):
        return None
    changes = found.get('changes')
    return {'findings': len(found['findings']), 'proposals': len(changes) if isinstance(changes, list) else 0,
            'decisions': sum(1 for item in found['findings'] if isinstance(item, dict) and item.get('decision') is True)}


def dashboard_shows(run: Path, data: dict[str, Any]) -> set[tuple[str, str]]:
    """The before/after records the newest rendered dashboard shows as diffs, each as (path, sha256): its
    summary.json lists every evidence file it read with the hash it had, paths relative to manuscript-dashboard/."""
    dashboards = matching(run, DASHBOARD, data)
    body = stored_body(run, data, (PurePosixPath(dashboards[-1]).parent / 'summary.json').as_posix()) if dashboards else None
    try:
        listed = json.loads(body.decode('utf-8')).get('evidence_sha256') if body else None
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        listed = None
    if not isinstance(listed, dict):
        return set()
    # an older dashboard rendered on Windows wrote its paths with "\\"
    return {(posixpath.normpath(f"manuscript-dashboard/{path.replace(chr(92), '/')}"), sha) for path, sha in listed.items()}


def shown_in_dashboard(run: Path, data: dict[str, Any]) -> list[str]:
    """The consequential edits nobody acknowledged as shown in chat that the dashboard shows, as it hands them over."""
    shown = dashboard_shows(run, data)
    return [f"{name}: {change['section']} ({change['path']})" for name, entry in data['skills'].items()
            for change in entry['changes'] if not change['shown_in_chat'] and (change['path'], change['sha256']) in shown]


def improvement_problems(run: Path, data: dict[str, Any]) -> list[str]:
    """What an improvement run owes the authors at the end, unless the dashboard or improve stage recorded why not."""
    stages = data['skills']
    if any(stages.get(name, {}).get('status') in EXCUSED for name in ('manuscript-dashboard', 'manuscript-improve')):
        return []  # its finish --reason says what is missing and why
    owed = ((INVENTORY, "the adjudicated inventory", "collect and adjudicate the stages' findings (collect.py)"),
            (CORRECTED, "the corrected version", "build it with revise.py"),
            (DASHBOARD, "the rendered dashboard", "render it with dashboard.py"),
            (WORD, "the Word version of the dashboard", "export it with export_docx.py"))
    if chosen(data, 'edits') == 'none':  # report only: no corrected version is written
        owed = tuple(item for item in owed if item[0] != CORRECTED)
    missing = [f"manuscript-improve: {what} is missing ({pattern}); {how}, or finish manuscript-dashboard or "
               "manuscript-improve as partial or blocked with the reason"
               for pattern, what, how in owed
               if not (findings_files(run, data, 'manuscript-dashboard') if pattern == INVENTORY else matching(run, pattern, data))]
    return missing + ([stale] if (stale := stale_recheck(run, data)) else [])


RECHECK = re.compile(r'manuscript-improve/recheck(?:\.\d{1,3})?\.json')


def stale_recheck(run: Path, data: dict[str, Any]) -> str | None:
    """Why the corrected version handed over was never re-checked: the newest re-check read another build, and the
    coordinator recorded no reason (its recheck stage partial, blocked or not run). None when there is no re-check or
    corrected version on disk, or the re-check read this build."""
    corrected = latest(run, CORRECTED)
    results = [relative for relative in matching(run, 'manuscript-improve/recheck*.json') if RECHECK.fullmatch(relative)]
    if corrected is None or not results:
        return None
    try:
        read_sha = json.loads((run / results[-1]).read_text(encoding='utf-8')).get('proposed_sha256')
    except (OSError, ValueError):
        return f"manuscript-improve: {results[-1]} cannot be read"
    if read_sha == digest(corrected):
        return None
    step = data['skills'].get('manuscript-improve', {}).get('stages', {}).get('recheck', {})
    if step.get('status') in EXCUSED and step.get('reason'):
        return None
    return (f"manuscript-improve: the re-check ({results[-1]}) read another build than the corrected version "
            f"({corrected.relative_to(run).as_posix()}), so the version handed over was never re-checked. Run the "
            "second re-check on it (recheck.py prepare --since the re-check's result --previous the revision folder it "
            "read), or record why not: runs.py stage RUN --name recheck --status partial --reason ...")


def unrendered_reason(data: dict[str, Any]) -> str | None:
    """Why the run has no dashboard to show its edits in: the reason of manuscript-dashboard or manuscript-improve
    finished partial, blocked or not run, else None."""
    for name in ('manuscript-dashboard', 'manuscript-improve'):
        entry = data['skills'].get(name) or {}
        if entry.get('status') in {'partial', 'blocked', 'not_run'} and entry.get('reason'):
            return f"{name} was finished {entry['status']}: {entry['reason']}"
    return None


def problems(run: Path, data: dict[str, Any], final: bool = False, warnings: list[str] | None = None) -> list[str]:
    """What keeps the run from validating. With `warnings`, an edit no chat and no dashboard showed is listed there,
    not as a problem, when the run says why it has no dashboard (unrendered_reason)."""
    errors = []
    unrendered = unrendered_reason(data) if final and warnings is not None else None
    packed = archived(run, data)
    if data.get('packed') and not packed:
        errors.append(f"Missing or unreadable evidence archive: {data['packed']['archive']}")

    def stored(path: Path) -> str | None:
        """The file's sha256, on disk or in the archive; None when it is in neither."""
        return digest(path) if path.is_file() else packed.get(path.relative_to(run.resolve()).as_posix())

    explained = any(s['changes'] or s.get('routine_only_reason') for s in data['skills'].values())
    # An edit the authors were not there to see in chat (agents ran the stages, the authors were away) reaches them
    # in the dashboard, which shows each recorded edit as a diff with its reason; validate lists those edits.
    in_dashboard = dashboard_shows(run, data) if final else set()
    report_only, immutable = chosen(data, 'edits') == 'none', chosen(data, 'versions') == 'immutable'
    for source in data['inputs']:
        path = within(run, source['snapshot'])
        if stored(path) != source['sha256']:
            errors.append(f"Missing or changed source snapshot: {source['snapshot']}")
        original = Path(source['original'])
        if source.get('remote'):  # a connected document: its reading copy may be exported again or removed
            if original.is_file() and digest(original) != source['sha256'] and not explained:
                errors.append(f"The reading copy of {source['remote']} changed without a change record or "
                              f"routine-only explanation: {original}")
            continue
        if not original.is_file():
            errors.append(f"Authoritative source is missing or no longer a file: {original}")
        elif digest(original) != source['sha256']:
            if report_only:
                errors.append(f"Manuscript changed in a report-only run (edits: none), which changes no file: {original}")
            elif immutable:
                errors.append(f"An earlier version changed although versions are immutable: {original}; the run's "
                              "edits belong in the new version that `runs.py version` makes")
            elif not explained:
                errors.append(f"Manuscript changed without a change record or routine-only explanation: {original}")
    inputs = {source['original'] for source in data['inputs']}
    for item in data.get('versions', []):
        previous, new = Path(item['previous']), Path(item['new'])
        if item['previous'] not in inputs and immutable and (not previous.is_file() or digest(previous) != item['sha256']):
            errors.append(f"An earlier version changed although versions are immutable: {previous}")
        if not new.is_file():
            errors.append(f"The new version is missing: {new}")
        elif digest(new) != item['sha256'] and not explained:
            errors.append(f"The new version changed without a change record or routine-only explanation: {new}")
    for name, entry in data['skills'].items():
        if final and entry['status'] not in TERMINAL:
            errors.append(f"{name}: still {entry['status']}")
        for item in entry['artifacts']:
            try:
                path = within(run, item['path'])
            except ValueError as exc:
                errors.append(f"{name}: {exc}")
                continue
            if stored(path) != item['sha256']:
                errors.append(f"Missing or changed evidence: {item['path']}")
        roles = [item['role'] for item in entry['artifacts']]
        # A reused stage's report is the earlier run's, named in its reason: none is saved in this run.
        # The dashboard's rendered page is its report: it writes no other.
        shown = name in ('manuscript-dashboard', 'manuscript-visualize') and any(
            item['path'].endswith('.html') for item in entry['artifacts'])
        if entry['status'] in TERMINAL - {'not_run', 'reused'} and 'report' not in roles and not shown:
            errors.append(f"{name}: no saved report")
        if entry['status'] in {'completed', 'partial'} and name not in NO_FINDINGS:
            if problem := findings_problem(run, data, name):  # the dashboard counts the run from these files
                errors.append(problem)
        if entry['status'] in {'partial', 'blocked', 'not_run', 'reused'} and not entry.get('reason'):
            errors.append(f"{name}: status needs its reason/coverage or reused source")
        if entry['status'] == 'completed':
            for item in entry['artifacts']:
                if item['role'] in PANEL and item.get('isolation') not in ISOLATION_LABEL:
                    errors.append(f"{name}: {item['path']} does not record whether it ran as a fresh agent (--isolation)")
            if name == 'manuscript-story':
                seats = {item['seat'] for item in entry['artifacts'] if item['role'] == 'reader'}
                if not expected_readers(data) <= seats:
                    errors.append(f"{name}: missing independent reader reports ({', '.join(sorted(expected_readers(data) - seats))})")
            if name == 'manuscript-peer-review':
                if entry.get('review_mode', 'full') == 'quick':
                    seats = {item['seat'] for item in entry['artifacts'] if item['role'] == 'seat'}
                    if not {'desk-editor', 'evidence-statistics'} <= seats or not {'defence', 'adjudication'} <= set(roles):
                        errors.append(f"{name}: quick pass needs desk-editor and evidence-statistics findings, defence and adjudication")
                else:
                    seats = {item['seat'] for item in entry['artifacts'] if item['role'] == 'referee' and item['seat']}
                    if len(seats) < 3 or not {'defence', 'adjudication'} <= set(roles):
                        errors.append(f"{name}: needs three referee reports, defence and adjudication")
            if any(command.get('state') == 'running' for command in entry['commands']):
                errors.append(f"{name}: a command has no recorded completion")
        for change in entry['changes']:
            path = within(run, change['path'])
            if stored(path) != change['sha256']:
                errors.append(f"Missing or changed before/after: {change['path']}")
            if final and not change['shown_in_chat'] and (change['path'], change['sha256']) not in in_dashboard:
                message = (f"{name}: consequential change neither acknowledged as shown in chat nor shown in the "
                           f"rendered dashboard: {change['section']}")
                (warnings if unrendered else errors).append(message)
    if final and 'manuscript-improve' in data['skills']:
        errors.extend(improvement_problems(run, data))
    return errors


def reading_copies(ctx: dict[str, Any], given: list[Path], versions: list[str]) -> dict[str, dict[str, Any]]:
    """For each connected manuscript, its local reading copy (given here, in the order of the connected sources,
    else saved with project.py configure) and the connected version when one was given."""
    root = Path(ctx['project_root'])
    remote = [location for location in ctx['project']['manuscripts'] if projects.is_remote(location)]
    if len(given) > len(remote) or len(versions) > len(remote):
        raise typer.BadParameter(f"The project has {len(remote)} connected manuscript(s); give at most one "
                                 "--reading-copy and one --connected-version for each, in the order they are listed.")
    saved = ctx['project'].get('reading_copies', {})
    copies = {}
    for number, url in enumerate(remote):
        path = (given[number].expanduser().resolve() if number < len(given)
                else projects.local_path(root, saved[url]) if url in saved else None)
        if path is not None:
            copies[url] = {'path': path} | ({'connected_version': versions[number]} if number < len(versions) else {})
    return copies


@app.command()
def start(target: str, skill: Annotated[list[str], typer.Option("--skill")], project: Path | None = None,
          reports: str | None = None, edits: str | None = None, versions: str | None = None,
          keep: str | None = None, peer_review: str | None = None,
          reading_copy: Annotated[list[Path] | None, typer.Option(
              '--reading-copy', help="A local export of a connected (URL) manuscript, snapshotted in its place; one "
                                     "per connected manuscript, in the project's order; repeat")] = None,
          connected_version: Annotated[list[str] | None, typer.Option(
              '--connected-version', help="The connected document's version or revision the reading copy was "
                                          "exported from, in the same order; repeat")] = None,
          plan: Annotated[list[str] | None, typer.Option(
              '--plan', help="A stage this run means to run, in order: a skill, or one of the coordinator's steps "
                             "(revise, corrected, recheck, handover); repeat")] = None) -> None:
    """Start a unique run under the saved destination. Print its absolute directory; never overwrite a run.

    A connected (URL) manuscript is snapshotted through its reading copy; without one for the main manuscript,
    start creates no run and exits 3. Each --skill starts with the run; --plan names the stages it means to run,
    so a progress view knows how many there are and which are skipped before it reaches them."""
    overrides = {k: v for k, v in {'reports': reports, 'edits': edits, 'versions': versions, 'keep': keep,
                                    'peer_review': peer_review}.items() if v is not None}
    try:
        ctx = projects.context(target, project, overrides)
    except projects.ProjectError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    if ctx['status'] != 'ready':
        typer.echo(json.dumps(ctx, indent=2, ensure_ascii=False))
        raise typer.Exit(3)
    for name in skill:
        skill_name(name)
    stages = planned(list(plan or []))
    manuscripts = ctx['project']['manuscripts']
    copies = reading_copies(ctx, list(reading_copy or []), list(connected_version or []))
    if absent := [f"{copy['path']} (for {url})" for url, copy in copies.items() if not copy['path'].is_file()]:
        typer.echo(f"Reading copy not found: {'; '.join(absent)}. Export the connected document to that file "
                   "first. No run was created.", err=True)
        raise typer.Exit(3)
    if projects.is_remote(manuscripts[0]) and manuscripts[0] not in copies:
        typer.echo(f"The manuscript is a connected document ({manuscripts[0]}) with no local reading copy, so "
                   "the run would have nothing to read or snapshot. Export it (Markdown or plain text keeps the "
                   "dashboard readable) and start again with --reading-copy FILE, adding --connected-version ID "
                   "when the service shows the version, or save where the export is kept with `project.py "
                   "configure PROJECT --reading-copy FILE`. No run was created.", err=True)
        raise typer.Exit(3)
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8]
    run = Path(ctx['output_dir']) / run_id
    run.mkdir(parents=True)
    data = {'schema_version': 1, 'run_id': run_id, 'started_at': now(), **({'plan': stages} if stages else {}),
            'plugin': plugin_state(), 'context': ctx, 'inputs': [], 'skills': {}}
    for number, location in enumerate(manuscripts, 1):
        extra: dict[str, Any] = {}
        if projects.is_remote(location):
            if location not in copies:  # a connected supplement without a reading copy: said in the run index
                data.setdefault('not_snapshotted', []).append(location)
                continue
            source = copies[location]['path']
            extra = {'remote': location} | {k: v for k, v in copies[location].items() if k == 'connected_version'}
        else:
            source = projects.local_path(Path(ctx['project_root']), location)
        dest = run / 'inputs' / f'{number:02d}-{source.name}'
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, dest)
        data['inputs'].append({'original': source.as_posix(), 'snapshot': dest.relative_to(run).as_posix(),
                               'sha256': digest(dest)} | extra
                              | ({'words': words} if (words := manuscript_words(dest)) is not None else {}))
    for name in skill:
        ensure_skill(data, name, at=data['started_at'])
    save(run, data)
    typer.echo(str(run))


@app.command()
@serialized
def begin(run: Path, skill: Annotated[str, typer.Option('--skill')],
          plan: Annotated[list[str] | None, typer.Option(
              '--plan', help="Replace the stages this run means to run (as start --plan); repeat")] = None) -> None:
    """Record that a stage starts now, before it has anything to record, so its time is known from its start.

    Idempotent: a stage that already has a start keeps it. --plan, from the coordinator, replaces the run's plan
    once it knows which stages the run will take."""
    run = run.resolve()
    data = read(run)
    try:
        entry = ensure_skill(data, skill)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    entry.setdefault('started_at', now())  # an entry from before start times were recorded
    if plan:
        data['plan'] = planned(plan)
    save(run, data)
    typer.echo(str(run / skill))


@app.command()
@serialized
def add(run: Path, skill: Annotated[str, typer.Option('--skill')],
        file: Annotated[Path, typer.Option('--file')], role: Role = Role.other,
        name: Annotated[str | None, typer.Option(help="The file's path inside the stage's folder (readers/skimmer.md), "
                                                      "with its extension; never a label")] = None,
        seat: str | None = None, isolation: Isolation | None = None,
        model: Annotated[str | None, typer.Option(help="The model that produced it, e.g. codex/gpt-6.1-sol")] = None) -> None:
    """Retain an actual output with its role. --seat identifies a reader or referee, --isolation says whether it
    ran as a fresh agent and --model which model read it; files cannot be overwritten."""
    run = run.resolve()
    data = read(run)
    if role.value in PANEL and isolation is None:
        raise typer.BadParameter(f"A {role.value} output records how it ran: --isolation fresh-agent (a new agent whose only "
                                 "context was its brief) or --isolation one-agent (the fallback when the host cannot start agents).")
    try:
        item = artifact(run, data, skill, file, role.value, name, seat, isolation=isolation.value if isolation else None,
                        model=model.strip() if model and model.strip() else None)
    except ValueError as exc:  # refused: nothing registered or copied
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    save(run, data)
    warn_changed(run, data, skill)
    typer.echo(str(run / item['path']))


SKILLS_ROOT = Path(__file__).resolve().parents[2]


def changed_since_registered(run: Path, data: dict, skill: str) -> list[str]:
    """The stage's registered files whose text on disk no longer has the hash the record holds: a file appended to
    or rewritten after `add` (finish-notes.md written on after it was registered), which `validate --final` would
    otherwise find only at the end of the run."""
    out = []
    for item in (data.get('skills', {}).get(skill) or {}).get('artifacts', []):
        path = run / item['path']
        if path.is_file() and item.get('sha256') and digest(path) != item['sha256']:
            out.append(item['path'])
    return out


def warn_changed(run: Path, data: dict, skill: str) -> None:
    for path in changed_since_registered(run, data, skill):
        stem, dot, ext = Path(path).name.rpartition('.')
        typer.echo(f"Warning: {path} changed after it was registered, and the run records the earlier text. Put the "
                   f"registered text back (git, or the copy you wrote from) and save what was added as the next "
                   f"attempt ({stem}.2{dot}{ext}), registered with runs.py add. When another agent of this run is still "
                   "alive, stop it: it may be what wrote here.", err=True)


def missing_script(argv: list[str], working: Path) -> str | None:
    """Why a `uv run --script PATH` command must not start, or None.

    uv reads a --script PATH that does not exist as a plain file run, looks for a project from that path upwards,
    finds the plugin's own pyproject.toml and tries to create or change the plugin's .venv; in a plugin installed
    read-only (Codex) that fails with "failed to remove directory .../.venv/lib", which says nothing of the wrong
    path. The usual cause is a sibling skill's path (`../manuscript-X/scripts/y.py`, relative to a skill's folder)
    joined to that skill's scripts/ folder instead."""
    for index, word in enumerate(argv):
        if Path(word).name not in ('uv', 'uv.exe') or argv[index + 1:index + 2] != ['run']:
            continue
        rest = argv[index + 2:]
        if '--script' not in rest or rest.index('--script') + 1 >= len(rest):
            return None
        written = rest[rest.index('--script') + 1]
        path = Path(os.path.expanduser(written))
        if (path if path.is_absolute() else working / path).is_file():
            return None
        parts = Path(written.replace('\\', '/')).parts
        guess = None
        if 'scripts' in parts:
            at = len(parts) - 1 - parts[::-1].index('scripts')
            if at >= 1 and (SKILLS_ROOT / parts[at - 1] / 'scripts' / Path(*parts[at + 1:])).is_file():
                guess = SKILLS_ROOT / parts[at - 1] / 'scripts' / Path(*parts[at + 1:])
        hint = (f" Did you mean {guess.as_posix()}?" if guess else '')
        return (f"No script at {written} (from {working.as_posix()}). A path such as ../manuscript-X/scripts/y.py is "
                f"relative to a skill's own folder, not to its scripts/ folder.{hint} Nothing was run: uv would read a "
                "missing script as a project run and try to change the plugin folder's .venv.")
    return None


@app.command('exec', context_settings={'allow_extra_args': True, 'ignore_unknown_options': True})
def execute(ctx: typer.Context, run: Path, skill: Annotated[str, typer.Option('--skill')], cwd: Path | None = None,
            tail: Annotated[int, typer.Option('--tail', help="Lines of the command's output and errors to print "
                                                             "after it (0: none)")] = 20,
            listed: Annotated[list[int] | None, typer.Option(
                '--listed', help="An exit code that means the command listed what it found, not that it failed "
                "(repeatable); the plugin's own checks are known without it")] = None) -> None:
    """Capture a real command: exec RUN --skill NAME -- PROGRAM ARGS. Preserve failures and return its exit code.

    The last --tail lines of what the command printed, and of its errors, are printed after it with the files that
    hold them whole, so its result is read without opening the saved output.

    The command runs where exec was called, so relative paths mean what they mean to the caller; --cwd
    runs it elsewhere. The directory is recorded with the attempt. The run's lock is held only while the attempt is
    numbered and while its result is recorded, never while the command runs, so a slow command (an online scan)
    never blocks the run's other commands."""
    if not ctx.args:
        raise typer.BadParameter('Supply a command after --.')
    run = run.resolve()
    working = (cwd or Path.cwd()).resolve()
    missing = missing_script(ctx.args, working)
    if missing:
        raise typer.BadParameter(missing)
    with writer_lock(run, 'execute'):
        data = read(run)
        entry = ensure_skill(data, skill)
        folder = run / skill / 'commands'
        folder.mkdir(parents=True, exist_ok=True)
        known = {item['path'] for item in entry['artifacts']}
        running = set()
        for command in entry['commands']:
            if command.get('state') != 'running':
                continue
            if _alive_here(command):
                running.update(command.get('outputs') or [])
                continue
            command['state'] = 'interrupted'
            entry['issues'].append({'kind': 'interrupted_attempt', 'message': f"Prior command attempt {command['attempt']} has no completion record; its original exit status is unknown.", 'recorded_at': now()})
        previous = sorted(folder.glob('*.txt'))
        for output in previous:
            relative = output.relative_to(run).as_posix()
            if relative not in known and relative not in running:
                artifact(run, data, skill, output, 'check', f'commands/{output.name}', allow_empty=True)
                entry['issues'].append({'kind': 'interrupted_attempt', 'message': f"Recovered an unregistered command log: {relative}; original exit status is unknown.", 'recorded_at': now()})
        numbers = [int(p.name.split('.')[0]) for p in previous if p.name.split('.')[0].isdigit()]
        number = max([len(entry['commands']), *numbers]) + 1
        stdout_path, stderr_path = (folder / f'{number:04d}.{label}.txt' for label in ('stdout', 'stderr'))
        stdout_path.touch(exist_ok=False)
        stderr_path.touch(exist_ok=False)
        entry['commands'].append({'attempt': number, 'argv': ctx.args, 'cwd': working.as_posix(), 'state': 'running',
                                  'exit_code': None, 'pid': os.getpid(), 'host': socket.gethostname(), 'pid_namespace': _pid_namespace(),
                                  'outputs': [p.relative_to(run).as_posix() for p in (stdout_path, stderr_path)],
                                  'recorded_at': now()})
        save(run, data)
    with stdout_path.open('ab') as stdout, stderr_path.open('ab') as stderr:
        try:
            result = subprocess.run(ctx.args, cwd=working, stdout=stdout, stderr=stderr, check=False)
            code = result.returncode
        except OSError as exc:
            stderr.write(str(exc).encode('utf-8'))
            code = 127
    with writer_lock(run, 'execute'):
        data = read(run)
        entry = ensure_skill(data, skill)
        command = next(c for c in entry['commands'] if c.get('attempt') == number)
        for output in (stdout_path, stderr_path):
            artifact(run, data, skill, output, 'check', f'commands/{output.name}', allow_empty=True)
        command.update(state='finished', exit_code=code, finished_at=now())
        if code and code in listing_codes(ctx.args, listed):
            command['listed'] = True  # it listed what it found: read the output; it did not fail
        elif code:
            entry['issues'].append({'kind': 'command_failure', 'message': f"Command attempt {number} exited {code}; inspect its saved stdout/stderr.", 'recorded_at': now()})
        save(run, data)
    for label, path in (('output', stdout_path), ('errors', stderr_path)):
        lines = path.read_text(encoding='utf-8', errors='replace').splitlines() if tail > 0 else []
        if lines:
            shown = lines[-tail:]
            head = f"last {len(shown)} of {len(lines)} lines" if len(lines) > len(shown) else f"{len(lines)} lines"
            typer.echo(f"--- {label} ({head}; whole: {path}) ---")
            typer.echo('\n'.join(shown))
    typer.echo(f"Exit {code}; outputs: {run / skill / 'commands'}")
    raise typer.Exit(code if 0 <= code <= 255 else 1)


# The plugin's checks whose exit code says they listed what they found (candidates, findings, differences), not that
# they failed: counted as failures by nothing.
LISTING_EXIT = {'number_check.py': {1}, 'check_availability.py': {1}, 'support.py': {1}, 'guard.py': {1},
                'reader_metrics.py': {1}, 'comprehension.py': {1}, 'recheck.py': {3}}


def listing_codes(argv: list[str], given: list[int] | None) -> set[int]:
    """The exit codes that mean this command listed what it found: --listed, and the plugin check it runs."""
    codes = set(given or [])
    for token in argv:
        codes |= LISTING_EXIT.get(Path(str(token)).name, set())
    return codes


@app.command()
@serialized
def isolation(run: Path, skill: Annotated[str, typer.Option('--skill')], path: Annotated[str, typer.Option('--path')],
              isolation: Annotated[Isolation, typer.Option('--isolation')],
              basis: Annotated[str, typer.Option('--basis', help='What shows how it ran: a manifest note, the briefs')]) -> None:
    """Record how a reader, referee, seat or defence output already in the run was produced, for a run registered
    before outputs had to say it. Only a missing record is filled, with its basis and date; one already recorded
    is never changed."""
    data = read(run)
    entry = ensure_skill(data, skill)
    item = next((a for a in entry['artifacts'] if a['path'] == path), None)
    if item is None or item['role'] not in PANEL:
        raise typer.BadParameter(f"{path} is not a reader, referee, seat or defence output of {skill} in this run.")
    if item.get('isolation') in ISOLATION_LABEL:
        raise typer.BadParameter(f"{path} already records how it ran ({ISOLATION_LABEL[item['isolation']]}).")
    item['isolation'] = isolation.value
    item['isolation_recorded'] = {'recorded_at': now(), 'basis': basis}
    entry['issues'].append({'kind': 'isolation_recorded_later', 'recorded_at': now(),
                            'message': f"{path}: recorded later as {ISOLATION_LABEL[isolation.value]}. Basis: {basis}"})
    if isolation == Isolation.one_agent:
        entry['issues'].append({'kind': 'not_independent', 'recorded_at': now(), 'message':
            f"{item.get('seat') or item['role']}: read by one agent in turn, not independent; its agreement with other seats is not corroboration."})
    save(run, data)


@app.command()
@serialized
def issue(run: Path, skill: Annotated[str, typer.Option('--skill')],
          kind: Annotated[str, typer.Option('--kind')], message: Annotated[str, typer.Option('--message')]) -> None:
    """Record a contradiction, blocked source, failed check or later resolution without erasing earlier evidence."""
    data = read(run)
    ensure_skill(data, skill)['issues'].append({'kind': kind, 'message': message, 'recorded_at': now()})
    save(run, data)


@app.command()
@serialized
def wrote(run: Path, skill: Annotated[str, typer.Option('--skill')],
          file: Annotated[Path, typer.Option('--file', exists=True, dir_okay=False,
                                             help="The file the stage wrote outside the run folder")],
          why: Annotated[str, typer.Option('--why', help="What it holds and why it lives there")]) -> None:
    """Record a file a stage wrote outside the run folder (the user's venue catalogue, a project setting, a file
    beside the manuscript): its path, its digest as written and why, so the run says what it changed elsewhere and
    a later run can find where a reading went. Recorded again, the same file gets a new entry with its new digest."""
    run = run.resolve()
    data = read(run)
    path = file.resolve()
    try:
        path.relative_to(run)
    except ValueError:
        pass
    else:
        raise typer.BadParameter(f"{file} is inside the run folder; register it with `runs.py add`.")
    if not why.strip():
        raise typer.BadParameter("Say what the file holds and why it lives outside the run (--why).")
    entry = ensure_skill(data, skill)
    entry.setdefault('written_outside', []).append({'path': path.as_posix(), 'sha256': digest(path),
                                                    'why': ' '.join(why.split()), 'recorded_at': now()})
    save(run, data)
    typer.echo(path.as_posix())


@app.command()
@serialized
def change(run: Path, skill: Annotated[str, typer.Option('--skill')],
           section: Annotated[str, typer.Option('--section')], reason: Annotated[str, typer.Option('--reason')], before: Path | None = None,
           after: Path | None = None, shown_in_chat: bool = False,
           comment: Annotated[str, typer.Option(help="A question for the authors about this edit; never put it in the text")] = "",
           document: Annotated[str | None, typer.Option(
               help="The file the edit changes when it is not the manuscript: a supplement's file name, or its "
                    "path as the project lists it")] = None,
           finding: Annotated[list[str] | None, typer.Option('--finding', help="The id of a finding this edit "
                                                                               "answers (repeatable)")] = None) -> None:
    """Save exact consequential before/after text. Omit before for an addition, after for a deletion. An edit to
    another input than the manuscript (a supplement) names it with --document, so the dashboard replays it on that
    file and the corrected version, built from the manuscript, leaves it alone. --finding names the findings it
    answers, which the dashboard links to it."""
    if before is None and after is None:
        raise typer.BadParameter('Supply before, after, or both.')
    data = read(run)
    names = [Path(source['original']).name for source in data['inputs']]
    if document is not None and (document := input_document(data, document)) is None:
        raise typer.BadParameter(f"--document names one of the run's inputs, by its file name or its path in the "
                                 f"project: {', '.join(names) or 'none'}.")
    if chosen(data, 'edits') == 'none':
        typer.echo(REPORT_ONLY_EDIT, err=True)
        raise typer.Exit(2)
    path = record_change(run, data, skill, section, reason, before.read_text(encoding='utf-8') if before else None,
                         after.read_text(encoding='utf-8') if after else None, comment, document, shown_in_chat,
                         finding_ids=finding_list(finding or []))
    save(run, data)
    typer.echo(str(path))


def finding_list(ids: Any) -> list[str]:
    """Finding ids as an edit names them: a list of ids such as IC-3 (a single string is one id)."""
    ids = [ids] if isinstance(ids, str) else ids
    if not isinstance(ids, list) or not all(isinstance(i, str) and FINDING_ID.fullmatch(i.strip()) for i in ids):
        raise typer.BadParameter(f"finding ids are a list of ids such as IC-3 or PR-SK-2, not {ids!r}.")
    return list(dict.fromkeys(i.strip() for i in ids))


FINDING_ID = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Za-z0-9.]+)+")


REPORT_ONLY_EDIT = ("This run is report only (edits: none): it changes no file, so there is no edit to record. Put "
                    "the fix in the finding instead: the passage, what is wrong and the kind of change.")


def record_change(run: Path, data: dict[str, Any], skill: str, section: str, reason: str, before: str | None,
                  after: str | None, comment: str = '', document: str | None = None, shown_in_chat: bool = False,
                  exact: bool = False, finding_ids: list[str] | None = None) -> Path:
    """Write one change record (before and after as clean text; None for an addition's before or a deletion's after)
    and list it in DATA; the caller saves. EXACT: before and after are the edit's own strings (runs.py apply), so a
    reader keeps their leading and trailing line breaks (a paragraph break the edit put in) instead of trimming the
    line breaks a text file ends with."""
    names = [Path(source['original']).name for source in data['inputs']]
    entry = ensure_skill(data, skill)
    relative = f"{skill}/changes/{len(entry['changes']) + 1:04d}.md"
    path = within(run, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = f"# {section}\n\nReason: {reason}\n\n" + (f"Comment: {' '.join(comment.split())}\n\n" if comment.strip() else "") + "## Before\n\n"
    text += before if before is not None else '(No previous block.)\n'
    text += '\n\n## After\n\n'
    text += after if after is not None else '(Block removed.)\n'
    with path.open('x', encoding='utf-8', newline='') as output:  # "\n" as written, also on Windows
        output.write(text)
    entry['changes'].append({'section': section, 'path': relative, 'sha256': digest(path), 'shown_in_chat': shown_in_chat,
                             'recorded_at': now(),
                             **({'document': document} if document and document != (names or [''])[0] else {}),
                             **({'exact': True} if exact else {}),
                             **({'finding_ids': finding_ids} if finding_ids else {})})
    return path


REV_MARKS = Path(__file__).resolve().parents[2] / 'manuscript-revision-marks' / 'scripts' / 'rev_marks.py'


def rev_marks() -> Any:
    """manuscript-revision-marks' rev_marks.py (stdlib only): its apply_edits places and marks each edit."""
    if 'runs_rev_marks' not in sys.modules:
        spec = importlib.util.spec_from_file_location('runs_rev_marks', REV_MARKS)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules['runs_rev_marks'] = module  # dataclasses resolve their module through sys.modules
        spec.loader.exec_module(module)
    return sys.modules['runs_rev_marks']


REFERENCES_HEADING = re.compile(r'^\s*#{1,6}\s.*\b(?:references|bibliography|literature cited|works cited)\b',
                                re.IGNORECASE)
WORD_TOKEN = re.compile(r"\w[\w'’-]*")


WORDS_RULE = "words from the title to the references, headings and tables included, revision marks left out"


def manuscript_words(path: Path) -> int | None:
    """The length of a manuscript's running text as editing changes it: the words of its clean text (without
    revision marks) from the start to the first references heading, title, headings and tables included, as
    scan.py counts a body. Approximate, and the same rule at every count, so the changes compare."""
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    if '@rev' in text:
        marks = rev_marks()
        try:
            text = marks.strip_marks(text, marks.syntax_for(path))
        except marks.MarkErrors:
            pass  # lint reports them; the words are counted with the marks' own few
    lines = text.splitlines()
    end = next((n for n, line in enumerate(lines) if REFERENCES_HEADING.match(line)), len(lines))
    return len(WORD_TOKEN.findall("\n".join(lines[:end])))


def working_file(data: dict[str, Any], source: dict[str, Any]) -> Path:
    """The file a run's edits go into for an input: the new version with versions: immutable, else the input."""
    original = Path(source['original'])
    made = next((item['new'] for item in data.get('versions', []) if item['previous'] == original.resolve().as_posix()),
                None)
    return Path(made) if made else original


def lengths_now(data: dict[str, Any]) -> dict[str, int]:
    """Each local input's length now, by file name, as `manuscript_words` counts it."""
    out = {}
    for source in data['inputs']:
        if not source.get('remote') and (words := manuscript_words(working_file(data, source))) is not None:
            out[Path(source['original']).name] = words
    return out


def length_line(data: dict[str, Any], lengths: dict[str, int]) -> str:
    """The lengths after a stage, each with its change since the run began."""
    start = {Path(s['original']).name: s.get('words') for s in data['inputs']}
    parts = []
    for name, words in lengths.items():
        began = start.get(name)
        delta = f" ({words - began:+,} since the run began)" if isinstance(began, int) else ""
        parts.append(f"{name} {words:,} words{delta}")
    # Every tool counts by its own rule; this one names its rule so a reader does not compare it with wc's.
    return "; ".join(parts) + (" (" + WORDS_RULE + ")" if parts else "")


@app.command('apply')
@serialized
def apply_edits(run: Path, skill: Annotated[str, typer.Option('--skill')],
                edits: Annotated[Path, typer.Option(exists=True, dir_okay=False, help=(
                    "EDITS.json: a list of {before, after, reason, section?, comment?, segment?, finding_ids?}, clean "
                    "text, in the order to apply them; `lines` (\"12\" or \"12-14\", in the file with its marks left "
                    "out) may stand in for before"))],
                by: Annotated[str, typer.Option(help="Who wrote this pass, as the marks sign it: the agent's name "
                                                     "(claude), NAME or NAME:YYYY-MM-DD")],
                document: Annotated[str | None, typer.Option(
                    help="The input the edits change when it is not the manuscript: a supplement's file name, or its "
                         "path as the project lists it")] = None,
                dry_run: Annotated[bool, typer.Option('--dry-run', help="Place every edit and report all that would "
                                                      "be refused, writing and recording nothing")] = False) -> None:
    """Apply a stage's edits to the working copy and record each with its change record, in one step, all or none.
    With --dry-run, each edit is placed on its own and then the list as a whole, and every refusal is reported at
    once, so a long list is corrected in one pass instead of one refusal at a time.

    Each edit is a clean before-text, found once in the clean text however the revision marks sit around it (else
    once word for word across its line breaks, reported under `across_line_breaks`), and its
    after-text (empty to delete it; an addition is the passage it follows, before and after). In a manuscript with
    revision marks each edit is marked as manuscript-revision-marks says: the segment holding it gets one round for
    the pass, and an edit no segment holds opens one (the edit's `segment` id, or the section's copy-edit segment,
    N…). Every edit is then replayed on the clean text, as collect.py will replay the records, and must give the
    clean text of the file written. A refused edit leaves the file and the run as they were and says why."""
    data = read(run)
    if chosen(data, 'edits') == 'none':
        typer.echo(REPORT_ONLY_EDIT, err=True)
        raise typer.Exit(2)
    names = [Path(source['original']).name for source in data['inputs']]
    document = input_document(data, document) or document if document else None
    source = next((s for s in data['inputs'] if Path(s['original']).name == document), None) if document \
        else (data['inputs'][0] if data['inputs'] else None)
    if source is None or source.get('remote'):
        raise typer.BadParameter(f"--document names one of the run's local inputs, by its file name or its path in "
                                 f"the project: {', '.join(names) or 'none'}."
                                 if document else "The run has no local manuscript to edit.")
    target = Path(source['original'])
    if chosen(data, 'versions') == 'immutable':
        made = next((item['new'] for item in data.get('versions', []) if item['previous'] == target.resolve().as_posix()), None)
        if made is None:
            typer.echo(f"Versions are immutable: make the new version first (runs.py version {run} --file {target}).",
                       err=True)
            raise typer.Exit(2)
        target = Path(made)
    try:
        items = json.loads(edits.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise typer.BadParameter(f"{edits.name} is not valid JSON ({exc})") from exc
    if isinstance(items, list):
        try:
            items = by_lines(items, rev_marks().strip_marks(target.read_text(encoding='utf-8'),
                                                            rev_marks().syntax_for(target)))
        except ValueError as exc:
            raise typer.BadParameter(f"{edits.name}: {exc}") from exc
    if not isinstance(items, list) or not items or not all(
            isinstance(i, dict) and isinstance(i.get('before'), str) and i['before'] and isinstance(i.get('after'), str)
            and isinstance(i.get('reason'), str) and i['reason'].strip() for i in items):
        raise typer.BadParameter(f"{edits.name} holds a list of edits, each with a non-empty before, an after (empty "
                                 "deletes) and a reason.")
    linked = [finding_list(i.get('finding_ids') or []) for i in items]  # refused before anything is written
    marks = rev_marks()
    try:
        entry = marks.parse_entry(by, datetime.now().astimezone().date())
    except ValueError as exc:
        raise typer.BadParameter(f"--by: {exc}") from exc
    if dry_run:
        text, syntax = target.read_text(encoding='utf-8'), marks.syntax_for(target)
        refused = []
        for n, i in enumerate(items, 1):
            try:
                marks.apply_edits(text, [marks.Edit(i['before'], i['after'], i.get('segment'))], entry, syntax)
            except (marks.EditRefused, marks.MarkErrors) as exc:
                refused.append({'edit': n, 'before': i['before'][:80], 'why': str(exc)})
        whole = 'applies'
        if not refused:
            try:
                marks.apply_edits(text, [marks.Edit(i['before'], i['after'], i.get('segment')) for i in items], entry,
                                  syntax)
            except (marks.EditRefused, marks.MarkErrors) as exc:
                whole = str(exc)  # each edit places alone, but they collide: an overlap or one edit undoing another
        typer.echo(json.dumps({'file': target.as_posix(), 'edits': len(items), 'refused': refused,
                               'whole_list': whole if not refused else 'not tried: correct the refused edits first',
                               'note': 'nothing was applied or recorded'}, indent=2, ensure_ascii=False))
        raise typer.Exit(1 if refused or whole != 'applies' else 0)
    try:
        done = marks.apply_edits(target.read_text(encoding='utf-8'),
                                 [marks.Edit(i['before'], i['after'], i.get('segment')) for i in items], entry,
                                 marks.syntax_for(target))
    except (marks.EditRefused, marks.MarkErrors) as exc:
        said = '; '.join(f"line {i.line}: {i.message}" for i in getattr(exc, 'issues', ()))
        typer.echo(f"Nothing was applied or recorded. {exc}{f' ({said})' if said else ''}", err=True)
        raise typer.Exit(1) from exc
    target.write_bytes(done.text.encode('utf-8'))  # in place: the authors' file keeps its permissions
    records = [record_change(run, data, skill, item.get('section') or done.sections[n] or 'Whole manuscript',
                             item['reason'], done.edits[n].before, done.edits[n].after or None,
                             item.get('comment') or '', document, exact=True, finding_ids=linked[n])
               for n, item in enumerate(items)]
    save(run, data)
    spread = [f"edit {n + 1}: found across line breaks as {done.edits[n].before[:80]!r}" for n in done.spread]
    typer.echo(json.dumps({'file': target.as_posix(), 'applied': len(items), 'across_line_breaks': spread,
                           'segments_bumped': list(done.bumped),
                           'segments_opened': list(done.opened), 'segments_removed': list(done.removed), 'records': [r.as_posix() for r in records]}, indent=2))


LINES = re.compile(r"^\s*(\d+)\s*(?:[-–]\s*(\d+))?\s*$")


def by_lines(items: list, clean: str) -> list:
    """Edits that name their passage by line (`lines`: "12" or "12-14", counted from 1 in the file with its revision
    marks left out) in place of a before-text get those lines' text as their before; an edit that gives both is
    refused, as is a line the file does not have."""
    lines = clean.split('\n')
    out = []
    for n, item in enumerate(items, 1):
        if not isinstance(item, dict) or item.get('lines') in (None, ''):
            out.append(item)
            continue
        if item.get('before'):
            raise ValueError(f"edit {n} gives both lines and a before-text; give one")
        m = LINES.match(str(item['lines']))
        first, last = (int(m[1]), int(m[2] or m[1])) if m else (0, 0)
        if not m or first < 1 or last < first or last > len(lines):
            raise ValueError(f"edit {n}: lines {item['lines']!r} is not a line or range of lines 1 to {len(lines)}")
        out.append({k: v for k, v in item.items() if k != 'lines'} | {'before': '\n'.join(lines[first - 1:last])})
    return out


BLOCK_START = re.compile(r"^\s*(?:#|\||[-*+] |\d+[.)] |```)")


def _joined_addition(anchor: str, addition: str) -> str:
    """An addition as `apply` takes it, the passage it follows before and after: a sentence joins its anchor's
    paragraph, a block (a heading, a table, a list, several paragraphs) starts a paragraph of its own."""
    addition = addition.strip()
    block = "\n" in addition or BLOCK_START.match(addition)
    return anchor + ("\n\n" if block else " ") + addition


def _occurrences(text: str, passage: str) -> int:
    """How often a before-text stands in the clean text: word for word, else across line breaks as apply finds it."""
    found = text.count(passage)
    if found:
        return found
    words = passage.split()
    return len(re.findall(r"\s+".join(map(re.escape, words)), text)) if words else 0


NUMBERING = Path(__file__).resolve().parents[2] / 'manuscript-figures' / 'scripts' / 'numbering.py'


def numbering() -> Any:
    """manuscript-figures' numbering.py (stdlib only): the renumbering plan."""
    if 'runs_numbering' not in sys.modules:
        spec = importlib.util.spec_from_file_location('runs_numbering', NUMBERING)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules['runs_numbering'] = module
        spec.loader.exec_module(module)
    return sys.modules['runs_numbering']


@app.command()
@serialized
def renumber(run: Path, skill: Annotated[str, typer.Option('--skill')],
             kind: Annotated[str, typer.Option('--kind', help="table, figure, equation or section")],
             by: Annotated[str, typer.Option(help="Who wrote this pass, as the marks sign it (claude, NAME)")],
             order: Annotated[str | None, typer.Option(help="mention: by first mention (tables' and figures' "
                                                           "default); position: as they stand (sections', equations')")] = None,
             mapping: Annotated[str | None, typer.Option('--map', help="OLD=NEW pairs instead of an order: 3=2,2=3,S4=S1")] = None,
             document: Annotated[str | None, typer.Option(help="The input to renumber when it is not the manuscript")] = None,
             finding: Annotated[list[str] | None, typer.Option('--finding', help="The finding this answers (repeat)")] = None,
             dry_run: Annotated[bool, typer.Option('--dry-run', help="Print the plan and place its edits, writing "
                                                   "and recording nothing")] = False) -> None:
    """Renumber the manuscript's tables, figures, equations or sections in one operation: the mapping per series
    (main, S, Extended Data), every caption, heading and mention rewritten, and each changed paragraph recorded as an
    edit with the same reason. Run it once, in the revise step, after every other proposal is applied, so no later
    edit brings an old number back. Mentions of another work's item stay as they are (`cited_work`); a mention it
    cannot decide (a number nothing captions, a range that would no longer be one) is left and listed (`undecided`).
    The plan is kept as RUN/SKILL/renumber-KIND.json."""
    data = read(run)
    names = [Path(source['original']).name for source in data['inputs']]
    named = input_document(data, document) or document if document else None
    source = next((s for s in data['inputs'] if Path(s['original']).name == named), None) if named \
        else (data['inputs'][0] if data['inputs'] else None)
    if source is None or source.get('remote'):
        raise typer.BadParameter(f"--document names one of the run's local inputs: {', '.join(names) or 'none'}."
                                 if document else "The run has no local manuscript to renumber.")
    target = working_file(data, source)
    marks, engine = rev_marks(), numbering()
    text = target.read_text(encoding='utf-8')
    if '@rev' in text:
        text = marks.strip_marks(text, marks.syntax_for(target))
    try:
        planned = engine.plan(text, kind, order, engine.parse_map(mapping)).as_dict()
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    summary = {'file': target.as_posix(), 'kind': kind, 'series': planned['series'], 'in_order': planned['in_order'],
               'cited_work': planned['cited_work'], 'undecided': planned['undecided']}
    if not planned['edits']:
        typer.echo(json.dumps({**summary, 'applied': 0, 'note': 'nothing to renumber'}, indent=2, ensure_ascii=False))
        return
    for item in planned['edits']:
        if finding:
            item['finding_ids'] = list(finding)
    folder = within(run, skill)
    folder.mkdir(parents=True, exist_ok=True)
    edits_file = folder / f"renumber-{kind}.edits.json"
    if dry_run:
        import tempfile
        with tempfile.TemporaryDirectory() as scratch:
            edits_file = Path(scratch) / edits_file.name
            edits_file.write_text(json.dumps(planned['edits'], ensure_ascii=False), encoding='utf-8')
            _apply_quietly(summary, run, skill, edits_file, by, named, True)
        return
    edits_file.write_text(json.dumps(planned['edits'], indent=2, ensure_ascii=False), encoding='utf-8')
    (folder / f"renumber-{kind}.json").write_text(json.dumps(planned, indent=2, ensure_ascii=False), encoding='utf-8')
    _apply_quietly(summary, run, skill, edits_file, by, named, False)


def _apply_quietly(summary: dict, run: Path, skill: str, edits_file: Path, by: str, document: str | None,
                   dry_run: bool) -> None:
    """`apply` on the plan's edits, its report folded into the plan's summary: one JSON for the call."""
    import contextlib
    import io
    said = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(said):
            apply_edits.__wrapped__(run, skill, edits=edits_file, by=by, document=document, dry_run=dry_run)
    except typer.Exit as exc:
        code = exc.exit_code
    try:
        applied = json.loads(said.getvalue() or '{}')
    except json.JSONDecodeError:
        applied = {'output': said.getvalue()}
    typer.echo(json.dumps({**summary, ('placed' if dry_run else 'applied'): applied}, indent=2, ensure_ascii=False))
    if code:
        raise typer.Exit(code)


@app.command()
def proposals(run: Path, out: Annotated[Path, typer.Option('--out', help="EDITS.json for the manuscript; a "
                                                                          "supplement's go beside it, EDITS.NAME.json")],
              skill: Annotated[list[str] | None, typer.Option('--skill', help="Only these stages' proposals "
                                                                               "(repeatable; default every stage)")] = None) -> None:
    """The review stages' proposals as the list `runs.py apply` takes, for the revise step: each stage's newest
    findings.json, its `changes` with status proposed, as {before, after, reason, section, comment, finding_ids, id},
    an addition as the passage its anchor names before and after. Left out and listed, for the coordinator to settle:
    a proposal that asks the authors something (`question`, or a `comment` that is a question; a plain note travels
    with the edit), one whose before-text the working copy holds not exactly once (`unplaced`), one whose passage
    overlaps an earlier one's (`competing`, the first kept), one with neither a before-text nor an anchor, and one
    that `needs` a proposal left out (`held_with_what_they_need`). Prints a summary; writes nothing when no proposal
    is left."""
    data = read(run)
    marks = rev_marks()
    texts: dict[str, str] = {}
    for source in data['inputs']:
        if source.get('remote'):
            continue
        path = working_file(data, source)
        text = path.read_text(encoding='utf-8')
        if '@rev' in text:
            text = marks.strip_marks(text, marks.syntax_for(path))
        texts[Path(source['original']).name] = text
    main_name = next(iter(texts), '')
    wanted = [skill_name(s) for s in skill or []]
    lists: dict[str, list[dict]] = {}
    asks, unplaced, competing, unusable, seen = [], [], [], [], {}
    spans: dict[str, list[tuple[int, int, str]]] = {}  # each document's placed passages, to find overlaps
    needs: dict[str, list[str]] = {}
    stages = set(data['skills']) | {d.name for d in run.iterdir() if d.is_dir() and d.name.startswith('manuscript-')}
    for name in sorted(stages):
        if wanted and name not in wanted:
            continue
        doc = newest_findings(run, data, name)
        if isinstance(doc, str):
            continue
        for change in doc.get('changes') or []:
            if not isinstance(change, dict) or change.get('status', 'proposed') != 'proposed':
                continue
            cid = str(change.get('id') or '?')
            if change.get('needs'):
                needs[cid] = [str(n) for n in change['needs']]
            document = input_document(data, str(change['document'])) if change.get('document') else main_name
            text = texts.get(document or '')
            before, after, anchor = change.get('before'), change.get('after') or '', change.get('anchor')
            note = str(change.get('comment') or '').strip()
            # A question for the authors holds the proposal; a note travels with the edit as its comment.
            if str(change.get('question') or '').strip() or note.endswith('?'):
                asks.append(cid)
                continue
            if text is None or not (before or anchor):
                unusable.append(cid)
                continue
            passage = before or anchor
            if _occurrences(text, passage) != 1:
                unplaced.append(cid)
                continue
            if passage in seen:
                competing.append([seen[passage], cid])
                continue
            at = text.find(passage)
            if at >= 0:
                hit = next((other for a, b, other in spans.get(document, []) if a < at + len(passage) and at < b), None)
                if hit is not None:  # the passages overlap: apply, all or none, would refuse the second
                    competing.append([hit, cid])
                    continue
                spans.setdefault(document, []).append((at, at + len(passage), cid))
            seen[passage] = cid
            item = {'id': cid, 'before': passage, 'after': after if before else _joined_addition(anchor, after),
                    'reason': str(change.get('why') or change.get('summary') or 'A review stage proposed it.').strip(),
                    'section': change.get('section') or None, 'comment': note or None,
                    'finding_ids': [str(i) for i in change.get('finding_ids') or []]}
            lists.setdefault(document, []).append({k: v for k, v in item.items() if v not in (None, [])})
    # A proposal that needs another (a figure's citation and its legend, a definition and its uses) goes only with it.
    passing = {item['id'] for items in lists.values() for item in items}
    held_with: list[list[str]] = []
    changed = True
    while changed:
        changed = False
        for cid, wanted_ids in needs.items():
            missing = [n for n in wanted_ids if n not in passing]
            if cid in passing and missing:
                passing.discard(cid)
                held_with.append([cid, *missing])
                changed = True
    lists = {d: [i for i in items if i['id'] in passing] for d, items in lists.items()}
    lists = {d: items for d, items in lists.items() if items}
    files = {}
    for document, items in lists.items():
        path = out if document == main_name else out.with_name(f"{out.stem}.{Path(document).stem}{out.suffix}")
        path.write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        files[document] = path.as_posix()
    typer.echo(json.dumps({'files': files, 'edits': sum(map(len, lists.values())), 'asks_the_authors': asks,
                           'unplaced': unplaced, 'competing': competing, 'unusable': unusable,
                           'held_with_what_they_need': held_with}, indent=2, ensure_ascii=False))


STAGE_BRIEF = PLUGIN_ROOT / 'skills' / 'manuscript-improve' / 'references' / 'stage-brief.md'
PANEL_PHASES = PLUGIN_ROOT / 'skills' / 'manuscript-improve' / 'references' / 'panel-phases.md'
STAGE_CHECK = PLUGIN_ROOT / 'skills' / 'manuscript-dashboard' / 'scripts' / 'stage_check.py'
BRIEF_FIELD = re.compile(r"\{([A-Z][A-Z_]*)(?::[^{}]*)?\}")
GIVEN_FIELDS = ('PAPER', 'THIS_STAGE', 'READABLE')  # what only the coordinator knows
# The coordinator's own steps of an improve run, which it may hand to an agent: the part of manuscript-improve's
# SKILL.md each carries out. The brief points at the skill's own text, never a paraphrase of it.
COORDINATOR_STEPS = {
    'revise': ("the revise step: apply the review stages' proposals to the working copy under the `edits` setting, "
               "before the prose edit, as the \"Revise the paper\" row of the workflow table, \"One stage edits the "
               "working copy at a time\" and \"Keep the length in view\" say"),
    'assemble': "steps 1 to 4 of \"Build the corrected version\" (hand-offs answered, collect, adjudicate, collect again)",
    'corrected': ("steps 5 and 6 of \"Build the corrected version\" (revision-choices.json, revise.py, the checks of "
                  "the \"Verify the revision\" row), with the text after the list on the choices file and revise.py"),
    'recheck': ("step 7 of \"Build the corrected version\": the independent re-check, the reading of the run's new "
                "passages from outside the field and the spelling-out"),
    'handover': "steps 8 and 9 of \"Build the corrected version\": the dashboard, the summary, validate and the handover",
}


def stage_prefixes() -> dict[str, str]:
    """stage_check.py's PREFIX map, read from its source: the one list of each skill's finding prefix."""
    tree = ast.parse(STAGE_CHECK.read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PREFIX' for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def given_text(value: str) -> str:
    """A brief field as given: text, or @FILE for a file's text."""
    return Path(value[1:]).read_text(encoding='utf-8').strip() if value.startswith('@') else value.strip()


def phase_plan(skill: str) -> list[str]:
    """The phases panel-phases.md gives a panel skill's stage, each its text, in order."""
    text = PANEL_PHASES.read_text(encoding='utf-8')
    section = re.search(rf"^## {re.escape(skill)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        return []
    return [p.strip() for p in re.split(r"^### Phase \d+\n", section.group(1), flags=re.M)[1:]]


def brief_fields(run: Path, data: dict[str, Any], skill: str, stage_name: str, agent: str) -> dict[str, str]:
    """The stage brief's mechanical fields, from the run record, the project settings and the plugin."""
    ctx = data.get('context', {})
    root = Path(ctx.get('project_root') or '.')
    local = [i for i in data.get('inputs', []) if not i.get('remote')]
    clean_dir = run / 'manuscript-improve' / 'clean'
    clean = sorted(p.resolve().as_posix() for p in clean_dir.glob('*') if p.is_file()) if clean_dir.is_dir() else []
    code = [projects.local_path(root, c).as_posix() if not projects.is_remote(c) else c
            for c in (ctx.get('project', {}).get('code_roots') or [])]
    if not clean:
        marked = [i['snapshot'] for i in data.get('inputs', []) if Path(i['snapshot']).suffix.lower() in ('.md', '.tex', '.qmd')
                  and (run / i['snapshot']).is_file()
                  and re.search(r'@rev\s+[A-Z]', (run / i['snapshot']).read_text(encoding='utf-8', errors='replace'))]
        if marked:
            raise ValueError(f"{', '.join(marked)} keeps revision marks and the run has no clean copy for the stages to "
                             "read. Write one for each first: uv run --script ../manuscript-revision-marks/scripts/"
                             f"rev_marks.py strip {run / marked[0]} --out {clean_dir / 'original.md'}")
    effective = ctx.get('effective', {})
    settings_lines = [f"- `{key}`: {value}" for key, value in effective.items()]
    if models := ctx.get('project', {}).get('other_models'):
        settings_lines.append(f"- other models: {', '.join(models)}")
    return {
        'SKILL': skill, 'PREFIX': stage_prefixes().get(skill, ''), 'VERSION': str(data.get('plugin', {}).get('version')),
        'PLUGIN': (PLUGIN_ROOT / 'skills').as_posix(), 'RUN': run.resolve().as_posix(),
        'INPUTS': ', '.join(Path(i['snapshot']).name for i in data.get('inputs', [])),
        'CLEAN': ', '.join(f"`{c}`" for c in clean) or "the copies in inputs/ above (the manuscript keeps no revision marks)",
        'CLEAN_PREFIX': clean_dir.resolve().as_posix() + '/',
        'MASTERS': ', '.join(f"`{i['original']}`" for i in local) or "none (a connected document)",
        'SUPPLEMENT_NAME': Path(local[1]['original']).name if len(local) > 1 else "(the run has no supplement)",
        'CODE': ', '.join(f"`{c}`" for c in code) or "none connected",
        'SETTINGS': '\n'.join(settings_lines) or "the defaults", 'STAGE_NAME': stage_name, 'AGENT': agent}


@app.command()
def brief(run: Path, skill: Annotated[str, typer.Option('--skill')],
          paper: Annotated[str, typer.Option('--paper', help="This paper: what every stage needs and no file says "
                                                             "(text, or @FILE)")],
          readable: Annotated[str, typer.Option('--readable', help="The files about the paper the stage may read "
                                                                   "(text, or @FILE)")],
          stage: Annotated[str, typer.Option('--stage', help="This stage's own instructions (text, or @FILE); "
                                                             "with --step, what to add to the step's part")] = '',
          stage_name: Annotated[str | None, typer.Option('--stage-name', help="The stage's short name in file "
                                                                              "names (default: the skill's)")] = None,
          agent: Annotated[str, typer.Option('--agent', help="The editing agent's name for the marks")] = 'claude',
          settings_note: Annotated[str | None, typer.Option('--settings-note', help="The authors' answers to add "
                                                                                    "under Settings")] = None,
          phase: Annotated[int | None, typer.Option('--phase', help="For a panel stage: the phase of "
                                                                    "panel-phases.md this call carries out")] = None,
          step: Annotated[str | None, typer.Option('--step', help="One of the coordinator's own steps handed to an "
                                                                  "agent: " + ', '.join(COORDINATOR_STEPS))] = None) -> None:
    """Write a stage's brief from references/stage-brief.md with every mechanical field filled from the run (skill,
    finding prefix, plugin version and path, run, inputs, clean and working copies, code, settings), the three the
    coordinator gives added, as RUN/manuscript-improve/briefs/STAGE.md (the next attempt when one exists). Refuses a
    field left open. Prints the brief's path. With --step, the brief is for one of manuscript-improve's own steps
    (the skill is manuscript-improve, its task that step's part of the skill), and --stage only adds to it."""
    data = read(run)
    if step is not None:
        if step not in COORDINATOR_STEPS:
            raise typer.BadParameter(f"--step is one of {', '.join(COORDINATOR_STEPS)}, not {step!r}.")
        if phase is not None:
            raise typer.BadParameter("--phase is for a panel stage; a coordinator's step runs as one call.")
        skill, stage_name = 'manuscript-improve', stage_name or step
        own = (f"This is not a review stage: it is the coordinator's {COORDINATOR_STEPS[step]}. Carry it out as "
               f"`{(PLUGIN_ROOT / 'skills').as_posix()}/manuscript-improve/SKILL.md` says, reading its section "
               "\"Finish with a reviewable result\" (or the part named) and the references it names, not the whole "
               "skill. Record the step with `runs.py stage` as that text says, and return what it asks.")
        stage = own + ('\n\n' + given_text(stage) if stage.strip() else '')
    skill = skill_name(skill)
    name = stage_name or skill.removeprefix('manuscript-')
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise typer.BadParameter("--stage-name is a few letters and hyphens, such as prose-edit.")
    try:
        fields = brief_fields(run, data, skill, name, agent)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    quiet = skill in ('manuscript-dashboard', 'manuscript-visualize')  # an improve stage that writes no findings
    if not fields['PREFIX'] and not quiet:
        raise typer.BadParameter(f"{skill} has no finding prefix in stage_check.py: it is no stage of a run.")
    for key, value in zip(GIVEN_FIELDS, (paper, stage, readable)):
        fields[key] = given_text(value)
        if not fields[key]:
            raise typer.BadParameter(f"--{key.lower().replace('this_', '')} is empty.")
    if quiet:
        fields['PREFIX'] = 'none'
        fields['THIS_STAGE'] = (f"{skill} writes no findings.json and no proposals of its own: the rules below on "
                                "findings, proposals and their ids do not apply to this stage. It finishes with a "
                                "short stage-report.md that says what it did.\n\n" + fields['THIS_STAGE'])
    if settings_note:
        fields['SETTINGS'] += '\n' + given_text(settings_note)
    if phase is not None:
        plan = phase_plan(skill)
        if not 1 <= phase <= len(plan):
            raise typer.BadParameter(f"{skill} has {len(plan)} phase(s) in panel-phases.md" +
                                     ("" if plan else ": it runs as one call") + f"; --phase {phase} is none of them.")
        fields['THIS_STAGE'] += (f"\n\n### This phase: {phase} of {len(plan)}\n\n{plan[phase - 1]}\n\nIn "
                                 "your final message, give only what this phase returns.")
        name = f"{name}-phase-{phase}"
    template = STAGE_BRIEF.read_text(encoding='utf-8').split('\n---\n', 1)[1].lstrip('\n')
    text = BRIEF_FIELD.sub(lambda m: fields.get(m.group(1), m.group(0)), template)
    if left := sorted({m.group(1) for m in BRIEF_FIELD.finditer(text)}):
        typer.echo(f"No brief written: fields left open: {', '.join(left)}.", err=True)
        raise typer.Exit(1)
    out = run / 'manuscript-improve' / 'briefs' / f'{name}.md'
    n = 1
    while out.exists():
        n += 1
        out = out.with_name(f'{name}.{n}.md')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8')
    typer.echo(out.resolve().as_posix())


def _seconds(start: Any, end: Any) -> float | None:
    try:
        return (datetime.fromisoformat(str(end)) - datetime.fromisoformat(str(start))).total_seconds()
    except (TypeError, ValueError):
        return None


def _what_ran(argv: list[str]) -> str:
    """A command as its step: the script it ran (revise.py, collect.py), else the program."""
    script = next((Path(a).name for a in argv if a.endswith('.py')), None)
    sub = argv[argv.index(next(a for a in argv if a.endswith('.py'))) + 1] if script else ''
    return f"{script} {sub}".strip() if sub and not sub.startswith('-') and '/' not in sub and '.' not in sub \
        else (script or Path(argv[0]).name if argv else '?')


EFFORT = Path(__file__).resolve().parents[2] / 'manuscript-journal-select' / 'scripts' / 'effort.py'


def counted(path: Path, venue: str | None = None) -> list[dict[str, Any]]:
    """Every length of a manuscript a stage may quote, each with its rule: the file as `wc -w` counts it, the running
    text as this run's length line counts it, and the body, abstract, captions and tables as a journal's limits count
    them (manuscript-journal-select's effort.py); with a venue, the body as that venue's own limit counts it."""
    text = path.read_text(encoding='utf-8')
    rows = [{'count': 'file', 'words': len(text.split()), 'rule': 'every whitespace-separated token of the file, markup '
             'and references included, as wc -w counts it'},
            {'count': 'running_text', 'words': manuscript_words(path), 'rule': WORDS_RULE + ' (the run\'s length line)'}]
    if 'runs_effort' not in sys.modules:
        spec = importlib.util.spec_from_file_location('runs_effort', EFFORT)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules['runs_effort'] = module
        spec.loader.exec_module(module)
    m = sys.modules['runs_effort'].measure(path)
    editor = 'as a journal\'s word limit counts it, printed words only (link targets and markup left out)'
    rows += [{'count': 'body', 'words': m['body_words'], 'rule': 'the sections from the Introduction to the Conclusion, '
              'without the title, abstract, captions, tables or back matter, ' + editor},
             {'count': 'abstract', 'words': m['abstract_words'], 'rule': 'the Abstract, ' + editor},
             {'count': 'captions', 'words': m['caption_words'], 'rule': 'figure and table captions in the body, ' + editor},
             {'count': 'tables', 'words': m['table_words'], 'rule': 'the cells of the body\'s tables, ' + editor}]
    if venue:
        effort = sys.modules['runs_effort']
        _, entries = effort.venues.load_venues()
        if venue not in entries:
            raise typer.BadParameter(f'no venue {venue} in the catalogue (venues.py list)', param_hint='--venue')
        entry = entries[venue]
        limits = entry.get('limits') or {}
        n, rule = effort.counted_body(m, limits)
        limit = limits.get('body_words')
        says = f"{limit:,} words" + (', recommended' if limits.get('body_words_kind') == 'recommended' else '') \
            if limit else 'none stated' if 'body_words' in (limits.get('none_stated') or []) else 'not recorded'
        rows.append({'count': 'venue', 'words': n, 'rule': f"the body as {entry.get('name') or venue} counts it: {rule}; "
                                                           f"its limit: {says}"})
    return rows


@app.command()
def words(paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
          venue: Annotated[str | None, typer.Option(help="A venue key: adds the body as that venue's limit counts it, "
                                                    "the sections it leaves out left out")] = None,
          as_json: Annotated[bool, typer.Option('--json')] = False) -> None:
    """A manuscript's lengths, one per counting rule, side by side: the one counter every stage quotes from, so that
    two reports of one file's length name the same rule or say which each used."""
    rows = counted(paper, venue)
    if as_json:
        typer.echo(json.dumps({'file': paper.name, 'counts': rows}, indent=2, ensure_ascii=False))
        return
    typer.echo('\n'.join([f'Lengths of {paper.name}, by rule:'] + [
        f"- {r['count']}: {'unknown' if r['words'] is None else format(r['words'], ',')} words ({r['rule']})" for r in rows]))


@app.command()
def times(run: Path, as_json: Annotated[bool, typer.Option('--json')] = False) -> None:
    """Where a run's time went: each stage's span, the commands run through `exec`, totalled by step (script and
    subcommand) with how many times each ran, and each seat session models.py ran (its seat-run.json), so a
    rebuild's or a panel's cost is read from the record, not guessed."""
    data = read(run)
    stages, steps = [], {}
    for name, entry in data['skills'].items():
        span = _seconds(entry.get('started_at'), entry.get('finished_at'))
        stages.append({'stage': name, 'seconds': span, 'status': entry.get('status')})
        for stage, record in (entry.get('stages') or {}).items():
            stages.append({'stage': f"{name} / {stage}", 'seconds': _seconds(record.get('started_at'),
                                                                              record.get('finished_at')),
                           'status': record.get('status')})
        for command in entry.get('commands', []):
            took = _seconds(command.get('recorded_at'), command.get('finished_at'))
            step = steps.setdefault(_what_ran(command.get('argv') or []), {'runs': 0, 'seconds': 0.0, 'failed': 0})
            step['runs'] += 1
            step['seconds'] += took or 0.0
            step['failed'] += bool(command.get('exit_code')) and not command.get('listed')
    ranked = sorted(({'step': k, **v} for k, v in steps.items()), key=lambda r: -r['seconds'])
    seats = []  # sessions models.py ran (referees, readers, the defender, re-checks): outside exec, timed in their record
    for record in sorted(run.glob('manuscript-*/**/seat-run.json')):
        try:
            seat = json.loads(record.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(seat, dict):
            seats.append({'seat': record.parent.relative_to(run).as_posix(), 'seconds': seat.get('seconds'),
                          'status': seat.get('status'), 'model': seat.get('model')})
    seats.sort(key=lambda r: -(r['seconds'] or 0))
    if as_json:
        typer.echo(json.dumps({'stages': stages, 'steps': ranked, 'seats': seats}, indent=2, ensure_ascii=False))
        return
    minutes = lambda x: 'open' if x is None else f"{x / 60:.1f} min"  # noqa: E731
    lines = ['Stages (start to finish):'] + [f"- {s['stage']}: {minutes(s['seconds'])} ({s['status']})" for s in stages]
    lines += ['', 'Commands run through exec, by step, longest first:']
    lines += [f"- {r['step']}: {minutes(r['seconds'])} over {r['runs']} run(s)"
              + (f", {r['failed']} failed" if r['failed'] else '') for r in ranked] or ['- none']
    lines += ['', 'Seat sessions (models.py run), longest first:']
    lines += [f"- {r['seat']}: {minutes(r['seconds'])} ({r['status']}, {r['model']})" for r in seats] or ['- none']
    typer.echo('\n'.join(lines))


@app.command()
@serialized
def shown(run: Path, skill: Annotated[str, typer.Option('--skill')],
          number: Annotated[int, typer.Option('--number')]) -> None:
    """Attest that an existing before/after was shown in chat; does not itself send a message."""
    data = read(run)
    changes = ensure_skill(data, skill)['changes']
    if not 1 <= number <= len(changes):
        raise typer.BadParameter('No change with that number.')
    changes[number - 1]['shown_in_chat'] = True
    save(run, data)


@app.command()
@serialized
def amend(run: Path, skill: Annotated[str, typer.Option('--skill')], number: Annotated[int, typer.Option('--number')],
          reason: Annotated[str, typer.Option('--reason', help="The corrected reason")] = '',
          comment: Annotated[str | None, typer.Option(help="The corrected question for the authors ('' removes it)")] = None,
          why: Annotated[str, typer.Option('--why', help="What was wrong in the first wording")] = '') -> None:
    """Correct a recorded change's reason or question, the text edit left as it is: a count off by one, a wrong
    finding named. The change file keeps the first wording (its hash is the record's); each amendment is listed under
    the record's `amended` with when and why, and the dashboard and the workbook show the newest wording."""
    if not reason.strip() and comment is None:
        raise typer.BadParameter('Give the corrected --reason, --comment, or both.')
    if not why.strip():
        raise typer.BadParameter('Say what was wrong in the first wording (--why).')
    data = read(run)
    changes = ensure_skill(data, skill)['changes']
    if not 1 <= number <= len(changes):
        raise typer.BadParameter(f'No change {number} in {skill}; it has {len(changes)}.')
    change_record = changes[number - 1]
    change_record.setdefault('amended', []).append({
        'at': now(), 'why': why.strip(), **({'reason': reason.strip()} if reason.strip() else {}),
        **({'comment': comment.strip()} if comment is not None else {})})
    save(run, data)
    typer.echo(json.dumps({'skill': skill, 'number': number, 'amendments': change_record['amended']}, indent=2))


@app.command()
@serialized
def finish(run: Path, skill: Annotated[str, typer.Option('--skill')],
           status: Annotated[str, typer.Option('--status')], reason: str = '', routine_only_reason: str = '',
           review_mode: str | None = None) -> None:
    """Set honest coverage. Completed requires a report, the skill's reader/referee evidence and, for a
    finding-producing skill, RUN/SKILL/findings.json with a findings list (partial needs it too).

    Records when the stage finished and, from its newest findings.json, how many findings, proposals and
    decisions for the authors it has."""
    status = {'complete': 'completed', 'done': 'completed', 'skipped': 'not_run'}.get(status, status)
    if status not in TERMINAL:
        raise typer.BadParameter(f"Choose {', '.join(sorted(TERMINAL))}.")
    data = read(run)
    warn_changed(run.resolve(), data, skill)
    skipped = status == 'not_run' and skill not in data['skills']
    entry = ensure_skill(data, skill)
    if skipped:  # a stage the run never began has no start
        del entry['started_at']
    if review_mode is not None:
        if skill != 'manuscript-peer-review' or review_mode not in {'full', 'quick', 'invited'}:
            raise typer.BadParameter('review-mode is full, quick or invited and applies only to peer review.')
        entry['review_mode'] = review_mode
    # Finishing a stage again with the same status (to record a hand-off's answer) keeps when its work ended.
    again = entry.get('status') == status and entry.get('finished_at')
    entry.update(status=status, reason=reason, routine_only_reason=routine_only_reason,
                 finished_at=entry['finished_at'] if again else now())
    errors = problems(run, data)
    if status in {'completed', 'partial'} and skill not in NO_FINDINGS and not findings_problem(run, data, skill):
        errors += contract_problems(run, data, skill)
    if status in {'completed', 'partial'} and entry['changes'] and (lengths := lengths_now(data)):
        entry['length'] = lengths  # each editing stage's mark on the paper's length (length_line shows it)
    if (moved := plugin_moved(data)) and not any(i.get('message') == moved for i in entry['issues']):
        entry['issues'].append({'kind': 'contradiction', 'message': moved, 'recorded_at': now()})
    if errors:
        typer.echo('\n'.join(errors), err=True)
        raise typer.Exit(1)
    if (counted := findings_counts(run, data, skill)) is not None:
        entry['counts'] = counted
    else:
        entry.pop('counts', None)  # none from an earlier finish outlives the findings file it counted
    save(run, data)
    typer.echo(str(run / skill / 'README.md'))


@app.command()
@serialized
def stage(run: Path, name: Annotated[Step, typer.Option('--name')], status: Annotated[StepStatus, typer.Option('--status')],
          reason: Annotated[str, typer.Option(help="Coverage, the obstacle or why it was skipped; needed for "
                                                   "partial, blocked and not_run")] = '') -> None:
    """Record one of the coordinator's own stages (revise, corrected, recheck, handover) under manuscript-improve,
    as the other stages are recorded: running when it starts, then its outcome.

    A stage started again keeps its first start; a skipped one (not_run) needs no start."""
    if status.value in EXCUSED and not reason.strip():
        raise typer.BadParameter(f"A {status.value} stage needs --reason: the coverage, the obstacle or why it was skipped.")
    run = run.resolve()
    data = read(run)
    record = ensure_skill(data, 'manuscript-improve').setdefault('stages', {}).setdefault(
        name.value, {'status': None, 'started_at': None, 'finished_at': None, 'reason': ''})
    if status == StepStatus.running:
        record.update(started_at=record.get('started_at') or now(), finished_at=None)
    else:
        record['finished_at'] = now()
    record.update(status=status.value, reason=' '.join(reason.split()))
    if name.value == 'revise' and status.value in {'completed', 'partial'} and (lengths := lengths_now(data)):
        record['length'] = lengths  # the revise stage edits too: its mark on the paper's length
    save(run, data)
    typer.echo(f"{name.value}: {status.value}")


@app.command()
@serialized
def wait(run: Path, question: Annotated[list[str], typer.Option(
        '--question', help="A question only the authors can answer; repeat")]) -> None:
    """Record that the run stops for the authors' answers. Asked again while it waits, the new questions are added
    and the time it began waiting stays. `resume` records that it goes on."""
    asked = list(dict.fromkeys(' '.join(text.split()) for text in question if text.strip()))
    if not asked:
        raise typer.BadParameter('Give the question the run waits on with --question TEXT.')
    run = run.resolve()
    data = read(run)
    waiting = data.get('waiting') or {'since': now(), 'questions': []}
    waiting['questions'] += [text for text in asked if text not in waiting['questions']]
    data['waiting'] = waiting
    save(run, data)
    typer.echo(f"Waiting for the authors since {waiting['since']}: {len(waiting['questions'])} question(s).")


@app.command()
@serialized
def resume(run: Path) -> None:
    """Record that the run goes on after waiting for the authors: clears what `wait` recorded."""
    run = run.resolve()
    data = read(run)
    if not data.pop('waiting', None):
        typer.echo('This run was not waiting for the authors; nothing was changed.')
        return
    save(run, data)
    typer.echo('The run goes on.')


@app.command()
@serialized
def validate(run: Path, final: bool = False) -> None:
    """Check evidence and final handover. Scientific correctness and actual chat delivery still need review."""
    data = read(run)
    warnings: list[str] = []
    errors = problems(run, data, final, warnings)
    complete = all(s['status'] in {'completed', 'reused'} for s in data['skills'].values())
    report = {'valid': not errors, 'workflow_complete': complete and not errors, 'problems': errors,
              'index': str(run.resolve() / 'README.md')}
    if warnings:  # no dashboard to show them in, and the run says why: they wait for the authors under that reason
        report['not_shown'] = {'reason': unrendered_reason(data), 'changes': warnings}
    if final and (dashboard_only := shown_in_dashboard(run, data)):
        report['shown_in_dashboard'] = dashboard_only  # not in chat: the authors see these in the dashboard
    typer.echo(json.dumps(report, indent=2))
    if errors:
        raise typer.Exit(1)


def next_version(path: Path) -> Path:
    """Where the next version of PATH goes, beside it and never over an existing file: the authors' own version
    number counted on (paper_v2.docx -> paper_v3.docx, Paper-Rev-04.tex -> Paper-Rev-05.tex), else a first one
    added in the style of the name (paper.md -> paper_v2.md, my-paper.md -> my-paper-v2.md)."""
    stem = path.stem
    if found := VERSION.fullmatch(stem):
        base, number, width = found['base'] + found['tag'] + found['sep'], int(found['number']) + 1, len(found['number'])
    else:
        separator = '-' if '-' in stem and '_' not in stem else ' ' if ' ' in stem and '_' not in stem else '_'
        base, number, width = f'{stem}{separator}v', 2, 1
    while (candidate := path.with_name(f'{base}{number:0{width}d}{path.suffix}')).exists():
        number += 1
    return candidate


def remap(data: dict[str, Any], previous: Path, new: Path) -> str | None:
    """Name the new version in the project's mapping in place of the previous one, so that the next run reads
    it. Returns the project file it changed, or None when PREVIOUS is not one of the project's manuscripts."""
    saved = data.get('context', {}).get('project_file')
    path = Path(saved) if saved else None
    if path is None or not path.is_file():
        return None
    project = projects.read(path)
    sources = project.get('manuscripts', [])
    for number, location in enumerate(sources):
        if not projects.is_remote(location) and projects.local_path(path.parent, location) == previous:
            sources[number] = projects.stored_location(path.parent, str(new))
            projects.write(path, project)
            return path.as_posix()
    return None


@app.command()
@serialized
def version(run: Path, file: Annotated[Path | None, typer.Option(
                help="The file the run is about to change: a supplement or bibliography; default: the manuscript")] = None) -> None:
    """Make the new version this run's edits go into, beside the file and never over one, and print its path.

    For versions: immutable. The file itself stays as it was; asked again for the same file, this prints the same
    new version. The project's mapping then names the new version, so the next run reads it. A report-only run
    (edits: none) changes no file and gets no version."""
    data = read(run)
    if chosen(data, 'edits') == 'none':
        typer.echo("This run is report only (edits: none): it changes no file, so it makes no new version.", err=True)
        raise typer.Exit(2)
    if file is None:
        source = data['inputs'][0] if data['inputs'] else None
        if source is None or source.get('remote'):
            typer.echo("The manuscript is a connected document (or the run has no snapshot of it): its own service "
                       "keeps its versions. Give --file for a local file the run is about to change.", err=True)
            raise typer.Exit(2)
        file = Path(source['original'])
    previous = file.expanduser().resolve()
    if made := next((item['new'] for item in data.get('versions', []) if item['previous'] == previous.as_posix()), None):
        typer.echo(made)
        return
    if not previous.is_file():
        typer.echo(f"Not a file: {previous}", err=True)
        raise typer.Exit(2)
    new = next_version(previous)
    with previous.open('rb') as source_file, new.open('xb') as copy:  # 'x': never over a file that appeared meanwhile
        shutil.copyfileobj(source_file, copy)
    entry = {'previous': previous.as_posix(), 'new': new.as_posix(), 'sha256': digest(previous), 'created_at': now()}
    try:
        if mapped := remap(data, previous, new):
            entry['project_file'] = mapped
    except (projects.ProjectError, OSError) as exc:  # the version stands; the mapping is the authors' to fix
        typer.echo(f"The project's mapping still names {previous.name}: {exc}", err=True)
    data.setdefault('versions', []).append(entry)
    save(run, data)
    typer.echo(new.as_posix())


def write_beside(target: Path, body: bytes, prefix: str) -> None:
    """Write a file whole or not at all: a temporary copy in the same folder, then one rename."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False, prefix=prefix, suffix=target.suffix) as copy:
        copy.write(body)
    try:
        Path(copy.name).replace(target)
    except OSError:
        Path(copy.name).unlink(missing_ok=True)
        raise


def same(path: Path, sha: str) -> bool:
    try:
        return digest(path) == sha
    except OSError:  # open in another program (Windows) and unreadable: not known to be the same
        return False


CARD_SCHEMA = 1


def latest_doc(folder: Path, manuscript: str) -> dict[str, str] | None:
    """The Google Doc of the latest co-author round recorded in the nearest project file above the manuscript:
    the Doc recorded under the manuscript's name, else the round's only Doc."""
    for place in (folder, *folder.parents):
        settings = place / projects.CONFIG
        if settings.is_file():
            try:
                block = projects.read(settings).get('coauthors') or {}
            except projects.ProjectError:
                return None
            return projects.doc_in_rounds(block, manuscript)
    return None


DEFAULT_INVENTORY_TITLE = 'What the manuscript review found'  # collect.py's title when none is given


def card_title(found: dict[str, Any], data: dict[str, Any], manuscript: str) -> str:
    """The card's title: one given to collect, else the manuscript's own title, never collect's default."""
    given = found.get('title')
    if given and given != DEFAULT_INVENTORY_TITLE:
        return given
    return (found.get('manuscript') or {}).get('title') or data.get('title') or manuscript


def card(run: Path, data: dict[str, Any], folder: Path, name: str, handed: list[Path]) -> dict[str, Any]:
    """The manuscript's card: one small file beside it that a page listing every project's manuscript reads (the
    draft, its Google Doc, the latest run and its open findings), so no run folder needs to be committed."""
    manuscript = next((Path(s['original']).name for s in data.get('inputs', [])), f'{name}.md')
    inventory = latest(run, INVENTORY)
    found = json.loads(inventory.read_text(encoding='utf-8')) if inventory else {}
    open_ = [f for f in found.get('findings', []) if f.get('assessment') != 'dismissed' and f.get('resolution', 'open') == 'open']
    # Counted as the dashboard counts them: after the newest re-check, a problem it found fixed is no longer open.
    recheck = latest(run, 'manuscript-improve/recheck*.json')
    fixed: set[str] = set()
    if recheck is not None:
        try:
            verdicts = json.loads(recheck.read_text(encoding='utf-8')).get('concerns') or []
        except ValueError:
            verdicts = []
        merged_into = {s.get('id'): f.get('id') for f in found.get('findings', []) for s in f.get('sources') or []}
        fixed = {merged_into.get(v.get('id'), v.get('id')) for v in verdicts if v.get('verdict') == 'fully'}
        open_ = [f for f in open_ if f.get('id') not in fixed]
    rule = (f'confirmed or candidate problems left open, less those the re-check ({recheck.name}) found fixed'
            if recheck is not None else 'confirmed or candidate problems left open; no re-check ran')
    by = lambda key: dict(sorted(Counter(str(f.get(key) or 'unknown') for f in open_).items()))  # noqa: E731
    named = {p.name for p in handed}
    pick = lambda label: next((n for n in sorted(named) if n.startswith(f'{name}{label}')), None)  # noqa: E731
    marks = {m.get('id') for m in ((found.get('todo') or {}).get('marks') or []) if m.get('run_id') == found.get('run_id')}
    try:
        where = Path(os.path.relpath(run, folder)).as_posix()
    except ValueError:  # another drive on Windows
        where = run.as_posix()
    return {'schema_version': CARD_SCHEMA, 'kind': 'manuscript-skills card', 'manuscript': manuscript,
            'title': card_title(found, data, manuscript),
            'google_doc': latest_doc(folder, manuscript), 'run': where,
            'plugin': (data.get('plugin') or {}).get('version'), 'updated_at': now(),
            'dashboard': pick('.dashboard'), 'corrected': pick('.proposed'),
            'counts': {'open': len(open_), 'open_rule': rule, 'by_severity': by('severity'), 'by_category': by('category'),
                       'decisions_open': sum(1 for d in found.get('decisions', []) if d.get('id') not in marks)
                       + sum(1 for f in open_ if f.get('decision') and f.get('id') not in marks)},
            'findings': [{'id': f.get('id'), 'category': f.get('category'), 'section': f.get('section'),
                          'severity': f.get('severity'), 'summary': f.get('summary'), 'decision': bool(f.get('decision'))}
                         for f in open_]}


def planned_name(made: Path, folder: Path, name: str, label: str, replace: bool, stamp: str) -> Path:
    """The name deliver would give this copy, writing nothing (handover --dry-run)."""
    sha, extension = hashlib.sha256(made.read_bytes()).hexdigest(), made.suffix
    target = folder / f'{name}{label}{extension}'
    if not target.exists() or replace or same(target, sha):
        return target
    earlier = sorted(folder.glob(f'{glob.escape(name + label)}.*{glob.escape(extension)}'))
    if found := next((path for path in earlier if same(path, sha)), None):
        return found
    for number in itertools.count(1):
        dated = folder / f'{name}{label}.{stamp}{"" if number == 1 else f"-{number}"}{extension}'
        if not dated.exists():
            return dated


def deliver(made: Path, folder: Path, name: str, label: str, replace: bool, stamp: str) -> tuple[Path, Path | None, bool]:
    """Copy a deliverable beside the manuscript as NAME + label + its own suffix, never over a different file the
    authors may have worked in unless replace: that file is kept, and this copy goes beside it under a dated name
    (NAME.review.20261024.docx, then -2, -3). Returns the copy, the different file kept (or None) and whether the
    copy was written now (False: an identical copy was already there)."""
    body, extension = made.read_bytes(), made.suffix
    sha = hashlib.sha256(body).hexdigest()
    target = folder / f'{name}{label}{extension}'
    if target.exists() and same(target, sha):
        return target, None, False
    if not target.exists() or replace:
        try:
            write_beside(target, body, f'.{name}-')
            return target, None, True
        except PermissionError:
            if not target.exists():
                raise  # the folder itself cannot be written
            # the file is open in another program (Windows): keep it and write the dated copy beside it
    earlier = sorted(folder.glob(f'{glob.escape(name + label)}.*{glob.escape(extension)}'))
    if found := next((path for path in earlier if same(path, sha)), None):
        return found, target, False  # this run's copy is already there under an earlier dated name
    for number in itertools.count(1):
        dated = folder / f'{name}{label}.{stamp}{"" if number == 1 else f"-{number}"}{extension}'
        if not dated.exists():
            write_beside(dated, body, f'.{name}-')
            return dated, target, True


def report_of(run: Path, data: dict[str, Any], skill: str) -> Path:
    """The registered report of a skill in this run: SKILL/stage-report.md (SKILL/report.md in older runs),
    else the last report registered."""
    try:
        skill_name(skill)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    reports = [item['path'] for item in data['skills'].get(skill, {}).get('artifacts', []) if item['role'] == 'report']
    chosen = next((f'{skill}/{name}' for name in REPORT_NAMES if f'{skill}/{name}' in reports),
                  reports[-1] if reports else None)
    if chosen is None or not (run / chosen).is_file():
        typer.echo(f"{skill} has no saved report in this run to hand over; register it with `runs.py add RUN --skill "
                   f"{skill} --file REPORT --role report --name {REPORT_NAMES[0]}` first. Nothing was handed over.", err=True)
        raise typer.Exit(1)
    return run / chosen


def destination(run: Path, data: dict[str, Any], to: Path | None, stem: str | None) -> tuple[Path, str]:
    """Where the copies go and their file-name stem: beside the manuscript, named after it. A connected manuscript's
    copies go to the project folder, named after its reading copy."""
    source = data['inputs'][0] if data['inputs'] else None
    if source is None and (to is None or stem is None):
        raise typer.BadParameter('This run has no snapshot of the manuscript; give --to FOLDER and --stem NAME.')
    if source is None:
        return to.resolve(), stem
    original = Path(source['original'])
    root = data.get('context', {}).get('project_root')
    folder = Path(root) if source.get('remote') and root else original.parent
    return (to or folder).resolve(), stem or original.stem


@app.command()
@serialized
def handover(run: Path,
             report: Annotated[list[str] | None, typer.Option(
                 '--report', help="Also hand over this skill's report as STEM.<skill without manuscript->.md, for a "
                                  "focused run; repeat")] = None,
             replace_docx: Annotated[bool, typer.Option(help="Replace an existing, different STEM.review.docx instead "
                                                        "of writing a dated copy beside it")] = False,
             replace_proposed: Annotated[bool, typer.Option(help="Replace an existing, different corrected version "
                                                            "(STEM.proposed.*) instead of writing a dated copy")] = False,
             replace: Annotated[bool, typer.Option(help="Replace every existing, different copy (Word file, corrected "
                                                   "version, report) instead of writing dated copies")] = False,
             to: Annotated[Path | None, typer.Option(help="The folder to hand over to; default: the manuscript's")] = None,
             stem: Annotated[str | None, typer.Option(help="The file-name stem; default: the manuscript's")] = None,
             dry_run: Annotated[bool, typer.Option('--dry-run', help="Print the names the handover would write, "
                                                   "writing nothing: the summary names them before it is registered")] = False) -> None:
    """Copy the newest dashboard, its Word version, the changes workbook and the corrected version beside the
    manuscript, as STEM.dashboard.html, STEM.review.docx, STEM.changes.xlsx and STEM.proposed<suffix>, and with
    --report a focused run's report.

    The dashboard is replaced on every run (with versions: immutable, kept like the others); each run's folder
    keeps its own. A Word file, corrected version or report copy already there that differs is kept as it is,
    and this run's copy goes beside it under a dated name; the command says which, and exits 0. Every copy
    written is recorded in the run manifest."""
    run = run.resolve()
    data = read(run)
    immutable = chosen(data, 'versions') == 'immutable'
    if immutable and (replace or replace_docx or replace_proposed):
        typer.echo("This run's versions are immutable: nothing already beside the manuscript is replaced, and this "
                   "run's copies go beside the earlier ones under dated names. Hand over without the --replace "
                   "options. Nothing was handed over.", err=True)
        raise typer.Exit(2)
    folder, name = destination(run, data, to, stem)
    stamp = datetime.now().strftime('%Y%m%d')
    wanted = [(kind, latest(run, pattern), label, (always and not immutable) or replace
               or (kind == 'docx' and replace_docx) or (kind == 'corrected' and replace_proposed))
              for kind, (pattern, label, always) in HANDOVER.items()]
    wanted += [('report', report_of(run, data, skill), f".{skill.removeprefix('manuscript-')}", replace)
               for skill in dict.fromkeys(report or [])]
    # The supplement's corrected version goes beside the supplement's own name: STEM-supplementary.proposed.md.
    stems = {}
    if (supplement := latest(run, SUPPLEMENT_CORRECTED)) is not None:
        record = json.loads((supplement.parent / 'revision.json').read_text(encoding='utf-8')).get('supplement') or {}
        stems['corrected-supplement'] = Path(record.get('document') or f'{name}-supplementary').stem
        wanted.append(('corrected-supplement', supplement, '.proposed', replace or replace_proposed))
    if dry_run:
        planned = [planned_name(made, folder, stems.get(kind, name), label, replaces, stamp).as_posix()
                   for kind, made, label, replaces in wanted if made is not None]
        typer.echo(json.dumps({'would_hand_over': planned + [(folder / f'{name}.card.json').as_posix()],
                               'note': 'nothing was written; a dated name holds for today only'}, indent=2,
                              ensure_ascii=False))
        return
    handed, kept = [], []
    for kind, made, label, replaces in wanted:
        if made is None:
            continue
        copy, earlier, written = deliver(made, folder, stems.get(kind, name), label, replaces, stamp)
        handed.append(copy)
        if earlier is not None:
            kept.append({'file': earlier.as_posix(), 'this_run': copy.as_posix(), 'kind': kind})
        if written:
            data.setdefault('handover', []).append(
                {'kind': kind, 'path': copy.as_posix(), 'from': made.relative_to(run).as_posix(),
                 'sha256': digest(copy), 'handed_over_at': now()} | ({'kept': earlier.as_posix()} if earlier else {}))
    if not handed:
        typer.echo('No dashboard, Word file or corrected version in this run to hand over; render them first, or '
                   'name a focused run\'s report with --report SKILL.', err=True)
        raise typer.Exit(1)
    target = folder / f'{name}.card.json'  # replaced every run: a page reads it, nobody writes in it
    write_beside(target, (json.dumps(card(run, data, folder, name, handed), indent=2, ensure_ascii=False) + '\n').encode('utf-8'),
                 f'.{name}-')
    handed.append(target)
    save(run, data)
    typer.echo(json.dumps({'handed_over': [p.as_posix() for p in handed], 'kept': kept}, indent=2, ensure_ascii=False))
    flags = {'docx': '--replace-docx', 'corrected': '--replace-proposed', 'corrected-supplement': '--replace-proposed'}
    for item in kept:
        typer.echo(f"{Path(item['file']).name} already exists and differs (the authors may have worked in it): it is "
                   f"kept as it is, and this run's copy is {Path(item['this_run']).name} beside it. To replace it "
                   f"instead, rerun with {flags.get(item['kind'], '--replace')}.", err=True)


def kept(data: dict[str, Any], relative: str, extra: list[str], deliverables: set[str]) -> bool:
    """Whether pack leaves a file in place: the manifest, the generated READMEs, the reports and the newest
    deliverables."""
    names = {'run.json', 'README.md', ARCHIVE, *(f'{name}/README.md' for name in data['skills'])} | deliverables
    names |= {item['path'] for entry in data['skills'].values() for item in entry['artifacts'] if item['role'] == 'report'}
    return relative.startswith('.') or relative in names or any(fnmatch(relative, p) for p in extra)


@app.command()
@serialized
def pack(run: Path, keep: Annotated[list[str] | None, typer.Option(
        '--keep', help="Another file to leave in place, as a path in the run (fnmatch pattern); repeat")] = None) -> None:
    """Pack a finished run's evidence into evidence.zip, leaving the index, the reports, the newest dashboard and
    Word file and the newest corrected version in place. The archive is read back and verified before the loose
    copies are removed; unpack restores them. For the `keep: results` setting; run it last, after validate --final."""
    run = run.resolve()
    data = read(run)
    if data.get('packed'):
        typer.echo(f"Already packed in {ARCHIVE}.")
        return
    errors = problems(run, data, final=True)
    if errors:
        typer.echo('Pack a run only once it validates (runs.py validate RUN --final):\n' + '\n'.join(errors), err=True)
        raise typer.Exit(1)
    files = {}
    deliverables = newest_deliverables(run)
    for path in sorted(p for p in run.rglob('*') if p.is_file()):
        relative = path.relative_to(run).as_posix()
        if not kept(data, relative, keep or [], deliverables):
            files[relative] = digest(path)
    if not files:
        typer.echo('Nothing to pack.')
        return
    partial = run / f'.{ARCHIVE}.partial'
    with zipfile.ZipFile(partial, 'w', zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            archive.write(run / relative, relative)
    with zipfile.ZipFile(partial) as archive:
        if any(hashlib.sha256(archive.read(r)).hexdigest() != sha for r, sha in files.items()):
            partial.unlink()
            typer.echo('The archive did not read back identically; nothing was packed.', err=True)
            raise typer.Exit(1)
    partial.replace(run / ARCHIVE)
    data['packed'] = {'archive': ARCHIVE, 'sha256': digest(run / ARCHIVE), 'packed_at': now(), 'files': files}
    save(run, data)  # the manifest records the archive before any original is removed
    for relative in files:
        (run / relative).unlink()
    for folder in sorted((p for p in run.rglob('*') if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    left = sorted(p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file() and not p.name.startswith('.'))
    typer.echo(f"Packed {len(files)} files into {run / ARCHIVE}; left in place: {', '.join(left)}")


@app.command()
@serialized
def unpack(run: Path) -> None:
    """Restore a packed run's files from evidence.zip, so the run can continue; the archive goes once they are back."""
    run = run.resolve()
    data = read(run)
    packed = data.get('packed')
    if not packed:
        typer.echo('This run is not packed.')
        return
    path = within(run, packed['archive'])
    with zipfile.ZipFile(path) as archive:
        bodies = {relative: archive.read(relative) for relative in packed['files']}
    for relative, body in bodies.items():
        target = within(run, relative)
        if hashlib.sha256(body).hexdigest() != packed['files'][relative]:
            typer.echo(f"{relative} changed inside {ARCHIVE}; nothing was restored.", err=True)
            raise typer.Exit(1)
        if target.exists() and digest(target) != packed['files'][relative]:
            typer.echo(f"{relative} exists with other contents; nothing was restored or overwritten.", err=True)
            raise typer.Exit(1)
    for relative, body in bodies.items():
        target = within(run, relative)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as output:
                output.write(body)
    del data['packed']
    save(run, data)
    path.unlink()
    typer.echo(f"Restored {len(bodies)} files; the run can continue.")


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):  # UTF-8 whatever the console's code page (Windows)
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
