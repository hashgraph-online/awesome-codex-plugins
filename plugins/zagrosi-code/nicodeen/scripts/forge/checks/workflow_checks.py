"""Run a trusted plan's checks side by side in copies, then its integration command on the project itself."""
from argparse import Namespace
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import platform
import re
import threading
import time

from ..changes import change_snapshot, provenance
from ..core import child_process, output, storage, wording
from ..core.throwaway import ThrowawayFolder
from ..overnight import unattended
from ..project import rule_globs
from ..testing import mutation_workspace, project_copy
from . import performance, run_counts

MAX_AGE = 3600  # Seconds for which a pass counts again.
PLAN = {"base", "checks", "environment", "integration", "workloads"}
WORKLOAD = {"argv", "budgets", "files"}
BUDGETS = {*performance.COUNTERS, "slowdown_pct"}
# What may lead out of the project within a word: a full path, as in --config=/etc/tool.toml, -I/usr/include or code after -c but not in
# src/**/*.ts, a home folder or a variable.
ELSEWHERE = re.compile(r"(?:(?<![\w.*?)\]}-])|^--?[A-Za-z]+)(?:[A-Za-z]:[\\/]|/(?!/))[^\s\"'`;|&()<>:,=]|(?<![\w.-])~|\$[\w{(]|%[A-Za-z_]{3,}%")
# Programs that start others which their text names, and those that start the version which a setting picked, also from these folders.
STARTERS = {"ash", "bash", "cmd", "csh", "dash", "env", "fish", "ksh", "nu", "powershell", "pwsh", "sh", "tcsh", "zsh",
            "py", "rustup", "rustup-init", "volta-shim"}
SHIMS = {"corepack", "shims"}
# What decides whether Git counts a file as changed, and how it tells of it. Git sets some of these itself, as where files lie on a Windows drive.
LENT = r"^core\.(autocrlf|eol|filemode|ignorecase|precomposeunicode|quotepath|safecrlf|symlinks|whitespace)$"
PARTIAL = r"^(extensions\.partialclone|remote\..*\.promisor)$"
LACKING = "Git needed what this partial clone has left at its remote, so a copy can't tell; give this check to integration"


def command(value):
    if not isinstance(value, list) or not value or not all(isinstance(part, str) and part and "\0" not in part for part in value):
        raise ValueError("Each command needs an explicit nonempty argv array.")
    return tuple(value)


def _known(row, keys, what):
    """The object, once each of its keys is one that is read. A misspelt key would leave a check out without a word."""
    if not isinstance(row, dict):
        raise ValueError(f"{what} is a JSON object.")
    if unknown := sorted(row.keys() - keys):
        raise ValueError(f"{what} has no {', '.join(map(repr, unknown))}. It takes {', '.join(sorted(keys))}.")
    return row


def _workload(row):
    row = _known(row, WORKLOAD, "A workload")
    limits = _known(row.get("budgets"), BUDGETS, "A workload's budgets")
    if not limits or not all(map(performance._number, limits.values())):
        raise ValueError("Every workload needs budgets that are finite and not negative.")
    return command(row.get("files")), command(row.get("argv")), limits


def _read(root, args):
    path = storage.resolve_path(args.plan)
    if storage.holds(root, path):
        raise ValueError("Read a trusted check plan outside the project.")
    if not 1 <= args.jobs <= 8 or not math.isfinite(args.timeout) or not 0 < args.timeout <= 86400:
        raise ValueError("Supply 1 to 8 workers and a positive timeout up to one day.")
    plan = _known(json.loads(storage.read_no_follow(str(path), 256 * 1024)), PLAN, "A check plan")
    if not isinstance(plan.get("checks", []), list) or not isinstance(plan.get("workloads", []), list):
        raise ValueError("Provide lists of checks and workloads.")
    for key, meaning in (("base", "a revision"), ("environment", "what the checks need beside the project's files")):
        if key in plan and (not isinstance(plan[key], str) or not plan[key].strip()):
            raise ValueError(f"The plan's {key} names {meaning}, or stays out.")
    if plan.get("workloads") and "base" not in plan:
        raise ValueError("Name the revision that workloads compare with as base, such as main. Once a change is committed, HEAD holds it too.")
    return plan


