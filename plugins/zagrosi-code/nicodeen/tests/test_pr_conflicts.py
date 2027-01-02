"""A merge held against both sides: what clashes, what a resolution lost, and that a good merge brings no finding."""

import base64
from collections import defaultdict
import json
import os
import random
import subprocess

import pytest

from forge_test_helpers import load_zagrosi_module, run_raw
from test_undo import git, write

BODY = "import os\n\n\ndef total_@(rows):\n    result_@ = sum(rows)\n    return result_@\n"  # `@` is the name of the file or folder.
OURS = "\n\ndef tax_@(value):\n    result_@ = value * RATE_@\n    return result_@\n"
THEIRS = "\n\ndef fee_@(value):\n    result_@ = value + FLAT_@\n    return result_@\n"
LAST = "    return result_@\n"


@pytest.fixture(scope="module")
def tool():
    return load_zagrosi_module().pr_conflicts


def own(files):
    """Files whose lines are found nowhere else, so that many cases can share one repository."""
    return {name: text.replace("@", name.split("/")[0].partition(".")[0]) if isinstance(text, str) else text for name, text in files.items()}


def commit(root, name, files, links=()):
    """Commit these files, without those whose text is None, and links to commits as a nested repository has them."""
    write(root, own({name: text for name, text in files.items() if text is not None}))
    for path in (path for path, text in files.items() if text is None):
        (root / path).unlink()
    git(root, "add", "-A")
    for path, linked in links:
        git(root, "update-index", "--add", "--cacheinfo", f"160000,{linked},{path}")
    git(root, "commit", "-qm", name, "--allow-empty")
    return git(root, "rev-parse", "HEAD").strip()


@pytest.fixture
def parted(tmp_path):
    """Two branches with a change each; `work` is checked out and `main` is to come in."""
    def build(ours, theirs, base):
        root = (tmp_path / "shop").resolve()
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        commit(root, "first", base)
        git(root, "switch", "-qc", "work")
        commit(root, "ours", ours)
        git(root, "switch", "-q", "main")
        commit(root, "theirs", theirs)
        git(root, "switch", "-q", "work")
        return root
    return build


@pytest.fixture
def clashing(parted):
    """Both sides added a function at the end of one file."""
    return parted({"shop.py": BODY + OURS}, {"shop.py": BODY + THEIRS}, {"shop.py": BODY})


def merge(root, files=None, how=("merge", "--no-edit", "main")):
    """Merge, and settle what clashes with these files."""
    try:
        git(root, *how)
    except subprocess.CalledProcessError:
        assert files is not None
    write(root, own(files or {}))


def git_version(root):
    return [int(part) for part in git(root, "version").split()[2].split(".")[:2]]


def told(report):
    """What is said of each file: the kind, the line and what it names."""
    rows = defaultdict(list)
    for found in report["findings"]:
        if "text" in found:
            rows[found["path"]].append((found["kind"], found["line"], found["text"]))
            continue
        parts = [(side["name"], kind, side[kind]) for side in found["sides"] for kind in ("gone", "back") if side[kind]]
        rows[found["path"]].append((found["kind"], found["line"], *parts, *((kind, found[kind]) for kind in ("dropped", "written") if found[kind])))
    return dict(rows)


def lines(text):
    return text.replace("@", "shop").splitlines()


