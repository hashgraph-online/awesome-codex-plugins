"""What a change leaves behind: each kind of junk is found, and ordinary code is left alone."""

import json
import subprocess

import pytest

from forge_test_helpers import SCRIPT, run_raw
from runtime_support import load_runtime
from test_undo import git, write


@pytest.fixture
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "app").resolve()
    write(root, {"src/app.py": "import json\n\n\ndef load(path):\n    return json.loads(path.read_text())\n",
                 "src/app.ts": "export const one = 1;\n", "package.json": '{"dependencies": {"react": "19"}}\n', "tests/test_app.py": ""})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    return root


def leads(forge, repo, files, **options):
    write(repo, files)
    return [(item["kind"], item["path"], item["line"]) for item in forge.leftovers.scan(repo, **options)["findings"]]


def commit(repo, files, message="change"):
    write(repo, files)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)


def shown(repo, *args):
    run = run_raw("leftovers", "--target-dir", str(repo), "--pretty", *args)
    assert run.returncode == 0, run.stdout + run.stderr
    return run.stdout


FORECAST = """\
def pick(stations):
    for station in stations:
        if station.open:
            for day in station.days:
                if day.sunny:
                    return day
"""


def test_nested_decisions_point_to_the_changed_path(forge, repo):
    path = "src/forecast.py"
    commit(repo, {path: FORECAST.replace("if day.sunny:\n                    ", "")})
    write(repo, {path: FORECAST})
    report = forge.leftovers.scan(repo)
    assert report["success"] and report["counts"] == {"deep-branch": 1}
    lead, = report["findings"]
    assert (lead["path"], lead["line"]) == (path, 5)
    assert "2, 3, 4, 5" in lead["text"] and "sunny" not in lead["text"]
    pretty = shown(repo)
    assert "src/forecast.py:5" in pretty and "2, 3, 4, 5" in pretty and "sunny" not in pretty


def test_wrapping_an_existing_path_points_at_the_new_condition(forge, repo):
    path = "src/forecast.py"
    before = FORECAST.replace("        if station.open:\n", "").replace("\n            ", "\n        ")
    commit(repo, {path: before})
    assert leads(forge, repo, {path: FORECAST}) == [("deep-branch", path, 3)]


def test_newly_deep_guard(forge, repo):
    path = "src/sky.py"
    before = "if clear:\n    if dry:\n        if warm:\n            wait()\n        if light:\n            walk()\n"
    commit(repo, {path: before})
    write(repo, {path: before.replace("        if light:\n            walk()", "            if light:\n                walk()")})
    lead, = forge.leftovers.scan(repo)["findings"]
    assert (lead["kind"], lead["line"]) == ("deep-branch", 5)
    assert "1, 2, 3, 5" in lead["text"]


@pytest.mark.parametrize("delete_source", [False, True])
def test_whole_decision_path_moved_between_modules_stays_quiet(forge, repo, delete_source):
    origin, target = "src/weather.py", "src/forecast.py"
    commit(repo, {origin: "import sys\n" + FORECAST, target: "import math\n"})
    if delete_source:
        (repo / origin).unlink()
    else:
        write(repo, {origin: "import sys\n"})
    assert leads(forge, repo, {target: "import math\n" + FORECAST}) == []


@pytest.mark.parametrize("suffix,prefix,branch,comment,end", [
    ("py", "if a:\n    if b:\n        if c:\n", '            if hue == "red#1":\n                draw()\n', "  # warm", ""),
    ("ts", "if (a) {\n  if (b) {\n    if (c) {\n", '      if (hue === "red//1") {\n        draw();\n      }\n', "  // warm", "    }\n  }\n}\n"),
])
def test_new_literal_sibling_gets_its_own_line(forge, repo, suffix, prefix, branch, comment, end):
    path = "src/paint." + suffix
    commit(repo, {path: prefix + branch + end})
    edited = branch.replace("\n", comment + "\n", 1)
    write(repo, {path: prefix + edited + branch.replace("red", "blue") + end})
    lead, = forge.leftovers.scan(repo)["findings"]
    line = 4 + branch.count("\n")
    assert (lead["kind"], lead["line"]) == ("deep-branch", line)
    assert f"1, 2, 3, {line}" in lead["text"]
    assert "red" not in lead["text"] and "blue" not in lead["text"]


