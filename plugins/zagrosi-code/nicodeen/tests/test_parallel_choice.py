"""Which sections go on at the same time, why each other one waits, and whether several workers pay."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from attestation_support import PLAN, commit, forge as load, run
from forge_test_helpers import run_text
from parallel_support import Part, commit_files, parallel, plan_repo, planned_project, write_files
from test_project_ledger import AUTH, BILLING

ONE, TWO, THREE, FOUR = "section-01-one", "section-02-two", "section-03-three", "section-04-four"


@pytest.fixture(scope="module")
def runtime():
    return load()


def waits(report: dict) -> dict[str, tuple[list[str], str]]:
    return {item["section"]: (item["for"], item["why"]) for item in report["waiting"]}


def meets(report: dict, *, apart: bool) -> dict[str, list[str]]:
    return {item["path"]: item["sections"] for item in report["collisions"] if item["apart"] is apart}


def test_waiting_sections_name_what_they_wait_for(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",), after=(ONE,)),
                                THREE: Part(("src/one.py", "src/three.py")), FOUR: Part(("src/four.py",))})
    report = parallel(runtime, repo, "plan", "--workers", "2")
    assert report["now"] == [ONE, FOUR]
    assert waits(report) == {TWO: ([ONE], "it builds on them"), THREE: ([ONE], "both own src/one.py")}
    assert report["layers"] == [[ONE, FOUR], [TWO, THREE]]
    assert waits(parallel(runtime, repo, "plan", "--workers", "1"))[FOUR] == ([], "no worker is free for it")
    text = run_text("parallel", "plan", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--workers", "2", "--pretty")
    assert text.splitlines()[:6] == ["Can start now (2 of 2 workers):", f"  {ONE}", f"  {FOUR}", "Wait:",
                                     f"  {TWO}: after {ONE}", f"  {THREE}: after {ONE}: both own src/one.py"]


def test_a_chain_does_not_pay(runtime, tmp_path):
    chain = plan_repo(tmp_path / "chain", {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",), after=(ONE,)),
                                           THREE: Part(("src/three.py",), after=(TWO,))})
    report = parallel(runtime, chain, "plan", "--workers", "4")
    assert report["pays"]["worth"] is False and report["pays"]["enough"] == 1
    assert report["pays"]["why"] == "the sections wait for each other, and handing out and merging take time too"
    assert "next_command" not in report

    fan = plan_repo(tmp_path / "fan", {name: Part((f"src/{name[-3:]}.py",)) for name in (ONE, TWO, THREE, FOUR)})
    report = parallel(runtime, fan, "plan", "--workers", "8")
    assert report["pays"]["worth"] is True and 1.3 <= report["pays"]["times"] < 4
    assert report["pays"]["enough"] in (3, 4) and f"; {report['pays']['enough']} would do as well as 8" in report["pays"]["why"]
    assert f"--planning-dir {(fan / PLAN).as_posix()}" in report["next_command"].replace("'", "") and "--workers 8" in report["next_command"]


def test_old_command_name_prints_the_same_plan(runtime, tmp_path, monkeypatch):
    monkeypatch.setattr(runtime.parallel_hosts._hosts, "detect_host", lambda: None)  # A terminal, where nothing tells which host it is for.
    monkeypatch.setattr(runtime.parallel_hosts.shutil, "which", lambda name, **more: f"/bin/{name}" if name in {"codex", "gemini"} else None)
    repo = plan_repo(tmp_path, {name: Part((f"src/{name[-3:]}.py",)) for name in (ONE, TWO, THREE, FOUR)})
    code, old = run(runtime, "parallel-plan", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--workers", "4")
    assert code == 0 and old == parallel(runtime, repo, "plan", "--workers", "4") and old["next_command"].endswith("--host codex")


def test_the_longest_chain_starts_first(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",)), THREE: Part(("src/three.py",), after=(TWO,))})
    assert parallel(runtime, repo, "plan", "--workers", "1")["now"] == [TWO]


@pytest.mark.parametrize("manifest, lock", [("package.json", "pnpm-lock.yaml"), ("web/package.json", "yarn.lock"), ("pyproject.toml", "uv.lock")])
def test_two_changes_to_one_lock_file_wait_for_each_other(runtime, tmp_path, manifest, lock):
    owns = {ONE: Part((manifest,)), TWO: Part((f"tools/{manifest}",)), THREE: Part(("src/three.py",))}
    repo = plan_repo(tmp_path, owns, files={lock: "lock\n", manifest: "{}\n", f"tools/{manifest}": "{}\n"})
    report = parallel(runtime, repo, "plan", "--workers", "3")
    assert meets(report, apart=True) == {lock: [ONE, TWO]}
    assert report["now"] == [ONE, THREE] and waits(report)[TWO][0] == [ONE]
    assert parallel(runtime, repo, "plan", "--workers", "3", "--share", lock)["now"] == [ONE, TWO, THREE]


def test_migrations_run_in_the_order_of_their_numbers(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("migrations/0005_total.sql",)), TWO: Part(("migrations/0004_orders.sql",)),
                                THREE: Part(("other/0004_mail.sql",))}, files={"migrations/0003_users.sql": "select 1;\n"})
    report = parallel(runtime, repo, "plan", "--workers", "3")
    assert report["now"] == [TWO, THREE]
    assert waits(report) == {ONE: ([TWO], "migration 0005_total.sql runs after 0004_orders.sql")}

    same = plan_repo(tmp_path / "same", {ONE: Part(("migrations/0004_total.sql",)), TWO: Part(("migrations/0004_orders.sql",))},
                     files={"migrations/0003_users.sql": "select 1;\n"})
    report = parallel(runtime, same, "plan", "--workers", "2")
    assert report["now"] == [ONE] and waits(report)[TWO][0] == [ONE]

    texts = plan_repo(tmp_path / "texts", {ONE: Part(("docs/migration-guide/02-mail.md",)), TWO: Part(("docs/migration-guide/03-users.md",))})
    assert parallel(runtime, texts, "plan", "--workers", "2")["now"] == [ONE, TWO], "nothing runs the pages of a guide in a row"


def test_a_file_that_lists_the_others_is_met_at_the_merge(runtime, tmp_path):
    files = {f"src/routes/{name}.ts": f"export const {name} = 1;\n" for name in ("users", "orders", "bills", "mails")}
    files["src/app.ts"] = "".join(f"import {{ {name} }} from './routes/{name}';\n" for name in ("users", "orders", "bills", "mails"))
    files["docs/words.md"] = "users and orders and bills and mails\n"  # Words, not a list of files.
    repo = plan_repo(tmp_path, {ONE: Part(("src/routes/teams.ts",)), TWO: Part(("src/routes/plans.ts",)), THREE: Part(("lib/three.ts",))}, files=files)
    report = parallel(runtime, repo, "plan", "--workers", "3")
    assert meets(report, apart=False) == {"src/app.ts": [ONE, TWO]} and not meets(report, apart=True)
    assert report["now"] == [ONE, TWO, THREE]
    (repo / "src/app.ts").unlink()
    assert parallel(runtime, repo, "plan", "--workers", "3")["pays"]["times"] > report["pays"]["times"], "one of the two has to settle it"
    write_files(repo, {"src/app.ts": files["src/app.ts"]})
    report = parallel(runtime, repo, "plan", "--workers", "3", "--apart", "src/app.ts")
    assert report["now"] == [ONE, THREE] and waits(report)[TWO][0] == [ONE]
    assert "it lists the files of src/routes/" in waits(report)[TWO][1]


def test_files_that_always_changed_together_are_told(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",)), THREE: Part(("src/three.py",))},
                     files={f"src/{name}.py": "start = 1\n" for name in ("one", "two", "three")})
    commit_files(repo, [{f"src/{name}.py": f"step = {turn}\n", "schema.json": f"{name} {turn}\n"} for turn in range(4) for name in ("one", "two")])
    commit_files(repo, [{"src/three.py": f"step = {turn}\n"} for turn in range(6)])
    report = parallel(runtime, repo, "plan", "--workers", "3")
    assert meets(report, apart=False) == {"schema.json": [ONE, TWO]}
    assert next(item["why"] for item in report["collisions"]) == "it changed 4 of the last 5 times that its files changed"


def test_a_section_that_names_a_new_file_of_another_one_comes_after_it(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",), text="\nCall `load()` from `src/two.py`.\n"), TWO: Part(("src/two.py",))})
    report = parallel(runtime, repo, "plan", "--workers", "2")
    assert report["now"] == [TWO]
    assert waits(report) == {ONE: ([TWO], f"{ONE} names it, and {TWO} creates it")}
    # A file that exists is there to be read, and two sections that name each other's new files still have an order.
    write_files(repo, {"src/two.py": "def load(): ...\n"})
    assert parallel(runtime, repo, "plan", "--workers", "2")["now"] == [ONE, TWO]
    (repo / "src/two.py").unlink()
    page = repo / PLAN / "sections" / f"{TWO}.md"
    page.write_text(page.read_text() + "\nCalled by `src/one.py`.\n")
    report = parallel(runtime, repo, "plan", "--workers", "2")
    assert report["now"] == [TWO] and not report["blocked_or_cyclic"]


def test_ready_units_of_a_project_are_taken_together(runtime, tmp_path):
    repo, project = planned_project(tmp_path)
    code, report = run(runtime, "parallel", "plan", "--project-dir", str(project), "--target-dir", str(repo), "--workers", "4")
    assert code == 0, report
    assert report["now"] == [f"{AUTH}/section-01-auth", f"{AUTH}/section-02-auths", "03-search/section-01-search", "03-search/section-02-searchs"]
    assert report["other_units"] == {BILLING: f"waits for {AUTH}", "04-mail": "has no plan yet"}
    assert "--project-dir" in report["next_command"]


def test_a_file_that_two_sections_declare_can_be_shared(runtime, tmp_path):
    """Then only what else they both own keeps them apart."""
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py", "web/routes.py", "docs/a.md")), TWO: Part(("src/two.py", "web/routes.py", "docs"))})
    def now(*share: str) -> tuple[list[str], list[str]]:
        apart = share[share.index("--apart"):] if "--apart" in share else ()
        report = parallel(runtime, repo, "plan", "--workers", "2", *(word for path in share[:len(share) - len(apart)] for word in ("--share", path)), *apart)
        return report["now"], [item["why"] for item in report["waiting"]]
    assert now() == ([ONE], ["both own docs and web/routes.py"])
    assert now("web/") == ([ONE], ["both own docs"])
    assert now("web/", "docs/a.md") == now(str(repo / "web"), str(repo / "docs/a.md")) == ([ONE, TWO], [])
    assert now("web", "docs/a.md", "--apart", "docs") == now("web", "docs/a.md")
    assert now(".", "--apart", "docs") == now("web"), "a dot is the folder of everything"
    assert now("web", "docs/a.md", "--apart", str(repo / "web/routes.py")) == ([ONE], ["both own web/routes.py"]), "the closest word counts"
    report = parallel(runtime, repo, "plan", "--share", "web/routes.py", "--apart", "web/routes.py", code=1)
    assert report["error"] == "Say either --share or --apart of web/routes.py, not both."
    note, = parallel(runtime, repo, "plan", "--share", "web/menu.html")["notes"]
    assert note == "No section that is left is known to write web/menu.html, so --share matters there only if one does after all."


def test_a_folder_without_git_is_judged_by_names_alone(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",))})
    plain = tmp_path / "plain"
    (repo / "planning").rename(plain)
    code, report = run(runtime, "parallel", "plan", "--planning-dir", str(plain / Path(PLAN).name), "--target-dir", str(tmp_path), "--workers", "2")
    assert code == 0 and report["now"] == [ONE, TWO] and report["collisions"] == []


def test_odd_names_are_read_and_a_commit_that_touched_everything_tells_nothing(runtime, tmp_path):
    odd = "src/od'd na me.py" if os.name == "nt" else "src/od'd na\tme.py"  # Windows allows no tab in a name.
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",))}, files={"src/one.py": "a = 1\n", "src/two.py": "a = 1\n"})
    commit_files(repo, [{odd: f"{turn}\n", "src/one.py": f"a = {turn}\n", "src/two.py": f"b = {turn}\n"} for turn in range(4)]
                 + [{f"wide/{number}.py": f"{turn}\n" for number in range(60)} | {"src/one.py": f"wide = {turn}\n"} for turn in range(5)])
    report = parallel(runtime, repo, "plan", "--workers", "2")
    assert set(meets(report, apart=False)) == {odd, "src/one.py", "src/two.py"} and report["now"] == [ONE, TWO]


@pytest.mark.parametrize(("text", "names", "unclear"), (
    ("- `src/cart.py`\n- src/\n- `web/pages/`", ["src", "src/cart.py", "web/pages"], []),
    ("- src/a.py (new)\n- src/b.py: the rules\n- src/c.py, only if it has to", ["src/a.py", "src/b.py", "src/c.py"], []),
    ("- `app/[id]/page.tsx`\n- app/(shop)/layout.tsx\n- `src/one file.py` — new", ["app/(shop)/layout.tsx", "app/[id]/page.tsx", "src/one file.py"], []),
    ("- `a.py`, `b.py` and `c.py` call `d.py`\n- e.py and f.py manifest blocks\n- src/g.py", ["a.py", "b.py", "c.py", "e.py", "f.py", "src/g.py"], []),
    ("- Create: `src/new.py`\n- [ ] Rename `src/old.py` to `src/newer.py`\n- Leave `src/other.py` alone\n- src/x.py", ["src/new.py", "src/newer.py", "src/old.py", "src/x.py"], []),
    ("- `src/cart/**`\n- `src/shop/*`\n- `src/*/api.py`\n- `../else.py`", ["src/cart", "src/shop"], ["../else.py", "src/*/api.py"]),
    ("```\nsrc/a b.py\nsrc/c.py  # new\nsrc/d.py (new)\n- src/e/\n```\n- `not/this.py`", ["src/a b.py", "src/c.py", "src/d.py", "src/e"], []),
    ("- Makefile\n- nothing.else\n- words that name nothing", ["Makefile", "nothing.else"], []),
    ("- Modified file: `src/k.py`\n- **Tests:** `tests/test_k.py`\n- `src/m.py` and its test `tests/test_m.py`", ["src/k.py", "src/m.py", "tests/test_k.py", "tests/test_m.py"], []),
    ("- Extends `src/k.py`\n- [`src/l.py`](../src/l.py)\n\n| File | Why |\n|---|---|\n| `src/m.py` | new |", ["src/k.py", "src/l.py", "src/m.py"], []),
    ("- `src/a.py`\n\nRead-only:\n- `src/b.py`\n- `src/c.py`\n\nIts tests:\n- `tests/test_a.py`", ["src/a.py", "tests/test_a.py"], []),
))
def test_the_files_that_a_section_names(runtime, tmp_path, text, names, unclear):
    """Two sections that own one file never go on at once, however their plan writes its name down."""
    write_files(tmp_path, {"Makefile": ""})
    assert runtime.parallel_scope.owned(tmp_path, f"# One\n\n## Owned files\n\n{text}\n\n## Tests first\n\n- `tests/later.py`\n") == (names, unclear, [])


def test_a_file_that_a_section_only_speaks_of_is_told(runtime, tmp_path):
    """Whether it is the section's own is not said there, so somebody should know that nothing keeps others from it."""
    line = "`src/k.py`: adds the handler; also touches `src/l.py`"
    assert runtime.parallel_scope.owned(tmp_path, f"# One\n\n## Owned files\n\n- {line}\n") == (["src/k.py"], [], ["src/l.py"])
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",)), TWO: Part(("src/two.py",))})
    page = repo / PLAN / "sections" / f"{ONE}.md"
    page.write_text(page.read_text().replace("```text\nsrc/one.py\n```", f"- `src/one.py`\n- {line}"))
    note, = parallel(runtime, repo, "plan", "--workers", "2")["notes"]
    assert ONE in note and "src/l.py" in note and "src/k.py" not in note


