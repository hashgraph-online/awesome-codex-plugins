"""What a session that nobody watches may do through the helper: only what the user approved before it started."""
from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from itertools import dropwhile, pairwise, takewhile
from operator import eq
import os
from pathlib import Path
import re
import tempfile
from typing import Any

from ..core import headless as _headless
from ..core import policy as _policy
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..core import wording as _wording
from ..guard import shell_paths as _shell_paths
from . import overnight_words as _words

MARKER = "NICODEEN_UNATTENDED"  # In the environment of a run's sessions: the run's folder.
APPROVED = "approved.json"  # There: the policy, and the commands a session may give the helper to run, or null for any.
LOOK = .5  # Seconds: another look at the same lock is over long before.
# Names that say what they do to others or to data, as in `deploy:test`, `reset-test-db`, `DEPLOY` or `dockerPush`, by whose decision
# that is. But `assembleRelease` only builds one.
UNSAFE = {topic: re.compile(rf"(?:^|[\s,;:./_-])(?:(?:{names})(?=[A-Z])|(?i:{names}{more})(?:$|[\s,;:./_\[(-]))"
                            rf"|(?<=[a-z\d])(?:{names.title()})(?![a-z])")
          for topic, names, more in (("publishing", "deploy|publish|upload|push", "|release"),
                                     ("data", "reset|drop|wipe|purge|destroy", ""))}
# These only sound like it, as in many projects: a way to build or test, tables for a database, files for this computer, and a test.
HARMLESS = re.compile(r"^(?:build|test)[:_-](?!\S*(?:(?<=[:_-])and[:_-]|push))\S*|\bdb[:_-]push\b|\bvendor:publish\b"
                      r"|\btestOnly .*|\bpublish(?:Local|M2|\w*ToMavenLocal)\b|\b[A-Z]\w*Tests?\b|\S*[._-](?:test|spec|cy)\.\w+$")
FILE = re.compile(r"\.\w+(?:::|$)")
# The words of a program that say so themselves, as in `convex deploy`, `db reset` or `hosting:channel:deploy`.
ACTS = re.compile(r"(?:\S+:)?(?:(?:deploy|publish|upload)(?:[:_-]\S+)?|release|reset|drop|wipe|purge|destroy)")
# Options that have a build publish what it made, unless they say not to. Docker's `--publish` opens a port.
SENDS = re.compile(r"--(?:push|publish(?:Image)?)(?![= ](?:false|never|(?<=--publish[= ])\[?\d\S*)(?: |$))[= ].*|-p (?:always|onTag\w*)"
                   r"|(?:-o|--output|--cache-to)[= ]\S*type=registry\b.*|\S*(?:push|publish)=true\b.*")
# The words that make a command a check or a build. A script or program can have one among others, as in `test:unit`.
CHECKS = re.compile(r"(?:^|[/:_-])(?:test|lint|typecheck|check|types|build|compile|format|fmt|codegen|vet|clippy)(?:$|[:_-]|\.\w+$)"
                    r"|(?:^|/)(?:pytest|unittest|nextest|jest|vitest|cypress|mocha|ava|rspec|phpunit|ctest|tsc|eslint|prettier|biome|ruff"
                    r"|mypy|pyright|rubocop|pre-commit)$")
# What reaches others. The user's own settings may allow some of it for the hours when they are there.
PUBLISHING = ("git push", "gh pr", "gh release", "gh issue", "gh workflow", "gh api", "glab mr", "npm publish", "npm unpublish",
              "pnpm publish", "yarn publish", "yarn npm publish", "bun publish", "cargo publish", "uv publish", "poetry publish",
              "twine upload", "hatch publish", "flit publish", "pdm publish", "rye publish", "rush publish", "lerna publish",
              "lerna version", "gem push", "mix hex.publish", "dotnet nuget push", "docker push", "docker buildx imagetools create",
              "podman push", "vercel", "netlify", "wrangler", "firebase deploy", "fly deploy", "flyctl deploy", "eas submit",
              "eas update", "amplify push", "supabase db push", "mkdocs gh-deploy", "kubectl", "helm", "terraform", "tofu")