def test_identical_sibling_only_counts_the_added_copy(forge, repo):
    path = "src/forecast.py"
    commit(repo, {path: FORECAST})
    copy = "".join(FORECAST.splitlines(keepends=True)[-2:])
    assert leads(forge, repo, {path: FORECAST + copy}) == [("deep-branch", path, 7)]


def test_old_decisions_stay_quiet_when_only_the_body_changes(forge, repo):
    path = "src/forecast.py"
    commit(repo, {path: FORECAST})
    assert leads(forge, repo, {path: FORECAST.replace("return day", "return day.date")}) == []
    assert ("deep-branch", path, 5) in leads(forge, repo, {}, whole=True)


@pytest.mark.parametrize("suffix", ["js", "ts", "tsx"])
def test_braced_decisions_count_a_path_once(forge, repo, suffix):
    path = f"src/sky.{suffix}"
    source = """\
for (const sky of skies) {
  if (sky.clear) {
    // Wait for sunset.
    while (stars.length) {
      if (visible(stars.pop())) {
        if (awake) {
          watch();
        }
      }
    }
  }
}
"""
    assert leads(forge, repo, {path: source}) == [("deep-branch", path, 5)]


@pytest.mark.parametrize("suffix,header,comment", [("py", "if day.sunny:", "  # Low cloud"), ("js", "if (sunny) {", "  // Low cloud")])
def test_deep_branch_ignores_edits_to_comments(forge, repo, suffix, header, comment):
    path = f"src/sky.{suffix}"
    source = FORECAST if suffix == "py" else "if (a) {\n  if (b) {\n    if (c) {\n      if (sunny) {\n        watch();\n      }\n    }\n  }\n}\n"
    noted = source.replace(header, header + comment)
    commit(repo, {path: source})
    assert leads(forge, repo, {path: noted}) == []
    commit(repo, {path: noted})
    assert leads(forge, repo, {path: noted.replace("Low", "High")}) == []
    assert leads(forge, repo, {path: source}) == []


def test_braced_alternative_names_the_selected_condition(forge, repo):
    path = "src/cloud.ts"
    source = """\
if (fog) {
  wait();
} else if (sun) {
  if (outside) {
    if (dry) {
      if (awake) {
        watch();
      }
    }
  }
}
"""
    write(repo, {path: source})
    lead, = forge.leftovers.scan(repo)["findings"]
    assert lead["kind"] == "deep-branch" and "3, 4, 5, 6" in lead["text"]


def test_deep_branches_exclude_tests_generated_files_and_strings(forge, repo):
    files = {"tests/test_weather.py": FORECAST, "dist/weather.py": FORECAST,
             "src/words.py": 'GUIDE = """\n' + FORECAST + '"""\n'}
    assert not [lead for lead in leads(forge, repo, files) if lead[0] == "deep-branch"]


@pytest.mark.parametrize("callback", ["if (b) {\n    visit(() => {", "if (b) visit(function (item) {"])
def test_siblings_and_callbacks_do_not_deepen_a_path(forge, repo, callback):
    end = "  }\n" if "=>" in callback else ""
    files = {"src/choices.py": "if a:\n    f()\nelif b:\n    g()\nelif c:\n    h()\nelif d:\n    i()\n",
             "src/garden.ts": "if (a) {\n  " + callback + "\n      if (c) {\n        if (d) {\n          dig();\n        }\n      }\n    });\n" + end + "}\n"}
    assert leads(forge, repo, files) == []


