"""Static consumers stay distinct from runtime or compilation evidence."""
import ast
import json
import re
import shutil
import subprocess
import time

import pytest
from forge_test_helpers import ROOT, load_zagrosi_module


def test_python_aliases_facades_consumers_tests_and_reserved_paths():
    files = {
        "src/store/items.py": "def load(): return 5",
        "src/store/__init__.py": "from .items import load as fetch",
        "api.py": "from store import fetch as get",
        "service.py": "import api as svc\nprint(svc.get())",
        "tests/test_service.py": "from api import get\nassert get() == 5",
        "other.py": "def load(): return 8",
        "unrelated.py": "from other import load\nload()",
        "storefront.py": "from store import items as inventory\ninventory.load()",
    }
    peer = {"id": "abc", "name": "Sam", "paths": ["tests"], "stale": True, "note": "private"}
    result = load_zagrosi_module().impact.analyze(files, "src/store/items.py", "load", [peer])
    by_path = {row["path"]: row for row in result["callers"]}
    assert set(by_path) == {"api.py", "src/store/__init__.py", "service.py", "storefront.py", "tests/test_service.py"}
    assert by_path["service.py"]["line"] == 2
    assert by_path["storefront.py"]["line"] == 2
    assert result["tests"] == ["tests/test_service.py"]
    assert by_path["tests/test_service.py"]["peers"] == [{"name": "Sam", "id": "abc", "stale": True}]
    assert not by_path["service.py"]["peers"]
    assert "private" not in str(result)


def test_python_unresolved_and_dynamic_edges_do_not_establish_certainty():
    files = {"model.py": "def read(): pass",
             "facade.py": "from model import *",
             "x.py": "from facade import read",
             "unknown.py": "from missing import read",
             "dynamic.py": "import model\ngetattr(model, 'read')()",
             "broken.py": "from model import ("}
    result = load_zagrosi_module().impact.analyze(files, "model.py", "read", [])
    assert all(row["confidence"] == "uncertain" for row in result["callers"])
    assert {"facade.py", "x.py", "unknown.py", "dynamic.py"} <= {row["path"] for row in result["callers"]}
    assert any("broken.py" in gap for gap in result["gaps"])


def workspace():
    return {
        "packages/lib/package.json": '{"name":"@demo/lib","exports":{".":"./src/index.ts"}}',
        "packages/lib/src/model.ts": "export type User = { id: string }\nexport const value = 1",
        "packages/lib/src/index.ts": "export type {\n  User as Member,\n} from './model.js'",
        "packages/lib/src/value.test.ts": "import {value} from './model.ts'\nif(value !== 1) throw Error()",
        "packages/ui/screen.tsx": "import type { Member as Row } from '@demo/lib'\nexport const user: Row = {id:'a'}",
        "packages/ui/screen.test.ts": "import * as api from '@demo/lib'\nconst value: api.Member = {id:'b'}",
        "packages/ui/mock.ts": "// import {Member} from '@demo/lib'\nconst label = 'Member'",
        "packages/ui/tsconfig.json": '{"compilerOptions":{"paths":{"@local/*":["../lib/src/*"]}}}',
        "packages/ui/helper.ts": "import type { User } from '@local/model'\nexport type { User as Customer }",
        "packages/ui/drawer.ts": "import type {Customer} from './helper'",
    }


def test_typescript_tracks_export_aliases_namespaces_path_aliases_and_test_consumers():
    files = workspace()
    result = load_zagrosi_module().impact.analyze(files, "packages/lib/src/model.ts", "User", [])
    rows = {row["path"]: row for row in result["callers"]}
    assert set(rows) == {"packages/lib/src/index.ts", "packages/ui/screen.tsx", "packages/ui/screen.test.ts",
                         "packages/ui/helper.ts", "packages/ui/drawer.ts"}
    assert rows["packages/ui/screen.test.ts"]["line"] == 2
    assert result["tests"] == ["packages/ui/screen.test.ts"]
    assert all(row["confidence"] == "static" for row in rows.values())


def test_cycles_and_ambiguous_matches_terminate_and_report_gaps():
    files = {"a.ts": "export const count = 0; export * from './b'",
             "b.ts": "export * from './a'",
             "lazy.ts": "const x = import('./b')",
             "other.ts": "import { count } from '@external/missing'"}
    result = load_zagrosi_module().impact.analyze(files, "a.ts", "count", [])
    uncertain = [row["path"] for row in result["callers"] if row["confidence"] == "uncertain"]
    assert "other.ts" in uncertain and "lazy.ts" in uncertain
    assert result["gaps"]


