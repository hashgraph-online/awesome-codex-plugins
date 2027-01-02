"""The commands that change a parallel build: `run`, `start`, `resume`, `merge` and `stop`."""

from __future__ import annotations

import argparse
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
import time
from typing import Any

from ..core import output as _output
from ..core import wording as _wording
from ..core.command_args import command
from . import parallel_build as _build
from . import parallel_choice as _choice
from . import parallel_cleanup as _cleanup
from . import parallel_collisions as _collisions
from . import parallel_hosts as _hosts
from . import parallel_ledger as _ledger
from . import parallel_marker as _marker
from . import parallel_merge as _merge
from . import parallel_packet as _packet
from . import parallel_view as _view
from . import parallel_worker as _worker

STOP_SECONDS = 30  # For the command that builds to end. A merge or a hand-out takes it longer.
OPTIONS = ("target_dir", "workers", "share", "apart", "setup", "worktrees", "host", "model", "minutes", "tries", "timeout")


def _literal(args: argparse.Namespace) -> list[str]:
    """The words after --, which go to the host as they are."""
    more = getattr(args, "more", None) or []
    if more and more[0] != "--":
        raise ValueError(f"{more[0]} is no option of this command. Options for the host itself come after --.")
    return more[1:]


def _models(names: list[str], hosts: list[str]) -> dict[str, str]:
    """The model for each host, from `sonnet` for the only one or `codex=gpt-6.2` for one of several."""
    found = {}
    for name in names:
        host, given, model = name.partition("=")
        if not given or host not in _hosts.HOSTS:
            if len(hosts) != 1:
                raise ValueError(f"Say whose model {name} is, as in --model {(hosts or _hosts.HOSTS)[0]}={name}.")
            host, model = hosts[0], name
        found[host] = model
    return found


def _keep(run: _ledger.Run, args: argparse.Namespace) -> list[str]:
    """Save what a command was told, so that the next one needs only the plan's name. What to say about it."""
    given = {name: value for name in OPTIONS if (value := getattr(args, name, None))}
    given |= {name: [Path(path).as_posix() for path in given[name]] for name in ("share", "apart") if name in given}
    _choice.refuse_both(given.get("share", []), given.get("apart", []))
    words, notes, saved_hosts = _literal(args), [], run.options.get("host") or []
    hosts = given.get("host") or saved_hosts
    for host in hosts:
        _hosts.installed(host)
    if words:
        if len(hosts) != 1:
            raise ValueError("What comes after -- is for one host: name it with --host, and no other.")
        if len(saved_hosts) > 1 and hosts[0] in saved_hosts:  # The name only says whose words these are.
            del given["host"]
            notes.append(f"What comes after -- is for {_hosts.NAMES[hosts[0]]}. {' and '.join(_hosts.NAMES[host] for host in saved_hosts)} go on taking turns.")
    if "model" in given:
        given["model"] = run.options.get("model", {}) | _models(given["model"], hosts)
    with _ledger.edit(run) as saved:
        new = {name: given.pop(name, []) for name in ("share", "apart")}
        old = {name: saved.options.get(name, []) for name in new}
        for name, other in (("share", "apart"), ("apart", "share")):  # Each command adds to these. What it says of a file goes before what one said earlier.
            if new[name] or old[name]:
                said = _collisions.said(Path(run.target), new[other], old[name])
                stays = [path for path in old[name] if not any(_collisions._closest(said.share, form) for form in said.apart[path])]
                saved.options[name] = list(dict.fromkeys([*stays, *new[name]]))
        saved.options |= given
        for worker in saved.open_workers if "host" in given else []:
            worker.given_to = ""
        if words and " ".join(words) not in " ".join(kept := saved.options.setdefault("more", {}).get(hosts[0], [])):
            saved.options["more"][hosts[0]] = [*kept, *words]
        saved.root, saved.target = run.root, run.target
    return notes


def _try_again(run: _ledger.Run, workers: list[_ledger.Worker], *, launch: bool = False) -> None:
    """Let what waits for the coordinator have another go: they may have repaired it, or settled it in another way than by a command."""
    names = {worker.section for worker in workers}
    with _ledger.edit(run) as saved:
        for worker in saved.open_workers:
            if worker.section in names:
                # Only an explicit launch or resume can start a handout held at a usage limit.
                if not worker.trouble.get("theirs") and (launch or worker.trouble.get("kind") != _view.LIMIT):
                    worker.trouble = {}
                worker.checked = "" if worker.found else worker.checked  # Then it is looked at again.


def run(args: argparse.Namespace) -> int:
    """Build with headless agents until everything is in or somebody has to decide."""
    with ExitStack() as holds:
        with _ledger.coordinate(args, seconds=max(_ledger.LONGEST, 60 * args.wait) if args.wait is not None else float("inf")) as found:
            notes = _keep(found, args)
            _try_again(found, found.open_workers)
            with _ledger.edit(found) as saved:
                saved.failed, saved.options["wait"], saved.by_hand = {}, args.wait, False
                if not any(_view.stage(saved, worker).now in _view.TAKEN for worker in saved.open_workers):
                    for worker in saved.open_workers:  # Nobody is at work, so this is about those that had stopped.
                        worker.gone_on = len(worker.attempts)
            (found.folder / _build.STOP).unlink(missing_ok=True)
            first = _ledger.take(found, holds)
            build = _build.Build(found, args)
            build.notes += notes
            for host in build.hosts:
                _hosts.installed(host)
            if not first:  # The command that builds goes on with what this one said.
                return build.answer("works", holds)
        return build.go(args.wait, holds)