def test_a_folder_that_two_sections_own_keeps_them_apart(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py", "docs/")), TWO: Part(("src/two.py", "docs/two.md"))})
    assert waits(parallel(runtime, repo, "plan", "--workers", "2"))[TWO] == ([ONE], "both own docs/two.md")
    page = repo / PLAN / "sections" / f"{ONE}.md"
    page.write_text(page.read_text().replace("docs/", "docs/*.md"))
    report = parallel(runtime, repo, "plan", code=1)
    assert report["no_single_file"] == {ONE: ["docs/*.md"]} and "no pattern" in report["next_action"] and ONE in report["next_action"]


def test_a_lock_file_above_the_folder_that_the_plan_builds_in(runtime, tmp_path):
    """A workspace has one lock file for all its packages. Whoever owns a whole package may leave its manifest as it is."""
    files = {"pnpm-lock.yaml": "", "apps/shop/package.json": "{}", **{f"apps/shop/{name}/package.json": "{}" for name in ("one", "two", "three", "four")}}
    repo = plan_repo(tmp_path, {ONE: Part(("one/package.json",)), TWO: Part(("two/package.json",)), THREE: Part(("three",)), FOUR: Part(("four",))}, files=files)
    code, report = run(runtime, "parallel", "plan", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo / "apps/shop"), "--workers", "4")
    assert code == 0 and report["now"] == [ONE] and waits(report)[TWO] == ([ONE], "both would write ../../pnpm-lock.yaml "
                                                                                 f"({ONE}: one/package.json changes it; {TWO}: two/package.json changes it)")
    files = {name: text for name, text in files.items() if name != "apps/shop/package.json"}
    folders = plan_repo(tmp_path / "folders", {ONE: Part(("apps/shop/three",)), TWO: Part(("apps/shop/four",))}, files=files)
    report = parallel(runtime, folders, "plan", "--workers", "2")
    assert report["now"] == [ONE, TWO] and meets(report, apart=False) == {"pnpm-lock.yaml": [ONE, TWO]}


