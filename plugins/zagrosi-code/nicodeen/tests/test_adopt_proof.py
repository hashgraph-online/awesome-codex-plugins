"""A requirement counts as proven once the tests it cites fail when its code breaks, and never for another reason."""

from __future__ import annotations

import json
import shutil
import sys

import pytest

from adopt_support import adopt, begin, commit, edit, forge, shown
from test_undo import write

CART = """def add(items, price):
    if price < 0:
        raise ValueError("negative")
    items.append(price)
    return len(items)


def total(prices, member):
    subtotal = sum(prices)
    if member:
        subtotal = subtotal * 90 / 100
    return subtotal


def clear(items):
    items.clear()
"""
TESTS = """import unittest
from cart import add, total


class CartTest(unittest.TestCase):
    def test_add(self):
        items = []
        self.assertEqual(add(items, 0), 1)
        self.assertEqual(items, [0])
        with self.assertRaises(ValueError):
            add(items, -1)

    def test_total(self):
        self.assertEqual(total([10, 20], False), 30)
"""
BRIEF = """# What the shop does today

- REQ-CART-01: Adding a price puts it at the end of the items and answers how many there are; a negative one raises ValueError.
- REQ-CART-02: The total is the sum of the prices, and a member pays ninety percent of it.
- REQ-CART-03: Clearing takes every item out of the list.
"""
ENTRIES = """
### REQ-CART-01 Add a price

- Code: `cart.py#add`
- Proof: `test_cart.py#CartTest.test_add`

### REQ-CART-02 Total for members

- Code: `cart.py#total`
- Proof: `test_cart.py#CartTest.test_total`

### REQ-CART-03 Clear the cart

- Code: `cart.py#clear`
- Proof: none: nobody wrote a test
"""
SPEC, RECORD = "docs/product/01-cart/spec.md", "docs/product/01-cart/observed.json"
UNITTEST = (sys.executable, "-m", "unittest")


def area(root, files, brief, entries, *covers):
    """A project with one area whose list is written and not recorded yet."""
    write(root, files)
    begin(root)
    commit(root)
    assert adopt(root, "area", "cart", *(part for glob in covers for part in ("--covers", glob)))[0] == 0
    write(root, {"docs/product/requirements.md": brief})
    edit(root, SPEC, "\n## Left out\n", f"{entries}\n## Left out\n")
    return root


@pytest.fixture
def root(tmp_path):
    return area(tmp_path, {"cart.py": CART, "test_cart.py": TESTS}, BRIEF, ENTRIES, "cart.py")


def prove(root, *options, command=UNITTEST):
    code, report = adopt(root, "prove", "--area", "01-cart", *options, "--", *command)
    assert code == (not report["success"])
    return report


def states(root):
    return {own: row["state"] for own, row in adopt(root, "check")[1]["areas"][0]["requirements"].items()}


def proofs(root):
    saved = json.loads((root / RECORD).read_text(encoding="utf-8"))["requirements"] if (root / RECORD).exists() else {}
    return {own: held["proof"] for own, held in saved.items() if "proof" in held}


def test_a_test_that_notices_every_break_proves_it(root):
    before = {name: (root / name).read_bytes() for name in ("cart.py", "test_cart.py")}
    report = prove(root)
    rows = report["requirements"]
    assert {own: (row["state"], row["tried"] - row["noticed"]) for own, row in rows.items()} == {"REQ-CART-01": ("verified", 0), "REQ-CART-02": ("partly-proven", 1)}
    assert rows["REQ-CART-01"]["noticed"] >= 5 and rows["REQ-CART-02"]["why"] == ["cart.py:11 `subtotal = subtotal * 90 / 100` -> nothing: no test that ran fails"]
    assert "cart.py:2 `if price < 0:` -> `if price <= 0:`" in rows["REQ-CART-01"]["noticed_lines"]
    assert states(root) == {"REQ-CART-01": "verified", "REQ-CART-02": "partly-proven", "REQ-CART-03": "pending"}
    assert {name: (root / name).read_bytes() for name in before} == before
    assert "OBSERVED-01-cart" in (root / ".nicodeen/rules/observed-01-cart.md").read_text(encoding="utf-8")
    assert prove(root)["requirements"] == {}  # Nothing changed, so nothing runs again.


def test_what_nobody_tests_yet_shows_which_test_would_notice(root):
    report = prove(root, "--req", "REQ-CART-03")
    assert report["requirements"]["REQ-CART-03"]["state"] == "unproven" and "write a test for each line" in report["next_action"]
    edit(root, "test_cart.py", "from cart import add, total\n", "from cart import add, clear, total\n")
    write(root, {"test_cart.py": (root / "test_cart.py").read_text(encoding="utf-8") + "\n    def test_clear(self):\n        items = [1]\n        clear(items)\n        self.assertEqual(items, [])\n"})
    report = prove(root, "--req", "REQ-CART-03")
    assert report["requirements"]["REQ-CART-03"]["why"] == ["cart.py:16 `items.clear()` -> nothing: only “test_clear (test_cart.CartTest.test_clear)” fails, and the proof does not cite it"]
    assert report["next_action"].startswith("For REQ-CART-03: add the test that a line names to the proof if it is about the sentence, write a test for each other line")
    assert states(root)["REQ-CART-03"] == "unproven" and "REQ-CART-03" not in proofs(root)
    edit(root, SPEC, "Proof: none: nobody wrote a test", "Proof: `test_cart.py#test_clear`")
    report = prove(root, "--req", "REQ-CART-03")
    assert report["requirements"]["REQ-CART-03"]["state"] == "verified" and report["next_action"] == "Commit the list with its records. Then adopt check says what comes next."


def test_the_failing_test_has_to_be_the_cited_one(root):
    edit(root, SPEC, "`test_cart.py#CartTest.test_add`", "`test_other.py#test_unused`")
    write(root, {"test_other.py": "import unittest\n\n\nclass Other(unittest.TestCase):\n    def test_unused(self):\n        self.assertTrue(True)\n"})
    row = prove(root)["requirements"]["REQ-CART-01"]
    assert (row["state"], row["noticed"]) == ("unproven", 0) and all(why.endswith(": only “test_add (test_cart.CartTest.test_add)” fails, and the proof does not cite it") for why in row["why"])
    assert "only “test_add (test_cart.CartTest.test_add)” fails, and" in shown(root, "check", "--area", "01-cart")
    assert states(root)["REQ-CART-01"] == "unproven"


