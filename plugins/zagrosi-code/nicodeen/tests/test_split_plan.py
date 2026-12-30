"""Where a file that is too big to read at once would split, in every language that is read by its lines."""

import json
import os
import time

import pytest

from forge_test_helpers import run_raw
from search_support import forge
from test_undo import git, write

KINDS = ["invoice", "stock", "letter"]


def split(root, path, *args, code=0):
    run = run_raw("agent-ready", "--target-dir", str(root), "--split", path, *args)
    assert run.returncode == code, run.stdout + run.stderr
    return json.loads(run.stdout)


def families(kinds, body=60):
    """Python functions that each call the one before them in the same family, the families taking turns in the file."""
    pad = "".join(f"    total += {number}  # keeps this function as long as real ones are\n" for number in range(body))
    return "\n\n".join(f"def {kind}_{step}(total):\n{pad}    return {f'{kind}_{step - 1}(total)' if step else 'total'}\n" for step in range(5) for kind in kinds)


def test_a_file_splits_where_its_definitions_use_one_another(tmp_path):
    root = (tmp_path / "app").resolve()
    write(root, {"big.py": families(["invoice", "stock", "letter"])})
    git(root, "init", "-q")
    git(root, "add", "-A")
    plan = split(root, "big.py")
    assert [{name.partition("_")[0] for name in part["names"]} for part in plan["parts"]] == [{"invoice"}, {"stock"}, {"letter"}]
    assert plan["kept"] == 100 and all(part["bytes"] <= 30_000 for part in plan["parts"])


# What opens the file, a function with NAME, LINES and CALL to fill in, what one of its lines says, how the function before is called, and the end.
LANGUAGES = {
    "till.ts": ("export class Till {\n", "  private NAME = async (total: number) => {\nLINES    return CALL;\n  };\n", "    total += 1; //", "this.NAME(total)", "}\n"),
    "till.js": ("", "function NAME(total) {\nLINES  return CALL;\n}\n", "  total += 1; //", "NAME(total)", ""),
    "till.go": ("package shop\n\n", "func (t *Till) NAME(total int) int {\nLINES\treturn CALL\n}\n", "\ttotal += 1 //", "t.NAME(total)", ""),
    "Till.java": ("package shop;\n\npublic class Till {\n", "    public int NAME(int total) {\nLINES        return CALL;\n    }\n", "        total += 1; //", "NAME(total)", "}\n"),
    "Till.cs": ("namespace Shop\n{\n    public class Till\n    {\n", "        public int NAME(int total)\n        {\nLINES            return CALL;\n        }\n",
                "            total += 1; //", "NAME(total)", "    }\n}\n"),
    "till.rb": ("class Till\n", "  def NAME(total)\nLINES    CALL\n  end\n", "    total += 1 #", "NAME(total)", "end\n"),
    "Till.php": ("<?php\n\nclass Till\n{\n", "    public function NAME($total)\n    {\nLINES        return CALL;\n    }\n", "        $total += 1; //", "$this->NAME($total)", "}\n"),
    "till.rs": ("impl Till {\n", "    pub fn NAME(&self, mut total: i64) -> i64 {\nLINES        CALL\n    }\n", "        total += 1; //", "self.NAME(total)", "}\n"),
    "Till.swift": ("final class Till {\n", "    func NAME(_ total: Int) -> Int {\nLINES        return CALL\n    }\n", "        let more = total + 1 //", "NAME(total)", "}\n"),
    "Till.kt": ("class Till {\n", "    fun NAME(total: Int): Int {\nLINES        return CALL\n    }\n", "        println(total + 1) //", "NAME(total)", "}\n"),
}


@pytest.mark.parametrize("path", LANGUAGES)
def test_every_language_splits_by_its_calls(forge, path):
    opens, function, line, call, ends = LANGUAGES[path]
    lines = "".join(f"{line} {number}, which keeps this façade as long as real ones are\n" for number in range(60))
    made = [function.replace("LINES", lines).replace("CALL", call.replace("NAME", f"{kind}{step - 1}") if step else "total").replace("NAME", f"{kind}{step}")
            for step in range(5) for kind in KINDS]
    text = opens + "\n".join(made) + ends
    plan = forge.split_plan.plan(path, text)
    assert [{block.name[:-1] for block in part.blocks} for part in plan.parts] == [{kind} for kind in KINDS]
    assert plan.inside == ("" if path in ("till.js", "till.go") else "Till") and plan.kept == 1
    # Every line of a definition goes with it, and a place in the file is found again in its part.
    at = text.index("letter3")
    number, inside = plan.find(len(text[:at].encode()))
    assert plan.parts[number - 1].text.encode()[inside:].decode().startswith(text[text.rindex("\n", 0, at) + 1:at + 7])


