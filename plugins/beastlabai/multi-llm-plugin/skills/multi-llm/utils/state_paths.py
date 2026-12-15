"""The shared state-home location, usable by process primitives without state readers."""
import os


def state_home() -> str:
    """``$XDG_STATE_HOME/multi-llm`` (default ``~/.local/state/multi-llm``)."""
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "state"
    )
    return os.path.join(base, "multi-llm")