def test_a_test_that_fails_twice_is_named_once(root):
    """A command can run the tests more than once, such as with two versions of a language."""
    write(root, {"twice.py": "import subprocess, sys\nsys.exit(max(subprocess.run([sys.executable, '-m', 'unittest']).returncode for _ in range(2)))\n"})
    edit(root, SPEC, "`test_cart.py#CartTest.test_add`", "`test_cart.py#CartTest.test_total`")
    row = prove(root, "--req", "REQ-CART-01", command=(sys.executable, "twice.py"))["requirements"]["REQ-CART-01"]
    assert row["why"] and all(why.count("“test_add (test_cart.CartTest.test_add)”") == 1 for why in row["why"]), row["why"]


def test_a_passing_test_of_that_name_proves_nothing(root):
    """Runners name the tests that pass as well, and another file can have a test of the same name."""
    write(root, {"test_other.py": "import unittest\n\n\nclass CartTest(unittest.TestCase):\n    def test_add(self):\n        self.assertTrue(True)\n"})
    edit(root, SPEC, "`test_cart.py#CartTest.test_add`", "`test_other.py#CartTest.test_add`")
    row = prove(root, "--req", "REQ-CART-01", command=(*UNITTEST, "-v"))["requirements"]["REQ-CART-01"]
    assert (row["state"], row["noticed"]) == ("unproven", 0)
    edit(root, SPEC, "`test_other.py#CartTest.test_add`", "`test_cart.py`")  # A whole file is every test in it.
    assert prove(root, "--req", "REQ-CART-01", command=(*UNITTEST, "-v"))["requirements"]["REQ-CART-01"]["state"] == "verified"


def test_a_file_of_tests_that_does_not_load_proves_nothing(root):
    edit(root, "test_cart.py", "from cart import add, total\n", "from cart import MOST, add, total\n")
    edit(root, "cart.py", "def add(items, price):", "MOST = max(1, 2)\n\n\ndef add(items, price):")
    edit(root, SPEC, "`cart.py#clear`\n- Proof: none: nobody wrote a test", "`cart.py#MOST`\n- Proof: `test_cart.py`")
    row = prove(root, "--req", "REQ-CART-03")["requirements"]["REQ-CART-03"]
    assert row["noticed"] == 0 and not any("-> nothing" in why for why in row["why"])


def test_an_output_that_names_no_test_needs_a_command_that_does(root):
    write(root, {"run.py": "import subprocess, sys\nsys.exit(subprocess.run([sys.executable, '-m', 'unittest', *sys.argv[1:]], capture_output=True).returncode)\n"})
    report = prove(root, "--req", "REQ-CART-01", command=(sys.executable, "run.py"))
    row = report["requirements"]["REQ-CART-01"]
    assert row["state"] == "unproven" and all(why.endswith(": a test fails that the output doesn't name") for why in row["why"])
    assert report["next_action"].startswith("Give a command that runs only the tests that REQ-CART-01 cites")
    edit(root, SPEC, "`test_cart.py#CartTest.test_add`", "`test_cart.py`")
    assert prove(root, "--req", "REQ-CART-01", command=(sys.executable, "run.py", "test_cart.py"))["requirements"]["REQ-CART-01"]["state"] == "verified"


def test_a_command_that_leaves_the_cited_tests_out_proves_nothing(root):
    write(root, {"test_other.py": "import unittest\n\n\nclass Other(unittest.TestCase):\n    def test_other(self):\n        self.assertTrue(True)\n"})
    report = prove(root, command=(sys.executable, "-m", "unittest", "test_other"))
    assert report["requirements"]["REQ-CART-01"]["state"] == "not-run"
    assert report["requirements"]["REQ-CART-01"]["why"] == ["The command passes with test_cart.py broken, so it doesn't run it."]
    assert proofs(root) == {}


CHECK = """import re, sys
text = open("cart.go").read()
if "audit(count)" not in text:
    print("./cart.go:3:5: undefined: audit\\nFAIL shop [build failed]")
    sys.exit(1)
for name, wanted in {"TestAdd": "count > limit", "TestSave": "save(count)"}.items():
    if wanted not in text or "!(" in text:
        print("--- FAIL: " + name)
        sys.exit(1)
print("ok")
"""
GO = """package shop

func Add(count int, limit int) int {
	if count > limit {
		return -1
	}
	save(count)
	audit(count)
	return count
}
"""


def test_a_mistake_that_does_not_compile_proves_nothing(tmp_path):
    entries = "\n### REQ-CART-01 Add\n\n- Code: `cart.go#Add`\n- Proof: `check.py`\n"
    root = area(tmp_path, {"cart.go": GO, "check.py": CHECK, "go.mod": "module shop\n"}, "- REQ-CART-01: Adding more than the limit answers minus one and saves nothing.\n", entries, "cart.go")
    row = prove(root, command=(sys.executable, "check.py"))["requirements"]["REQ-CART-01"]
    assert (row["state"], row["tried"], row["noticed"], row["possible"]) == ("verified", 4, 4, 4)  # Only what compiles was possible.
    edit(root, SPEC, "- Proof: `check.py`", "- Proof: `check.py`\n- Break: `audit(count)` -> nothing")
    row = prove(root, command=(sys.executable, "check.py"))["requirements"]["REQ-CART-01"]
    assert (row["state"], row["tried"], row["why"]) == ("partly-proven", 4, ["The break `audit(count)` -> nothing was not tried: it doesn't compile."])
    edit(root, SPEC, "\n- Break: `audit(count)` -> nothing", "")
    edit(root, SPEC, "`cart.go#Add`", "`cart.go#L8`")
    row = prove(root, "--req", "REQ-CART-01", command=(sys.executable, "check.py"))["requirements"]["REQ-CART-01"]
    assert (row["state"], row["tried"]) == ("untried", 0)
    assert row["why"] == ["cart.go#L8 was not tried: every mistake in it either doesn't compile, keeps the tests from loading, stops the whole run or never ends. Say what to break there, as in - Break: `old text` -> `new text`."]