def test_what_all_parts_use_ties_none_of_them_together(forge):
    text = "def money(total):\n    return round(total, 2)\n\n\n" + families(KINDS).replace("    return ", "    money(total)\n    return ")
    plan = forge.split_plan.plan("till.py", text)
    assert plan.shared == ["money"] and [{block.name.partition("_")[0] for block in part.blocks} - {"money"} for part in plan.parts] == [{kind} for kind in KINDS]


def rows(count, line="    total += 1  # keeps this as long as real code is"):
    return f"{line}\n" * count


def names(plan):
    return [[block.name for block in part.blocks] for part in plan.parts]


def test_two_big_classes_are_two_parts(forge):
    text = "\n\n".join(f"class {name}:\n    def total(self):\n{rows(200)}" for name in ("Invoice", "Letter")) + "\n\ndef small(): ...\n"
    assert names(forge.split_plan.plan("till.py", text)) == [["Invoice"], ["Letter", "small"]]


def test_one_long_function_has_no_seam(forge):
    # What stands inside it shares its variables, so none of that could stand elsewhere.
    text = "export function open(total) {\n" + "".join(f"  const {kind} = () => {{\n{rows(80, '    total += 1; // as long as real code is')}  }};\n" for kind in KINDS) + "}\n"
    assert forge.split_plan.plan("till.js", text) is None


def test_the_comments_and_decorators_of_a_definition_go_with_it(forge):
    front = "# About the {0}.\n@route(\n    '/{0}',\n    methods=['GET'],\n)\n@cached\ndef {0}(total):\n"
    text = "import os\n\n\n" + "\n\n".join(front.format(kind) + rows(150) for kind in KINDS)
    plan = forge.split_plan.plan("till.py", text)
    assert [part.text.startswith(front.format(kind)) for part, kind in zip(plan.parts, KINDS, strict=True)] == [True] * 3 and plan.rest.text == "import os\n\n\n"


# What opens a file, a definition with its comments whose first line does not say it all, one of its lines, and what stands below the last definition.
WHOLE = {
    "till.py": ('class Till:\n    """Takes the money."""\n\n', "    # About the NAME.\n    @cached\n    def NAME(self, total):\nLINES        return total\n", "        total += 1  #",
                "\n\nif __name__ == '__main__':\n    Till().letter(0)\n"),
    "till.ts": ("import { Order } from './order';\n\nexport class Till {\n", "  // About the NAME.\n  async NAME({ total, most }: { total: number; most: number }): Promise<number> {\nLINES    return total;\n  }\n",
                "    total += 1; //", "}\n\nnew Till().letter({ total: 0, most: 1 });\n"),
    "till.js": ("'use strict';\n\n", "// About the NAME.\nexports.NAME = function (total) {\nLINES  return total;\n};\n", "  total += 1; //", "\nif (require.main === module) {\n  exports.letter(0);\n}\n"),
    "till.c": ("#include <stdio.h>\n\n", "/* About the NAME. */\nstatic int NAME(int total,\n\t\tint most)\n{\nLINES\treturn total;\n}\n", "\ttotal += 1; //", '\nMODULE_LICENSE("GPL");\n'),
    "Till.java": ("package shop;\n\npublic class Till {\n\n", "    /** About the NAME. */\n    @Override\n    Map<String, Integer> NAME(@Nullable Order order,\n            int total) throws IOException {\nLINES        return of(total);\n    }\n",
                  "        total += 1; //", "}\n"),
    "Till.cs": ("namespace Shop\n{\n    public class Till\n        : Desk,\n          IOpen\n    {\n",
                '        /// <summary>About the NAME.</summary>\n        [HttpGet("NAME")]\n        public (int Paid, int Due) NAME(\n            int total,\n            int most)\n        {\nLINES            return (total, most);\n        }\n',
                "            total += 1; //", "    }\n}\n"),
    "till.rb": ("module Shop\n  class Till\n    include Money\n\n    private\n\n", "      # About the NAME.\n      def NAME(total)\nLINES        total\n      end\n", "        total += 1 #", "  end\nend\n"),
    "desk.rb": ("class Desk\n  include Money\n\n  private\n\n", "  # About the NAME.\n  def NAME(total)\nLINES    total\n  end\n", "    total += 1 #", "end\n"),
}


@pytest.mark.parametrize("path", WHOLE)
def test_a_group_holds_whole_definitions_and_nothing_else(forge, path):
    opens, definition, line, ends = WHOLE[path]
    made = [definition.replace("LINES", rows(200, f"{line} keeps this as long as real code is")).replace("NAME", kind) for kind in KINDS]
    plan = forge.split_plan.plan(path, opens + "\n".join(made) + ends)
    assert names(plan) == [[kind] for kind in KINDS]
    assert [part.text.strip("\n") for part in plan.parts] == [text.strip("\n") for text in made]
    assert plan.rest.text.split() == (opens + ends).split()


