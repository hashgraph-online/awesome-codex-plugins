"""What a page says about a project is looked up in the project: paths, lines, links, commands and names."""

import json

import pytest

from forge_test_helpers import run_raw
from test_undo import git, write

APP = """import os


def load_config(path):
    return path.read_text()


def save(path, text):
    path.write_text(text)


CACHE = "cache.json"
"""


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "app").resolve()
    write(root, {"src/app.py": APP, "src/util/io.ts": "export const readAll = 1\n", "web/package.json": '{"scripts": {"dev": "vite", "lint:css": "x"}}\n',
                 "package.json": '{"scripts": {"test": "vitest", "build": "tsc"}}\n', "scripts/release.sh": "echo\n", ".gitignore": "dist/\n.env.local\n",
                 "Makefile": "all: build\nbuild test: src\n\techo\nNAME := x\n", "docs/setup.md": "# Set up\n\n## First run\n\n## First run\n"})
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    return root


def check(repo, page, *, name="NOTE.md", args=(), code=0):
    """The report on one page, written beside the project unless its name starts with a slash."""
    path = repo / name[1:] if name.startswith("/") else repo.parent / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
    run = run_raw("doc-check", str(path), "--target-dir", str(repo), *args)
    assert run.returncode == code, run.stdout + run.stderr
    return run.stdout if "--pretty" in args else json.loads(run.stdout)


def found(report):
    return [(item["kind"], item["line"], item["text"], item.get("hint")) for item in report["findings"]]


@pytest.mark.parametrize("line", [
    "`load_config()` in src/app.py:4 reads it, and `save` writes it at `src/app.py:8-9`.", "Look in `src/`, `util/io.ts` and `app.py`.",
    "See [setup](docs/setup.md#first-run-1), [the code](src/app.py:4) and [lines](src/app.py#L4-L9).", "Run `npm test`, `npm run build` and `make test`.",
    "Then `npm ci`, `npm install left-pad` and `yarn add x`, or `npx serve`.", "The build writes `dist/app.js` and reads `.env.local`.",
    "It keeps `cache.json` beside your files.", "Ask https://example.com/src/none.py:12 or `api.example.com/v1`.", "Copy `path/to/file.py` to `<name>.py` or `*.py`.",
    "Set `API_TOKEN` and `S3BUCKET` first.", "At 10:30 the ratio was 3:1 in v1.2:3.", "```python\nopen('src/none.py')\n```", "Run `bash scripts/release.sh` or `./scripts/release.sh`.",
    "<!-- src/none.py:1 -->", "[Report it](../../issues/new) or [write](mailto:a@example.com).", "`python -m http.server 80` and `node -e 1`.",
    "Run `pytest -q src/app.py::test_a src/util/`, `pytest --junitxml out/report.xml -k gone.py` or `npx vitest run io.ts --outputFile report.json`."])
def test_what_is_true_or_no_claim_at_all_passes(repo, line):
    assert found(check(repo, line + "\n")) == []


@pytest.mark.parametrize("line,finding", [
    ("Read `src/gone.py`.", ("no-such-file", "src/gone.py", None)), ("Read `lib/io.ts`.", ("no-such-file", "lib/io.ts", "src/util/io.ts")),
    ("It fails at src/gone.py:12.", ("no-such-file", "src/gone.py:12", None)), ("See src/app.py:90.", ("no-such-line", "src/app.py:90", "src/app.py has 12 lines")),
    ("See src/app.py:2.", ("empty-line", "src/app.py:2", None)), ("See src/app.py:9-4.", ("no-such-line", "src/app.py:9-4", "src/app.py has 12 lines")),
    ("`load_config()` lives at src/app.py:12.", ("moved-line", "src/app.py:12 beside `load_config`", "it is at line 4")),
    ("[Setup](docs/start.md)", ("broken-link", "docs/start.md", None)), ("[Setup](docs/setup.md#second-run)", ("broken-link", "docs/setup.md#second-run", "no such heading")),
    ("[IO](../util/io.ts)", ("broken-link", "../util/io.ts", "src/util/io.ts")), ("[Here](#nowhere)", ("broken-link", "#nowhere", "no such heading")),
    ("Run `npm run deploy`.", ("no-such-command", "npm run deploy", "no package.json has a script deploy")),
    ("Run `make deploy`.", ("no-such-command", "make deploy", "no makefile here has deploy")),
    ("Run `bash bin/release.sh`.", ("no-such-command", "bash bin/release.sh", "scripts/release.sh")),
    ("Run `python3 -m pytest tests/gone.py::test_a -q`.", ("no-such-command", "python3 -m pytest tests/gone.py::test_a -q", None)),
    ("Run `npx vitest run lib/io.ts`.", ("no-such-command", "npx vitest run lib/io.ts", "src/util/io.ts")),
    ("It calls `loadEverything()`.", ("no-such-name", "loadEverything()", None)), ("It sets `retry_count`.", ("no-such-name", "retry_count", None))])
