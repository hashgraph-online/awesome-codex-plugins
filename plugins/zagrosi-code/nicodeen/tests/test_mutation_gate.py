"""Mutation gate: built-in mutants on changed lines, controls, tool reports and the final gate."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path

import pytest

import test_sealed_tests as sealed_tests
from forge_test_helpers import ROOT, installing
from test_sealed_tests import final_gates, fix_source, git, invoke, reveal, seal

forge = sealed_tests.forge
project = sealed_tests.project

PRICING = (
    "def discount(total, member):\n"
    "    if member and total >= 100:\n"
    "        return total - 10\n"
    "    return total\n"
)
STRONG = (
    "import unittest\n"
    "from src.labels import normalize\n"
    "from src.pricing import discount\n\n\n"
    "class Pricing(unittest.TestCase):\n"
    "    def test_discount(self):\n"
    "        self.assertEqual(discount(100, True), 90)\n"
    "        self.assertEqual(discount(99, True), 99)\n"
    "        self.assertEqual(discount(100, False), 100)\n"
    "        self.assertEqual(discount(150, True), 140)\n"
    "        self.assertEqual(normalize(' a '), 'a')\n"
)
WEAK = (
    "import unittest\n"
    "from src.pricing import discount\n\n\n"
    "class Pricing(unittest.TestCase):\n"
    "    def test_runs(self):\n"
    "        discount(100, True)\n"
)
LABELS = (
    "import unittest\n"
    "from src.labels import normalize\n\n\n"
    "class Labels(unittest.TestCase):\n"
    "    def test_strip(self):\n"
    "        self.assertEqual(normalize(' a '), 'a')\n"
)
SMOKE = "import unittest\n\n\nclass Smoke(unittest.TestCase):\n    def test_runs(self):\n        pass\n"
# retry-queue's src/dispatch.py as a real run fixed it: lines 18, 20-24 and 29 changed.
DISPATCH = (
    '"""Ordered webhook delivery with a caller-owned completion journal."""\n'
    "from copy import deepcopy\n"
    "from events import validate\n\n\n"
    "def dispatch_batch(events, send, completed, audit):\n"
    '    """Return delivered/duplicate counts; preserve successful progress on failure.\n\n'
    "    send(tenant, topic, payload) may raise. The caller retries the original batch\n"
    "    using the same completed set and audit list. `completed` holds a\n"
    "    (tenant, id) tuple for each event whose send returned; an event is journaled\n"
    "    only after delivery, so a failed event is sent again on retry. This\n"
    "    synchronous API does not promise exactly-once delivery after process crashes\n"
    "    or concurrent calls.\n"
    '    """\n'
    "    # Copy while validating: delivery uses exactly the validated events, and a\n"
    "    # one-shot iterable is read only up to its first invalid event, as before.\n"
    "    batch = []\n"
    "    for event in events:\n"
    "        validate((event,))\n"
    "        batch.append(event)\n"
    "    delivered = duplicates = 0\n"
    "    for event in batch:\n"
    '        key = (event["tenant"], event["id"])\n'
    "        if key in completed:\n"
    "            duplicates += 1\n"
    "            continue\n"
    '        send(event["tenant"], event["topic"], deepcopy(event["payload"]))\n'
    "        completed.add(key)\n"
    '        audit.append({"tenant": event["tenant"], "id": event["id"], "topic": event["topic"]})\n'
    "        delivered += 1\n"
    '    return {"delivered": delivered, "duplicates": duplicates}\n'
)
REPORT = 'def size(path):\n    with open(path, encoding="utf-8") as handle:\n        data = handle.read()\n    return len(data)\n'
REPORT_TEST = (
    "import os\nimport tempfile\nimport unittest\n"
    "from src.labels import normalize\n"
    "from src.report import size\n\n\n"
    "class Report(unittest.TestCase):\n"
    "    def test_size(self):\n"
    "        with tempfile.TemporaryDirectory() as folder:\n"
    "            path = os.path.join(folder, 'data.txt')\n"
    "            with open(path, 'w') as handle:\n"
    "                handle.write(' abc ')\n"
    "            self.assertEqual(size(path), 3)\n"
    "        self.assertEqual(normalize(' a '), 'a')\n"
)
SUITE = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
RECEIPT = "implementation/verification/mutation.json"
TOOL = (
    "import json, os, pathlib, sys\n"
    "report, source, seen = sys.argv[1:4]\n"
    "pathlib.Path(report).parent.mkdir(parents=True, exist_ok=True)\n"
    "pathlib.Path(report).write_text(pathlib.Path(source).read_text())\n"
    "pathlib.Path(seen).write_text(json.dumps({'argv': sys.argv[4:], 'cwd': os.getcwd(),\n"
    "    'files': os.environ.get('NICODEEN_CHANGED_FILES'), 'ranges': os.environ.get('NICODEEN_CHANGED_RANGES'),\n"
    "    'forge_era': [os.environ.get('FORGE_CHANGED_FILES'), os.environ.get('FORGE_CHANGED_RANGES')],\n"
    "    'secret': os.environ.get('FORGE_TEST_TOKEN'), 'pythonpath': os.environ.get('PYTHONPATH'),\n"
    "    'pricing': pathlib.Path('src/pricing.py').read_text()}))\n"
)
# (path, line, status) per format: four killed, one survived and one error on changed lines, one survivor on an unchanged line.
ROWS = [("src/pricing.py", 2, "killed"), ("src/pricing.py", 2, "killed"), ("src/pricing.py", 3, "killed"),
        ("src/labels.py", 2, "killed"), ("src/pricing.py", 4, "survived"), ("src/pricing.py", 3, "error"),
        ("src/labels.py", 1, "survived")]
STATUS_NAMES = {
    "stryker": {"killed": "Killed", "survived": "Survived", "error": "CompileError"},
    "pit": {"killed": "KILLED", "survived": "SURVIVED", "error": "NON_VIABLE"},
    "cosmic-ray": {"killed": "killed", "survived": "survived", "error": "incompetent"},
}


def gate(forge, capsys, p, *extra, suite=SUITE):
    return invoke(forge, capsys, "mutation-gate", "--planning-dir", p.planning, "--target-dir", p.target, *extra, "--", *suite)


def build(forge, capsys, p, suite, *, pricing=PRICING):
    assert seal(forge, capsys, p)[0] == 0
    fix_source(p)
    if pricing:
        (p.target / "src/pricing.py").write_text(pricing)
    (p.target / "tests").mkdir(exist_ok=True)
    (p.target / "tests/test_unit.py").write_text(suite)
    status, revealed = reveal(forge, capsys, p)
    assert status == 0, revealed


def receipt(p):
    return json.loads((p.planning / RECEIPT).read_text())


def mutation_gate_error(forge, capsys, p, saved):
    (p.planning / RECEIPT).write_text(json.dumps(saved))
    return final_gates(forge, capsys, p)["mutation-score"]["payload"].get("error_code")


def report(kind):
    names = STATUS_NAMES[kind]
    if kind == "stryker":
        files: dict = {}
        for index, (path, line, status) in enumerate(ROWS):
            files.setdefault(path, {"language": "python", "source": "", "mutants": []})["mutants"].append(
                {"id": str(index), "mutatorName": "EqualityOperator", "replacement": "X", "status": names[status],
                 "killedBy": ["t1"] if status == "killed" else [],
                 "location": {"start": {"line": line, "column": 5}, "end": {"line": line, "column": 6}}})
        return "reports/mutation.json", json.dumps({"schemaVersion": "1", "thresholds": {"high": 80, "low": 60}, "files": files})
    if kind == "pit":
        rows = "".join(
            f"<mutation detected='{status == 'killed'}' status='{names[status]}'><sourceFile>{path.split('/')[1]}</sourceFile>"
            f"<mutatedClass>src.Pricing</mutatedClass><lineNumber>{line}</lineNumber>"
            f"<mutator>org.pitest.mutationtest.engine.gregor.mutators.MathMutator</mutator>"
            f"<killingTest>{'t1' if status == 'killed' else ''}</killingTest></mutation>" for path, line, status in ROWS)
        return "reports/mutations.xml", f"<?xml version='1.0'?><mutations>{rows}</mutations>"
    lines = [json.dumps([{"job_id": str(index), "mutations": [{"module_path": path, "operator_name": "core/NumberReplacer",
                                                               "occurrence": 0, "start_pos": [line, 4], "end_pos": [line, 5]}]},
                         {"worker_outcome": "normal", "output": "", "test_outcome": names[status], "diff": ""}])
             for index, (path, line, status) in enumerate(ROWS)]
    return "reports/cosmic-ray.jsonl", "\n".join(lines) + "\n"


def built(forge, text, lines):
    """Listed mutants with the file, lines and compile result `build` gives each."""
    return [{**item, **dict(zip(("source", "mutated", "compiles"), forge.mutants.build(text, item)))}
            for item in forge.mutants.mutants(text, lines)]


WRONG = "implementation/verification/wrong-versions"


def wrong_version(path, line, before, after):
    return f"--- a/{path}\n+++ b/{path}\n@@ -{line} +{line} @@\n-{before}\n+{after}\n"


def write_wrong_versions(p, versions):
    folder = p.planning / WRONG
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in versions.items():
        (folder / name).write_text(text, newline="")  # The exact bytes, line endings included, on every system.
    return folder


LABEL_LINE = "    return value.strip()"
LABEL_VERSIONS = {  # One built-in mutant sits on line 2; these seven hand-written ones do too.
    "a-unstripped.diff": wrong_version("src/labels.py", 2, LABEL_LINE, "    return value"),
    "b-left.diff": wrong_version("src/labels.py", 2, LABEL_LINE, "    return value.lstrip()"),
    "c-right.diff": wrong_version("src/labels.py", 2, LABEL_LINE, "    return value.rstrip()"),
    "d-suffix.diff": wrong_version("src/labels.py", 2, LABEL_LINE, '    return value.strip() + "x"'),
    "e-upper.diff": wrong_version("src/labels.py", 2, LABEL_LINE, "    return value.upper().strip()"),
    "f-spaces.diff": wrong_version("src/labels.py", 2, LABEL_LINE, '    return value.strip(" ")'),
    "g-broken.diff": wrong_version("src/labels.py", 2, LABEL_LINE, "    return value.strip("),
}


def symlinks_work(folder):
    try:
        (folder / "probe-link").symlink_to(folder, target_is_directory=True)
    except OSError:
        return False
    (folder / "probe-link").unlink()
    return True