LONG = rows(9, "    total += 1; // as long as real code is")
# What opens a file, each definition in it with the lines that belong to it, what closes it, and the class or object that they are in.
CUT = {
    "annotations on the line of what they are for": (
        "Till.java", "public class Till {\n", {"rows": '    @Value("${till.rows}") private int rows;\n', "total": "    @Override public int total() { return rows * 2; }\n",
                                               "left": '    @Getter(AccessLevel.NONE)\n    @Column(\n        name = "left"\n    )\n    @Max(value = 9, groups = { Open.class }) private int left;\n'}, "}\n", "Till"),
    "two of them": ("Till.swift", "class Till {\n", {"rows": "    let rows = 1\n", "open": "    @available(macOS 15, *)\n    @_spi(Desk) open func open(rows: Int,\n                             most: Int) {\n" + LONG + "    }\n"},
                    "}\n", "Till"),
    "attributes in brackets": ("Till.cs", "class Till\n{\n", {"Rows": "    [Key] public int Rows { get; set; }\n", "Total": '    [HttpGet("total"), Produces(typeof(int[]))]\n    public int Total() => Rows;\n'}, "}\n", "Till"),
    "a list below its name": ("till.ts", "export class Till {\n", {"rows": "  private rows: readonly Row[] =\n    []\n", "total": "  private total = 1\n", "[Symbol": ""}, "}\n", "Till"),
    "a template": ("till.hpp", "", {"rows": "int rows() {\n    return 1;\n}\n", "total": "template <typename T, typename = std::enable_if_t<(sizeof(T) == 4)>>\nint total(T held)\n{\n" + LONG + "}\n"}, "", ""),
    "strings of one line": ("till.ts", "", {"PATH": "const PATH = `/till`;\n", "TITLE": "const TITLE = `Till of ${PATH}`;\n", "PAGE": "const PAGE = `\nfunction hidden() {}\n`;\n", "open": "function open() {\n" + LONG + "}\n"},
                            "", ""),
    "a template in a template": ("till.ts", "", {"quoted": "function quoted(rows: string) {\n  return `'${rows.replace(/'/g, `'\\\\''`)}'`;\n}\n",
                                                "page": "function page(rows: Row[]) {\n  return `<ul>${rows.map(row => `<li>${row.held ? `{${row.name}` : \"}\"}</li>`)}\n}\nfunction hidden() {`;\n}\n",
                                                "open": "function open() {\n" + LONG + "}\n"}, "", ""),
    "a pattern that an arrow returns": ("till.ts", "", {"kept": "function kept(rows: string[]) {\n  return rows.filter(row => /^['`{]/.test(row));\n}\n",
                                                       "most": "const most =\n  /[`(]/;\n", "open": "function open() {\n" + LONG + "}\n"}, "", ""),
    "a backtick in the text of a page": ("till.tsx", "", {"Till": "function Till() {\n  return <p>Write \\`total\\` or {most} here</p>;\n}\n", "Mark": "const Mark = () => { return <p>Write \\`</p>; };\n", "open": "function open() {\n" + LONG + "}\n"}, "", ""),
    "a function that takes apart what it is given": ("till.tsx", "", {"rows": "const rows = 1;\n", "Till": "export const Till = ({\n  total,\n  most = 2,\n}: Props) => {\n" + LONG + "};\n"}, "", ""),
    "one with a name": ("till.tsx", "", {"rows": "const rows = 1;\n", "Till": "export default function Till({\n  total,\n  most = 2,\n}) {\n" + LONG + "}\n"}, "", ""),
    "one that waits": ("till.ts", "", {"rows": "const rows = 1;\n", "load": "export const load = async ({\n  total,\n  most = 2,\n}) => {\n" + LONG + "};\n"}, "", ""),
    "one inside a call": ("till.tsx", "", {"rows": "const rows = 1;\n", "Till": "export const Till = memo(function Till({\n  total,\n  most = 2,\n}) {\n" + LONG + "});\n"}, "", ""),
    "one that is a method": ("till.js", "", {"rows": "const rows = 1;\n", "open": "Till.prototype.open = function ({\n  total,\n  most = 2,\n}) {\n" + LONG + "};\n"}, "", ""),
    "an object": ("till.js", "export const till = {\n", {"open": "  open() {\n" + LONG + "  },\n", "close": "  close: () => {\n" + LONG + "  },\n"}, "};\n", "till"),
    "an object that a call is given": ("till.js", "export const till = createSlice({\n", {"open": "  open() {\n" + LONG + "  },\n", "close": "  close: () => {\n" + LONG + "  },\n"}, "});\n", "till"),
    "one that it is given last": ("till.js", "export const till = createStore(rows, {\n", {"open": "  open() {\n" + LONG + "  },\n", "close": "  close: () => {\n" + LONG + "  },\n"}, "});\n", "till"),
    "a style sheet": ("till.css", "@media only screen and (min-width: 9px),\n  only screen and (max-width: 99px) {\n" + LONG + "}\n\n.till:not(.desk) {\n" + LONG + "}\n", {}, "", ""),
}