@pytest.mark.parametrize("printed,built", [
    ("Tests/CartTests.swift:9: error: -[ShopTests.CartTests testAdd] : XCTAssertEqual failed", True), ("Tests/CartTests.swift:9: error: CartTests.testAdd : XCTAssertEqual failed", True), ("E   ValueError: no error[1] here", True),
    ("Sources/Cart.swift:3:5: error: cannot find 'limit' in scope", False), ("error[E0425]: cannot find value `limit` in this scope", False), ("Cart.cs(3,9): error CS0103: The name 'limit' does not exist", False), ("FAIL\tshop [build failed]", False)])
def test_a_failing_test_is_told_from_code_that_does_not_compile(printed, built):
    assert (forge.adopt_mistakes.UNBUILT.search(printed) is None) is built


def test_a_mistake_that_stops_the_whole_run_proves_nothing(root):
    """When the program doesn't start any more, its tests never get to say anything."""
    write(root, {"cart.py": f"{CART}\n\nRATES = {{}}\n\n\ndef start():\n    return RATES\n",
                 "run.py": "import sys, unittest\nimport cart\ncart.start()\nunittest.main(module=None, argv=['run', 'test_cart'])\n"})
    edit(root, SPEC, "- Code: `cart.py#add`\n", "- Code: `cart.py#add`, `cart.py#RATES`\n- Break: `RATES = {}` -> nothing\n")
    row = prove(root, "--req", "REQ-CART-01", command=(sys.executable, "run.py"))["requirements"]["REQ-CART-01"]
    assert (row["state"], row["tried"] - row["noticed"], row["why"][0]) == ("partly-proven", 0, "The break `RATES = {}` -> nothing was not tried: it stops the whole run.")


def test_what_names_the_failing_test_is_shown_and_not_the_noise_beside_it(root):
    write(root, {"noisy.py": "import subprocess, sys\nended = subprocess.run([sys.executable, '-m', 'unittest', *sys.argv[1:]])\nprint('a warning\\n' * 40)\nsys.exit(ended.returncode)\n"})
    edit(root, "test_cart.py", "self.assertEqual(items, [0])", "self.assertEqual(items, [7])")
    row = prove(root, "--req", "REQ-CART-01", command=(sys.executable, "noisy.py", "{tests}"))["requirements"]["REQ-CART-01"]
    assert row["state"] == "failing" and "test_add" in row["failed_with"] and "a warning" not in row["failed_with"]


@pytest.mark.parametrize("given,state,why", [
    ("`CHECK (count < 100)` -> `CHECK (count < 900)`", "verified", []),
    ("`CHECK (count < 100)` -> nothing", "verified", []),
    ("`-- a remark` -> nothing", "unproven", ["cart.sql:3 `count int CHECK (count < 100) -- a remark` -> `count int CHECK (count < 100)`: no test that ran fails"]),
    ("`price` -> `cost`", "", "its break `price` stands nowhere in the code that it cites. Quote that as it is now."),
    ("`count` -> `amount`", "", "its break `count` stands more than once in cart.sql#item. Quote more of the line."),
    (None, "untried", ["cart.sql#item was not tried: nicodeen can't make mistakes in this kind of file. Say what to break there, as in - Break: `old text` -> `new text`."])])
def test_a_spec_can_say_what_to_break(tmp_path, given, state, why):
    sql = "CREATE TABLE item (\n  id int,\n  count int CHECK (count < 100) -- a remark\n);\n"
    check = "import sys\nsys.exit(0 if 'CHECK (count < 100)' in open('cart.sql').read() else 'test_count failed')\n"
    entries = "\n### REQ-CART-01 Limit\n\n- Code: `cart.sql#item`\n- Proof: `test_count.py`\n" + (f"- Break: {given}\n" if given else "")
    root = area(tmp_path, {"cart.sql": sql, "test_count.py": check}, "- REQ-CART-01: The database refuses an item with a count of a hundred or more.\n", entries, "cart.sql")
    report = prove(root, command=(sys.executable, "test_count.py"))
    if not state:  # Told at once, before a copy is made and the tests run.
        assert report["requirements"] == {} and report["left"] == {"REQ-CART-01": why} and "seconds" not in report
        return
    row = report["requirements"]["REQ-CART-01"]
    assert (row["state"], row["why"]) == (state, why)


def test_every_break_that_an_entry_names_is_tried(root):
    """Also two for the same words, one that stands in two of its places, and more of them than are tried for one requirement."""
    write(root, {"cart.py": CART.replace("def clear(items):\n", "def least(price):\n    if price < 0:\n        return 0\n    return price\n\n\ndef clear(items):\n")})
    breaks = ["`price < 0` -> `price < 1`", "`price < 0` -> `price < -5`", *(f"`return len(items)` -> `return len(items) + {number}`" for number in range(1, 9))]
    edit(root, SPEC, "- Code: `cart.py#add`\n- Proof: `test_cart.py#CartTest.test_add`", "- Code: `cart.py#add`, `cart.py#least`\n- Proof: `test_cart.py#CartTest.test_add`" + "".join(f"\n- Break: {one}" for one in breaks))
    row = prove(root, "--req", "REQ-CART-01")["requirements"]["REQ-CART-01"]
    assert (row["named"], row["tried"], row["why"][:2]) == (12, 12, ["cart.py:16 `if price < 0:` -> `if price < 1:`: no test that ran fails", "cart.py:16 `if price < 0:` -> `if price < -5:`: no test that ran fails"])


def test_the_test_command_holds_no_secret(root):
    word = "DB_PASSWORD=" + "gh" + "p_" + "a1B2c3D4e5" * 3 + "f6G7h8"
    code, report = adopt(root, "prove", "--area", "01-cart", "--", "sh", "-c", f"{word} python3 -m unittest")
    assert code == 1 and report["error"].endswith("Set it as a variable before this command, and name that with --keep-env.")
    assert proofs(root) == {} and "a1B2c3D4e5" not in (root / RECORD).read_text(encoding="utf-8")


def test_time_that_was_too_short_for_anything_is_doubled(root):
    """The same budget again would end at the same place."""
    write(root, {"slow.py": "import subprocess, sys, time\ntime.sleep(4)\nsys.exit(subprocess.run([sys.executable, '-m', 'unittest']).returncode)\n"})
    report = prove(root, "--budget", "14", command=(sys.executable, "slow.py"))
    assert report["requirements"] == {} and report["waiting"] == ["REQ-CART-01", "REQ-CART-02"]
    assert float(report["next_action"].partition("--budget ")[2].partition(",")[0]) >= 28


