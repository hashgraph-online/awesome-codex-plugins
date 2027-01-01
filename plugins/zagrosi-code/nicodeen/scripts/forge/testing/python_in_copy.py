"""Keep each Python that a command starts in a copy of a project on the code of the copy, and tell where it ran the project's own or may have."""

from __future__ import annotations

from collections.abc import Iterable
import os
from pathlib import Path
import re
import shutil

from . import project_copy

# Python runs this as it starts, after the .pth files of its environment. An editable install leads it into the project, by a folder on its path or by a
# finder that knows each package, as setuptools and editables write it: here both lead into the copy. What Python takes from the project all the same is
# written down: the folder it starts in, the files it is given, and those it has imported or imports later, by whichever finder. Of the copy's files it
# only tells that a changed one was among them, as a line for each would take as long as to load a small one. An audit hook would see more, but slow down
# what is measured. A test may replace `open` or a part of `os` while it imports a module, and pyfakefs replaces them in every module, so this has its own
# of both, in names that no module holds. It is a text that is run, and the file that runs it is marked, so that coverage counts none of it.
START = """import os as shared, site, sys
import _frozen_importlib as machinery
os = type(shared)("os")
vars(os).update(vars(shared), path=machinery.module_from_spec(shared.path.__spec__))
shared.path.__spec__.loader.exec_module(os.path)
os.path.os, open = os, open
place, seen, roots, wanted = os.path.dirname(__file__), set(), {}, os.stat(target)

def root(path):  # The project in a path, by whichever name: a disk may take it in other letters, and a mount shows it in a second place.
    if path not in roots:
        above = os.path.dirname(path)
        try:
            found = os.path.samestat(os.stat(path), wanted)
        except OSError:
            found = False
        roots[path] = path if found else root(above) if above != path else None
    return roots[path]

# What may lie in the project and is none of its code: the copies, Python's own modules and the packages of its environment.
others = [os.path.realpath(path) for path in (os.path.dirname(copy), os.path.dirname(os.__file__), *site.getsitepackages())]
others = tuple(path + os.sep for path in others if root(path) not in (None, path))  # Windows also names the environment, which may be the project.

def real(path):
    try:
        return os.path.realpath(path)
    except OSError:  # From a folder that is gone.
        return ""

def own(path):
    top = root(path)
    if top and not (path + os.sep).startswith(others):
        return path[len(top.rstrip(os.sep)):]

def source(path):  # As cart.pyx for cart.cpython-313-darwin.so, which is built from it.
    if path.endswith((".so", ".pyd")):
        folder, name = os.path.split(path)
        return os.path.join(folder, name.split(".")[0] + ".pyx")
    return path

def led(path):
    if isinstance(path, list):
        return [led(part) for part in path]
    part = own(real(path)) if isinstance(path, str) else None
    return path if part is None or os.path.exists(target + part) and not os.path.exists(copy + part) else copy + part

def lead():
    sys.path[:] = [led(entry) for entry in sys.path if entry != place]
    for finder in sys.meta_path:
        module = sys.modules.get(getattr(finder, "__module__", None))
        for known in (getattr(module, "MAPPING", 0), getattr(module, "NAMESPACES", 0), getattr(finder, "_redirections", 0)):
            if isinstance(known, dict):
                known.update([(name, led(leads)) for name, leads in known.items()])

def prove():
    open(os.path.join(place, "proof"), "ab").close()

def note(path):
    if path in seen:
        return
    seen.add(path)
    path = real(path)
    part = own(path)
    if part is not None:
        with open(os.path.join(place, "used"), "ab") as used:
            used.write(os.fsencode(part[1:]) + b"\\0")
    elif source(path) in changed:
        prove()

def noted(spec):
    if getattr(spec, "has_location", False):
        note(spec.origin)
    return spec

def watch(module, find=machinery._find_spec, make=machinery.module_from_spec, noted=noted):
    module._find_spec = lambda *args, **named: noted(find(*args, **named))
    module.module_from_spec = lambda spec: make(noted(spec))

lead()
for module in (machinery, sys.modules.get("importlib.util")):  # Every import asks the first for its module, and code that loads one itself the second.
    if module:
        watch(module)
for word in getattr(sys, "orig_argv", [])[1:] or getattr(sys, "argv", []):
    if os.path.exists(word):
        note(word)
program = (getattr(sys, "argv", None) or [""])[0]
if os.path.basename(os.path.dirname(program)) in ("bin", "Scripts") and os.path.isfile(program):
    with open(program, "rb") as text:
        for line in text.read(999).splitlines():
            if line.startswith(b"__file__ = "):  # setup.py develop writes such a program for a script of the project, and it runs that one.
                note(os.fsdecode(line[12:-1]))
note(os.curdir)
for module in list(sys.modules.values()):
    if isinstance(getattr(module, "__file__", None), str):
        note(module.__file__)
if not changed:  # The copy has none of them, so all there is to see is that this ran.
    prove()
this = sys.modules.pop("sitecustomize")
try:
    import sitecustomize  # The environment's own.
except ImportError as error:
    sys.modules["sitecustomize"] = this
    if getattr(error, "name", "sitecustomize") != "sitecustomize":
        raise
finally:
    lead()  # It may lead into the project as well.
"""
# Where a command names Python's folders itself, as in env PYTHONPATH=lib python, but not in dict(env, PYTHONPATH=lib).
OWN_PATH = re.compile(r"(?<![\w,(:])(?<!, )PYTHONPATH=")
PYTHON = (".py", ".pyw", ".pyx")  # A stub, .pyi, never runs.