@pytest.mark.parametrize("name", CUT)
def test_each_definition_gets_its_own_lines(forge, name):
    path, opens, held, ends, inside = CUT[name]
    text = opens + "".join(held.values()) + ends
    found, _, within = forge.split_plan.blocks(path, text)
    lines = text.splitlines(keepends=True)
    assert ({block.name: "".join(lines[block.first:block.last]) for block in found}, within) == ({name: text for name, text in held.items() if text}, inside)


def test_a_long_flat_file_is_planned_in_no_time(forge):
    text = "".join(f"KEY_{number} = 'what the key of number {number} stands for'\n" for number in range(6000))
    began = time.process_time()
    assert len(forge.split_plan.plan("codes.py", text).parts) > 10
    assert time.process_time() - began < 5  # It takes a tenth of a second. Weighing every pair of groups anew at each step took minutes.


def test_rust_tests_are_a_part_and_code_in_a_string_is_none(forge):
    text = "".join(f"pub fn {kind}(total: i64) {{\n{rows(150, '    total += 1; // as long as real code is')}}}\n\n" for kind in KINDS[:2])
    text += f'const PAGE: &str = r#"\n{rows(20, "fn hidden() {}")}"#;\n\n#[cfg(test)]\nmod tests {{\n    #[test]\n    fn adds() {{\n{rows(150, "        total += 1; // as long as real code is")}    }}\n}}\n'
    assert names(forge.split_plan.plan("till.rs", text)) == [["invoice"], ["stock", "PAGE"], ["tests"]]


def test_a_group_in_go_is_one_definition(forge):
    group = "const (\n\tOpen = iota\n\tPaid\n)\n\n"
    text = "package shop\n\nimport (\n\t\"fmt\"\n\t\"os\"\n)\n\n" + group + "\n".join(f"func {kind}(total int) {{\n{rows(200, chr(9) + 'total += 1 // as long as real code is')}}}\n" for kind in KINDS)
    plan = forge.split_plan.plan("till.go", text)
    assert names(plan) == [["Open", "invoice"], ["stock"], ["letter"]] and plan.parts[0].text.startswith(group)


@pytest.mark.parametrize("text", ["", "VALUES = {\n" + "    1: 2,\n" * 9000 + "}\n", "def broken(:\n" * 3])
def test_a_file_without_seams_gets_no_plan(tmp_path, text):
    root = (tmp_path / "app").resolve()
    write(root, {"big.py": text})
    git(root, "init", "-q")
    report = split(root, "big.py")
    assert report["success"] and report["parts"] == [] and "no groups of definitions were found" in run_raw("agent-ready", "--target-dir", str(root), "--split", "big.py", "--pretty").stdout


def test_what_is_no_file_here_is_said_in_plain_words(tmp_path):
    root = (tmp_path / "app").resolve()
    write(root, {"shop/big.py": ""})
    git(root, "init", "-q")
    for name, told in (("shop", "shop is a folder: name one file in it."), ("", ". is a folder: name one file in it."), ("shop/gone.py", "There is no file shop/gone.py in this project."),
                       ("shop/big.py/gone.py", "There is no file shop/big.py/gone.py in this project."), (__file__, f"{__file__} is not in {root}.")):
        assert split(root, name, code=1)["error"] == told


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs POSIX permissions that bind the caller")
def test_a_file_that_cannot_be_opened_is_not_waited_for(tmp_path):
    root = (tmp_path / "app").resolve()
    write(root, {"shop/closed.py": "", "shut/big.py": ""})
    git(root, "init", "-q")
    os.mkfifo(root / "pipe.py")
    (root / "shop/closed.py").chmod(0)
    (root / "shut").chmod(0)
    try:
        for name, told in (("pipe.py", "There is no file pipe.py in this project."), ("shop/closed.py", "shop/closed.py cannot be read: Permission denied."), ("shut/big.py", "shut/big.py cannot be read: Permission denied.")):
            assert split(root, name, code=1)["error"] == told
    finally:
        (root / "shut").chmod(0o755)