SWITCH = "function run_@(kind) {{\n  switch (kind) {{\n{}  }}\n}}\n"
CASE = "    case '{0}_@':\n      {0}_@();\n      break;\n"
SPEC = "  it \"is {0} @\" do\n    expect(@).to be_{0}\n  end\n"
FACT = "    [Fact]\n    public void {0}_@() {{\n        Go(\"{0}_@\");\n    }}\n"
FIELDS = '[\n  {{\n    "name": "id_@",\n    "type": "text"\n  }},\n  {{\n{}    "type": "text"\n  }}\n]\n'
RULE = ".{0}-@ {{\n  color: {0};\n}}\n"
JOB = "\n\nclass {0}_@:\n    def __init__(self):\n        self.name = '{0}_@'\n\n    def run(self):\n        return self.name\n"
LOAD = "def run_@(path):\n    log_@(path)\n    data_@ = load(path)\n    save_@(data_@)\n"
GUARD = LOAD.replace("    data_@ = load(path)\n", "    if path.exists():\n        data_@ = load(path)\n")
CALL = "const a_@ = 1;\ncall_@(alpha, beta);\nconst z_@ = 2;\n"
STEP = "\n\ndef {0}_@(x):\n    step(x)\n    {0}(x)\n    step(x)\n"
CHAIN = "a1 = 1\na2 = 2\na3 = 3\na4 = 4\na5 = 5\na6 = 6\na7 = 7\na8 = 8\n"
PAGE = "\nGit writes this:\n\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> main\n"
UNREADABLE = "can't be read any more, though both sides' versions can: "
# A file, what stood there, what each side made of it, what the merge did, and what is said of that.
SETTLED = [
    # The last line of one of two blocks, though the other one has the same: Git shows it once, below its markers.
    ("function.py", BODY, BODY + OURS, BODY + THEIRS, BODY + OURS.replace(LAST, "") + THEIRS, [("lost", 11, ("work", "gone", ["    return result_function"]))]),
    ("switch.js", SWITCH.format(""), SWITCH.format(CASE.format("ours")), SWITCH.format(CASE.format("theirs")),
     SWITCH.format(CASE.format("ours").replace("      break;\n", "") + CASE.format("theirs")), [("lost", 5, ("work", "gone", ["      break;"]))]),
    ("shop_spec.rb", "describe @ do\nend\n", *(f"describe @ do\n{ours}{theirs}end\n" for ours, theirs in (
        (SPEC.format("open"), ""), ("", SPEC.format("shut")), (SPEC.format("open").replace("  end\n", ""), SPEC.format("shut")))),
     [("lost", 4, ("work", "gone", ["  end"]))]),
    ("shop.css", RULE.format("red"), *(RULE.format("red") + rules for rules in (
        RULE.format("blue"), RULE.format("green"), RULE.format("blue").replace("}\n", "") + RULE.format("green"))), [("broken", None, "1 } missing, or 1 { too many")]),
    # The first line of one of two blocks.
    ("Shop.cs", "class T {\n}\n", *(f"class T {{\n{ours}{theirs}}}\n" for ours, theirs in (
        (FACT.format("Ours"), ""), ("", FACT.format("Theirs")), (FACT.format("Ours"), FACT.format("Theirs").replace("    [Fact]\n", "")))),
     [("lost", 6, ("main", "gone", ["    [Fact]"]))]),
    # One side taken whole; what a side took out is back; and a line that neither side touched.
    ("whole.py", BODY, BODY + OURS, BODY + THEIRS, BODY + OURS,
     [("lost", 7, ("main", "gone", ["def fee_whole(value):", "    result_whole = value + FLAT_whole", "    return result_whole"]))]),
    ("back.py", BODY, BODY + OURS, "import os\n", BODY + OURS,
     [("lost", 2, ("main", "back", ["def total_back(rows):", "    result_back = sum(rows)", "    return result_back"]))]),
    ("neither.py", BODY, BODY + OURS, "import re\n" + BODY, "import re\n" + BODY.replace("import os\n", "") + OURS, [("lost", 1, ("dropped", ["import os"]))]),
    # What stands there too often: a function that both sides brought, both versions of one line, and a name in JSON.
    ("copied.py", BODY, BODY + OURS, OURS.lstrip() + "\n\n" + BODY, OURS.lstrip() + "\n\n" + BODY + OURS,
     [("twice", 1, "stands 2 times, though both sides meant one: lines 1, 14")]),
    ("settings.env", "PORT=3000\nHOST=x\n", "PORT=4000\nHOST=x\n", "PORT=5000\nHOST=x\n", "PORT=4000\nPORT=5000\nHOST=x\n",
     [("both", 1, "has both versions of a line that each side changed: lines 1 and 2")]),
    ("fields.json", '[\n  {\n    "name": "id_@",\n    "type": "text"\n  }\n]\n', *(
        FIELDS.format(names) for names in ('    "name": "tax_@",\n', '    "name": "fee_@",\n', '    "name": "tax_@",\n    "name": "fee_@",\n')),
     [("lost", 5, ("main", "gone", ['    "type": "text"'])), ("broken", None, UNREADABLE + "'name' stands twice in one object")]),
    ("package.json", '{\n  "a": 1\n}\n', *('{\n  "a": 1,\n%s}\n' % rest for rest in ('  "axios": 1\n', '  "lodash": 1\n', '  "axios": 1\n  "lodash": 1\n')),
     [("broken", None, UNREADABLE + "line 4: Expecting ',' delimiter")]),
    # What the merge wrote by itself: something new, a line that joins both, and one that joins them badly.
    ("debug.py", BODY, BODY + OURS, BODY + THEIRS, BODY + THEIRS + OURS + "DEBUG_@ = True\n", [("written", 7, ("written", ["DEBUG_debug = True"]))]),
    ("joined.py", BODY, *(BODY.replace("(rows):", f"({rows}):") for rows in ("rows, tax", "rows, fee", "rows, tax, fee")),
     [("joined", 4, ("work", "gone", ["def total_joined(rows, tax):"]), ("main", "gone", ["def total_joined(rows, fee):"]),
       ("written", ["def total_joined(rows, tax, fee):"]))]),
    ("halved.py", BODY, *(BODY.replace("sum(rows)", new) for new in ("sum(rows, 1)", "max(rows)", "sum(rows, 2)")),
     [("lost", 5, ("work", "gone", ["    result_halved = sum(rows, 1)"]), ("main", "gone", ["    result_halved = max(rows)"]),
       ("written", ["    result_halved = sum(rows, 2)"]))]),
    # One side only moved or formatted what the other changed. Settled well it brings no finding, and settled badly it does.
    ("indented.py", BODY, BODY + OURS, BODY + THEIRS, BODY + OURS + THEIRS.replace("\n    ", "\n  "), []),
    ("endings.py", BODY, BODY.replace("\n", "\r\n"), BODY.replace("sum(rows)", "sum(rows) + 1"), BODY.replace("sum(rows)", "sum(rows) + 1").replace("\n", "\r\n"), []),
    ("quotes.js", *(f"const a_@ = {a};\nconst b_@ = {b};\n" for a, b in (('"x"', '"y"'), ("'x'", "'y'"), ('"x"', '"why"'), ("'x'", "'why'"))), []),
    ("wrapped.js", CALL, *(CALL.replace("(alpha, beta)", new) for new in ("(\n  alpha,\n  beta,\n)", "(alpha, beta, gamma)", "(\n  alpha,\n  beta,\n  gamma,\n)")),
     [("joined", 2, ("main", "gone", ["call_wrapped(alpha, beta, gamma);"]), ("written", ["  gamma,"]))]),
    ("guard.py", LOAD, GUARD, LOAD.replace("(path)\n    save", "(path, 1)\n    save"), GUARD.replace("(path)\n    save", "(path, 1)\n    save"), []),
    ("unguarded.py", LOAD, GUARD, LOAD.replace("(path)\n    save", "(path, 1)\n    save"), GUARD,
     [("lost", 3, ("main", "gone", ["    data_unguarded = load(path, 1)"]))]),
    # Spaces count in a string, and not between two apostrophes.
    ("city.py", 'CITY_@ = "NewYork"\n', 'CITY_@ = "New York"\n', 'CITY_@ = "NewYork"\nTAX_@ = 1\n', 'CITY_@ = "NewYork"\nTAX_@ = 1\n',
     [("lost", 1, ("work", "gone", ['CITY_city = "New York"']), ("work", "back", ['CITY_city = "NewYork"']))]),
    ("table.md", "| It's @ | can't |\n| b | c |\n", "| It's @ | can't |\n| bb @   | c     |\n", "| It's @ | can't |\n| b | c |\n| longer @ | d |\n",
     "| It's @   | can't |\n| bb @     | c     |\n| longer @ | d     |\n", []),
    # Both kept: two classes with the same methods, and a page about conflict markers.
    ("jobs.py", "import os\n", *("import os\n" + jobs for jobs in (JOB.format("Mail"), JOB.format("Text"), JOB.format("Mail") + JOB.format("Text"))), []),
    # An import that both sides added counts once, wherever each of them put it.
    ("imports.py", "import os\n\nx = 1\n", "import json\nimport os\n\nx = 1\n", "import os\nimport json\n\nx = 1\n", "import json\nimport os\n\nx = 1\n", []),
    ("imported.py", "import os\n\nx = 1\n", "import json\nimport os\n\nx = 1\n", "import os\nimport json\n\nx = 1\n", "import json\nimport os\nimport json\n\nx = 1\n",
     [("twice", 1, "stands 2 times, though both sides meant one: lines 1, 3")]),
    # Equal lines: each of two functions lacks one, and of two that neither side touched one only moved.
    ("steps.py", BODY, BODY + STEP.format("tax"), BODY + STEP.format("fee"), BODY + STEP.format("tax").replace("(x):\n    step(x)", "(x):") + STEP.format("fee").replace("(x):\n    step(x)", "(x):"),
     [("lost", 10, ("work", "gone", ["    step(x)"]), ("main", "gone", ["    step(x)"]))]),
    ("log.py", "a_@()\nlog()\nb_@()\nlog()\nc_@()\n", "x_@()\na_@()\nlog()\nb_@()\nlog()\nc_@()\n", "a_@()\nlog()\nb_@()\nlog()\nc_@()\ny_@()\n",
     "x_@()\na_@()\nb_@()\nc_@()\nlog()\ny_@()\n", [("lost", 3, ("dropped", ["log()"]))]),
    # Changes that reach into each other are one place; and what both sides indented is lost all the same.
    ("chain.py", CHAIN, CHAIN.replace("a1 = 1\na2 = 2", "a1 = 10\na2 = 20").replace("a6 = 6\na7 = 7", "a6 = 60\na7 = 70"),
     *[CHAIN.replace("a2 = 2\na3 = 3\na4 = 4\na5 = 5\na6 = 6", "a2 = 200\na3 = 300\na4 = 400\na5 = 500\na6 = 600")] * 2,
     [("lost", 1, ("work", "gone", ["a1 = 10", "a2 = 20"]), ("work", "back", ["a1 = 1"]), ("work", "gone", ["a6 = 60", "a7 = 70"]), ("work", "back", ["a7 = 7"]))]),
    ("guards.py", LOAD, GUARD, GUARD.replace("exists", "is_file"), LOAD.replace("    data_@ = load(path)\n", ""),
     [("lost", 3, ("work", "gone", ["    if path.exists():", "        data_guards = load(path)"]), ("main", "gone", ["    if path.is_file():"]))]),
    ("markers.md", "A page\n", "A page\n" + PAGE, "A better page\n", "A better page\n" + PAGE, []),
]


def test_what_a_resolution_lost(parted, tool, monkeypatch):
    monkeypatch.setattr(tool, "SHOWN", 100)
    start, ours, theirs, now = ({row[0]: row[which] for row in SETTLED} for which in range(1, 5))
    root = parted(ours, theirs, start)
    merge(root, now)
    report = tool.check(root)
    assert told(report) == {row[0]: row[5] for row in SETTLED if row[5]} and report["state"] == "settled"
    lost = [finding for finding in report["findings"] if finding["kind"] == "lost"]
    assert report["wrote"] - report["kept"] == sum(side["lost"] for finding in lost for side in finding["sides"]) == 21
    # Once it is committed it still says so, and also when more work follows.
    git(root, "add", "-A")
    git(root, "commit", "-qm", "Merge branch 'main' into work")
    assert told(tool.check(root)) == told(report)
    commit(root, "later", {"other.py": "x = 1\n"})
    assert told(tool.check(root, commit="HEAD~1")) == told(report)