# Programs whose arguments are all tasks: `make test deploy` does both. The first of them hand on to a task what stands behind `--`.
HAND_ON = ("turbo", "nx", "task", "nox", "tox")
TASKS = (*HAND_ON, "make", "gradle", "gradlew", "mvn", "mvnw", "rake", "just", "sbt", "fastlane", "npm-run-all", "run-s", "run-p")
TASKED = ("git", "docker", "podman", "nx")  # These take one, as their first word. Nx takes several behind two of its own.
SEVERAL = (["run-many"], ["affected"])
MANAGERS = ("pnpm", "yarn", "bun", "deno", "composer")  # These run a script or a program by its name alone.
RUNS = ("run", "run-script", "exec", "dlx", "x", "develop", "xtask")  # Behind these stands what is run, and behind the next ones too.
SCRIPTED = ("sh", "bash", "zsh", "fish", "python", "node", "tsx", "ts-node", "zx", "ruby", "perl", "php")
RUNNERS = (*RUNS, *SCRIPTED, "npx", "bunx", "pnpx", "uvx", "corepack", "env", "cross-env", "env-cmd", "dotenv", "dotenvx", "time", "nice",
           "sudo")
# Their `run` takes any program, and not only what the project gives a name, as that of npm does.
ANY = ("yarn", "bun", "deno", "uv", "poetry", "pdm", "pipenv", "hatch", "doppler", "dotenvx", "docker", "compose", "podman")
OPEN = {*ANY, *RUNNERS, "npm", "pnpm", "mise", "xargs", "ssh", "eval"} - {"run", "run-script", "xtask"}
CODE = re.compile(r"-\w*[cen]|-p|--(?:eval|print|test|check)")  # With these, a script is given as it stands, or only looked at.
LEADS = ("workspaces", "foreach", "tool", "compose", "image", "manifest", "plugin", "stack")  # They come before the task.
# Options whose value says how or where a task runs or what it is about, and never which it is: with any program, and with some.
ABOUT = re.compile(r"\S* (?:-tags|--(?:config(?:uration)?|cwd|dir|directory|exclude|file|filter|from|include|mode|package|prefix|profile"
                   r"|project|scope|tests|variant|workspace))"
                   r"|(?:npm|pnpm|poetry|make) -C|npm -w|(?:pnpm|turbo) -F|yarn workspace|nx (?:-[cp]|--projects)|(?:dotnet|swift) -c"
                   r"|(?:docker|just|make|rake) -f|mvnw? (?:-pl|-rf|--projects)|gradlew? (?:-[px]|--project-dir)")
IN_ONE = re.compile(r"(-[est])=?(\w.+)|(--(?:targets?|sessions?))=(.+)|(docker)-(compose)")  # Here one word is two, and the second a task.
# What stands before a task in its own word.
PROJECT = {"nx": "[^:]+:", "turbo": ".*#", "gradle": ".*:", "gradlew": ".*:", "sbt": r"\++|[^ /]+/"}
VERSION_OF = re.compile(r"(?:(?<=\w)-cli|(?<=python)[\d.]+)?(?:(?<=.)@.*)?$")  # What a package adds to its program's name.
KNOWN = {*MANAGERS, *TASKS, *TASKED, "npm", "poetry", "dotnet", "swift"}  # The programs that these speak of.
CONTAINED = re.compile(r"-[diqtPT]*[^-diqtPT]|--(?!(?:build|detach|init|interactive|no-\S+|oom-kill-disable|privileged|publish-all|quiet\S*"
                       r"|read-only|remove-orphans|rm|service-ports|sig-proxy|tty|use-\S+)$)[^=]+")  # For a container, with a value.
