"""Give a copy of a project a node_modules of its own that leads to the installed packages."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from ..core import storage

CACHES = frozenset({".cache", ".ignored", ".vite", ".vite-temp", ".vitest", ".vitest-cache"})  # In .ignored pnpm puts away what npm installed.
STORES = frozenset({".bin", ".bun", ".deno", ".pnpm", ".store", "node_modules"})  # Each holds packages or links to them.


def stage(source: Path, place: Path, target: Path, copy: Path, *, copying: bool = False) -> None:
    """Give the copy a node_modules of its own whose entries lead to the installed packages, so that an install there empties none
    of the project's folders. A link to a package of the workspace leads to the copy's, as does a program that names the project's
    packages in full, which pnpm's do, and code that a run may generate again, such as in `.prisma`, is copied."""
    place.mkdir()
    for entry in os.scandir(source):
        here, leads = place / entry.name, Path(entry.path)
        if storage.linked(leads):
            link = os.readlink(leads)
            leads = Path(os.path.realpath(leads) if os.path.isabs(link) else os.path.normpath(source / link))
            if leads.is_relative_to(target) and not (copying and "node_modules" in leads.relative_to(target).parts):  # Not copied yet, maybe.
                leads = copy / leads.relative_to(target)
        elif entry.name in CACHES:
            continue
        elif not entry.is_dir():
            shutil.copy2(leads, here)
            if source.name == ".bin" and (full := os.fsencode(f"{target}{os.sep}")) in (program := leads.read_bytes()):
                here.write_bytes(program.replace(full, os.fsencode(f"{copy}{os.sep}")))
            continue
        elif entry.name in STORES or entry.name.startswith("@") and source.name == "node_modules":
            stage(leads, here, target, copy, copying=copying)
            continue
        elif entry.name.startswith("."):
            shutil.copytree(leads, here, symlinks=True)
            continue
        if not copying:
            here.symlink_to(leads, target_is_directory=os.path.isdir(entry))  # A link may lead to itself.
        elif leads.is_dir():
            shutil.copytree(leads, here, symlinks=True)