def test_mutants_change_only_the_given_lines(forge):
    found = built(forge, PRICING + "label = f\"{1 < 2}\"\nname = 'é'; flag = a < b; n = 5\n", {2, 3, 5, 6})
    assert {(item["line"], item["operator"], item["mutated"].strip()) for item in found} == {
        (2, "condition", "if not (member and total >= 100):"), (2, "boolean", "if member or total >= 100:"),
        (2, "compare", "if member and total > 100:"), (2, "constant", "if member and total >= 101:"),
        (3, "return", "return None"), (3, "arithmetic", "return total + 10"), (3, "constant", "return total - 11"),
        (6, "compare", "name = 'é'; flag = a <= b; n = 5"), (6, "constant", "name = 'é'; flag = a < b; n = 6"),
        (5, "statement", "pass"), (6, "statement", "pass; flag = a < b; n = 5"),
        (6, "statement", "name = 'é'; pass; n = 5"), (6, "statement", "name = 'é'; flag = a < b; pass"),
    }
    assert all(item["original"] == PRICING.splitlines()[item["line"] - 1] for item in found if item["line"] < 5)
    assert all(item["compiles"] and compile(item["source"], "<mutant>", "exec") for item in found)
    assert built(forge, "ready = not done and count == 0\n", {1})[0]["mutated"] == "ready = done and count == 0"
    with pytest.raises(SyntaxError):
        forge.mutants.mutants("def broken(:\n", {1})


def test_mutants_skip_annotations_guards_and_f_strings_and_count_lines_like_python(forge):
    text = ("def check(x: Literal[1] = 1) -> Literal[True]:\n    return f\"{x + 1}\"\n\f\n"
            "if __name__ == '__main__':\r\n    check(2)\n")
    found = built(forge, text, set(range(1, 6)))
    assert [(item["line"], item["operator"], item["mutated"].strip()) for item in found] == [
        (1, "constant", "def check(x: Literal[1] = 2) -> Literal[True]:"), (2, "return", "return None"),
        (5, "constant", "check(3)"), (5, "call", "pass")]


def test_mutants_are_listed_before_they_are_built(forge, monkeypatch):
    monkeypatch.setattr(forge.mutants, "_edits", lambda source, tree: iter([(8, 9, "===", "compare"), (10, 11, "2", "constant")]))
    listed = forge.mutants.mutants("return_ = 1\n", {1})
    assert all("source" not in item and "mutated" not in item for item in listed)
    assert [(item["mutated"], item["compiles"]) for item in built(forge, "return_ = 1\n", {1})] == [
        ("return_ === 1", False), ("return_ = 2", True), ("pass", True)]


def test_statement_operators_mutate_run_two_fix_lines(forge):
    found = built(forge, DISPATCH, {18, 20, 21, 22, 23, 24, 29})
    assert [(item["line"], item["end_line"], item["operator"], item["description"]) for item in found] == [
        (22, 22, "constant", "0 -> 1"),  # Statement mutants follow the existing operators' ones.
        (18, 18, "statement", "batch = [] -> pass"),
        (20, 20, "call", "validate((event,)) -> pass"),
        (21, 21, "call", "batch.append(event) -> pass"),
        (22, 22, "statement", "delivered = duplicates = 0 -> pass"),
        (23, 23, "loop", "batch -> ()"),
        (24, 24, "statement", 'key = (event["tenant"], event["id"]) -> pass'),
        (28, 29, "swap", 'send(event["tenant"], event["topic"], de <-> completed.add(key)'),
        (29, 29, "call", "completed.add(key) -> pass"),
    ]
    assert all(item["compiles"] for item in found)
    swap = next(item for item in found if item["operator"] == "swap")  # The journal-before-send bug.
    assert swap["original"].split("\n") == DISPATCH.splitlines()[27:29]
    assert swap["mutated"].split("\n") == DISPATCH.splitlines()[28:29] + DISPATCH.splitlines()[27:28]


def test_statement_operators_skip_logging_flow_and_nonlocal_bindings(forge):
    text = ("import os\n"
            "def run(ready, items, logger):\n"
            '    """Run the items."""\n'
            '    logger.info("x")\n'
            "    assert ready\n"
            "    seen = 0\n"  # Deleting the binding bump's nonlocal needs would not compile.
            "    def bump():\n"
            "        nonlocal seen\n"
            "        seen += 1\n"
            "    for item in items:\n"
            "        if item:\n"
            "            continue\n"
            "        bump()\n"
            "    return seen\n")
    found = built(forge, text, set(range(1, 15)))
    statements = forge.mutants.STATEMENT_OPERATORS
    assert [(item["line"], item["operator"]) for item in found if item["operator"] in statements] == [
        (9, "statement"), (10, "loop"), (13, "call")]
    text = ("class Box:\n"
            "    size: int\n"
            "    def __init__(self, store):\n"
            "        self.items = store.load()\n"  # The object under construction is local: no swap.
            "        self.ready = 1\n"
            "    async def drain(self, queue):\n"
            "        await queue.join()\n"
            "        await self.done\n"
            "        del self.items[0]\n"
            "        raise StopAsyncIteration\n")
    found = built(forge, text, set(range(1, 11)))
    assert [(item["line"], item["end_line"], item["operator"]) for item in found if item["operator"] in statements] == [
        (4, 4, "statement"), (5, 5, "statement"), (7, 7, "call"), (8, 8, "statement"), (8, 9, "swap"),
        (9, 9, "statement"), (10, 10, "statement")]
    assert all(item["compiles"] for item in found)


def test_statement_operators_spare_logger_calls_lambda_bodies_and_dependent_pairs(forge):
    statements = forge.mutants.STATEMENT_OPERATORS

    def listed(text):
        found = built(forge, text, set(range(1, text.count("\n") + 1)))
        assert all(item["compiles"] for item in found)
        return [(item["line"], item["end_line"], item["operator"]) for item in found if item["operator"] in statements]

    assert listed("import logging\n"
                  "def run(audit_log, catalog, dialog):\n"
                  '    logging.getLogger(__name__).info("start")\n'
                  '    structlog.get_logger().warning("start")\n'
                  '    audit_log.error("failed")\n'
                  '    catalog.info("x")\n'  # Only names that end in log, logger or logging are loggers.
                  '    dialog.warning("y")\n') == [(6, 6, "call"), (7, 7, "call")]
    assert listed("def register(handlers, seen, send):\n"
                  "    handlers.append(lambda: send(1))\n"  # The lambda's call runs later, so nothing here fails.
                  "    seen.add(2)\n"
                  "    handlers.append(lambda value=send(3): value)\n"  # A default runs now.
                  "    seen.add(4)\n") == [
        (2, 2, "call"), (3, 3, "call"), (3, 4, "swap"), (4, 4, "call"), (4, 5, "swap"), (5, 5, "call")]
    assert listed("def drain(queue, sent, send, q, g, x):\n"
                  "    item = queue.pop()\n"  # The append reads what the pop binds.
                  "    sent.append(item)\n"
                  "    q.append(g(x))\n"  # Swapping equal statements changes nothing.
                  "    q.append(g(x))\n") == [
        (2, 2, "statement"), (3, 3, "call"), (3, 4, "swap"), (4, 4, "call"), (5, 5, "call")]
    assert listed("def outer(items, f):\n"
                  "    f((seen := 0))\n"  # inner declares both walrus bindings nonlocal: removing one would not compile.
                  "    for item in (rest := items):\n"
                  "        pass\n"
                  "    def inner():\n"
                  "        nonlocal seen, rest\n"
                  "        seen += 1\n"
                  "        rest = None\n"
                  "    return inner\n") == [(7, 7, "statement"), (8, 8, "statement")]