def test_new_packages_of_a_workspace_change_its_lock_file(runtime, tmp_path):
    """Each folder beside them has a manifest, so they will have one, although no section says so. One that has a lock file of its own is no part of it."""
    files = {"pnpm-lock.yaml": "", **{f"packages/{name}/package.json": "{}" for name in ("one", "two", "three")}, "docs/a/text.md": "", "docs/b/text.md": ""}
    repo = plan_repo(tmp_path, {ONE: Part(("packages/mail",)), TWO: Part(("packages/bills",)), THREE: Part(("docs/c",)), FOUR: Part(("docs/d",))}, files=files)
    report = parallel(runtime, repo, "plan", "--workers", "4")
    assert report["now"] == [ONE, THREE, FOUR] and meets(report, apart=True) == {"pnpm-lock.yaml": [ONE, TWO]}
    assert "packages/bills/package.json changes it" in waits(report)[TWO][1]
    write_files(repo, {f"packages/{name}/yarn.lock": "" for name in ("one", "two", "three")})
    commit(repo, "a lock file for each package")
    assert parallel(runtime, repo, "plan", "--workers", "4")["now"] == [ONE, TWO, THREE, FOUR]


def test_a_lock_file_that_git_ignores_is_everybodys_own(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("one/Cargo.toml",)), TWO: Part(("two/Cargo.toml",))}, files={"one/Cargo.toml": "", "two/Cargo.toml": ""}, ignore="Cargo.lock\n")
    write_files(repo, {"Cargo.lock": "version = 4\n"})
    report = parallel(runtime, repo, "plan", "--workers", "2")
    assert report["now"] == [ONE, TWO] and not report["collisions"]
    (repo / ".gitignore").unlink()
    commit(repo, "a lock file for all")
    assert parallel(runtime, repo, "plan", "--workers", "2")["now"] == [ONE]


