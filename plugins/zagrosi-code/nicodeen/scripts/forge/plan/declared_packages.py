"""The Python packages that a project asks for or locks, to tell an import of one from an import of the project's own code."""
import posixpath
import re

from ..core import storage
from ..packages import own_names, package_files, package_rows, python_manifests

LOCKS = ("uv.lock", "poetry.lock", "pdm.lock")
OWN = ("pyproject.toml", "setup.cfg", "setup.py")  # They say what the project calls itself.
LOCKED = re.compile(r'^name = "([^"]+)"', re.MULTILINE)  # The names alone: to parse a large lockfile takes half a second.


def declared(root, names):
    """The Python packages that a project asks for or locks, as far as its files can be read, without those that it holds itself."""
    found, own = set(), set()
    for path in names:
        name, rows = posixpath.basename(path), ()
        if name not in (*LOCKS, *OWN) and (name in package_files.MANIFESTS or not package_files.manifest(path)):
            continue
        try:
            text = storage.read_no_follow(str(root / path), 4 << 20).decode("utf-8-sig")
            if name in OWN:
                own.update(called for _, called in own_names.told(path, text))
            if name in LOCKS:
                found.update(map(package_rows.python_name, LOCKED.findall(text)))
            elif name == "pyproject.toml":
                rows = python_manifests.pyproject(path, package_files.parsed(path, text))
            elif name not in OWN:
                rows = python_manifests.requirements(path, text).rows
        except (OSError, ValueError, RecursionError):
            continue  # Its packages then count as possible users, which says too much and hides nothing.
        found.update(row.name for row in rows if row.local != "file")
    return found - own
