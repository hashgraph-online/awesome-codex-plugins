"""Build a project while nobody watches: say exactly what the run may do, start it once the user agrees, and end it."""
from __future__ import annotations

import argparse
from collections.abc import Mapping
from datetime import datetime, timedelta
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any

from .. import CLI_PATH
from ..changes import provenance as _provenance
from ..checks import mutable_inputs as _mutable_inputs
from ..core import headless as _headless
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from ..implement import debugging as _debugging
from ..install import hosts as _hosts
from ..parallel import parallel_marker as _parallel_marker
from ..project import decision_policy as _decision_policy
from ..project import ledger as _ledger
from ..project import projects as _projects
from ..team import team as _team
from . import overnight_branch as _overnight_branch
from . import overnight_cli as _overnight_cli
from . import overnight_copies as _copies
from . import overnight_guard as _overnight_guard
from . import overnight_run as _overnight_run
from . import overnight_session as _session
from . import overnight_state as _state
from . import overnight_tree as _tree
from . import overnight_units as _units
from . import overnight_words as _words
from . import unattended as _unattended

APPROVAL = "approval-required"
STARTING = 120  # Seconds a new run has to say that it is on its way: it copies files first, and a busy computer takes long.
INSTALLS = {"install", "add", "sync", "ci"}
PLAIN = re.compile(r"(?!~)[^*?$`;&|<>(){}\n]+")  # A word that every shell reads as it stands.
SHOWN = 6  # Of what a run leaves out.


def place(path: str | None) -> tuple[Path, Path]:
    """The checkout, and the project in it: the one given, the last run's, or the only one here."""
    if path is None:
        root = _provenance.repo_root(Path.cwd())
        if last := _unattended.load(_unattended.folder(root)):
            project = root / last["asked"]["project"]
            if (project / "project-manifest.md").is_file() or _unattended.running(root):
                return root, project
            if there := _overnight_branch.away(root, last):
                raise ValueError(f"The last run here built {last['asked']['project']} on {there.branch}: `{there.command}`, then ask "
                                 "again. Another project you name with --path.")
    here = _overnight_branch.project(path, None, "ask again")
    if not here.project:
        raise ValueError(f"{here.root} is no project: a run builds one unit after another. Split the brief into units with the "
                         "Project skill first; a plan on its own is one session's work.")
    root = _provenance.repo_root(here.root)  # Then the project's path in it as Git spells it: a Mac takes other letter cases, too.
    return root, root / str(_provenance.git(here.root, "rev-parse", "--show-prefix")).removesuffix("\n")


def _until(given: str) -> datetime:
    """The next time a clock here shows this."""
    try:
        clock = datetime.strptime(given, "%H:%M")
    except ValueError:
        raise ValueError(f"--until takes a time such as 07:00, not {given}.") from None
    now = datetime.now()
    then = now.replace(hour=clock.hour, minute=clock.minute, second=0, microsecond=0)
    return then if then > now else then + timedelta(days=1)


def _branch(root: Path, project: Path) -> str:
    """The branch a run commits on: the one checked out here, or a new one where others share that."""
    here, _ = _tree.tip(root)
    if here is None:
        raise ValueError("No branch is checked out here, and a run adds its commits to one: `git switch` to it first.")
    if not _tree.shared(root, here):
        return here
    group = "overnight-" if _provenance.commit_id(root, "refs/heads/overnight") else "overnight/"  # Git takes no branch below another.
    name = group + (re.sub(r"[^A-Za-z0-9_-]+", "-", project.name).strip("-") or "project")
    for number in itertools.count(1):
        branch = name if number == 1 else f"{name}-{number}"
        commit = _provenance.commit_id(root, f"refs/heads/{branch}")
        if commit is None:
            return branch
        if not _overnight_branch.holds(root, commit):
            raise ValueError(f"{branch} holds work that {here} does not: go on there with `git switch {branch}`, or merge it first. If you "
                             f"have what you want of it, delete it with `git branch -D {branch}`.")
    raise AssertionError("unreachable")


def _host() -> str:
    """The host that this command was typed in, else one that is installed."""
    detected = _hosts.detect_host()
    return detected if detected in _headless.HOSTS else next((name for name in _headless.HOSTS if shutil.which(name)), "claude")


