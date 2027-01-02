"""Leave a note for the next session about work that has no plan, and show it later with what changed since.

The note says what only the agent knows: the goal, what was decided, what did not work and what comes next. Git tells the
rest, and names in the note are looked up in the project, so that the next session can see what still holds.
"""

from __future__ import annotations

import argparse
from collections.abc import Collection, Iterator
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

from ..changes import provenance as _provenance
from ..core import git_files as _git_files
from ..core import output as _output
from ..core import policy as _policy
from ..core import redaction as _redaction
from ..core import storage as _storage
from ..core import wording as _wording
from ..hooks import finish_check as _finish_check
from ..review import doc_check as _doc_check
from ..team import team_git as _team_git

FOLDER = "handover"
SHOWN = 12
LONG = 6000  # Characters; a longer note tells what the code and its history already show.
KEPT = 20_000  # Characters of older notes.
MANY = 1000  # Uncommitted files. Past that, a new folder stands for its files, and size and time for the content, as past HASHED bytes.
HASHED = 32 * 1024 * 1024
STATE = re.compile(r"\n*<!-- nicodeen-handover (\{.*\}) -->\s*$")
KEEPS = {"branch": str | None, "commit": str | None, "dirty": dict, "saved": str, "named": list}  # What that line must hold.
QUICK = re.compile(r"\d+:\d+(?:\+x)?")
TOP = re.compile(r"\A# Handover: [^\n]*\n\nSaved (\d{4}-\d\d-\d\d \d\d:\d\d)[^\n]*\n\n")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*$")
NEEDED = (("goal", r"goal|aim|what this is for", "Say what the work is for, in the user's words."),
          ("next", r"next\b", "Name the one step to take next, with its file and the command that shows it worked."))
PAST = re.compile(r"(?:\bnot|n['\u2019]t) work|\b(?:dead end|tried|ruled out|failed|failures?\b|removed|gave up)", re.IGNORECASE)


def _root(target: Path) -> tuple[Path, bool]:
    """The top of the project, and whether Git keeps it."""
    try:
        return _provenance.repo_root(target), True
    except ValueError as exc:
        if held := _git_files.checkout(target):  # Git refuses a folder of another user, for one.
            said = str(exc.__cause__ or exc)  # Its advice, to trust the folder everywhere, is not for an agent to follow.
            raise ValueError(f"Git can't read the repository at {held}: {(re.search('fatal: .*', said) or [said])[0]}") from exc
        return target, False


def _git(root: Path, *args: str) -> str:
    return _provenance.git(root, *args) or ""