def _own_tools(root, snapshot, inherited):
    """Whether commands can reach what no snapshot holds: a package that is installed in the project, or whatever else a variable leads to there."""
    packages = {Path(), *(folder for name in snapshot.listed if name.rpartition("/")[2] == "package.json" for folder in Path(name).parents)}
    return (any(os.path.lexists(root / folder / "node_modules") for folder in packages)
            or project_copy.leads_beyond_git(root, (value for _, value in inherited)))


def _starts_others(program):
    """Whether a program's content cannot say what will run, as it starts another one."""
    real, rustup = program.resolve(), program.with_name("rustup" + program.suffix)
    return bool({program.stem.lower(), real.stem.lower()} & STARTERS or {*program.parts, *real.parts} & SHIMS
                or os.path.isfile(rustup) and rustup.samefile(program)  # One file can be cargo and rustc too.
                # On macOS one file is python3, git and make, and starts what a setting picked. The one that is test, id and sort on Linux starts nothing.
                or platform.system() == "Darwin" and program.stat().st_nlink > 5)


def inputs(root, argv):
    """Each program and other file that a command names, by content. None where that is not all it names, or not for certain: nothing here
    would notice a change to the rest."""
    programs = project_copy.programs(argv)
    named = [Path(path) for path in dict.fromkeys([*programs, *filter(os.path.isabs, argv[1:])])]
    if (not all(map(os.path.isabs, programs)) or not all(map(os.path.isfile, named)) or any(map(_starts_others, named))
            or any(ELSEWHERE.search(word) for word in argv if not os.path.isabs(word))):
        return None
    if (any(storage.holds(root, place) for path in map(Path, programs) for place in (path.parent, path.resolve()))
            or project_copy.leads_beyond_git(root, argv)):
        return None  # What it does depends on the files beside it, as with .venv/bin/python or a script in a folder that Git ignores.
    found = []
    try:
        for path in named:
            with path.open("rb") as stream:
                found.append([str(path.resolve()), file_digest(stream, "sha256").hexdigest()])
    except OSError:  # Such as sudo on a Mac, which may be run but not read.
        return None
    return found


def _passed_lately(store):
    """When each check passed and how many tests it skipped, by a hash of all it depends on, for an hour. A record that nobody can read vouches for none."""
    try:
        kept = json.loads(storage.read_no_follow(str(store), 1 << 20))
    except (OSError, ValueError, RecursionError):
        return {}
    now, rows = time.time(), kept.items() if isinstance(kept, dict) else ()
    return {key: row for key, row in rows if isinstance(row, list) and len(row) == 2 and all(type(number) in (float, int) for number in row)
            and now - MAX_AGE < row[0] <= now}


def _ended(argv, ran, timeout, folder):
    """How a command ended: for a pass the number of tests it skipped, if any, and for the rest why it is none and what it said last."""
    row = {"argv": argv, "exit": ran["returncode"], "seconds": ran["seconds"]}
    if why := run_counts.failure(ran, timeout, folder):
        return row | {"why": why, "output": run_counts.last_words(ran)}
    tests = run_counts.counted(ran, folder)
    return row | ({"skipped": tests["skipped"]} if tests and tests["skipped"] else {})


def _git_path(root, name):
    """Where Git keeps a part of a repository, which for a worktree mostly is a folder that it shares."""
    return os.fsdecode(provenance.git_bytes(root, "rev-parse", "--path-format=absolute", "--git-path", name))[:-1]


def _shallow(root):
    """The commits where the history of a shallow clone ends, as Git lists them. A whole one has no such list."""
    listed = Path(_git_path(root, "shallow"))
    return listed.read_text(encoding="utf-8") if listed.is_file() else ""