def test_statement_mutants_fill_only_the_slots_left_across_tiers(forge, tmp_path, monkeypatch):
    def select(existing, statements):
        (tmp_path / "many.py").write_text("".join(f"assert {index}\n" for index in range(existing)) + "f()\n" * statements)
        changed = {"many.py": set(range(1, existing + statements + 1))}
        first, second, _, _ = forge.mutation_builtin._candidates(tmp_path, changed)
        return first, second, forge.mutation_builtin.select_mutants(tmp_path, changed)

    first, second, selection = select(120, 30)
    assert [item["operator"] for _, item in first] == ["constant"] * 120 and len(second) == 30
    assert selection.chosen == [first[index * 120 // 100] for index in range(100)]  # The existing operators' sample.
    assert selection.available == 150 and selection.paths == []
    first, second, selection = select(60, 70)
    assert selection.chosen == first + [second[index * 70 // 40] for index in range(40)]
    assert selection.available == 130  # Every candidate counts once, chosen or not.
    (tmp_path / "many.py").write_text("assert 1\nassert 2\nassert 3\nassert 4\npass\n")
    changed = {"many.py": {1, 2, 3, 4, 5}}
    with monkeypatch.context() as patched:
        patched.setattr(forge.mutation_builtin, "MAX_MUTANTS", 3)
        selection = forge.mutation_builtin.select_mutants(tmp_path, changed)  # The cap leaves line 4's mutant out.
    assert [item["line"] for _, item in selection.chosen] == [1, 2, 3]
    assert selection.paths == [] and selection.lines == {"many.py": [[1, 3], [5, 5]]}
    selection = forge.mutation_builtin.select_mutants(tmp_path, changed)
    assert selection.paths == ["many.py"] and selection.lines == {"many.py": [[1, 5]]}
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.py").write_text("y = 2\n")
    first, second, unmutated, parsed = forge.mutation_builtin._candidates(tmp_path, {"a.py": {1}, "b.py": {1}})
    assert [(name, item["operator"]) for name, item in first + second] == [
        ("a.py", "constant"), ("b.py", "constant"), ("a.py", "statement"), ("b.py", "statement")]
    assert unmutated == [] and parsed == [("a.py", 1), ("b.py", 1)]


def test_nothing_to_mutate_lines_are_listed_bound_and_credited(forge, capsys, project):
    (project.target / "src/report.py").write_text(REPORT)
    git(project.target, "add", "-A")
    git(project.target, "commit", "-qm", "report")
    build(forge, capsys, project, REPORT_TEST, pricing=None)
    (project.target / "src/report.py").write_text(  # Line 2 changes and has nothing to mutate; line 4 has one mutant.
        REPORT.replace(', encoding="utf-8"', "").replace("len(data)", "len(data.strip())"))
    status, result = gate(forge, capsys, project)
    assert status == 0 and result["outcome"] == "unscored" and result["counts"] == {"killed": 2}, result
    saved = receipt(project)
    assert saved["lines"] == {"src/labels.py": [[2, 2]], "src/report.py": [[2, 2], [4, 4]]}
    assert saved["paths"] == []

    def report_ranges(mutations, source="integration"):
        texts = {path: (project.target / path).read_text().splitlines() for path in ("src/report.py",)}
        files = [{"path": "src/report.py", "kind": "modified", "old_path": None, "added": [2, 4], "removed": 2,
                  "binary": False}]
        coverage = {"src/report.py": {"executed": {1, 2, 3, 4}, "missing": set(), "contexts": {}}}
        mapped = forge.review_map.build("a" * 40, files, texts.get, coverage, mutations, coverage_source=source,
                                        current_digest=saved["snapshot"]["source_digest"])
        return [(item["start"], item["end"], item["status"], item["reason"]) for item in mapped["files"][0]["ranges"]]

    loaded = forge.proof_inputs.load_mutations(project.planning / RECEIPT)
    assert loaded["lines"] == {"src/labels.py": [(2, 2)], "src/report.py": [(2, 2), (4, 4)]}  # Ranges stay ranges.
    assert report_ranges(loaded) == [(2, 2, "proven", "executed; nothing to mutate"), (4, 4, "proven", "1 mutant detected")]
    assert report_ranges({**loaded, "lines": None}) == [  # Results without `lines` read as before.
        (2, 2, "weak", "executed; no mutant at these lines"), (4, 4, "proven", "1 mutant detected")]
    assert report_ranges({**loaded, "snapshot_digest": "0" * 64}) == [
        (2, 2, "weak", "executed; no mutant at these lines"),
        (4, 4, "weak", "executed; mutants here are stale, errored or skipped")]
    assert report_ranges({**loaded, "lines": {"src/report.py": [(4, 4)]}})[0] == (  # A sampled-out line.
        2, 2, "weak", "executed; no mutant at these lines")
    assert report_ranges(loaded, "supplied")[0] == (
        2, 2, "weak", "executed per a supplied report, which earns no nothing-to-mutate credit")
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]
    widened = {**saved, "lines": {**saved["lines"], "src/report.py": [[2, 4]]}}
    assert mutation_gate_error(forge, capsys, project, widened) == "mutation-record-invalid"
    assert mutation_gate_error(forge, capsys, project, {k: v for k, v in saved.items() if k != "lines"}) == (
        "mutation-record-invalid")
    paths = {**saved, "paths": ["src/report.py"]}  # Whole-file credit regenerates too.
    assert mutation_gate_error(forge, capsys, project, paths) == "mutation-record-invalid"


def test_statement_mutants_prove_only_their_first_line(forge):
    text = ["def send(client, a, b):", "    client.post(", "        a,", "        b + 1,", "    )"]
    files = [{"path": "src/send.py", "kind": "modified", "old_path": None, "added": [2, 3, 4, 5], "removed": 0,
              "binary": False}]
    coverage = {"src/send.py": {"executed": {1, 2, 3, 4, 5}, "missing": set(), "contexts": {}}}
    call = {"id": "M001", "path": "src/send.py", "line": 2, "end_line": 5, "operator": "call", "original": "\n".join(text[1:]),
            "mutated": "    pass", "description": "client.post( a, b + 1, ) -> pass", "outcome": "detected", "suite": None,
            "killed_by": ["t1"]}

    def ranges(tool, lines):
        mutations = {"tool": tool, "paths": set(), "lines": lines, "snapshot_digest": "d" * 64, "mutants": [call]}
        mapped = forge.review_map.build("a" * 40, files, {"src/send.py": text}.get, coverage, mutations,
                                        coverage_source="integration", current_digest="d" * 64)
        assert mapped["mutation"]["detected"] == 1
        return [(item["start"], item["end"], item["status"], item["reason"]) for item in mapped["files"][0]["ranges"]]

    # Dropping the call proves the call runs and matters, not what `b + 1` computes.
    assert ranges("forge-builtin", {}) == [
        (2, 2, "proven", "1 mutant detected"), (3, 5, "weak", "executed; no mutant at these lines")]
    # Where every candidate ran, the later lines had nothing else to mutate.
    assert ranges("forge-builtin", {"src/send.py": [(2, 5)]}) == [(2, 5, "proven", "1 mutant detected")]
    assert ranges("stryker", None) == [(2, 5, "proven", "1 mutant detected")]  # A tool's mutant proves every line.


@pytest.mark.parametrize("lines", [
    ["src/report.py"], {"src/report.py": [2, 2]}, {"src/report.py": [[2]]}, {"src/report.py": [[3, 2]]},
    {"src/report.py": [[0, 1]]}, {"src/report.py": [[1, "2"]]}, {"../report.py": [[1, 1]]}, {"/src/r.py": [[1, 1]]},
    {"src\\report.py": [[1, 1]]}, {"src/report.py": [[True, 2]]}, {"src/report.py": [[1, 3], [3, 4]]},
    {"src/report.py": [[4, 4], [1, 2]]},
])
def test_nothing_to_mutate_ranges_must_be_well_formed(forge, tmp_path, lines):
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "mutants": [], "lines": lines}))
    with pytest.raises(ValueError, match="lines must map target-relative paths"):
        forge.proof_inputs.load_mutations(path)


def test_a_suite_named_by_its_full_path_runs_in_the_copy(forge, capsys, project):
    (project.target / "check.py").write_text("import pathlib, sys, unittest\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\n"
                                             "unittest.main(None, argv=['check', 'discover', '-s', 'tests'])\n")
    git(project.target, "add", "-A")
    git(project.target, "commit", "-qm", "check")
    build(forge, capsys, project, STRONG)
    status, result = gate(forge, capsys, project, suite=[sys.executable, str(project.target / "check.py")])
    assert status == 0 and result["outcome"] == "passed", result


def test_strong_tests_pass_and_the_record_follows_review_map_v1(forge, capsys, project):
    build(forge, capsys, project, STRONG)
    status, result = gate(forge, capsys, project)
    assert status == 0 and result["outcome"] == "passed" and result["score"] == 1.0, result
    saved = receipt(project)
    assert saved["kind"] == "forge-mutation-results" and saved["tool"] == "forge-builtin" and saved["command"] == SUITE
    assert saved["counts"] == {"killed": 9} and saved["threshold"] == 0.6
    assert saved["paths"] == ["src/pricing.py"] and saved["unmutated"] == []
    assert saved["controls"]["negative"] == "passed" and saved["controls"]["positive"] == "failed"
    assert {(item["path"], item["line"]) for item in saved["mutants"]} == {
        ("src/labels.py", 2), ("src/pricing.py", 2), ("src/pricing.py", 3), ("src/pricing.py", 4)}
    first = saved["mutants"][0]
    assert set(first) == {"id", "path", "line", "end_line", "operator", "description", "original", "mutated",
                          "status", "suite", "killed_by"} and first["id"] == "M001" and first["suite"] is None
    loaded = forge.proof_inputs.load_mutations(project.planning / RECEIPT)  # the review map reads this record
    assert [item["id"] for item in loaded["mutants"]] == [item["id"] for item in saved["mutants"]]
    assert loaded["paths"] == {"src/pricing.py"} and loaded["snapshot_digest"] == saved["snapshot"]["source_digest"]
    assert (project.target / "src/pricing.py").read_text() == PRICING
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]


def test_assertion_free_tests_fail_the_threshold(forge, capsys, project):
    build(forge, capsys, project, WEAK)
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-score-low" and result["score"] == 0.0, result
    assert {"path": "src/pricing.py", "line": 2, "description": "and -> or"} in result["survivors"]
    gates = final_gates(forge, capsys, project)
    assert gates["mutation-score"]["payload"]["error_code"] == "mutation-score-low"
    inline = final_gates(forge, capsys, project, full_output=False)["mutation-score"]["payload"]
    assert inline["survivors"] == result["survivors"] and inline["threshold"] == 0.6, inline
    saved = receipt(project)
    kept = [item for item in saved["mutants"] if item["status"] != "survived"]
    forged = {**saved, "mutants": kept, **forge.mutation_score.score_mutants(kept, saved["threshold"], saved["unmutated"])}
    assert forged["outcome"] == "unscored"
    assert mutation_gate_error(forge, capsys, project, forged) == "mutation-record-invalid"


@pytest.mark.parametrize(("suite", "code"), [
    (STRONG.replace("discount(100, True), 90", "discount(100, True), 91"), "mutation-baseline-failed"),
    (STRONG + "\n    def test_bytes(self):\n        import hashlib, pathlib\n"
     "        self.assertEqual(hashlib.sha256(pathlib.Path('src/pricing.py').read_bytes()).hexdigest(), DIGEST)\n",
     "mutation-suite-nonspecific"),
    ("import sys\nsys.path.insert(0, REAL)\n" + STRONG, "mutation-sandbox-not-loaded"),
    (STRONG + "\n    def test_once(self):\n        import os\n        self.assertFalse(os.path.exists('ran'))\n"
     "        open('ran', 'w').close()\n", "mutation-suite-unstable"),
])
def test_failing_baseline_and_controls_are_refused(forge, capsys, project, suite, code):
    import hashlib

    digest = hashlib.sha256(PRICING.replace("\n", os.linesep).encode()).hexdigest()  # write_text writes os.linesep.
    build(forge, capsys, project, suite.replace("DIGEST", repr(digest)).replace("REAL", repr(str(project.target))))
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == code, result
    assert not (project.planning / RECEIPT).exists()


def test_tests_that_install_the_copy_are_refused(forge, capsys, project, tmp_path, monkeypatch):
    build(forge, capsys, project, STRONG)
    status, result = gate(forge, capsys, project, suite=installing(tmp_path / "env", monkeypatch))
    assert status == 1 and f"installed a copy, which is gone now, into {tmp_path / 'env'}" in result["error"], result


def test_few_mutants_record_an_unscored_pass_and_estimate_writes_nothing(forge, capsys, project):
    build(forge, capsys, project, LABELS, pricing=None)
    status, estimate = gate(forge, capsys, project, "--estimate")
    assert status == 0 and estimate["estimate"] and estimate["mutants"] == 1 and estimate["projected_seconds"] >= 0
    assert estimate["changed_files"] == ["src/labels.py"] and not (project.planning / RECEIPT).exists()
    status, result = gate(forge, capsys, project)
    assert status == 0 and result["outcome"] == "unscored" and result["counts"] == {"killed": 1}, result


