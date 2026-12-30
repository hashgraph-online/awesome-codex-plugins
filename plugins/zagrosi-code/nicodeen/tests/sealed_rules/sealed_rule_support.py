"""Temporary projects and public CLI calls shared by the sealed rules tests."""

import json
import subprocess

from test_compact_plan import SECTION, make_plan as make_compact_plan


def write(target, relative, contents):
    path = target / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(contents, bytes):
        path.write_bytes(contents)
    else:
        path.write_text(contents, encoding="utf-8")
    return path


def cli(forge, capsys, *args):
    code = forge.entrypoint.main([str(arg) for arg in args])
    return code, json.loads(capsys.readouterr().out)


def git(target, *args):
    result = subprocess.run(
        ["git", "-C", str(target), "-c", "user.name=Fixture",
         "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
         "-c", "core.hooksPath=/dev/null", *args],
        check=True, capture_output=True, text=True, timeout=30,
    )
    return result.stdout.strip()


def make_git(target):
    target.mkdir(parents=True, exist_ok=True)
    git(target, "init", "-q")
    git(target, "add", "-A")
    git(target, "commit", "--allow-empty", "-qm", "Rule fixture baseline")
    return git(target, "rev-parse", "HEAD")


def make_plan(target, *, scopes=("src/labels.py", "tests/test_labels.py"),
              title="Warehouse processing"):
    planning = make_compact_plan(target.parent / "planning")
    section = planning / "sections" / f"{SECTION}.md"
    body = section.read_text(encoding="utf-8")
    body = body.replace(f"# {SECTION}\n", f"# {SECTION} {title}\n", 1)
    body = body.replace("src/labels.py\ntests/test_labels.py\n", "\n".join(scopes) + "\n", 1)
    section.write_text(body, encoding="utf-8")
    return planning


def setup_run(forge, capsys, target, plan):
    code, report = cli(forge, capsys, "implement-setup", "--sections-dir", plan / "sections",
                       "--target-dir", target, "--flight", "off")
    assert code == 0, report
    return report


def capture_run(forge, capsys, target, plan):
    for args in (
        ("implement-record-section", "--sections-dir", plan / "sections", "--target-dir", target,
         "--section", SECTION, "--review-status", "pass", "--flight", "off",
         "--verification-source", "attestation", "--verification-outcome", "passed",
         "--red-waiver", "manual", "Section checks were verified by attestation.",
         "--verification", "Targeted checks passed"),
        ("implement-verify", "--planning-dir", plan, "--target-dir", target, "--source",
         "attestation", "--outcome", "passed", "--evidence", "Full suite passed"),
    ):
        code, report = cli(forge, capsys, *args)
        assert code == 0, report


def postflight(forge, capsys, target, plan):
    return cli(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", plan,
               "--sections-dir", plan / "sections", "--target-dir", target, "--depth", "lean",
               "--flight", "strict")


def finish_run(forge, capsys, target, plan):
    setup_run(forge, capsys, target, plan)
    capture_run(forge, capsys, target, plan)
    return postflight(forge, capsys, target, plan)
# nicodeen-sealed: nicodeen-canary-11def36640e37d49554705c2f7f484b9