def test_what_the_project_does_not_hold(repo, line, finding):
    [(kind, _, text, hint)] = found(check(repo, "# A\n\n" + line + "\n", name="/PAGE.md"))
    assert (kind, text, hint) == finding


def told(repo, cases):
    """What one run says of each case, every case on a page of its own at the top of the project."""
    for number, case in enumerate(cases):
        write(repo, {f"case{number}.md": case + "\n"})
    report = json.loads(run_raw("doc-check", *(str(repo / f"case{number}.md") for number in range(len(cases))), "--target-dir", str(repo)).stdout)
    assert report["success"] and not report["more"]
    said = {number: [] for number in range(len(cases))}
    for item in report["findings"]:
        said[int(item["page"][4:-3])].append((item["kind"], item["line"], item["text"]))
    return [(case, said[number]) for number, case in enumerate(cases)]


@pytest.mark.parametrize("cases", [
    # Headings, as sites turn them into anchors: each page links only to what stands on it.
    ["# A & B\n\n[x](#a--b)", "# C++ / *Foo* `bar_baz`\n\n[x](#c--foo-bar_baz)", "# \u00dcn\u00ef \u2014 C\u00f8d\u00e9\n\n[x](#\u00fcn\u00ef--c\u00f8d\u00e9)", "# R\u00e9sum\u00e9\n\n[x](#resume)", "# 1. First\n\n[x](#1-first)",
     "# Same\n\n# Same\n\n[x](#same-1) [y](#same_1)", "Title\n=====\n\n[x](#title)", "<h2 align=\"center\">Our <b>way</b></h2>\n\n[x](#our-way)", "# X {#custom}\n\n[a](#custom) [b](#x)",
     "<a id='here'></a>\n\n[x](#here)", "<a name=there></a>\n\n[x](#There)", "- ## In a list\n\n[x](#in-a-list)", "> ## Quoted\n\n[x](#quoted)", "# [Link](https://x.org/a_(b)) here\n\n[x](#link-here)",
     "# :rocket: Go\n\n[x](#rocket-go) [y](#go) [z](#-go)", "# Foo <small>bar</small>\n\n[x](#foo-bar)", "<Accordion title=\"How it works\">\n\n[x](#how-it-works)", "# ![logo](src/app.py) Shop\n\n[x](#shop) [y](#-shop) [z](#logo-shop)",
     "(label)=\n# Z\n\n[x](#label)", "# A &amp; B\n\n[x](#a--b)", "Words.\n\n[x](#top) [y](#readme)", "{% include 'x.md' %}\n\n[x](#anything)", "import X from './x.mdx'\n\n[x](#anything)", "# Set up\r\n\r\n[x](#set-up)\r"],
    # Links and paths.
    ["[x](docs/setup)", "[x](docs/)", "[x](./docs/setup.md 'T')", "[x](<docs/my setup.md>)", "[x](docs/my%20setup.md)", "[x](docs/setup.html)", "[x](../../wiki/Foo) [y](../)", "[x](tel:123) [y](#) [z]()", "![x](src/app.py?raw=true)",
     "[^1]: src/gone.py", "[note]: this is something", "[//]: # (comment)", "<img src=\"{{ url }}\">", "`[x](gone.md)` and ``[x](gone.md)``", "[Set up][s]\n\n[s]: docs/setup.md#first-run \"T\"", "| [x](docs/setup.md) | `src/app.py` |",
     "It fails:\n\n    src/gone.py:12 [x](gone.md)\n\n    `src/gone.py`", "`dist/app.js` and `target/release/app.d`", "`node_modules/.bin/tsc` and `.venv/bin/x.py`", "`vercel/next.js`, `Next.js` and `lodash.js`", "`feature/`, `fix/` and `release/3.x`", "`text/event.stream`", "`left-pad/lib/pad.css`",
     "`process.env`, `fetch()`, `os.path.join` and `isinstance()`", "Ask db.internal:5432, redis.local:6379 or `localhost:3000`.", "```js\nimport x from './gone'\n```\n\n[x](docs/setup.md#first-run)"],
    # Commands.
    ["```bash\n" + block + "\n```" for block in (
        "git clone https://example.com/acme/app.git\ncd app\nnpm run build", "npx create-thing my-app\ncd my-app\nnpm run dev:all\nmake go", "cd /tmp\nmake thing", "cd ~/x && make thing", "cd web\nnpm run dev\ncd ..\nnpm run build",
        "pnpm vitest\nyarn run vitest\nbun run tsc", "npm run build -- --watch", "npm run foo", "npm test\nyarn test\npnpm test", "(cd web && npm run dev)", "python -m pytest\nuv run pytest", "mkdir out && cd out && cmake .. && make && sudo make install",
        "./configure --prefix=/usr\nmake install", "node server.mjs")]])