def test_tests_that_do_not_load_have_noticed_nothing(tmp_path):
    """Node reports a whole file that breaks on the way to its tests like a test that failed."""
    if not (node := shutil.which("node")):
        pytest.skip("Node is not installed")
    code = "export function open(limit) {\n  return { limit };\n}\n"
    tests = 'import test from "node:test";\nimport { open } from "./open.mjs";\n\nconst limit = open(3).limit.toFixed(0);\n\ntest("opens", () => {\n  if (!limit) throw new Error("no");\n});\n'
    root = area(tmp_path, {"open.mjs": code, "open.test.mjs": tests}, "- REQ-OPEN-01: Opening a cart answers it with the limit that it was given.\n",
                "\n### REQ-OPEN-01 Open\n\n- Code: `open.mjs#L2`\n- Proof: `open.test.mjs`\n- Break: `{ limit }` -> `{}`\n", "open.mjs")
    row = prove(root, command=(node, "--test", "{tests}"))["requirements"]["REQ-OPEN-01"]
    assert row["state"] == "untried" and row["why"][0] == "The break `return { limit };` -> `return {};` was not tried: the tests don't load with it."


def test_a_run_that_ends_with_the_first_failing_test_says_so(root):
    """As `cargo test` does with each file, and others with --bail."""
    write(root, {"first.py": "import sys, unittest\nsuite = unittest.defaultTestLoader.loadTestsFromNames(['test_cart.CartTest.test_add', 'test_cart.CartTest.test_total'])\n"
                             "sys.exit(not unittest.TextTestRunner(failfast='-x' in sys.argv).run(suite).wasSuccessful())\n"})
    edit(root, SPEC, "- Proof: `test_cart.py#CartTest.test_add`", "- Proof: `test_cart.py#CartTest.test_total`")
    report = prove(root, "--req", "REQ-CART-01", "--each", "1", command=(sys.executable, "first.py", "-x"))
    assert report["requirements"]["REQ-CART-01"]["why"][0].endswith("“test_add (test_cart.CartTest.test_add)” fails and the run ends there, after 1 of 2 tests: a cited one may not have had its turn")
    assert report["next_action"] == "Give a command that goes on after a test fails, as cargo test --no-fail-fast does and others without --bail or -x, and prove REQ-CART-01 again."
    assert adopt(root, "check")[1]["areas"][0]["requirements"]["REQ-CART-01"]["why"][0].endswith("a cited one may not have had its turn")
    assert " fails, and the proof does not cite it" in prove(root, "--req", "REQ-CART-01", "--each", "1", command=(sys.executable, "first.py"))["requirements"]["REQ-CART-01"]["why"][0]


def test_only_the_requirement_whose_test_fails_is_blamed(root):
    """Tests of one file run together, whichever requirement they belong to."""
    edit(root, "test_cart.py", "total([10, 20], False), 30", "total([10, 20], False), 31")
    rows = prove(root, command=(*UNITTEST, "{tests}"))["requirements"]
    assert [rows[own]["state"] for own in ("REQ-CART-01", "REQ-CART-02")] == ["untried", "failing"]
    assert rows["REQ-CART-01"]["why"][0].endswith(" exits 1 on the code as it is: a test of REQ-CART-02 fails, and none of its own")
    assert states(root) == {"REQ-CART-01": "pending", "REQ-CART-02": "pending", "REQ-CART-03": "pending"}  # Nothing was recorded that could fail.
    adopt(root, "record", "--area", "01-cart")
    assert prove(root)["failing"] == ["REQ-CART-02"] and states(root) == {"REQ-CART-01": "unproven", "REQ-CART-02": "failing", "REQ-CART-03": "unproven"}


def test_a_changed_break_waits_for_the_tests(root):
    prove(root)
    assert "01-cart: 3 requirements: 1 pending, 1 partly-proven, 1 verified. Their tests noticed " in shown(root, "check")
    edit(root, SPEC, "- Proof: `test_cart.py#CartTest.test_add`", "- Proof: `test_cart.py#CartTest.test_add`\n- Break: `return len(items)` -> `return len(items) + 1`")
    row = adopt(root, "check")[1]["areas"][0]["requirements"]["REQ-CART-01"]
    assert (row["state"], row["why"], row["rerun"]) == ("unproven", ["its Break lines changed since its tests last met broken code"], True)
    row = prove(root)["requirements"]["REQ-CART-01"]
    assert (row["state"], row["named"]) == ("verified", 1) and states(root)["REQ-CART-01"] == "verified"


NOTES = """def note(notes, own, user):
    found = notes.get(own)
    count = len(notes) + 1
    limit = count * 2
    size = limit - 1
    if found and found["owner"] == user:
        return found, size
    raise KeyError(own)
"""


def test_the_mistake_that_costs_most_is_tried_first(tmp_path):
    """Tests that only ask for one's own note pass when everybody may read it."""
    tests = "import unittest\nfrom notes import note\n\n\nclass NoteTest(unittest.TestCase):\n    def test_note(self):\n        self.assertEqual(note({1: {'owner': 'ann'}}, 1, 'ann'), ({'owner': 'ann'}, 3))\n"
    entries = "\n### REQ-NOTE-01 Read a note\n\n- Code: `notes.py#note`\n- Proof: `test_notes.py`\n"
    root = area(tmp_path, {"notes.py": NOTES, "test_notes.py": tests}, "- REQ-NOTE-01: Only the owner of a note can read it; anyone else gets a KeyError.\n", entries, "notes.py")
    row = prove(root, "--each", "1")["requirements"]["REQ-NOTE-01"]
    assert (row["state"], row["why"]) == ("unproven", ["notes.py:6 `if found and found[\"owner\"] == user:` -> `if found:`: no test that ran fails"])