READ = "def read(*streams: str):\n    return streams\n"
MORE = READ.replace("str)", "str, root: Path)")
COUNTS = {"run_counts.py": READ, "storage.py": "def read(path):\n    return path\n"}
SPLIT = 'from . import {0} as _{0}\n\n\ndef split(ran):\n    return _{0}.read(ran["stdout"], ran["stderr"])\n'
FROM = "from .{0} import read\n\n\ndef split(ran):\n    return read(ran)\n"
LOG = {"log.py": "def log(stream):\n    return stream.read('a')\n"}
SUM = "def total_@(rows):\n    return sum(rows)\n"
KEPT = "\n\ndef one_@():\n    return 1\n\n\ndef two_@():\n    return 2\n"
JS = "export function read(a) {\n  return a;\n}\n"
RUBY = "module {0}\n  def self.read(a)\n    a\n  end\nend\n"
ORDER = "class Order_@{0}:\n    def __init__(self, rows{1}):\n        self.rows = rows\n"
BUY = "from shop import Order_@\n\nprint(\n    Order_@(\n        [1, 2]{0}\n    )\n)\n"
TS = "export class Order_@ {{\n  constructor(private rows: number[]{0}) {{\n  }}\n}}\n"
JAVA = "class Shop {{\n  static int total_@(int rows{0}) {{\n    return rows;\n  }}\n}}\n"
GO = "package shop\n\nfunc Total_@(rows []int{0}) int {{\n\treturn 1\n}}\n"
METHODS = "class Shop_@:\n    def {0}_order_@(self, x):\n        return x\n\n    def {0}(self, x):\n        return x\n"
HOOKS = "import {{\n  useEffect,\n{0}}} from 'react';\n\nuseEffect(() => {{}});\n\nexport function A() {{\n  return null;\n}}\n"
STEPS = "def run_@(rows{0}):\n    {1} = 3\n    a = 1\n    b = 2\n    return rows\n"
UTIL = "export const a = 1;\nexport const b = 2;\n"
PROSE = 'def run_@(rows):\n    """Look {0} in\n    rows, and no further."""\n    a = 1\n    b = 2\n    return rows\n'


def takes(new, given="[1], 2"):
    """A function whose parameters one side changed, and a call that the other side wrote."""
    return ({"shop.py": "def total_@(rows, digits):\n    return rows\n"}, {"shop.py": f"def total_@({new}):\n    return rows\n"},
            {"cart.py": f"import shop\n\nprint(shop.total_@({given}))\n"})


# A folder, what stood there, what one side made of it, what the other side brought, and the lead: its kind, its name and where that is used.
LEADS = [
    ("renamed", {"shop.py": SUM}, {"shop.py": SUM.replace("total", "sum")}, {"cart.py": "from shop import total_@\n\nprint(total_@([1]))\n"},
     "gone total_renamed cart.py:1 cart.py:3"),
    ("quoted", {"shop.py": SUM}, {"shop.py": "x = 1\n"}, {"cart.py": "# total_@(rows) was here\nprint('call total_@(rows)')\n"}, ""),
    ("beside", {"shop.py": SUM + KEPT}, {"shop.py": SUM.replace("total", "sum") + KEPT}, {"shop.py": SUM + KEPT + "\n\ndef three_@():\n    return total_@([1])\n"},
     "gone total_beside shop.py:14"),
    ("language", {"shop.py": SUM}, {"shop.py": "x = 1\n"}, {"cart.js": "total_@(1);\n"}, ""),
    # A name that several files define: the word before the dot or an import says which one is meant.
    ("module", COUNTS, {"run_counts.py": MORE}, {"split.py": SPLIT.format("run_counts")}, "changed read split.py:5"),
    ("other_module", COUNTS, {"run_counts.py": MORE}, {"split.py": SPLIT.format("storage")} | LOG, ""),
    ("module_gone", COUNTS, {"run_counts.py": "x = 1\n"}, {"split.py": SPLIT.format("run_counts")}, "gone read split.py:5"),
    ("other_module_gone", COUNTS, {"run_counts.py": "x = 1\n"}, {"split.py": SPLIT.format("storage")} | LOG, ""),
    ("imported", COUNTS, {"run_counts.py": MORE}, {"split.py": FROM.format("run_counts")}, "changed read split.py:5"),
    ("other_import", COUNTS, {"run_counts.py": MORE}, {"split.py": FROM.format("storage")}, ""),
    ("moved_name", COUNTS, {"run_counts.py": "x = 1\n", "counts.py": READ}, {"split.py": FROM.format("run_counts"), "new.py": FROM.format("counts")},
     "gone read split.py:1 split.py:5"),
    ("passed_on", COUNTS, {"run_counts.py": "from .counts import read\n", "counts.py": READ}, {"split.py": FROM.format("run_counts")}, ""),
    ("camel", {"runCounts.js": JS, "storage.js": JS}, {"runCounts.js": JS.replace("(a)", "(a, root)")},
     {"use.js": 'import * as runCounts from "./runCounts";\nimport * as storage from "./storage";\n\nstorage.read(1);\nrunCounts.read(1);\n'}, "changed read use.js:5"),
    ("pascal", {"run-counts.js": JS, "storage.js": JS}, {"run-counts.js": JS.replace("(a)", "(a, root)")},
     {"use.js": 'import RunCounts from "./run-counts";\n\nRunCounts.read(1);\n'}, "changed read use.js:3"),
    ("scoped", {"run_counts.rb": RUBY.format("RunCounts"), "storage.rb": RUBY.format("Storage")}, {"run_counts.rb": RUBY.format("RunCounts").replace("(a)", "(a, root)")},
     {"use.rb": "puts Storage.read(2)\nputs RunCounts::read(1)\n"}, "changed read use.rb:2"),
    ("barrel", {"shop/sum.ts": JS.replace("read", "total_@"), "shop/index.ts": "export { total_@ } from './sum';\n"},
     {"shop/sum.ts": JS.replace("read", "sum_@"), "shop/index.ts": "export { sum_@ } from './sum';\n"},
     {"use.ts": "import { total_@ } from './shop';\n\nexport const x = total_@(1);\n"}, "gone total_barrel use.ts:1 use.ts:3"),
    # Other parameters matter to a call that fails with them or hands a value to another one.
    ("required", *takes("rows, digits, currency"), "changed total_required cart.py:3"),
    ("optional", *takes("rows, digits, currency='EUR', *more, **others"), ""),
    ("keyword", *takes("rows, digits, *, currency"), "changed total_keyword cart.py:3"),
    ("optional_keyword", *takes("rows, digits, *, currency=None"), ""),
    ("fewer", *takes("rows"), "changed total_fewer cart.py:3"),
    ("swapped", *takes("digits, rows"), "changed total_swapped cart.py:3"),
    ("formatted", *takes("\n    rows: list[int],\n    digits: int,\n"), ""),
    ("other_word", *takes("rows, places"), ""),
    ("given_by_name", *takes("rows, places", "[1], digits=2"), "changed total_given_by_name cart.py:3"),
    ("made", {"shop.py": ORDER.format("", "")}, {"shop.py": ORDER.format("", ", currency")}, {"cart.py": BUY.format("")}, "changed Order_made cart.py:4"),
    ("made_right", {"shop.py": ORDER.format("", "")}, {"shop.py": ORDER.format("", ", currency")}, {"cart.py": BUY.format(", currency='EUR'")}, ""),
    ("base_class", {"shop.py": ORDER.format("(Base)", "")}, {"shop.py": ORDER.format("(Base, Mixin)", "")}, {"cart.py": BUY.format("")}, ""),
    ("typescript", {"order.ts": TS.format("")}, {"order.ts": TS.format(", private currency: string")},
     {"use.ts": "import { Order_@ } from './order';\n\nexport const x = new Order_@([1]);\n"}, "changed Order_typescript use.ts:3"),
    ("ruby", {"order.rb": "class Order_@\n  def initialize(rows)\n  end\nend\n"}, {"order.rb": "class Order_@\n  def initialize(rows, currency:)\n  end\nend\n"},
     {"use.rb": "puts Order_@.new([1])\n"}, "changed Order_ruby use.rb:1"),
    ("java", {"Shop.java": JAVA.format("")}, {"Shop.java": JAVA.format(", String currency")},
     {"Use.java": "class Use {\n  int x() {\n    return Shop.total_@(1);\n  }\n}\n"}, "changed total_java Use.java:3"),
    ("go", {"shop/shop.go": GO.format("")}, {"shop/shop.go": GO.format(", digits int")},
     {"cart.go": 'package cart\n\nimport "example.com/x/shop"\n\nfunc X() int {\n\treturn shop.Total_@(nil)\n}\n'}, "changed Total_go cart.go:6"),
    # A name that anybody could have says nothing by itself.
    ("method", {"shop.py": METHODS.format("open")}, {"shop.py": METHODS.format("start")}, {"use.py": "def go(shop):\n    shop.open(1)\n    return shop.open_order_@(1)\n"},
     "gone open_order_method use.py:3"),
    ("local", {"a.rb": "def names_@\n  1\nend\n"}, {"a.rb": "x = 1\n"}, {"b.rb": "names_@ = [1]\nputs names_@.first\nrows.each do |names_@|\n  puts(names_@)\nend\n"}, ""),
    ("builtin", {"a.py": "def filter(x):\n    return x\n"}, {"a.py": "x = 1\n"}, {"b.py": "import os\n\nprint(filter(None, os.environ))\n", "c.py": "print(filter(None, [1]))\n"}, ""),
    ("reopened", {"a.rb": "class Object\n  def blank_@\n  end\nend\n"}, {"a.rb": "x = 1\n"}, {"b.rb": "puts Object.new\n"}, ""),
    # What one side took out of a file that the other side uses there: an import, a variable, a parameter.
    ("import", {"a.py": "import json\nimport os\n" + KEPT}, {"a.py": "import os\n" + KEPT}, {"a.py": f"import json\nimport os\n{KEPT}\n\ndef dump_@(rows):\n    return json.dumps(rows)\n"},
     "gone json a.py:14"),
    ("import_quoted", {"a.py": "import json\nimport os\n" + KEPT}, {"a.py": "import os\n" + KEPT},
     {"a.py": f"import json\nimport os\n{KEPT}\n\ndef dump_@(rows):\n    return 'json.dumps(rows)'  # json.dumps(rows)\n"}, ""),
    ("import_part", {"a.tsx": HOOKS.format("  useState,\n")}, {"a.tsx": HOOKS.format("")},
     {"a.tsx": HOOKS.format("  useState,\n") + "\nexport function B() {\n  return useState(0);\n}\n"}, "gone useState a.tsx:13"),
    ("variable", {"a.py": STEPS.format("", "rate")}, {"a.py": STEPS.format("", "share")}, {"a.py": STEPS.format("", "rate").replace("    return", "    b = b * rate\n    return")},
     "gone rate a.py:5"),
    ("parameter", {"a.py": STEPS.format(", digits", "c")}, {"a.py": STEPS.format(", places", "c")},
     {"a.py": STEPS.format(", digits", "c").replace("    return", "    b = round(b, digits)\n    return")}, "gone digits a.py:5"),
    ("prose", {"a.py": PROSE.format("for it and each of its parents")}, {"a.py": PROSE.format("it up")},
     {"a.py": PROSE.format("for it and each of its parents").replace("return rows", "return rows and (a or each(b))")}, ""),
    # Files that moved, and files with one number.
    ("file", {"util.js": UTIL}, {"util.js": None, "lib/util.js": UTIL}, {"cart.js": "import { a } from './util';\n"}, "moved file/util.js cart.js:1"),
    ("library", {"compat/json.rb": "x = 1\n"}, {"compat/json.rb": None}, {"b.rb": "require 'json'\n"}, ""),
    ("number", {"0001_a.sql": "a\n"}, {"0002_b.sql": "b\n"}, {"0002_c.sql": "c\n"}, "number 0002 0002_c.sql:1"),
    ("date", {"2023-05-01-a.md": "a\n"}, {"2023-05-02-b.md": "b\n"}, {"2023-05-02-c.md": "c\n"}, ""),
    ("alembic", {"a.py": "revision = 'a'\n"}, {"b.py": "revision = 'b'\ndown_revision = '@'\n"}, {"c.py": "revision = 'c'\ndown_revision: str | None = '@'\n"},
     "after alembic c.py:1"),
]