def _lend_git(root, copy):
    """Let Git answer in a copy as in the project: with its commits, branches, index and settings for files, but in a repository without remotes and
    hooks that writes only here. A linter that asks Git for the files would find none otherwise, and pass. Returns a file that Git makes once it
    looks for something that a partial clone has left at its remote."""
    own, lacking = copy / ".git", copy.with_name("lacking")
    lent = (provenance.git(root, "config", "-z", "--get-regexp", LENT, check=False) or "").split("\0")[:-1]
    settings = ["core.fsmonitor=false", *(setting.replace("\n", "=", 1) for setting in lent)]  # A monitor would outlive the copy.
    if provenance.git(root, "config", "--get", "core.hooksPath", check=False):  # Without one, a check may make hooks, as `pre-commit install` does.
        settings.append(f"core.hooksPath={own / 'hooks'}")
    ends = _shallow(root)  # Git shares no shallow project, but copies it: here just the commits.
    provenance.git(root, "-c", "clone.defaultRemoteName=origin", "-c", "clone.rejectShallow=false", "-c", "protocol.file.allow=always", "clone",
                   "--quiet", "--mirror", "--shared", "--template=", *(["--filter=tree:0"] if ends else []),
                   "--upload-pack=git -c 'safe.directory=*' -c uploadpack.allowFilter=true upload-pack",
                   *(f"--config={setting}" for setting in settings), "--", str(root), str(own))
    # In quotes, a path there may hold a line break.
    (own / "objects/info/alternates").write_bytes(os.fsencode(json.dumps(_git_path(root, "objects"), ensure_ascii=False) + "\n"))
    if ends:  # From a worktree of a shallow project, Git makes a clone that takes itself for whole.
        (own / "shallow").write_text(ends, encoding="utf-8", newline="\n")
    provenance.git(own, "config", "core.bare", "false")
    provenance.git(own, "config", "--remove-section", "remote.origin")
    if provenance.git(root, "symbolic-ref", "--quiet", "HEAD", check=False) is None:  # No branch is checked out, but a clone takes one that stands there.
        provenance.git(own, "update-ref", "--no-deref", "HEAD", provenance.git(root, "rev-parse", "HEAD").strip())
    if provenance.git(root, "config", "--get-regexp", PARTIAL, check=False):
        for name, value in (("remote.lacking.promisor", "true"), ("remote.lacking.url", str(lacking)), ("remote.lacking.uploadpack", "touch"),
                            ("protocol.file.allow", "always")):
            provenance.git(own, "config", name, value)
    provenance.git_bytes(copy, "update-index", "-z", "--index-info", data=provenance.git_bytes(root, "ls-files", "--stage", "-z"))
    provenance.git(copy, "update-index", "-q", "--refresh", check=False)  # The index knows no file by its time yet. It exits 1 where one differs.
    return lacking


def in_copy(root, snapshot, argv, timeout, stop=None):
    """Run a command on a copy of the snapshot, with the packages that the project has installed."""
    with ThrowawayFolder(prefix="nicodeen-check-") as directory:
        copy = Path(directory) / "project"
        snapshot.materialize(copy)
        lacking = _lend_git(root, copy)
        mutation_workspace.link_packages(root, copy)
        ran = change_snapshot.probe(copy, argv, timeout, project=root, output_limit=run_counts.LIMIT, cancel_event=stop)
        installed = project_copy.installed_from(copy.parent, root)
        why = f"it {installed}" if installed else LACKING if lacking.exists() else ""
        return _ended(argv, ran, timeout, copy) | ({"why": why} if why else {})