def _allowed(text: str, root: Path, named: list[list[str]]) -> list[str]:
    """The words of a command that --allow gives, which every later one is held against as they stand. One that a plan has `named`
    can be a script, since the user saw all of it."""
    try:
        folder, words = _words.in_folder(given := _words.words(text))
    except ValueError as exc:
        raise ValueError(f"--allow {text}: {exc}.") from None
    clear = given in named or all(map(PLAIN.fullmatch, (folder or ".", *words)))
    if not words or words[0].startswith("-") or "=" in words[0] or not clear:
        raise ValueError(f'--allow {text}: give the plain words a command starts with, such as --allow "npm test" or --allow "cd web '
                         '&& npm test". They end where a *, a variable, a pipe or another command would come.')
    if words[0].rpartition("/")[2] == "git" and (len(words) == 1 or words[1].startswith("-")):
        raise ValueError(f'--allow {text}: name the Git command you mean, such as --allow "git fetch".')
    went = (away for *_, away in _overnight_guard.runs(root, given, root) if away)
    if out := next((place for place in (folder, *went) if not _unattended.inside(root, place)), None):
        raise ValueError(f"--allow {text}: {out} is not in {root}, and a run works only there.")
    return given


def _asked(args: argparse.Namespace, root: Path, project: Path) -> dict[str, Any]:
    """Everything the user's approval covers. The same words here mean the same run."""
    host = args.host
    if args.sandbox and host != "claude":
        raise ValueError("--sandbox is Claude Code's; Codex always works in its own sandbox.")
    if args.network and host != "codex":
        raise ValueError("--network opens Codex's sandbox. For Claude Code, --allow the commands that need the network.")
    if not 0 < args.hours <= _overnight_cli.MOST_HOURS:
        raise ValueError(f"--hours takes up to {_overnight_cli.MOST_HOURS}.")
    if args.allow and host == "codex":
        raise ValueError("--allow is for Claude Code: Codex runs any command in its sandbox, and none outside it.")
    free, decisions = args.sandbox or host == "codex", _decision_policy.read(root)  # A sandbox holds whatever runs in it.
    found, others = _session.commands(root, project, decisions) if not free else ([], [])
    allowed = [_allowed(text, root, others) for text in args.allow]
    return {"project": project.relative_to(root).as_posix(), "branch": _branch(root, project), "host": host, "model": args.model,
            "each": args.each, "commands": [*allowed, *(argv for argv in found if argv not in allowed)] if not free else None,
            "outside": allowed if free else [], "sandbox": args.sandbox,
            "network": args.network, "hours": None if args.until else args.hours,
            "until": _until(args.until).isoformat(timespec="minutes") if args.until else None, "max_usd": args.max_usd,
            "max_tokens": args.max_tokens, "session_usd": args.session_usd if host == "claude" else None,
            "decisions": decisions}


def _again(args: argparse.Namespace, project: Path) -> list[str]:
    """This very command, to be run again."""
    given = [part for name, value in (("--host", args.host), ("--model", args.model), ("--until", args.until), ("--max-usd", args.max_usd),
                                      ("--max-tokens", args.max_tokens)) if value is not None for part in (name, f"{value}")]
    return command("overnight", "start", "--path", str(project), *given,
                   *(part for text in args.allow for part in ("--allow", text)),
                   *(["--hours", f"{args.hours:.15g}"] if args.hours != _overnight_cli.HOURS and not args.until else []),
                   *(["--session-usd", f"{args.session_usd:.15g}"] if args.session_usd != _overnight_cli.SESSION_USD else []),
                   *(["--each", args.each] if args.each != "unit" else []),
                   *(["--sandbox"] if args.sandbox else []), *(["--network"] if args.network else []))


def _said(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, stdin=subprocess.DEVNULL,
                          env=_headless.environment(os.environ), check=False)


def _account(host: str) -> str | None:
    """Who pays: None for the user's plan, else what is billed for every token. Raises where nobody is signed in."""
    program = _headless.program(host)
    if host == "codex":
        said = _said([program, "login", "status"])
        if said.returncode:
            raise ValueError("Codex is not signed in here: run `codex login` first.")
        if os.environ.get("CODEX_API_KEY"):
            return "CODEX_API_KEY, which Codex prefers to your plan"
        return "the API key Codex is signed in with" if "api key" in (said.stdout + said.stderr).lower() else None
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "ANTHROPIC_API_KEY, which Claude Code prefers to your plan"
    try:
        status = json.loads(_said([program, "auth", "status"]).stdout)
    except ValueError:
        return None  # An older version cannot tell; the first session does.
    if not status.get("loggedIn"):
        raise ValueError("Claude Code is not signed in here: run `claude auth login` first.")
    return None if status.get("subscriptionType") else f"your {status.get('authMethod') or 'API'} account"