def test_what_merges_cleanly_and_breaks(parted, tool, monkeypatch):
    monkeypatch.setattr(tool, "SHOWN", 100)
    start, ours, theirs = ({f"{row[0]}/{name}": text for row in LEADS for name, text in row[which].items()} for which in range(1, 4))
    root = parted(ours, theirs, start)
    expected = {row[0]: row[4] for row in LEADS if row[4]}

    def leads(report):
        found = defaultdict(list)
        for lead in report["leads"]:
            found[lead["used_at"][0].split("/")[0]].append(" ".join([lead["kind"], lead["name"], *(at.split("/", 1)[1] for at in lead["used_at"])]))
        return {folder: "; ".join(rows) for folder, rows in found.items()}

    report = tool.check(root, "main")
    assert leads(report) == expected and not report["clashes"] and report["next_action"].startswith("Run `git merge --no-commit main`")
    assert {(lead["by"], lead["used_by"]) for lead in report["leads"]} == {("work", "main")}
    merge(root)
    report = tool.check(root)
    assert leads(report).keys() == expected.keys() and not report["findings"]
    # Each goes as soon as the other side's line fits what is there now.
    write(root, own({"renamed/cart.py": "from shop import sum_@\n\nprint(sum_@([1]))\n", "module/split.py": SPLIT.format("run_counts").replace('"])', '"], root=ran)'),
                     "import/a.py": "import os\n", "file/cart.js": "import { a } from './lib/util';\n"}))
    git(root, "mv", "number/0002_c.sql", "number/0003_c.sql")
    assert expected.keys() - leads(tool.check(root)).keys() == {"renamed", "module", "import", "file", "number"}


def test_before_the_merge_it_shows_both_sides_whole(clashing, tool):
    before = [git(clashing, *command) for command in (("show-ref",), ("status", "--porcelain"), ("ls-files", "--stage"), ("count-objects", "-v"))]
    report = tool.check(clashing, "main")
    [clash] = report["clashes"]
    assert report["state"] == "planned" and (clash["path"], clash["line"], clash["before"]) == ("shop.py", 7, [])
    # Git's usual view shows `return result` once, below the markers.
    assert [(side["name"], side["lines"], [line.split(" ", 1)[1] for line in side["commits"]]) for side in clash["sides"]] == [
        ("work", lines(OURS), ["ours"]), ("main", lines(THEIRS), ["theirs"])]
    # Nothing is written, not even an object that no one needs.
    assert before == [git(clashing, *command) for command in (("show-ref",), ("status", "--porcelain"), ("ls-files", "--stage"), ("count-objects", "-v"))]
    # While the markers stand it shows the same, by the lines of the file on disk, which Git writes with CRLF on Windows.
    git(clashing, "config", "core.autocrlf", "true")
    merge(clashing, {})
    assert b"=======\r\n" in (clashing / "shop.py").read_bytes()
    report = tool.check(clashing)
    [there] = report["clashes"]
    assert report["state"] == "open" and there["line"] == 9 and there["sides"] == clash["sides"] and not report["findings"]
    assert "still clashes or holds conflict markers" in report["next_action"]
    for mark in ("=======", "||||||| 1234567", ">>>>>>> main"):  # One that was forgotten.
        write(clashing, own({"shop.py": BODY + OURS + mark + "\n" + THEIRS}))
        report = tool.check(clashing)
        assert report["state"] == "open" and report["markers"] == ["shop.py:12"] and not report["clashes"]


def test_clashes_that_are_not_about_lines(parted, tool):
    """A file that one side deleted, or that has no lines: both sides' commits say why."""
    root = parted({"shop.py": None, "logo.png": b"\0b"}, {"shop.py": BODY + THEIRS, "logo.png": b"\0c"}, {"shop.py": BODY, "logo.png": b"\0a"})
    said = {"shop.py": "CONFLICT (modify/delete): shop.py deleted in work and modified in main. Version main of shop.py left in tree.",
            "logo.png": "Both sides changed it, and it has no lines to merge, so only one version can stay."}

    def clashes(report):
        assert all([line.split(" ", 1)[1] for side in clash["sides"] for line in side["commits"]] == ["ours", "theirs"] for clash in report["clashes"])
        return {clash["path"]: clash["text"] for clash in report["clashes"]}

    assert clashes(tool.check(root, "main")) == said
    merge(root, {})
    report = tool.check(root)
    assert clashes(report) == said and report["state"] == "open"
    git(root, "rm", "-qf", "shop.py")
    report = tool.check(root)
    assert list(clashes(report)) == report["not_added"] == ["logo.png"] and report["state"] == "open"
    git(root, "add", "logo.png")
    report = tool.check(root)
    assert not clashes(report) and report["state"] == "settled"
    assert told(report) == {"shop.py": [("lost", None, ("main", "gone", lines(THEIRS)[2:]))],
                            "logo.png": [("file", None, "both sides changed it, and the version from main is out")]}