# What a command may not set for itself: the mark of its run, and where a program, a folder or a temporary file is looked for.
STEERS = re.compile(rf"{MARKER}|PATH|CDPATH|TMPDIR|TE?MP|(?:LD|DYLD)_\w+", re.I)
# The options that say where a command works, and what it writes, clears away or writes beside. What it only reads has other names.
PLACES = ("target_dir", "planning_dir", "project_dir", "path", "file", "sections_dir", "examples_dir", "staging", "implementation_root",
          "out", "output", "output_dir", "predicate_output", "export", "bundle", "retry_of")
# These only look, and write at most a report into the plan they name: the helper starts them itself, some in its own folder.
GATES = _policy.LOCAL_GATE_COMMANDS | {"gate-batch", "implementation-drift", "patch-scope", "report"}
STATE, ROUNDS = "run.json", "rounds"  # There too: how far the run is, and a folder for each of its sessions.
VERSION = 1  # Of that state.
# A word that only a shell will know, at its worst: a task that waits for the user, an option that sends or starts something, what one
# takes, and SQL.
AT_WORST = ("deploy", "reset", "--push", "-exec", "type=registry", "DROP TABLE x")
IN_FULL = "write each name in full: a pattern, a variable or `$(…)` can stand for more than what was approved"
ANSWERS = "answers"  # And what the user answered while a session ran, which the runner takes in after it.


def folder(target: Path) -> Path:
    """Where a run over this checkout keeps its state: in Git's own folder, which both hosts keep a session from changing."""
    said = _storage.git(["rev-parse", "--absolute-git-dir"], target)
    if said.returncode:
        raise ValueError(f"{target} is not in a Git checkout.")
    return Path(said.stdout.removesuffix("\n")) / "nicodeen/overnight"


def running(target: Path) -> Path | None:
    """The folder of the run that is going on in this checkout."""
    try:
        place = folder(target)
    except (OSError, ValueError):  # Not a Git checkout, or no Git.
        return None
    if not (place / "run.lock").exists():
        return None
    try:
        with _storage.file_lock(place / "run", LOOK):
            return None
    except TimeoutError:
        return place
    except PermissionError:  # A sandbox can keep Git's folder as it is, such as that of a Codex session that someone watches.
        return place if _headless.held(place / "run.lock") else None


def load(folder: Path) -> dict[str, Any] | None:
    """The state of the last run over a checkout."""
    path = folder / STATE
    state = _storage.load_json(path) if path.is_file() else None
    if state is not None and state.get("version") != VERSION:
        raise ValueError(f"Another version of nicodeen wrote {path}. Go on with that one, or move the file away to start anew.")
    return state


def session_folder(folder: Path, number: int) -> Path:
    return folder / ROUNDS / f"{number:04d}"


def at_work(target: Path) -> bool:
    """Whether a session of a run builds here, or is about to, so that what the user says has to wait until it is over."""
    try:
        place = folder(target)
    except (OSError, ValueError):
        return False
    state = load(place)
    if state and state["ended"]:
        return False
    return bool(running(target) or state and _headless.running(session_folder(place, len(state["rounds"]))))  # It can outlive its run.


@contextmanager
def alone(target: Path, state: Path) -> Iterator[Path]:
    """One answer at a time, and none while a run takes some in: each would write the brief without the others. Gives the
    folder of the runs here; without Git, or where a sandbox closes its folder and no run is unfinished, one in `state`."""
    try:
        place: Path | None = folder(target)
    except (OSError, ValueError):
        place = None
    with ExitStack() as held:
        if place:
            try:
                held.enter_context(_storage.file_lock(place / "answer"))
            except PermissionError:
                if running(target) or (last := load(place)) and not last["ended"]:
                    raise PermissionError(f"The run here is not over, and takes answers in from {place}, where this sandbox lets "
                                          "nobody write: run the same command outside of it.") from None
                place = None
        if not place:
            place = Path(_storage.ignored_folder(str(state), ANSWERS))
            held.enter_context(_storage.file_lock(place / "answer"))
        yield place