@pytest.mark.parametrize("kind", ["stryker", "pit", "cosmic-ray"])
def test_tool_reports_score_only_changed_lines(forge, capsys, project, tmp_path, monkeypatch, kind):
    build(forge, capsys, project, STRONG)
    name, content = report(kind)
    (tmp_path / "tool.py").write_text(TOOL)
    (tmp_path / "report.src").write_text(content)
    monkeypatch.setenv("FORGE_TEST_TOKEN", "do-not-pass")
    status, result = gate(forge, capsys, project, "--report", name, suite=[
        sys.executable, str(tmp_path / "tool.py"), name, str(tmp_path / "report.src"), str(tmp_path / "seen.json"),
        "{changed_files}", "--mutate={changed_ranges}"])
    assert status == 0 and result["tool"] == kind and result["outcome"] == "passed", result
    assert result["counts"] == {"error": 1, "killed": 4, "survived": 1} and result["score"] == 0.8
    seen = json.loads((tmp_path / "seen.json").read_text())
    assert seen["argv"] == ["src/labels.py", "src/pricing.py", "--mutate=src/labels.py:2-2,src/pricing.py:1-4"]
    assert seen["files"] == "src/labels.py\nsrc/pricing.py" and seen["secret"] is None
    assert seen["forge_era"] == [seen["files"], seen["ranges"]]  # Forge-era tool configurations keep working.
    assert seen["cwd"] != str(project.target) and seen["pythonpath"].startswith(seen["cwd"])
    assert seen["pricing"] == PRICING + "# nicodeen mutation control\n"
    assert not (project.target / name).exists()
    saved = receipt(project)
    assert saved["controls"] == {"negative": "appended", "marked": ["src/labels.py", "src/pricing.py"]}
    killed = next(item for item in saved["mutants"] if item["status"] == "killed")
    assert killed["original"] and killed["suite"] is None
    assert killed["killed_by"] == ([] if kind == "cosmic-ray" else ["t1"])
    assert len(forge.proof_inputs.load_mutations(project.planning / RECEIPT)["mutants"]) == len(saved["mutants"])
    assert mutation_gate_error(forge, capsys, project, saved) is None
    moved = {**saved["mutants"][0], "path": "src/labels.py", "line": 1, "end_line": 1}
    assert mutation_gate_error(forge, capsys, project, {**saved, "mutants": [moved, *saved["mutants"][1:]]}) == (
        "mutation-record-invalid")
    for claim in ({"paths": ["src/labels.py"]}, {"lines": {"src/labels.py": [[2, 2]]}}):  # A tool claims no bare line.
        assert mutation_gate_error(forge, capsys, project, {**saved, **claim}) == "mutation-record-invalid"


def test_a_report_the_command_did_not_write_is_refused(forge, capsys, project):
    build(forge, capsys, project, STRONG)
    (project.target / "reports").mkdir()
    (project.target / "reports/mutation.json").write_text(report("stryker")[1])
    status, result = gate(forge, capsys, project, "--report", "reports/mutation.json", suite=[sys.executable, "-c", "pass"])
    assert status == 1 and result["error_code"] == "mutation-report-missing", result


def test_a_tool_run_stopped_at_the_timeout_is_refused(forge, capsys, project, tmp_path):
    build(forge, capsys, project, STRONG)
    name, content = report("stryker")
    (tmp_path / "tool.py").write_text(TOOL + "import time\ntime.sleep(60)\n")  # A passing report, then no exit.
    (tmp_path / "report.src").write_text(content)
    status, result = gate(forge, capsys, project, "--report", name, "--timeout", "5", suite=[
        sys.executable, str(tmp_path / "tool.py"), name, str(tmp_path / "report.src"), str(tmp_path / "seen.json")])
    assert status == 1 and result["error_code"] == "mutation-tool-timeout", result
    assert not (project.planning / RECEIPT).exists()


def test_report_paths_and_rows_are_checked(forge, capsys, project, tmp_path):
    build(forge, capsys, project, STRONG)
    (project.target / "node_modules/tool").mkdir(parents=True)
    status, result = gate(forge, capsys, project, "--report", "../outside.json", suite=[sys.executable, "-c", "pass"])
    assert status == 1 and "relative to the target" in result["error"], result
    if symlinks_work(tmp_path):  # Without symlink rights node_modules is left out of the copy instead of linked.
        status, result = gate(forge, capsys, project, "--report", "node_modules/tool/report.json",
                              suite=[sys.executable, "-c", "pass"])
        assert status == 1 and result["error_code"] == "mutation-report-invalid", result
    name, content = report("stryker")
    (tmp_path / "tool.py").write_text(TOOL)
    (tmp_path / "report.src").write_text(content.replace('"Survived"', '"Weird"'))
    status, result = gate(forge, capsys, project, "--report", name, suite=[
        sys.executable, str(tmp_path / "tool.py"), name, str(tmp_path / "report.src"), str(tmp_path / "seen.json")])
    assert status == 1 and result["error_code"] == "mutation-report-invalid" and "'Weird'" in result["error"], result


def test_changes_forge_cannot_mutate_need_a_tool_report(forge, capsys, project):
    fix_source(project)
    git(project.target, "commit", "-qam", "fix")
    assert seal(forge, capsys, project)[0] == 0
    (project.target / "src/widget.js").write_text("export const twice = (value) => value * 2;\n")
    (project.target / "tests").mkdir(exist_ok=True)
    (project.target / "tests/test_unit.py").write_text(SMOKE)
    status, revealed = reveal(forge, capsys, project)
    assert status == 0, revealed
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-untested" and result["unmutated"] == ["src/widget.js"], result
    assert final_gates(forge, capsys, project)["mutation-score"]["payload"]["error_code"] == "mutation-untested"


def test_changed_lines_follow_renames_whatever_the_diff_settings(forge, tmp_path, monkeypatch):
    target = sealed_tests.repository(tmp_path / "repo")
    lines = [f"value_{index} = {index}\n" if index != 5 else "\n" for index in range(1, 10)]
    (target / "src/long.py").write_text("".join(lines))
    git(target, "add", "-A")
    git(target, "commit", "-qm", "long")
    base = git(target, "rev-parse", "HEAD")
    for key, value in (("diff.interHunkContext", "10"), ("diff.suppressBlankEmpty", "true"), ("color.ui", "always"),
                       ("diff.noprefix", "true"), ("diff.external", "false")):
        git(target, "config", key, value)
    monkeypatch.setenv("GIT_DIFF_OPTS", "--unified=3")
    (target / ".gitattributes").write_text("*.py -diff\n")
    git(target, "mv", "src/long.py", "src/moved.py")
    lines[1], lines[7] = "value_2 = 20\n", "value_8 = 80\n"
    (target / "src/moved.py").write_text("".join(lines))
    (target / "src/labels.py").write_text("def normalize(value):\n")
    (target / "src/new.py").write_text("first = 1\nsecond = 2\n")
    for name in ("tests/test_new.py", "acceptance_sealed/check.py", "acceptance_sealed/extra.py", "plan/notes.py"):
        (target / name).parent.mkdir(exist_ok=True)
        (target / name).write_text(SMOKE)
    archive = forge.sealed.Archive(canary="", files={"acceptance_sealed/check.py": SMOKE.encode()},
                                   folders=["acceptance_sealed"], run=[], threshold=0.6, base=base)
    assert forge.changed_sources.changed_lines(target / "plan", target, archive) == (
        {"src/moved.py": {2, 8}, "src/new.py": {1, 2}}, [])


def commit(target, message):
    git(target, "add", "-A")
    git(target, "commit", "-qm", message)


