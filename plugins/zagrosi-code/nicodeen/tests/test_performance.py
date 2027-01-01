"""Matched workloads require identical results and reproducible counters."""
import json
import os
import shutil
import subprocess
import sys
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path

import pytest
from forge_test_helpers import STARTS, git_out, install_editable, installing, load_zagrosi_module, run_raw, unproven, write_program
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable
from test_verification_symlinks import symlink


@pytest.fixture
def page(tmp_path):
    repo = tmp_path / "shop"
    repo.mkdir()
    git_out(repo, "init", "-q")
    git_out(repo, "config", "user.name", "Test")
    git_out(repo, "config", "user.email", "test@example.invalid")
    script = repo / "page.py"
    script.write_text("""import json
from pathlib import Path
Path('ran').touch()
print(json.dumps(dict(workload="page-100", result=list(range(100)), queries=2, network_calls=1, elapsed_ms=50)))
""")
    git_out(repo, "add", ".")
    git_out(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "base")

    def measure(*args):
        command = run_raw("performance", "--target-dir", str(repo), "--base", "HEAD", *args,
                          "--", sys.executable, "page.py")
        assert not (repo / "ran").exists()
        result = json.loads(command.stdout)
        assert result["success"] == (command.returncode == 0)
        return result

    return repo, script, measure


def test_query_budget_and_packet_are_bound_to_the_candidate(page, tmp_path):
    repo, script, measure = page
    script.write_text(script.read_text().replace("queries=2", "queries=102"))
    report = measure("--max-queries", "2", "--max-network-calls", "1")
    assert report["status"] == "regression"
    assert report["counters"]["queries"] == {"before": 2, "after": 102, "limit": 2, "status": "regression"}
    assert report["counters"]["network_calls"]["status"] == "passed"
    assert "page-100" not in str(report)
    path = tmp_path / "cost.json"
    path.write_text(json.dumps(report))
    packet = load_zagrosi_module().performance.packet(path, repo)
    assert "102" in packet and "regression" in packet
    nested = repo / "web"
    nested.mkdir()
    assert load_zagrosi_module().performance.packet(path, nested) == packet
    path.write_text(json.dumps({**report, "counters": None}))
    with pytest.raises(ValueError):
        load_zagrosi_module().performance.packet(path, repo)
    path.write_text(json.dumps(report))
    script.write_text("pass")
    assert "stale" in load_zagrosi_module().performance.packet(path, repo)


@pytest.mark.parametrize("change", ["range(99)", "range(101)"])
def test_cheaper_incorrect_result_cannot_pass(page, change):
    _, script, measure = page
    script.write_text(script.read_text().replace("range(100)", change).replace("queries=2", "queries=1"))
    assert measure("--max-queries", "2")["status"] == "mismatch"


def test_noisy_timing_cannot_prove_a_budget(page):
    _, script, measure = page
    script.write_text(script.read_text().replace("elapsed_ms=50", "elapsed_ms=500 if Path('odd').exists() else 1")
                      + "\nPath('odd').touch()\n")
    assert measure("--max-slowdown-pct", "5")["status"] == "inconclusive"


def test_a_command_that_installs_a_copy_is_refused(page, tmp_path, monkeypatch):
    command = installing(tmp_path / "env", monkeypatch)
    report = json.loads(run_raw("performance", "--target-dir", str(page[0]), "--base", "HEAD", "--max-queries", "2", "--", *command).stdout)
    assert f"The command installed a copy, which is gone now, into {tmp_path / 'env'}" in report["error"] and "counters" not in report, report


def test_stable_counts_and_failure_paths(page):
    _, script, measure = page
    assert measure("--max-network-calls", "1", "--max-slowdown-pct", "0")["success"]
    for value in ("True", "None", "-1", "1.5"):
        script.write_text(f'print(\'{{"workload":"test","result":true,"queries":{value}}}\')')
        assert not measure("--max-queries", "2")["success"]
    script.write_text("raise SystemExit(42)")
    assert not measure("--max-queries", "2")["success"]


