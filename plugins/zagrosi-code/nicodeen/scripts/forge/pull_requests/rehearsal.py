"""Check an ordered combination of tracked PR heads in an isolated Git checkout."""
from __future__ import annotations

import os
import shutil
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from ..changes import change_snapshot, git_listing, provenance
from ..checks import mutable_inputs
from ..core import child_process, output
from ..core.throwaway import ThrowawayFolder
from ..delivery import delivery
from . import merge_trial
from ..testing import project_copy, python_in_copy


def _basis(repo, prs, args):
    heads = []
    for pr in args.pr:
        ref = prs[pr]["head_ref"]
        landed = delivery._identity(repo, prs[pr])["merged_sha"]
        heads.append({"pr": pr, "head_ref": ref, "head_sha": repo.ref(ref), "merged_sha": landed})
    return {"base_ref": args.base_ref, "base_sha": repo.ref(args.base_ref), "heads": heads}


def _git(path, env, *args, allow_conflict=False):
    result = child_process.execute(["git", *args], path, env=env, inherit_env=False, timeout=120)
    if allow_conflict and result["returncode"] == 1:
        return None
    if result["returncode"] or result.get("stdout_truncated"):
        raise ValueError(f"Could not complete git {args[0]} in the rehearsal: {result['stderr']}")
    return result["stdout"].rstrip("\n")


def _changed(checkout, env, commit):
    """How the check changed what the rehearsal tested, or may have; it may leave files Git does not track."""
    try:
        git_listing.refuse_unseen(checkout, env, others=False)  # Status passes over a folder the check closed.
    except OSError as exc:
        return f"The integration check may have changed tracked files: {git_listing.named_from(checkout, exc)}"
    if (_git(checkout, env, "rev-parse", "HEAD") != commit
            or _git(checkout, env, "status", "--porcelain", "--untracked-files=no")):
        return "The integration check changed the rehearsal commit or tracked files."
    return None


@contextmanager
def scratch(source, environment, within=None):
    """A disposable checkout that shares the source's objects, `within` a folder or among the system's temporary ones, and the environment for Git in it."""
    env = {key: value for key, value in environment.items() if not key.startswith("GIT_")}
    # Keep hooks, merge drivers, URL rewrites and the source repository's remotes
    # out of the scratch merge. Only the explicit check runs with the user's config,
    # and what decides where Git's own merge stops counts here too, short of a command.
    setup = dict(env, **merge_trial.settings(Path(source)), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                 GIT_ALLOW_PROTOCOL="file", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
                 GIT_AUTHOR_NAME="nicodeen", GIT_COMMITTER_NAME="nicodeen",
                 GIT_AUTHOR_EMAIL="nicodeen@example.invalid", GIT_COMMITTER_EMAIL="nicodeen@example.invalid")
    with ThrowawayFolder(prefix="nicodeen-rehearsal-", dir=within) as directory:
        checkout = Path(directory).resolve() / "checkout"
        _git(checkout.parent, setup, "clone", "--shared", "--no-checkout", "--template=", "--", str(source), str(checkout))
        _lend(Path(source), checkout, setup)
        _git(checkout, setup, "remote", "remove", "origin")
        yield checkout, setup