COMMENTS = [
    ("chat-note", ["# As requested, retry three times", "# Now uses the shared client", "x = 1  # Fixed: off by one", "# Moved to utils",
                   "# Per the reviewer's feedback, keep the lock", "# Before this change it returned None", "# UPDATED: new signature",
                   "# Instead of the old implementation, ask the cache", "# Improved version", "# \u2705 Works"]),
    ("placeholder", ["# In a real app, this would call the API", "# ... rest of the code", "# For now, return a constant",
                     "# Simulate an API call", "# TODO placeholder until the service is ready", "# Your code here"]),
    ("restates", ["# Load the user settings", "# Increment user settings"]),
]


@pytest.mark.parametrize("kind,comment", [(kind, text) for kind, texts in COMMENTS for text in texts])
def test_comments_that_help_no_reader(forge, repo, kind, comment):
    assert leads(forge, repo, {"src/new.py": f"{comment}\nuser_settings = load(path)\n"}) == [(kind, "src/new.py", 1)]


@pytest.mark.parametrize("comment", [
    "# Settings may hold tokens, so never log them", "# Renamed files count on both sides", "# Added in version 3.2", "# fixed-string search",
    "# The user requested a refund before it shipped", "# Load user settings before the plugins read them", "# type: ignore[attr]",
    "# The reviewer approves each payment", "# After the fix is recorded, the case closes", "#!/usr/bin/env python3", "# Settings"])
def test_comments_with_something_to_say_stay(forge, repo, comment):
    assert leads(forge, repo, {"src/new.py": f"{comment}\nuser_settings = load(path)\n"}) == []


@pytest.mark.parametrize("name,text,line", [
    ("src/new.py", "a = 1\n# old = load(path)\n# save(old)\nb = 2\n", 2),
    ("src/new.ts", "const a = 1;\n// const old = load(path);\n// save(old);\n", 2),
    ("src/new.tsx", "return <p>\n  {/* <OldBanner /> */}\n</p>;\n", 2),
    ("src/app.ts", "// export const one = 1;\nexport const two = 2;\n", 1)])
def test_commented_out_code(forge, repo, name, text, line):
    assert leads(forge, repo, {name: text}) == [("dead-code", name, line)]


def test_prose_in_comments_is_not_code(forge, repo):
    assert leads(forge, repo, {"src/new.py": "# The queue drains in order (oldest first):\n# a job that fails goes back once.\na = 1\n",
                               "src/new.ts": "// Sizes are in pixels.\n// The grid snaps to eight.\nexport const grid = 8;\n"}) == []


@pytest.mark.parametrize("name,text,found", [
    ("src/new.ts", "export function a() {\n  console.log(value);\n}\n", True),
    ("src/new.ts", "export function a() {\n  debugger;\n}\n", True),
    ("src/new.py", "def a():\n    breakpoint()\n", True),
    ("src/new.py", "def a():\n    print(value)\n", True),
    ("src/new.rs", "fn a() {\n    dbg!(value);\n}\n", True),
    ("scripts/new.ts", "const a = 1;\nconsole.log(a);\n", False),
    ("src/new.py", "import argparse\nprint('done')\n", False),
    ("tests/new.test.ts", "const a = 1;\nconsole.log(a);\n", False)])
def test_debug_output(forge, repo, name, text, found):
    assert leads(forge, repo, {name: text}) == ([("debug", name, 2)] if found else [])