@pytest.fixture
def compare(page):
    """Compare a package that is installed from a folder of the project before and after a change to it."""
    repo, _, _ = page

    def run(folder, name, finder=False, start=lambda python, link: [python], environment=None):
        code = repo / folder / "__init__.py"
        code.parent.mkdir(parents=True, exist_ok=True)
        code.write_text("queries = 2\n")
        (repo / ".gitignore").write_text(".venv\n")
        git_out(repo, "add", ".")
        git_out(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "package")
        install_editable(repo, "tools/code", finder="tools")  # Not used, so it doesn't matter.
        python, link = install_editable(repo, folder, finder=name if finder else "", environment=environment)
        code.write_text("queries = 102\n")
        uses = f"import json, logging, {name} as own; logging.getLogger(); print(json.dumps(dict(workload='own', result=1, queries=own.queries)))"
        return json.loads(run_raw("performance", "--target-dir", str(repo), "--base", "HEAD", "--max-queries", "200", "--", *start(python, link), "-c", uses).stdout)
    return run


OWN = {"before": 2, "after": 102, "limit": 200, "status": "passed"}


@pytest.mark.parametrize("folder, name, finder", [("packages/cart/src/cart", "cart", False), ("packages/cart/cart", "cart", True),
                                                  ("packages/log/acme/logging", "acme.logging", True), ("packages/cart/code", "cart", True), (".", "shop", True),
                                                  ("vendor/site-packages/cart", "cart", False)])
def test_each_side_runs_its_own_code_of_a_package_that_is_installed_from_the_project(compare, folder, name, finder):
    """An editable install leads to the project's folder, which holds the changed version alone and may have another name."""
    report = compare(folder, name, finder)
    assert report["success"] and report["counters"]["queries"] == OWN, report


@pytest.mark.skipif(os.name == "nt", reason="Tools are linked to on POSIX only")
def test_each_side_runs_its_own_code_behind_a_link_to_a_program_of_another_environment(compare, tmp_path):
    """As `uv tool install --editable` and pipx link their programs into ~/.local/bin."""
    def linked(python, _):
        tool = tmp_path / "tool/bin/own"
        tool.write_text(f"#!/bin/sh\nexec '{python}' \"$@\"\n")
        tool.chmod(0o755)
        (tmp_path / "own").symlink_to(tool)
        return [str(tmp_path / "own")]

    report = compare("packages/cart/src/cart", "cart", start=linked, environment=tmp_path / "tool")
    assert report["success"] and report["counters"]["queries"] == OWN, report


@pytest.mark.parametrize("words", [
    [sys.executable, "-c", STARTS, "{}"], *(pytest.param(words, marks=pytest.mark.skipif(os.name == "nt", reason="needs a POSIX shell")) for words in (
        ["env", "MODE=1", "PYTHONPATH=tools", "{}"], ["sh", "-c", "PYTHONPATH= '{}' \"$@\"", "sh"]))], ids=["Python", "env", "sh"])
def test_each_side_runs_its_own_code_whatever_starts_the_python_that_has_it(compare, tmp_path, words):
    report = compare("packages/cart/src/cart", "cart", start=lambda python, _: [word.replace("{}", python) for word in words], environment=tmp_path / "env")
    assert report["success"] and report["counters"]["queries"] == OWN, report


# Finders as two tools write them, cut to what leads to a package: of setuptools for a folder that is no package itself, and of editables.
SPACES = """import sys
from importlib.machinery import ModuleSpec, PathFinder
NAMESPACES = {{'cart': [{0!r}]}}
class Finder:
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        if name in NAMESPACES:
            return PathFinder.find_spec('code', NAMESPACES[name])
sys.meta_path.append(Finder)
"""
REDIRECTS = """import sys
from importlib.util import spec_from_file_location
class Finder:
    _redirections = {{'cart': {0!r} + '/code/__init__.py'}}
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        return spec_from_file_location(name, cls._redirections[name]) if name in cls._redirections else None
sys.meta_path.append(Finder)
"""


@pytest.mark.parametrize("finder", [SPACES, REDIRECTS], ids=["namespaces", "redirections"])
def test_each_side_runs_its_own_code_whichever_tool_wrote_the_finder(compare, tmp_path, finder):
    def installed(python, link):
        link.with_name("own_finder.py").write_text(finder.format(str(tmp_path / "shop/packages/cart")))
        link.write_text("import own_finder\n")
        return [python]

    report = compare("packages/cart/code", "cart", start=installed)
    assert report["success"] and report["counters"]["queries"] == OWN, report


