"""Allow ``python3 -m telbox_coding_bridge``."""

from __future__ import annotations

import sys

from telbox_coding_bridge.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