@pytest.mark.parametrize("flow", ["merge", "rebase", "own-branch", "no-remote"])
def test_changed_lines_leave_out_only_upstream_work(forge, tmp_path, flow):
    target = sealed_tests.repository(tmp_path / "repo")
    git(target, "branch", "upstream")
    (target / "src/plan.py").write_text("planned = 1\n")
    commit(target, "plan")  # The seal's base is a branch commit upstream lacks.
    base = git(target, "rev-parse", "HEAD")
    (target / "src/new.py").write_text("first = 1\nsecond = 2\n")
    commit(target, "feature")
    git(target, "checkout", "-q", "upstream")
    (target / "src/extra.py").write_text("extra = 1\n")
    commit(target, "upstream")
    git(target, "checkout", "-q", "-")
    if flow != "no-remote":
        git(target, "update-ref", "refs/remotes/origin/main", "upstream")
        git(target, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    if flow == "rebase":
        git(target, "rebase", "-q", "upstream")
    elif flow == "own-branch":  # A --no-ff merge of the branch's own work counts in full.
        git(target, "checkout", "-q", "-b", "side")
        (target / "src/side.py").write_text("side = 1\n")
        commit(target, "side")
        git(target, "checkout", "-q", "-")
        git(target, "merge", "-q", "--no-ff", "--no-edit", "side")
    else:
        git(target, "merge", "-q", "--no-edit", "upstream")
    (target / "src/new.py").write_text("first = 1\nsecond = 3\n")
    archive = forge.sealed.Archive(canary="", files={}, folders=[], run=[], threshold=0.6, base=base)
    expected = {"src/new.py": {1, 2}, **({"src/side.py": {1}} if flow == "own-branch" else {}),
                **({"src/extra.py": {1}} if flow == "no-remote" else {})}  # Without a remote, upstream work counts.
    assert forge.changed_sources.changed_lines(target / "plan", target, archive) == (dict(sorted(expected.items())), [])


def test_changed_lines_leave_out_generated_files_and_count_templates(forge, tmp_path):
    target = sealed_tests.repository(tmp_path / "repo")
    header = "# Generated by the protocol buffer compiler.  DO NOT EDIT!\n"
    (target / "src/schema_pb2.py").write_text(header + "value = 1\n")
    (target / "src/hand.py").write_text("value = 1\n")
    commit(target, "sources")
    base = git(target, "rev-parse", "HEAD")
    (target / "src/schema_pb2.py").write_text(header + "value = 2\n")
    (target / "src/hand.py").write_text("# @generated\nvalue = 2\n")  # A header added now does not count.
    (target / "src/api_pb2.py").write_text(header + "value = 1\n")
    (target / "src/notes.py").write_text("# IDs generated by the database; do not edit by hand.\nvalue = 1\n")
    (target / "src/view.vue").write_text("<template><p>{{ total }}</p></template>\n")
    archive = forge.sealed.Archive(canary="", files={}, folders=[], run=[], threshold=0.6, base=base)
    assert forge.changed_sources.changed_lines(target / "plan", target, archive) == (
        {"src/hand.py": {1, 2}, "src/notes.py": {1, 2}, "src/view.vue": {1}}, ["src/api_pb2.py", "src/schema_pb2.py"])
    assert forge.mutation_reports._mark(target, ["src/view.vue", "src/hand.py"]) == ["src/hand.py"]
    assert (target / "src/view.vue").read_text() == "<template><p>{{ total }}</p></template>\n"
    assert (target / "src/hand.py").read_text().endswith("# nicodeen mutation control\n")


def test_the_copy_holds_ignored_and_tracked_env_files_and_kept_variables(forge, capsys, project, monkeypatch):
    build(forge, capsys, project, STRONG + (
        "\n    def test_environment(self):\n        import os\n        from src._version import VERSION\n"
        "        self.assertEqual(VERSION, '1')\n        self.assertFalse(os.path.exists('.env'))\n"
        "        with open('.env.example') as example:\n            self.assertEqual(example.read(), 'FORGE_TEST_TOKEN=\\n')\n"
        "        self.assertEqual(os.environ.get('FORGE_TEST_TOKEN'), 'kept')\n"))
    with (project.target / ".gitignore").open("a") as ignore:
        ignore.write("src/_version.py\n.env\n")
    (project.target / "src/_version.py").write_text("VERSION = '1'\n")
    (project.target / ".env").write_text("FORGE_TEST_TOKEN=do-not-copy\n")
    (project.target / ".env.example").write_text("FORGE_TEST_TOKEN=\n")
    git(project.target, "add", ".env.example")
    (project.target / ".env.example").write_text("FORGE_TEST_TOKEN=live-local-secret\n")
    monkeypatch.setenv("FORGE_TEST_TOKEN", "kept")
    monkeypatch.setenv("FORGE_TEST_SECRET", "dropped")
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-baseline-failed", result
    assert "FORGE_TEST_TOKEN" in result["dropped_env"] and "--keep-env" in result["error"]
    status, result = gate(forge, capsys, project, "--keep-env", "FORGE_TEST_TOKEN", "--keep-env", "FORGE_ABSENT_TOKEN")
    assert status == 0 and result["outcome"] == "passed", result
    assert "FORGE_TEST_SECRET" in result["dropped_env"] and "FORGE_TEST_TOKEN" not in result["dropped_env"]
    assert ".env.example is copied as Git holds it; the working file differs." in result["copy_notes"]
    assert receipt(project)["kept_env"] == ["FORGE_TEST_TOKEN"]
    status, result = gate(forge, capsys, project, "--keep-env", "GIT_DIR")
    assert status == 1 and "GIT_DIR" in result["error"], result


@pytest.mark.parametrize("name, stays", [
    # Each run writes there, whatever folder it starts in, so one in a copy would leave a project that is gone, or its build.
    ("UV_PROJECT_ENVIRONMENT", False), ("HATCH_ENV_TYPE_VIRTUAL_PATH", False), ("TOX_WORK_DIR", False), ("CARGO_TARGET_DIR", False), ("CARGO_BUILD_TARGET_DIR", False),
    # They tell where the packages are that the command uses. An install that it asks for itself writes there, and is told after the run.
    ("VIRTUAL_ENV", True), ("CONDA_PREFIX", True), ("NPM_CONFIG_PREFIX", True),
    # A copy gets an environment of its own, as each has the hash of the project's folder in its name or lies in that folder.
    ("POETRY_VIRTUALENVS_PATH", True), ("POETRY_VIRTUALENVS_IN_PROJECT", True), ("PIPENV_VENV_IN_PROJECT", True), ("PDM_VENV_IN_PROJECT", True)])
def test_no_tool_writes_from_a_copy_into_what_the_project_uses(forge, tmp_path, monkeypatch, name, stays):
    monkeypatch.setenv(name, str(tmp_path / "used"))
    assert (name in forge.project_copy.clean_environment(tmp_path / "copy", [name])[0]) == stays
    with nullcontext() if stays else pytest.raises(ValueError, match=f"cannot pass {name}: "):
        forge.project_copy.check_kept_names([name])


@pytest.mark.skipif(os.name != "posix", reason="POSIX interpreter path")
def test_virtual_environments_stay_out_and_run_from_the_target(forge, capsys, project):
    build(forge, capsys, project, STRONG + (
        "\n    def test_no_environment(self):\n        import os\n        self.assertFalse(os.path.exists('.venv'))\n"))
    interpreter = project.target / ".venv/bin/python"
    interpreter.parent.mkdir(parents=True)
    interpreter.symlink_to(sys.executable)
    (project.target / ".venv/.gitignore").write_text("*\n")  # As uv and virtualenv write it.
    status, result = gate(forge, capsys, project, suite=[".venv/bin/python", "-m", "unittest", "discover", "-s", "tests"])
    assert status == 0 and result["outcome"] == "passed", result
    assert receipt(project)["command"][0] == ".venv/bin/python"


def test_only_what_git_does_not_hold_is_used_from_the_target(forge, tmp_path, monkeypatch):
    target, copy = ((tmp_path / name).resolve() for name in ("shop", "work/copy"))
    for name in ("src/cart.py", "tools/check.py", ".venv/bin/python", "build/made.py", "../work/copy/src/cart.py"):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_text("")
    (target / ".gitignore").write_text(".venv\nbuild\n")
    git(target, "init", "-q")
    git(target, "add", "-A")
    address = f"sqlite:///{target}/src/shop.db"
    monkeypatch.setenv("SHOP_DATABASE", address)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(target / "src"), str(target / "tools"), str(target / "build"), "lib", str(tmp_path)]))
    env, _, _ = forge.project_copy.clean_environment(copy, [], target)
    assert env["PYTHONPATH"].split(os.pathsep) == [
        str(copy), str(copy / "src"), str(copy / "src"), str(copy / "tools"), str(target / "build"), "lib", str(tmp_path)]
    assert env["SHOP_DATABASE"] == address and forge.project_copy.clean_environment(copy, [])[0]["PYTHONPATH"].endswith(os.environ["PYTHONPATH"])
    local = [str(Path(".venv/bin/python")), "-V"]
    assert forge.project_copy.program_for_copy(local, copy, target) == [str(target / ".venv/bin/python"), "-V"]
    assert forge.project_copy.program_for_copy([str(Path("tools/check.py"))], copy, target) == [str(Path("tools/check.py"))]  # Another version brings it.


@pytest.mark.parametrize("spelled", ["resolved", "linked"])
def test_a_command_leads_into_the_copy_however_it_spells_the_project(forge, tmp_path, spelled):
    if spelled == "linked" and not symlinks_work(tmp_path):
        pytest.skip("Links are unavailable")
    target, copy, named = ((tmp_path / name).resolve() for name in ("my shop", "run/target", "work"))
    for name in ("my shop/src/(shop)/cart.py", "my shop/.venv/bin/python", "my shop-old/cart.py", "run/target/src/(shop)/cart.py"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    if spelled == "linked":
        named.symlink_to(target, target_is_directory=True)
    else:
        named = target
    inside, outside, new = f"{named}/src/(shop)/cart.py", f"{target}-old/cart.py", copy.as_posix()
    given = {str(named): new, inside: f"{new}/src/(shop)/cart.py", f"--root={named}/src/(shop)/": f"--root={new}/src/(shop)/", f"-I{named}": f"-I{new}",
             f"cc -O2 -isystem{named}/src a.c": f"cc -O2 -isystem{new}/src a.c",
             f"cd '{named}' && run x={named}/new.xml,{outside}": f"cd '{new}' && run x={new}/new.xml,{outside}", f"file://{'/' * (os.name == 'nt')}{named}/a": f"file://{'/' * (os.name == 'nt')}{new}/a",
             f"{named}/.venv/bin/python": f"{named}/.venv/bin/python", outside: outside, "https://example.com/src": "https://example.com/src", "src/cart.py": "src/cart.py"}
    assert forge.project_copy.command_in_copy(["run", *given], copy, target)[1:] == list(given.values())


def test_a_link_in_the_project_leads_where_the_copy_has_it(forge, tmp_path):
    """The copy may be of another version, or lack a link that Git ignores."""
    if not symlinks_work(tmp_path):
        pytest.skip("Links are unavailable")
    target, copy = ((tmp_path / name).resolve() for name in ("shop", "run/target"))
    for folder, leads in ((target, "new.py"), (copy, "old.py")):
        folder.mkdir(parents=True)
        for name in ("new.py", "old.py"):
            (folder / name).write_text("")
        (folder / "suite.py").symlink_to(leads)
    (target / "ignored.py").symlink_to("new.py")
    assert forge.project_copy.command_in_copy(["run", f"{target}/suite.py", f"{target}/ignored.py"], copy, target)[1:] == [
        f"{copy.as_posix()}/suite.py", f"{copy.as_posix()}/new.py"]


def test_links_the_copy_cannot_make_become_notes(forge, capsys, project, monkeypatch):
    build(forge, capsys, project, STRONG)
    (project.target / "docs").mkdir()
    try:
        # Native separators: Windows cannot resolve a relative link target written with "/".
        (project.target / "docs/latest").symlink_to(Path("..", "src"), target_is_directory=True)
    except OSError:
        pytest.skip("Symlinks are unavailable")

    def refused(*_args, **_kwargs):
        raise OSError("symlink rights needed")

    monkeypatch.setattr(forge.mutation.Path, "symlink_to", refused)
    status, result = gate(forge, capsys, project, "--estimate")
    assert status == 0 and any(note.startswith("Left out of the copy: docs/latest") for note in result["copy_notes"]), result


@pytest.mark.skipif(os.name != "posix", reason="POSIX signals")
def test_termination_stops_the_run_and_removes_the_copy(forge, capsys, project, tmp_path):
    build(forge, capsys, project, STRONG)
    temporary = tmp_path / "temporary"
    temporary.mkdir()
    stop = [sys.executable, "-c", "import os, signal, time; os.kill(os.getppid(), signal.SIGTERM); time.sleep(60)"]
    finished = subprocess.run(
        [sys.executable, str(ROOT / "scripts/zagrosi_skills.py"), "mutation-gate", "--planning-dir", str(project.planning),
         "--target-dir", str(project.target), "--", *stop],
        env={**os.environ, "TMPDIR": str(temporary)}, capture_output=True, text=True, timeout=50, check=False)
    assert finished.returncode == 128 + signal.SIGTERM, finished.stderr
    assert list(temporary.iterdir()) == [] and not (project.planning / RECEIPT).exists()


def test_final_gate_needs_a_current_record_bound_to_the_seal(forge, capsys, project):
    build(forge, capsys, project, STRONG)
    assert final_gates(forge, capsys, project)["mutation-score"]["payload"]["error_code"] == "mutation-missing"
    assert gate(forge, capsys, project)[0] == 0
    saved = receipt(project)
    for edited, code in (({**saved, "threshold": 0.1}, "mutation-seal-mismatch"),
                         ({**saved, "counts": {"killed": 10}}, "mutation-record-invalid")):
        (project.planning / RECEIPT).write_text(json.dumps(edited))
        assert final_gates(forge, capsys, project)["mutation-score"]["payload"]["error_code"] == code
    (project.planning / RECEIPT).write_text(json.dumps(saved))
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]
    (project.target / "src/pricing.py").write_text(PRICING.replace("10", "20"))
    assert final_gates(forge, capsys, project)["mutation-score"]["payload"]["error_code"] == "mutation-stale"


def test_wrong_versions_run_as_hand_written_mutants(forge, capsys, project):
    build(forge, capsys, project, LABELS, pricing=None)
    write_wrong_versions(project, LABEL_VERSIONS)
    status, estimate = gate(forge, capsys, project, "--estimate")
    assert status == 0 and estimate["mutants"] == 1 and estimate["wrong_versions"] == 7, estimate
    status, result = gate(forge, capsys, project)
    assert status == 0 and result["outcome"] == "passed" and result["score"] == 0.8571, result
    assert result["counts"] == {"error": 1, "killed": 6, "survived": 1}
    assert result["hand_written"] == {"error": 1, "killed": 5, "survived": 1}
    assert result["survivors"] == [{"path": "src/labels.py", "line": 2, "description": "f-spaces", "origin": "hand-written"}]
    rows = receipt(project)["mutants"]
    assert [(row["id"], row.get("origin")) for row in rows] == [("M001", None)] + [
        (f"H{index:03d}", "hand-written") for index in range(1, 8)]
    first = rows[1]
    assert {key: first[key] for key in ("path", "line", "end_line", "operator", "description", "original", "mutated",
                                        "status", "suite", "killed_by")} == {
        "path": "src/labels.py", "line": 2, "end_line": 2, "operator": "hand-written", "description": "a-unstripped",
        "original": LABEL_LINE, "mutated": "    return value", "status": "killed", "suite": None, "killed_by": []}
    assert rows[-1]["status"] == "error"  # It does not compile, so it never ran.
    assert (project.target / "src/labels.py").read_text() == "def normalize(value):\n    return value.strip()\n"
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]