def built_elsewhere(root: Path, project: Path) -> Path | None:
    """The same project in another checkout, where a run is building it."""
    name = project.relative_to(root).as_posix()
    return next((other for other in elsewhere(project) if (state := load(folder(other))) and state["asked"]["project"] == name), None)


def elsewhere(target: Path) -> list[Path]:
    """The same folder in each other checkout of this repository in which a run is going on."""
    if not (others := _checkouts(target)):
        return []
    own, inner = (_storage.git(["rev-parse", asked], target).stdout.removesuffix("\n")  # As Git spells it, whatever this disk takes.
                  for asked in ("--show-toplevel", "--show-prefix"))
    return [other / inner for other in others if not _storage.same_file(other, own) and running(other)]


def nested(root: Path) -> list[Path]:
    """Other checkouts of this repository that lie in this one, as Claude Code's do in `.claude/worktrees`. Someone else works there."""
    return [other for other in map(_storage.resolve_path, _checkouts(root))
            if _storage.holds(root, other) and not _storage.same_file(other, root)]


def _checkouts(target: Path) -> list[Path]:
    """All checkouts of this repository that this user can reach, the one at hand among them; none without Git."""
    try:
        said = _storage.git(["worktree", "list", "--porcelain"], target).stdout
    except OSError:
        return []
    return [Path(path) for line in said.split("\n") if line.startswith("worktree ") and os.path.isdir(path := line.removeprefix("worktree "))]


def approval() -> dict[str, Any] | None:
    """What the user approved for the run this session belongs to; None where someone watches. A mark that was changed does not
    make this session anyone else's."""
    if (folder := os.environ.get(MARKER)) is None:
        return None
    given = _storage.load_json(Path(folder) / APPROVED) if Path(folder).is_absolute() else None
    if not isinstance(given, dict) or not {"commands", "decisions", "root"} <= given.keys():
        raise PermissionError(f"{MARKER} does not name the run that this session belongs to. Leave it as it was.")
    return given


def _beyond(args: argparse.Namespace) -> str | None:
    """What a command would do that only the user may: reach past the project, or lift what they said."""
    handler, given = ".".join(args.handler), vars(args)
    if (handler in ("install.installation.install_codex", "install.automatic_updates.run")
            or given.get("hooks_action") in ("install", "uninstall")):
        return "change what is installed"
    if handler == "install.installation.release_check" or given.get("hooks_action") == "self-test":
        return "try out a release or what is installed"
    if given.get("browser"):
        return "choose the program that opens a page"
    if handler in ("review.providers.provider_review", "design.design.pictures") or given.get("allow_provider"):
        return "send the project to another provider"
    if handler == "delivery.outcomes.run" and given["action"] == "reproduce":
        return "run a driver that has to be reviewed first"
    if handler == "team.team_commands.run" and given["team_action"] not in ("status", "inbox", "check"):
        return "write to the team's board"
    if given.get("allow_download"):
        return "download a tool"
    if given.get("question_action") == "answer":
        return "answer a question"
    if given.get("same_meaning") is not None:
        return "rule that a changed requirement means the same"
    if given.get("issues_action") == "send" and given["approve"]:
        return "send anything to an issue"
    if given.get("issues_action") == "sort" and given["source"]:  # A verdict can say that the user confirmed something.
        return "sort issues"
    if given.get("confirmed"):
        return "confirm a requirement"
    if given.get("parallel_action") not in (None, "plan", "status", "check", "report"):
        return "start or steer other agents"
    if given.get("accept"):
        return "settle what does not match in the work of another agent"
    if given.get("public"):
        return "say that a package is public"
    if given.get("confirm"):
        return "confirm what the code keeps to"
    if given.get("overnight_action") in ("start", "stop"):
        return "start or stop a run"
    if handler == "delivery.certificate.build" and not given["output"]:
        return "put a certificate beside the checkout"
    return None


def refused(decisions: Mapping[str, str]) -> tuple[str, ...]:
    """The commands no session of this run gets, whatever the user's own settings allow."""
    return () if decisions["publishing"] == "decide" else PUBLISHING