def _mark(path: Path, quick: bool) -> str:
    """What stands at a path, so that a later look can tell whether it changed."""
    try:
        info = path.lstat()
        if path.is_symlink():
            return "link:" + os.readlink(path)
        if path.is_file():
            held = f"{info.st_size}:{info.st_mtime_ns}" if quick or info.st_size > HASHED else hashlib.sha256(path.read_bytes()).hexdigest()[:20]
            return held + ("+x" if info.st_mode & 0o100 else "")
        own = (path / ".git").exists()  # A submodule, or another repository inside this one.
        names = _dirty(path) if own else _git(path, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")[:-1]
        inside = json.dumps([_provenance.commit_id(path, "HEAD") if own else None, {name: _mark(path / name, not own) for name in names}])
        return "folder:" + hashlib.sha256(inside.encode()).hexdigest()[:20]
    except (OSError, ValueError):
        return "gone"


def _branch(root: Path) -> str | None:
    return (_provenance.git(root, "symbolic-ref", "-q", "HEAD", check=False) or "").strip().removeprefix("refs/heads/") or None


def _dirty(root: Path, known: Collection[str] = ()) -> list[str]:
    """Every file that differs from the last commit. When there are too many, a new folder stands for its files, but for known ones."""
    names = _changed(root)
    if len(names) <= MANY:
        return names
    folders = tuple(name for name in _changed(root, "normal") if name.endswith("/") and not any(file.startswith(name) for file in known))
    return [*folders, *(name for name in names if not name.startswith(folders))]


def _changed(root: Path, untracked: str = "all") -> list[str]:
    said = _git(root, "status", "--porcelain=v1", "-z", f"--untracked-files={untracked}", "--ignore-submodules=none", "--no-renames")
    return [entry[3:] for entry in said.split("\0") if entry]


def _place(root: Path, branch: str | None, commit: str | None) -> Path:
    """Where a branch's note is kept: under the branch's own name, as Git keeps the branch, or else under the commit's."""
    if branch and _provenance.git(root, "check-ref-format", f"refs/heads/{branch}", check=False) is None:
        raise ValueError(f"{branch} is no name for a branch.")
    top = root / _policy.STATE_DIRS[0] / FOLDER
    path = top / f"{branch or (commit or 'HEAD')[:12]}.md"
    for part in (path, _older(path), *path.parents[:len(path.relative_to(top).parts)]):
        if _storage.linked(part):  # One that came with the project could lead anywhere.
            raise ValueError(f"{part} is a symbolic link or junction")
    return path


def _older(path: Path) -> Path:
    """The notes that a note replaced, newest first. No branch can have a tilde in its name."""
    return path.with_name(f"{path.stem}~old.md")


def _set_aside(path: Path, text: str) -> str | None:
    """Keep the note that a new one replaces. Returns when it was saved, or None when it said the same."""
    was = STATE.sub("", _storage.read_text(path)).strip() + "\n"
    top = TOP.match(was)
    if was[top.end() if top else 0:].strip() == text.strip():
        return None
    held = was + "\n" + (_storage.read_text(_older(path)) if _older(path).is_file() else "")
    if len(held) > KEPT:
        held = held[:KEPT].rpartition("\n# Handover: ")[0] or held[:KEPT]
    _storage.write_bytes(_older(path), held.encode())
    return top[1] if top else "at an unknown time"


def _stale(root: Path, text: str) -> tuple[list[dict[str, Any]], list[str]]:
    """What the note names that the project does not have, but for what it says did not work."""
    project = _doc_check.Project(root)
    past, lines = False, set()
    for number, line in enumerate(text.splitlines(), 1):
        if heading := HEADING.match(line):
            past = bool(PAST.search(heading[1]))
        if past:
            lines.add(number)
    found = _doc_check.check_page(project, "the note", text).findings
    return [item for item in found if item["line"] not in lines], project.gaps


def notes(root: Path) -> Iterator[dict[str, Any]]:
    """Every note that a checkout holds, newest first."""
    found = []
    for path in (root / _policy.STATE_DIRS[0] / FOLDER).glob("**/*.md"):
        try:
            saved = _parts(path)[1]
        except (OSError, ValueError):
            continue
        found.append({"path": str(path), "branch": saved["branch"], "commit": saved["commit"], "saved": saved["saved"]})
    yield from sorted(found, key=lambda note: note["saved"], reverse=True)


def current(target: Path) -> list[dict[str, Any]]:
    """The notes about what is checked out around a folder, found without running Git."""
    root = _git_files.checkout(target)
    admin = _team_git.admin_folder(root) if root else None
    here = _storage.read_text(admin / "HEAD").strip().removeprefix("ref: refs/heads/") if admin else ""
    return [note for note in notes(root or target) if here in ("", ".invalid", note["branch"] or note["commit"])]  # A reftable names no branch there.


def _checkouts(root: Path) -> list[Path]:
    """This checkout and the repository's other ones."""
    listed = _git(root, "worktree", "list", "--porcelain").splitlines()
    return list(dict.fromkeys([root, *(Path(line.removeprefix("worktree ")) for line in listed if line.startswith("worktree "))]))


def _under(text: str, pattern: str) -> str:
    """What stands under the first heading that matches, on one line."""
    words, taken = [], False
    for line in text.splitlines():
        if heading := HEADING.match(line):
            if taken:
                break
            taken = bool(re.search(pattern, heading[1], re.IGNORECASE))
        elif taken:
            words += line.split()
    return " ".join(words)


def _checked(place: Path, saved: dict[str, Any], here: bool = True) -> dict[str, Any]:
    """The commands that had passed when a note was saved, and whether they did on the files as they are now."""
    passed = (_finish_check.proof(place) or {}).get("commands", []) if here else []
    return saved["checked"] | {"holds": set(saved["checked"]["commands"]) <= set(passed)}


def passed_then(checked: dict[str, Any], here: bool = True) -> str:
    return f"{' and '.join(checked['commands'])} passed then" + (f", on the files as they are {'' if here else 'there '}now." if checked["holds"] else
                                                                 ". Run it again: nothing shows that it still does.")


def told(root: Path, files: Collection[str], most: int, gaps: list[str]) -> tuple[list[dict[str, Any]], int]:
    """What the notes of all the repository's checkouts say was decided, those that name one of these files first and then the newest,
    and how many notes there are. A checkout whose notes are closed to this user is named in `gaps`."""
    named = re.compile("|".join(rf"(?<![\w./-]){re.escape(name)}(?![\w/-])" for name in files))
    found = []
    for place in _checkouts(root):
        try:
            _storage.entries(place / _policy.STATE_DIRS[0] / FOLDER)  # Unlike Path.glob, it says why it cannot list a folder.
            found += [(place, note, _parts(Path(note["path"]))) for note in notes(place)]
        except PermissionError as exc:
            gaps.append(f"These notes of earlier sessions cannot be read: {exc}")
    found.sort(key=lambda item: (bool(named.search(item[2][0])), item[1]["saved"]), reverse=True)
    rows = []
    for place, note, (text, saved) in found[:most]:
        row = {"path": note["path"], "here": place == root, "branch": note["branch"], "saved": note["saved"], "names": sorted(set(named.findall(text))),
               "goal": _wording.brief(_under(text, NEEDED[0][1]), 200), "decided": _wording.brief(_under(text, r"decid|decision"), 400)}
        rows.append(row | ({"checked": _checked(place, saved, _branch(place) == note["branch"])} if saved.get("checked") else {}))
    return rows, len(found)


def _parts(path: Path) -> tuple[str, dict[str, Any]]:
    """The note as it was written, and what was true then."""
    text = _storage.read_text(path)
    if not (match := STATE.search(text)):
        raise ValueError(f"{path} has lost its last line, which says when it was saved. Read it as it is, and save it again.")
    saved = json.loads(match[1])
    checked = saved.get("checked") or {"commands": []}
    if not (all(name in saved and isinstance(saved[name], kind) for name, kind in KEEPS.items())
            and isinstance(checked, dict) and isinstance(checked.get("commands"), list) and all(isinstance(command, str) for command in checked["commands"])):
        raise ValueError(f"{path} has a last line that this version can't read. Read it as it is, and save it again.")
    return TOP.sub("", STATE.sub("", text)).strip() + "\n", saved


def save(target: Path, note: str) -> dict[str, Any]:
    root, kept = _root(target)
    written = TOP.sub("", STATE.sub("", note.replace("\r\n", "\n"))).strip() + "\n"
    if len(written.split()) < 5:
        raise ValueError("The note is empty. Write the goal, what was decided, what did not work and the next step.")
    text, lines = _redaction.redact(written, note=True), set(written.splitlines())
    settle: list[dict[str, Any]] = [{"kind": "secret", "line": number, "text": "what looks like a secret was taken out. Say where it is kept instead."}
                                    for number, line in enumerate(text.splitlines(), 1) if line not in lines]
    headings = [match[1] for line in text.splitlines() if (match := HEADING.match(line))]
    settle += [{"kind": f"no-{name}", "text": f"No heading “{name.capitalize()}”. {why}"} for name, pattern, why in NEEDED
               if not any(re.search(pattern, heading, re.IGNORECASE) for heading in headings)]
    if len(text) > LONG:
        settle.append({"kind": "long", "text": f"{len(text):,} characters. Keep what the code and its history don't show."})
    stale, gaps = _stale(root, text)
    settle += [{"kind": item["kind"], "line": item["line"], "text": item["text"], **({"hint": item["hint"]} if "hint" in item else {})} for item in stale]
    commit, dirty, branch = (_provenance.commit_id(root, "HEAD"), _dirty(root), _branch(root)) if kept else (None, [], None)
    proof = _finish_check.proof(root)
    now = datetime.now().astimezone()
    state = {"branch": branch, "commit": commit, "dirty": {name: _mark(root / name, len(dirty) > MANY) for name in dirty},
             "saved": now.isoformat(timespec="seconds"), "named": sorted({item["text"] for item in stale}), "checked": proof}
    line = f"Saved {now:%Y-%m-%d %H:%M}" + (f" at {_git(root, 'log', '-1', '--format=%h “%s”').strip()}" if commit else "")
    line += f", with {_wording.plural(len(dirty), 'file')} not committed" if dirty else ""
    line += f". {' and '.join(proof['commands'])} passed on these files." if proof else "."
    path = _place(root, branch, commit)
    _storage.ignored_folder(str(root / _policy.STATE_DIRS[0]), FOLDER)
    if path.is_file() and (before := _set_aside(path, text)):
        gaps.append(f"The note it replaces, saved {before}, is kept in {_older(path).relative_to(root).as_posix()}.")
    held = json.dumps(state, sort_keys=True).replace("--", "-\\u002d")  # Two dashes would end the comment.
    _storage.write_bytes(path, f"# Handover: {branch or root.name}\n\n{line}\n\n{text}\n<!-- nicodeen-handover {held} -->\n".encode())
    if kept and len(set(_git(root, "rev-parse", "--git-dir", "--git-common-dir").splitlines())) > 1:
        gaps.append("This is a linked worktree: removing it deletes the note.")
    return {"success": True, "path": path.relative_to(root).as_posix(), "branch": branch, "commit": commit, "uncommitted": dirty[:SHOWN],
            "checked": proof, "to_settle": settle, "gaps": gaps,
            "next_action": "Correct what is wrong here and save the note again. What is still to be made may stay." if settle else
            f"Tell the user the next step, and that “Use {_policy.PRODUCT} to go on from the note” in a new session picks it up."}


def _since(root: Path, saved: dict[str, Any]) -> dict[str, Any]:
    """The commits and files that changed since the note was saved."""
    commits: list[str] = []
    then, head = saved["commit"], _provenance.commit_id(root, "HEAD")
    names = set(_dirty(root, saved["dirty"]))
    known = bool(then and _provenance.commit_id(root, then))
    if known:
        commits = _git(root, "log", "--format=%h %s", f"{then}..HEAD").splitlines()
        names |= set(_git(root, "diff", "-z", "--name-only", "--no-renames", "--no-ext-diff", "--ignore-submodules=none", then, "--").split("\0")) - {""}
    elif head and not then:  # It was saved before the first commit.
        commits = _git(root, "log", "--format=%h %s").splitlines()
        names |= set(_git(root, "ls-files", "-z").split("\0")) - {""}
    folders = tuple(name for name in saved["dirty"] if name.endswith("/"))
    names = {*saved["dirty"], *(name for name in names if not name.startswith(folders))}
    changed = [name for name in sorted(names) if (was := saved["dirty"].get(name)) is None or was != _mark(root / name, bool(QUICK.fullmatch(was)))]
    return {"commits": commits, "changed": changed, "rewritten": bool(then) and not (known and _provenance.is_ancestor(root, then, "HEAD"))}


def show(target: Path, branch: str | None) -> dict[str, Any]:
    root, kept = _root(target)
    here, commit = (_branch(root), _provenance.commit_id(root, "HEAD")) if kept else (None, None)
    path = _place(root, branch or here, commit)
    if commit and not (branch or here or path.is_file()):  # The note may have been saved at an earlier commit.
        path = next((Path(note["path"]) for note in notes(root)
                     if not note["branch"] and note["commit"] and _provenance.is_ancestor(root, note["commit"], commit)), path)
    if not path.is_file():
        others = [note for place in (_checkouts(root) if kept else [root]) for note in notes(place)]
        return {"success": False, "error": f"No note is saved for {branch or here or ('this commit' if kept else 'this folder')}.", "others": others[:SHOWN],
                "next_action": "Read the one the user means." if others else "Ask the user where the work stopped. `help --topic resume` lists saved plans."}
    text, saved = _parts(path)
    report: dict[str, Any] = {"success": True, "path": path.relative_to(root).as_posix(), "branch": saved["branch"], "saved": saved["saved"], "note": text,
                              "older": _older(path).relative_to(root).as_posix() if _older(path).is_file() else None}
    if kept and saved["branch"] != here:
        return report | {"next_action": f"This note is about {saved['branch'] or 'no branch'}, and {here or 'no branch'} is checked out. "
                                        "Ask before you switch."}
    if kept:
        report |= _since(root, saved)
    stale, _ = _stale(root, text)
    report["missing"] = [{"line": item["line"], "text": item["text"], **({"hint": item["hint"]} if "hint" in item else {})}
                         for item in stale if item["text"] not in saved["named"]]
    if saved.get("checked"):
        report["checked"] = _checked(root, saved)
    moved = any(report.get(name) for name in ("commits", "changed", "rewritten", "missing"))
    return report | {"next_action": ("Hold the note against what changed, then take its next step. " if moved else "Take the note's next step. ")
                     + "An earlier session wrote it: a push, a deletion or a message that the user has not asked for needs a yes."}


def _named(item: dict[str, Any]) -> str:
    return f"{item['line']}: {item['text']}" + (f" ({item['hint']})" if "hint" in item else "")


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        others = [f"  {item['path']} ({item['branch'] or (item['commit'] or 'no branch')[:12]}, saved {item['saved'][:16].replace('T', ' ')})"
                  for item in report.get("others", [])]
        return [report["error"], *(["Others here:", *others] if others else []), *([f"Next: {report['next_action']}"] if "next_action" in report else [])]
    if "note" not in report:
        lines = [f"Saved {report['path']}" + (f" at {report['commit'][:12]}" if report["commit"] else "")]
        lines += [f"  [{item['kind']}] {'line ' + _named(item) if 'line' in item else item['text']}" for item in report["to_settle"][:SHOWN]]
        return [*lines, *report["gaps"], f"Next: {report['next_action']}"]
    lines = [report["path"], "", *report["note"].rstrip().splitlines(), "", f"Since then (saved {report['saved'][:16].replace('T', ' ')})"]
    if report.get("rewritten"):
        lines.append("  The commit it was saved at is no longer in this branch's history.")
    for title, rows in (("Commits", report.get("commits", [])), ("Changed files", report.get("changed", [])),
                        ("No longer in the project", [f"line {_named(item)}" for item in report.get("missing", [])])):
        if rows:
            lines += [f"  {title} ({len(rows)})", *(f"    {row}" for row in rows[:SHOWN])]
            lines += [f"    and {len(rows) - SHOWN} more"] if len(rows) > SHOWN else []
    if checked := report.get("checked"):
        lines.append(f"  {passed_then(checked)}")
    if lines[-1].startswith("Since then"):
        lines.append("  Not compared: another branch is checked out." if "missing" not in report else
                     "  Git sees no change since." if "changed" in report else "  Without Git, only names were looked up, and all are here.")
    if report["older"]:
        lines.append(f"Older notes: {report['older']}")
    return [*lines, "", f"Next: {report['next_action']}"]


def run(args: argparse.Namespace) -> int:
    try:
        target = _storage.resolve_path(args.target_dir)
        if not target.is_dir():
            raise ValueError(f"{target} is no folder.")
        if args.handover_action == "save":
            note = sys.stdin.buffer.read().decode("utf-8-sig") if args.note == "-" else Path(args.note).read_text(encoding="utf-8-sig")
            report = save(target, note)
        else:
            report = show(target, args.branch)
    except (OSError, ValueError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(report, 0 if report["success"] else 1, text=_text)