def test_wrong_versions_span_the_lines_they_change(forge, capsys, project):
    build(forge, capsys, project, STRONG)
    write_wrong_versions(project, {
        "insert.diff": "--- src/pricing.py\t2026-12-04\n+++ src/pricing.py\t2026-12-04\n@@ -3,0 +4 @@\n+        total = 0\n",
        "two-hunks.diff": ("diff --git a/src/pricing.py b/src/pricing.py\nindex 1..2 100644\n--- a/src/pricing.py\n"
                           "+++ b/src/pricing.py\n@@ -1,2 +1,2 @@\n-def discount(total, member):\n+def discount(total, member=1):\n"
                           "     if member and total >= 100:\r\n@@ -4 +4 @@\n-    return total\n+    return total + 1\n"),
    })
    status, result = gate(forge, capsys, project)
    assert status == 0, result
    rows = [row for row in receipt(project)["mutants"] if row.get("origin")]
    assert [(row["description"], row["line"], row["end_line"], row["status"]) for row in rows] == [
        ("insert", 3, 3, "survived"), ("two-hunks", 1, 4, "killed")]  # Dead code after a return survives.
    assert [row["edited"] for row in rows] == [[3], [1, 4]]
    assert rows[0]["original"] == "        return total - 10"
    assert rows[0]["mutated"] == "        return total - 10\n        total = 0"


def test_invalid_wrong_versions_are_refused(forge, capsys, project):
    build(forge, capsys, project, LABELS, pricing=None)
    (project.target / "src/report.py").write_text("x = 1\n")
    good = LABEL_VERSIONS["a-unstripped.diff"]
    cases = {
        "garbage": {"garbage.diff": "not a diff\n"},
        "short hunk": {"short.diff": good.replace("@@ -2 +2 @@", "@@ -2,2 +2,2 @@")},
        "two files": {"two.diff": good + wrong_version("src/report.py", 1, "x = 1", "x = 2")},
        "creates": {"new.diff": "--- /dev/null\n+++ b/src/new.py\n@@ -0,0 +1 @@\n+x = 1\n"},
        "deletes": {"gone.diff": "--- a/src/labels.py\n+++ /dev/null\n@@ -1,2 +0,0 @@\n-def normalize(value):\n-" + LABEL_LINE[1:] + "\n"},
        "renames": {"moved.diff": "diff --git a/src/labels.py b/src/names.py\nsimilarity index 90%\nrename from src/labels.py\n"
                                  "rename to src/names.py\n" + good},
        "unchanged file": {"init.diff": "--- a/src/__init__.py\n+++ b/src/__init__.py\n@@ -0,0 +1 @@\n+x = 1\n"},
        "test file": {"test.diff": wrong_version("tests/test_unit.py", 1, "import unittest", "import os")},
        "mismatch": {"stale.diff": wrong_version("src/labels.py", 2, "    return value.trim()", "    return value")},
        "unchanged line": {"name.diff": wrong_version("src/labels.py", 1, "def normalize(value):", "def normalize(text):")},
        "not a diff": {"notes.txt": "why\n"},
        "too many": {f"w{index:02d}.diff": good for index in range(21)},
    }
    for case, versions in cases.items():
        folder = write_wrong_versions(project, versions)
        status, result = gate(forge, capsys, project)
        assert status == 1 and result["error_code"] == "mutation-wrong-version-invalid", (case, result)
        assert result["entry"] == (WRONG.rsplit("/", 1)[-1] if case == "too many" else next(iter(versions))), case
        assert not (project.planning / RECEIPT).exists(), case
        for entry in folder.iterdir():
            entry.unlink()
    write_wrong_versions(project, {"a.diff": good})
    status, result = gate(forge, capsys, project, "--report", "reports/mutation.json")
    assert status == 1 and result["error_code"] == "mutation-wrong-version-invalid", result
    write_wrong_versions(project, {"notes.txt": "why\n"})
    code = forge.entrypoint.main(["--pretty", "mutation-gate", "--planning-dir", str(project.planning), "--target-dir",
                                  str(project.target), "--", *SUITE])
    shown = capsys.readouterr().out  # The refusal names its entry as text, not as a next-step entry.
    assert code == 1 and "Wrong version notes.txt is not a regular .diff file" in shown, shown


def test_hand_written_mutants_never_lift_a_failing_or_untested_gate(forge, capsys, project):
    def rows(status, count, origin=None):
        return [{"status": status, **({"origin": origin} if origin else {})} for _ in range(count)]

    built_in, hand = rows("killed", 2) + rows("survived", 3), rows("killed", 5, "hand-written")
    assert forge.mutation_score.score_mutants(built_in + hand, 0.6, []) == {
        "counts": {"killed": 7, "survived": 3}, "score": 0.7, "outcome": "failed"}
    assert forge.mutation_score.score_mutants(hand, 0.6, ["src/app.js"])["outcome"] == "untested"
    assert forge.mutation_score.score_mutants(hand, 0.6, [])["outcome"] == "passed"
    assert forge.mutation_score.score_mutants(rows("killed", 1) + hand, 0.6, ["src/app.js"])["outcome"] == "passed"
    assert forge.mutation_score.score_mutants(rows("survived", 1) + hand, 0.6, [])["outcome"] == "passed"  # Under five built-in.
    surviving = rows("killed", 5) + rows("survived", 5, "hand-written")  # Built-in alone 1.0; surviving wrong versions
    assert forge.mutation_score.score_mutants(surviving, 0.6, [])["outcome"] == "failed"  # still fail the whole score.

    def listed(status, count, origin=None):
        return [{"path": "src/app.py", "line": 1, "description": "edit", **row} for row in rows(status, count, origin)]

    edge = listed("killed", 1) + listed("survived", 4) + listed("killed", 5, "hand-written")  # Exactly 0.6 in all.
    failed = {**forge.mutation_score.score_mutants(edge, 0.6, []), "threshold": 0.6, "mutants": edge, "unmutated": []}
    assert failed["outcome"] == "failed" and "Built-in mutants alone score 0.2 over 5 mutants" in str(
        forge.mutation_score.gate_failure(failed))
    untested = forge.mutation_score.gate_failure({"outcome": "untested", "score": 1.0, "threshold": 0.6, "unmutated": ["src/app.js"],
                                        "mutants": hand})
    assert untested.code == "mutation-untested" and "wrong versions cannot stand in" in str(untested)
    build(forge, capsys, project, WEAK)  # Nine built-in survivors, then 14 wrong versions the suite kills.
    write_wrong_versions(project, {f"raise-{index:02d}.diff": wrong_version(
        "src/pricing.py", 3, "        return total - 10", f"        raise ValueError({index})") for index in range(14)})
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-score-low" and result["score"] == 0.6087, result
    assert result["counts"] == {"killed": 14, "survived": 9} and result["hand_written"] == {"killed": 14}
    assert "Built-in mutants alone score 0.0 over 9 mutants" in result["error"], result["error"]


def test_final_gate_rederives_hand_written_mutants(forge, capsys, project):
    build(forge, capsys, project, LABELS, pricing=None)
    versions = {name: LABEL_VERSIONS[name] for name in ("a-unstripped.diff", "b-left.diff", "g-broken.diff")}
    folder = write_wrong_versions(project, versions)
    assert gate(forge, capsys, project)[0] == 0
    saved = receipt(project)
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]

    def rescored(rows):
        return {**saved, "mutants": rows, **forge.mutation_score.score_mutants(rows, saved["threshold"], saved["unmutated"])}

    moved = {**saved, "mutants": [{**row, "edited": [row["end_line"] + 1]} if row.get("origin") else row
                                  for row in saved["mutants"]]}
    assert mutation_gate_error(forge, capsys, project, moved) == "mutation-record-invalid"
    ran = rescored([{**row, "status": "killed"} if row["status"] == "error" else row for row in saved["mutants"]])
    assert mutation_gate_error(forge, capsys, project, ran) == "mutation-record-invalid"  # g-broken cannot have run.
    posed = rescored([{**row, "origin": "hand-written"} if row["id"] == "M001" else row for row in saved["mutants"]])
    assert mutation_gate_error(forge, capsys, project, posed) == "mutation-record-invalid"
    (folder / "g-broken.diff").unlink()
    saved = {**rescored([row for row in saved["mutants"] if row["description"] != "g-broken"])}
    (project.planning / RECEIPT).write_text(json.dumps(saved))
    assert gate(forge, capsys, project)[0] == 0
    saved = receipt(project)
    (folder / "b-left.diff").write_text(LABEL_VERSIONS["c-right.diff"])  # Edited after the run.
    assert mutation_gate_error(forge, capsys, project, saved) == "mutation-record-invalid"
    (folder / "b-left.diff").unlink()
    assert mutation_gate_error(forge, capsys, project, saved) == "mutation-record-invalid"
    (folder / "b-left.diff").write_text("not a diff\n")
    assert mutation_gate_error(forge, capsys, project, saved) == "mutation-record-invalid"
    (folder / "b-left.diff").write_text(versions["b-left.diff"])
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]
    relabeled = {**saved, "mutants": [{**row, "origin": None} if row.get("origin") else row for row in saved["mutants"]]}
    assert mutation_gate_error(forge, capsys, project, relabeled) == "mutation-record-invalid"
    kept = [row for row in saved["mutants"] if not row.get("origin")]
    tool = {**{key: value for key, value in saved.items() if key != "lines"}, "tool": "stryker", "paths": [], "mutants": kept,
            **forge.mutation_score.score_mutants(kept, saved["threshold"], saved["unmutated"])}
    assert mutation_gate_error(forge, capsys, project, tool) == "mutation-record-invalid"
    (folder / "a-unstripped.diff").unlink()
    (folder / "b-left.diff").unlink()
    assert mutation_gate_error(forge, capsys, project, tool) is None  # Without wrong versions it stands.