def test_direct_local_export_aliases_default_import_and_alias_false_positives():
    files = {"model.ts": "type User = string; export { User as Member }; export default function make() {}",
             "use.ts": "import create, {Member} from './model.js'",
             "fake.ts": """const example = "import {Member} from './model.js'";""",
             "generated.ts": "a" * 1_000_001}
    index = load_zagrosi_module().impact.Index(files, [])
    for name in ("User", "make"):
        result = index.analyze("model.ts", name)
        assert [item["path"] for item in result["callers"]] == ["use.ts"]
        assert any("generated.ts" in gap for gap in result["gaps"])


def test_a_name_is_read_wherever_a_statement_or_a_text_holds_it():
    files = {"model.ts": "/** All. */ export class Orders {}; export const marks = /['`]/, plain = clean(/[/\"]/g), load = 1;\nexport default async function save() {}\n",
             "page.ts": "import * as model from './model';\nconst text = `All\n  ${row({ sum: model?.load })}`;\nmodel.plain!.length;\n", "form.ts": "import put from './model';\n",
             "tour.ts": "import * as own from './model';\nconst title = `${name ? `${name}'s ${own.plain}` : 'Your'} tour`;\nown.marks;\nconst all = `${title ? `It's\n${own.Orders}` : \"{\"}`;\n"}
    module = load_zagrosi_module()
    assert module.module_names.exported(files["model.ts"]) == ["Orders", "marks", "plain", "load", "save"]
    index = module.impact.Index(files, [])
    used = {name: [(row["path"], row["line"]) for row in index.analyze("model.ts", name)["callers"]] for name in ("Orders", "marks", "plain", "load", "save")}
    assert used == {"Orders": [("tour.ts", 5)], "marks": [("tour.ts", 3)], "plain": [("page.ts", 4), ("tour.ts", 2)], "load": [("page.ts", 3)], "save": [("form.ts", 1)]}


def test_the_end_of_a_comment_that_never_ends_is_looked_for_once(monkeypatch):
    """Each look goes up to the end of the file, and a damaged one can hold thousands. What comes after the damage counts."""
    module, looks = load_zagrosi_module(), []
    names, settings, endless = module.module_names, module.script_paths._BESIDE_JSON, r"/\*[\s\S]*?\*/"
    assert [name for name, one in vars(names).items() if isinstance(one, re.Pattern) and endless in one.pattern] == []

    class Looks:
        pattern, real = names.SCRIPT.pattern, names.SCRIPT

        def finditer(self, *place):
            for found in self.real.finditer(*place):
                if found["open"] is not None:
                    looks.append(found.start())
                yield found

    monkeypatch.setattr(names, "SCRIPT", Looks())
    for text in ("/* " * 99, "const text = `${" + "/* " * 99 + "}`;", "export const a = 1 " + "/* " * 99):
        source = f"{text}\nimport {{ load }} from './a';\nexport const last = 1;\n"
        rows = module.impact.Index({"a.ts": "export const load = 1;\n", "b.ts": source}, []).importers("a.ts", ["load"])
        assert [(row["path"], row["line"], row["confidence"]) for row in rows] == [("b.ts", 2, "static")] and len(looks) == 1, text
        assert names.exported(source)[-1] == "last"
        looks.clear()
    for text in ("{" + "/* " * 99, '{"' + '\\"' * 99):  # Whatever stays open in settings takes the rest.
        assert [found.span() for found in settings.finditer(text)] == [(1, len(text))]


def test_templates_that_open_within_each_other_are_read_quickly():
    """Each could go on to the end of the file, as one that is damaged or made up."""
    started, files = time.process_time(), {"a.ts": "export const load = 1;\n", "b.ts": "`}${`x" * 16666 + "\nimport { load } from './a';\n"}
    rows = load_zagrosi_module().impact.Index(files, []).importers("a.ts", ["load"])
    assert [(row["path"], row["line"], row["confidence"]) for row in rows] == [("b.ts", 2, "static")]
    assert time.process_time() - started < 6  # Less than one second here, and 16 without the bound.


