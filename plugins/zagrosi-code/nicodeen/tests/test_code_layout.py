"""The runtime stays easy to find one's way in: folders by purpose, modules that say what they are for, none too long."""
import ast
from functools import cache
import re

from forge_test_helpers import ROOT, limits_on_main

FORGE = ROOT / "scripts/forge"
# Lines a module may have.
LIMIT = 500
# Modules over the limit, at their size rounded up to the next STEP lines, so that a small edit changes nothing here. A
# split lowers a module's ceiling, and nothing raises one: new code goes into a module of its own.
STEP = 50
CEILINGS = {
    "attestation": 650,
    "brief": 650,
    "browser": 600,
    "build_measurements": 550,
    "compatibility": 800,
    "context": 600,
    "debugging": 750,
    "design_check": 650,
    "design_pictures": 600,
    "detached_state": 550,
    "differential": 550,
    "doc_check": 650,
    "example_rounds": 900,
    "finish_check": 550,
    "handoff_host": 750,
    "integrity": 900,
    "lost_files": 600,
    "mutable_inputs": 800,
    "projects": 650,
    "provenance": 600,
    "recovery": 550,
    "review_findings": 700,
    "review_map": 900,
    "review_packet": 800,
    "sealed": 900,
    "state_first": 800,
    "transaction_io": 850,
    "validation": 700,
    "why": 800,
}
# Modules that import each other, some of them only inside a function. One may leave its cycle, but none may join one:
# move what both need into a module that imports neither, or pass it in.
CYCLES = [
    "session storage",
    "lessons rule_sources",
    "event_intake outcomes",
    "team_inbox team_state",
    "actions artifacts attestation_records before_runs brief carried change_snapshot compatibility context "
    "context_links debugging differential example_rounds features gates group_evidence integrity journeys "
    "mutable_inputs own_change planning_contract projects proof_inputs provenance red_runs review_findings "
    "review_map scoring sealed state state_first team_plans team_workflow traceability validation verification "
    "verification_allowance wrong_versions",
]
# The loader in scripts/zagrosi_skills.py sets these on the package, so they name no module.
LOADER_NAMES = {"CLI_PATH", "MODULE_NAMES", "verify_sources", "exact_handoff_cli_shape", "selects_handoff"}
# Installed update jobs carry a copy of this folder, so it stays as it is.
UPDATER = "stable_update"


@cache
def trees():
    """The syntax tree of each file of the runtime, by its path below scripts/forge without `.py`."""
    return {path.relative_to(FORGE).with_suffix("").parts: ast.parse(path.read_text(encoding="utf-8"))
            for path in sorted(FORGE.rglob("*.py"))}


def modules():
    return {path: tree for path, tree in trees().items() if path[-1] != "__init__"}


def folders():
    return {path[:-1]: tree for path, tree in trees().items() if path[-1] == "__init__" and len(path) > 1}


def imports(path):
    """The line and the module of each relative import, also inside a function; None where it names no module."""
    for node in ast.walk(trees()[path]):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "runtime":  # The guard's own way to import.
            found = tuple(node.args[0].value.split("."))
            yield node.lineno, found if found in modules() else None
        elif isinstance(node, ast.ImportFrom) and node.level:
            package = path[:len(path) - node.level]
            source = package + tuple(node.module.split(".") if node.module else ())
            for alias in node.names:
                if source in modules():
                    yield node.lineno, source
                elif (*source, alias.name) in modules():
                    yield node.lineno, (*source, alias.name)
                elif source or alias.name not in LOADER_NAMES:
                    yield node.lineno, None


def cycles():
    """The groups of modules that reach each other through imports."""
    graph = {path: {found for _, found in imports(path) if found} for path in modules()}

    def reach(start):
        seen, queue = set(), [start]
        while queue:
            for found in graph[queue.pop()] - seen:
                seen.add(found)
                queue.append(found)
        return seen

    reached = {path: reach(path) for path in graph}
    return {frozenset(other[-1] for other in reached[path] if path in reached[other])
            for path in graph if path in reached[path]}