def test_units_in_folders_of_their_own_meet_in_the_lock_file_above_both(runtime, tmp_path):
    repo, project = planned_project(tmp_path)
    for unit, name in ((AUTH, "auth"), ("03-search", "search")):
        write_files(repo, {f"apps/{name}/package.json": "{}"})
        page = project / unit / f"sections/section-01-{name}.md"
        page.write_text(page.read_text().replace(f"src/{name}.py", "package.json"))
        run(runtime, "implement-setup", "--sections-dir", str(page.parent), "--target-dir", str(repo / "apps" / name))
    write_files(repo, {"pnpm-lock.yaml": ""})
    commit(repo, "a package for each unit")
    one, other = f"{AUTH}/section-01-auth", "03-search/section-01-search"

    def plan(*words: str) -> dict:
        code, report = run(runtime, "parallel", "plan", "--project-dir", str(project), "--workers", "4", *words)
        assert code == 0, report
        return report
    why = f"both would write pnpm-lock.yaml ({one}: package.json changes it; {other}: package.json changes it)"
    assert waits(plan()) == {other: ([one], why.replace(f"{one}: package.json changes it; {other}: ", ""))}
    for name in ("pnpm-lock.yaml", "../../pnpm-lock.yaml", str(repo / "pnpm-lock.yaml")):
        report = plan("--share", name)
        assert not report["waiting"] and meets(report, apart=False) == {"pnpm-lock.yaml": [one, other]}, "it goes by both names"
        assert "notes" not in plan("--apart", name)