def start(args: argparse.Namespace) -> int:
    """Hand out what can go on now, and say how each worker starts, or start them."""
    with _ledger.coordinate(args) as found:
        notes = _keep(found, args)
        with _ledger.edit(found) as saved:
            saved.failed, saved.by_hand = {}, not args.launch and not _ledger.builder(found)
        waiting = [worker for worker in found.open_workers if worker.found]
        _try_again(found, found.open_workers, launch=args.launch)
        build = _build.Build(found, args)
        settled = [worker.section for worker in waiting if build.look(worker).now in {_view.READY, _view.IN}]  # By what this command says, such as --share.
        build.notes += [*notes, *([f"Nothing is open any more on {_choice.listed(settled)}."] if settled else [])]
        hosts = build.hosts  # Before anything is handed out, as nobody may have named one, and nothing tells which one this is.
        for host in hosts if args.launch else []:
            _hosts.installed(host)
        # Handed out by a command that ended too early, or with words that nobody used yet.
        silent = [worker for worker in found.open_workers if not worker.attempts or not worker.attempts[-1].folder and _worker.pulse(found, worker).now == _worker.NONE]
        rows, failed = [], {}
        for worker in [*silent, *build.hand_out(build.stages())]:
            if args.launch:
                why = build.launch_handout(worker)
                rows, failed = (rows, failed | {worker.section: why}) if why else ([*rows, {"section": worker.section, "worktree": worker.worktree}], failed)
            else:
                host = build.host(worker) if not worker.attempts else worker.attempts[-1].host
                again = {"handed_out_at": f"{datetime.fromisoformat(worker.attempts[-1].started_at).astimezone():%H:%M}"} if worker.attempts else {}
                if not again:
                    _worker.by_hand(found, worker, host, _worker.FIRST, build.chosen(worker, host)["model"])
                rows.append(build.words(worker, host) | again)
        stages = build.stages()
        if rows and not args.launch:
            build.notes.append(f"An agent that starts others gives each one its sentence. Claude Code first needs: /add-dir {_packet.base(found)}")
        failed |= {name: why for name, why in (found.failed | build.unseen).items()}
        if not rows and not failed:
            build.notes.append("Nothing more can be handed out now.")
        return _output.print_json({
            "success": not failed, "headline": build.headline(stages), "start": rows,
            "not_in": {item.section: item.text for item in build.next(stages)[1]} | failed, "notes": build.notes,
            **({"next_command": _view.go_on(found)} if args.launch else
               {"next_action": "Once they report, bring their work in, and start the next ones.", "next_command": _say(found, "merge")})},
            1 if failed else 0, text=_view.text)


def _say(found: _ledger.Run, action: str, *words: str) -> str:
    return _wording.shell_command(command("parallel", action, *found.flags, *words))


def resume(args: argparse.Namespace) -> int:
    """Go on with a section that stopped, went wrong or asked something."""
    with _ledger.coordinate(args) as found:
        build, worker = _build.Build(found, args), found.worker(args.section)
        now = build.look(worker)
        if now.now == _view.IN:
            raise ValueError(f"{worker.section} is in already.")
        words = _literal(args)
        if now.now in _view.AT_WORK:
            if words or args.say or args.host or args.model or args.minutes or args.fresh:  # It hears of nothing before it ends.
                raise ValueError(f"{worker.section} is being built. Stop it first: {_say(found, 'stop', '--section', worker.section)}")
            return _output.print_json({"success": True, "headline": build.headline(stages := build.stages()), "notes": [f"{worker.section} is being built already."],
                                       **build.after(stages)}, text=_view.text)
        opens = [*now.open, *([f"The coordinator says: {args.say}"] if args.say else [])] or ["Go on from what is in your folder."]
        host, headless = (args.host or [""])[0], bool(worker.attempts and worker.attempts[-1].folder)
        if host:
            _hosts.installed(host)
        whose, rows, why = host or build.whose(worker), [], ""
        models = _models(args.model or [], [whose])
        if others := [other for other in models if other != whose]:
            raise ValueError(f"{_hosts.NAMES[whose]} goes on with {worker.section}. To give it to {_hosts.NAMES[others[0]]}, add --host {others[0]}.")
        given = {"model": models.get(whose), "minutes": args.minutes, "more": [*worker.own.get(whose, {}).get("more", []), *words]}
        if any(given.values()):
            _ledger.change(found, worker.section, own={**worker.own, whose: worker.own.get(whose, {}) | {name: value for name, value in given.items() if value}})
        if host:
            _ledger.change(found, worker.section, given_to=host)
        if headless or args.launch or (host or args.fresh) and not found.by_hand:
            why = build.send(worker, _worker.ASKED, opens, host=whose, fresh=args.fresh or not headless)
        else:
            build.prepare(worker, opens)
            _worker.by_hand(found, worker, whose, _worker.ASKED, build.chosen(worker, whose)["model"])
            rows.append(build.words(worker, whose))
        stages = build.stages()
        return _output.print_json({"success": not why, "headline": build.headline(stages), "start": rows, **({"not_in": {worker.section: why}} if why else {}),
                                   **build.after(stages)}, 1 if why else 0, text=_view.text)


