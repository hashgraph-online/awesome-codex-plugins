"""Fresh verified runtimes with explicit, lazy module access for tests."""

from __future__ import annotations

import importlib
import importlib.util
import itertools
from contextlib import contextmanager
from contextvars import ContextVar
import sys
from pathlib import Path
from types import ModuleType


FORGE = Path(__file__).resolve().parents[1] / "scripts/forge"
_LOADED = itertools.count()  # Two threads may load one within a tick of the clock.
_SCOPED_ENTRYPOINTS: ContextVar[list[ModuleType] | None] = ContextVar("test_runtime_scope", default=None)


@contextmanager
def runtime_scope():
    """Release only imports owned by this scope; outer and unscoped runtimes live on."""
    entrypoints = []
    token = _SCOPED_ENTRYPOINTS.set(entrypoints)
    try:
        yield
    finally:
        _SCOPED_ENTRYPOINTS.reset(token)
        namespaces, loaders = set(), set()
        for entrypoint in entrypoints:
            namespaces.add(entrypoint.__name__)
            package = getattr(entrypoint, "_runtime", None)
            if package is not None:
                namespaces.add(package.__name__)
                loaders.add(id(package.__loader__))
        sys.meta_path[:] = [finder for finder in sys.meta_path if id(finder) not in loaders]
        for name in tuple(sys.modules):
            if name.partition(".")[0] in namespaces:
                del sys.modules[name]


def load_entrypoint(script: Path) -> ModuleType:
    name = f"forge_entrypoint_test_{next(_LOADED)}"
    spec = importlib.util.spec_from_file_location(name, script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    if (entrypoints := _SCOPED_ENTRYPOINTS.get()) is not None:
        entrypoints.append(module)
    spec.loader.exec_module(module)
    return module


def module_file(name: str, forge: Path = FORGE) -> Path:
    """The source of the runtime module called `name`, whichever folder holds it: file names are unique."""
    found, = forge.rglob(f"{name}.py")
    return found


def module_name(package: ModuleType, name: str) -> str:
    """The import name of the runtime module called `name`, whichever folder holds it."""
    found = [full for path, full in package.MODULE_NAMES.items() if path.rpartition("/")[2] == f"{name}.py"]
    if len(found) != 1:
        raise AttributeError(f"{len(found)} runtime modules are called {name}")
    return found[0]


def loaded_modules(package: ModuleType) -> set[str]:
    """The runtime modules imported so far, by file name."""
    return {Path(path).stem for path, full in package.MODULE_NAMES.items() if full in sys.modules} - {"__init__"}


class Runtime:
    """Load only requested modules; each instance keeps patches isolated. `forge.guardrails` finds the module in its folder."""

    def __init__(self, entrypoint: ModuleType):
        self.entrypoint = entrypoint
        self.package = entrypoint.load_runtime()

    def __getattr__(self, name: str) -> ModuleType:
        module = importlib.import_module(module_name(self.package, name))
        setattr(self, name, module)
        return module

    def patch(self, monkeypatch, folder: str, name: str, value) -> None:
        """Set a name in every module of a folder that has it: each module that imports a function or a limit holds its own."""
        modules = [getattr(self, Path(path).stem) for path in self.package.MODULE_NAMES
                   if path.split("/")[1] == folder and not path.endswith("/__init__.py")]
        holding = [module for module in modules if hasattr(module, name)]
        if not holding:
            raise AttributeError(f"no module in {folder} has {name}")
        for module in holding:
            monkeypatch.setattr(module, name, value)


def load_runtime(script: Path) -> Runtime:
    return Runtime(load_entrypoint(script))