@pytest.mark.parametrize("how", (("merge", "main"), ("merge", "main~0"), ("cherry-pick", "main")), ids=("a branch", "a commit", "one commit carried over"))
def test_a_file_that_git_moves_out_of_the_way_goes_by_the_name_that_it_has(parted, tool, how):
    root = parted({"x/in.txt": "1\n"}, {"x": "2\n"}, {"k.txt": "k\n"})
    merge(root, {}, how=[git(root, "rev-parse", word).strip() if "~" in word else word for word in how])
    if how[0] == "cherry-pick" and git_version(root) < [2, 40]:
        pytest.skip("this Git can't try to carry a commit over")
    [there] = [path.name for path in root.glob("x~*")]
    report = tool.check(root)
    [clash] = report["clashes"]
    assert report["state"] == "open" and clash["path"] == there and f"; moving it to {there} instead." in clash["text"] and report["not_added"] == [there]
    assert [[line.split(" ", 1)[1] for line in side["commits"]] for side in clash["sides"]] == [["ours"], ["theirs"]]


def test_a_merge_goes_by_the_attributes_that_it_began_with(parted, tool):
    root = parted({"shop.py": BODY + OURS}, {"shop.py": BODY + THEIRS, ".gitattributes": "shop.py -merge\n"}, {"shop.py": BODY})
    merge(root, {})
    [clash, *rest] = tool.check(root)["clashes"]
    if rest and git_version(root) < [2, 43]:
        pytest.skip("This Git reads them from the files on disk alone.")
    assert not rest and clash["line"] == 9 and not clash["text"]


@pytest.mark.skipif(os.name == "nt", reason="Windows has no such names")
@pytest.mark.parametrize("name", ("a\\b.py", "a\tb.py", 'a"b.py', "\\x41.py"))
def test_names_that_git_prints_in_quotes(parted, tool, name):
    root = parted({name: BODY + OURS}, {name: BODY + THEIRS}, {name: BODY})
    merge(root, {})
    report = tool.check(root)
    assert [(clash["path"], clash["line"]) for clash in report["clashes"]] == [(name, 9)] and not report["markers"]
    write(root, own({name: BODY + OURS + THEIRS.replace(LAST, "")}))
    report = tool.check(root)
    assert [(finding["path"], finding["kind"]) for finding in report["findings"]] == [(name, "lost")] and report["not_added"] == [name]


def test_changes_that_no_line_shows(parted, tool):
    """What a merge drops of a file without lines, of a mode and of a name: Git shows no line of it."""
    root = parted({"note.md": "ours\n"}, {}, {"note.md": "x\n", "logo.png": b"\0a", "old.png": b"\0a", "run.sh": "echo\n", "shop.py": BODY})
    [first, second] = (git(root, "rev-parse", name).strip() for name in ("main", "work"))
    git(root, "switch", "-q", "main")
    git(root, "mv", "shop.py", "store.py")
    git(root, "update-index", "--chmod=+x", "run.sh")
    git(root, "commit", "-qm", "names and modes")
    git(root, "reset", "-q", "--hard")
    commit(root, "files", {"logo.png": b"\0b", "new.png": b"\0n", "pkg/__init__.py": "", "old.png": None}, links=[("lib", first)])
    git(root, "switch", "-q", "work")
    merge(root)
    assert not tool.check(root)["findings"]
    git(root, "mv", "store.py", "shop.py")
    git(root, "update-index", "--chmod=-x", "run.sh")
    git(root, "rm", "-qf", "new.png", "pkg/__init__.py")
    git(root, "checkout", "-q", "HEAD~1", "--", "logo.png", "old.png")
    git(root, "update-index", "--cacheinfo", f"160000,{second},lib")
    git(root, "commit", "-q", "--amend", "--no-edit")
    git(root, "reset", "-q", "--hard")
    git(root, "config", "diff.ignoreSubmodules", "all")
    assert told(tool.check(root)) == {path: [("file", None, f"main {text}")] for path, text in {
        "lib": "changed it, and the result has another version", "logo.png": "changed it, and the result has another version", "new.png": "added it, and it is gone",
        "old.png": "had deleted it, and it is back", "pkg/__init__.py": "added it, and it is gone", "run.sh": "made it executable, and it is not",
        "shop.py": "had renamed it to store.py, and it has its old name"}.items()}


@pytest.mark.parametrize("how, clash", [("--no-commit", False), ("--no-commit", True), ("--squash", False)])
def test_a_nested_repository_that_goes_back(parted, tool, how, clash):
    """A merge leaves the old commit checked out, and `git add -A` then puts it into the merge, also where a setting hides that."""
    root = parted({"note.md": "y\n"} if clash else {}, {"note.md": "z\n"}, {"note.md": "x\n"})
    git(root, "config", "diff.ignoreSubmodules", "all")
    [old, new] = (git(root, "rev-parse", name).strip() for name in ("main~1", "main"))
    for branch, linked in (("main", new), ("work", old)):
        git(root, "switch", "-q", branch)
        commit(root, "link", {}, links=[("lib", linked)] if branch == "main" else [])
    merge(root, {"note.md": "y\nz\n"} if clash else None, how=("merge", "-q", how, "main"))
    assert not tool.check(root)["findings"]
    git(root, "update-index", "--cacheinfo", f"160000,{old},lib")
    assert told(tool.check(root)) == {"lib": [("file", None, "main changed it, and the result has another version")]}


def test_the_commit_takes_each_file_as_it_was_added(parted, tool):
    """A repair that only stands on disk is not in it, and neither is an edit of a file that no side touched."""
    root = parted({"shop.py": BODY + OURS}, {"shop.py": BODY + THEIRS}, {"shop.py": BODY, "note.md": "x\n"})
    whole, lost = BODY + OURS + THEIRS, {"shop.py": [("lost", 7, ("main", "gone", lines(THEIRS)[2:]))]}
    merge(root, {"shop.py": whole})
    for added, now, found, state, step in (
            (None, whole, {}, "settled", "`git add` what is not added yet"), (whole, whole, {}, "settled", "Nothing is lost."),
            (BODY + OURS, whole, lost, "settled", "`git add` what is not added yet"), (BODY + OURS, BODY + OURS, lost, "settled", "Go through the list"),
            (BODY + OURS + "=======\n" + THEIRS, whole, {}, "open", "Settle what still clashes")):
        if added:
            write(root, own({"shop.py": added}))
            git(root, "add", "shop.py")
            write(root, {"note.md": "y\n"})
        write(root, own({"shop.py": now}))
        report = tool.check(root)
        assert (told(report), report["state"], report["not_added"], report["strays"]) == (found, state, [] if added == now else ["shop.py"], [])
        assert report["next_action"].startswith(step) and report.get("unknown") == (["note.md"] if found else None)


def test_nobody_is_told_to_add_what_still_holds_markers(clashing, tool):
    """What was added may be whole while the file on disk is not."""
    merge(clashing, {"shop.py": BODY + OURS + THEIRS})
    git(clashing, "add", "shop.py")
    write(clashing, own({"shop.py": f"{BODY}<<<<<<< HEAD\n{OURS}=======\n{THEIRS}>>>>>>> main\n"}))
    report = tool.check(clashing)
    assert report["state"] == "open" and [clash["path"] for clash in report["clashes"]] == ["shop.py"]
    assert report["next_action"].startswith("Settle what still clashes")


def test_work_after_the_merge(clashing, tool):
    """The merge is judged as it was committed. What is put right since then is no news, and what isn't has moved to another line."""
    merge(clashing, {"shop.py": BODY + OURS.replace(LAST, "") + THEIRS})
    git(clashing, "add", "-A")
    git(clashing, "commit", "-qm", "Merge branch 'main' into work")
    assert told(tool.check(clashing)) == {"shop.py": [("lost", 11, ("work", "gone", ["    return result_shop"]))]}
    commit(clashing, "more", {"shop.py": "import re\n" + BODY + OURS.replace(LAST, "") + THEIRS})
    assert told(tool.check(clashing)) == {"shop.py": [("lost", 12, ("work", "gone", ["    return result_shop"]))]}
    commit(clashing, "right", {"shop.py": BODY.replace("sum(rows)", "sum(rows) or 0") + OURS + THEIRS})
    report = tool.check(clashing)
    assert not report["findings"] and report["next_action"].startswith("Nothing is lost.") and [side["name"] for side in report["sides"]] == ["work", "main"]
    # Another branch's merge is judged by its commit alone.
    git(clashing, "switch", "-q", "main")
    assert len(told(tool.check(clashing, commit="work~2"))) == 1


