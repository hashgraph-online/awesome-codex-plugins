"""Focused Forge runtime modules; loaded through the verified CLI entrypoint."""

import sys

if sys.version_info < (3, 11, 5):  # Before any module compiles a pattern.
    from .core.old_python import mend

    mend()
