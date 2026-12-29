"""The examples of the guide on packages, played with saved answers, so that the guide never shows what the commands no longer say."""

import re

import pytest
from forge_test_helpers import ROOT, SCRIPT
from package_fixtures import Desk, npm_lock, step_of
from runtime_support import load_runtime

SHOP = {"name": "shop", "license": "MIT", "engines": {"node": ">=20.9"}, "dependencies": {"next": "14.2.30", "react": "^18.2.0", "react-dom": "^18.2.0"}}
FILES = {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"next": "14.2.30", "react": "18.3.1", "react-dom": "18.3.1"}),
         "app/page.tsx": 'import Image from "next/image";\n', "app/layout.tsx": 'import { cookies } from "next/headers";\ncookies();\n'}
BROKEN = {"success": False, "began": {"at": "2026-12-24 09:10 UTC", "commit": "0123abc", "folder": "/work/shop"}, "disagree": [], "not_installed": [], "moved": [{"package": "npm:chalk", "from": ["4.1.2"], "to": "5.6.2"}], "moved_more": 0, "next_action": "", "checks": [
    {"command": "npm test", "result": "broken", "why": "it passed before the step and fails now", "seconds": 1.854, "tests": {"passed": 1, "failed": 1, "skipped": 0},
     "said": "✖ a price has two decimals (0.483208ms)\n\n  TypeError: chalk.bold is not a function"},
    {"command": "npm run lint", "result": "passes", "seconds": 1.428}]}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


def shown(start: str) -> list[str]:
    """The lines of the one example that begins like this."""
    [example] = [block for block in re.findall(r"^```text\n(.+?)^```", (ROOT / "docs7/packages.mdx").read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL)
                 if block.startswith(start)]
    return example.splitlines()


@pytest.mark.parametrize("start, args", [("stop: ", ["check", "crossenv", "left-pad"]), ("npm:next: ", ["upgrade", "next"])])
def test_the_guide_shows_what_the_commands_say(forge, tmp_path, monkeypatch, capsys, start, args):
    desk = Desk(forge, tmp_path, monkeypatch, capsys)
    desk.write(FILES)
    said = iter(desk(*args, text=True).splitlines())
    for line in shown(start):  # The guide leaves lines out, but shows the others whole and in order.
        assert line in said, line


def test_the_guide_shows_which_line_elsewhere_decides_an_install(forge, tmp_path, monkeypatch, capsys):
    """One that surely does, and one that may."""
    files = {"versions.env": "RUFF=0.4\n", "setup.sh": ". ./versions.env\npip install ruff==$RUFF\n", "Dockerfile": "FROM python:3.13\nARG TOOLS\nRUN pip install $TOOLS\n",
             "compose.yml": "services:\n  app:\n    build:\n      context: .\n      args:\n        TOOLS: ${APP_TOOLS}\n", ".env": "PORT=80\nAPP_TOOLS=black\n"}
    report = step_of(Desk(forge, tmp_path, monkeypatch, capsys))({"package.json": SHOP, **files}, {"versions.env": "RUFF=0.5\n", ".env": "PORT=80\nAPP_TOOLS=mypy\n"})
    assert report["gaps"] == shown("versions.env")


def test_the_guide_shows_how_a_broken_step_reads(forge):
    first, *lines = forge.package_reports.step(BROKEN)
    assert first == "The step began on 2026-12-24 09:10 UTC at 0123abc, in /work/shop." and lines == shown("Moved ")