def reaches_others(argv: Sequence[str], decisions: Mapping[str, str]) -> str | None:
    """Which of those commands this one can be, or bring along where it was approved, as `gh` does `gh pr`."""
    meant = [[program, *_named(more)] for program, *more in _meant(_words.in_folder([*argv])[1])]
    return next((text for text in refused(decisions) if any(all(map(eq, words, text.split())) for words in meant)), None)


def covers(allowed: list[str], argv: Sequence[str | None], decisions: Mapping[str, str], reads: Sequence[str] = ()) -> bool:
    """Whether an approved command, which stands for itself and whatever arguments follow it, covers this one. A further task
    that reaches others or throws data away does not come with it, nor does SQL that does so, which the command `reads`, nor another
    program for `find` to run. A word that only a shell will know counts as the worst it can be. It is None where nobody knows how it
    begins, or whether it is one word."""
    from ..guard.guard_data import emptied
    from ..guard.guard_find import FIND_EXECS

    if [word and word.replace(_words.NEXT, "") for word in argv[:len(allowed)]] != allowed:
        return False
    behind = argv[len(allowed):]
    if any(word is None or _words.NEXT in word for word in behind):
        return all(covers(allowed, [*allowed, *(part for word in behind for part in _at_worst(word, worst))], decisions, reads)
                   for worst in AT_WORST)
    words, more = ([word for word in part if word] for part in ([*allowed, *behind], behind))
    sends = refused(decisions) and any(SENDS.match(f"{word} {after}") for word, after in pairwise([*more, ""]))
    lost = decisions["data"] != "decide" and emptied(words, reads)
    starts = finds(allowed) and not FIND_EXECS.isdisjoint(more)
    return not (sends or starts or reaches_others(words, decisions) or lost and lost != emptied(allowed)
                or any(unsafe(task, decisions) for task in _tasks(words) - _tasks(allowed)))


def finds(words: Sequence[str]) -> bool:
    """Whether `find` stands here, by whatever path, or as GNU's own on a Mac: it names what it runs among its words."""
    return not {"find", "gfind"}.isdisjoint(word.rpartition("/")[2] for word in words)


def _at_worst(word: str | None, worst: str) -> list[str]:
    """What a word is, or what a shell can make of it. One that begins as an option or sets something still does. Any other can be
    several, of which an option before them takes only the first, but the names of files are no options."""
    if word is None or f"{{{_words.NEXT}" in word:  # What braces hold is no name of a file.
        return [part for one in (word and _words.several(word)) or [worst, worst] for part in _at_worst(one, worst)]
    if _words.NEXT in word and _named([word]):
        return [worst.lstrip("-")] * 2
    return [word.replace(_words.NEXT, worst)]


def unsafe(word: str, decisions: Mapping[str, str]) -> bool:
    """Whether a name says that it does what waits for the user. Of a file, only its own name counts."""
    said = HARMLESS.sub("", word.rpartition("/")[2] if FILE.search(word) else word)
    return any(name.search(said) for topic, name in UNSAFE.items() if decisions[topic] != "decide")


def anything(words: Sequence[str]) -> bool:
    """Whether any program can stand behind these words, so that allowing them allows everything."""
    said = plain([*words, _words.NEXT])
    names = [name.rpartition("/")[2] for name in _named(said[:-1])]
    return said[-1:] == [_words.NEXT] and names != [] and (names[-1] in OPEN or names[-1] == "run" and not {*ANY}.isdisjoint(names))


def _tasks(words: Sequence[str]) -> set[str]:
    """The names of what a command does. Of a program that nothing here speaks of, these are its own name and those of its words that
    say so plainly, up to an option, a check or something to install."""
    found: set[str] = set()
    for program, *more in _meant(words):
        if program in TASKED and _named(more)[:1] not in SEVERAL:
            found.update(_named(more)[:1])
        elif program in TASKS:
            found.update(_named(more))
        else:
            own = takewhile(lambda word: not (re.fullmatch("-.*|add|ci|i|install", word) or CHECKS.search(word)), more)
            found.update([program, *filter(ACTS.fullmatch, own)])
    return found


