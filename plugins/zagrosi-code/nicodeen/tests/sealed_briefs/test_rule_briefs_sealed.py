"""Acceptance tests for opt-in repository rule briefs through the public hook CLI."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shlex
import subprocess

import pytest

from test_compact_plan import SECTION, make_plan


HELPER = Path(__file__).resolve().parents[2] / "scripts" / "zagrosi_skills.py"
HOSTS = ("claude", "codex")
CONFIG = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json"}
MATCHER = {"claude": "^(Read|Bash)$", "codex": "^(Bash|apply_patch)$"}
HANDOFF = "src/parcel/handoff.py"
ARRIVAL = "src/parcel/arrival.py"
CONTENTS = "def dispatch():\n    pass\n"
LESSON = ("manifest-revision", "Track manifest revisions", "Record the revision before assigning a parcel.")
ADR = ("ADR-0047", "Parcel handoff policy", "Confirm the seal before transferring custody.")
LESSONS_FILE = ".nicodeen/lessons.md"


def write(root, relative, contents):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents, encoding="utf-8")
    return path


def lesson(rule_id, title, statement, *, level="MUST", paths="src/parcel/**"):
    lines = [f"## {title}"]
    if rule_id:
        lines.append(f"id: {rule_id}")
    if level:
        lines.append(f"level: {level}")
    lines += [f"paths: {paths}", "applies_when: assigning parcels", "retire_when: manifests are retired"]
    return "\n".join([*lines, "", statement, "", ""])


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "parcel project"
    home = root / ".home"
    home.mkdir(parents=True)
    for key, value in {
        "HOME": home, "USERPROFILE": home, "CLAUDE_CONFIG_DIR": home / "claude",
        "CODEX_HOME": home / "codex", "XDG_CONFIG_HOME": home / "config",
    }.items():
        monkeypatch.setenv(key, str(value))
    for key in ("NICODEEN_BRIEF_DEBUG", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for relative in (HANDOFF, ARRIVAL):
        write(root, relative, CONTENTS)
    write(root, LESSONS_FILE, lesson(*LESSON))
    return root


@pytest.fixture
def parcel(project):
    write(project, "docs/adr/0047-handoff.md",
          f"# {ADR[1]}\n\n## Status\nAccepted\n\n## Decision\n{ADR[2]}\n")
    return project


def execute(root, command, *, data="", shell=False, env=None):
    return subprocess.run(command, cwd=root, input=data, text=True, capture_output=True,
                          shell=shell, env=env, timeout=30)


def cli(root, *args, data="", env=None):
    return execute(root, ["python3", str(HELPER.resolve()), *map(str, args)], data=data, env=env)


def success(result):
    assert result.returncode == 0, (result.returncode, result.stderr, result.stdout)
    return result.stdout


def silent(result):
    assert success(result) == ""


def hook(root, action, host, *opts):
    return cli(root, "hooks", action, "--host", host, "--target-dir", root, *opts)


def event(root, tool="Read", tool_input=None, *, name="PostToolUse", session="delivery", agent=None, cwd=None):
    if tool_input is None:
        tool_input = {"file_path": str(root / HANDOFF)}
    payload = {"session_id": session, "cwd": str(cwd or root), "hook_event_name": name,
               "tool_name": tool, "tool_input": tool_input}
    if agent is not None:
        payload["agent_id"] = agent
    return payload


def run_hook(root, runner, host, payload, *args, env=None):
    return cli(root, "hooks", "run", runner, "--host", host, "--target-dir", root, *args,
               data=json.dumps(payload), env=env)


def brief(root, payload=None, *, host="claude", limit=None, env=None):
    opts = () if limit is None else ("--session-limit", limit)
    return run_hook(root, "brief", host, event(root) if payload is None else payload, *opts, env=env)


def compact(root, session="delivery", agent=None, *, host="claude"):
    payload = {"session_id": session, "cwd": str(root), "hook_event_name": "SessionStart", "source": "compact"}
    if agent is not None:
        payload["agent_id"] = agent
    return run_hook(root, "brief-reset", host, payload)


def context(result, *, count=1, subject=HANDOFF):
    answer = json.loads(success(result))
    noun = "rule" if count == 1 else "rules"
    expected_message = f"nicodeen brief: {count} {noun} for {subject}."
    text = answer["hookSpecificOutput"]["additionalContext"]
    assert isinstance(text, str) and text.strip()
    assert answer == {
        "systemMessage": expected_message,
        "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text},
    }
    return text


def config(root, host):
    path = root / CONFIG[host]
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def entries(root, host):
    return [(name, group.get("matcher"), entry)
            for name, groups in config(root, host).get("hooks", {}).items()
            for group in groups for entry in group["hooks"]]


def argv(host, entry):
    assert entry["type"] == "command"
    if host == "claude":
        return [entry["command"], *entry["args"]]
    return shlex.split(entry["command"])


def installed(root, host, entry, payload):
    if host == "claude":
        return execute(root, argv(host, entry), data=json.dumps(payload))
    return execute(root, entry["command"], shell=True, data=json.dumps(payload))


def has_runner(host, entry, runner):
    tokens = argv(host, entry)
    return any(tokens[i:i + 3] == ["hooks", "run", runner] for i in range(len(tokens) - 2))


def brief_entry(root, host, runner="brief"):
    matches = [(name, matcher, entry) for name, matcher, entry in entries(root, host)
               if has_runner(host, entry, runner)]
    assert len(matches) == 1, (host, runner, [row[:2] for row in matches])
    name, matcher, entry = matches[0]
    expected = ("PostToolUse", MATCHER[host]) if runner == "brief" else ("SessionStart", "compact")
    assert (name, matcher) == expected
    return entry


def inventory(root, host):
    return Counter((name, matcher, json.dumps(entry, sort_keys=True)) for name, matcher, entry in entries(root, host))


def plan(root, *, active=False):
    path = make_plan(root.parent / "planning")
    section = path / "sections" / f"{SECTION}.md"
    original = section.read_text(encoding="utf-8")
    section.write_text(original.replace("src/labels.py\ntests/test_labels.py\n", HANDOFF + "\n" + ARRIVAL + "\n"),
                       encoding="utf-8")
    if active:
        success(cli(root, "implement-setup", "--sections-dir", path / "sections", "--target-dir", root,
                    "--flight", "off"))
    return path


def brief_files(root):
    folder = root / ".nicodeen/briefs"
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file() and not p.is_symlink()}


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
def test_standalone_install_registers_the_two_host_commands(project, host):
    success(hook(project, "install", host, "--rule-briefs"))
    assert len(entries(project, host)) == 2
    for runner in ("brief", "brief-reset"):
        tokens = argv(host, brief_entry(project, host, runner))
        assert tokens[tokens.index("--host") + 1] == host
        assert Path(tokens[tokens.index("--target-dir") + 1]) == project
        if runner == "brief":
            assert tokens[tokens.index("--session-limit") + 1] == "48000"
        else:
            assert "--session-limit" not in tokens


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
def test_coinstall_reinstall_and_uninstall_preserve_other_entries(project, host):
    third_party = {"type": "command", "command": "true"}
    if host == "claude":
        third_party["args"] = []
    other_hooks = {name: [{"matcher": matcher, "hooks": [third_party]}]
                   for name, matcher in (("PostToolUse", MATCHER[host]), ("SessionStart", "compact"))}
    write(project, CONFIG[host], json.dumps({"hooks": other_hooks}))
    foreign = inventory(project, host)
    existing = ("--planning-dir", plan(project, active=True), "--guardrails")
    success(hook(project, "install", host, *existing))
    baseline = inventory(project, host)
    assert foreign <= baseline and sum(baseline.values()) > sum(foreign.values())
    for options, limit in ((existing, 57), ((), 0)):
        success(hook(project, "install", host, *options, "--rule-briefs", "--brief-session-limit", limit))
        current = inventory(project, host)
        assert baseline <= current and sum((current - baseline).values()) == 2
        tokens = argv(host, brief_entry(project, host))
        assert tokens[tokens.index("--session-limit") + 1] == str(limit)
        brief_entry(project, host, "brief-reset")
    success(hook(project, "uninstall", host, "--rule-briefs"))
    assert inventory(project, host) == baseline


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("options", [
    ("--rule-briefs", "--brief-session-limit", "-1"),
    ("--rule-briefs", "--brief-session-limit", "2.5"),
    ("--guardrails", "--brief-session-limit", "0"),
])
def test_install_refuses_invalid_or_inapplicable_limits(project, host, options):
    success(hook(project, "install", host, "--rule-briefs", "--brief-session-limit", 9))
    baseline = inventory(project, host)
    result = hook(project, "install", host, *options)
    assert result.returncode != 0
    assert inventory(project, host) == baseline


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
def test_nothing_to_install_explains_all_three_options(project, host):
    result = hook(project, "install", host)
    assert result.returncode != 0
    diagnostic = result.stdout + result.stderr
    for option in ("nothing-to-install", "--planning-dir", "--guardrails", "--rule-briefs"):
        assert option in diagnostic


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("missing", ["brief", "brief-reset"])
def test_self_test_identifies_each_missing_half(project, host, missing):
    success(hook(project, "install", host, "--rule-briefs"))
    success(hook(project, "self-test", host))
    settings = config(project, host)
    entry = brief_entry(project, host, missing)
    for groups in settings["hooks"].values():
        for group in groups:
            group["hooks"] = [item for item in group["hooks"] if item != entry]
        groups[:] = [group for group in groups if group["hooks"]]
    write(project, CONFIG[host], json.dumps(settings))
    failed = hook(project, "self-test", host)
    assert failed.returncode != 0
    assert re.search(rf"(?<![\w-]){missing}(?![\w-])", failed.stdout + failed.stderr)


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("runner", ["brief", "brief-reset"])
def test_self_test_rejects_a_successful_command_with_the_wrong_answer(project, host, runner):
    success(hook(project, "install", host, "--rule-briefs"))
    original = brief_entry(project, host, runner)
    args = argv(host, original)
    replacement = ["python3", "-c", "print('{}')", *args[args.index("hooks"):]]
    settings = config(project, host)
    for groups in settings["hooks"].values():
        for group in groups:
            for item in group["hooks"]:
                if item == original:
                    if host == "claude":
                        item.update(command=replacement[0], args=replacement[1:])
                    else:
                        item["command"] = shlex.join(replacement)
    write(project, CONFIG[host], json.dumps(settings))
    assert json.loads(success(installed(project, host, brief_entry(project, host, runner), event(project)))) == {}
    assert hook(project, "self-test", host).returncode != 0


# nicodeen-req: REQ-002
def test_relative_read_uses_the_event_working_directory(project):
    nested = project / "src/parcel"
    payload = event(project, "Read", {"file_path": "handoff.py"}, cwd=nested)
    assert LESSON[2] in context(brief(project, payload))


# nicodeen-req: REQ-002
@pytest.mark.parametrize(("host", "command"), [
    ("claude", "cat -- handoff.py"),
    ("codex", ["cat", "--", "handoff.py"]),
    ("claude", "head -n 2 handoff.py"),
    ("codex", ["head", "--lines", "2", "--", "handoff.py"]),
    ("claude", "tail --bytes=2 -- handoff.py"),
    ("codex", ["tail", "-c", "2", "handoff.py"]),
    ("claude", "sed -n '1p' handoff.py"),
    ("codex", ["sed", "--silent", "-f", "filter.sed", "--", "handoff.py"]),
    ("claude", "sed --quiet -e '1p' handoff.py"),
    ("codex", "grep -A 2 needle handoff.py"),
    ("claude", ["grep", "-f", "patterns.txt", "--", "handoff.py"]),
    ("codex", "grep -e needle handoff.py"),
    ("claude", "rg --context 2 -- needle handoff.py"),
    ("codex", ["rg", "-e", "needle", "--", "handoff.py"]),
    ("claude", ["rg", "-f", "patterns.txt", "handoff.py"]),
])
def test_single_bash_reader_selects_operands_after_options_and_patterns(project, host, command):
    nested = project / "src/parcel"
    for decoy in ("2", "1p", "needle", "filter.sed", "patterns.txt"):
        write(nested, decoy, "needle\n")
    payload = event(project, "Bash", {"command": command}, cwd=nested)
    assert LESSON[2] in context(brief(project, payload, host=host))


# nicodeen-req: REQ-002
@pytest.mark.parametrize(("filename", "command"), [
    ("handoff #2 (ready).py", 'cat "handoff #2 (ready).py"'),
    ("handoff $1;[v2]!.py", "cat 'handoff $1;[v2]!.py'"),
    ("handoff's copy.py", '''cat "handoff's copy.py"'''),
    ("café.py", "cat café.py"),
    ("handoff*$!.py", ["cat", "handoff*$!.py"]),
])
def test_quoted_literal_names_and_literal_argument_lists(project, filename, command):
    nested = project / "src/parcel"
    write(nested, filename, CONTENTS)
    payload = event(project, "Bash", {"command": command}, cwd=nested)
    text = context(brief(project, payload), subject=f"src/parcel/{filename}")
    assert LESSON[2] in text


# nicodeen-req: REQ-002
@pytest.mark.parametrize("command", [
    "cat handoff.py $name", "cat handoff.py $(printf x)", "cat handoff.py " + chr(96) + "pwd" + chr(96),
    "cat handoff.py *", "cat handoff.py ~/other", "cat handoff.py && cat handoff.py",
    "cat handoff.py; cat handoff.py", "cat handoff.py | cat", "cat handoff.py\ncat handoff.py",
    "cat handoff.py > other", "cat handoff.py < other", "cat handoff.py # note",
    r"cat handoff\.py", "cat\thandoff.py", "cat handoff.py \x7f", "cat handoff.py ‒",
    "cat handoff.py 'unfinished", 'cat handoff.py "unfinished', "cat ha''ndoff.py", 'cat ha""ndoff.py',
    '''cat handoff.py "x$name"''', 'cat handoff.py "x' + chr(96) + 'y"', r'cat handoff.py "x\y"',
    'cat handoff.py "x!y"', r'cat handoff.py "x\"y"', "/bin/cat handoff.py",
    ["sh", "-c", "cat handoff.py"], ["sed", "1p", "handoff.py"],
])
def test_ambiguous_or_unsupported_bash_input_stays_silent(project, command):
    nested = project / "src/parcel"
    payload = event(project, "Bash", {"command": command}, cwd=nested)
    silent(brief(project, payload, host="codex"))
    control = event(project, "Bash", {"command": "cat handoff.py"}, cwd=nested)
    assert LESSON[2] in context(brief(project, control, host="codex"))


# nicodeen-req: REQ-002
@pytest.mark.parametrize("tool", ["Read", "Bash"])
def test_only_printable_regular_files_within_the_resolved_target_count(project, tool):
    nested = project / "src/parcel"
    external = write(project.parent, "outside/handoff.py", CONTENTS)
    link = nested / "outside.py"
    link.symlink_to(external)
    directory = nested / "folder.py"
    directory.mkdir()
    unprintable = write(nested, "parcel\x7f.py", CONTENTS)
    for path in (link, external, directory, nested / "missing.py", unprintable):
        tool_input = {"file_path": str(path)} if tool == "Read" else {"command": ["cat", str(path)]}
        silent(brief(project, event(project, tool, tool_input)))
    assert LESSON[2] in context(brief(project))


# nicodeen-req: REQ-002
def test_codex_readers_do_not_resolve_a_remote_working_directory_against_the_local_project(project):
    remote = "ssh://remote.invalid/parcel"
    patch = f"*** Begin Patch\n*** Update File: {HANDOFF}\n@@\n-pass\n+line\n*** End Patch\n"
    for tool, command in (("Bash", f"cat {HANDOFF}"), ("apply_patch", patch)):
        payload = event(project, tool, {"command": command}, cwd=remote)
        silent(brief(project, payload, host="codex"))
    local = event(project, "Bash", {"command": f"cat {HANDOFF}"})
    assert LESSON[2] in context(brief(project, local, host="codex"))


# nicodeen-req: REQ-002
@pytest.mark.parametrize("as_list", [False, True])
def test_codex_patch_uses_add_update_and_move_paths_in_the_last_patch(project, as_list):
    nested = project / "src/parcel"
    for name in ("added.py", "moved.py", "deleted.py", "body.py", "earlier.py"):
        write(nested, name, CONTENTS)
    patch = ("*** Begin Patch\n*** Add File: added.py\n+*** Add File: body.py\n"
             "*** Update File: handoff.py\n*** Move to: moved.py\n@@\n-before\n+after\n"
             "*** Delete File: deleted.py\n*** End Patch\n")
    earlier = "*** Begin Patch\n*** Add File: earlier.py\n+line\n*** End Patch\n"
    command = ["apply_patch", earlier, patch] if as_list else patch
    payload = event(project, "apply_patch", {"command": command}, cwd=nested)
    text = context(brief(project, payload, host="codex"), subject="3 files")
    for name in ("added.py", "handoff.py", "moved.py"):
        assert f"src/parcel/{name}" in text
    for name in ("deleted.py", "body.py", "earlier.py"):
        assert name not in text
    assert text.count(LESSON[2]) == 1


# nicodeen-req: REQ-002
@pytest.mark.parametrize("doubled", ["''", '""'])
def test_permission_hook_refuses_doubled_quotes_in_an_otherwise_allowed_command(project, doubled):
    def permission(command):
        payload = event(project, "Bash", {"command": command}, name="PermissionRequest")
        output = success(cli(project, "hooks", "run", "permission", data=json.dumps(payload)))
        if not output:
            return None
        return json.loads(output).get("hookSpecificOutput", {}).get("decision", {}).get("behavior")

    prefix = f'python3 "{HELPER.resolve()}" '
    assert permission(prefix + "status") == "allow"
    assert permission(prefix + "sta" + doubled + "tus") != "allow"


def selected(root, relative=HANDOFF):
    report = json.loads(success(cli(root, "rules", "select", "--target-dir", root, "--touched", relative)))
    return report["rules"] + report.get("omitted", [])


def rendered_rule(row):
    identifier = f" {row['id']}" if row.get("id") else ""
    excerpt = " ".join(row["text"].split())[:600]
    return f"- {row.get('level') or 'advisory'}{identifier} ({row['source']}:{row['line']}): {excerpt}"


def many_lessons(root, count, long=False):
    levels = ("SHOULD", "MUST NOT", "MUST", "SHOULD NOT")
    blocks = []
    for n in range(count):
        statement = f"Record   parcel {n}.\nConfirm its destination."
        if long:
            statement += " " + chr(ord("a") + n) * 750 + " Beyond the excerpt."
        blocks.append(lesson(f"parcel-{n}", f"Routing requirement {n}", statement, level=levels[n % len(levels)]))
    write(root, LESSONS_FILE, "".join(blocks))


def assert_more(text, number, subject=HANDOFF):
    marker = f"+{number} more:"
    assert marker in text
    remainder = text.split(marker, 1)[1]
    assert "rules select" in remainder and "--touched" in remainder and subject in remainder


# nicodeen-req: REQ-003
def test_eight_rules_in_selector_order_then_the_exact_remaining_count(project):
    many_lessons(project, 10)
    rows = selected(project)
    assert {row["id"] for row in rows} == {f"parcel-{n}" for n in range(10)}
    text = context(brief(project), count=len(rows))
    actual = [line for line in text.splitlines() if line.startswith("- ")]
    assert actual == [rendered_rule(row) for row in rows[:8]]
    assert_more(text, 2)


# nicodeen-req: REQ-003
def test_advisory_without_an_id_and_long_whitespace_collapsed_excerpt(project):
    write(project, LESSONS_FILE,
          lesson(None, "Parcel note", "Check   the seal\nbefore\n   dispatch.", level=None)
          + lesson(*LESSON) + lesson("transit", "Transit evidence", "Keep   " + "a" * 720 + " END."))
    rows = selected(project)
    assert len(rows) == 3 and any(not row.get("id") and not row.get("level") for row in rows)
    assert any(len(" ".join(row["text"].split())) > 600 for row in rows)
    text = context(brief(project), count=3)
    assert [line for line in text.splitlines() if line.startswith("- ")] == [rendered_rule(row) for row in rows]


# nicodeen-req: REQ-003
def test_character_budget_keeps_a_prefix_that_fits_and_counts_every_leftover(project):
    many_lessons(project, 10, long=True)
    rows = selected(project)
    assert len(rows) == 10
    text = context(brief(project), count=len(rows))
    shown = [line for line in text.splitlines() if line.startswith("- ")]
    assert len(text) <= 4000
    assert 1 <= len(shown) < 8
    assert shown == [rendered_rule(row) for row in rows[:len(shown)]]
    assert_more(text, len(rows) - len(shown))


# nicodeen-req: REQ-003
def test_file_with_no_room_for_a_quote_gets_a_selector_or_waits_for_a_later_read(project):
    first_path, last_path = "src/parcel/a.py", "src/parcel/z.py"
    for path in (first_path, last_path):
        write(project, path, CONTENTS)
    first_rules = [lesson(f"route-{n}", f"Route {n}", "x" * 700, paths=first_path) for n in range(6)]
    last_rule = lesson("final-route", "Final route", "Confirm delivery. " + "z" * 700, paths=last_path)
    write(project, LESSONS_FILE, "".join([*first_rules, last_rule]))
    rows = selected(project, first_path) + selected(project, last_path)
    assert len(rows) == 7 and sum(len(rendered_rule(row)) for row in rows) > 4000
    payload = event(project, "Bash", {"command": ["cat", first_path, last_path]})
    text = json.loads(success(brief(project, payload)))["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 4000 and first_path in text
    if last_path in text:
        if rendered_rule(rows[-1]) not in text:
            assert_more(text, 1, last_path)
    else:
        later = brief(project, event(project, tool_input={"file_path": last_path}))
        assert rendered_rule(rows[-1]) in context(later, subject=last_path)


# nicodeen-req: REQ-003
def test_a_file_left_out_of_a_full_brief_is_still_available_on_its_next_read(project):
    paths = [f"src/parcel/shipment-{n:03d}-ready-for-transit-and-inspection.py" for n in range(96)]
    for path in paths:
        write(project, path, CONTENTS)
    first = json.loads(success(brief(project, event(project, "Bash", {"command": ["cat", *paths]}), limit=0)))
    text = first["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 4000
    deferred = [p for p in paths if p not in text]
    assert 0 < len(deferred) < len(paths)
    followup = event(project, "Read", {"file_path": deferred[0]})
    assert LESSON[0] in context(brief(project, followup, limit=0), subject=deferred[0])


# nicodeen-req: REQ-003
def test_deduplication_tracks_rule_identity_and_file_independently(project):
    assert LESSON[2] in context(brief(project))
    write(project, HANDOFF, CONTENTS + "\n# A file edit preserves the governing rule.\n")
    silent(brief(project))
    arrival = event(project, "Read", {"file_path": ARRIVAL})
    abbreviated = context(brief(project, arrival), subject=ARRIVAL)
    assert LESSON[0] in abbreviated and "quoted above" in abbreviated
    assert LESSON[2] not in abbreviated
    silent(brief(project, arrival))
    silent(compact(project))
    assert LESSON[2] in context(brief(project, arrival), subject=ARRIVAL)
    assert "quoted above" in context(brief(project))


# nicodeen-req: REQ-003
def test_reset_only_clears_the_record_on_a_compact_session_start(project):
    assert LESSON[2] in context(brief(project))
    for name, source in (("SessionStart", "startup"), ("PostToolUse", "compact")):
        payload = {"session_id": "delivery", "cwd": str(project), "hook_event_name": name, "source": source}
        silent(run_hook(project, "brief-reset", "claude", payload))
        silent(brief(project))
    silent(compact(project))
    assert LESSON[2] in context(brief(project))


# nicodeen-req: REQ-003
@pytest.mark.parametrize("change", ["id", "level", "line", "text"])
def test_changed_rule_is_quoted_again_on_the_same_file(project, change):
    assert LESSON[2] in context(brief(project))
    rule_id, title, statement = LESSON
    level = "MUST"
    if change == "id":
        rule_id = "handoff-revision"
    if change == "level":
        level = "SHOULD"
    if change == "text":
        statement = "Sign the transit manifest before assigning a parcel."
    prefix = "\n\n\n" if change == "line" else ""
    write(project, LESSONS_FILE, prefix + lesson(rule_id, title, statement, level=level))
    text = context(brief(project))
    assert statement in text and rule_id in text and level in text and "quoted above" not in text
    silent(brief(project))


# nicodeen-req: REQ-003
def test_the_same_rule_moving_to_a_different_source_is_quoted_again(project):
    write(project, LESSONS_FILE, "")
    statement = "Confirm custody at dispatch."
    first = write(project, ".actual/rules/parcel.md",
                  "---\nmetadata:\n  scope:\n    paths: [src/parcel/**]\n---\n"
                  f"### Rules\n- **CUSTODY** MUST: {statement}\n")
    before, = selected(project)
    assert statement in context(brief(project))
    first.rename(first.with_name("dispatch.md"))
    after, = selected(project)
    for key in ("id", "level", "line", "text"):
        assert before[key] == after[key]
    assert before["source"] != after["source"]
    text = context(brief(project))
    assert after["source"] in text and statement in text and "quoted above" not in text


# nicodeen-req: REQ-003
def test_subagents_and_sessions_have_independent_records_and_compaction(project):
    owners = [("one", None), ("one", "loader"), ("one", "checker"), ("two", None)]
    for session, agent in owners:
        payload = event(project, session=session, agent=agent)
        assert LESSON[2] in context(brief(project, payload))
        silent(brief(project, payload))
    silent(compact(project, "one", "loader"))
    for session, agent in owners:
        result = brief(project, event(project, session=session, agent=agent))
        if (session, agent) == ("one", "loader"):
            assert LESSON[2] in context(result)
        else:
            silent(result)


# nicodeen-req: REQ-003
def test_concurrent_reads_of_the_same_file_get_one_full_quote(project):
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: brief(project), range(4)))
    emitted = []
    for result in results:
        if success(result):
            emitted.append(context(result))
    assert len(emitted) == 1 and LESSON[2] in emitted[0]


def limit_notice(result):
    output = success(result)
    assert "rules select" in output and LESSON[2] not in output
    assert isinstance(json.loads(output), dict)


# nicodeen-req: REQ-003
def test_compaction_preserves_spend_and_the_single_stop_notice(project):
    first = brief(project, event(project, session="measurement"), limit=0)
    cost = len(context(first))
    cap = len(first.stdout) + 1
    assert cost < cap < 2 * cost
    assert LESSON[2] in context(brief(project, limit=cap))
    silent(compact(project))
    limit_notice(brief(project, limit=cap))
    other = event(project, "Read", {"file_path": ARRIVAL})
    silent(brief(project, other, limit=cap))
    silent(compact(project))
    silent(brief(project, limit=cap))
    assert LESSON[2] in context(brief(project, event(project, agent="loader"), limit=cap))


# nicodeen-req: REQ-003
@pytest.mark.parametrize("limit", [None, 0], ids=["default", "unlimited"])
def test_default_and_unlimited_sessions_at_48000_characters(project, limit):
    many_lessons(project, 5, long=True)
    first_line = rendered_rule(selected(project)[0])
    spent = envelope_total = last_envelope = 0
    while spent <= 48000:
        result = brief(project, limit=limit)
        answer = json.loads(success(result))
        if first_line not in answer.get("hookSpecificOutput", {}).get("additionalContext", ""):
            assert limit is None and envelope_total + last_envelope >= 48000
            limit_notice(result)
            silent(compact(project))
            silent(brief(project, limit=limit))
            return
        size = len(context(result, count=5))
        assert 1000 < size <= 4000
        spent += size
        last_envelope = len(result.stdout)
        envelope_total += last_envelope
        silent(compact(project))
    assert limit == 0, "The default session emitted more than 48,000 context characters."


# nicodeen-req: REQ-003
@pytest.mark.parametrize("host", HOSTS)
def test_self_test_leaves_no_session_record_and_preserves_real_sessions(project, host):
    success(hook(project, "install", host, "--rule-briefs"))
    payload = event(project, "Bash", {"command": f"cat {HANDOFF}"})
    entry = brief_entry(project, host)
    assert LESSON[2] in context(installed(project, host, entry, payload))
    original = brief_files(project)
    assert original
    success(hook(project, "self-test", host))
    after = brief_files(project)
    assert {p: data for p, data in after.items() if data} == {p: data for p, data in original.items() if data}
    silent(installed(project, host, entry, payload))


def git(project, *args):
    return success(execute(project, ["git", "-c", "core.hooksPath=" + os.devnull,
                                     "-c", "commit.gpgsign=false", "-c", "user.name=Fixture",
                                     "-c", "user.email=fixture@example.invalid", *args]))


# nicodeen-req: REQ-003
def test_a_non_git_integration_receipt_remains_current_after_brief_state_changes(project):
    planning = plan(project, active=True)
    success(cli(project, "implement-record-section", "--sections-dir", planning / "sections",
                "--target-dir", project, "--section", SECTION, "--review-status", "pass", "--flight", "off",
                "--verification-source", "attestation", "--verification-outcome", "passed", "--red-waiver",
                "manual", "Verified by fixture attestation.", "--verification", "Section checks passed."))
    success(cli(project, "implement-verify", "--planning-dir", planning, "--target-dir", project,
                "--source", "attestation", "--outcome", "passed", "--evidence", "Integration checks passed."))

    def current():
        result = cli(project, "postflight", "--phase", "implement", "--planning-dir", planning,
                     "--sections-dir", planning / "sections", "--target-dir", project,
                     "--depth", "lean", "--flight", "strict")
        report = json.loads(result.stdout)
        return next(g["success"] for g in report["gates"] if g["name"] == "integration-verification")

    assert current() is True
    assert LESSON[2] in context(brief(project))
    silent(compact(project))
    assert current() is True
    write(project, HANDOFF, "def dispatch():\n    return 'changed'\n")
    assert current() is False


# nicodeen-req: REQ-003
def test_brief_records_stay_out_of_prepared_team_plans(project):
    canonical = make_plan(project / ".forge/plans/routing")
    index = canonical / "sections/index.md"
    marker, body = index.read_text(encoding="utf-8").split("END_FORGE_META -->\n", 1)
    section = (canonical / "sections" / f"{SECTION}.md").read_text(encoding="utf-8")
    write(canonical, "claude-plan.md", marker + "END_FORGE_META -->\n" + section)
    index.write_text(body, encoding="utf-8")
    git(project, "init", "-q")
    git(project, "add", ".")
    git(project, "commit", "-qm", "Fixture plan")

    def prepared():
        result = success(cli(project, "team", "prepare", "--planning-dir", canonical, "--target-dir", project))
        return Path(json.loads(result)["planning_dir"])

    baseline = prepared()
    assert LESSON[2] in context(brief(project))
    for file, data in brief_files(project).items():
        destination = canonical / file.relative_to(project)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    work = prepared()
    assert work == baseline and work.is_dir()
    assert not (work / ".nicodeen/briefs").exists()


# nicodeen-req: REQ-004
def test_installed_claude_post_read_names_the_parcel_lesson_and_adr(parcel):
    success(hook(parcel, "install", "claude", "--rule-briefs"))
    payload = event(parcel)
    payload["tool_response"] = {"type": "text", "file": {"filePath": str(parcel / HANDOFF), "content": CONTENTS}}
    text = context(installed(parcel, "claude", brief_entry(parcel, "claude"), payload), count=2)
    for fragment in (*LESSON, *ADR):
        assert fragment in text
    heading = " ".join(line for line in text.splitlines() if not line.lstrip().startswith("- "))
    wording = " ".join(heading.lower().split())
    for term in (r"\brepo(?:sitory)?\b", r"\blessons?\b", r"\brule[ -]files?\b",
                 r"\b(?:adrs?|architecture decision records?)\b", r"\blevels?\b"):
        assert re.search(term, wording)
    assert re.search(r"\b(?:quot\w*|excerpt\w*|drawn from|from)\b", wording)
    assert re.search(r"(?:not|never|aren't|isn't|rather than|nor|don't)\b.{0,50}\b(?:user|you|your)\b"
                     r"|\b(?:user|you)\b.{0,40}\b(?:did not|didn't|has not|hasn't)\b", wording)
    assert re.search(r"\b(?:no|not|never|without|cannot|can't|don't|doesn't)\b.{0,45}\bpermissions?\b"
                     r"|\bpermissions?\b.{0,40}\b(?:not|never)\b.{0,20}\bgrant", wording)
    assert re.search(r"\b(?:apply|applies|follow|respect|observe|binding)\b.{0,80}\blevels?\b"
                     r"|\blevels?\b.{0,80}\b(?:apply|applies|follow|respect|observe|binding)\b", wording)


# nicodeen-req: REQ-004
def test_distinct_rule_count_and_single_quote_across_two_files(project):
    payload = event(project, "Bash", {"command": ["cat", HANDOFF, ARRIVAL, HANDOFF]})
    text = context(brief(project, payload, host="codex"), subject="2 files")
    assert HANDOFF in text and ARRIVAL in text
    assert text.count(LESSON[2]) == 1 and "quoted above" in text


# nicodeen-req: REQ-004
@pytest.mark.parametrize(("host", "name", "tool"), [
    ("claude", "PreToolUse", "Read"), ("codex", "PreToolUse", "Bash"),
    ("claude", "SessionStart", "Read"), ("claude", "PostToolUse", "Write"),
    ("claude", "PostToolUse", "apply_patch"), ("codex", "PostToolUse", "Read"),
])
def test_unrelated_events_and_tools_write_no_output_or_file_dedupe(project, host, name, tool):
    inputs = {"file_path": HANDOFF}
    if tool == "Bash":
        inputs = {"command": f"cat {HANDOFF}"}
    if tool == "apply_patch":
        inputs = {"command": f"*** Begin Patch\n*** Add File: {HANDOFF}\n+pass\n*** End Patch\n"}
    silent(brief(project, event(project, tool, inputs, name=name), host=host))
    positive = event(project, "Bash", {"command": f"cat {HANDOFF}"})
    assert LESSON[2] in context(brief(project, positive, host=host))


# nicodeen-req: REQ-004
def test_unmatched_file_and_already_briefed_file_are_silent(project):
    unmatched = write(project, "src/unrelated.py", CONTENTS)
    silent(brief(project, event(project, tool_input={"file_path": str(unmatched)})))
    assert LESSON[2] in context(brief(project))
    silent(brief(project))


def refusal(result, reason):
    assert (result.returncode, result.stdout) == (1, ""), (result.stderr, result.stdout)
    assert re.search(reason, result.stderr, re.IGNORECASE), result.stderr


# nicodeen-req: REQ-004
@pytest.mark.parametrize("raw", ["null", "[]", "42", '"PostToolUse"'])
def test_non_object_events_fail_on_stderr(project, raw):
    result = cli(project, "hooks", "run", "brief", "--host", "claude", "--target-dir", project, data=raw)
    refusal(result, r"object|JSON|event")


# nicodeen-req: REQ-004
@pytest.mark.parametrize("runner", ["brief", "brief-reset"])
def test_missing_session_and_missing_host_fail_on_stderr(project, runner):
    payload = event(project) if runner == "brief" else {
        "session_id": "delivery", "cwd": str(project), "hook_event_name": "SessionStart", "source": "compact"}
    refusal(cli(project, "hooks", "run", runner, "--target-dir", project, data=json.dumps(payload)), r"host")
    del payload["session_id"]
    refusal(run_hook(project, runner, "claude", payload), r"session")


# nicodeen-req: REQ-004
def test_oversize_json_is_silent_and_does_not_consume_the_next_read(project):
    payload = event(project)
    payload["tool_response"] = {"content": ""}
    boundary = 4 * 1024 * 1024
    padding = "x" * (boundary - len(json.dumps(payload).encode("utf-8")))
    payload["tool_response"]["content"] = padding + "x"
    silent(brief(project, payload))
    payload["tool_response"]["content"] = padding
    assert len(json.dumps(payload).encode("utf-8")) == boundary
    assert LESSON[2] in context(brief(project, payload))


def observer_environment(root, source):
    directory = root / ".home/observer"
    write(directory, "sitecustomize.py", source)
    return {**os.environ, "PYTHONPATH": str(directory)}


# nicodeen-req: REQ-004
def test_matched_read_requires_no_network_or_child_process(project):
    log = project / ".home/audit.log"
    # The child records Python's public OS audit events. A denied attempt is visible even if caught.
    source = (
        "import sys\n"
        f"log = {str(log)!r}\n"
        "def record(message):\n"
        "    with open(log, 'a', encoding='utf-8') as stream:\n"
        "        stream.write(message + '\\n')\n"
        "def observe(event, args):\n"
        "    if event.startswith('subprocess.') or event in "
        "('socket.__new__', 'socket.connect', 'socket.bind', 'socket.sendto', 'socket.sendmsg', "
        "'socket.getaddrinfo', 'socket.getnameinfo', 'socket.gethostbyname', 'socket.gethostbyaddr', "
        "'os.system', 'os.spawn', 'os.posix_spawn', 'os.fork', 'os.forkpty', 'os.exec', 'pty.spawn'):\n"
        "        record(event)\n"
        "        raise PermissionError(event)\n"
        "record('ready')\n"
        "sys.addaudithook(observe)\n"
    )
    text = context(brief(project, env=observer_environment(project, source)))
    assert LESSON[2] in text
    assert log.read_text(encoding="utf-8").splitlines() == ["ready"]


# nicodeen-req: REQ-004
def test_debug_adds_one_stderr_line_per_file_or_silent_event(project, monkeypatch):
    payload = event(project, "Bash", {"command": ["cat", HANDOFF, ARRIVAL]})
    normal = brief(project, payload)
    context(normal, subject="2 files")
    assert normal.stderr == ""
    silent(compact(project))
    monkeypatch.setenv("NICODEEN_BRIEF_DEBUG", "1")
    detailed = brief(project, payload)
    assert detailed.stdout == normal.stdout and detailed.returncode == 0
    assert len(detailed.stderr.splitlines()) == 2
    unrelated = brief(project, event(project, name="PreToolUse"))
    silent(unrelated)
    assert len(unrelated.stderr.splitlines()) == 1


def session_record(project):
    assert LESSON[2] in context(brief(project))
    before = brief_files(project)
    arrival = event(project, tool_input={"file_path": ARRIVAL})
    assert "quoted above" in context(brief(project, arrival), subject=ARRIVAL)
    changed = [p for p, data in brief_files(project).items() if before.get(p) != data]
    assert changed, "Briefing a second file must update the session record."
    return changed


# nicodeen-req: REQ-004
def test_corrupt_record_restarts_with_a_full_quote(project):
    for path in session_record(project):
        path.write_bytes(b"{truncated")
    assert LESSON[2] in context(brief(project))
    silent(brief(project))


def session_lock(project):
    # Observe the actual OS lock so the tests neither choose record names nor encode a hash scheme.
    fcntl = pytest.importorskip("fcntl")
    log = project / ".home/lock-observations"
    source = (
        "import fcntl, json, os, sys\n"
        f"log = {str(log)!r}\n"
        "def observe(event, args):\n"
        "    if event not in ('fcntl.flock', 'fcntl.lockf') or args[1] == fcntl.LOCK_UN:\n"
        "        return\n"
        "    fd = args[0]\n"
        "    if os.path.isdir('/proc/self/fd'):\n"
        "        path = os.readlink('/proc/self/fd/' + str(fd))\n"
        "    elif hasattr(fcntl, 'F_GETPATH'):\n"
        "        path = os.fsdecode(fcntl.fcntl(fd, fcntl.F_GETPATH, bytes(1024)).split(bytes(1))[0])\n"
        "    else:\n"
        "        return\n"
        "    with open(log, 'a', encoding='utf-8') as stream:\n"
        "        stream.write(json.dumps([event, path]) + '\\n')\n"
        "sys.addaudithook(observe)\n"
    )
    assert LESSON[2] in context(brief(project, env=observer_environment(project, source)))
    observed = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    project_locks = {(Path(path), operation) for operation, path in observed if Path(path).is_relative_to(project)}
    brief_locks = [(path, operation) for path, operation in project_locks
                   if path.is_relative_to(project / ".nicodeen/briefs")]
    candidates = brief_locks or sorted(project_locks)
    if len(candidates) == 1:
        path, operation = candidates[0]
        return path, getattr(fcntl, operation.split(".")[-1])
    if os.path.isdir("/proc/self/fd") or hasattr(fcntl, "F_GETPATH"):
        seen = [(str(path), operation) for path, operation in sorted(candidates)] or "none"
        pytest.fail(f"Expected the brief to take exactly one file lock under the project; observed {seen}.")
    pytest.skip("This platform did not expose the brief's lock through POSIX file-lock audit events.")


def private_members(project, kind):
    if kind == "folder":
        folder = project / ".nicodeen/briefs"
        folder.mkdir(parents=True, exist_ok=True)
        return [folder]
    if kind == "record":
        return session_record(project)
    path, _ = session_lock(project)
    return [path]


# nicodeen-req: REQ-004
@pytest.mark.parametrize(("kind", "link"), [
    ("folder", "symbolic"), ("record", "symbolic"), ("lock", "symbolic"),
    ("record", "hard"), ("lock", "hard"),
])
def test_linked_brief_state_fails_without_changing_the_external_destination(project, kind, link):
    members = private_members(project, kind)
    outside = project.parent / "outside"
    sentinel = write(outside, "sentinel", "Preserve the original contents.")
    for member in members:
        if kind == "folder":
            member.rmdir()
            member.symlink_to(outside, target_is_directory=True)
        else:
            member.unlink(missing_ok=True)
            if link == "hard":
                os.link(sentinel, member)
            else:
                member.symlink_to(sentinel)
    refusal(brief(project), r"link|regular|unsafe|outside|brief|record|lock")
    assert list(outside.iterdir()) == [sentinel]
    assert sentinel.read_text(encoding="utf-8") == "Preserve the original contents."


# nicodeen-req: REQ-004
@pytest.mark.parametrize("kind", ["folder", "record", "lock"])
def test_unreadable_brief_state_reports_an_error(project, kind):
    members = private_members(project, kind)
    previous = {}
    try:
        for member in members:
            if not member.exists():
                member.touch()
            previous[member] = member.stat().st_mode
            member.chmod(0)
        if all(os.access(p, os.R_OK) for p in members):
            pytest.skip("This account can read mode-zero files.")
        refusal(brief(project), r"denied|permission|unreadable|read|brief|record|lock")
    finally:
        for member, mode in previous.items():
            member.chmod(mode)


# nicodeen-req: REQ-004
def test_busy_lock_fails_then_the_same_read_works_after_release(project):
    path, lock = session_lock(project)
    import fcntl

    payload = event(project, tool_input={"file_path": ARRIVAL})
    with path.open("a+b") as stream:
        lock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        refusal(brief(project, payload), r"lock|busy|timeout|timed out")
    assert "quoted above" in context(brief(project, payload), subject=ARRIVAL)


# nicodeen-req: REQ-004
def test_records_self_ignore_in_git(project):
    git(project, "init", "-q")
    git(project, "add", ".")
    git(project, "commit", "-qm", "Fixture baseline")
    assert git(project, "status", "--porcelain", "--untracked-files=all") == ""
    assert LESSON[2] in context(brief(project))
    assert brief_files(project)
    assert git(project, "status", "--porcelain", "--untracked-files=all") == ""


# nicodeen-req: REQ-004
def test_only_the_newest_256_sessions_survive(project):
    for n in range(257):
        assert LESSON[2] in context(brief(project, event(project, session=f"shipment-{n:03d}")))
    for n in (1, 128, 256):
        silent(brief(project, event(project, session=f"shipment-{n:03d}")))
    assert LESSON[2] in context(brief(project, event(project, session="shipment-000")))


def read_event(root, name, session):
    payload = event(root, name=name, session=session)
    if name == "PostToolUse":
        payload["tool_response"] = {"type": "text", "file": {"filePath": str(root / HANDOFF), "content": CONTENTS}}
    return payload


def omits_governing_text(result):
    if result.stdout.strip():
        answer = json.dumps(json.loads(result.stdout), ensure_ascii=False).casefold()
        for fragment in (*LESSON, *ADR):
            assert fragment.casefold() not in answer


# nicodeen-req: REQ-005
@pytest.mark.parametrize("active", [False, True], ids=["no-run", "active-run"])
def test_every_hostless_runner_omits_governing_text_before_and_after_a_read(parcel, active):
    help_text = success(cli(parcel, "hooks", "run", "--help"))
    choices = re.search(r"(?m)^[ \t]*\{([^{}\n]+)\}[ \t]*$", help_text)
    assert choices, help_text
    options = ("--planning-dir", plan(parcel, active=True)) if active else ()
    for name in ("PreToolUse", "PostToolUse"):
        for runner in choices.group(1).split(","):
            payload = read_event(parcel, name, f"hostless-{name}-{runner.strip()}")
            result = cli(parcel, "hooks", "run", runner.strip(), *options, data=json.dumps(payload))
            omits_governing_text(result)


# nicodeen-req: REQ-005
@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("state", ["no-run", "active-run", "archived-run"])
def test_every_installed_entry_omits_governing_text_without_opt_in(parcel, host, state):
    if state == "no-run":
        success(hook(parcel, "install", host, "--guardrails"))
    else:
        planning = plan(parcel, active=True)
        success(hook(parcel, "install", host, "--planning-dir", planning, "--guardrails"))
        if state == "archived-run":
            planning.rename(planning.with_name("archived planning"))
    registered = entries(parcel, host)
    assert registered
    assert all(not has_runner(host, entry, runner) for _, _, entry in registered for runner in ("brief", "brief-reset"))
    for name in ("PreToolUse", "PostToolUse"):
        statuses = []
        for i, (_, _, entry) in enumerate(registered):
            result = installed(parcel, host, entry, read_event(parcel, name, f"legacy-{name}-{i}"))
            statuses.append(result.returncode)
            omits_governing_text(result)
        assert 0 in statuses, (host, name, statuses)


# nicodeen-req: REQ-005
@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("active", [False, True], ids=["no-run", "active-run"])
def test_enabled_installed_entry_quotes_both_sources_only_after_a_supported_tool(parcel, host, active):
    options = ("--planning-dir", plan(parcel, active=True), "--guardrails") if active else ()
    success(hook(parcel, "install", host, "--rule-briefs", *options))
    entry = brief_entry(parcel, host)
    if host == "claude":
        payload = read_event(parcel, "PostToolUse", "supported")
    else:
        silent(installed(parcel, host, entry, read_event(parcel, "PostToolUse", "codex-read")))
        payload = event(parcel, "Bash", {"command": f"cat {HANDOFF}"}, session="supported")
    silent(installed(parcel, host, entry, {**payload, "hook_event_name": "PreToolUse"}))
    actual = installed(parcel, host, entry, payload)
    text = context(actual, count=2)
    for fragment in (*LESSON, *ADR):
        assert fragment in text
    silent(installed(parcel, host, entry, payload))
    reset = {"session_id": "supported", "cwd": str(parcel), "hook_event_name": "SessionStart", "source": "compact"}
    reset_entry = brief_entry(parcel, host, "brief-reset")
    silent(installed(parcel, host, reset_entry, reset))
    direct = brief(parcel, payload, host=host)
    assert json.loads(success(direct)) == json.loads(success(actual))
    silent(installed(parcel, host, reset_entry, reset))
    assert context(installed(parcel, host, entry, payload), count=2) == text
# nicodeen-sealed: nicodeen-canary-49da426b8b77858ac0cd686776429de1