CROWDED = (  # With labels.py's, 97 existing-operator mutants; raising a key repeats the next, so 95 never compile.
    "def process(record, record_event):\n" + "    record_event()\n" * 5 + "    match record:\n        case {\n"
    + "".join(f"            {value}: _,\n" for value in range(1, 97)) + "        }:\n            pass\n"
)
CALLS = (
    "import unittest\n"
    "from src.labels import normalize\n"
    "from src.pricing import process\n\n\n"
    "class Calls(unittest.TestCase):\n"
    "    def test_calls(self):\n"
    "        seen = []\n"
    "        process({}, lambda: seen.append(1))\n"
    "        self.assertEqual((len(seen), normalize(' a ')), (5, 'a'))\n"
)


def test_wrong_versions_run_beside_the_built_in_sample(forge, capsys, project):
    build(forge, capsys, project, CALLS, pricing=CROWDED)
    assert gate(forge, capsys, project)[0] == 0
    first = receipt(project)
    alone = first["mutants"]
    assert len(alone) == 100 and [row["operator"] for row in alone[-3:]] == ["call"] * 3  # Statement mutants fill 3.
    folder = write_wrong_versions(project, {f"w{index}.diff": wrong_version(
        "src/pricing.py", 2, "    record_event()", f"    record_event({index})") for index in range(4)})
    status, estimate = gate(forge, capsys, project, "--estimate")
    assert status == 0 and (estimate["mutants"], estimate["wrong_versions"]) == (100, 4), estimate
    assert estimate["projected_seconds"] == round(estimate["baseline_seconds"] * 109, 1)  # 104 runs and 5 more.
    status, result = gate(forge, capsys, project)
    assert status == 0, result
    rows = receipt(project)["mutants"]
    assert rows[:100] == alone  # The same built-in mutants, ids and results as without wrong versions.
    assert [(row["id"], row["line"], row["operator"], row["status"]) for row in rows[100:]] == [
        (f"H00{index}", 2, "hand-written", "killed") for index in range(1, 5)]
    assert [receipt(project)[key] for key in ("unmutated", "paths", "lines")] == [
        first[key] for key in ("unmutated", "paths", "lines")]
    assert final_gates(forge, capsys, project)["mutation-score"]["success"]  # It regenerates the same sample.
    (folder / "w3.diff").unlink()
    payload = final_gates(forge, capsys, project)["mutation-score"]["payload"]
    assert payload["error_code"] == "mutation-record-invalid", payload
    assert "its hand-written mutants are not the wrong versions saved now" in payload["error"], payload


HOOKS = "def process(hooks):\n" + "".join(f"    hooks.c{index:02d}()\n" for index in range(24))
WATCHED = (
    "import unittest\n"
    "from src.labels import normalize\n"
    "from src.pricing import process\n\n\n"
    "class Hooks:\n"
    "    def __init__(self):\n"
    "        self.seen = set()\n\n"
    "    def __getattr__(self, name):\n"
    "        return lambda: self.seen.add(name)\n\n\n"
    "class Watched(unittest.TestCase):\n"
    "    def test_watched_hooks(self):\n"
    "        hooks = Hooks()\n"
    "        process(hooks)\n"
    "        watched = {'c00', 'c06', 'c12', 'c18'}\n"
    "        self.assertEqual((hooks.seen & watched, normalize(' a ')), (watched, 'a'))\n"
)


def test_killed_wrong_versions_never_displace_or_lift_built_in_mutants(forge, capsys, project, monkeypatch):
    monkeypatch.setattr(forge.mutation_builtin, "MAX_MUTANTS", 13)  # The labels mutant leaves 12 slots for 24 hook calls.
    build(forge, capsys, project, WATCHED, pricing=HOOKS)
    status, alone = gate(forge, capsys, project)
    assert status == 1 and alone["error_code"] == "mutation-score-low" and alone["score"] == 0.3846, alone
    built = receipt(project)["mutants"]
    assert [row["line"] for row in built if row["operator"] == "call"] == list(range(2, 26, 2))
    # Eight wrong versions once took 8 of those slots, leaving calls 0, 6, 12 and 18: all watched, so the built-in
    # mutants scored 1.0 over 5 and the gate passed.
    write_wrong_versions(project, {f"w{index}.diff": wrong_version(
        "src/pricing.py", index + 2, f"    hooks.c{index:02d}()", '    raise RuntimeError("wrong")') for index in range(8)})
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-score-low" and result["score"] == 0.619, result
    assert "Built-in mutants alone score 0.3846 over 13 mutants" in result["error"], result
    rows = receipt(project)["mutants"]
    assert rows[:13] == built and [row["status"] for row in rows[13:]] == ["killed"] * 8
    payload = final_gates(forge, capsys, project)["mutation-score"]["payload"]  # The record stands; its score fails.
    assert payload["error_code"] == "mutation-score-low", payload


def test_review_map_shows_hand_written_origin(forge, tmp_path):
    rows = [
        {"id": "M001", "path": "src/app.py", "line": 2, "original": "    return x + 1", "mutated": "    return x - 1",
         "status": "killed", "suite": "sealed", "killed_by": ["t"]},
        {"id": "H001", "path": "src/app.py", "line": 2, "original": "    return x + 1", "mutated": "    return x",
         "status": "killed", "origin": "hand-written", "description": "drop-one"},
        {"id": "H002", "path": "src/app.py", "line": 3, "original": "    y = 2", "mutated": "    y = 3",
         "status": "survived", "origin": "hand-written", "description": "three"},
    ]
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "tool": "forge-builtin", "paths": [],
                                "mutants": rows}))
    loaded = forge.proof_inputs.load_mutations(path)
    assert [item["origin"] for item in loaded["mutants"]] == [None, "hand-written", "hand-written"]
    files = [{"path": "src/app.py", "kind": "modified", "old_path": None, "added": [2, 3], "removed": 0, "binary": False}]
    coverage = {"src/app.py": {"executed": {1, 2, 3}, "missing": set(), "contexts": {}}}
    texts = {"src/app.py": ["def f(x):", "    return x + 1", "    y = 2"]}
    result = forge.review_map.build("a" * 40, files, texts.get, coverage, loaded, coverage_source="integration",
                                    current_digest=None)
    assert [(item["start"], item["status"], item["reason"]) for item in result["files"][0]["ranges"]] == [
        (2, "proven", "2 mutants detected (1 by sealed tests, 1 hand-written)"), (3, "weak", "1 surviving mutant")]
    assert result["mutation"]["hand_written"] == 2
    assert result["files"][0]["ranges"][1]["survivors"][0]["origin"] == "hand-written"
    markdown = forge.review_map.render_markdown(result)
    assert "+++ mutant H002 (hand-written)" in markdown and "2 hand-written" in markdown
    path.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "mutants": [{**rows[1], "origin": "robot"}]}))
    with pytest.raises(ValueError, match="origin"):
        forge.proof_inputs.load_mutations(path)


def test_hand_written_rows_prove_only_the_lines_they_change(forge):
    text = ["a = 1", "b = 2", "c = 3"]
    files = [{"path": "src/app.py", "kind": "modified", "old_path": None, "added": [1, 2, 3], "removed": 0, "binary": False}]
    coverage = {"src/app.py": {"executed": {1, 2, 3}, "missing": set(), "contexts": {}}}

    def mapped(status, *others):
        outcome = {"killed": "detected", "survived": "undetected"}.get(status, "ignored")
        row = {"id": "H001", "path": "src/app.py", "line": 1, "end_line": 3, "operator": "hand-written",
               "original": "\n".join(text), "mutated": "a = 9\nb = 2\nc = 9", "description": "ends", "status": status,
               "origin": "hand-written", "outcome": outcome, "suite": None, "killed_by": []}
        mutations = {"tool": "forge-builtin", "paths": set(), "lines": {}, "snapshot_digest": None,
                     "mutants": [row, *others]}
        return forge.review_map.build("a" * 40, files, {"src/app.py": text}.get, coverage, mutations,
                                      coverage_source="integration", current_digest=None)

    def ranges(status, *others):
        return [(item["start"], item["end"], item["status"], item["reason"])
                for item in mapped(status, *others)["files"][0]["ranges"]]

    assert ranges("killed") == [(1, 1, "proven", "1 mutant detected (1 hand-written)"),
                                (2, 2, "weak", "executed; no mutant at these lines"),
                                (3, 3, "proven", "1 mutant detected (1 hand-written)")]
    assert ranges("survived") == [(1, 3, "weak", "1 surviving mutant")]  # One weak range, as before.
    middle = {"id": "M001", "path": "src/app.py", "line": 2, "end_line": 2, "operator": "constant", "original": "b = 2",
              "mutated": "b = 3", "description": "2 -> 3", "status": "killed", "outcome": "detected", "suite": None,
              "killed_by": []}
    tainted = "executed; mutants here are stale, errored or skipped"
    assert ranges("error", middle) == [(1, 1, "weak", tainted), (2, 2, "proven", "1 mutant detected"),
                                       (3, 3, "weak", tainted)]  # It never compiled, so it says nothing of line 2.
    markdown = forge.review_map.render_markdown(mapped("survived"))
    assert "+++ mutant H001 (hand-written)\n-a = 1\n+a = 9\n b = 2\n-c = 3\n+c = 9\n" in markdown, markdown


def test_hand_written_rows_credit_the_lines_their_hunks_edit(forge, tmp_path):
    text = ["send()", "send()", "x = 1"]
    files = [{"path": "src/app.py", "kind": "modified", "old_path": None, "added": [1, 2, 3], "removed": 0, "binary": False}]
    coverage = {"src/app.py": {"executed": {1, 2, 3}, "missing": set(), "contexts": {}}}
    row = {"id": "H001", "path": "src/app.py", "line": 1, "end_line": 3, "operator": "hand-written",
           "original": "\n".join(text), "mutated": "send()\nx = 2", "description": "split", "status": "killed",
           "suite": None, "killed_by": [], "origin": "hand-written", "edited": [1, 3]}
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "tool": "forge-builtin", "paths": [],
                                "mutants": [row]}))
    mutations = forge.proof_inputs.load_mutations(path)  # The review map reads the receipt through this.
    mapped = forge.review_map.build("a" * 40, files, {"src/app.py": text}.get, coverage, mutations,
                                    coverage_source="integration", current_digest=None)
    # Comparing the texts alone would place its edits on lines 2 and 3.
    assert [(item["start"], item["end"], item["status"]) for item in mapped["files"][0]["ranges"]] == [
        (1, 1, "proven"), (2, 2, "weak"), (3, 3, "proven")]