def test_lines_that_are_true_or_claim_nothing_here_raise_no_alarm(repo, cases):
    write(repo, {"docs/my setup.md": "# x\n", "package.json": '{"scripts": {"test": "vitest", "build": "tsc"}, "dependencies": {"left-pad": "1"}}\n'})
    # A name the code never uses is told apart, and is no alarm.
    assert [(case, alarms) for case, said in told(repo, cases) if (alarms := [item for item in said if item[0] != "no-such-name"])] == []


def test_every_way_to_write_a_link_a_path_or_a_command_is_looked_up(repo):
    cases = {"[x][s]\n\n[s]: docs/gone.md": 3, "<a href=\"docs/gone.md\">x</a>": 1, "<img\n  src=\"assets/gone.svg\">": 2, "[a\nb](docs/gone.md)": 2, "[![b](assets/gone.svg)](docs/setup.md)": 1, "[x](docs/gone.md 'T')": 1,
             "[x](docs/gone)": 1, "`src/App.js`": 1, "`docs/gone/`": 1, "```bash\npnpm run deploy\n```": 2, "```bash\nyarn lint:js\n```": 2, "```bash\ncd web && npm run nope\n```": 2, "```bash\nbash scripts/gone.sh\n```": 2,
             "- a\n\n    `src/gone.py`": 3, "\x0c\n\u2028\n`src/gone.py`": 3, "# A\r\n\r\n[x](#b)\r": 3}
    assert [(case, [item[1] for item in said if item[0] != "no-such-name"]) for case, said in told(repo, cases)] == [(case, [line]) for case, line in cases.items()]


def test_a_file_named_without_a_folder_may_be_the_readers_own(repo):
    assert [kind for kind, *_ in found(check(repo, "Name it `config.py`, then run `python main.py`.\n"))] == ["no-such-name", "no-such-name"]
    write(repo, {"package.json": "{}\n", "web/package.json": "{}\n"})  # Without scripts here, a page may speak of theirs.
    assert [(kind, text) for kind, _, text, _ in found(check(repo, "Run `npm test`.\n"))] == [("no-such-name", "npm test")]


def test_commands_in_a_shell_block_follow_the_folder_they_move_to(repo):
    page = "```bash\n$ cd web && npm run dev\nnpm run lint:css\nnpm run build:web\n```\n\n```bash\nnpm run build && npm run nope\n```\n"
    assert [(line, text) for _, line, text, _ in found(check(repo, page))] == [(4, "npm run build:web"), (8, "npm run nope")]


def test_a_page_in_a_folder_is_read_from_there(repo):
    assert found(check(repo, "See `io.ts`, `../app.py` and [it](io.ts).\n", name="/src/util/README.md")) == []
    assert found(check(repo, "[Setup](docs/setup.md)\n", name="/src/util/README.md"))[0][3] == "docs/setup.md"