def test_a_gap_that_does_no_harm_is_accepted_with_a_reason(root):
    prove(root)
    edit(root, SPEC, "- Proof: `test_cart.py#CartTest.test_total`", "- Proof: `test_cart.py#CartTest.test_total`\n- Gap: `subtotal = subtotal * 90 / 100` -> nothing")
    assert any(one.startswith("REQ-CART-02: write a gap as adopt prove names it, and why it does no harm") for one in adopt(root, "check")[1]["areas"][0]["findings"])
    edit(root, SPEC, "90 / 100` -> nothing", "90 / 100` -> nothing: members pay the full price since May")
    assert states(root)["REQ-CART-02"] == "verified"  # Nothing has to run again for it.
    assert "REQ-CART-02 accepts 1 gap in its tests: members pay the full price since May" in shown(root, "check")
    said = shown(root, "prove", "--req", "REQ-CART-02", "--", *UNITTEST)
    assert "REQ-CART-02 Total for members: verified, its tests noticed 3 of 4 mistakes (8 possible, 1 gap accepted)" in said


def test_accepted_gaps_alone_prove_nothing(root):
    edit(root, SPEC, "- Proof: none: nobody wrote a test", "- Proof: `test_cart.py#CartTest.test_total`\n- Gap: `items.clear()` -> nothing: who would clear it")
    row = prove(root, "--req", "REQ-CART-03")["requirements"]["REQ-CART-03"]
    assert (row["state"], row["accepted"], row["why"]) == ("unproven", 1, ["its tests noticed no mistake, and accepted gaps prove nothing"])


def test_every_place_is_tried_and_one_that_is_not_says_why(tmp_path):
    names = [f"rate{number}" for number in range(9)]
    code = "".join(f"def {name}(price):\n    return price * 2\n\n\n" for name in names) + "class Limits:\n    pass\n"
    tests = f"import unittest\nimport rates\n\n\nclass RateTest(unittest.TestCase):\n    def test_rates(self):\n        self.assertEqual([getattr(rates, name)(3) for name in {names}], [6] * 9)\n"
    entries = f"\n### REQ-RATE-01 Double each price\n\n- Code: {', '.join(f'`rates.py#{name}`' for name in [*names, 'Limits'])}\n- Proof: `test_rates.py`\n"
    root = area(tmp_path, {"rates.py": code, "test_rates.py": tests}, "- REQ-RATE-01: Every rate answers twice the price that it is given.\n", entries, "rates.py")
    row = prove(root)["requirements"]["REQ-RATE-01"]
    assert (row["state"], row["tried"], row["noticed"], row["untried"]) == ("partly-proven", 9, 9, 1)
    assert row["why"] == ["rates.py#Limits was not tried: no ready-made mistake fits these lines. Say what to break there, as in - Break: `old text` -> `new text`."]
    assert "partly-proven, its tests noticed 9 of 9 mistakes (27 possible, 1 place not tried)" in shown(root, "prove", "--req", "REQ-RATE-01", "--", *UNITTEST)
    edit(root, SPEC, "- Proof: `test_rates.py`", "- Proof: `test_rates.py`\n- Break: `pass` -> `MOST = 3`")
    row = prove(root, "--req", "REQ-RATE-01")["requirements"]["REQ-RATE-01"]
    assert (row["tried"], row["named"], row["why"]) == (10, 1, ["rates.py:38 `pass` -> `MOST = 3`: no test that ran fails"])


def test_more_mistakes_can_be_asked_for_and_are_tried_again(root):
    row = prove(root, "--req", "REQ-CART-01", "--each", "1")["requirements"]["REQ-CART-01"]
    assert (row["state"], row["tried"]) == ("verified", 1) and row["possible"] > 5
    more = prove(root, "--req", "REQ-CART-01", "--each", "30")["requirements"]["REQ-CART-01"]
    assert more["tried"] == more["possible"] == row["possible"]
    assert prove(root, "--req", "REQ-CART-01")["requirements"]["REQ-CART-01"]["tried"] == more["tried"]  # Fewer could miss what was found then.


def test_code_that_is_cited_twice_is_broken_once(root):
    edit(root, SPEC, "- Code: `cart.py#clear`\n- Proof: none: nobody wrote a test", "- Code: `cart.py#clear`, `cart.py#L16`\n- Proof: `test_cart.py`")
    assert prove(root, "--req", "REQ-CART-03")["requirements"]["REQ-CART-03"]["tried"] == 1


SPLIT = {"test_add.py": TESTS.partition("\n    def test_total")[0].replace("add, total", "add"),
         "test_total.py": "import unittest\nfrom cart import total\n\n\nclass CartTest(unittest.TestCase):\n    def test_total(self):\n        self.assertEqual(total([10, 20], True), 27)\n        self.assertEqual(total([10, 20], False), 30)\n",
         "run.py": "import pathlib, subprocess, sys\nwith open(pathlib.Path(__file__).with_name('log').read_text(), 'a') as log:\n    log.write(' '.join(sys.argv[1:]) + '\\n')\nsys.exit(subprocess.run([sys.executable, '-m', 'unittest', *sys.argv[1:]]).returncode)\n"}


@pytest.fixture
def split(root):
    """The same project with a file of tests for each requirement and a command that notes which files it was given."""
    log = root.parent / f"{root.name}-log"
    write(root, {**SPLIT, "log": log.as_posix()})
    edit(root, SPEC, "`test_cart.py#CartTest.test_add`", "`test_add.py#CartTest.test_add`")
    edit(root, SPEC, "`test_cart.py#CartTest.test_total`", "`test_total.py#CartTest.test_total`")
    return root, lambda: list(dict.fromkeys(log.read_text(encoding="utf-8").splitlines()))


EACH = (sys.executable, "run.py", "{tests}")


def test_each_requirement_can_run_its_own_tests(split):
    root, ran = split
    report = prove(root, command=EACH)
    assert {own: row["state"] for own, row in report["requirements"].items()} == {"REQ-CART-01": "verified", "REQ-CART-02": "verified"}
    assert ran() == ["test_add.py", "test_total.py"] and report["left"] == {"REQ-CART-03": "no test is named."}
    assert report["next_action"] == "Commit the list with its records. Then write or name a test for what has none, the riskiest first, then prove it."
    assert proofs(root)["REQ-CART-02"]["argv"] == list(EACH)  # So that they can run together again.


