"""Recognize what tools leave beside sources: caches, bytecode, environments and installed packages."""

from __future__ import annotations

from pathlib import PurePosixPath

# Bytecode and the caches test runners leave beside sources; they are inputs only where Git tracks them.
CACHE_DIRECTORIES = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"})
BYTECODE_SUFFIXES = (".pyc", ".pyo")
TOOL_FOLDERS = {".git", ".venv", "venv", "node_modules", *CACHE_DIRECTORIES}


def cache_artifact(name: str) -> bool:
    """Bytecode, or anything in a cache folder, by its relative POSIX path."""
    return name.endswith(BYTECODE_SUFFIXES) or not CACHE_DIRECTORIES.isdisjoint(PurePosixPath(name).parts)


def in_tool_folder(name: str) -> bool:
    """Whether a relative POSIX path lies inside a cache, dependency or environment folder, such as `__pycache__`,
    `node_modules` or `.venv`; the file's own name never counts."""
    return not TOOL_FOLDERS.isdisjoint(PurePosixPath(name).parts[:-1])


def cached_bytecode(name: str) -> bool:
    """Bytecode in a `__pycache__` folder, by its relative POSIX path. Python loads it only for the source beside
    that folder, so, unlike a sourceless `.pyc` elsewhere, it never stands in for a missing module."""
    return PurePosixPath(name).parent.name == "__pycache__" and name.endswith(BYTECODE_SUFFIXES)


def is_bytecode(name: str) -> bool:
    return name.endswith(BYTECODE_SUFFIXES) or "__pycache__" in PurePosixPath(name).parts


def is_tool_file(name: str) -> bool:
    return is_bytecode(name) or any(part in TOOL_FOLDERS for part in PurePosixPath(name).parts)