def _check(root: Path, project: Path, folder: Path, asked: Mapping[str, Any]) -> str | None:
    """Refuse what cannot go well. Returns what is billed for the tokens, where that is not a plan."""
    if os.environ.get("CODEX_SANDBOX") or os.environ.get("SANDBOX_RUNTIME"):
        raise ValueError("This command itself runs in a sandbox, which its sessions could not leave: run it in a terminal of your own.")
    if _team.configured(root):
        raise ValueError("This repository has a team board, where work is claimed before it begins. A session that nobody watches can "
                         "claim nothing, so build here while you are there.")
    if other := _unattended.built_elsewhere(root, project):
        raise ValueError(f"A run is building this project already, in {other}: two would build the same units.")
    for unit in _projects.read_manifest(project, []).splits:
        if held := _parallel_marker.held(project / unit, str(root)):
            raise ValueError(f"Several agents are building {unit} at once: {held['next_action']}. A run can go on once their work is in.")
    last, changed = _unattended.load(folder), _tree.dirty(root, project)
    if bare := [name for name, known in _tree.exposed(root, _state.unsaved(last) if last else []).items() if not known]:
        raise ValueError(f"Git ignored {_wording.some(bare)} before the last run and does not now, so a session would commit that. Say in "
                         ".gitignore what stays out, or commit what does not, first.")
    if own := _state.of_the_user(root, folder, last, changed):
        doubt = " The last run was cut off, so some of that may be its work." if last and last["rounds"] and not last["ended"] else ""
        raise ValueError("Commit your own changes first, or put them where Git ignores them, since sessions commit what they find: "
                         f"{_wording.some(own)}.{doubt}")
    if last and changed:
        # A run that was cut off is closed first, which it can be only on its own branch.
        built, there = last["asked"], _overnight_branch.away(root, last, also_held=not last["ended"])
        if there or built["project"] != asked["project"]:
            raise ValueError(f"The last run left {_wording.some(changed)} unfinished, for {built['project']} on {built['branch']}. Go on "
                             f"with that first{f' after `{there.command}`' if there else ''}, or commit or delete it.")
    if lock := _tree.locked(root):
        raise ValueError(f"Git's own lock is there, so a run could commit nothing: {lock}. If no Git command is at work here, one was "
                         "cut off: delete that file.")
    if refused := _tree.unable(root):
        raise ValueError(f"A run commits what it builds, and Git can commit nothing here: {refused}")
    beside = _unattended.nested(root)
    for argv in asked["commands"] or asked["outside"]:
        reached = (_unattended.reaches_others(words, asked["decisions"]) for words, *_ in _overnight_guard.runs(root, argv, root, beside))
        if text := next(filter(None, reached), None):
            said, wide = _wording.pretty_command(argv), text != _wording.pretty_command(argv)
            raise ValueError(f"`{said}`{f' lets sessions run `{text}`, which' if wide else ''} reaches others, and what is published waits "
                             f"for you. {'Name the commands you mean. ' if wide else ''}To leave that to the agent, set "
                             '{"decisions": {"publishing": "decide"}} in .nicodeen/config.json.')
    paid = _account(asked["host"])
    cap = "max_usd" if asked["host"] == "claude" else "max_tokens"
    if paid and not asked[cap]:
        raise ValueError(f"This run would be billed to {paid}: say the most it may use with --{cap.replace('_', '-')}.")
    if asked["host"] == "codex" and asked["max_usd"]:
        raise ValueError("Codex does not say what a session costs: use --max-tokens instead of --max-usd.")
    return paid