def test_tests_that_fail_already_hold_up_only_their_own_requirements(split):
    root, _ = split
    prove(root, command=EACH)
    edit(root, "test_add.py", "self.assertEqual(add(items, 0), 1)", "self.assertEqual(add(items, 0), 2)")
    edit(root, "test_total.py", "self.assertEqual(total([10, 20], True), 27)", "self.assertEqual(total([20, 10], True), 27)")
    report = prove(root, command=EACH)
    assert not report["success"] and {own: row["state"] for own, row in report["requirements"].items()} == {"REQ-CART-01": "failing", "REQ-CART-02": "verified"}
    assert "run.py test_add.py exits 1 on the code as it is" in report["requirements"]["REQ-CART-01"]["why"][0] and report["hints"][0].startswith("The tests fail in the copy")
    said = "\n".join(forge.adopt_proof.text(report))
    assert "\nStatus: FAIL: 1 failing, 1 verified\n" in said and "1 != 2" in said and said.endswith("Next: Put right what the lines above say, then prove those again.")
    assert states(root)["REQ-CART-01"] == "failing"


@pytest.mark.parametrize("cited,argv,files", [
    (["tests/a.py#one", "tests/b.py#two", "tests/a.py#three"], ["pytest", "{tests}"], ("tests/a.py", "tests/b.py")),
    (["api/user_test.go#TestAdd", "api/app_test.go#TestAll", "main_test.go#TestMain"], ["go", "test", "{tests}"], ("./api", ".")),
    (["back/shop/tests/test_cart.py#CartTest"], ["python", "back/manage.py", "test", "{tests}"], ("shop.tests.test_cart",))])
def test_what_stands_for_the_tests_of_a_requirement(cited, argv, files):
    behavior = forge.observed.Behavior("REQ-A", "", {}, [], cited, "", [], {})
    assert forge.adopt_proof._files(behavior, argv) == files
    assert forge.adopt_proof._filled([*argv, "-k {tests}"], ("a b", "c"))[-3:] == ["a b", "c", "-k 'a b' c"]


@pytest.mark.parametrize("cited,error", [
    (["src/db.rs#tests.adds"], "{tests} stands for files, which cargo doesn't take: name the tests in the command."),
    ([], "REQ-A names no test, and {tests} stands for those.")])
def test_runners_that_take_no_file_are_told_apart(cited, error):
    with pytest.raises(ValueError) as refused:
        forge.adopt_proof._files(forge.observed.Behavior("REQ-A", "", {}, [], cited, "", [], {}), ["cargo", "test", "{tests}"])
    assert str(refused.value) == error


def test_a_folder_that_the_copy_lacks_is_named(root):
    write(root, {".gitignore": "ui/build/\ncache/\n", "ui/build/index.html": "", "cache/a.txt": "",
                 "run.py": "import pathlib, sys\nif not pathlib.Path('ui/build').exists():\n    sys.exit('ui/serve.go:13:12: pattern build/*: no matching files found\\n at node_modules/x/cache/y.js')\n"})
    report = prove(root, command=(sys.executable, "run.py"))
    assert [note for note in report["copy_notes"] if note.startswith("The output")] == ["The output names ui/build, which Git ignores and the copy lacks: have the command make it first."]


def test_tests_that_fail_anyway_prove_nothing(root):
    write(root, {"test_cart.py": TESTS.replace("), 30)", "), 31)")})
    report = prove(root)
    assert report["error_code"] == "tests-fail-already" and "31" in report["stderr_tail"] and report["failing"] == [] and proofs(root) == {}


def test_a_proof_that_fails_now_makes_its_requirement_fail(root):
    prove(root)
    commit(root)
    edit(root, "cart.py", "    items.append(price)\n", "    items.insert(0, price + 1)\n")
    report = prove(root, "--req", "REQ-CART-01")
    assert report["error_code"] == "tests-fail-already" and report["failing"] == ["REQ-CART-01"]
    assert states(root) == {"REQ-CART-01": "failing", "REQ-CART-02": "partly-proven", "REQ-CART-03": "pending"}
    edit(root, "cart.py", "    items.insert(0, price + 1)\n", "    items.append(price)\n")
    assert states(root) == {"REQ-CART-01": "verified", "REQ-CART-02": "partly-proven", "REQ-CART-03": "pending"}  # Its code is as it was proven.
    assert prove(root)["requirements"] == {}  # What was proven stands.


def test_lines_that_stand_elsewhere_are_corrected_before_they_are_broken(root):
    edit(root, SPEC, "- Code: `cart.py#add`", "- Code: `cart.py#L1-L5`")
    edit(root, SPEC, "- Proof: `test_cart.py#CartTest.test_add`", "- Proof: `test_cart.py#CartTest.test_add`\n- Break: `price < 0` -> `price < 1`")
    prove(root, "--req", "REQ-CART-01")
    write(root, {"cart.py": f"FIRST = 1\n\n{CART}"})
    moved = "cart.py#L1-L5 is now cart.py#L3-L7; correct the spec."
    code, report = adopt(root, "check")
    assert (code, states(root)["REQ-CART-01"], report["areas"][0]["notes"][:1]) == (1, "verified", [f"REQ-CART-01: {moved}"]) and "REQ-CART-01" not in "".join(report["areas"][0]["findings"])
    before = proofs(root)["REQ-CART-01"]
    report = prove(root, "--req", "REQ-CART-01")
    assert report["left"] == {"REQ-CART-01": moved} and not report["requirements"] and proofs(root)["REQ-CART-01"] == before
    edit(root, SPEC, "`cart.py#L1-L5`", "`cart.py#L3-L7`")
    assert prove(root, "--req", "REQ-CART-01")["requirements"]["REQ-CART-01"]["state"] == "verified"


def test_a_requirement_whose_tests_fail_does_so_until_its_code_changes(root):
    edit(root, SPEC, "- Code: `cart.py#add`", "- Code: `cart.py#L1-L5`")
    prove(root, "--req", "REQ-CART-01")
    edit(root, "test_cart.py", "self.assertEqual(add(items, 0), 1)", "self.assertEqual(add(items, 0), 2)")
    assert prove(root, "--req", "REQ-CART-01")["failing"] == ["REQ-CART-01"] and states(root)["REQ-CART-01"] == "failing"
    write(root, {"cart.py": f"FIRST = 1\n\n{CART}"})
    assert states(root)["REQ-CART-01"] == "failing"
    edit(root, "cart.py", "price < 0", "price < 1")
    assert states(root)["REQ-CART-01"] == "stale"