def test_agent_instructions(repo):
    page = ("# Rules\n\n@docs/setup.md\n@docs/gone.md and `@docs/quoted.md`\nWrite to a@example.com.\n- Never force-push to main.\n"
            "- Run the tests and the linter before you finish.\n- Prefer small functions that do one thing and say so in their name.\n") + "x\n" * 200
    write(repo, {"AGENTS.md": page, "CLAUDE.md": "@AGENTS.md\n\n1. Prefer small functions that do one thing and say so in their name.\n",
                 "docs/adr/0001-old.md": "`src/gone.py`\n", "CHANGELOG.md": "`src/gone.py`\n"})
    report = json.loads(run_raw("doc-check", "--target-dir", str(repo)).stdout)
    assert report["pages"] == ["AGENTS.md", "CLAUDE.md", "docs/setup.md"] and report["checked"]["imports"] == 3
    assert found(report) == [("broken-import", 4, "@docs/gone.md", None)]
    first, second = report["instructions"]
    assert (first["long"], second["long"]) == (True, False)
    assert [(rule["line"], rule["option"]) for rule in first["could_be_hooks"]] == [(6, "--guardrails"), (7, "--check")]
    assert report["said_twice"] == [{"page": "CLAUDE.md", "line": 3, "text": "Prefer small functions that do one thing and say so in their name.", "also": "AGENTS.md:8"}]
    assert report["too_much_for_codex"] is False
    text = run_raw("doc-check", "--target-dir", str(repo), "--pretty").stdout
    assert "over the 200 that agents follow well" in text and "a hook can hold this (--guardrails)" in text and "CLAUDE.md:3 repeats AGENTS.md:8" in text
    write(repo, {"AGENTS.md": "word " * 7000})
    assert json.loads(run_raw("doc-check", "--target-dir", str(repo)).stdout)["too_much_for_codex"]


def test_instructions_git_ignores_are_read_and_one_file_under_two_names_once(repo):
    write(repo, {"AGENTS.md": "Prefer small functions that do one thing and say so in their name.\n", ".git/info/exclude": "CLAUDE.md\nCLAUDE.local.md\n",
                 "CLAUDE.local.md": "`src/gone.py`\n"})
    try:
        (repo / "CLAUDE.md").symlink_to("AGENTS.md")
    except OSError:
        pytest.skip("needs symbolic links")
    report = json.loads(run_raw("doc-check", "--target-dir", str(repo)).stdout)
    assert report["pages"] == ["AGENTS.md", "CLAUDE.local.md", "docs/setup.md"] and report["said_twice"] == []
    assert [item["page"] for item in report["findings"]] == ["CLAUDE.local.md"]


def test_a_folder_without_git(tmp_path):
    write(tmp_path / "app", {"README.md": "`src/a.py` and `src/b.py`\n", "src/a.py": "a = 1\n"})
    report = json.loads(run_raw("doc-check", "--target-dir", str(tmp_path / "app")).stdout)
    assert [item["text"] for item in report["findings"]] == ["src/b.py"]


def test_the_text_says_what_was_looked_up(repo):
    text = check(repo, "`src/app.py` and `load_config`\n", args=("--pretty",))
    assert "looked up 1 path, 1 name" in text and "Every path, link, line and command leads somewhere." in text
    text = check(repo, "`src/gone.py` and `load_everything`\n", args=("--pretty",))
    assert "1: [no-such-file] src/gone.py" in text and "Names the code never uses" in text


def test_it_never_vouches_for_what_it_did_not_look_up(repo, tmp_path):
    vouched = "path, link, line and command leads somewhere."
    text = check(repo, "Words, and nothing else.\n", args=("--pretty",))
    assert "looked up nothing" in text and "so this says nothing about them." in text and vouched not in text
    text = check(repo, "`load_everything()` and `src/app.py`\n", args=("--pretty",))
    assert f"Apart from the names below, every {vouched}" in text and vouched not in check(repo, "`load_config()`\n", args=("--pretty",))
    text = check(repo, "[x](#gone) " + "word " * 2100 + "\n`src/app.py`\n", args=("--pretty",))
    assert "Not covered: " in text and "NOTE.md: 1 line of more than 10,000 characters." in text
    write(tmp_path / "bare", {"main.py": "a = 1\n"})
    assert "so nothing was read. Name the pages to check." in run_raw("doc-check", "--target-dir", str(tmp_path / "bare"), "--pretty").stdout


