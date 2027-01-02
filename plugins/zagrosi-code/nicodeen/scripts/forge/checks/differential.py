"""Differential check for behavior-preserving cleanup: the same probes against the base and the change.

Both sides are copies made the way the mutation gate makes them, with secrets dropped from the
environment; the base copy then has every path the change touched returned to the base commit,
so the two copies differ only by the change. Each probe runs twice on the base, which must agree
with itself, then once on the change. Equal outputs are evidence for the exercised inputs only,
and the record says so. Records are local evidence like other receipts: the final gate checks
their digest, their derived outcome and their binding to the probes, the base and the current
sources, but cannot authenticate a record rewritten with a fresh digest.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from ..changes import diffs
from ..core import command_args, git_files, managed_path, policy, redaction, storage, wording
from ..core.child_process import execute
from ..core.throwaway import ThrowawayFolder
from ..overnight import unattended
from ..plan import gates
from ..testing import project_copy, proof_inputs, sealed
from ..testing.sealed import SealError
from . import mutable_inputs, probe_runner, verification

KIND = "forge-differential-results"
PROBES = "differential-probes.json"
CLAIM = "Base and change gave the same normalized results for the exercised inputs listed here; nothing is claimed for other inputs."
PROBE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
CALLABLE = re.compile(r"[A-Za-z_][\w.]*:[A-Za-z_][\w.]*")
PATTERNS = {
    "timestamps": [(re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:[.,]\d+)?)?(?:Z|[+-]\d\d:?\d\d)?"), "<timestamp>"),
                   (re.compile(r"\b\d{4}-\d\d-\d\d\b"), "<date>"), (re.compile(r"\b\d\d:\d\d:\d\d(?:[.,]\d+)?\b"), "<time>")],
    "addresses": [(probe_runner.ADDRESS, "<address>")],
}
NORMALIZATIONS = frozenset({"paths", *PATTERNS})
OUTPUT_LIMIT, MAX_DECLARED = 1 << 20, 256 << 10
MAX_PROBES, MAX_CASES, DEFAULT_COUNT = 50, 100, 20
SHOWN, DIVERGENCES = 2000, 20


def _receipt_path(planning: Path) -> Path:
    return sealed._receipt_path(planning, "differential")


def _invalid(message: str) -> SealError:
    return SealError("differential-probes-invalid", message)


def _texts(value, name: str) -> list[str]:
    if not (isinstance(value, list) and value and all(isinstance(item, str) and item for item in value)):
        raise _invalid(f"{name} must be a nonempty list of nonempty strings.")
    return value


def _relative(name) -> str:
    pure = PurePosixPath(name) if isinstance(name, str) else None
    if pure is None or not pure.parts or pure.is_absolute() or ".." in pure.parts or "\\" in name or pure.parts[0] == ".git":
        raise _invalid(f"Probe file names must be relative paths inside the target: {name!r}")
    return pure.as_posix()


def _example(item) -> dict:
    if isinstance(item, list):
        return {"args": item, "kwargs": {}}
    if (isinstance(item, dict) and set(item) <= {"args", "kwargs"} and isinstance(item.get("args", []), list)
            and isinstance(item.get("kwargs", {}), dict)):
        return {"args": item.get("args", []), "kwargs": item.get("kwargs", {})}
    raise _invalid("Each example is a list of arguments or an object with args (list) and kwargs (object).")


def _probe(item, planning: Path) -> dict:
    if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not PROBE_ID.fullmatch(item["id"]):
        raise _invalid("Each probe needs an id of letters, digits, '.', '_' or '-'.")
    name = item["id"]
    if ("argv" in item) == ("callable" in item):
        raise _invalid(f"Probe {name} needs exactly one of argv (a command) or callable (module:function).")
    allowed = {"id", "normalize", "replace", "timeout",
               *(("argv", "stdin", "files") if "argv" in item else ("callable", "examples", "corpus", "count", "seed"))}
    if extra := sorted(set(item) - allowed):
        raise _invalid(f"Probe {name} has unknown fields: {', '.join(extra)}.")
    normalize = item.get("normalize", [])
    if not isinstance(normalize, list) or not all(isinstance(entry, str) and entry in NORMALIZATIONS for entry in normalize):
        raise _invalid(f"Probe {name} normalize must list some of: {', '.join(sorted(NORMALIZATIONS))}.")
    replace = item.get("replace", [])
    try:
        if not all(isinstance(pair, list) and len(pair) == 2 and all(isinstance(part, str) for part in pair)
                   and re.compile(pair[0]) for pair in replace):
            raise TypeError
    except (TypeError, re.error) as exc:
        raise _invalid(f"Probe {name} replace must be a list of [regular expression, replacement] pairs.") from exc
    timeout = item.get("timeout")
    if timeout is not None and not (type(timeout) in (int, float) and 0 < timeout <= 86400):
        raise _invalid(f"Probe {name} timeout must be a positive number of seconds, at most 86400.")
    probe = {"id": name, "normalize": sorted(set(normalize)), "replace": replace, "timeout": timeout}
    if "argv" in item:
        files = item.get("files", {})
        if not (isinstance(item.get("stdin", ""), str) and isinstance(files, dict)
                and all(isinstance(text, str) for text in files.values())):
            raise _invalid(f"Probe {name} stdin must be text and files an object of relative path to text.")
        return {**probe, "argv": _texts(item["argv"], f"Probe {name} argv"), "stdin": item.get("stdin", ""),
                "files": {_relative(path): text for path, text in sorted(files.items())}}
    if not isinstance(item["callable"], str) or not CALLABLE.fullmatch(item["callable"]):
        raise _invalid(f"Probe {name} callable must look like package.module:function.")
    examples = item.get("examples")
    if "corpus" in item:  # a JSON list next to the probes, folded in so the digest covers it
        corpus = planning / _relative(item["corpus"])
        if not managed_path.check_managed_path(planning, corpus) or not corpus.is_file():
            raise _invalid(f"Probe {name} corpus {item['corpus']} is not a file in the planning folder.")
        loaded = storage.load_json(corpus)
        if not isinstance(loaded, list) or not isinstance(examples or [], list):
            raise _invalid(f"Probe {name} corpus must hold a JSON list of inputs, and examples a list.")
        examples = [*(examples or []), *loaded]
    count, seed = item.get("count", DEFAULT_COUNT), item.get("seed", 0)
    if examples is not None and (not isinstance(examples, list) or not 0 < len(examples) <= MAX_CASES):
        raise _invalid(f"Probe {name} examples must hold 1 to {MAX_CASES} inputs.")
    if type(count) is not int or not 0 < count <= MAX_CASES or type(seed) is not int:
        raise _invalid(f"Probe {name} count must be 1 to {MAX_CASES} and seed an integer.")
    return {**probe, "callable": item["callable"], "count": count, "seed": seed,
            "examples": None if examples is None else [_example(example) for example in examples]}


def load_probes(planning: Path) -> tuple[dict, str]:
    """The declared probes, validated with corpora folded in, and their digest."""
    path = planning / PROBES
    if not managed_path.check_managed_path(planning, path) or not path.is_file():
        raise SealError("differential-probes-missing", f"Declare probes in {path} first.")
    try:
        data = storage.load_json(path)
    except json.JSONDecodeError as exc:
        raise _invalid(f"{PROBES} is not JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("version") != 1 or not set(data) <= {"version", "python", "probes"}:
        raise _invalid(f"{PROBES} must be an object with version 1, probes and an optional python argv.")
    raw = data.get("probes")
    if not isinstance(raw, list) or not 0 < len(raw) <= MAX_PROBES:
        raise _invalid(f"Declare 1 to {MAX_PROBES} probes.")
    probes = [_probe(item, planning) for item in raw]
    if len({probe["id"] for probe in probes}) != len(probes):
        raise _invalid("Probe ids must be unique.")
    python = _texts(data["python"], "python") if "python" in data else None
    declared = {"version": 1, "python": python, "probes": probes}
    if (size := len(json.dumps(declared))) > MAX_DECLARED:
        raise _invalid(f"The probes come to {size >> 10} KiB with their inputs, files and corpora; keep them under "
                       f"{MAX_DECLARED >> 10} KiB so the approval listing shows every one in full.")
    return declared, mutable_inputs.digest(declared)


def _base(planning: Path, target: Path, name: str | None) -> tuple[str, str]:
    """The base ref, the default branch unless named, and its merge base with HEAD. A default that already holds
    commits made since implement-setup would hide them, so it is refused."""
    from ..implement.state import load_implementation_config

    if name is not None:
        return name, proof_inputs.resolve_base(target, name)
    if (name := git_files.first_ref(target, git_files.DEFAULT_REFS)) is None:
        raise ValueError("No default branch found to compare with; name the commit before the cleanup with --base.")
    base = proof_inputs.resolve_base(target, name)
    started = load_implementation_config(planning).get("base_commit")
    if (isinstance(started, str) and started and started != base
            and git_files.git_result(target, "merge-base", "--is-ancestor", started, base).returncode == 0):
        raise SealError("differential-base-needed", f"The default branch {name} already holds commits made since "
                        f"implement-setup started at {started}, so comparing with it would hide them; run again "
                        f"with --base {started}.")
    return name, base


def _revert(target: Path, planning: Path, base: str, copy: Path, notes: list[str],
            wanted: Callable[[str], bool] = lambda name: True) -> list[str]:
    """Return every wanted path the change touched to the base commit in the copy: base bytes back, added files gone."""
    prefix = project_copy.planning_prefix(planning, target)
    names = {*git_files.git_names(target, "diff", "--name-only", "-z", "--no-renames", "--relative", base, "--", "."),
             *git_files.git_names(target, "ls-files", "-z", "--others", "--exclude-standard", "--", ".")}
    modes = git_files.tree_modes(git_files.git_output(target, "ls-tree", "-r", "-z", base, "--", "."))
    reverted = sorted(name for name in names if not project_copy.is_left_out(name, prefix) and not mutable_inputs.is_statement(name)
                      and wanted(name))
    # Every removal comes before any restore, so a case-only rename or a restored link never loses a restored file.
    for name in reverted:
        path = copy / name
        managed_path.check_managed_path(copy, path.parent, directory=True)  # never through a link
        if path.is_symlink() or path.is_file():
            path.unlink()
        elif path.is_dir():
            shutil.rmtree(path)
        folder = path.parent  # emptied folders go too, so one renamed only in case returns as the base spells it
        while folder != copy and folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    for name in sorted(reverted, key=lambda name: modes.get(name) == "120000"):  # links last, after their targets
        path, mode = copy / name, modes.get(name)
        if mode is None:  # added since the base
            continue
        if mode == "160000":
            notes.append(f"Submodule left out of the base copy: {name}")
            continue
        managed_path.check_managed_path(copy, path.parent, directory=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        if mode == "120000":
            link = os.fsdecode(git_files.git_output(target, "cat-file", "blob", f"{base}:./{name}"))
            try:
                path.symlink_to(link, target_is_directory=(path.parent / link).is_dir())
            except OSError as exc:  # Such as links without Windows symlink rights.
                notes.append(f"Left out of the base copy: {name}: {exc}")
            continue
        # Checkout filters apply, so line endings match the working copy's other files.
        path.write_bytes(git_files.git_output(target, "cat-file", "--filters", f"{base}:./{name}"))
        if mode == "100755":
            path.chmod(0o755)
    return reverted


def _spellings(path: Path) -> list[str]:
    """A folder as output may show it: plain or resolved (macOS /var is /private/var), either slash, JSON-escaped."""
    found = set()
    for form in (path, path.resolve()):
        for spelling in (str(form), form.as_posix()):
            found.update((spelling, spelling.replace("\\", "\\\\")))
    return list(found)


def _normalizer(probe: dict, copy: Path) -> Callable[[str], str]:
    roots = [(spelling, label) for folder, label in ((copy, "<target>"), (copy.parent / "tmp", "<tmp>"))
             for spelling in _spellings(folder)]
    roots.sort(key=lambda pair: len(pair[0]), reverse=True)  # longest first: a resolved path may hold the plain one

    def normalized(text: str) -> str:
        if "paths" in probe["normalize"]:
            for spelling, label in roots:
                text = text.replace(spelling, label)
        for name in probe["normalize"]:
            for pattern, label in PATTERNS.get(name, ()):
                text = pattern.sub(label, text)
        for pattern, replacement in probe["replace"]:
            text = re.sub(pattern, replacement, text)
        return text

    return normalized


def _tree(value, normalized: Callable[[str], str]):
    if isinstance(value, str):
        return normalized(value)
    if isinstance(value, list):
        return [_tree(item, normalized) for item in value]
    if isinstance(value, dict):
        return {key: _tree(item, normalized) for key, item in value.items()}
    return value


def _failed(result: dict, limit: float) -> str | None:
    """Why a probe run failed, if it did; a timeout names the probe's limit, not the time its stop took."""
    if "stdout_bytes" not in result:
        return f"could not start: {result['stderr']}"
    if result["timed_out"]:
        return f"timed out after {wording.plural(limit, 'second')}"
    if result["stdout_truncated"] or result["stderr_truncated"]:
        return f"printed over {OUTPUT_LIMIT >> 20} MiB; narrow the probe"
    return result.get("termination_error")


