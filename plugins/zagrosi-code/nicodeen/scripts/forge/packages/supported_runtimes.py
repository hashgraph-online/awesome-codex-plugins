"""Which Node and Python a project supports at the least, and which versions of a package run there."""

from __future__ import annotations

import posixpath
import re

from . import package_facts as _facts
from . import package_projects as _projects
from . import version_ranges as _ranges

ENGINES = {"npm": "Node", "pypi": "Python"}
GRAMMARS = {"npm": "npm", "pypi": "poetry"}  # Poetry's grammar holds Python's own.
STRICT = {"poetry", "pdm"}  # They take a package only if it runs on every Python that the project names. uv asks where its range begins, and the others for the Python at hand.
LINE = re.compile(r"\d+(?:\.\d+)?|==\d+(?:\.\d+)?\.\*")  # `3.9` in a `.python-version`, and what a Pipfile says so, mean the newest 3.9.
EXACT = re.compile(r"(?:={2,3}[ \t]*)?\d+(?:\.\d+){2}")  # `3.9.7` means that one alone.


class Runtimes:
    """`oldest` holds the versions of Node and Python to try, as far as the project's files state any, `said` the words that say so."""

    def __init__(self, project: _projects.Project) -> None:
        self.oldest: dict[str, list[str]] = {"npm": [], "pypi": []}
        self.said = {"npm": "", "pypi": ""}
        self.tool, self.strict = "", False  # What locks the packages where the Python is named, and whether a package has to run on just what is named there.
        for ecosystem, stated in project.runtimes.items():
            grammar, top = GRAMMARS[ecosystem], min((file.count("/") for file in stated), default=0)  # The topmost files decide.
            lowest = {low: (wanted, file) for file, wanted in stated.items() if file.count("/") == top and (low := _ranges.lowest(grammar, wanted)) and _ranges.readable(grammar, wanted)}
            least = next(reversed(_ranges.newest_first(ecosystem, lowest)), "")
            if least not in ("", "0", "0.0.0"):
                wanted, file = lowest[least]
                if ecosystem == "pypi":
                    self.tool = lock.tool if (lock := project.lock_in(ecosystem, posixpath.dirname(file))) else ""
                    self.strict = self.tool in STRICT or self.tool != "uv" and EXACT.fullmatch(wanted) is not None
                self.oldest[ecosystem], self.said[ecosystem] = self._tried(ecosystem, wanted, least), f"{wanted} ({file})"

    def runs(self, facts: _facts.Facts, number: str, has: str = "") -> bool:
        """Whether a version works with the oldest Node or Python of the project; True where either is not stated.

        Where `has`, the version in use, asks for a newer one than the project's files name, as a tool of its developers may, that one counts.
        """
        oldest = self.oldest[facts.ecosystem]
        if oldest and has in facts.releases and not self._works(facts, has, oldest):
            engine = facts.releases[has].engine
            oldest = self._tried(facts.ecosystem, engine, least) if (least := _ranges.lowest(facts.ecosystem, engine)) else []
        return not oldest or self._works(facts, number, oldest)

    def _tried(self, ecosystem: str, wanted: str, oldest: str) -> list[str]:
        """The versions to try for a range. Who writes `>=20` runs the newest 20, so a package for Node 20.9 fits; Python's tools take such a range at its word."""
        last = f"{oldest.partition('.')[0]}.999.999" if ecosystem == "npm" else f"{oldest}.999" if LINE.fullmatch(wanted) and self.tool not in {*STRICT, "uv"} else ""
        return [oldest, *([last] if last and (ecosystem == "pypi" or _ranges.allows("npm", wanted, last)) else [])]

    def _works(self, facts: _facts.Facts, number: str, oldest: list[str]) -> bool:
        ecosystem, engine = facts.ecosystem, facts.releases[number].engine
        if any(_ranges.allows(ecosystem, engine, each) is not False for each in oldest):
            return True
        if ecosystem == "npm" or self.strict or not (low := _ranges.lowest(ecosystem, engine)):
            return False  # Else `>=3.8, !=3.9.0` is fit for a project that supports 3.9 and newer, and `>=3.9, !=3.9.0` is not.
        return low != oldest[0] and _ranges.newest_first(ecosystem, {low, oldest[0]})[0] == oldest[0] and _ranges.allows(ecosystem, engine, f"{oldest[0]}.999") is True
