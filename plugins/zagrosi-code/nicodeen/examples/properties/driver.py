"""Observe the scheduled updater in a fresh home. Keep the clock, release and external clients local."""
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.forge.stable_update import common, update


TIMES = {"early": "2026-12-15 08:59", "due": "2026-12-15 09:00",
         "fail": "2026-12-15 09:00", "next_month": "2027-01-15 09:00"}


def observe(history):
    release = common.Release("v1.0.0", "1.0.0", "a" * 40, {})
    success = common.HostResult(True, [])
    with (
        TemporaryDirectory() as home,
        patch.dict(os.environ, HOME=home),
        patch.object(update, "datetime") as clock,
        patch.object(update, "update_json", wraps=update.update_json) as persist,
        patch.object(update.shutil, "which", side_effect=lambda name: name),
        patch.object(update, "latest_release", return_value=release) as lookup,
        patch.object(update, "update_codex", return_value=success) as codex,
        patch.object(update, "update_claude", return_value=success) as claude,
    ):
        path = Path(home) / ".local/share/nicodeen-stable-update/last-release.json"
        last = None
        for action in history:
            now = clock.now.return_value = datetime.fromisoformat(TIMES[action])
            codex.side_effect = RuntimeError("simulated failure") if action == "fail" else None
            stream = StringIO()
            with redirect_stdout(stream), redirect_stderr(stream):
                code = update.main(scheduled=True)
            outcome = json.loads(stream.getvalue())["outcome"]
            attempts = int(outcome in ("checked", "failed"))
            if outcome == "checked":
                last = now.date().isoformat()
            saved = json.loads(path.read_bytes()).get("last_success_date") if path.exists() else None
            if code != int(outcome == "failed"):
                yield "wrong_exit"
            elif any(call.call_count != attempts for call in (lookup, codex, claude)):
                yield "wrong_calls"
            elif [write.args[0] for write in persist.call_args_list] != ([path] if outcome == "checked" else []):
                yield "wrong_writes"
            elif saved != last:
                yield "wrong_stamp"
            else:
                yield outcome
            for call in (lookup, codex, claude, persist):
                call.reset_mock()


if __name__ == "__main__":
    if os.name != "posix":
        raise SystemExit("The scheduled updater requires POSIX locks.")
    print(json.dumps([list(observe(history)) for history in json.load(sys.stdin)["histories"]]))