def merge(args: argparse.Namespace) -> int:
    """Check the sections whose agents ended, and bring in each one with nothing open."""
    with _ledger.coordinate(args) as found:
        if args.timeout:
            with _ledger.edit(found) as saved:
                saved.options["timeout"] = args.timeout
        build = _build.Build(found, args)
        chosen = [found.worker(args.section)] if args.section else sorted(found.open_workers, key=build.first, reverse=True)
        _try_again(found, chosen)
        review = ["--review-status", args.review_status, *(word for name in args.review_artifact for word in ("--review-artifact", name)),
                  *(word for name in args.review_model for word in ("--review-model", name))] if args.review_status else _merge.DEFERRED
        left = {}
        for worker in chosen:
            now, why = build.look(worker), ""
            if now.now == _view.READY and not args.section:
                now = build.stages()[worker.section]  # What the others do may hold it back.
            if now.now == _view.READY or now.kind == _view.REVIEW and args.review_status:
                with build.apart(worker):
                    why = build.bring_in(worker, review, args.red_waiver)
                now = _view.stage(found, worker)
            if now.now != _view.IN:
                left[worker.section] = why or now.says or "; ".join(now.open) or ("its agent is still at work" if now.now in _view.AT_WORK else now.now)
        stages = build.stages()
        open_ = [name for name in left if name in stages and (args.section or stages[name].now not in _view.TAKEN)]
        decide = build.decisions(stages)
        return _output.print_json({
            "success": not open_, "headline": build.headline(stages), "came_in": build.came_in, **({"not_in": left} if left else {}),
            **({"decide": decide} if decide else {}), "notes": build.notes,
            **(build.after(stages, bool(decide)) if not found.by_hand or not build.work.tasks else {"next_command": _say(found, "start")})},
            1 if open_ else 0, text=_view.text)


def stop(args: argparse.Namespace) -> int:
    """End agents and keep what they did, also when their sections are given up."""
    what, target = _ledger.named(args)
    _ledger.refuse_worker(target)
    if (found := _ledger.find(what, target)) is None:
        raise ValueError(f"No section of {what.name} is handed out.")
    ended, left, notes = [], {}, []
    until = time.monotonic() + STOP_SECONDS
    while True:
        if not args.section:
            (found.folder / _build.STOP).touch()  # First: else the command that builds it would start them again.
        for worker in [found.worker(args.section)] if args.section else found.open_workers:
            if (now := _worker.pulse(found, worker)).at_work or now.now == _worker.NONE and worker.attempts:
                if why := _worker.stop(found, worker):
                    left[worker.section] = why
                elif worker.section not in ended:
                    ended.append(worker.section)
                    notes += [] if worker.attempts[-1].folder else [f"{worker.section}: somebody else started its agent. End it there too, if it still works."]
        busy = not args.section and _marker.busy(found.folder)
        if not busy or time.monotonic() > until:
            break
        time.sleep(_build.POLL_SECONDS)
        found = _ledger.find(what, target) or found  # It may have begun to start one more agent.
    if args.section and not ended and not left:
        notes.append(f"No agent is at work on {found.worker(args.section).section}.")
    if busy:
        notes.append("The command that builds it ends once the merge or the hand-out that it is in is over. It starts no agent any more.")
    answer: dict[str, Any] = {"success": not left, "stopped": ended, "not_in": left, "notes": notes}
    if args.give_up and busy:
        answer |= {"success": False, "next_action": "Give the sections up once it has ended:", "next_command": _say(found, "stop", "--give-up")}
    elif args.give_up and not left:
        with _ledger.coordinate(args) as run:
            for worker in [run.worker(args.section)] if args.section else run.open_workers:
                _merge.settle(run, worker)
                if worker.open and (stays := _cleanup.give_up(run, worker)):
                    left[worker.section] = stays
            answer["next_action"] = (f"{other} hands it out anew." if (other := _ledger.builder(run)) else
                                     "These sections are free again: build them here one after the other, or hand them out anew with parallel run.")
    else:
        answer |= {"next_action": f"Their files stay as they are. This {'shows how each one' if (each := found.by_hand and not args.section) else ''} goes on{'' if each else ' with them'}:",
                   "next_command": _say(found, "resume", "--section", args.section) if args.section else _say(found, "status") if each else _view.go_on(found)}
    return _output.print_json(answer, 0 if answer["success"] else 1, text=_view.text)