def _notes(root: Path, asked: Mapping[str, Any], paid: str | None, units: list[str]) -> list[str]:
    """What the user would want to know before they go to sleep."""
    commands, notes = asked["commands"], []
    if commands is not None:
        if not commands:
            notes.append('No check was found in this project. Without one, sessions cannot run tests: add it, such as --allow "npm test".')
        for words in (_words.in_folder(argv)[1] for argv in commands):
            if _unattended.anything(words):
                notes.append(f"`{_wording.pretty_command(words)}` can run anything, so allowing it allows everything.")
        for argv in commands:
            if (inner := _words.in_folder(argv)[0]) and not (root / inner).is_dir():
                notes.append(f"There is no folder {inner} here yet, which {_unattended.listed([argv])} is for.")
        others = [argv for argv in _session.commands(root, root / asked["project"], asked["decisions"])[1] if argv not in commands]
        if others:
            more = f" and {len(others) - SHOWN} more" if len(others) > SHOWN else ""
            notes.append(f"Sessions may not run {_unattended.listed(others[:SHOWN])}{more}. If a unit needs one, add it with --allow.")
        if not any(INSTALLS.intersection(argv) for argv in commands):
            notes.append('Sessions cannot install packages. If a unit needs new ones, add that, such as --allow "npm install".')
        notes.append("Tests run code that the agent wrote, and nothing here limits what that does. --sandbox would.")
        notes.append("Commands that your own Claude Code settings allow do not count here: name what a unit needs with --allow.")
    beside = _unattended.nested(root)
    for unit in units:
        if (target := _debugging.recorded_target(root / asked["project"] / unit)) and not _unattended.inside(root, target, beside):
            notes.append(f"{unit} was set up for {target}, and sessions work only in {root}. Set it up here first: `implement-setup` with "
                         "its --sections-dir, and as --target-dir the folder that holds its code.")
    if asked["sandbox"] and (out := _session.let_out(root)):
        notes.append(f"Your own Claude Code settings let more out of the sandbox: {_wording.some(out)}.")
    if asked["host"] == "codex":
        notes.append("Codex runs without your config.toml, so its own default model works unless you name one with --model.")
    taken, left = _copies.ignored(root, _tree.own(root, root / asked["project"]))
    if taken:
        notes.append(f"Git ignores {_wording.plural(len(taken), 'file')} that it could not bring back: {', '.join(taken[:3])}"
                     f"{', …' if len(taken) > 3 else ''}. The run keeps a copy from before it starts.")
    if left:
        notes.append(f"Git ignores these too, and the run cannot copy them: {', '.join(f'{name} ({why})' for name, why in left.items())}. "
                     "Copy what you need yourself first.")
    if _tree.signed(root):
        notes.append("Commits are signed here, so your key has to stay unlocked until it ends.")
    if asked["network"]:
        notes.append("With --network, only its instructions keep a session from publishing something.")
    if paid:
        notes.append(f"Every token is billed to {paid}.")
    elif asked["host"] == "claude":
        notes.append("It waits when your plan's usage runs out" + (
            ", and goes on after the reset. It never goes on with paid usage credits." if asked["decisions"]["money"] != "decide" else
            ", unless your account goes on with usage credits: your policy leaves money to the agent."))
    else:
        notes.append("It waits when your plan's usage runs out, and goes on after the reset. Codex does not say when it uses paid credits.")
    notes.append("The computer stays awake by itself, but needs its power supply and an open lid.")
    reach = "nothing keeps Codex from changing" if asked["host"] == "codex" else "a command it may run, such as a formatter, can change"
    notes.append(f"Until it ends, work in another copy of the project, outside this folder, since {reach} what lies in it. Ask, answer and "
                 f"stop here, in {root}.")
    return notes


def _ends(asked: Mapping[str, Any], paid: str | None) -> list[str]:
    ends = datetime.fromisoformat(asked["until"]) if asked["until"] else datetime.now() + timedelta(hours=asked["hours"])
    limits = [f"at {_wording.when(ends.astimezone())}", "when everything is built, or waits for your answer"]
    if asked["max_usd"]:
        limits.append(f"after {asked['max_usd']:g} dollars" + ("" if paid else " at list price, which your plan does not charge"))
    if asked["max_tokens"]:
        limits.append(f"after {asked['max_tokens']:,} tokens, counted when a session ends, so the last one can go past that")
    if asked["session_usd"]:
        limits.append(f"one session ends at {asked['session_usd']:g} dollars at list price, and a fresh one goes on")
    return limits