def _named(words: Iterable[str]) -> list[str]:
    return [word for word in words if not re.match(r"[-+]|[\w.]+=|\.$", word)]


def _meant(words: Sequence[str]) -> Iterator[list[str]]:
    """What a command can stand for: its program and the words from each place where its task may begin, since nobody can tell from
    here whether an option takes the next word. What runs another program stands for that one."""
    words, starts = plain(words) or [""], [0]
    for start in starts:  # It grows on the way.
        program, named = words[start].rpartition("/")[2], False
        for index in range(start + 1, len(words) if not CHECKS.search(program) or program in TASKS else 0):
            before, word = words[index - 1:index + 1]
            if program in SCRIPTED and CODE.fullmatch(word):
                break
            if not _named([word]):
                continue
            if program not in RUNNERS:
                yield [program, *words[index:]]
            if index not in starts and (program in RUNNERS or program in MANAGERS or word in RUNS):
                starts.append(index)
            named = True
            if word not in LEADS and (CHECKS.search(word) or not before.startswith("-") or "=" in before):
                break
        if not named and program not in RUNNERS:
            yield [program]


def plain(words: Sequence[str]) -> list[str]:
    """What a command says about what it does: its programs under their own names, and their tasks without the project that they are
    in. What says where or on what they run goes, and so does what is only handed on to them."""
    kept: list[str] = []
    program, at = "", 0
    while at < len(words):
        word, at = words[at], at + 1
        if ABOUT.fullmatch(f"{program} {word}"):
            at += 1
            continue
        if word == "--" and program in HAND_ON:
            break
        word = re.sub(rf"\A(?!-)(?:{PROJECT.get(program, '')})(?=.)", "", word)
        for part in filter(None, given.groups()) if (given := IN_ONE.fullmatch(word)) else [word]:
            kept.append(VERSION_OF.sub("", part))
            program = name if (name := kept[-1].rpartition("/")[2]) in KNOWN else program
        if program in ("docker", "podman") and word in ("run", "exec"):
            while words[at:] and words[at].startswith("-"):
                at += 2 if CONTAINED.fullmatch(words[at]) else 1
            at += len(words) > at + 1  # Of a container, only the name can say what it does, where no command follows.
            program = ""  # What follows runs inside.
    return kept


def inside(root: Path, place: str | Path, others: Sequence[Path] | None = None) -> bool:
    """Whether a folder lies in the checkout, where alone a run works, and in no other one that lies in it. To learn of those, Git has to
    start, so who asks for many folders hands them in: `others`."""
    path = _storage.resolve_path(root / place)
    return _storage.holds(root, path) and not any(_storage.holds(other, path) for other in (nested(root) if others is None else others))


def listed(commands: Iterable[list[str]]) -> str:
    """The commands in a line of text, each once with the folders of the checkout that it is for."""
    places: dict[str, list[str]] = {}
    for folder, words in map(_words.in_folder, commands):
        places.setdefault(_wording.pretty_command(words), []).append(folder)
    return ", ".join(f"`{text}`" + _where(folders) for text, folders in places.items()) or "none"


def _where(folders: list[str]) -> str:
    below = [folder for folder in folders if folder]
    more = f" and {_wording.plural(len(below) - 3, 'more folder')}" if len(below) > 3 else ""
    return (" here and" if below and "" in folders else "") + (f" in {', '.join(below[:3])}{more}" if below else "")