def test_a_program_that_is_installed_in_the_project_is_none_of_its_code(compare, tmp_path):
    """As .venv/bin/pytest, which both sides use."""
    def program(python, _):
        (tool := tmp_path / "shop/.venv/tool.py").write_text("import sys; exec(sys.argv[2])\n")
        return [python, str(tool)]

    report = compare("packages/cart/src/cart", "cart", start=program)
    assert report["success"] and report["counters"]["queries"] == OWN and "note" not in report, report


@pytest.mark.parametrize("option, refused", [("-I", True), ("-BE", True), ("-B", False)])
def test_a_python_that_cannot_be_kept_in_a_copy_is_refused(compare, option, refused):
    report = compare("packages/cart/src/cart", "cart", start=lambda python, _: [python, "-W", "error::EncodingWarning", option])
    assert ("With -I or -E" in report.get("error", "")) == refused != report["success"], report


@pytest.mark.parametrize("refused, command", [
    *((True, text) for text in ("/x y/bin/python3 -I x.py", "C:\\x\\python.exe -E x.py", "sh -c 'cd lib && \"/x/python\" -W error -sI x.py'", "env -S\"pypy3 -Xdev -I x.py\"",
                                "echo $(python -I x.py)")),
    *((False, text) for text in ("swig -python -Iinclude shop.i", "cc -lpython3.13 -I/x/include", "cc -I/x/include/python3.13 -I/x", "make PYTHON=/x/python3 -Itools",
                                 "python -msphinx -E docs", "python -m sphinx -E docs", "python x.py -I", "ipython -I"))])
def test_the_options_of_another_program_isolate_no_python(tmp_path, refused, command):
    copies = load_zagrosi_module().project_copy
    git_out(tmp_path, "init", "-q")
    if refused:
        with pytest.raises(ValueError, match="With -I or -E"):
            copies.keep_apart(tmp_path, command.split(), tmp_path / "run")
    else:
        assert copies.keep_apart(tmp_path, command.split(), tmp_path / "run") == (set(), "")


@pytest.mark.parametrize("linked", [False, True])
def test_a_package_that_only_the_project_has_there_is_refused(compare, tmp_path, linked):
    """The base has its folder elsewhere, or a link in the environment leads to it, so both sides would run the changed code."""
    repo = tmp_path / "shop"

    def moved(python, link):
        if linked:
            symlink(link.with_name("cart"), repo / "libs/cart")
            link.unlink()
        else:
            (repo / "libs").rename(repo / "packages")
            (repo / "packages/cart.egg-info").mkdir()  # A copy gets it, but no folder just for it.
            link.write_text(str(repo / "packages"))
        return [python]

    report = compare("libs/cart", "cart", start=moved)
    used = repo / ("libs" if linked else "packages") / "cart/__init__.py"
    assert f"Python used {used}, the project's own" in report["error"] and "counters" not in report, report


@pytest.mark.parametrize("text", ["import sys; sys.path.append({0!r})", "import sys; sys.path = [{0!r}, *sys.path]", "import site; site.addsitedir({1!r})"],
                         ids=["last", "first", "finder"])
def test_each_side_runs_its_own_code_where_the_startup_file_of_an_environment_leads_into_the_project(compare, tmp_path, monkeypatch, text):
    """The environment's `sitecustomize` runs after that of nicodeen."""
    def led(_, link):
        (tmp_path / "sitecustomize.py").write_text(text.format(str(tmp_path / "shop/packages/cart/src"), str(link.parent)))
        return [sys.executable]

    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    report = compare("packages/cart/src/cart", "cart", finder=True, start=led, environment=tmp_path / "env")
    assert report["success"] and report["counters"]["queries"] == OWN, report


LEFT = ["sh", "-c", 'mkdir left && cd left && rmdir ../left && exec "$0" "$@"']


@pytest.mark.parametrize("early, environment, starts", [
    (True, "env", []), (True, "shop", []), (False, "env", []),
    pytest.param(True, "env", LEFT, marks=pytest.mark.skipif(os.name == "nt", reason="Windows keeps a folder that a program runs in"))],
    ids=["before", "before, in a project that is an environment", "after", "before, in a folder that is gone"])