def test_lines_in_another_file(clashing, parted, tool):
    """What a merge tool leaves beside a file holds both sides' lines, which are lost all the same."""
    merge(clashing, {"shop.py": BODY + OURS, "shop.py.orig": BODY + OURS + THEIRS, "theirs/shop.py": BODY + THEIRS})
    lost = {"shop.py": [("lost", 7, ("main", "gone", lines(THEIRS)[2:]))]}
    report = tool.check(clashing)
    assert told(report) == lost and report["unknown"] == ["shop.py.orig", "theirs/"] and not report["strays"]
    git(clashing, "add", "-A")
    report = tool.check(clashing)
    assert told(report) == lost and report["strays"] == ["shop.py.orig", "theirs/shop.py"] and not report["unknown"]


def test_code_that_moved_to_another_file_is_not_lost(parted, tool):
    """One side took a function to a file of its own, and the other changed it where it stood."""
    root = parted({"money.py": SUM, "shop.py": "import os\n"}, {"shop.py": "import os\n" + SUM.replace("sum(rows)", "sum(rows) + shipping(rows)").replace("@", "money")},
                  {"shop.py": "import os\n" + SUM.replace("@", "money")})
    merge(root, {"shop.py": "import os\n", "money.py": SUM.replace("sum(rows)", "sum(rows) + shipping(rows)")})
    assert not tool.check(root)["findings"]
    write(root, own({"money.py": SUM}))
    assert told(tool.check(root)) == {"shop.py": [("lost", 2, ("main", "gone", ["    return sum(rows) + shipping(rows)"]))]}


def test_files_that_a_tool_writes(parted, tool):
    lock = "".join(f'"part-{number}": "1.0.{number}"\n' for number in range(9))
    root = parted(*({"package-lock.json": lock.replace("1.0.4", f"1.{number}.4")} for number in (1, 2)), {"package-lock.json": lock})
    report = tool.check(root, "main")
    assert report["generated"] == report["clashing"] == ["package-lock.json"]
    clash, = report["clashes"]
    assert clash["text"] == "CONFLICT (content): Merge conflict in package-lock.json" and not any(side["lines"] for side in clash["sides"])
    merge(root, {"package-lock.json": lock})
    report = tool.check(root)
    assert not report["findings"] and report["wrote"] == 0 and "a tool writes them" in "\n".join(tool._text(report))


@pytest.mark.parametrize("beside", ["src/vendor/notes.txt", "src/vendor/modules.txt"])
def test_a_folder_that_only_sounds_like_a_tools(parted, tool, beside):
    """People's own code in `vendor` is merged like any other. What a package manager put there is made anew."""
    file, made = "src/vendor/pay.py", beside.endswith("modules.txt")
    root = parted({file: SUM + "tax = 1\n"}, {file: SUM + "fee = 2\n"}, {file: SUM, beside: ""})
    assert tool.check(root, "main")["generated"] == [file] * made
    merge(root, {file: SUM + "tax = 1\n"})
    assert told(tool.check(root)) == ({} if made else {file: [("lost", 3, ("main", "gone", ["fee = 2"]))]})


def test_an_import_of_a_file_that_moved_within_such_a_folder(parted, tool):
    root = parted({"shop/out/store.py": None, "shop/out/shelf.py": SUM}, {"app.py": "from shop.out.store import total\n"}, {"shop/out/store.py": SUM})
    assert [(lead["kind"], lead["name"], lead["used_at"]) for lead in tool.check(root, "main")["leads"]] == [("moved", "shop/out/store.py", ["app.py:1"])]


def test_a_file_that_goes_by_another_name(parted, tool):
    """Renamed by one side and changed by the other; renamed by both; and two migrations, of which one got the next number."""
    longer, table = BODY + KEPT, "create table fee_@;\nalter table fee_@ add a;\nselect 7;\n"
    root = parted({"a.py": None, "a/shop.py": longer, "b.py": None, "b/ours.py": longer.replace("return 1", "return 3"), "c.py": None, "c/shop.py": BODY,
                   "db/0007_tax.sql": "select tax_@;\n"},
                  {"a.py": longer.replace("sum(rows)", "sum(rows, 1)"), "b.py": None, "b/theirs.py": longer.replace("return 2", "return 4"), "c.py": OURS * 3 + THEIRS * 3,
                   "db/0007_fee.sql": table, "logo.png": b"\0a"},
                  {"a.py": longer, "b.py": longer, "c.py": BODY})
    assert [clash["path"] for clash in tool.check(root, "main")["clashes"]] == ["b.py"]
    merge(root, {})
    git(root, "rm", "-q", "--cached", "b.py")
    (root / "b/theirs.py").unlink()
    git(root, "mv", "db/0007_fee.sql", "db/0008_fee.sql")
    (root / "img").mkdir()
    git(root, "mv", "logo.png", "img/logo.png")
    write(root, own({"b/ours.py": longer.replace("return 1", "return 3").replace("return 2", "return 4")}))
    git(root, "add", "-A")
    report = tool.check(root)
    assert not report["findings"] and not report["leads"] and not report["strays"]
    write(root, own({"a/shop.py": longer, "db/0008_fee.sql": table.replace("7", "8")}))
    git(root, "add", "-A")
    assert told(tool.check(root)) == {
        "a/shop.py": [("lost", 5, ("main", "gone", ["    result_a = sum(rows, 1)"]), ("main", "back", ["    result_a = sum(rows)"]))],
        "db/0008_fee.sql": [("lost", 3, ("main", "gone", ["select 7;"]), ("written", ["select 8;"]))]}


def test_nobody_undid_what_git_made_of_other_names(parted, tool):
    """It takes no file that still is there for one that moved."""
    shop = parted({"a.png": b"\0b", "b.png": None, "n.png": b"\0a"}, {"a.png": None, "m.png": b"\0a"}, {"a.png": b"\0a", "b.png": b"\0b"})
    merge(shop)
    assert not (report := tool.check(shop))["findings"] and not report["strays"]


def test_one_empty_file_is_not_another_one(parted, tool):
    """Git's merge doesn't take the new one for the old one, which our side took away as well."""
    shop = parted({"old/__init__.py": None}, {"old/__init__.py": None, "new/__init__.py": ""}, {"old/__init__.py": "", "shop.py": BODY})
    merge(shop, {"new/__init__.py": BODY}, how=("merge", "--no-commit", "main"))
    git(shop, "add", "-A")
    assert told(tool.check(shop))["new/__init__.py"][0] == ("file", None, "main changed it, and the result has another version")
    git(shop, "rm", "-qf", "new/__init__.py")
    assert told(tool.check(shop)) == {"new/__init__.py": [("file", None, "main added it, and it is gone")]}


def test_what_comes_in_by_its_name(clashing, tool):
    """Another branch on the same commit, before it in the alphabet, is no name for what was merged."""
    git(clashing, "branch", "another", "main")
    full = git(clashing, "rev-parse", "main").strip()
    for how, name in ((("main",), "main"), (("another",), "another"), ((full,), full[:12]), (("-m", "take it in", "another"), "main"), (("--squash", "another"), "main")):
        merge(clashing, {}, how=("merge", *how))
        assert [side["name"] for side in tool.check(clashing)["sides"]] == ["work", name]
        git(clashing, "reset", "-q", "--hard")
    merge(clashing, {"shop.py": BODY + OURS + THEIRS}, how=("merge", "-m", "take it in", "another"))
    git(clashing, "commit", "-qam", "take it in")
    assert [side["name"] for side in tool.check(clashing)["sides"]] == ["work", "main"]
    git(clashing, "reset", "-q", "--soft", "HEAD~1")
    git(clashing, "commit", "-qm", "all of it")
    assert [side["name"] for side in tool.check(clashing, "another", "HEAD")["sides"]] == ["work", "another"]


def test_a_squashed_merge(clashing, tool):
    merge(clashing, {}, how=("merge", "--squash", "main"))
    assert [side["name"] for side in tool.check(clashing)["sides"]] == ["work", "main"]
    lost = {"shop.py": [("lost", 11, ("work", "gone", ["    return result_shop"]))]}
    write(clashing, own({"shop.py": BODY + OURS.replace(LAST, "") + THEIRS}))
    assert told(tool.check(clashing)) == lost
    git(clashing, "add", "-A")
    git(clashing, "commit", "-qm", "all of main")
    assert told(tool.check(clashing, "main", "HEAD")) == lost
    with pytest.raises(ValueError, match="is no merge of two branches. If it is a squashed one, name the branch it took in with --base."):
        tool.check(clashing, commit="HEAD")


