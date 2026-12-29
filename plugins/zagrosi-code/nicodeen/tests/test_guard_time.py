"""The guard answers long before the host stops waiting for it, however long a call is and whatever it repeats."""

from __future__ import annotations

import base64
from contextlib import suppress
import json
import os
import random
import time

import pytest

from guard_support import bash, reason, repo, root, rules_of, tree
from runtime_support import load_runtime
from test_hooks import cache_copy

PICTURE = base64.b64encode(random.Random(1).randbytes(150_000)).decode()  # Thousands of slashes, as in a path.


@pytest.fixture(scope="module")
def guard(tmp_path_factory):
    """As a host installs it, since one that runs from a checkout has no copies of itself to watch over."""
    return load_runtime(cache_copy(tmp_path_factory.mktemp("installed"), "0.9.9")).guardrails


@pytest.fixture
def judged(guard, repo, tmp_path, monkeypatch):
    """The rules that refuse a command by day and in a session that nobody watches, and the processor time that both take."""
    run = tmp_path / "run"
    run.mkdir()
    with suppress(OSError):  # Windows asks for a right to make one.
        (repo / "link").symlink_to(repo.parent, target_is_directory=True)
    (run / "approved.json").write_text(json.dumps({"commands": [["npm", "test"]], "outside": [], "helper": "/opt/helper.py", "unsaved": [],
                                                   "uncopied": [], "decisions": {}, "root": str(repo)}), encoding="utf-8")

    def judge(command: str) -> tuple[list[list[str]], float]:
        started, answers = time.process_time(), []
        for folder in ("", str(run)):
            monkeypatch.setenv("NICODEEN_UNATTENDED", folder)
            answers.append(guard.decide(bash(command, repo), repo))
        return [rules_of(reason(answer)) if answer else [] for answer in answers], time.process_time() - started
    return judge


@pytest.mark.parametrize("command, by_day, at_night", [
    pytest.param(f"curl -d 'data:image/png;base64,{PICTURE}' https://example.com/look", [], ["unattended"], id="a picture for curl"),
    pytest.param(f"python3 -c 'show(\"{PICTURE}\")'", [], ["unattended"], id="a picture in a script"),
    pytest.param("touch ~/" + "a/" * 3_900, [], ["unattended"], id="a deep path"),
    pytest.param("cd ~" + "/a" * 3_900 + " && ls", [], [], id="a folder far down"),
    pytest.param("cd link" + "/a" * 3_900 + " && ls", [], [], id="a folder far below a link"),
    pytest.param("ls" + " | cat" * 6_000, [], [], id="a long pipeline"),
    pytest.param("git switch -c x main && git push origin x\n" * 250, ["push-remote"], ["push-remote", "unattended"], id="many pushes"),
    pytest.param("sed '" + " " * 40_000 + "Z' notes.md", [], ["unattended"], id="blanks in a sed script"),
    pytest.param("ls " + "[" * 80_000, [], [], id="brackets that stay open"),
    pytest.param("X='" + "[" * 40_000 + " ]'; ls $X", [], ["unattended"] if os.name == "nt" else [],  # PowerShell knows no `X=`.
                 id="brackets that a blank ends"),
    pytest.param("psql -c 'drop table x' '" + "a" * 60_000 + "'", [], ["unattended"], id="a long word for a database"),
    pytest.param("psql -c 'select 1;" + "\n" * 40_000 + "select 2'", [], ["unattended"], id="blank lines in a query"),
    pytest.param("psql -c 'drop table x' -h '${a=" + "a" * 60_000 + "'", ["wipe-data"], ["wipe-data", "unattended"], id="a variable without an end"),
])
def test_a_long_command_is_judged_in_time(judged, command, by_day, at_night):
    # A few seconds at most. The time of each grew with the square of its length: 80 seconds for a picture, when the guard gives itself 20.
    rules, seconds = judged(command)
    assert rules == [by_day, at_night] and seconds < 10