def test_a_package_that_loads_before_or_is_found_after_python_is_led_to_the_copy_is_refused(compare, tmp_path, early, environment, starts):
    """A .pth file can import it itself, and a program can add the environment that knows it."""
    def loaded(python, link):
        (tmp_path / "shop/.git/info/exclude").write_text("bin\ninclude\nlib\nlib64\nscripts\npyvenv.cfg\n")
        if early:
            link.write_text(f"{tmp_path / 'shop/packages/cart/src'}\nimport cart\n")
            return [*starts, python]
        return [sys.executable, "-c", f"import site, sys; site.addsitedir({str(link.parent)!r}); exec(sys.argv[2])"]

    report = compare("packages/cart/src/cart", "cart", finder=not early, start=loaded, environment=tmp_path / environment)
    assert f"Python used {tmp_path / 'shop/packages/cart/src/cart/__init__.py'}, the project's own" in report["error"] and "counters" not in report, report


@pytest.mark.parametrize("name, called", [("shop", "{0}/SHOP"), ("caf\u00e9", "{0}/cafe\u0301"), ("shop", "/System/Volumes/Data{0}/shop")],
                         ids=["case", "accent", "mount"])
def test_a_python_is_led_to_the_copy_where_an_install_has_another_name_for_the_project(tmp_path, name, called):
    """Some disks take a name in other letters too, and a mount shows a folder in a second place, as macOS does with its data."""
    target, copy, called = tmp_path / name, tmp_path / "run/copy", Path(called.format(tmp_path.resolve()))
    for folder in (target, copy):
        (folder / "lib/cart").mkdir(parents=True)
        (folder / "lib/cart/__init__.py").touch()
    if not called.exists():
        pytest.skip("Nothing here has that name")
    python, link = install_editable(target, "lib/cart", environment=tmp_path / "env")
    link.write_text(str(called / "lib"), encoding="utf-8")
    place = load_zagrosi_module().python_in_copy.start(target, copy, ["lib/cart/__init__.py"])
    subprocess.run([python, "-c", "import cart, os; assert os.path.samefile(cart.__file__, 'lib/cart/__init__.py')"], env={**os.environ, "PYTHONPATH": str(place)}, cwd=copy, check=True)
    assert (place / "proof").exists() and not (place / "used").exists()


def test_a_project_that_lies_among_the_packages_of_a_python_is_told(tmp_path):
    """Python finds a clone in `site-packages` as it does a package there."""
    python, link = install_editable(tmp_path, "nothing", environment=tmp_path / "env")
    target, copy = link.with_name("shop"), tmp_path / "run/copy"
    for folder in (target, copy):
        folder.mkdir(parents=True)
    (target / "__init__.py").touch()
    place = load_zagrosi_module().python_in_copy.start(target, copy)
    subprocess.run([python, "-c", "import shop"], env={**os.environ, "PYTHONPATH": str(place)}, cwd=copy, check=True)
    assert (place / "used").read_bytes() == b"__init__.py\0"


def test_a_python_whose_startup_file_fails_proves_nothing(tmp_path):
    """Here a module that was there before can't say where it is from."""
    python, link = install_editable(tmp_path, "nothing", environment=tmp_path / "env")
    link.write_text("import sys, types; sys.modules['odd'] = type('Odd', (types.ModuleType,), {'__file__': property(lambda _: 1 / 0)})('odd')\n")
    (copy := tmp_path / "run/copy").mkdir(parents=True)
    place = load_zagrosi_module().python_in_copy.start(tmp_path, copy)
    said = subprocess.run([python, "-c", ""], env={**os.environ, "PYTHONPATH": str(place)}, cwd=copy, capture_output=True, text=True, check=True)
    assert "ZeroDivisionError" in said.stderr and not (place / "proof").exists(), said


@pytest.mark.parametrize("folder", ["src/cart", "cart"])
def test_what_an_older_editable_install_tells_of_a_package_is_there_for_each_side(compare, tmp_path, folder):
    """`setup.py develop` leaves its version and programs in the project, where Git ignores them."""
    def installed(python, _):
        (tmp_path / "shop/.git/info/exclude").write_text("*.egg-info\n")
        (told := (tmp_path / "shop" / folder).with_name("cart.egg-info")).mkdir()
        (told / "PKG-INFO").write_text("Metadata-Version: 2.1\nName: cart\nVersion: 1.2\n")
        return [python, "-c", "import sys; from importlib.metadata import version; assert version('cart') == '1.2'; exec(sys.argv[2])"]

    report = compare(folder, "cart", start=installed)
    assert report["success"] and report["counters"]["queries"] == OWN, report