def test_a_new_folder_beside_others_meets_what_lists_them(runtime, tmp_path):
    names = ("users", "orders", "bills", "mails")
    files = {f"src/modules/{name}/{part}.ts": "export {};\n" for name in names for part in ("index", "service")}
    files |= {f"docs/pages/page{number}/text.md": "" for number in range(9)}  # As deep, and beside something else.
    files["src/app.ts"] = "".join(f"import {{ {name} }} from './modules/{name}';\n" for name in names)
    repo = plan_repo(tmp_path, {ONE: Part(("src/modules/teams/index.ts", "src/modules/teams/service.ts")), TWO: Part(("src/modules/plans",)), THREE: Part(("lib/three.ts",))}, files=files)
    report = parallel(runtime, repo, "plan", "--workers", "3")
    assert meets(report, apart=False) == {"src/app.ts": [ONE, TWO]} and report["now"] == [ONE, TWO, THREE]
    assert "it lists the folders of src/modules/" in report["collisions"][0]["why"]


def test_what_changed_whenever_a_folder_came_in_is_met(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("shop/teams/main.go",)), TWO: Part(("shop/plans",))}, files={"shop/setup.txt": "start\n"})
    commit_files(repo, [{f"shop/{name}/main.go": "package main\n", f"shop/{name}/go.txt": "", "shop/setup.txt": f"{name}\n"} for name in ("users", "orders", "bills")]
                 + [{"shop/users/main.go": f"package main // {turn}\n"} for turn in range(6)])
    report = parallel(runtime, repo, "plan", "--workers", "2")
    assert meets(report, apart=False) == {"shop/setup.txt": [ONE, TWO]}
    assert report["collisions"][0]["why"] == "it changed 3 of the last 3 times that something like its new files came in"