def test_a_long_file_is_gone_through_once():
    """Neither the lines before each value nor the names found so far are looked at again for the next one."""
    class Text(str):
        passed = 0

        def count(self, part, start=0, end=None):
            Text.passed += (len(self) if end is None else end) - start
            return super().count(part, start, end)

    class Name(str):
        asked = 0
        __hash__ = str.__hash__

        def __eq__(self, other):
            Name.asked += 1
            return super().__eq__(other)

    module, text = load_zagrosi_module(), Text("`" + "\n${money.shown}" * 500 + "`")
    assert [*module.module_names.inserted(text)] == [("money.shown", line) for line in range(1, 501)] and Text.passed <= len(text)
    uses, files = sorted(f"m{number}" for number in range(500)), {"a.ts": "export const m1 = 1;\n", "b.ts": "import * as a from './a';\n"}
    files["b.ts"] += "".join(f"a.{name};\n" for name in uses)
    assert module.impact.Index(files, []).importers("a.ts", map(Name, uses)) == [{"path": "b.ts", "line": 2, "uses": uses, "confidence": "static"}]
    assert Name.asked < 20 * len(uses)


def test_consumer_compilation_detects_removal_missed_by_library_check(tmp_path):
    compiler = ROOT / "tools/node_modules/typescript/bin/tsc"
    if not compiler.exists() or not shutil.which("node"):
        pytest.skip("Install tools dependencies to run the TypeScript consumer demonstration.")
    files = workspace()
    files["tsconfig.json"] = json.dumps({"compilerOptions": {
        "module": "esnext", "moduleResolution": "bundler", "noEmit": True,
        "paths": {"@demo/lib": ["./packages/lib/src/index.ts"]}}, "files": ["packages/ui/screen.tsx"]})
    for path, content in files.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(content)

    def compile_ui():
        return subprocess.run(["node", str(compiler), "-p", "."], cwd=tmp_path,
                              text=True, capture_output=True, timeout=30, check=False)

    assert compile_ui().returncode == 0
    impacted = load_zagrosi_module().impact.analyze(files, "packages/lib/src/model.ts", "User", [])
    assert any(row["path"] == "packages/ui/screen.tsx" for row in impacted["callers"])
    (tmp_path / "packages/lib/src/model.ts").write_text("export const value = 1")
    (tmp_path / "packages/lib/src/index.ts").write_text("export {value} from './model.js'")
    subprocess.run(["node", "--test", "packages/lib/src/value.test.ts"], cwd=tmp_path, timeout=30, check=True)
    failed = compile_ui()
    assert failed.returncode and "screen.tsx" in failed.stdout and "Member" in failed.stdout


def test_standard_library_import_is_not_a_project_caller():
    files = {"types_extra.py": "class Any: pass",
             "real.py": "from types_extra import Any",
             "noise.py": "from typing import Any",
             "ambiguous.py": "from missing_module import Any"}
    rows = load_zagrosi_module().impact.analyze(files, "types_extra.py", "Any", [])["callers"]
    assert {row["path"]: row["confidence"] for row in rows} == {"real.py": "static", "ambiguous.py": "uncertain"}


def test_a_module_of_a_folder_is_no_name_that_leads_nowhere():
    """Without an __init__.py in `routers`, only the module is here, and its importer uses nothing that it does not name."""
    files = {"app/utils.py": "def money(): return 1", "app/routers/items.py": "from utils import money", "app/main.py": "from routers import items"}
    rows = load_zagrosi_module().impact.analyze(files, "app/utils.py", "money", [])["callers"]
    assert [row["path"] for row in rows] == ["app/routers/items.py"]


def test_imports_are_found_in_every_block_as_a_whole_walk_finds_them():
    source = """import a
def one(x=lambda: 1):
    import b
    async def two():
        async with x as y:
            from c import d
        async for z in y:
            import e
        else:
            import f
class Three:
    from g import h
    try:
        import i
    except ImportError:
        import j
    else:
        import k
    finally:
        import l
match a:
    case [1, *_] if a:
        import m
    case _:
        while a:
            import n
        else:
            import o
if a:
    import p
elif one:
    with a:
        import q
else:
    import r
import s
"""
    tree = ast.parse(source)
    within = {node for scope in ast.walk(tree) if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) for node in ast.walk(scope)}
    walked = [(ast.dump(node), node.lineno, node not in within) for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
    assert len(walked) == 17 and walked == [(ast.dump(node), node.lineno, top) for node, top in load_zagrosi_module().module_names.imports(source)]