def test_a_page_shows_no_secret_and_nothing_a_terminal_acts_on(repo):
    key = "sk_" + "live_" + "a1B2" * 6
    page = f"`docs/{key}.md` [x](docs/gone\x1b[2J.md)\n- Never commit secrets such as {'x' * 150} {key}\n"
    write(repo, {"AGENTS.md": page, "CLAUDE.md": page})
    for text in (run_raw("doc-check", "--target-dir", str(repo), "--pretty").stdout, run_raw("doc-check", "--target-dir", str(repo)).stdout):
        assert "[REDACTED]" in text and "docs/gone" in text and "--guardrails" in text
        assert not [word for word in (key, key.lower(), key[:12], "\x1b", "\\u001b") if word in text]


def test_codex_reads_the_instructions_of_one_folder_and_those_above_it(repo):
    write(repo, {"AGENTS.md": "word " * 3000, "web/AGENTS.md": "word " * 3000, "src/AGENTS.md": "word " * 3000})
    assert json.loads(run_raw("doc-check", "--target-dir", str(repo)).stdout)["too_much_for_codex"] is False
    write(repo, {"web/app/AGENTS.md": "word " * 3000})
    assert "Codex reads 32 KiB of AGENTS.md files and leaves out the rest: here they come to 44 KiB." in run_raw("doc-check", "--target-dir", str(repo), "--pretty").stdout


def test_many_findings_are_counted_and_a_missing_page_is_an_error(repo):
    report = check(repo, "".join(f"`src/gone{number}.py`\n" for number in range(100)))
    assert (len(report["findings"]), report["more"]) == (80, 20)
    # A long kind leaves room for a short one, and the cut is counted by kind.
    text = check(repo, "".join(f"`src/gone{number}.py`\n" for number in range(100)) + "[x](#gone)\n", args=("--pretty",))
    assert "101: [broken-link] #gone (no such heading)" in text and "21 more not shown: 21 no-such-file." in text
    assert not json.loads(run_raw("doc-check", str(repo / "none.md"), "--target-dir", str(repo)).stdout)["success"]
    assert not json.loads(run_raw("doc-check", "--target-dir", str(repo / "none")).stdout)["success"]


def test_this_repository_keeps_its_own_word():
    """Paths and commands the public pages name exist, apart from ones that stand for the reader's own project."""
    from forge_test_helpers import ROOT
    report = json.loads(run_raw("doc-check", "--target-dir", str(ROOT)).stdout)
    assert not [item for item in report["findings"] if item["kind"] in ("broken-link", "broken-import", "no-such-line", "moved-line")]


@pytest.mark.parametrize("name,prefix", [("/nested/AGENTS.md", "$"), ("/dist/CLAUDE.local.md", "/")])
def test_retired_usertest_instructions_suggest_the_right_host_spelling(repo, name, prefix):
    old = prefix + "nicodeen:usertest"
    page = f"<!-- {old} -->\nRun `{old}` before shipping.\nUse {old} today.\n{old}-exhibit {old}_v2 /other:usertest"
    expected = [(n, old, f"use {prefix}nicodeen:user-testing") for n in (2, 3)]
    assert [(line, text, hint) for kind, line, text, hint in found(check(repo, page, name=name))
            if kind == "retired-skill"] == expected
    assert expected[0][2] in check(repo, page, name=name, args=("--pretty",))
    assert not found(check(repo, f"Replaced `{old}` in 0.11.0.", name="/docs/releases.md"))


@pytest.mark.parametrize("name,prefix", [(".claude/rules/team/review.md", "/"), (".codex/AGENTS.md", "$")])
def test_retired_call_in_a_personal_instruction_file_beside_the_checkout(repo, name, prefix):
    old = prefix + "nicodeen:usertest"
    report = check(repo, f"Run {old}.\n", name=name)
    assert ("retired-skill", 1, old, f"use {prefix}nicodeen:user-testing") in found(report)