def test_a_file_in_a_folder_that_another_section_makes_comes_after_it(runtime, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",), text="\nCall `load()` from `src/store/read.py`.\n"), TWO: Part(("src/store",))})
    assert waits(parallel(runtime, repo, "plan", "--workers", "2")) == {ONE: ([TWO], f"{ONE} names it, and {TWO} creates it")}


def test_files_to_keep_sections_apart_are_those_that_they_speak_of(runtime, tmp_path):
    """Nobody knew that both write it, so its word is worth something. For a file that no section names, it says that it does nothing."""
    text = "\nAdd its line to `web/menu.html`.\n"
    repo = plan_repo(tmp_path, {ONE: Part(("src/one.py",), text=text), TWO: Part(("src/two.py",), text=text), THREE: Part(("src/three.py",))}, files={"web/menu.html": "<ul>\n"})
    assert parallel(runtime, repo, "plan", "--workers", "3")["now"] == [ONE, TWO, THREE]
    report = parallel(runtime, repo, "plan", "--workers", "3", "--apart", "web/menu.html")
    assert report["now"] == [ONE, THREE] and waits(report)[TWO] == ([ONE], "both would write web/menu.html (as --apart says)") and "notes" not in report
    report = parallel(runtime, repo, "plan", "--workers", "3", "--apart", "web/other.html")
    assert report["now"] == [ONE, TWO, THREE]
    assert report["notes"] == ["No section that is left is known to write web/other.html, so --apart changes nothing there. Name it in the text of those that do."]


@pytest.mark.parametrize(("there", "owned", "others", "names"), (
    (("0006_a.sql", "0007_b.sql"), ("db/0007_c.sql",), (), {"db/0007_c.sql": "db/0008_c.sql"}),
    (("0006_a.sql",), ("db/0007_c.sql",), ("db/0007_d.sql", "db/0008_e.sql"), {"db/0007_c.sql": "db/0009_c.sql"}),
    (("0006_a.sql",), ("db/0007_c.sql",), ("other/0007_d.sql",), {}),
    (("0007_b.up.sql", "0007_b.down.sql"), ("db/0007_c.up.sql", "db/0007_c.down.sql", "db/0008_d.up.sql"), (),
     {"db/0007_c.up.sql": "db/0008_c.up.sql", "db/0007_c.down.sql": "db/0008_c.down.sql", "db/0008_d.up.sql": "db/0009_d.up.sql"}),
    (("V1__a.sql", "V2__b.sql"), ("db/V2__c.sql",), (), {"db/V2__c.sql": "db/V3__c.sql"}),
    (("0007_a.sql", "0007_b.sql"), ("db/0007_c.sql",), (), {}),  # There a number twice is nothing new.
    (("20261201120000_a.sql",), ("db/20261201120000_b.sql",), (), {}),
    (("2026-report.md",), ("db/2026-costs.md",), (), {}),
    (("0007_b.sql",), ("db/0007_b.sql",), (), {}),  # Its own, which is there already.
    (("01-input.json",), ("db/cases/01-expected.json",), (), {}),
))
def test_a_number_that_is_taken_goes_up(runtime, tmp_path, there, owned, others, names):
    write_files(tmp_path, {f"db/{name}": "" for name in there})
    assert runtime.parallel_collisions.renumbered(tmp_path, owned, others) == names
