"""Keep what was read of a repository's issues, out of Git and for all of its working trees: the list, its verdicts, what was sent, and what is not for everyone."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
import tempfile
from typing import Any

from ..changes import provenance as _provenance
from ..core import policy as _policy
from ..core import storage as _storage
from ..implement import session_links as _session_links
from . import issue_reader as _issue_reader
from . import issue_text as _issue_text

STORE = "nicodeen/issues"  # In Git's own folder, beside the states that undo saves: all working trees share it, and it outlives them.
OWN = ("numbers", "open", "labels", "most", "seen")  # What each working tree has for itself: the list it asked for, and what `issues read` showed in it.

Kept = dict[str, Any]


@dataclass(frozen=True)
class Shelf:
    """The file that keeps one repository's issues, as one working tree sees it."""

    path: Path
    tree: str

    def load(self) -> Kept:
        kept = {"issues": {}, "closed": [], "verdicts": [], "read": {}, "sent": {}, "private": {}, "trees": {}} | (self._stored() if self.path.exists() else {})
        kept |= {"numbers": [], "open": 0, "labels": [], "most": 0, "seen": {}} | kept["trees"].get(self.tree, {})
        return kept | {"numbers": [number for number in kept["numbers"] if str(number) in kept["issues"]]}  # Another tree may have found one closed.

    def _stored(self) -> Kept:
        with suppress(ValueError):
            if isinstance(stored := _storage.load_json(self.path), dict):
                return stored
        raise ValueError(f"{self.path} is damaged. Delete it to go on: the issues are read again. With it go the verdicts, the note of what was sent from here, and what "
                         "private issues say, which no public draft may repeat.")

    def change(self, mutator: Callable[[Kept], None]) -> Kept:
        with _storage.file_lock(self.path):
            kept = self.load()
            mutator(kept)
            trees = {tree: own for tree, own in kept["trees"].items() if Path(tree).is_dir()} | {self.tree: {key: kept[key] for key in OWN}}
            _storage.write_json(self.path, {key: value for key, value in kept.items() if key not in OWN} | {"trees": trees})
        return kept


def _tree(root: Path) -> str:
    """The top of this working tree, or outside Git the folder itself."""
    try:
        return str(_provenance.repo_root(root))
    except ValueError:
        return str(root)


def _folders(root: Path) -> list[Path]:
    """Where shelves may stand: in Git's own folder, and in this working tree, beside the verdicts and drafts that the skill writes."""
    common = _session_links.git_common_dir(root)
    return [*([common / STORE] if common else []), Path(_tree(root)) / _policy.STATE_DIRS[0] / "issues"]


def shelf(root: Path, place: _issue_reader.Place) -> Shelf:
    """The shelf of one repository: in Git's own folder or, where a sandbox closes that, in this working tree."""
    *shared, own = _folders(root)
    folder = Path(_storage.ignored_folder(str(own.parent), own.name))
    for common in shared:
        with suppress(OSError):
            common.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryFile(dir=common):
                folder = common
    return Shelf(folder / ("~".join(place).lower() + ".json"), _tree(root))


def everywhere(root: Path, name: str = "*~*~*.json") -> list[Shelf]:
    """The shelves of this name, wherever they stand."""
    tree = _tree(root)
    return [Shelf(path, tree) for folder in _folders(root) for path in sorted(folder.glob(name))]


def whole(root: Path, place: _issue_reader.Place, about: dict[str, Any], number: int, *, shown: bool = False) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """An issue and the whole text of each of its parts, which `shown` says the agent gets to read now."""
    issue = _issue_reader.thread(place, number)
    parts = _issue_text.parts(issue, _issue_reader.writers(place, about, [issue, *issue["comments"]]))
    title, state = _issue_text.headline(issue["title"]), _issue_reader.state(issue)

    def put(kept: Kept) -> None:
        kept["read"][str(number)] = [issue["updatedAt"], issue["comment_count"], _issue_text.says(title, state, parts)]
        if shown:
            kept["seen"][str(number)] = _unsent(kept, title, state, parts)
        hold_back(kept, about, number, title, parts)

    try:
        shelf(root, place).change(put)
    except OSError:  # What anyone can read is shown even where nothing can be kept.
        if about["reach"] != _issue_reader.EVERYONE:
            raise
    return issue, parts


def unread(root: Path, place: _issue_reader.Place, issue: dict[str, Any]) -> bool:
    """Whether an issue says anything that `issues read` did not show in this working tree, but for what was sent from here."""
    kept = shelf(root, place).load()
    return kept["seen"].get(str(issue["number"])) != _unsent(kept, issue["title"], issue["state"], issue["parts"])


def _unsent(kept: Kept, title: str, state: str, parts: list[dict[str, Any]]) -> str:
    return _issue_text.says(title, state, [part for part in parts if not sent(kept, part)])


def sent(kept: Kept, part: dict[str, Any]) -> bool:
    """Whether a comment stands as it went out from here, on the user's word: it tells them nothing new."""
    return part["edited"] is None and part["url"].partition("#")[2] in {url.partition("#")[2] for url in kept["sent"].values() if "#" in url}


def hold_back(kept: Kept, about: dict[str, Any], number: int, title: str, parts: list[dict[str, Any]]) -> None:
    """Remember what an issue says that not everyone can read, so that a draft which repeats it goes to no place that more people can."""
    if about["reach"] != _issue_reader.EVERYONE:
        name = f"{about['nameWithOwner']}#{number}"
        kept["private"][name] = list(dict.fromkeys([*kept["private"].get(name, ()), title, *(text for part in parts for text in (part["text"], *part["hidden"]))]))


def held_back(root: Path) -> dict[tuple[str, str], list[str]]:
    """Every such issue that was read here, by its server and its name, with what it says."""
    found: dict[tuple[str, str], list[str]] = {}
    for one in everywhere(root):
        for name, texts in one.load()["private"].items():
            found.setdefault((one.path.name.partition("~")[0], name), []).extend(texts)
    return found


def stay_private(names: list[str], reach: str, within: Path, *files: Path) -> None:
    """Refuse to write what issues say into a folder that Git would carry to people whom they do not reach, or may."""
    if reach == _issue_reader.EVERYONE:
        return
    tops = set()
    for path in (within / "any page", *files):
        try:
            top = _provenance.repo_root(next(parent for parent in path.parents if parent.is_dir()))
        except ValueError:  # Git holds nothing outside a repository.
            continue
        if _provenance.git(top, "check-ignore", "-q", str(path), check=False) is None or _provenance.git(top, "ls-files", "--", str(within), check=False):
            tops.add(top)
    if other := next((name for top in sorted(tops) for name, there in _issue_reader.beside(top) if _issue_reader.wider(there, reach)), None):
        raise ValueError(f"{', '.join(names)} {'is' if len(names) == 1 else 'are'} {_issue_reader.readable_by(reach)}, and Git would carry {within} to {other}, which more people can "
                         "read, or may. Use a folder that Git leaves out: name it in .gitignore, and take what Git holds of it already out with `git rm --cached`. Name the issue in no "
                         "commit, branch or pull request.")