def test_a_program_of_an_older_editable_install_that_runs_a_file_of_the_project_is_refused(page, tmp_path):
    """`setup.py develop` writes such a program for each script of the project."""
    repo, script, _ = page
    program = tmp_path / "env/bin/page"
    program.parent.mkdir(parents=True)
    program.write_text(f"__file__ = {str(script)!r}\nwith open(__file__) as f:\n    exec(compile(f.read(), __file__, 'exec'))\n")
    report = json.loads(run_raw("performance", "--target-dir", str(repo), "--base", "HEAD", "--max-queries", "2", "--", sys.executable, str(program)).stdout)
    assert f"Python used {script}, the project's own" in report["error"] and "counters" not in report, report


def copied(python, link):
    """As `pip install .` does it, without -e."""
    shutil.copytree(Path(link.read_text(encoding="utf-8").strip()) / "cart", link.with_name("cart"))
    link.unlink()
    return [python]


@pytest.mark.parametrize("start", [
    pytest.param(lambda python, _: ["env", "-i", python], marks=pytest.mark.skipif(os.name == "nt", reason="needs env"), id="without its variables"),
    pytest.param(lambda python, _: [sys.executable, "start.py", python], id="by a script, with -I"), pytest.param(copied, id="installed without -e")])
def test_a_command_that_runs_the_project_s_own_code_unseen_is_told(page, compare, tmp_path, start):
    """Both sides have the new cost then, but nothing of the package was seen to load from either copy."""
    (page[0] / "start.py").write_text("import subprocess, sys; sys.exit(subprocess.run([sys.argv[1], '-I', *sys.argv[2:]]).returncode)\n")
    report = compare("packages/cart/src/cart", "cart", start=start, environment=tmp_path / "env")
    assert report["counters"]["queries"] == OWN | {"before": 102} and report["note"] == unproven("base", "candidate"), report


def test_a_benchmark_that_never_touches_a_changed_python_file_is_told(page):
    """It says nothing about the change. What Python never runs needs no proof, nor does the side that lacks a file."""
    repo, _, measure = page
    for name in ("page.css", "page.pyi"):
        (repo / name).touch()
    assert "note" not in measure("--max-queries", "2")
    (repo / "unused.py").touch()
    assert measure("--max-queries", "2")["note"] == unproven("candidate")
    git_out(repo, "add", ".")
    git_out(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "unused")
    (repo / "unused.py").write_text("v = 1\n")
    assert measure("--max-queries", "2")["note"] == unproven("base", "candidate")


@pytest.mark.parametrize("command", [["src/cart/bench.py"], ["-m", "cart.bench"]], ids=["name", "module"])
@pytest.mark.parametrize("change", ["edited", "added", "deleted"])
def test_an_ordinary_benchmark_of_a_change_leaves_no_doubt(page, command, change):
    repo, _, _ = page
    (repo / "src/cart").mkdir(parents=True)
    bench, extra = repo / "src/cart/bench.py", repo / "src/cart/extra.py"
    bench.write_text("import contextlib\nwith contextlib.suppress(ImportError):\n    import cart.extra\n" + COST.format(2))
    if change == "deleted":
        extra.touch()
    git_out(repo, "add", ".")
    git_out(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "bench")
    if change == "edited":
        bench.write_text(bench.read_text() + "\n")
    elif change == "added":
        extra.touch()
    else:
        extra.unlink()
    report = json.loads(run_raw("performance", "--target-dir", str(repo), "--base", "HEAD", "--max-queries", "2", "--", sys.executable, *command).stdout)
    assert report["success"] and "note" not in report, report