def check(args: argparse.Namespace, target: Path | None = None) -> None:
    """Refuse a command that is the user's, that works outside the checkout, or that hands the helper another one which the session
    could not run itself: the host decides on `helper implement-verify -- ANYTHING` by its first words. `target` is the folder that
    the plan it names was set up for."""
    if (approved := approval()) is None:
        return
    if what := _beyond(args):
        raise PermissionError(f"Nobody watches this session, so it cannot {what}: only the user can. Go on with the rest.")
    if (given := vars(args)).get("hooks_action") == "run":  # The host calls these, for the project that they were installed in.
        return
    places = [path for place in (target, *map(given.get, PLACES)) for path in ([place] if isinstance(place, (str, Path)) else place or ())]
    if given.get("command") not in GATES or not _storage.same_file(".", _storage.current_plugin_root()):
        places.insert(0, "")  # What gets no other place works in the current folder.
    _keep_in(approved["root"], *places)
    argv = given.get("command_argv") or given.get("argv") or []
    _check(approved, argv[1:] if argv[:1] == ["--"] else argv, Path(given.get("target_dir") or target or ""))


def check_command(argv: list[str], where: Path) -> None:
    """Refuse a command from a record or a plan, which a session can write, unless the user approved it and it runs in the checkout."""
    if (approved := approval()) is not None:
        _check(approved, argv, where)


def _keep_in(root: str, *places: str | Path) -> None:
    """Refuse work outside the checkout of a run, also in another one that lies in it, but for temporary folders, which keep nothing of
    anyone's."""
    others, temps = nested(Path(root)), () if os.name == "nt" else _shell_paths.TEMPS
    for path in map(_storage.resolve_path, places):
        if (not any(_storage.holds(Path(folder), path) for folder in (root, tempfile.gettempdir(), *temps))
                or any(_storage.holds(other, path) for other in others)):
            raise PermissionError(f"This run works only in {root}, not in {path}. Do it there, or go on without it and say so in your last "
                                  "message.")


def check_line(line: str, where: Path) -> None:
    """The same for a line that a shell reads. It may hold one command, here or in a folder, and nothing that brings along another."""
    if (approved := approval()) is not None:
        _check(approved, _words.words(_words.marked(line)) if _words.one_program(line, cmd=os.name == "nt") else [line], where, line)


def _check(approved: dict[str, Any], argv: list[str], where: Path, line: str | None = None) -> None:
    if not argv:
        return
    commands, root = approved["commands"], Path(approved["root"])
    folder, given = _words.in_folder([*argv[:2], *map(_words.marked, argv[2:])] if argv[:2] == ["sh", "-c"] else argv)
    start = _storage.resolve_path(where)
    place = _storage.resolve_path(os.path.normpath(start / folder))  # `cd` takes `..` from the name of a link, not from where that leads.

    def fits(words: list[str]) -> bool:
        return any(_for(root, meant, place) and any(covers(allowed, some, approved["decisions"]) for some in (words, _bare(words)))
                   for meant, allowed in map(_words.in_folder, commands))
    if commands is not None and not fits(given):
        what = f"In one of them, {IN_FULL}. Or" if fits([word.replace(_words.NEXT, "") for word in given]) else "Use one of them, or"
        raise PermissionError(f"`{line or _wording.pretty_command(argv)}` is not among the commands approved for this run: "
                              f"{listed(commands)}. {what} go on without it and say so in your last message.")
    _keep_in(approved["root"], place, start / folder)  # Some shells go the second way where there is no such folder.


def _for(root: Path, folder: str, place: Path) -> bool:
    """Whether a command that was approved for a folder of the checkout, or for any where that is empty, may run in this place. A
    copy of the checkout, such as one of how it was before, has the same folders under another name."""
    return not folder or not _storage.holds(root, place) or place == _storage.resolve_path(root / folder) or _storage.same_file(
        root / folder, place)


def _bare(words: list[str]) -> list[str]:
    """A command without the variables it sets, as it was approved: they reach the project's own code, which it runs anyway."""
    def sets(word: str) -> bool:
        return bool(_recognize_tests.ENV_ASSIGNMENT.fullmatch(word)) and not STEERS.fullmatch(word.partition("=")[0])
    return [*dropwhile(sets, words[1:] if words[:1] == ["env"] else words)]