def test_only_what_the_failing_tests_name_reads_as_failing(root):
    prove(root)
    edit(root, "cart.py", "subtotal * 90 / 100", "subtotal * 90 / 100\n    subtotal += 1")
    report = prove(root, "--req", "REQ-CART-02", command=(sys.executable, "-m", "unittest", "-q"))
    assert report["error_code"] == "tests-fail-already" and report["failing"] == ["REQ-CART-02"] and states(root)["REQ-CART-01"] == "verified"
    edit(root, "cart.py", "\n    subtotal += 1", "")
    assert prove(root, "--req", "REQ-CART-02")["passing_again"] == ["REQ-CART-02"]


def test_a_failing_test_that_no_entry_cites_is_named_and_blamed_on_nobody(root):
    """Old code often has tests that fail anyway, also in the files whose other tests an entry cites."""
    prove(root, "--req", "REQ-CART-01")
    write(root, {"test_cart.py": f"{TESTS}\n    def test_rates(self):\n        self.assertEqual(1, 2)\n"})
    report = prove(root, "--req", "REQ-CART-01")
    assert report["error_code"] == "other-tests-fail" and report["failing"] == [] and "1 != 2" in report["stderr_tail"]
    assert report["error"].endswith(" exits 1 on the code as it is: only “test_rates (test_cart.CartTest.test_rates)” fails, and the proof does not cite it. Leave out what fails, or mend it.")
    assert states(root)["REQ-CART-01"] == "verified"
    row = prove(root, "--req", "REQ-CART-01", command=(*UNITTEST, "{tests}"))["requirements"]["REQ-CART-01"]
    assert row["state"] == "untried" and row["why"][0].endswith(" fails, and the proof does not cite it. Leave out what fails, or mend it.")