def test_a_doubt_joins_the_note_until_a_changed_file_was_seen_to_load(tmp_path):
    """Of cart.pyx, only what is built from it can load."""
    guard, copy = load_zagrosi_module().python_in_copy, tmp_path / "run/base"
    (copy / "lib").mkdir(parents=True)
    for name in ("cart.pyx", f"cart{EXTENSION_SUFFIXES[0]}", "other.py"):
        (copy / "lib" / name).touch()
    for name in ("cart.py", "cart.pyw", "cart.pyx"):
        assert guard.doubt("Shared.", [copy], ["cart.js", name]) == f"Shared. {unproven('base')}"
    assert guard.doubt("Shared.", [copy], ["cart.js", "cart.pyi", "cart.py.txt"]) == "Shared."
    place = guard.start(tmp_path, copy, ["lib/cart.pyx"])
    for name, said in (("other", f"Shared. {unproven('base')}"), ("cart", "Shared.")):
        code = f"import importlib.util, sys; sys.path.append('lib'); assert importlib.util.find_spec({name!r})"
        subprocess.run([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": str(place)}, cwd=copy, check=True)
        assert guard.doubt("Shared.", [copy], ["lib/cart.pyx"]) == said, name


def test_a_python_starts_as_it_does_elsewhere(tmp_path):
    """The `sitecustomize` that it would run is run, and what measures coverage meets no file of nicodeen. An import from the environment is not
    even noted, as a project may need thousands."""
    target, copy = tmp_path / "shop", tmp_path / "run/copy"
    (target / "libs/cart").mkdir(parents=True)
    (target / "libs/cart/__init__.py").touch()
    copy.mkdir(parents=True)  # Without that folder, so the project's own is used.
    python, link = install_editable(target, "libs/cart")
    link.with_name("tool.py").touch()
    (tmp_path / "sitecustomize.py").write_text("name = 'theirs'\n")
    code = """import os, sitecustomize, sys
files = set()
sys.settrace(lambda frame, event, arg: files.add(frame.f_code.co_filename))
import cart, tool
sys.settrace(None)
print(sitecustomize.name, [name for name in files if "sitecustomize" in name])"""
    place = load_zagrosi_module().python_in_copy.start(target, copy)
    said = subprocess.run([target / python, "-c", code], env={**os.environ, "PYTHONPATH": f"{place}{os.pathsep}{tmp_path}"}, cwd=copy, capture_output=True, text=True, check=True)
    assert said.stdout == "theirs []\n" and (place / "used").read_bytes() == os.fsencode(Path("libs/cart/__init__.py")) + b"\0", said
    assert all(line.endswith("# pragma: no cover") for line in (place / "sitecustomize.py").read_text(encoding="utf-8").splitlines())


@pytest.mark.parametrize("replaced", ["[(builtins, 'open')]", "[(os, 'stat')]", "[(os, 'lstat')]", "[(os.path, 'join')]", "everywhere"],
                         ids=["open", "stat", "lstat", "join", "everywhere"])
def test_what_a_test_replaces_while_it_imports_a_changed_module_is_only_its_own(tmp_path, replaced):
    """As a mock of `open` is. For its `fs`, pyfakefs even goes through all modules, and replaces `os` and `open` wherever one has them."""
    target, copy = tmp_path / "shop", tmp_path / "run/copy"
    for folder in (target, copy):
        folder.mkdir(parents=True)
        (folder / "cart.py").touch()
    place = load_zagrosi_module().python_in_copy.start(target, copy, ["cart.py"])
    code = f"""import builtins, os, sys
from unittest.mock import MagicMock, patch
real, fake = [*map(id, (open, os, os.path, os.stat, os.path.realpath))], MagicMock()
spared = os, os.path, sys.modules[os.name], sys.modules["_io"]  # An import needs them itself.
everywhere = [(module, name) for module in [*sys.modules.values()] if module not in spared for name, value in [*vars(module).items()] if id(value) in real]
for module, name in {replaced}:
    patch.object(module, name, fake).start()
import cart
patch.stopall()
assert not fake.mock_calls, fake.mock_calls"""
    subprocess.run([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": str(place)}, cwd=copy, check=True)
    assert (place / "proof").exists() and not (place / "used").exists()


def test_a_file_that_many_programs_start_from_is_asked_about_once(tmp_path, monkeypatch):
    guard, asked = load_zagrosi_module().python_in_copy, []
    (tmp_path / "used").write_bytes(b"tool.py\0" * 300 + b"other.py\0")
    monkeypatch.setattr(guard.project_copy, "_installed", lambda target, path: asked.append(path.name) or True)
    guard.refuse_own_code(tmp_path, tmp_path, ())
    assert asked == ["tool.py", "other.py"]


COST = "import json\nprint(json.dumps(dict(workload='own', result=1, queries={})))\n"


@pytest.fixture
def cost(page, monkeypatch):
    """Compare a command that finds programs in `bin`, where `cost` makes 102 queries instead of the two that Git holds."""
    repo, _, _ = page
    write_program(repo / "bin", "cost", COST.format(2))
    (repo / ".gitignore").write_text("build\n")
    git_out(repo, "add", ".")
    git_out(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "cost")
    (repo / "bin/cost.py").write_text(COST.format(102))
    others = os.environ["PATH"]

    def run(*command, path="bin", pretty=()):
        monkeypatch.setenv("PATH", os.pathsep.join([str(repo / path), others]))
        monkeypatch.setenv("NODE_PATH", str(repo / path))
        monkeypatch.setenv("COST_OPTIONS", f"-v --from={repo / path}")
        said = run_raw(*pretty, "performance", "--target-dir", str(repo), "--base", "HEAD", "--max-queries", "200", "--", *command).stdout
        return said if pretty else json.loads(said)
    return repo, run


@pytest.mark.parametrize("command", [["cost"], *([sys.executable, "-c", f"import os, sys; sys.path.insert(0, os.environ[{name!r}].split('=')[-1]); import cost"]
                                                 for name in ("NODE_PATH", "COST_OPTIONS"))], ids=["PATH", "NODE_PATH", "options"])
def test_each_side_runs_its_own_code_behind_a_variable_that_leads_into_the_project(cost, command):
    report = cost[1](*command)
    assert report["success"] and report["counters"]["queries"] == {"before": 2, "after": 102, "limit": 200, "status": "passed"}, report


@pytest.mark.parametrize("text", ["python3 ~/shop/bin/cost.py", "node ~/shop/bench", "cd $HOME/shop && bin/cost", "cd ${{HOME}} && python3 shop/bin/cost.py", "%USERPROFILE%/shop/bin/cost.py",
                                  "cd {home} && python3 shop/bin/cost.py", 'cd "$HOME"/shop && bin/cost', "cd \"${{HOME}}\"/shop && bin/cost", "sh ~/'shop'/bin/cost",
                                  pytest.param("cd {home}/sh\\op && bin/cost", marks=pytest.mark.skipif(os.name == "nt", reason="There it parts folders"))])
def test_what_still_leads_into_the_project_is_refused(cost, monkeypatch, text):
    """Both sides would use the same file, which holds the change. Node adds the ending itself, as Windows does for a program."""
    repo, run = cost
    (repo / "bench.js").touch()
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(repo.parent))
    report = run("sh", "-c", text.format(home=repo.parent))
    assert "The command leads to " in report["error"] and "counters" not in report, report
    monkeypatch.setenv("BENCH", f"python3 {repo / 'bin/cost.py'}")
    assert "BENCH leads to " in run("cost")["error"]


@pytest.mark.parametrize("path, note", [("bin/cos", None), ("notes", None), ("build/data", "Git ignores build/data.json, so each copy used the project's own.")])
def test_a_path_that_stands_for_no_file_that_git_holds_is_not_refused(cost, monkeypatch, path, note):
    repo, run = cost
    for file in (repo / "notes.d/today.txt", repo / "build/data.json"):
        file.parent.mkdir()
        file.touch()
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(repo.parent))
    report = run(sys.executable, "-c", f"import os, sys; os.path.expanduser('~/shop/{path}'); sys.path.append('bin'); import cost")
    assert report["success"] and report["counters"]["queries"]["after"] == 102 and report.get("note") == note, report


@pytest.mark.skipif(os.name == "nt", reason="needs a POSIX shell")
@pytest.mark.parametrize("text", ["cd ~ && cd shop && {} -c \"exec(open('bin/cost.py').read())\"", "{} ~/s?op/bin/cost.py",
                                  "{} -c \"import os, sys; sys.path.insert(0, os.path.expanduser('~') + '/sh' 'op/bin'); import cost\""], ids=["folder", "file", "import"])
def test_a_python_that_a_path_leads_into_the_project_as_it_is_made_is_refused(cost, monkeypatch, text):
    """No word of the command names the project."""
    repo, run = cost
    monkeypatch.setenv("HOME", str(repo.parent))
    report = run("sh", "-c", text.format(sys.executable))
    assert f"Python used {repo}" in report["error"] and "counters" not in report, report


def test_copies_in_a_temporary_folder_of_the_project_are_not_taken_for_it(cost, monkeypatch):
    repo, run = cost
    (repo / "build").mkdir()
    for name in ("TMPDIR", "TMP", "TEMP"):
        monkeypatch.setenv(name, str(repo / "build"))
    report = run("cost")
    assert report["success"] and report["counters"]["queries"]["after"] == 102 and "note" not in report, report


def test_a_program_that_the_base_lacks_is_not_borrowed_from_the_project(cost):
    """Although no commit holds it yet, both sides would run the same one, with the changed code beside it."""
    repo, run = cost
    write_program(repo / "new", "fresh", COST.format(102))
    assert "missing" in run("fresh", path="new")["error"]
    assert "exit code 2" in run(sys.executable, str(repo / "new/fresh.py"))["error"]


def test_a_build_of_the_project_is_no_program_to_compare(cost):
    repo, run = cost
    write_program(repo / "build", "fresh", COST.format(102))
    for command in ("fresh", str(repo / "build" / ("fresh.cmd" if os.name == "nt" else "fresh"))):
        report = run(command, path="build")
        assert "Git ignores build/fresh" in report["error"] and "counters" not in report
    data = [sys.executable, "-c", "import runpy, sys; runpy.run_path(sys.argv[1])", str(repo / "build/fresh.py")]
    note = "Git ignores {}build/fresh.py, so each copy used the project's own."
    assert run(*data)["note"] == f"{note.format('')} {unproven('base', 'candidate')}"  # As bin/cost.py never ran.
    assert note.format("build, ") in run(*data, path="build", pretty=["--pretty"])  # PATH and NODE_PATH lead there too.


@BOUND_BY_PERMISSIONS
def test_what_git_ignores_is_told_also_in_a_closed_folder(cost, monkeypatch):
    """Such as the data of a local database, which belongs to another user."""
    repo, run = cost
    (repo / ".git/info/exclude").write_text(".venv\n")
    python, _ = install_editable(repo, "build/libs/kit", finder="kit")  # Not used, so it may be out of reach.
    monkeypatch.setenv("PGDATA", str(repo / "build/data"))
    monkeypatch.setenv("LAST", f"{repo}/bin/cost {'x' * 300}")  # Too long for a name.
    (repo / "build").mkdir()
    with unreadable(repo / "build"):
        report = run(python, "-c", "import json, os; print(json.dumps(dict(workload='own', result=os.environ['PGDATA'], queries=2)))")
        assert report["success"] and report["note"] == f"Git ignores build/data, so each copy used the project's own. {unproven('base', 'candidate')}", report
        assert "Permission denied" in run("build/tool")["output"]


def test_sqlite_workload_counts_queries_and_reaches_the_human_packet(tmp_path):
    from test_review_packet import body, finished, packet

    forge = load_zagrosi_module()
    repo = finished(forge, tmp_path)
    workload = """import json, sqlite3
with sqlite3.connect(':memory:') as db:
    db.execute('CREATE TABLE orders (id INT)')
    db.executemany('INSERT INTO orders VALUES (?)', [(n,) for n in range(100)])
    statements = []
    db.set_trace_callback(statements.append)
    count = db.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
    rows = db.execute('SELECT id FROM orders ORDER BY id').fetchall()
    if __import__('pathlib').Path('src/labels.py').exists():
        rows = [db.execute('SELECT id FROM orders WHERE id=?', row).fetchone() for row in rows]
    print(json.dumps(dict(workload='orders', result=[count, rows], queries=len(statements))))
"""
    run = run_raw("performance", "--target-dir", str(repo), "--base", "HEAD^",
                  "--max-queries", "2", "--", sys.executable, "-c", workload)
    assert run.returncode == 1 and json.loads(run.stdout)["status"] == "regression", run.stdout
    report = tmp_path / "page.json"
    report.write_text(run.stdout)
    code, result = packet(forge, repo, "--performance-report", str(report))
    assert code == 0, result
    assert "queries 2 → 102 (limit 2, regression)" in body(repo)


def test_the_highest_peak_of_memory_counts_though_it_varies(page):
    repo, script, measure = page
    script.write_text(script.read_text().replace("queries=2", "queries=2, memory_bytes=500 + peak").replace(
        "print(", "Path('peak').open('a').write('x')\npeak = Path('peak').stat().st_size\nprint("))
    assert "for memory_bytes" in measure("--max-memory-bytes", "900")["error"]  # The base did not measure it.
    git_out(repo, "-c", "commit.gpgsign=false", "commit", "-qam", "measure the peak")
    report = measure("--max-memory-bytes", "503")
    assert report["status"] == "passed" and report["counters"]["memory_bytes"] == {"before": 503, "after": 503, "limit": 503, "status": "passed"}
    assert measure("--max-memory-bytes", "502")["status"] == "regression"