def _preview(root: Path, project: Path, folder: Path, asked: dict[str, Any], paid: str | None, next_command: str,
             given: str | None) -> dict[str, Any]:
    rows, step = _ledger.project_ledger(project)["ledger"]["units"], _units.choose(project)
    if step.done:
        raise ValueError(f"There is nothing to build now: {step.action}.")
    left = [row["unit"] for row in rows if row["state"] not in ("done", "waiting") and not row.get("finished")]
    here = _tree.tip(root)[0]
    may = [f"change files in {root}, and commit on {asked['branch']}" + ("" if here == asked["branch"] else f", a new branch from {here}")]
    if asked["commands"]:
        may.append(f"run {_unattended.listed(asked['commands'])}, with any arguments")
    elif asked["commands"] is None:
        may.append("run any command in a sandbox, which writes only in this checkout and in temporary folders"
                   + ("" if asked["network"] else ", and reaches no network"))
    if asked["outside"]:
        may.append(f"run outside that sandbox: {_unattended.listed(asked['outside'])}, with any arguments")
    last = _unattended.load(folder)
    error = ("Nothing has started yet." if not given else
             "That approval is for something else: what the run may do changed since, or the code is mistyped.")
    return {"success": False, "error_code": APPROVAL, "error": error, "project": str(project), "host": asked["host"],
            "next_action": "show the user all of this, and run next_command once they agree to it",
            "units_left": left, "first_step": step.action, "may": may, "policy": _decision_policy.described(asked["decisions"]),
            "never": ["answer a question for you, change your brief or .nicodeen/config.json, rewrite commits or leave the branch",
                      *(["push, release, deploy or publish"] if _unattended.refused(asked["decisions"]) else [])],
            "ends": _ends(asked, paid), "notes": _notes(root, asked, paid, left),
            **({"changed_since_last_run": changed} if last and (changed := _changed(last["asked"], asked)) else {}),
            "session_command": _session.shown(asked, root, folder), "next_command": next_command}


def _changed(before: Mapping[str, Any], now: Mapping[str, Any]) -> list[str]:
    """What this run may do that the last one could not, or the other way round."""
    old, new = ([_wording.pretty_command(argv) for argv in asked["commands"] or []] for asked in (before, now))
    topics = _decision_policy.about(now["decisions"])
    return [*(f"{topics[topic]}: it {_decision_policy.LEVELS[level]}" for topic, level in now["decisions"].items()
              if before["decisions"].get(topic) != level),
            *(f"now allowed: {text}" for text in new if text not in old),
            *(f"no longer allowed: {text}" for text in old if text not in new)]


def start(args: argparse.Namespace) -> dict[str, Any]:
    root, project = place(args.path)
    folder = _unattended.folder(root)
    if _unattended.running(root):
        raise ValueError("A run is going on here already: `overnight report` shows it, `overnight stop` ends it.")
    args.host = args.host or _host()  # Named in the command it prints, which may be typed elsewhere.
    again, given, last = _again(args, project), (args.approve or "").lower(), _unattended.load(folder)
    # A run that was cut off goes on until its own end under what was approved for it, whatever its sessions wrote since.
    cut_off = (last is not None and not last["ended"] and last["ends"] > time.time()
               and last["command"][2:] == [*again[2:], "--approve", given])
    asked = last["asked"] if last and cut_off else _asked(args, root, project)
    paid = _check(root, project, folder, asked)
    digest = _mutable_inputs.digest({**asked, "billed_to": paid})  # A yes to what the plan pays for is none to a bill.
    if given != digest:
        return _preview(root, project, folder, asked, paid, _wording.shell_command([*again, "--approve", digest]), args.approve)
    if last and not last["ended"] and not cut_off:
        _overnight_run.close(root, folder, last)
    if _tree.tip(root)[0] != asked["branch"]:
        if _provenance.commit_id(root, f"refs/heads/{asked['branch']}"):
            raise ValueError(f"This run commits on {asked['branch']}: `git switch {asked['branch']}` first.")
        _provenance.git(root, "switch", "--quiet", "--create", asked["branch"])
    # What the user wrote in the project's folder is safe from here on, and a hook that refuses commits says so while they are there.
    if not cut_off and (refused := _tree.commit(root, f"docs: keep {project.name} as it was before the run", project)):
        raise ValueError(f"A run commits what it builds, and Git refuses that here: {refused}")
    ends = datetime.fromisoformat(asked["until"]).timestamp() if asked["until"] else time.time() + args.hours * 3600
    if args.foreground:
        end = _overnight_run.go(root, project, asked, digest, ends, paid, [*again, "--approve", digest])
        return _over(project, end.how, end.said)
    return _detach(root, project, folder, digest, ["--pretty", *again[2:], "--approve", digest, "--foreground"])


def _report(project: Path) -> str:
    return _wording.shell_command(command("--pretty", "overnight", "report", "--path", str(project)))


def _over(project: Path, how: str, said: str) -> dict[str, Any]:
    return {"success": how != "error", "ended": how, "said": said, "next_command": _report(project)}


def _mark(state: dict[str, Any] | None) -> tuple[Any, ...]:
    """What tells one run from another, also in a container, which gives every run the same pid."""
    return (state.get("pid"), state["started_at"]) if state else ()


