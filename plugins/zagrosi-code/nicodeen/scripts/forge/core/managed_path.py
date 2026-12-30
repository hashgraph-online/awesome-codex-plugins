"""Check a path that nicodeen reads or writes in a plan or target: no link on its way, and the kind of file it should be."""

from __future__ import annotations

import stat
from pathlib import Path


def check_managed_path(root: Path, path: Path, *, directory=False, single_link=False) -> bool:
    """Check existing components without following links; missing paths are allowed."""
    current = root
    for part in path.relative_to(root).parts:
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return False
        expected_type = stat.S_ISDIR if current != path or directory else stat.S_ISREG
        if (not expected_type(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
                or (current == path and single_link and info.st_nlink > 1)):
            raise ValueError(f"Unsafe verification path: {current}")
    return True