def _run_checks(root, snapshot, checks, environment, args):
    """Each check's result, from this run or from the last hour, and a note when the passes could not be kept."""
    keys = {}
    # Bind inherited inputs without retaining their values or including variables stripped by probe().
    inherited = sorted((name, value) for name, value in os.environ.items() if not name.startswith("GIT_")
                       and not project_copy.SECRET_NAME.search(name) and not project_copy.URL_CREDENTIALS.search(value))
    if environment and not _own_tools(root, snapshot, inherited):
        # What Git can tell a check: every branch and tag, where a shallow history ends, the commit and branch that are checked out, what is staged, and
        # how it compares files.
        git = [provenance.git(root, "for-each-ref"), _shallow(root), provenance.git(root, "status", "--porcelain=v2", "--branch", "--untracked-files=no"),
               provenance.git(root, "config", "--get-regexp", LENT, check=False)]
        shared = [str(root), snapshot.digest(), git, environment, args.timeout, platform.system(), platform.machine(), inherited]
        keys = {argv: sha256(json.dumps([shared, argv, found]).encode()).hexdigest() for argv in checks if (found := inputs(root, argv))}
    common = Path(provenance.git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n"))
    store = common.resolve() / "nicodeen/checks.json"
    lately, stop = _passed_lately(store) if keys else {}, threading.Event()

    def check(argv):
        if keys.get(argv) in lately:
            _, skipped = lately[keys[argv]]
            return {"argv": argv, "exit": 0, "reused": True} | ({"skipped": skipped} if skipped else {})
        return in_copy(root, snapshot, argv, args.timeout, stop) | {"reused": False}

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        try:
            rows = list(pool.map(check, checks))
        except BaseException:
            stop.set()  # The pool waits for its threads, and only they can stop what they started.
            raise
    fresh = {keys[row["argv"]]: [time.time(), row.get("skipped", 0)] for row in rows if row["argv"] in keys and not row["reused"] and "why" not in row}
    if fresh:
        try:
            with storage.file_lock(store):
                storage.write_json(store, _passed_lately(store) | fresh)
        except OSError as exc:
            return rows, f"The passes could not be kept for the next run: {exc}"
    return rows, None


def _reached(names, listed, ends):
    """The files themselves and all that links lead to from there: another file, or whatever a folder holds, with the links in it."""
    found, waiting = set(), set(names)
    while waiting:
        found |= waiting
        places = tuple(f"{ends[name]}/".lstrip("/") for name in waiting & ends.keys())
        waiting = {name for name in listed if f"{name}/".startswith(places)} - found
    return found


def _measure(root, snapshot, specs, base_ref, timeout):
    """Compare the workloads whose files differ from the base, and say of each other one why it did not run."""
    base = change_snapshot.read(root, base_ref)
    if base.gaps:
        raise ValueError(f"The workloads have no complete base. {base.gaps[0]}")
    changed, rows = change_snapshot.changed(root, base, snapshot), []
    for patterns, argv, limits in specs:
        row = {"argv": argv, "files": patterns}
        found = {glob: {name for name in base.listed | snapshot.listed if rule_globs.glob_match(glob, name)} for glob in patterns}
        files = set().union(*found.values())
        # Where Git writes a link as a file, as Windows may need it, only the base knows where it ends.
        before, now = _reached(files, base.listed, base.ends), _reached(files, snapshot.listed, base.ends | snapshot.ends)
        if nothing := [glob for glob, names in found.items() if not names]:
            row |= {"status": "error", "why": f"no file of the project matches {', '.join(nothing)}"}
        elif before == now and not before & changed:
            row |= {"status": "skipped", "why": f"nothing differs from {base_ref} in {wording.plural(len(files), 'matching file')}"}
        else:
            budgets = {"max_" + key: limits.get(key) for key in BUDGETS}
            try:
                row |= performance.compare_snapshots(root, Namespace(timeout=timeout, runs=3, argv=["--", *argv], **budgets), base, snapshot)
            except performance.WorkloadFailed as exc:
                row |= {"status": "error", "why": exc.why, "output": exc.said}
            except (OSError, ValueError, RecursionError) as exc:
                row |= {"status": "error", "why": str(exc)}
        rows.append(row)
    return rows


def _report(root, args):
    plan = _read(root, args)
    integration = command(plan.get("integration"))
    given = [command(row) for row in plan.get("checks", [])]
    checks = list(dict.fromkeys(argv for argv in given if argv != integration))
    specs = [_workload(row) for row in plan.get("workloads", [])]
    for argv in (integration, *checks, *(argv for _, argv, _ in specs)):
        unattended.check_command(list(argv), root)

    rows, workloads, errors, notes = [], [], [], []
    snapshot = None
    try:
        if (checks or specs) and (provenance.git(root, "config", "--type=bool", "--get", "core.sparseCheckout", check=False) or "").strip() == "true":
            raise ValueError("The checks need a complete copy of the project, and this checkout is sparse. Fill it with git sparse-checkout disable, "
                             "or give the checks to integration.")
        snapshot = change_snapshot.read(root)
        if snapshot.gaps:
            raise ValueError(f"The checks need a complete copy of the project. {snapshot.gaps[0]}")
        rows, note = _run_checks(root, snapshot, checks, plan.get("environment"), args)
        notes += [note] if note else []
        workloads = _measure(root, snapshot, specs, plan["base"], args.timeout) if specs else []
    except (OSError, ValueError, RecursionError) as exc:
        errors.append(str(exc))

    # A valid, trusted plan runs integration once even if the optional work could not finish.
    ran = child_process.execute(project_copy.program_for_copy(list(integration), root, root), root, timeout=args.timeout, output_limit=run_counts.LIMIT)
    final, current = _ended(integration, ran, args.timeout, root), False
    if snapshot and not snapshot.gaps:
        try:
            after = change_snapshot.read(root)
            if meanwhile := sorted(snapshot.differing(after)):
                errors.append(f"These files changed while this ran, so the result is not about the project as it is now: {wording.some(meanwhile)}.")
            errors += after.gaps[:1]
            current = not meanwhile and not after.gaps
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    passed = (current and not errors and not any("why" in row for row in [*rows, final])
              and all(row["status"] in ("passed", "skipped") for row in workloads))
    return {"success": passed, "current": current, "checks": rows, "duplicates": len(given) - len(checks), "workloads": workloads,
            "integration": final, **({"error": " ".join(errors)} if errors else {}), **({"notes": notes} if notes else {})}


def _text(report):
    if "integration" not in report:
        return [report["error"]]
    skipped = sum(row.get("skipped", 0) for row in [*report["checks"], report["integration"]])
    lines = [("Every check passed." if report["success"] else "Not everything passed.") + (f" {wording.plural(skipped, 'test')} skipped." if skipped else "")]
    for name, rows in (("Check", report["checks"]), ("Integration", [report["integration"]])):
        for row in rows:
            how = "passed in the last hour" if row.get("reused") else f"failed, {row['why']}" if "why" in row else f"passed in {row['seconds']:g} s"
            how += f" with {wording.plural(row['skipped'], 'test')} skipped" if "skipped" in row else ""
            lines.append(f"{name} {how}: {wording.pretty_command(row['argv'])}")
            lines += [f"  {line}" for line in row.get("output", "").splitlines()]
    for row in report["workloads"]:
        lines.append(f"Workload {row['status']}{', ' + row['why'] if 'why' in row else ''}: {wording.pretty_command(row['argv'])}")
        lines += [f"  {line}" for line in (row.get("output", "").splitlines() if "why" in row else performance._text(row)[1:])]
    return lines + ([report["error"]] if "error" in report else []) + report.get("notes", [])


def run(args):
    try:
        root = provenance.repo_root(target := storage.resolve_path(args.target_dir))
        if provenance.git(target, "rev-parse", "--show-prefix").strip():
            raise ValueError(f"Checks run in the project's top folder: give --target-dir {root}, and commands that go into a folder, as npm --prefix does.")
        report = _report(root, args)
    except (OSError, ValueError, RecursionError) as exc:
        report = {"success": False, "error": str(exc)}
    return output.print_json(wording.shown(report), 0 if report["success"] else 1, text=_text)