@pytest.mark.parametrize("command", [UNITTEST, (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")])
def test_a_cited_file_whose_tests_run_elsewhere_is_no_failure(root, command):
    write(root, {"test_base.py": "class Adds:\n    def test_add(self):\n        self.assertEqual(self.add(), 1)\n"})
    edit(root, SPEC, "`test_cart.py#CartTest.test_add`", "`test_base.py#Adds.test_add`")
    report = prove(root, "--req", "REQ-CART-01", command=(*command, "{tests}"))
    row = report["requirements"]["REQ-CART-01"]
    assert row["state"] == "not-run" and row["why"][0].endswith(" test_base.py runs no test. Cite the file whose tests run, or give another command.") and report["hints"] == []
    assert prove(root, "--req", "REQ-CART-01", command=(*command, "test_base.py"))["error"] == row["why"][0]


def test_code_that_changed_while_its_tests_failed_is_read_again_first(root):
    write(root, {"run.py": "import pathlib, subprocess, sys\nif pathlib.Path('down').exists():\n    sys.exit('test_cart.py: no database')\nsys.exit(subprocess.run([sys.executable, '-m', 'unittest', 'test_cart']).returncode)\n"})
    command = (sys.executable, "run.py")
    prove(root, command=command)
    edit(root, "cart.py", "if price < 0:", "if price <= -1:")
    write(root, {"down": ""})
    assert prove(root, "--req", "REQ-CART-02", command=command)["failing"] == ["REQ-CART-01", "REQ-CART-02"]
    (root / "down").unlink()
    report = prove(root, command=command)
    assert report["passing_again"] == ["REQ-CART-01", "REQ-CART-02"] and report["left"]["REQ-CART-01"].startswith("the code or the sentence changed.")
    assert states(root) == {"REQ-CART-01": "stale", "REQ-CART-02": "partly-proven", "REQ-CART-03": "pending"}


def test_a_gap_is_shown_where_its_code_stands_now(root):
    def line():
        code, report = adopt(root, "check")
        assert not [one for one in report["areas"][0]["findings"] if "REQ-CART-02" in one]
        row = report["areas"][0]["requirements"]["REQ-CART-02"]
        assert row["state"] == "partly-proven" and [one.partition(" ")[2] for one in row["why"]] == ["`subtotal = subtotal * 90 / 100` -> nothing: no test that ran fails"]
        return row["why"][0].partition(" ")[0]

    edit(root, SPEC, "`cart.py#total`", "`cart.py#L8-L12`")
    prove(root)
    assert line() == "cart.py:11"
    edit(root, "cart.py", "    return len(items)\n", "    return len(items)\n" + "\n" * 5)  # The cited lines are blank now.
    edit(root, "cart.py", "    if member:\n", "    # Members pay less.\n    if member:\n")
    assert line() == "cart.py:17" and "REQ-CART-02: cart.py#L8-L12 is now cart.py#L13-L18; correct the spec." in adopt(root, "check")[1]["areas"][0]["notes"]
    edit(root, SPEC, "`cart.py#L8-L12`", "`cart.py#L13-L18`")
    assert line() == "cart.py:17"
    adopt(root, "record", "--req", "REQ-CART-02")
    assert line() == "cart.py:17"


def test_a_computer_that_is_too_slow_is_no_reason_to_give_up(root, monkeypatch):
    execute, runs = forge.mutation_gaps._child_process.execute, []

    def ever_slower(*args, **options):
        runs.append(1)
        return execute(*args, **options) if len(runs) < 3 else {"returncode": 124, "timed_out": True, "seconds": 13, "stdout": "", "stderr": ""}

    monkeypatch.setattr(forge.mutation_gaps._child_process, "execute", ever_slower)
    report = prove(root, "--req", "REQ-CART-01")
    assert report["error_code"] == "tests-unstable" and "Either this computer is busy" in report["error"] and proofs(root) == {}


def test_a_test_that_fails_by_chance_proves_nothing(root):
    runs = (root.parent / f"{root.name}-runs").as_posix()
    write(root, {"test_cart.py": TESTS + f"\n    def test_chance(self):\n        with open('{runs}', 'a+') as file:\n            file.write('x')\n            self.assertLess(file.tell(), 4)\n"})
    report = prove(root)
    assert report["error_code"] == "tests-unstable" and proofs(root) == {}


def test_changed_code_is_proven_again_only_by_name(root):
    prove(root)
    commit(root)
    edit(root, "cart.py", "if price < 0:", "if price <= -1:")
    report = prove(root)
    assert report["requirements"] == {} and report["left"]["REQ-CART-01"].startswith("the code or the sentence changed.")
    assert states(root)["REQ-CART-01"] == "stale"
    assert prove(root, "--req", "REQ-CART-01")["requirements"]["REQ-CART-01"]["state"] in ("verified", "partly-proven")
    assert states(root)["REQ-CART-01"] != "stale"


def test_changed_tests_run_again_without_being_named(root):
    prove(root)
    edit(root, "test_cart.py", "self.assertEqual(total([10, 20], False), 30)", "self.assertEqual(total([10, 20], False), 30)\n        self.assertEqual(total([100], True), 90)")
    assert states(root) == {"REQ-CART-01": "verified", "REQ-CART-02": "stale", "REQ-CART-03": "pending"}
    assert "REQ-CART-02 has to be proven again: test_cart.py#CartTest.test_total changed since they last met broken code. Run adopt prove." in shown(root, "check")
    report = prove(root)
    assert list(report["requirements"]) == ["REQ-CART-02"] and report["requirements"]["REQ-CART-02"]["state"] == "verified"


def test_a_requirement_that_names_another_test_only_waits_for_its_proof(root):
    prove(root, "--req", "REQ-CART-01", "--req", "REQ-CART-02", "--req", "REQ-CART-03")
    edit(root, SPEC, "`test_cart.py#CartTest.test_total`", "`test_cart.py#CartTest.test_total`, `test_cart.py#CartTest.test_add`")
    code, report = adopt(root, "check", "--area", "01-cart")
    assert report["areas"][0]["requirements"]["REQ-CART-02"] == {"title": "Total for members", "state": "unproven", "why": ["it names other tests now, which have not met broken code yet"], "rerun": True}
    assert (code, report["areas"][0]["findings"]) == (0, [])  # The code is as it was, so nothing is wrong.
    assert report["next_action"] == "Show that its tests notice a break: adopt prove --area 01-cart -- TEST COMMAND."
    assert list(prove(root)["requirements"]) == ["REQ-CART-02"]
    assert adopt(root, "check")[1]["next_action"].startswith("Write or name tests for what is unproven")
    edit(root, SPEC, ", `test_cart.py#CartTest.test_add`", ", `test_cart.py#CartTest.test_gone`")
    assert "test_cart.py defines no CartTest.test_gone" in shown(root, "check")


def test_a_guess_is_not_proven(root):
    write(root, {"docs/product/requirements.md": BRIEF.replace("Adding a price puts", "Adding a price probably puts")})
    report = prove(root, "--req", "REQ-CART-01")
    assert report["requirements"] == {} and report["left"] == {"REQ-CART-01": "REQ-CART-01 guesses (probably): read the code or run it, then say what happens, or list it as odd."}


def test_a_run_that_is_cut_off_goes_on_from_there(root, monkeypatch):
    clock = [0.0]
    execute = forge.mutation_gaps._child_process.execute

    def slowly(*args, **options):
        clock[0] += 5
        return {**execute(*args, **options), "seconds": 5}

    monkeypatch.setattr(forge.mutation_gaps.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(forge.mutation_gaps._child_process, "execute", slowly)
    report = prove(root, "--budget", "50")
    assert list(report["requirements"]) == ["REQ-CART-01"] and report["waiting"] == ["REQ-CART-02"]
    assert report["next_action"] == "The time was up; one run of these tests takes 5.0 seconds. Run it again in the background with --budget 100, and it goes on with REQ-CART-02."
    assert "Status: UNFINISHED: 1 verified, 1 not tried yet" in forge.adopt_proof.text(report)
    assert list(prove(root, "--budget", "50")["requirements"]) == ["REQ-CART-02"]
    monkeypatch.setattr(forge.mutation_gaps._child_process, "execute", lambda *args, **options: {"returncode": -9, "timed_out": True, "seconds": 50, "stdout": "", "stderr": ""})
    report = prove(root, "--req", "REQ-CART-01", "--budget", "50")
    assert report["error"].endswith("took more than the 50 seconds there were. Run it in the background with --budget 1800, or name only the tests of this area.")


def test_requirements_that_wait_for_the_same_share_a_line(root):
    adopt(root, "record", "--area", "01-cart")
    assert "\n  2 unproven, each because its tests have not met broken code yet: REQ-CART-01, REQ-CART-02\n  REQ-CART-03 Clear the cart: unproven. nobody wrote a test\n" in shown(root, "check")


def test_the_suite_around_a_test_that_fails_is_not_named():
    assert forge.observed.who(["TestApi", "TestApi/adds", "TestCart"]) == "only “TestApi/adds”, “TestCart” fail, and the proof does not cite them"


def test_the_report_reads_well(root):
    said = shown(root, "prove", "--area", "01-cart", "--", *UNITTEST)
    assert "REQ-CART-01 Add a price: verified, its tests noticed" in said and "REQ-CART-02 Total for members: partly-proven" in said
    assert "\nStatus: GAPS: 1 verified, 1 partly-proven\n" in said
    assert "Pass the test command after --" in shown(root, "prove", "--area", "01-cart")
    assert "\nName one with --area: 01-cart." in shown(root, "prove", "--", "true")
    assert "\ncart is no adopted area. Name one with --area: 01-cart." in shown(root, "prove", "--area", "cart", "--", "true")
    assert "\nNo area has an entry for REQ-CART-09." in shown(root, "prove", "--req", "REQ-CART-09", "--", "true")


def test_one_run_takes_one_area(root):
    write(root, {"pay.py": "def pay(price):\n    return price > 0\n"})
    adopt(root, "area", "pay", "--covers", "pay.py")
    edit(root, "docs/product/02-pay/spec.md", "\n## Left out\n", "\n### REQ-PAY-01 Pay\n\n- Code: `pay.py#pay`\n- Proof: none: nobody wrote one\n\n## Left out\n")
    assert "One run takes one area, and these stand in several: REQ-CART-01 in 01-cart, REQ-PAY-01 in 02-pay." in shown(root, "prove", "--req", "REQ-CART-01", "--req", "REQ-PAY-01", "--", "true")
