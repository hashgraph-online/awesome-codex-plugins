"""The scripts that read a page from inside, each refused when it is not the one this version was made with."""
from __future__ import annotations

import hashlib
from pathlib import Path


def read(name: str, digest: str) -> str:
    """A script beside this module, as an expression that can be called."""
    path = Path(__file__).with_name(name)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"The page script differs from its pinned digest: {path}")
    return data.decode("utf-8").rstrip().removesuffix(";")