def _detach(root: Path, project: Path, folder: Path, digest: str, argv: list[str]) -> dict[str, Any]:
    """Start the run as a process of its own, which outlives this command, its terminal and the agent that ran it."""
    folder.mkdir(parents=True, exist_ok=True)
    path, last = folder / _overnight_run.LOG, _mark(_unattended.load(folder))
    with path.open("wb") as log:
        process = _headless.spawn([sys.executable, str(CLI_PATH), *argv], root, _headless.environment(os.environ),
                                  subprocess.DEVNULL, log, log)
    until = time.monotonic() + STARTING
    while True:
        gone, state = process.poll() is not None, _unattended.load(folder)  # In this order, or its last words could be missed.
        if state and state["approved"] == digest:
            if state["ended"] and _mark(state) != last:  # One with little to do can be over at once, or have to end the last one first.
                return {**_over(project, state["ended"]["how"], state["ended"]["said"]), "started": True}
            if not state["ended"] and _unattended.running(root):
                break
        if gone or time.monotonic() > until:
            said = path.read_text(encoding="utf-8", errors="replace").strip()[-1000:] or "it said nothing"
            process.terminate()  # A run that begins once this has failed would work without anyone knowing.
            raise ValueError(f"The run did not begin{'' if gone else f' within {STARTING} seconds'}: {said}")
        time.sleep(.1)
    return {"success": True, "started": True, "log": str(path), "ends": _wording.when(datetime.fromtimestamp(state["ends"]).astimezone()),
            "next_action": "leave it to work: it goes on when this session or terminal closes",
            "report_command": _report(project),
            "stop_command": _wording.shell_command(command("overnight", "stop", "--path", str(project)))}


def stop(args: argparse.Namespace) -> dict[str, Any]:
    root, project = place(args.path)
    folder = _unattended.folder(root)
    state = _unattended.load(folder)
    if state and not state["ended"] and root / state["asked"]["project"] != project:
        raise ValueError(f"The run here builds {root / state['asked']['project']}: name that one with --path, or none.")
    if not _unattended.running(root):
        session = _unattended.session_folder(folder, len(state["rounds"])) if state and state["rounds"] else None
        if session and _headless.running(session):  # The runner was killed, and its last session went on alone.
            _headless.stop(session)
            return {"success": True, "stopped": True, "next_command": _report(project)}
        other = _unattended.built_elsewhere(root, project)
        return {"success": True, "stopped": False, "next_action": "nothing to stop: no run is going on here" + (
            f". One builds this project in {other}: stop it with --path for that folder" if other else "")}
    _storage.write_json(folder / _overnight_run.STOP, {"after_session": args.after_session})
    if args.after_session:
        return {"success": True, "stopped": False, "next_action": "the run ends once its current session is done"}
    until = time.monotonic() + 2 * STARTING
    while _unattended.running(root):
        if time.monotonic() > until:
            raise ValueError(f"The run has not ended yet: see {folder / _overnight_run.LOG}.")
        time.sleep(.2)
    return {"success": True, "stopped": True, "next_command": _report(project)}


def _text(payload: dict[str, Any]) -> list[str]:
    if payload.get("error_code") != APPROVAL:
        if not payload["success"]:
            return [f"Error: {payload.get('error') or payload.get('said')}"]
        said = (("ended", "Ended"), ("said", "Why"), ("ends", "Started. It ends at the latest at"), ("next_action", "Next"),
                ("next_command", "Next"), ("report_command", "See how it goes"), ("stop_command", "Stop it"))
        return [f"{label}: {payload[key]}" for key, label in said if payload.get(key)]
    host = _headless.HOSTS[payload["host"]]
    lines = [f"Build {payload['project']} with {host} while nobody watches: {_wording.plural(len(payload['units_left']), 'unit')} left "
             f"({', '.join(payload['units_left']) or 'none'})", f"First: {payload['first_step']}"]
    for key, title in (("may", "It may"), ("policy", "On questions, it"), ("never", "It may not"), ("ends", "It ends"),
                       ("notes", "Good to know"), ("changed_since_last_run", "New since the last run")):
        if payload.get(key):
            lines += ["", title, *(f"  - {line}" for line in payload[key])]
    return [*lines, "", "The first session is this command, and each later one has its own prompt", f"  {payload['session_command']}", "",
            f"{payload['error']} If you agree to all of this, start it with:", f"  {payload['next_command']}"]


def run(args: argparse.Namespace) -> int:
    try:
        payload = start(args) if args.overnight_action == "start" else stop(args)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        payload = {"success": False, "error": str(exc)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=_text)