def test_sides_that_took_each_other_in_before(parted, tool):
    """Two places where the sides part: what one of them took back out is not lost when it stays out."""
    page = "".join(f"line {number}\n" for number in range(30))
    root = parted({"a.txt": page.replace("line 5\n", "ours\n")}, {"a.txt": page.replace("line 25\n", "theirs\n")}, {"a.txt": page})
    ours, theirs = (git(root, "rev-parse", name).strip() for name in ("work", "main"))
    for branch, other, change in (("main", ours, ("line 15\n", "more\n")), ("work", theirs, ("theirs\n", "line 25\n"))):
        git(root, "switch", "-q", branch)
        git(root, "merge", "-q", "--no-edit", other)
        commit(root, "after", {"a.txt": (root / "a.txt").read_text(encoding="utf-8").replace(*change)})
    assert len(git(root, "merge-base", "--all", "work", "main").split()) == 2
    merge(root)
    report = tool.check(root)
    assert not report["findings"] and report["kept"] == report["wrote"] == 2


def test_sides_that_took_in_a_folder_that_moved(parted, tool):
    """Where Git joins two places where the sides part, it moves no file after its folder. So this file is where one side brought it, and stays there."""
    root = parted({"old/a.txt": None, "new/a.txt": "a = 1\n"}, {"old/n.txt": "b = 1\n"}, {"old/a.txt": "a = 1\n"})
    tips = [git(root, "rev-parse", name).strip() for name in ("work", "main")]
    for branch, other, follows in (("main", tips[0], "false"), ("work", tips[1], "true")):
        git(root, "switch", "-q", branch)
        git(root, "-c", f"merge.directoryRenames={follows}", "merge", "-q", "--no-edit", other)
    commit(root, "in the way", {"third/n.txt": "c = 1\n"})
    git(root, "switch", "-q", "main")
    commit(root, "again", {"new/a.txt": None, "third/a.txt": "a = 1\n"})
    git(root, "switch", "-q", "work")
    assert (root / "new/n.txt").is_file() and tool.check(root, "main")["clashing"] == ["third/n.txt", "new/n.txt"]
    merge(root, {})
    assert [(finding["path"], finding["quoted"]) for finding in tool.check(root)["findings"]] == [("third/n.txt", ["new/n.txt"])]


def test_a_rebase_from_its_first_stop_to_its_end(clashing, tool):
    old = commit(clashing, "more", {"shop.py": BODY + OURS.replace("RATE", "RATE * 2")})
    merge(clashing, {}, how=("rebase", "main"))
    report = tool.check(clashing)
    onto, first = (git(clashing, "rev-parse", name).strip()[:12] for name in ("main", f"{old}~1"))
    assert report["state"] == "open" and [side["name"] for side in report["sides"]] == [f"what it goes onto ({onto})", f"{first} ours"]
    lost = [("lost", 16, ("work before", "gone", ["    return result_shop"]))]
    for text in (OURS, OURS.replace("RATE", "RATE * 2")):  # The second stop starts from what the first one made, and says nothing of it.
        write(clashing, own({"shop.py": BODY + THEIRS + text.replace(LAST, "")}))
        assert [kind for kind, *_ in told(tool.check(clashing)).get("shop.py", [])] == ["lost"] * (text == OURS)
        git(clashing, "add", "-A")
        merge(clashing, {}, how=("-c", "core.editor=true", "rebase", "--continue"))
    assert not git(clashing, "status", "--porcelain")
    for before in (old, "ORIG_HEAD", "work@{1}"):
        assert told(tool.check(clashing, before=before)) == {"shop.py": lost}
    with pytest.raises(ValueError, match="work already holds all of main, and no merge is on this branch. After a rebase, name .* with --before"):
        tool.check(clashing, "main")


@pytest.mark.parametrize("how, sides", [(("cherry-pick", "main"), ["work", "theirs"]), (("revert", "--no-edit", "HEAD~1"), ["work", "the revert of"])])
def test_a_commit_that_is_carried_over(clashing, tool, how, sides):
    if how[0] == "revert":
        commit(clashing, "more", {"shop.py": BODY + OURS.replace("RATE", "RATE * 2")})
    merge(clashing, {}, how=how)
    write(clashing, own({"shop.py": BODY + OURS}))
    report = tool.check(clashing)
    assert all(part in side["name"] for part, side in zip(sides, report["sides"])) and [kind for kind, *_ in told(report)["shop.py"]] == ["lost"]


def test_a_commit_carried_over_brings_nothing_else_along(parted, tool, tmp_path):
    """The other changes of its branch take no part, whatever the project's folder is called."""
    root = parted({"shop.py": BODY + OURS, "notes.txt": "ours\n"}, {"notes.txt": "theirs\n"}, {"shop.py": BODY, "notes.txt": "first\n"})
    root = root.rename(tmp_path / "Läden")
    git(root, "switch", "-q", "main")
    commit(root, "fee", {"shop.py": BODY + THEIRS})
    git(root, "switch", "-q", "work")
    assert [clash["path"] for clash in tool.check(root, "main")["clashes"]] == ["notes.txt", "shop.py"]
    merge(root, {}, how=("cherry-pick", "main"))
    assert [clash["path"] for clash in tool.check(root)["clashes"]] == ["shop.py"]


def test_a_commit_carried_over_does_not_stop_over_what_came_before_it(parted, tool):
    """The folder that went two ways before it stays out of it."""
    root = parted({"old/n.py": "n = 1\n", "k.py": "k = 1\n"}, {"old/a.py": None, "old/b.py": None, "one/a.py": CHAIN, "two/b.py": CHAIN.replace("a", "b")},
                  {"old/a.py": CHAIN, "old/b.py": CHAIN.replace("a", "b"), "k.py": "k = 0\n"})
    git(root, "switch", "-q", "main")
    commit(root, "then", {"k.py": "k = 2\n"})
    git(root, "switch", "-q", "work")
    assert tool.check(root, "main")["clashing"] == ["k.py", "old"]
    merge(root, {}, how=("cherry-pick", "main"))
    report = tool.check(root)
    assert [clash["path"] for clash in report["clashes"]] == ["k.py"] and not report["findings"]


def test_sides_that_share_no_history(clashing, tool):
    """Before their merge that is an error. Whoever told Git to merge them all the same is told what of each is there."""
    git(clashing, "switch", "-q", "--orphan", "other")
    commit(clashing, "elsewhere", {"shop.py": BODY + THEIRS, "logo.png": b"\0b"})
    git(clashing, "switch", "-q", "work")
    commit(clashing, "ours", {"logo.png": b"\0a"})
    with pytest.raises(ValueError, match="work and other share no history"):
        tool.check(clashing, "other")
    with pytest.raises(ValueError, match="work before and other share no history"):
        tool.check(clashing, "other", before="HEAD~1")
    merge(clashing, {}, how=("merge", "--allow-unrelated-histories", "other"))
    report = tool.check(clashing)
    assert [(clash["path"], [side["commits"][0].split(" ", 1)[1] for side in clash["sides"]]) for clash in report["clashes"]] == [
        ("logo.png", ["ours", "elsewhere"]), ("shop.py", ["ours", "elsewhere"])]
    write(clashing, own({"shop.py": BODY + OURS}))
    git(clashing, "add", "-A")
    git(clashing, "commit", "-qm", "together")
    assert [kind for kind, *_ in told(tool.check(clashing, commit="HEAD"))["shop.py"]] == ["lost"]


