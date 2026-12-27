"""Read one approved, pinned Markdown entry. No installation or execution."""
import argparse
import hashlib
import json
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / "references" / "companions.json"


def select(task, host, approvals, entries):
    matches = [row for row in entries if row["task"] == task and row["host"] in {host, "any"}]
    if len(matches) != 1:
        raise ValueError("No unique provider for this task and host")
    pin = matches[0]
    allowed = [a for a in approvals if a.get("enabled") is True and
               a.get("host") == host and a.get("task") == task]
    if len(allowed) != 1:
        raise ValueError("Need exactly one user-enabled local entry")
    approved = allowed[0]
    if any(approved.get(key) != pin[key] for key in ("provider", "revision", "entry", "sha256")):
        raise ValueError("Local approval differs from registry")
    folder = Path(approved["root"])
    if not folder.is_absolute():
        raise ValueError("Expected absolute local checkout path")
    base = folder.resolve(strict=True)
    entry = (base / pin["entry"]).resolve(strict=True)
    if not entry.is_relative_to(base) or entry.suffix != ".md" or not entry.is_file():
        raise ValueError("Entry outside approved scope")
    content = entry.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(content).hexdigest() != pin["sha256"]:
        raise ValueError("Unreviewed content change")
    return {"pin": pin, "guidance": content.decode("utf-8")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("host", choices=["codex", "claude"])
    parser.add_argument("approval", type=Path)
    args = parser.parse_args()
    try:
        response = select(args.task, args.host, json.loads(args.approval.read_text(encoding="utf-8-sig")),
                          json.loads(REGISTRY.read_text(encoding="utf-8")))
    except (KeyError, OSError, TypeError, AttributeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(response))
