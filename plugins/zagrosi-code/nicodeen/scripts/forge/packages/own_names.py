"""What a repository calls its own packages, those included whose manifests are not read for what they ask, so that nobody looks them up."""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Iterable, Iterator

from . import package_files as _files
from . import package_locks as _locks
from . import package_rows as _rows
from . import python_manifests as _python
from . import setup_scripts as _setup

LARGEST = 1024 * 1024
Name = tuple[str, str]  # Ecosystem and name.


def told(file: str, text: str) -> Iterator[Name]:
    """The names that one manifest gives its own package."""
    kind = posixpath.basename(file)
    ecosystem = _files.MANIFESTS.get(kind, "")
    if kind.startswith("setup."):
        names = _setup.names(text)[0] if kind == "setup.py" else [_python.setup_name(text)]
    else:
        data = _files.parsed(file, text)
        names = [data.get("name") if ecosystem == "npm" else _python.called(data)[0]]
    for name in names:
        if isinstance(name, str) and _rows.valid(ecosystem, name):
            yield ecosystem, _rows.python_name(name) if ecosystem == "pypi" else name


def around(places: Iterable[tuple[Callable[[str, int], bytes], list[str]]]) -> dict[Name, str]:
    """The names in the manifests among some files, each with the file that it stands in. With the files comes what reads them."""
    found: dict[Name, str] = {}
    for data, file in ((data, file) for data, files in places for file in files if posixpath.basename(file) in _files.MANIFESTS):
        try:
            found |= dict.fromkeys(told(file, _locks.decoded(data(file, LARGEST))), file)
        except (OSError, ValueError, RecursionError):
            continue  # What cannot be read gives no name away.
    return found