class Side:
    """One copy, its scrubbed environment and how probe output there is normalized."""

    def __init__(self, copy: Path, env: dict[str, str], program: Callable[[list[str]], list[str]], python: list[str]):
        self.copy, self.env, self.program = copy, env, program
        self.python, self.written, self.runner = program(python), set(), _runner()

    def run(self, probe: dict, inputs: list | None, timeout: float) -> dict:
        """{inputs, texts} with one normalized result text per input, or {error}."""
        normalized = _normalizer(probe, self.copy)
        limit = probe["timeout"] or timeout
        if "argv" in probe:
            for name, text in probe["files"].items():
                path = self.copy / name
                try:  # Never through a link, such as the linked node_modules, into the real tree.
                    exists = managed_path.check_managed_path(self.copy, path)
                except ValueError as exc:
                    return {"error": f"cannot write probe file {name}: {exc}"}
                if exists and name not in self.written:
                    return {"error": f"probe file {name} would replace a file of the copy; name a new input file"}
                self.written.add(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("w", encoding="utf-8", newline="") as handle:
                    handle.write(text)
            unattended.check_command(probe["argv"], self.copy)
            result = execute(self.program(probe["argv"]), self.copy, prompt=probe["stdin"],
                             timeout=limit, env=self.env, inherit_env=False, output_limit=OUTPUT_LIMIT)
            if error := _failed(result, limit):
                return {"error": error}
            outcome = {"exit_code": result["returncode"], "stdout": normalized(result["stdout"]),
                       "stderr": normalized(result["stderr"])}
            return {"inputs": [None], "texts": [json.dumps(outcome, sort_keys=True)]}
        scratch = self.copy.parent / "probes"
        scratch.mkdir(exist_ok=True)
        request, answer = scratch / f"{probe['id']}.json", scratch / f"{probe['id']}.result.json"
        request.write_text(json.dumps({"callable": probe["callable"], "count": probe["count"], "seed": probe["seed"],
                                       "inputs": probe["examples"] if inputs is None else inputs,
                                       "root": str(self.copy)}), encoding="utf-8")
        answer.unlink(missing_ok=True)
        result = execute([*self.python, "-c", self.runner, str(request), str(answer)], self.copy, timeout=limit, env=self.env,
                         inherit_env=False, output_limit=OUTPUT_LIMIT)
        if error := _failed(result, limit):
            return {"error": error}
        try:
            data = json.loads(answer.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"error": f"the probe runner left no readable result (exit {result['returncode']}): "
                             f"{result['stderr'][-SHOWN:]}"}
        if not isinstance(data, dict) or "error" in data:
            return {"error": str(data.get("error") if isinstance(data, dict) else data)}
        if not (isinstance(data.get("inputs"), list) and isinstance(data.get("cases"), list)
                and len(data["inputs"]) == len(data["cases"]) and (inputs is None or data["inputs"] == inputs)):
            return {"error": "the probe runner's result does not match its request"}
        return {"inputs": data["inputs"], "texts": [json.dumps(_tree(case, normalized), sort_keys=True)
                                                    for case in data["cases"]]}


def _runner() -> str:
    """The probe runner's source, read through the runtime's digest check, so an edited copy never runs."""
    from .. import verify_sources

    try:
        return verify_sources()[probe_runner.__name__].decode("utf-8")
    except ImportError as exc:
        raise SealError("differential-runtime-changed", f"{policy.PRODUCT}'s runtime files changed since it started, so "
                        f"the probe runner cannot be trusted; start {policy.PRODUCT} again.") from exc


def _reproducer(probe: dict, item: dict | None) -> dict:
    if "argv" in probe:
        return {key: probe[key] for key in ("argv", "stdin", "files")}
    return {"callable": probe["callable"], **(item or {})}


def _shown(text: str) -> str:
    """A result as findings show it: secrets redacted the way receipts redact them, then cut to SHOWN characters.
    Comparison uses the unredacted text, so differing secrets still diverge."""
    return json.dumps(_tree(json.loads(text), redaction.redact), sort_keys=True)[:SHOWN]


def _compare(probe: dict, first: dict, second: dict, head: dict) -> tuple[dict, list[dict]]:
    """The probe's record entry and its divergences, each with the probe and input that reproduce it."""
    entry = {"id": probe["id"], "kind": "command" if "argv" in probe else "callable"}
    error = next((f"{side}: {result['error']}" for side, result in (("base", first), ("base rerun", second), ("change", head))
                  if "error" in result), None)
    if error is None and (second["texts"] != first["texts"] or head["inputs"] != first["inputs"]):
        error = ("base: two runs gave different results; declare normalizations (paths, timestamps, addresses or "
                 "replace) or keep probes from depending on files earlier runs leave")
    if error is not None:
        return {**entry, "outcome": "error", "error": redaction.redact(error), "cases": []}, []
    cases, divergences = [], []
    for index, (item, before, after) in enumerate(zip(first["inputs"], first["texts"], head["texts"])):
        digests = {"base_sha256": hashlib.sha256(before.encode()).hexdigest(),
                   "head_sha256": hashlib.sha256(after.encode()).hexdigest()}
        equal = digests["base_sha256"] == digests["head_sha256"]
        cases.append({**({"input": item} if item is not None else {}), **digests, "equal": equal})
        if not equal:
            divergences.append({"probe": probe["id"], "case": index, "reproducer": _reproducer(probe, item),
                                "base": _shown(before), "head": _shown(after)})
    return {**entry, "outcome": "diverged" if divergences else "match", "cases": cases}, divergences


def summary(probes: list[dict]) -> dict:
    """Outcome and counts derived from the probe entries; ValueError when an entry contradicts itself."""
    counts = dict.fromkeys(("probes", "cases", "matched", "diverged", "errors"), 0)
    counts["probes"] = len(probes)
    for probe in probes:
        if probe["outcome"] == "error":
            if probe["cases"] or not isinstance(probe["error"], str):
                raise ValueError("an errored probe has no cases")
            counts["errors"] += 1
            continue
        equal = [case["base_sha256"] == case["head_sha256"] for case in probe["cases"]]
        if [case["equal"] for case in probe["cases"]] != equal or not equal or probe["outcome"] != (
                "match" if all(equal) else "diverged"):
            raise ValueError("case results contradict their digests")
        counts["cases"] += len(equal)
        counts["matched"] += sum(equal)
        counts["diverged"] += len(equal) - sum(equal)
    outcome = "diverged" if counts["diverged"] else "error" if counts["errors"] else "equivalent"
    return {"outcome": outcome, "counts": counts}


def _failure(record: dict) -> SealError:
    if record["outcome"] == "diverged":
        return SealError("differential-diverged", f"{record['counts']['diverged']} case(s) behave differently on the "
                         "change than on the base; each divergence names the probe and input that reproduce it.",
                         divergences=record["divergences"][:5])
    return SealError("differential-probe-error", "Some probes ran into errors, so they prove nothing; fix them and run "
                     "differential-check again.", errors=[{"probe": probe["id"], "error": probe["error"]}
                                                           for probe in record["probes"] if probe["outcome"] == "error"])


def _approval(args, planning: Path, target: Path, declared: dict, digest: str, base_ref: str) -> dict:
    """What the probes would run, and the command that approves exactly these probes by digest."""
    python = declared["python"] or [sys.executable]
    return {"success": False, "error_code": "differential-approval-needed",
            "error": "Plan text never runs unseen: check what these probes run, then run next_command.",
            "probes_sha256": digest,
            "runs": [{**probe, **({} if "argv" in probe else {"python": python})} for probe in declared["probes"]],
            "next_command": command_args.command(
                "differential-check", "--planning-dir", str(planning), "--target-dir", str(target), "--base", base_ref,
                "--timeout", f"{args.timeout:g}", *(part for name in args.keep_env for part in ("--keep-env", name)),
                "--approve", digest)}


def run(args) -> int:
    def action() -> dict:
        planning = storage.resolve_path(args.planning_dir)
        target = mutable_inputs.target_directory(planning, args.target_dir)
        if not 0 < args.timeout <= 86400:
            raise ValueError("Use a timeout from 1 to 86400 seconds.")
        project_copy.check_kept_names(args.keep_env)
        declared, digest = load_probes(planning)
        base_ref, base = _base(planning, target, args.base)
        if hidden := diffs.hidden_paths(target):
            raise SealError("differential-hidden-index-state", "Git skips reading " + ", ".join(
                f"{path} ({flag})" for path, flag in hidden) + ", so the base copy could not match the change; clear "
                "the flags with git update-index --no-assume-unchanged or --no-skip-worktree, then run the check again.")
        if args.approve != digest:
            return _approval(args, planning, target, declared, digest, base_ref)
        if declared["python"]:
            unattended.check_command(declared["python"], target)
        started, started_at = time.monotonic(), storage.now_iso()
        # No verification lock: implement-verify holds it while it captures this command, so a divergence can stand
        # as a section's failed receipt. Writes are atomic, and the snapshot check below catches concurrent edits.
        with ThrowawayFolder(prefix="forge-differential-") as temporary:
            copies = {side: Path(temporary).resolve() / side / "target" for side in ("base", "head")}
            before = mutable_inputs.verification_snapshot(planning, target)
            head_commit = git_files.git_text(target, "rev-parse", "HEAD")
            notes = project_copy.copy_project(target, planning, copies["head"])
            project_copy.copy_project(target, planning, copies["base"])
            reverted = _revert(target, planning, base, copies["base"], notes)
            if not reverted:
                raise SealError("differential-no-change", f"Nothing differs from the base {base_ref} ({base[:12]}), so "
                                "the check would prove nothing; name the commit before the cleanup with --base.")
            sides, dropped, kept = {}, [], []
            for name, copy in copies.items():
                env, dropped, kept = project_copy.clean_environment(copy, args.keep_env, target)
                env["PYTHONHASHSEED"] = "0"  # set and dict order of strings, the same on both sides
                # A program the change adds runs from neither side's tree, so the base cannot borrow the change's.
                sides[name] = Side(copy, env, lambda argv: project_copy.program_for_copy(argv, copies["head"], target),
                                   declared["python"] or [sys.executable])
            first = [sides["base"].run(probe, None, args.timeout) for probe in declared["probes"]]

            def rerun(side: str) -> list[dict]:
                """Generated inputs come from the base's first run; the rerun and the change get exactly those."""
                return [result if "error" in result else sides[side].run(probe, result["inputs"], args.timeout)
                        for probe, result in zip(declared["probes"], first)]

            again, head = rerun("base"), rerun("head")
            project_copy.refuse_installed(Path(temporary), target)
        entries, divergences = [], []
        for probe, *results in zip(declared["probes"], first, again, head):
            entry, found = _compare(probe, *results)
            entries.append(entry)
            divergences.extend(found)
        record = {"version": 1, "kind": KIND, "claim": CLAIM, "base_ref": base_ref, "base_commit": base,
                  "head_commit": head_commit, "probes_sha256": digest, "python": declared["python"],
                  **summary(entries), "probes": entries, "divergences": divergences[:DIVERGENCES],
                  "changed_paths": reverted, "started_at": started_at, "completed_at": storage.now_iso(),
                  "seconds": round(time.monotonic() - started, 3), "snapshot": before,
                  **{key: value for key, value in (("copy_notes", notes), ("dropped_env", dropped), ("kept_env", kept))
                     if value}}
        record["record_sha256"] = mutable_inputs.digest(record)
        path = _receipt_path(planning)
        if mutable_inputs.verification_snapshot(planning, target) != before:
            raise SealError("differential-stale", "Code or plan changed during the differential check; run it again.")
        verification.archive_receipts(planning, [path])
        storage.write_json(path, record)
        shown = {"receipt_path": str(path), "outcome": record["outcome"], "claim": CLAIM, "base_ref": base_ref,
                 "base_commit": base, "counts": record["counts"], "changed_paths": len(reverted)}
        if record["outcome"] != "equivalent":
            failure = _failure(record)
            return {"success": False, "error_code": failure.code, "error": str(failure), **shown, **failure.details}
        return {"success": True, **shown}

    return sealed._respond(action)


def _checked(record) -> dict:
    """A differential record whose digest, claim, counts and outcome agree with its probe entries."""
    tampered = SealError("differential-record-invalid", "The differential record was edited or is malformed; run "
                                                        "differential-check again.")
    if not isinstance(record, dict) or record.get("kind") != KIND or record.get("version") != 1:
        raise tampered
    body = {key: value for key, value in record.items() if key != "record_sha256"}
    try:
        derived = summary(record["probes"])
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise tampered from exc
    if (record.get("record_sha256") != mutable_inputs.digest(body) or record.get("claim") != CLAIM
            or derived != {"outcome": record.get("outcome"), "counts": record.get("counts")}
            or not all(isinstance(record.get(key), str) for key in ("base_ref", "base_commit", "probes_sha256"))
            or not isinstance(record.get("snapshot"), dict) or not isinstance(record.get("divergences"), list)):
        raise tampered
    return record


def gate(planning: Path, target_dir=None) -> dict | None:
    """Final gate once probes are declared: a current, unedited record in which every probe matched."""
    path = _receipt_path(planning)
    if not os.path.lexists(planning / PROBES) and not os.path.lexists(path):
        return None
    try:
        _, digest = load_probes(planning)  # A record without its probes file fails here, so deleting it does not pass.
        if not managed_path.check_managed_path(planning, path) or not path.is_file():
            raise SealError("differential-missing", "Probes are declared; run differential-check before the final postflight.")
        record = _checked(storage.load_json(path))
        target = mutable_inputs.target_directory(planning, target_dir)
        try:
            base = proof_inputs.resolve_base(target, record["base_ref"])
        except ValueError:
            base = None
        stale = ("the probes changed" if record["probes_sha256"] != digest
                 else f"the base {record['base_ref']} moved" if base != record["base_commit"]
                 else "code or plan changed" if record["snapshot"] != mutable_inputs.verification_snapshot(planning, target)
                 else None)
        if stale:
            raise SealError("differential-stale", f"The differential record is stale: {stale}; run differential-check again.")
        if record["outcome"] != "equivalent":
            raise _failure(record)
        payload = {"success": True, "outcome": record["outcome"], "claim": CLAIM, "counts": record["counts"],
                   "base_commit": record["base_commit"], "receipt_path": str(path)}
    except SealError as exc:
        payload = {"success": False, "error_code": exc.code, "error": str(exc), **exc.details}
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        payload = {"success": False, "error_code": "differential-check-failed", "error": str(exc)}
    return gates.direct_gate("differential-equivalence", payload["success"], payload)