def _lend(source, checkout, setup):
    """Git copies a shallow clone instead of sharing its objects, and copies only what its branches hold. Share all it has, as with any other; and the
    attributes that no commit holds."""
    common = Path(_git(source, setup, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    if (common / "info/attributes").is_file():
        (checkout / ".git/info").mkdir(exist_ok=True)
        shutil.copy(common / "info/attributes", checkout / ".git/info/attributes")
    if (common / "shallow").is_file():
        shutil.copy(common / "shallow", checkout / ".git/shallow")
        (checkout / ".git/objects/info").mkdir(parents=True, exist_ok=True)
        (checkout / ".git/objects/info/alternates").write_text(f"{(common / 'objects').as_posix()}\n", encoding="utf-8", newline="\n")


def merge(checkout, setup, commit):
    """Merge a commit into the checkout, and return the paths that conflict: files, or a folder whose files went two ways."""
    needs, over = merge_trial.needs(checkout, commit, setup)
    if not over and _git(checkout, setup, *needs, "merge", "--no-ff", "--no-edit", "--quiet", commit, allow_conflict=True) is not None:
        return []
    if not (over := over or merge_trial.stopped(checkout, commit, setup)):
        raise ValueError("Git could not merge the selected revisions.")
    # Git moves a file out of the way of a folder under a name that neither branch knows.
    return [*dict.fromkeys(name.removesuffix("~HEAD").removesuffix(f"~{commit}") for name in over)]


def _differing(project, checkout, commit):
    """The files that the project has on disk otherwise than the rehearsal's commit."""
    edited = provenance.git(project, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--ignore-submodules")
    names = [entry[3:] for entry in edited.split("\0")]
    if head := provenance.commit_id(project, "HEAD"):  # Without a commit, each of its files is among the edited ones.
        names += provenance.git(checkout, "diff", "--name-only", "-z", "--no-renames", head, commit, "--").split("\0")
    return names


def _rehearse(repo, basis, argv, timeout):
    source = repo.git("rev-parse", "--show-toplevel").stdout.removesuffix("\n")
    with scratch(source, repo.env) as (checkout, setup):
        _git(checkout, setup, "checkout", "--detach", basis["base_sha"])
        for head in basis["heads"]:
            if conflicts := merge(checkout, setup, head["head_sha"]):
                return {"outcome": "conflict", "conflicts": conflicts, "blocked_pr": head["pr"]}, None

        commit = _git(checkout, setup, "rev-parse", "HEAD")
        tree = _git(checkout, setup, "rev-parse", "HEAD^{tree}")
        command = list(argv)
        if os.path.dirname(command[0]) and not os.path.isabs(command[0]):
            command[0] = str(checkout / command[0])
        project = Path(source).resolve()
        shared, note = project_copy.keep_apart(project, command, checkout)
        differing = _differing(project, checkout, commit)
        check = change_snapshot.probe(checkout, command, timeout, project=project, shared=shared, changed=differing)
        note = python_in_copy.doubt(note, [checkout], differing)
        outcome = "failed" if check["returncode"] else "passed"
        if check["timed_out"]:
            outcome = "timed_out"
        elif changed := _changed(checkout, setup, commit):
            check["snapshot_error"] = changed
            outcome = "failed"
        return {"outcome": outcome, "tree_sha": tree, "returncode": check["returncode"],
                "seconds": check["seconds"], **({"note": note} if note else {})}, check


def _status(record, current):
    if not record:
        return {"success": False, "status": "untested", "current": current}
    status = record["outcome"] if record["basis"] == current else "stale"
    return {**record, "success": status == "passed", "status": status, "current": current}


def _result(args):
    if len(set(args.pr)) != len(args.pr):
        raise ValueError("Supply each tracked PR once, in merge order.")
    repo = delivery.Repository(args.target_dir)
    prs = delivery._read(repo.ledger)
    basis = _basis(repo, prs, args)
    key = mutable_inputs.digest([args.base_ref, *args.pr])
    if args.delivery_action == "rehearsal-status":
        return _status(prs[args.pr[0]].get("rehearsals", {}).get(key), basis)
    if any(head["merged_sha"] for head in basis["heads"]):
        raise ValueError("A selected PR has landed. Include its landing in the base instead of reusing its branch.")
    if not basis["base_sha"] or not all(head["head_sha"] for head in basis["heads"]):
        raise ValueError("The selected base and every tracked head must resolve to local commits.")
    if args.argv[:1] != ["--"] or len(args.argv) < 2 or not args.argv[1] or not 0 < args.timeout <= 86400:
        raise ValueError("Supply a local integration command after -- and a timeout in (0, 86400] seconds.")

    argv = args.argv[1:]
    record, check = _rehearse(repo, basis, argv, args.timeout)
    record.update(basis=basis, command_sha256=mutable_inputs.digest(argv),
                  observed_at=datetime.now(UTC).isoformat())
    # A rehearsal never counts as a PR's own verification. Keep only its latest
    # compact receipt and compare again after the check, outside the long run.
    with delivery.edit_ledger(repo.ledger) as latest:
        current = _basis(delivery.Repository(args.target_dir), latest, args)
        latest[args.pr[0]].setdefault("rehearsals", {})[key] = record
    return {**_status(record, current), "check": check}


def _text(result):
    if "error" in result:
        return [result["error"]]
    lines = [f"Rehearsal {result['status']}"]
    for name in ("basis", "current"):
        if name not in result or name == "current" and result.get("basis") == result["current"]:
            continue
        scope = result[name]
        lines.append(f"{name} · {scope['base_ref']} {scope['base_sha']}")
        lines.extend(f"  PR {item['pr']} · {item['head_sha']}" for item in scope["heads"])
    if result.get("conflicts"):
        lines.append("Conflicts: " + ", ".join(result["conflicts"]))
    if "returncode" in result:
        lines.append(f"Check exited {result['returncode']} in {result['seconds']} s")
    if "note" in result:
        lines.append(result["note"])
    return lines


def run(args):
    try:
        result = _result(args)
    except KeyError as exc:
        result = {"success": False, "error": f"Unknown PR or missing ledger field: {exc}."}
    except (AttributeError, TypeError, OSError, ValueError, RecursionError) as exc:
        result = {"success": False, "error": str(exc)}
    return output.print_json(result, 0 if result["success"] else 1, text=_text)