def test_settings_change_nothing(parted, tool, tmp_path, monkeypatch):
    """What people set for their own eyes, or for Git's own merges."""
    root = parted({"grüße 1.py": BODY + OURS, "a.py": None, "b.py": BODY.replace("@", "a")}, {"grüße 1.py": BODY + THEIRS, "a.py": BODY.replace("sum(", "max(")},
                  {"grüße 1.py": BODY, "a.py": BODY})
    plain = tool.check(root, "main")
    assert [clash["path"] for clash in plain["clashes"]] == ["grüße 1.py"]
    settings = tmp_path / "gitconfig"
    settings.write_text("\n".join(f"[{name.rpartition('.')[0]}]\n\t{name.rpartition('.')[2]} = {value}" for name, value in {
        "merge.conflictStyle": "zdiff3", "merge.renormalize": "true", "rerere.enabled": "true", "core.quotePath": "true", "color.ui": "always",
        "diff.noprefix": "true", "diff.mnemonicPrefix": "true", "diff.context": "9", "diff.interHunkContext": "9", "diff.external": "false",
        "diff.algorithm": "histogram", "diff.suppressBlankEmpty": "true", "diff.ignoreSubmodules": "all", "log.showSignature": "true", "log.date": "relative",
        "log.decorate": "full", "status.short": "true", "grep.lineNumber": "true", "grep.column": "true", "grep.fullName": "true"}.items()), encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_DIFF_OPTS", "--unified=9")
    monkeypatch.setenv("GIT_DIR", str(tmp_path))  # As a hook of another repository sets it.
    assert tool.check(root, "main") == plain


def test_text_from_the_repository_is_shown_safely(parted, tool, monkeypatch):
    """Secrets, control characters, and more than anybody reads."""
    monkeypatch.setattr(tool, "SHOWN", 4)
    key = "sk_" + "live_" + "4242abcdefghijklmnop42"
    ours, theirs = ({f"z{number}.txt": side for number in range(5)} for side in ("ours\n", "theirs\n"))
    root = parted({"shop.py": f"{BODY}KEY = '{key}'\nCLEAR = '\x1b[2J'\nLONG = '{'x ' * 9999}'\n"} | ours,
                  {"shop.py": BODY + THEIRS} | theirs, {"shop.py": BODY})
    planned = tool.check(root, "main")
    assert len(planned["clashes"]) == 4 and planned["more_clashes"]
    merge(root, {"shop.py": BODY + THEIRS} | theirs)
    settled = tool.check(root)
    assert len(settled["findings"]) == 4 and settled["more_findings"] == 2
    for report in (planned, settled):
        text = tool._text(report)
        assert "CLEAR" in "\n".join(text) and max(map(len, text)) < 300
        assert not [said for said in (key, "\x1b") for shown in ("\n".join(text), json.dumps(report)) if said in shown]
    assert "They clash in more than 4 places" in tool._text(planned) and "And 2 more places" in tool._text(settled)


@pytest.mark.parametrize("size", [121, 1200])
def test_no_line_of_a_key_is_shown(parted, tool, size):
    """Both sides share its header and footer, which stand outside the clash."""
    def pem(seed):
        body = base64.b64encode(random.Random(seed).randbytes(size)).decode()
        return "\n".join(["-----BEGIN " + "PRIVATE KEY-----", *(body[at:at + 64] for at in range(0, len(body), 64)), "-----END " + "PRIVATE KEY-----\n"])

    keys = [pem(seed) for seed in range(3)]
    root = parted({"dev.pem": keys[1]}, {"dev.pem": keys[2]}, {"dev.pem": keys[0]})
    for state, files in (("planned", None), ("open", {}), ("settled", {"dev.pem": keys[1]})):
        if state == "open":
            merge(root, files)
        else:
            write(root, files or {})
        report = tool.check(root, *(["main"] if state == "planned" else []))
        said = json.dumps(report) + "\n".join(tool._text(report))
        assert report["state"] == state and "[REDACTED]" in said and not [line for key in keys for line in key.split("\n")[1:-2] if line in said]


def test_what_it_cannot_compare(clashing, tool, tmp_path, monkeypatch):
    git(clashing, "switch", "-q", "main")
    for args, said in (((), "Say with --base which branch comes into main."), (("main",), "main already holds all of main, and no merge is on this")):
        with pytest.raises(ValueError, match=said):
            tool.check(clashing, *args)
    git(clashing, "switch", "-q", "--orphan", "alone")
    commit(clashing, "alone", {"a.txt": "a\n"})
    git(clashing, "switch", "-qf", "work")
    for args, said in ((("gone",), "gone names no commit here."), ((None, "main"), "is no merge of two branches."), (("alone",), "work and alone share no history.")):
        with pytest.raises(ValueError, match=said):
            tool.check(clashing, *args)
    # A stash, which leaves its clashes without saying what it brought.
    write(clashing, own({"shop.py": BODY + OURS + THEIRS}))
    git(clashing, "stash", "-q")
    commit(clashing, "more", {"shop.py": BODY})
    merge(clashing, {}, how=("stash", "pop"))
    with pytest.raises(ValueError, match="no merge, rebase, cherry-pick or revert is under way"):
        tool.check(clashing, "main")
    # A clone without its history, and a Git from before 2.38.
    git(tmp_path, "clone", "-q", "--depth", "1", "--no-single-branch", clashing.as_uri(), "cut")
    with pytest.raises(ValueError, match="share no history. This clone holds only the newest commits: `git fetch --unshallow`"):
        tool.check(tmp_path / "cut", "origin/main")
    run = tool.Git.run
    monkeypatch.setattr(tool.Git, "run", lambda self, *args, **rest: subprocess.CompletedProcess(args, 129, b"", b"usage: git merge-tree <base>")
                        if "merge-tree" in args else run(self, *args, **rest))
    git(clashing, "reset", "-q", "--hard", "HEAD~1")
    with pytest.raises(ValueError, match="needs Git 2.38. Run `git merge --no-commit --no-ff main`"):
        tool.check(clashing, "main")
    merge(clashing, {"shop.py": BODY + OURS, "more.py": "x = 1\n"})
    git(clashing, "add", "more.py")
    report = tool.check(clashing)
    assert told(report) == {"shop.py": [("lost", 7, ("main", "gone", lines(THEIRS)[2:]))]} and report["strays"] == ["more.py"]


def test_from_the_command_line(clashing):
    def conflicts(*args):
        return run_raw("pr", "conflicts", "--target-dir", str(clashing), *args)

    asked = conflicts("--base", "main", "--pretty")
    assert asked.returncode == 0 and "They clash in 1 place\n\nshop.py:7\n  work" in asked.stdout and "\nNext: Run `git merge --no-commit main`" in asked.stdout
    merge(clashing, {"shop.py": BODY + OURS})
    settled = conflicts()
    assert settled.returncode == 0 and told(json.loads(settled.stdout)) == {"shop.py": [("lost", 7, ("main", "gone", lines(THEIRS)[2:]))]}
    failed = conflicts("--commit", "main")
    assert failed.returncode == 1 and "is no merge of two branches" in json.loads(failed.stdout)["error"]


def test_random_merges(parted, tool, monkeypatch):
    """What Git merges cleanly brings no finding, and a line of either side that is taken out afterwards is named."""
    monkeypatch.setattr(tool, "SHOWN", 1000)

    def function(name):
        body = "".join(f"    {chance.choice('abcd')}{number} = {chance.choice(['load', 'save'])}({chance.randint(0, 99)})\n" for number in range(chance.randint(1, 3)))
        return f"def {name}(rows):\n{body}    return result\n\n\n"

    def side(start, mine, name):
        """Changes in this side's own functions, so that nothing clashes."""
        parts = list(start)
        for index in mine:
            new = function(f"{name}_{index}_@")
            parts[index] = chance.choice(["", new, parts[index].replace("(rows)", f"(rows, {name}_{index}_@)"), parts[index] + new])
        return "".join(parts)

    files = {}
    for seed in range(40):
        chance = random.Random(seed)
        start = [function(f"start_{number}_@") for number in range(12)]
        files[f"m{seed}.py"] = ["".join(start), side(start, (1, 2, 8), "ours"), side(start, (5, 11), "theirs")]
    root = parted(*({name: texts[which] for name, texts in files.items()} for which in (1, 2, 0)))
    ran, run = [], tool.Git.run
    monkeypatch.setattr(tool.Git, "run", lambda *args, **rest: ran.append(args) or run(*args, **rest))
    tool.check(root, "main")
    merge(root, how=("merge", "--no-commit", "main"))
    report = tool.check(root)
    assert not report["findings"] and report["kept"] == report["wrote"] > 200
    assert len(ran) < 2 * len(files)  # Never a process of its own for each file.
    # Import resolution needs the result tree. Ordinary paths need no extra walk of the base tree.
    assert not any(command[1] == "ls-tree" and command[-1] == report["start"] for command in ran)
    taken = {}
    for name in files:
        text = (root / name).read_text(encoding="utf-8").splitlines(True)
        if mine := [index for index, line in enumerate(text) if "ours_" in line or "theirs_" in line]:
            taken[name] = [text.pop(random.Random(name).choice(mine)).rstrip()]
            write(root, {name: "".join(text)})
    git(root, "add", "-A")
    assert len(taken) > 30 and {name: [line for _, _, *parts in rows for _, kind, gone in parts if kind == "gone" for line in gone]
                                for name, rows in told(tool.check(root)).items()} == taken