def test_every_module_says_what_it_is_for():
    """In one whole sentence on its first line, the line that a search shows."""
    problems = []
    for path, tree in trees().items():
        first = (ast.get_docstring(tree, clean=False) or "").split("\n")[0]
        if not first.endswith(".") or len(first.split()) < 6:
            problems.append(f"{'/'.join(path)}.py starts with {first!r}")
    assert problems == []


def test_only_the_command_line_stands_outside_a_folder():
    assert [path[0] for path in modules() if len(path) == 1] == ["cli"]


def test_every_folder_says_which_module_to_open_first():
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8").partition("### Modules\n")[2].partition("\n## ")[0]
    for folder, tree in folders().items():
        assert len(tree.body) == 1, f"{'/'.join(folder)}/__init__.py holds only its docstring: import from the module itself"
        assert f"`{folder[-1]}`" in guide, f"AGENTS.md says what {folder[-1]} is for"
        if folder != (UPDATER,):
            opened = re.search(r"\n\n.*?\bStart with `(\w+)`", ast.get_docstring(tree), re.S)
            assert opened and (*folder, opened[1]) in modules(), f"{folder[-1]}: name the module to open first"


def test_a_name_lands_on_one_file():
    names = [path[-1] for path in modules()]
    assert sorted(name for name in set(names) if names.count(name) > 1) == []


def test_every_import_names_a_module():
    """`from .. import guard` would bring in a folder's empty package, and `guard.guardrails` only once another module
    had loaded it."""
    assert [f"{'/'.join(path)}.py:{line}" for path in modules() for line, found in imports(path) if not found] == []


def test_a_search_finds_every_command():
    """AGENTS.md leads from a command to its code by a search for `add_parser("undo"`."""
    source = {path: path.read_text(encoding="utf-8") for path in FORGE.rglob("*.py")}
    names = re.findall(r'"name": "([\w-]+)"', source[FORGE / "core/command_catalog.py"])
    assert names and [name for name in names if not any(f'add_parser("{name}"' in text for text in source.values())] == []


def test_core_imports_from_no_other_folder():
    assert [f"{'/'.join(path)}.py:{line} imports {'.'.join(found)}" for path in modules() if path[0] == "core"
            for line, found in imports(path) if found and found[0] != "core"] == []


def test_no_module_joins_an_import_cycle():
    known = {frozenset(names.split()) for names in CYCLES}
    now = cycles()
    joined = {name: sorted(cycle) for cycle in now for name in cycle if not any(cycle <= names for names in known)}
    assert not joined, f"These modules import each other: {sorted({' '.join(names) for names in joined.values()})}"
    assert known == now, f"Fewer modules import each other now: list {sorted(' '.join(sorted(names)) for names in now)}"


def test_every_module_keeps_to_its_size():
    sizes = {path[-1]: (FORGE.joinpath(*path[:-1]) / f"{path[-1]}.py").read_text(encoding="utf-8").count("\n")
             for path in modules()}
    assert CEILINGS.keys() <= sizes.keys(), sorted(CEILINGS.keys() - sizes.keys())
    problems = []
    for name, lines in sizes.items():
        limit, needed = CEILINGS.get(name, LIMIT), max(LIMIT, -(-lines // STEP) * STEP)
        if lines > limit:
            advice = "move a part with a job of its own into a new module"
        elif limit > needed:
            advice = f"lower its ceiling to {needed:,}" if needed > LIMIT else "remove its ceiling"
        else:
            continue
        problems.append(f"{name}.py has {lines:,} lines and a limit of {limit:,}: {advice}.")
    assert not problems, "\n".join(problems)


def test_limits_only_go_down():
    """Compared with the commit this branch left main at, no ceiling rises, no module gains one and none joins a cycle."""
    before = limits_on_main("tests/test_code_layout.py")
    ceilings, limit = before["CEILINGS"], before["LIMIT"]
    raised = [f"{name}: {ceilings.get(name, limit):,} to {lines:,} lines" for name, lines in CEILINGS.items()
              if lines > ceilings.get(name, limit)]
    assert LIMIT <= limit and not raised, "A limit may only go down:\n" + "\n".join(raised)
    known = [set(names.split()) for names in before["CYCLES"]]
    assert [names for names in CYCLES if not any(set(names.split()) <= cycle for cycle in known)] == []