def test_a_file_that_already_logs_may_log_more(forge, repo):
    write(repo, {"src/log.ts": "console.log('ready');\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "log")
    assert leads(forge, repo, {"src/log.ts": "console.log('ready');\nconsole.log(user);\n"}) == []


@pytest.mark.parametrize("name,text,found", [
    ("src/new.py", "try:\n    a()\nexcept Exception:\n    pass\n", 3),
    ("src/new.py", "try:\n    a()\nexcept: pass\n", 3),
    ("src/new.ts", "try {\n  a();\n} catch (error) {\n}\n", 3),
    ("src/new.ts", "\n\nfetch(url).catch(() => {});\n", 3),
    ("src/new.py", "try:\n    a()\nexcept Exception:  # The cache is optional.\n    pass\n", None),
    ("src/new.py", "try:\n    a()\nexcept FileNotFoundError:\n    pass\n", None),
    ("src/new.ts", "try {\n  a();\n} catch (error) {\n  report(error);\n}\n", None)])
def test_errors_hidden_without_a_word(forge, repo, name, text, found):
    assert leads(forge, repo, {name: text}) == ([("swallowed-error", name, found)] if found else [])


def test_stand_ins_in_code(forge, repo):
    assert leads(forge, repo, {
        "src/new.ts": 'const key = process.env.KEY ?? "your-api-key";\nconst text = "Lorem ipsum dolor";\n',
        "src/new.py": "def pay():\n    raise NotImplementedError\n",
        "src/base.py": "class Shape:\n    def area(self):\n        raise NotImplementedError\n\n\nclass Square(Shape):\n    side = 1\n",
        "tests/test_pay.py": "# Mock data\nkey = 'your-api-key'\n"}) == [
            ("placeholder", "src/new.py", 2), ("placeholder", "src/new.ts", 1), ("placeholder", "src/new.ts", 2)]


# Code that stands in for work, in each language's own words.
UNWRITTEN = {
    "a.ts": "throw new Error('Not implemented');", "b.ts": "throw new Error(`TODO: implement refunds`);", "c.js": "return Promise.reject(new Error('not yet implemented'));",
    "d.js": "throw 'Not implemented';", "a.go": "\tpanic(\"not implemented\")", "b.go": "\treturn errors.New(\"not implemented\")", "c.go": "\treturn fmt.Errorf(\"TODO: implement\")",
    "A.java": "        throw new UnsupportedOperationException(\"Not implemented yet\");", "A.cs": "        throw new NotImplementedException();",
    "A.kt": "    TODO(\"refunds\")", "B.kt": "    TODO()", "a.swift": "    fatalError(\"not implemented\")", "a.rs": "    todo!()", "b.rs": "    unimplemented!();",
    "a.php": "    throw new Exception('Not implemented');", "b.py": "def pay():\n    raise NotImplementedError('not implemented yet')", "a.rb": "def pay\n  raise NotImplementedError",
    "c.py": "    # TODO: ask the bank\n    return 0", "d.py": "mock_users = [{'name': 'Ada'}]", "d.ts": "const mockOrders = [{ id: 1 }];", "E.kt": "val fakeOrders = listOf(1, 2)"}
# What reads alike and is finished: nobody can write it better.
WRITTEN = {
    "Base.py": "class Store:\n    def get(self, key):\n        raise NotImplementedError('subclasses must implement get')",
    "wide.py": "class Files(\n    BaseStore,\n    Generic[Key],\n):\n    size = 1\n\n    def get(\n        self,\n    ):\n        raise NotImplementedError", "parts.py": "class Part:\n    def a(self):\n        raise NotImplementedError\n\n    def b(self):\n        raise NotImplementedError",
    "abc.py": "@overload\ndef get(key: str) -> str: ...",
    "calls.ts": "throw new Error('Not implemented for bigint');", "init.swift": "  required init?(coder: NSCoder) { fatalError(\"init(coder:) has not been implemented\") }",
    "case.rs": "    unimplemented!(\"refunds in {}\", currency);", "case.py": "def pay(kind):\n    raise NotImplementedError(kind)",
    "mode.ts": "const mockMode = process.env.MOCK === '1';", "caught.py": "try:\n    run()\nexcept NotImplementedError as error:\n    raise ValueError(error) from error"}


def test_unwritten_code_in_every_language(forge, repo):
    write(repo, {f"src/{name}": body + "\n" for name, body in (UNWRITTEN | WRITTEN).items()})
    found = {item["path"].removeprefix("src/"): item["kind"] for item in forge.leftovers.scan(repo)["findings"]}
    assert {name for name in UNWRITTEN if found.pop(name, None) != "placeholder"} == set() and found == {}


# Ordinary lines of released packages, each of which once was a lead.
FINE = {
    "src/licence.js": "/**\n * @license\n * Copyright 2020 The Authors\n * Licensed under the MIT License: now with fixes as requested\n */\nexport const one = 1;\n",
    "src/docs.go": "// Load loads the settings.\nfunc Load() {}\n", "src/lint.py": "import os  # noqa: F401\nvalue = os.name  # type: ignore[attr-defined]\n",
    "src/doc.py": 'def show():\n    """Prints a table.\n\n    >>> print("debug")\n    """\n    return 1\n', "debug_test.go": "package main\n", "Cargo.toml.orig": "[package]\n",
    "src/shape.py": "class Shape(ABC):\n    @abstractmethod\n    def area(self):\n        raise NotImplementedError\n", "src/list.py": "# Colors\nNAMES = [\n    'red',\n]\n",
    "src/built.js": "const page = " + "[1,2,3]," * 2000 + "0;\nconsole.log(page);\n"}


def test_ordinary_code_of_released_packages_is_left_alone(forge, repo):
    assert leads(forge, repo, FINE) == []


def test_two_builds_of_one_source_are_no_copies_and_a_whole_project_lists_no_packages_or_open_notes(forge, repo):
    body = "".join(f"  total{number} = priceOf(item{number}) * quantityOf(item{number});\n" for number in range(14))
    twins = {f"lib/{kind}/total.{end}": f"function total() {{\n{body}}}\n" for kind, end in (("cjs", "cjs"), ("esm", "mjs"))}
    commit(repo, {**twins, "src/open.py": "# TODO: read it in blocks\nvalue = 1\n", "requirements.txt": "requests\n"})
    assert leads(forge, repo, {}, whole=True) == []
    assert ("repeats", "src/total.js", 2) in leads(forge, repo, {"src/total.js": f"function sum() {{\n{body}}}\n"})


def test_functions_that_nothing_calls(forge, repo):
    commit(repo, {"src/pay.py": "def _fee(amount):\n    return amount\n\n\ndef pay(amount):\n    return _fee(amount)\n"})
    assert leads(forge, repo, {
        "src/pay.py": "def _fee(amount):\n    return amount\n\n\ndef _tax(amount):\n    return amount\n\n\ndef pay(amount):\n    return _fee(amount)\n",
        "src/new.ts": "function unusedFee(a: number) {\n  return a;\n}\nfunction usedFee(a: number) {\n  return a;\n}\nexport const all = [1].map(usedFee);\nexport function shared() {\n  return 1;\n}\n",
        "src/kinds.py": "def _read_json(path):\n    return path\n\n\ndef read(kind):\n    return globals()['_read_' + kind]\n",
        "src/hooks.py": "@app.route('/')\ndef _home():\n    return 1\n\n\n@app.route(\n    '/up',\n    methods=['GET'],\n)\ndef _up():\n    return 1\n\n\nSIZES = dict(\n    a=1,\n)\ndef _size():\n    return SIZES\n"}) == [
            ("unused", "src/hooks.py", 17), ("unused", "src/new.ts", 1), ("unused", "src/pay.py", 5)]


def test_a_new_package_that_nothing_names_is_told_apart(forge, repo):
    write(repo, {"package.json": '{"dependencies": {"left-pad": "1", "react": "19", "zod": "4"}, "devDependencies": {"@types/node": "24"}}\n', "src/shape.ts": "import { z } from 'zod';\n"})
    assert sorted(item["text"] for item in forge.leftovers.scan(repo)["findings"]) == ["@types/node", "left-pad, which no other file here names", "zod"]


def test_a_lead_shows_no_secret_and_nothing_a_terminal_acts_on(repo):
    key = "sk_" + "live_" + "a1B2" * 6
    write(repo, {"src/pay.ts": f'export function pay() {{\n  console.log("debug", "{key}");\n}}\n', "src/new.py": "# As requested \x1b[2J\u202egnp.exe\x07\na = 1\n"})
    for output in (shown(repo), run_raw("leftovers", "--target-dir", str(repo)).stdout):
        assert "[REDACTED]" in output and "As requested gnp.exe" in output
        assert not [word for word in (key, "\x1b", "\\u001b", "\u202e", "\\u202e", "\x07", "\\u0007") if word in output]


def test_it_never_calls_what_it_did_not_read_clean(repo):
    clean = "Nothing left behind"
    text = shown(repo)
    assert clean not in text and "Nothing was read, because no file differs" in text and "--base COMMIT" in text
    write(repo, {"deploy.yml": "a: 1\n", "job.sql": "select 1;\n"})
    text = shown(repo)
    assert clean not in text and "no rules for .yml files (1: deploy.yml)" in text and "says nothing about them" in text
    write(repo, {"src/new.py": "a = 1\n"})
    text = shown(repo)
    assert clean + " that these rules can see in the 1 file they read" in text and "Only the names of 2 files were read" in text
    git(repo, "branch", "-m", "trunk")
    assert "No remote branch, main or master is known here" in shown(repo)


def test_work_that_others_merged_is_not_blamed_on_this_change(forge, repo):
    def scan(base=None):
        report = forge.leftovers.scan(repo, base)
        return [item["path"] for item in report["findings"]], report["compared_with"], report["note"]

    git(repo.parent, "clone", "-q", "--bare", str(repo), "away")
    git(repo, "remote", "add", "origin", str(repo.parent / "away"))
    git(repo, "switch", "-qc", "side")
    commit(repo, {"src/theirs.py": "# As requested\na = 1\n"})
    git(repo, "push", "-q", "origin", "side:main")
    git(repo, "fetch", "-q")
    commit(repo, {"src/mine.py": "# As requested\nb = 2\n"})
    assert scan() == (["src/mine.py"], "origin/main", None)
    behind = "main here is 1 commit behind origin/main, so the change was compared with that one."
    assert scan("main") == (["src/mine.py"], "origin/main", behind) and behind in shown(repo, "--base", "main")
    # On the default branch itself, the change is what the remote does not have yet.
    git(repo, "branch", "-qf", "main", "side")
    git(repo, "switch", "-q", "main")
    assert scan()[:2] == scan("main")[:2] == (["src/mine.py"], "origin/main")
    git(repo, "switch", "-q", "side")
    git(repo, "branch", "-qD", "main")  # As in a clone of one branch, which CI makes.
    assert scan("main") == (["src/mine.py"], "origin/main", None)
    git(repo, "switch", "-q", "--orphan", "fresh")
    commit(repo, {"src/fresh.py": "# As requested\nc = 3\n"})
    assert "shares no history with origin/main" in scan()[2]


def test_large_files_and_pictures_cost_a_name_and_not_the_answer(forge, repo, monkeypatch):
    monkeypatch.setattr(forge.change_snapshot, "MAX_TEXT", 4000)
    monkeypatch.setattr(forge.change_snapshot, "MAX_BYTES", 5000)
    monkeypatch.setattr(forge.change_snapshot, "MAX_FILES", 1)
    commit(repo, {**{f"data/{number}.json": "[1]\n" * 900 for number in range(4)}, "video.mp4": b"\0" * 9000})
    write(repo, {"src/new.py": "# As requested\na = 1\n", "src/huge.py": "a = 1\n" * 900, "film.mp4": b"\0" * 9000, "src/blob.py": b"a\0b"})
    report = forge.leftovers.scan(repo)
    assert [(item["kind"], item["path"]) for item in report["findings"]] == [("chat-note", "src/new.py"), ("stray-file", "film.mp4")]
    assert {(row["why"], row["such_as"][0]) for row in report["unread"]} == {("over 1 MiB", "src/huge.py"), ("not text", "film.mp4")} and report["read"] == 1


def test_lines_are_numbered_as_git_numbers_them(forge, repo):
    commit(repo, {"src/page.py": "a = 1\n\x0c\nb = '\u2028'\n\x0b\nc = 3\n"})
    assert leads(forge, repo, {"src/page.py": "a = 1\n\x0c\nb = '\u2028'\n\x0b\n# As requested\nc = 3\n"}) == [("chat-note", "src/page.py", 5)]


def test_a_line_of_data_is_passed_over(forge, repo):
    row = "user = 1;" * 60_000
    assert leads(forge, repo, {"src/data.py": f"# As requested {row}\n# As requested\na = 1\n"}) == [("chat-note", "src/data.py", 2)]


def test_file_names_from_other_systems_do_not_stop_it(forge, repo):
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=repo, input=b"# As requested\na = 1\n", capture_output=True, check=True).stdout.strip()
    names = [b"back\\slash.py", b"caf\xe9.py", b"new\nline.py", "\u00fcber.py".encode()]
    rows = b"".join(b"100644 blob %s\t%s\0" % (blob, name) for name in sorted(names))
    tree = subprocess.run(["git", "mktree", "-z"], cwd=repo, input=rows, capture_output=True, check=True).stdout.decode().strip()
    head = git(repo, "commit-tree", tree, "-p", "HEAD", "-m", "odd names").strip()
    report = forge.leftovers.scan(repo, "HEAD", head)
    assert report["counts"] == {"chat-note": 4} and "\u00fcber.py" in [item["path"] for item in report["findings"]]


def test_a_long_kind_never_hides_a_short_one(repo):
    write(repo, {"src/a.ts": "".join(f"try {{ a{number}(); }} catch {{}}\n" for number in range(120)), "src/z.ts": "// As requested\nexport const z = 1;\n"})
    text = shown(repo)
    assert "(120, the first 79 shown)" in text and "src/z.ts:1" in text and "41 more are not shown" in text


def test_files_nobody_asked_for(forge, repo):
    stray = ["IMPLEMENTATION_SUMMARY.md", "debug_login.py", "docs/FIX_NOTES.md", "screen.png", "src/app.py.bak", "src/app_new.py", "test_quick.py"]
    kept = ["CHANGELOG.md", "docs/summary.md", "docs/screen.png", "src/new.py", "src/plan_v2.py", "tests/test_quick.py"]
    assert leads(forge, repo, {name: b"\0" if name.endswith("png") else "a = 1\n" for name in stray + kept}) == [
        ("stray-file", name, None) for name in stray]


BLOCK = "".join(f"    total_{number} = price_of(item_{number}) * quantity_of(item_{number})\n" for number in range(8))


def test_code_that_exists_elsewhere(forge, repo):
    write(repo, {"src/prices.py": f"def prices():\n{BLOCK}", "src/dates.ts": "export function formatDate(day: Date, zone: string) {\n"
                 "  const text = new Intl.DateTimeFormat(locale, { zone }).format(day);\n  return text;\n}\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "prices")
    write(repo, {"src/cart.py": f"def cart():\n    basket = []\n{BLOCK}", "tests/test_cart.py": BLOCK, "src/card.ts":
                 "const formatDate = (day: Date, zone: string) => {\n  const text = new Intl.DateTimeFormat(locale, { zone }).format(day);\n"
                 "  return text.trim();\n};\n", "src/other.ts": "function formatDate(rows) {\n  return rows.map((row) => row.cells.join('-'));\n}\n"})
    found = forge.leftovers.scan(repo)["findings"]
    assert [(item["kind"], item["path"], item["line"]) for item in found] == [("repeats", "src/card.ts", 1), ("repeats", "src/cart.py", 3)]
    assert found[1]["text"] == "lines 3-10 match src/prices.py:2-9" and found[0]["text"].endswith("is also defined in src/dates.ts:1")


def test_moved_code_is_not_a_copy(forge, repo):
    write(repo, {"src/prices.py": f"def prices():\n{BLOCK}"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "prices")
    (repo / "src/prices.py").unlink()
    assert leads(forge, repo, {"src/cart.py": f"import json\n\n\ndef prices():\n{BLOCK}"}) == []


@pytest.mark.parametrize("name,before,after", [
    ("package.json", '{"dependencies": {"react": "19"}}\n', '{"dependencies": {"left-pad": "1", "react": "19"}}\n'),
    ("requirements.txt", "requests==2\n", "requests==2\nleft-pad>=1\n"),
    ("pyproject.toml", '[project]\ndependencies = ["requests>=2"]\n', '[project]\ndependencies = ["requests>=2", "left-pad>=1"]\n'),
    ("Cargo.toml", '[dependencies]\nserde = "1"\n', '[dependencies]\nserde = "1"\nleft-pad = { version = "1" }\n'),
    ("Gemfile", "gem 'rails'\n", "gem 'rails'\ngem 'left-pad'\n")])
def test_new_packages_are_named(forge, repo, name, before, after):
    write(repo, {name: before})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "manifest", "--allow-empty")
    write(repo, {name: after})
    [found] = forge.leftovers.scan(repo)["findings"]
    assert (found["kind"], found["path"], found["text"].partition(",")[0]) == ("dependency", name, "left-pad") and found["line"]


def test_generated_files_and_unchanged_lines_are_left_out(forge, repo):
    write(repo, {"src/app.py": "# Now uses json\nimport json\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "old junk")
    assert leads(forge, repo, {"src/app.py": "# Now uses json\nimport json\nimport os\n", "dist/app.js": "// Added for now\n"}) == []


def test_a_branch_is_compared_with_where_it_left_the_default_branch(repo):
    git(repo, "switch", "-qc", "side")
    write(repo, {"src/new.py": "# As requested\na = 1\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "side")
    write(repo, {"src/more.py": "# Per your request, two\nb = 2\n"})

    def scan(*args, code=0):
        run = run_raw("leftovers", "--target-dir", str(repo / "src"), *args)
        assert run.returncode == code, run.stdout + run.stderr
        return run.stdout

    both = json.loads(scan())
    assert [item["path"] for item in both["findings"]] == ["src/more.py", "src/new.py"] and both["counts"] == {"chat-note": 2}
    assert [item["path"] for item in json.loads(scan("--base", "main", "--head", "HEAD"))["findings"]] == ["src/new.py"]
    assert [item["path"] for item in json.loads(scan("--base", "HEAD"))["findings"]] == ["src/more.py"]
    assert "Comments about the change or the chat" in scan("--pretty") and "src/new.py:1  As requested" in scan("--pretty")
    assert "names no commit" in json.loads(scan("--base", "nowhere", code=1))["error"]


def test_a_whole_project_is_read_as_if_all_of_it_were_new(repo):
    write(repo, {"src/old.py": "def total(rows):\n    # In a real app, this would call the API\n    return 0\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "stand-in")
    assert json.loads(run_raw("leftovers", "--target-dir", str(repo)).stdout)["findings"] == []
    report = json.loads(run_raw("leftovers", "--target-dir", str(repo), "--all").stdout)
    assert ("placeholder", "src/old.py") in [(item["kind"], item["path"]) for item in report["findings"]]
    assert run_raw("leftovers", "--target-dir", str(repo), "--all", "--base", "main").returncode == 2


def test_a_new_repository_and_a_folder_without_git(forge, tmp_path):
    root = (tmp_path / "fresh").resolve()
    write(root, {"a.py": "# As requested\nb = 1\n"})
    assert "Git" in json.loads(run_raw("leftovers", "--target-dir", str(root)).stdout)["error"]
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    found = forge.leftovers.scan(root)
    assert [item["kind"] for item in found["findings"]] == ["chat-note"] and "every file counts as new" in found["note"]
