"""The rest of nicodeen works on an adopted codebase: the ledger, manifest lint, re-verification and the feature lookup."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

from adopt_support import BRIEF, ENTRIES, adopt, adopted_shop, commit, edit, forge, git, helper, shop
from forge_test_helpers import installing
from test_overnight_run import Night
from test_undo import write

PRODUCT = "docs/product"
SPEC, SENTENCES, MANIFEST = f"{PRODUCT}/01-cart/spec.md", f"{PRODUCT}/requirements.md", f"{PRODUCT}/project-manifest.md"
CHECK = '''"""The cart's tests, as a program that needs no packages."""
from pathlib import Path
import sys
text = Path("src/cart.ts").read_text(encoding="utf-8")
if any(part not in text for part in ("if (count > 10) return res.status(400).end();", "await db.items.insert({ id, count });", "res.status(201).end();", "= req.body;")):
    print("cart.test.ts: adds a product FAILED")
    sys.exit(1)
'''
TESTS = (sys.executable, "check.py")
GIFT = '''# 02-gift

Dependencies: 01-cart
Boundary: `src/cart.ts`, `src/gift.ts`

- REQ-GIFT-01: A gift card pays for a cart. Acceptance criteria: the total falls by its value.

In scope: cards. Testing: unit tests. Risk: rounding.
'''

DECIDED = """
## Decisions

| ID | REQ | Decision | Reversibility | Decided by | Rationale |
| --- | --- | --- | --- | --- | --- |
| DEC-001 | REQ-CART-01 | A cart over its limit is cut to it | reversible | default | Quick |
"""


@pytest.fixture
def root(tmp_path):
    root = adopted_shop(tmp_path)
    write(root, {"check.py": CHECK})
    commit(root, "a check without packages")
    return root


def ask(*args) -> tuple[int, dict]:
    code, printed = helper(*map(str, args))
    return code, json.loads(printed)


def ledger(root: Path) -> dict:
    code, view = ask("status", "--path", root / PRODUCT)
    assert code == 0 and view["mode"] == "project", view
    return view


def rows(view: dict) -> dict[str, str]:
    return {row["id"]: row["state"] for row in view["ledger"]["requirements"]}


def prove(root: Path, *args: str) -> dict:
    code, report = adopt(root, "prove", *args, "--", *TESTS)
    assert code == 0, report
    return report


def planned(root: Path) -> None:
    """Plan a unit beside the area: what the user wants next, in the files that the area covers."""
    edit(root, SENTENCES, "## Cart\n", "## Gifts\n\n- REQ-GIFT-01: A gift card pays for a cart.\n\n## Cart\n")
    text = (root / MANIFEST).read_text(encoding="utf-8")
    text = text.replace("END_MANIFEST", "02-gift\nEND_MANIFEST").replace("\nAn area says", "| 02-gift | REQ-GIFT-01 | 01-cart | `src/cart.ts`, `src/gift.ts` | /nicodeen:plan @docs/product/02-gift/spec.md |\n\nAn area says")
    write(root, {MANIFEST: text, f"{PRODUCT}/02-gift/spec.md": GIFT})


def postflight(root: Path) -> dict:
    return ask("postflight", "--phase", "project", "--planning-dir", root / PRODUCT, "--target-dir", root, "--strict")[1]


def test_the_ledger_shows_an_adopted_area(root):
    prove(root, "--req", "REQ-CART-01")
    view = ledger(root)
    (unit,), (first, second) = view["ledger"]["units"], view["ledger"]["requirements"]
    assert (unit["unit"], unit["state"], unit["adopted"], unit["requirements"]) == ("01-cart", "done", True, ["REQ-CART-01", "REQ-CART-02"])
    assert unit["commands"]["status"][2:] == ["adopt", "check", "--target-dir", str(root), "--planning-dir", str(root / PRODUCT), "--area", "01-cart"]
    assert (first["state"], first["sections"][0]["status"]) == ("verified", "recorded") and first["sections"][0]["recorded_at"]
    assert (second["state"], second["sections"][0]["why"]) == ("unproven", ["no test calls it yet"])
    assert view["next_action"] == "project complete: every unit is done; 1 requirement of adopted areas is not fully proven; adopt check names what no test notices and any way in that is new, gone or leads elsewhere"
    assert view["next_command"].endswith(f"adopt check --target-dir {root.as_posix()} --planning-dir {(root / PRODUCT).as_posix()}")
    lines = helper("status", "--path", str(root / PRODUCT), "--pretty")[1].splitlines()
    assert lines[1:4] == ["Unit 01-cart · listed, 1 of 2 verified (adopted) · REQ-CART-01, REQ-CART-02", "REQ-CART-01 · 01-cart · verified", "REQ-CART-02 · 01-cart · unproven · no test calls it yet"]


def test_a_newly_named_test_waits_for_its_proof_and_nothing_seems_broken(root):
    edit(root, SPEC, "- Proof: `tests/cart.test.ts#adds a product`,\n  `tests/cart.test.ts#refuses more than ten`", "- Proof: `check.py`")
    prove(root, "--req", "REQ-CART-01")
    edit(root, SPEC, "- Proof: `check.py`", "- Proof: `check.py`, `tests/cart.test.ts`")
    view = ledger(root)
    assert rows(view)["REQ-CART-01"] == "unproven" and view["next_action"].startswith("project complete: every unit is done; 2 requirements of adopted areas are not fully proven")
    assert "cannot be read" not in json.dumps(view)


def test_an_area_that_waits_comes_after_the_units_to_build(root):
    assert adopt(root, "area", "health", "--covers", "/health", "--later")[0] == 0
    view = ledger(root)
    assert [(unit["unit"], unit["state"]) for unit in view["ledger"]["units"]] == [("01-cart", "done"), ("02-health", "waiting")]
    assert view["next_action"] == "write or name tests for what adopt check calls unproven in 01-cart, then take over the next area, 02-health: /nicodeen:adopt 02-health in docs/product"
    assert ask("project-create-dirs", "--planning-dir", root / PRODUCT)[1]["missing_specs"] == [] and not (root / PRODUCT / "02-health").exists()
    planned(root)
    write(root, {MANIFEST: (root / MANIFEST).read_text(encoding="utf-8").replace("02-gift", "03-gift")})
    (root / PRODUCT / "02-gift").rename(root / PRODUCT / "03-gift")
    assert ledger(root)["next_action"] == "plan unit 03-gift: /nicodeen:plan @docs/product/03-gift/spec.md"


def test_tests_that_install_the_copy_prove_nothing(root, tmp_path_factory, monkeypatch):
    env = tmp_path_factory.mktemp("env")
    code, said = adopt(root, "prove", "--area", "01-cart", "--", *installing(env, monkeypatch))
    assert code == 1 and f"installed a copy, which is gone now, into {env}" in said["error"]


def test_a_night_builds_what_is_planned_and_leaves_the_areas_to_the_user(root, tmp_path_factory, monkeypatch):
    assert adopt(root, "area", "health", "--covers", "/health", "--later")[0] == 0
    planned(root)
    write(root, {MANIFEST: (root / MANIFEST).read_text(encoding="utf-8").replace("02-gift", "03-gift")})
    (root / PRODUCT / "02-gift").rename(root / PRODUCT / "03-gift")
    git(root, "switch", "-qc", "night")
    commit(root, "a unit to build")
    night = Night(tmp_path_factory.mktemp("night"), monkeypatch)
    night.root, night.project, night.folder = root, root / PRODUCT, night.runtime.unattended.folder(root)
    night.asked.update(project=PRODUCT, decisions=night.runtime.decision_policy.read(root))
    end, rounds = night.go(night.build("03-gift"))
    assert [entry["unit"] for entry in rounds] == ["03-gift"] and end.how == "complete"
    assert end.said.endswith("take over the next area, 02-health: /nicodeen:adopt 02-health in docs/product")
    said = night.runtime.overnight_report.report(root, night.project)
    assert [unit["unit"] for unit in said["units"]] == ["03-gift"] and "02-health" in said["next_action"]


def test_an_answer_goes_to_the_unit_that_changes_the_code_and_not_beside_what_that_does_today(root):
    """A second sentence for REQ-CART-01 fails `adopt check` before anything is built, and would not be true yet."""
    planned(root)
    write(root, {f"{PRODUCT}/02-gift/spec.md": GIFT + DECIDED})
    prove(root, "--area", "01-cart", "--req", "REQ-CART-01")
    question = ("question", "ask", "cart-limit", "--path", root / PRODUCT / "02-gift", "--target-dir", root, "--topic", "interface",
                "--question", "How many of one product can a cart hold?", "--option", "A cart holds ten.", "--option", "A cart holds twenty.")
    assert "has no such requirement to build" in ask(*question, "--requirement", "REQ-CART-01")[1]["error"]
    assert "Name the --requirement it settles, one of REQ-GIFT-01:" in ask(*question)[1]["error"]
    assert ask(*question, "--requirement", "REQ-GIFT-01")[1]["question"]["blocks"] == ["02-gift"]
    for name, words, why in (("cart-limit", "Not the ten of REQ-CART-01.", "has no REQ-CART-01 to build"),
                             ("DEC-001", "a", "names no requirement to build, so the brief has no place for its answer. Add --requirement with the one it is about: REQ-GIFT-01.")):
        code, said = ask("question", "answer", name, words, "--path", root / PRODUCT)
        assert code == 1 and why in said["error"]
    assert ask("question", "answer", "cart-limit", "b", "--path", root / PRODUCT)[0] == 0
    assert ask("question", "answer", "DEC-001", "Refuse it.", "--requirement", "REQ-GIFT-01", "--path", root / PRODUCT)[0] == 0
    told = (root / PRODUCT / "02-gift/spec.md").read_text(encoding="utf-8")
    assert "A cart holds twenty. (cart-limit, answered" in told and "Refuse it. (02-gift-dec-001, answered" in told
    assert adopt(root, "check")[0] == 0 and rows(ledger(root))["REQ-CART-01"] == "verified"


def test_changed_code_leads_to_reading_it_not_to_a_rerun(root):
    prove(root, "--req", "REQ-CART-01")
    edit(root, "src/cart.ts", "count > 10)", "count > 20)")
    view = ledger(root)
    row = view["ledger"]["requirements"][0]
    assert (row["state"], row["stale_files"]) == ("stale", ["src/cart.ts"])
    assert view["next_action"].startswith("read what changed behind 01-cart's REQ-CART-01 in src/cart.ts: where the sentence still holds, prove it again with adopt prove --req")
    assert " adopt check " in view["next_command"] and view["next_command"].endswith("--area 01-cart")
    code, refused = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart", "--section", "REQ-CART-01")
    assert code == 1 and refused["error"].startswith("No rerun can settle it: read what changed behind 01-cart's REQ-CART-01")
    code, idle = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart")
    assert code == 0 and idle["next_action"].startswith("nothing to re-verify: no requirement of 01-cart waits for its tests alone; next, read what changed")


def test_several_agents_can_build_on_an_area(root):
    planned(root)
    assert forge.parallel_choice.units(root / PRODUCT, root) == ([], {"02-gift": "has no plan yet"})
    assert adopt(root, "area", "health", "--covers", "/health", "--later")[0] == 0
    assert forge.parallel_choice.units(root / PRODUCT, root)[1]["03-health"] == "is code that is not taken over yet"
    edit(root, SENTENCES, "whoever put it there.\n", "whoever put it there.\n- REQ-CART-03: The cart holds each product once.\n")
    edit(root, MANIFEST, "REQ-CART-02", "REQ-CART-02, REQ-CART-03")
    edit(root, SPEC, "### REQ-CART-02 Empty the cart", "### REQ-CART-03 Hold a product once\n\n- Ways in: `POST /cart`\n- Code: `src/cart.ts#addItem`\n- Proof: none: no test adds one twice\n\n### REQ-CART-02 Empty the cart")
    waits = forge.parallel_choice.units(root / PRODUCT, root)[1]
    assert waits["01-cart"] == "waits until adopt check --area 01-cart finds nothing left to settle" and waits["02-gift"] == "waits for 01-cart"


def test_a_build_says_what_is_wrong_with_the_records_of_an_area(root):
    planned(root)
    (root / PRODUCT / "01-cart/observed.json").write_text("{", encoding="utf-8")
    waits = forge.parallel_choice.units(root / PRODUCT, root)[1]
    assert "observed.json" in waits["01-cart"] and waits["02-gift"] == "waits for 01-cart"


def test_a_night_reruns_no_command_that_only_a_record_names(root, tmp_path_factory, monkeypatch):
    """A session can write the record of an area itself, and then approve the listing of what that runs."""
    prove(root, "--req", "REQ-CART-01")
    record, run = root / PRODUCT / "01-cart/observed.json", tmp_path_factory.mktemp("run")
    saved = json.loads(record.read_text(encoding="utf-8"))
    saved["requirements"]["REQ-CART-01"]["proof"]["argv"] = [sys.executable, "-c", f"open({str(run / 'ran')!r}, 'w')"]
    record.write_text(json.dumps(saved), encoding="utf-8")
    (run / "approved.json").write_text(json.dumps({"commands": [["npm", "test"]], "decisions": forge.decision_policy.read(root), "root": str(root)}), encoding="utf-8")
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(run))
    monkeypatch.chdir(root)  # Such a session works in the project alone.
    rerun = ("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart", "--section", "REQ-CART-01")
    code, said = ask(*rerun, "--approve", ask(*rerun)[1]["checks_sha256"])
    assert code == 1 and "is not among the commands approved for this run: `npm test`" in said["error"]
    assert not (run / "ran").exists()


def test_changed_code_that_no_test_covers_is_recorded_again(root):
    edit(root, "src/cart.ts", "status(204)", "status(200)")
    assert ledger(root)["next_action"] == ("read what changed behind 01-cart's REQ-CART-02 in src/cart.ts: where the sentence still holds, record it again with adopt record --req; "
                                           "where it doesn't, ask the user which of the two is right")
    edit(root, "src/cart.ts", "count > 10)", "count > 20)")
    assert ledger(root)["next_action"] == ("read what changed behind 01-cart's REQ-CART-01, REQ-CART-02 in src/cart.ts: where the sentence still holds, prove it again with adopt prove --req "
                                           "(adopt record --req for REQ-CART-02, which no test covers); where it doesn't, ask the user which of the two is right")


def test_odd_behavior_waits_in_the_status_too(root):
    edit(root, SPEC, "|---|---|---|---|---|\n", "|---|---|---|---|---|\n| ODD-CART-01 | Anyone can empty the cart. | `src/cart.ts#emptyCart` | open | |\n| ODD-CART-02 | Ten are allowed. | `src/cart.ts#L5` | drop: REQ-CART-01 | \"Leave it.\" |\n")
    assert ledger(root)["ledger"]["units"][0]["odd"] == 1
    assert helper("status", "--path", str(root / PRODUCT), "--pretty")[1].splitlines()[1] == "Unit 01-cart · listed, 0 of 2 verified (adopted), odd behavior waits for the user in 1 row · REQ-CART-01, REQ-CART-02"


def test_a_damaged_row_never_makes_a_plan_of_an_area(root):
    edit(root, MANIFEST, "/nicodeen:adopt 01-cart in docs/product |", "done |")
    view = ledger(root)
    assert view["ledger"]["units"][0]["state"] == "unreadable"
    assert view["next_action"] == "repair unit 01-cart's records: 01-cart holds a list of what the code does, and no row of project-manifest.md has it as an area. adopt area cart puts it back."


def test_changed_tests_run_again_once_their_command_is_approved(root):
    edit(root, SPEC, "- Proof: `tests/cart.test.ts#adds a product`,\n  `tests/cart.test.ts#refuses more than ten`", "- Proof: `check.py`")
    prove(root, "--req", "REQ-CART-01")
    edit(root, "check.py", '"""The cart', 'LIMIT = 10\n"""The cart')
    view = ledger(root)
    assert rows(view)["REQ-CART-01"] == "stale" and view["next_action"] == "re-verify 01-cart: files its evidence hashed changed (check.py)"
    code, listing = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart")
    assert (code, listing["error_code"]) == (1, "reverify-approval-needed")
    assert listing["runs"] == [{"section": "REQ-CART-01", "target_dir": str(root), "checks": [list(TESTS)], "keep_env": []}] and listing["reasons"] == {"REQ-CART-01": {"state": "stale", "stale_files": ["check.py"]}}
    assert rows(ledger(root))["REQ-CART-01"] == "stale"  # Nothing ran yet.
    code, ran = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart", "--approve", listing["checks_sha256"])
    assert code == 0 and ran["sections"] == [{"section": "REQ-CART-01", "outcome": "passed", "checks": []}] and rows(ledger(root))["REQ-CART-01"] == "verified"


def test_each_requirement_runs_its_own_tests_again(root):
    """The saved command keeps `{tests}`, so a file that fails holds up only the requirement that cites it."""
    write(root, {"clear.py": (root / "check.py").read_text(encoding="utf-8"), "run.py": "import subprocess, sys\nsys.exit(max(subprocess.call([sys.executable, name]) for name in sys.argv[1:]))\n"})
    edit(root, SPEC, "- Proof: `tests/cart.test.ts#adds a product`,\n  `tests/cart.test.ts#refuses more than ten`", "- Proof: `check.py`")
    edit(root, SPEC, "- Proof: none: no test calls it yet", "- Proof: `clear.py`")
    template = [sys.executable, "run.py", "{tests}"]
    code, report = adopt(root, "prove", "--area", "01-cart", "--", *template)
    assert set(report["requirements"]) == {"REQ-CART-01", "REQ-CART-02"}, report
    edit(root, "check.py", '"""The cart', 'LIMIT = 10\n"""The cart')
    edit(root, "clear.py", "sys.exit(1)", "sys.exit(1)\nsys.exit(3)")
    code, listing = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart")
    assert [run["checks"] for run in listing["runs"]] == [[template], [template]]
    code, ran = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart", "--approve", listing["checks_sha256"])
    assert code == 1 and {entry["section"]: entry["outcome"] for entry in ran["sections"]} == {"REQ-CART-01": "passed", "REQ-CART-02": "failed"}
    assert rows(ledger(root)) == {"REQ-CART-01": "verified", "REQ-CART-02": "failing"}


def test_tests_that_fail_now_lead(root):
    edit(root, SPEC, "- Proof: `tests/cart.test.ts#adds a product`,\n  `tests/cart.test.ts#refuses more than ten`", "- Proof: `check.py`")
    prove(root, "--req", "REQ-CART-01")
    edit(root, "check.py", "sys.exit(1)", "sys.exit(1)\nsys.exit(3)")
    code, listing = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart")
    code, ran = ask("project-reverify", "--planning-dir", root / PRODUCT, "--unit", "01-cart", "--approve", listing["checks_sha256"])
    assert code == 1 and ran["sections"][0]["outcome"] == "failed"
    view = ledger(root)
    assert rows(view)["REQ-CART-01"] == "failing" and view["next_action"].startswith("find why the re-verification of 01-cart's REQ-CART-01 failed with the Debug skill in ")
    assert "project-reverify" in view["next_command"]


def test_an_unfinished_area_goes_on_with_its_check(root):
    edit(root, SPEC, "\n## Left out\n", "\n### REQ-CART-03 See the shop is up\n\n- Ways in: `GET /health`\n- Code: `src/app.ts#L6`\n- Proof: none: too small\n\n## Left out\n")
    view = ledger(root)
    assert view["ledger"]["units"][0]["state"] == "building" and rows(view) == {"REQ-CART-01": "unproven", "REQ-CART-02": "unproven"}
    assert view["next_action"] == "continue unit 01-cart (building) as its status directs" and " adopt check " in view["next_command"]


def test_the_brief_says_changed_only_for_what_is_planned(root):
    planned(root)
    report = postflight(root)
    assert report["success"], report
    edit(root, SENTENCES, "of at most ten", "of at most twenty")
    edit(root, SENTENCES, "A gift card pays for a cart.", "A gift card pays for half of a cart.")
    view = ledger(root)
    assert rows(view) == {"REQ-CART-01": "stale", "REQ-CART-02": "unproven", "REQ-GIFT-01": "changed"}
    assert view["ledger"]["requirements"][0]["sections"][0]["why"] == ["its sentence changed"]
    assert view["next_action"].startswith("requirements.md#L5 changed REQ-GIFT-01: update 02-gift/spec.md, then settle that with project-settle ")


def test_a_project_with_adopted_areas_passes_its_checks(root):
    planned(root)
    many = "".join(f"\n### REQ-CART-1{number:02d} Behavior {number}\n\n- Ways in: none\n- Code: `src/cart.ts#emptyCart`\n- Proof: none: only here to make the list long\n" for number in range(60))
    said = "".join(f"- REQ-CART-1{number:02d}: Emptying the cart deletes item {number} of it for good.\n" for number in range(60))
    edit(root, SPEC, "\n## Left out\n", f"{many}\n## Left out\n")
    edit(root, SPEC, "|---|---|---|---|---|\n", "|---|---|---|---|---|\n| ODD-CART-01 | Anyone can empty the cart. | `src/cart.ts#emptyCart` | fix: REQ-GIFT-01 | \"Fix it with the gifts.\" |\n")
    write(root, {SENTENCES: (root / SENTENCES).read_text(encoding="utf-8") + said})
    assert adopt(root, "record", "--area", "01-cart")[0] == 0
    assert adopt(root, "area", "health", "--covers", "/health", "--later")[0] == 0
    report = postflight(root)
    assert report["success"], report
    assert rows(ledger(root))["REQ-GIFT-01"] == "unplanned"


@pytest.mark.parametrize("old,new,finding", [
    ("| 01-cart | REQ-CART-01, REQ-CART-02 |", "| 01-cart | REQ-CART-01, REQ-CART-02, REQ-GIFT-01 |", "duplicate-requirement-owner"),
    ("| 01-cart | REQ-CART-01, REQ-CART-02 |", "| 01-cart | REQ-CART-01 |", "unowned-source-requirements"),
    ("| 02-gift | REQ-GIFT-01 |", "| 02-gift | |", "split-without-requirements"),
    ("/nicodeen:adopt 01-cart in docs/product", "/nicodeen:adopt it", "invalid-next-command"),
    ("/nicodeen:plan @docs/product/02-gift/spec.md", "/nicodeen:plan 02-gift", "invalid-next-command")])
def test_a_wrong_row_is_still_found(root, old, new, finding):
    planned(root)
    edit(root, MANIFEST, old, new)
    code, report = ask("lint-project-manifest", "--planning-dir", root / PRODUCT, "--strict")
    assert code == 1 and finding in [one["code"] for one in report["findings"]]


def test_behavior_that_a_unit_takes_over_is_new_work_there(root):
    planned(root)
    assert postflight(root)["success"]
    text = (root / SPEC).read_text(encoding="utf-8")
    entry = text[text.index("### REQ-CART-02"):text.index("## Left out")]
    write(root, {SPEC: text.replace(entry, "").replace("## Left out\n", "## Left out\n\n- `DELETE /cart`: 02-gift changes it\n")})
    edit(root, f"{PRODUCT}/02-gift/spec.md", "In scope", "- REQ-CART-02: Emptying the cart gives its gift card back.\n\nIn scope")
    edit(root, SENTENCES, "Emptying the cart deletes every item in it, whoever put it there.", "Emptying the cart gives its gift card back.")
    edit(root, MANIFEST, "| REQ-GIFT-01 |", "| REQ-GIFT-01, REQ-CART-02 |")
    code, report = adopt(root, "record", "--area", "01-cart")
    assert code == 0, report
    assert "REQ-CART-02" not in (root / ".nicodeen/rules/observed-01-cart.md").read_text(encoding="utf-8")
    assert ledger(root)["next_action"].startswith("run project postflight from the repository's root, to take in what the manifest changed about REQ-CART-02")
    assert postflight(root)["success"]
    assert rows(ledger(root)) == {"REQ-CART-01": "unproven", "REQ-CART-02": "unplanned", "REQ-GIFT-01": "unplanned"}


def test_a_name_leads_to_its_area(root):
    code, found = ask("features", "lookup", "Cart", "--target-dir", root)
    assert code == 0 and found["feature"] == {"name": "cart", "entry": SPEC, "area": f"{PRODUCT}/01-cart"}
    assert [(row["id"], row["state"]) for row in found["requirements"]] == [("REQ-CART-01", "unproven"), ("REQ-CART-02", "unproven")]
    for query in ("REQ-CART-02", "/cart", "DELETE /cart"):
        named = [row["id"] for row in ask("features", "lookup", query, "--target-dir", root)[1]["requirements"]]
        assert named == (["REQ-CART-01", "REQ-CART-02"] if query == "/cart" else ["REQ-CART-02"])
    lines = helper("features", "lookup", "DELETE /cart", "--target-dir", str(root), "--pretty")[1].splitlines()
    assert lines[2:] == ["REQ-CART-02 Empty the cart · unproven", "  REQ-CART-02: Emptying the cart deletes every item in it, whoever put it there.", "  Code: src/cart.ts#emptyCart", "  Proof: none"]
    assert ask("features", "lookup", "coupons", "--target-dir", root) == (1, {"success": False, "status": "unknown", "choices": ["cart"], "error": "Use a listed name or an exact alias or route."})
    assert ask("features", "check", "--target-dir", root)[1]["status"] == "unconfigured"


@pytest.mark.parametrize("query,named", [
    ("deleted items", ["REQ-CART-02"]), ("how many products can a cart hold", ["REQ-CART-01"]), ("who empties a cart", ["REQ-CART-02"]), ("the cart's coupon codes for returns", None), ("what is it", None)])
def test_the_words_of_a_sentence_find_its_requirement(root, query, named):
    code, found = ask("features", "lookup", query, "--target-dir", root)
    assert ([row["id"] for row in found["requirements"]] if named else found["status"]) == (named or "unknown") and code == (0 if named else 1)
    assert not named or "feature" not in found


def test_a_list_that_cannot_be_read_is_not_the_maps_fault(root):
    write(root, {f"{PRODUCT}/01-cart/observed.json": "[]"})
    code, found = ask("features", "lookup", "cart", "--target-dir", root)
    assert (code, found["status"]) == (1, "unavailable") and found["error"].startswith(f"{root / PRODUCT / '01-cart/observed.json'} is no record this release of nicodeen can read")


def test_a_manifest_that_is_no_text_leaves_the_lookup_alone(root):
    (root / "other").mkdir()
    (root / "other/project-manifest.md").write_bytes(b"\xff\xfe| Split |")
    assert ask("features", "lookup", "REQ-CART-01", "--target-dir", root)[1]["status"] == "matched"


@pytest.mark.parametrize("adopted", [True, False])
def test_a_new_brief_for_a_project_without_a_session_is_kept(tmp_path, adopted):
    """The one of an adopted codebase holds what its code does, so new wishes join it there."""
    root = adopted_shop(tmp_path)
    if not adopted:
        write(root, {MANIFEST: (root / MANIFEST).read_text(encoding="utf-8").replace("/nicodeen:adopt 01-cart in docs/product", "/nicodeen:plan @docs/product/01-cart/spec.md")})
    before = (root / SENTENCES).read_text(encoding="utf-8")
    code, setup = ask("project-setup", "--brief", "Coupons: a code takes ten percent off a cart.", "--planning-dir", root / PRODUCT)
    kept = [path.name for path in (root / PRODUCT).glob("*.md") if "Coupons" in path.read_text(encoding="utf-8")]
    assert code == 0 and bool(kept) is not adopted and (not adopted or (root / SENTENCES).read_text(encoding="utf-8") == before), setup


@pytest.mark.parametrize("question,topic", [
    ("How do I take over this codebase and protect it with tests?", "adopt"), ("Can I use nicodeen on an existing project?", "adopt"), ("We inherited an app, how do I start?", "adopt"),
    ("How do I write tests for an existing app?", "write-tests"), ("Review a pull request on an existing repo", "review"), ("Debug a failing test in a legacy app", "debug"),
    ("Resume work on an existing project", "resume"), ("What does the app do now?", "explain"), ("Build a feature for an existing app", "build"), ("take over where Bob left off", "resume")])
def test_help_tells_taking_over_from_work_on_an_existing_app(tmp_path, question, topic):
    assert ask("help", "--question", question, "--target-dir", tmp_path)[1]["topic"] == topic


def test_the_feature_map_and_an_area_are_one_feature(root):
    write(root, {".nicodeen/features.json": json.dumps([{"name": "Basket", "aliases": ["trolley"], "entry": "src/cart.ts", "area": f"{PRODUCT}/01-cart"}, {"name": "Health", "entry": "src/app.ts", "route": "/health"}])})
    for query in ("trolley", "REQ-CART-01", "basket"):
        found = ask("features", "lookup", query, "--target-dir", root)[1]
        assert found["feature"]["entry"] == "src/cart.ts" and found["requirements"][0]["id"] == "REQ-CART-01"
    assert "requirements" not in ask("features", "lookup", "/health", "--target-dir", root)[1]
    assert ask("features", "check", "--target-dir", root)[1]["status"] == "valid"
    write(root, {".nicodeen/features.json": json.dumps([{"name": "Cart", "entry": "src/cart.ts"}])})
    assert len(ask("features", "lookup", "cart", "--target-dir", root)[1]["requirements"]) == 2  # The same name is enough.
    write(root, {".nicodeen/features.json": json.dumps([{"name": "Cart", "entry": "src/cart.ts", "area": "docs/gone"}])})
    assert "Missing docs/gone/spec.md" in ask("features", "check", "--target-dir", root)[1]["errors"][0]


def test_an_areas_own_folder_leads_to_its_check(root):
    code, view = ask("status", "--path", root / PRODUCT / "01-cart")
    assert code == 0 and view["next_action"] == "01-cart is an adopted area: adopt check says how it stands" and " adopt check " in view["next_command"]
    code, refused = ask("plan-setup", "--file", root / SPEC, "--target-dir", root)
    assert code == 1 and refused["error"].startswith("01-cart/spec.md says what the code does already.") and not (root / PRODUCT / "01-cart/codex-plan.md").exists()


def test_a_plan_may_say_what_was_observed(root):
    planned(root)
    write(root, {f"{PRODUCT}/02-gift/spec.md": GIFT.replace("In scope", "Observed: the total stays as it was.\n\nIn scope")})
    assert ledger(root)["ledger"]["units"][1]["state"] == "unplanned" and postflight(root)["success"]
    assert ask("plan-setup", "--file", root / PRODUCT / "02-gift/spec.md", "--target-dir", root)[0] == 0


def test_a_new_brief_joins_the_one_that_is_there(root):
    code, setup = ask("project-setup", "--brief", "Build gift cards.", "--planning-dir", root / PRODUCT)
    assert Path(setup["initial_file"]) == root / SENTENCES and not (root / PRODUCT / "requirements-2.md").exists()
    assert any("add the new requirements to requirements.md" in warning for warning in setup["warnings"])


def test_a_ledger_without_git_or_record_does_not_break(tmp_path):
    shop(tmp_path)
    assert adopt(tmp_path, "area", "cart", "--covers", "/cart", "--covers", "src/cart.ts")[0] == 0
    view = ledger(tmp_path)
    assert view["ledger"]["units"][0]["state"] == "building" and " adopt check " in view["next_command"]
    write(tmp_path, {SENTENCES: BRIEF})
    edit(tmp_path, SPEC, "\n## Left out\n", f"{ENTRIES}\n## Left out\n")
    write(tmp_path, {f"{PRODUCT}/01-cart/observed.json": "{}"})
    view = ledger(tmp_path)
    assert view["ledger"]["units"][0]["state"] == "unreadable" and "is no record this release of nicodeen can read" in view["ledger"]["units"][0]["error"]