def test_wrong_versions_in_other_languages_get_a_comment_control(forge, capsys, project):
    fix_source(project)
    git(project.target, "commit", "-qam", "fix")
    assert seal(forge, capsys, project)[0] == 0
    widget = "export const twice = (value) => value * 2;\n"
    (project.target / "src/widget.js").write_text(widget)
    (project.target / "tests").mkdir(exist_ok=True)
    (project.target / "tests/test_unit.py").write_text(SMOKE + (  # Reads the file's bytes, so it kills any edit.
        "\n    def test_bytes(self):\n        with open('src/widget.js') as handle:\n"
        f"            self.assertEqual(handle.read(), {widget!r})\n"))
    status, revealed = reveal(forge, capsys, project)
    assert status == 0, revealed
    write_wrong_versions(project, {"thrice.diff": wrong_version(
        "src/widget.js", 1, widget.rstrip("\n"), "export const twice = (value) => value * 3;")})
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-suite-nonspecific", result
    (project.target / "tests/test_unit.py").write_text(SMOKE)
    status, result = gate(forge, capsys, project)
    assert status == 1 and result["error_code"] == "mutation-untested" and result["hand_written"] == {"survived": 1}, result
    assert receipt(project)["controls"]["marked"] == ["src/widget.js"]
    (project.target / "src/pricing.py").write_text(PRICING)
    (project.target / "tests/test_unit.py").write_text(STRONG)
    write_wrong_versions(project, {"zero.diff": wrong_version("src/pricing.py", 3, "        return total - 10",
                                                              "        return 0")})
    status, result = gate(forge, capsys, project)
    assert status == 0 and result["hand_written"] == {"killed": 1, "survived": 1}, result
    assert receipt(project)["controls"] == {"baseline_seconds": receipt(project)["controls"]["baseline_seconds"],
                                            "negative": "passed", "positive": "failed", "marked": ["src/widget.js"]}


def test_wrong_versions_load_checks_each_entry(forge, tmp_path):
    wrong = forge.wrong_versions
    planning, target = tmp_path / "plan", tmp_path / "target"
    folder = planning / WRONG
    folder.mkdir(parents=True)
    (target / "src").mkdir(parents=True)
    (target / "src/calc.py").write_text("A = 1\nB = 1\nC = 3\n")
    (target / "src/broken.py").write_text("x = (1\ny = 2\n")  # No Python compiles this, so only the run can judge it.
    changed = {"src/calc.py": {2}, "src/broken.py": {1, 2}}

    def refusal(name, data):
        (folder / name).write_bytes(data)
        try:
            with pytest.raises(forge.sealed.SealError) as caught:
                wrong.load(planning, target, changed)
        finally:
            (folder / name).unlink()
        assert caught.value.code == "mutation-wrong-version-invalid" and caught.value.details["entry"] == name
        return str(caught.value)

    outer = ("--- a/src/calc.py\n+++ b/src/calc.py\n@@ -1 +1 @@\n-A = 1\n+A = 9\n@@ -3 +3 @@\n-C = 3\n+C = 9\n")
    assert "changes no line the change touches" in refusal("outer.diff", outer.encode())  # Line 2 sits between edits.
    assert "larger than 1 MiB" in refusal("big.diff", b"x" * ((1 << 20) + 1))
    assert "does not parse" in refusal("edge.diff", b"x" * (1 << 20))  # 1 MiB itself is within the limit.
    assert "not UTF-8" in refusal("latin.diff", "--- a/src/calc.py\n# caf\xe9\n".encode("latin-1"))
    if symlinks_work(tmp_path):
        (tmp_path / "real.diff").write_text(wrong_version("src/calc.py", 2, "B = 1", "B = 2"))
        (folder / "link.diff").symlink_to(tmp_path / "real.diff")
        with pytest.raises(forge.sealed.SealError, match="not a regular .diff file"):
            wrong.load(planning, target, changed)
        (folder / "link.diff").unlink()
        folder.rmdir()
        folder.symlink_to(tmp_path, target_is_directory=True)
        with pytest.raises(forge.sealed.SealError, match="must be a folder"):
            wrong.saved(planning)
        folder.unlink()
        folder.mkdir()
    (folder / "notes.txt").write_text("why\n")
    assert wrong.saved(planning) is False and wrong.entries(planning) == [folder / "notes.txt"]
    (folder / "notes.txt").unlink()
    (folder / "pair.diff").write_text(  # Only its second edited line is on the change.
        "--- a/src/calc.py\n+++ b/src/calc.py\n@@ -1,2 +1,2 @@\n-A = 1\n-B = 1\n+A = 9\n+B = 9\n")
    assert [(item["line"], item["end_line"]) for item in wrong.load(planning, target, changed)] == [(1, 2)]
    (folder / "pair.diff").unlink()
    (folder / "b.diff").write_bytes(("\ufeff" + wrong_version("src/calc.py", 2, "B = 1", "B = 2")).encode())
    (folder / "y.diff").write_text(wrong_version("src/broken.py", 2, "y = 2", "y = 3"))
    assert wrong.saved(planning)
    assert [(item["description"], item["line"], item["mutated"], item["compiles"])
            for item in wrong.load(planning, target, changed)] == [("b", 2, "B = 2", True), ("y", 2, "y = 3", True)]


def test_wrong_versions_place_edits_by_their_hunk_line_numbers(forge, tmp_path):
    planning, target = tmp_path / "plan", tmp_path / "target"
    folder = planning / WRONG
    folder.mkdir(parents=True)
    (target / "src").mkdir(parents=True)
    (target / "src/app.py").write_text("send()\nsend()\nx = 1\n")
    (target / "src/pay.py").write_text("def pay(total):\n    return total\n\n\ndef refund(total):\n    return -total\n")
    (target / "src/calc.py").write_text("A = 1\nB = 2\nC = 3\n")

    def load(path, changed, hunks):
        (folder / "wrong.diff").write_text(f"--- a/{path}\n+++ b/{path}\n{hunks}")
        try:
            row, = forge.wrong_versions.load(planning, target, {path: changed})
        finally:
            (folder / "wrong.diff").unlink()
        return row["line"], row["end_line"], row["edited"], row["original"], row["mutated"]

    def refused(path, changed, hunks):
        with pytest.raises(forge.sealed.SealError, match="changes no line the change touches"):
            load(path, changed, hunks)

    first = "@@ -1,2 +1 @@\n-send()\n send()\n"  # It deletes the first of two equal calls.
    assert load("src/app.py", {1}, first) == (1, 1, [1], "send()", "")
    refused("src/app.py", {2}, first)  # The second reads the same, but the hunk keeps it.
    again = "@@ -1,2 +1,3 @@\n send()\n+send()\n send()\n"  # Added lines touch the line before them,
    assert load("src/app.py", {1}, again) == (1, 1, [1], "send()", "send()\nsend()")
    assert load("src/app.py", {2}, again) == (2, 2, [2], "send()", "send()\nsend()")  # or the changed one after.
    early = "@@ -1,2 +1,3 @@\n def pay(total):\n+    return 0\n     return total\n"
    assert load("src/pay.py", {2}, early) == (2, 2, [2], "    return total", "    return 0\n    return total")
    refused("src/pay.py", {6}, early)  # Neither line beside it is part of the change.
    split = "@@ -1,3 +1,2 @@\n-send()\n send()\n-x = 1\n+x = 2\n"
    assert load("src/app.py", {1, 3}, split) == (1, 3, [1, 3], "send()\nsend()\nx = 1", "send()\nx = 2")
    refused("src/app.py", {2}, split)  # The equal line between its edits stays.
    # A line removed and added back unchanged is no edit, so it cannot place one on the change.
    refused("src/app.py", {1}, "@@ -1,3 +1,3 @@\n-send()\n+send()\n send()\n-x = 1\n+x = 2\n")
    refused("src/calc.py", {2}, "@@ -1,3 +1,3 @@\n-A = 1\n-B = 2\n-C = 3\n+A = 9\n+B = 2\n+C = 9\n")


def test_wrong_version_diffs_apply_like_patch(forge):
    wrong = forge.wrong_versions
    text = "a = 1\nb = 2\n\nc = 3"  # The last line has no line break.
    diff = ("--- a/x.py\r\n+++ b/x.py\r\n@@ -2,3 +2,3 @@\r\n b = 2\r\n\r\n-c = 3\r\n\\ No newline at end of file\r\n"
            "+c = 4\r\n")  # CRLF, and a blank context line without its space.
    old, new, hunks = wrong.parse("x", diff)
    assert (old, new) == ("x.py", "x.py")
    patched, runs = wrong.apply("x", text, hunks)
    assert (patched, runs, wrong.edited(runs, 4, set())) == ("a = 1\nb = 2\n\nc = 4\n", [(3, ["c = 3"], ["c = 4"])], [4])
    top = wrong.parse("top", "--- x.py\t2026-12-04\n+++ x.py.wrong\t2026-12-04\n@@ -0,0 +1 @@\n+z = 0\n")
    assert top[:2] == ("x.py", "x.py.wrong")
    patched, runs = wrong.apply("top", "a\r\nb\r\n", top[2])
    assert (patched, wrong.edited(runs, 2, set()), wrong.edited(runs, 2, {2})) == ("z = 0\r\na\r\nb\r\n", [1], [1])
    for bad in ("@@ -1 +1 @@\n-a\n+b\n", "--- a/x.py\n@@ -1 +1 @@\n-a\n+b\n", "--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a\n",
                "--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a\n+b\n+c\n", "--- a/x.py\n+++ b/x.py\n@@ one @@\n",
                f"--- a/x.py\n+++ b/x.py\n@@ -{'9' * 5000} +1 @@\n-a\n+b\n"):
        with pytest.raises(forge.sealed.SealError, match="does not parse"):
            wrong.parse("bad", bad)
    assert wrong.parse("twice", diff.replace("\r\n", "\r\r\n")) == (old, new, hunks)  # Saved through CRLF twice.
    assert wrong.parse("marked", "\ufeff" + diff) == (old, new, hunks)
    quoted = '--- "a/src/caf\\303\\251.py"\n+++ "b/src/caf\\303\\251.py"\n@@ -1 +1 @@\n-a\n+b\n'
    assert wrong.parse("quoted", quoted)[:2] == ("src/café.py", "src/café.py")
    mode = "diff --git a/run.sh b/run.sh\nold mode 100644\nnew mode 100755\ndiff --git a/x.py b/x.py\n" + diff
    with pytest.raises(forge.sealed.SealError, match="names more than one file"):
        wrong.parse("mode", mode)
    with pytest.raises(forge.sealed.SealError, match="that line ends the file"):  # Nothing glues onto a last line.
        wrong.apply("glued", "x = 1\ny = 2", wrong.parse("glued", "--- x.py\n+++ x.py\n@@ -2,0 +3 @@\n+z = 3\n")[2])
    late = "--- x.py\n+++ x.py\n@@ -4 +4 @@\n-c = 3\n+c = 4\n@@ -1 +1 @@\n-a = 1\n+a = 2\n"
    with pytest.raises(forge.sealed.SealError, match="out of order"):
        wrong.apply("late", text, wrong.parse("late", late)[2])
    assert wrong.touched("a\nb\nc", "A\nb\nC") == [0, 2] and wrong.touched("a\nb", "") == [0, 1]
    assert wrong.touched("a", "a\nz") == [0] and wrong.touched("a", "z\na") == [0]