def _place(copy: Path) -> Path:
    return copy.with_name(f"{copy.name}-python")


def start(target: Path, copy: Path, changed: Iterable[str] = ()) -> Path:
    """The folder, beside a copy, that keeps each Python on the copy's code once it stands first on PYTHONPATH, and tells whether one loaded a changed
    file there. What an older editable install tells of the project, such as its version, lies in the project, where Git ignores it: the copy gets it
    too."""
    place = _place(copy)
    place.mkdir(exist_ok=True)
    names = {"target": os.path.realpath(target), "copy": str(copy),
             "changed": {os.path.realpath(copy / name) for name in changed if name.endswith(PYTHON) and (copy / name).is_file()}}
    (place / "sitecustomize.py").write_text(f"exec({START!r}, dict({names!r}, __file__=__file__))  # pragma: no cover\n", encoding="utf-8")
    for known in (*target.glob("*.egg-info"), *target.glob("*/*.egg-info")):
        led = copy / known.relative_to(target)
        if os.path.isdir(known) and led.parent.is_dir() and not led.exists():
            shutil.copytree(known, led)
    return place


def keep_first(argv: list[str], place: Path) -> list[str]:
    """The command with that folder first also where it sets PYTHONPATH itself."""
    return [OWN_PATH.sub(lambda _: f"PYTHONPATH={place}{os.pathsep}", word) for word in argv]


def refuse_own_code(target: Path, place: Path, shared: Iterable[str]) -> None:
    """Refuse a run in which Python used the target itself, other than what is installed there and the places that Git ignores and that are told."""
    used = place / "used"
    for path in (target / name for name in dict.fromkeys(os.fsdecode(used.read_bytes()).split("\0")[:-1])) if used.exists() else ():
        if not project_copy._installed(target, path) and not any(path.is_relative_to(target / known) for known in shared):
            raise ValueError(f"Python used {path}, the project's own, in place of what the copy has. Either the command leads there, so name files from "
                             "the top folder, where it starts, or an editable install does and can't be led to the copy, such as one to a folder that "
                             "one version lacks.")


def doubt(note: str, copies: Iterable[Path], changed: Iterable[str]) -> str:
    """The note on what ran in these copies, and a doubt where files of Python differ but nothing shows that a copy ran its own: none of those that it
    has was seen to load from there, or, where it has none, no Python told that it ran."""
    silent = [copy.name for copy in copies if not (_place(copy) / "proof").exists()]
    if not silent or not any(name.endswith(PYTHON) for name in changed):
        return note
    return (f"{note} None of the Python files that differ was seen to load from the {' or '.join(silent)} copy: the command may not run them, or may "
            "have run the project's own.").lstrip()
