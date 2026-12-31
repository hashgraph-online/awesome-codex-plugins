"""An adopted area is bound to its code: what changes, moves, vanishes or is new is said, and nothing else is."""

from __future__ import annotations

import json
import os
import shutil
import sys

import pytest

from adopt_support import BRIEF, CART, ENTRIES, SHOP, adopt, adopted_shop, commit, edit, forge, git, helper, shop, shown
from forge_test_helpers import SCRIPT
from test_undo import write

SPEC, PRODUCT, MANIFEST, RULE = "docs/product/01-cart/spec.md", "docs/product/requirements.md", "docs/product/project-manifest.md", ".nicodeen/rules/observed-01-cart.md"
STILL = " If it still is, cite {now} instead of src/cart.ts#L3-L7."


@pytest.fixture
def root(tmp_path):
    return adopted_shop(tmp_path)


def found(root, *args):
    """The findings of the cart, and those of no area."""
    report = adopt(root, "check", *args)[1]
    return [*report["areas"][0]["findings"], *report["findings"]]


def states(root):
    return {own: row["state"] for own, row in adopt(root, "check")[1]["areas"][0]["requirements"].items()}


def test_an_area_begins_with_a_row_and_a_spec_that_agree(tmp_path):
    shop(tmp_path)
    code, noted = adopt(tmp_path, "area", "Sign in", "--covers", "/health", "--later")
    assert code == 0 and [(one["area"], one["begun"]) for one in noted["areas"]] == [("01-sign-in", False)] and not (tmp_path / "docs/product/01-sign-in").exists()
    code, begun = adopt(tmp_path, "area", "cart", "--covers", "/cart", "--covers", "`src/cart.ts`")
    assert code == 0 and [one["name"] for one in begun["areas"][0]["list"]] == ["DELETE /cart", "POST /cart"]
    manifest, spec, brief = ((tmp_path / "docs/product" / name).read_text(encoding="utf-8") for name in ("project-manifest.md", "02-cart/spec.md", "requirements.md"))
    assert "01-sign-in\n02-cart\nEND_MANIFEST" in manifest
    assert "| 02-cart | none yet | none | `/cart`, `src/cart.ts` | /nicodeen:adopt 02-cart in docs/product |" in manifest
    assert "\nBoundary: `/cart`, `src/cart.ts`\n" in spec and "\nDependencies: none\n" in spec and "\n## What it does\n\n## Left out\n" in spec
    assert brief.endswith("\n\n## Cart\n") and "Sign in" not in brief
    code, report = adopt(tmp_path, "check")
    assert code == 1 and report["waiting"] == {"01-sign-in": 1}
    assert report["areas"][0]["findings"][1:] == ["2 ways in with no requirement yet: POST /cart, DELETE /cart. Name each in one, or under Left out with a reason."]
    code, narrower = adopt(tmp_path, "area", "cart", "--covers", "/cart")  # A border that the user corrects changes in both places.
    assert code == 0 and narrower["areas"][0]["covered"] == ["/cart", "src/cart.ts"]
    assert "| `/cart` |" in (tmp_path / "docs/product/project-manifest.md").read_text(encoding="utf-8") and "\nBoundary: `/cart`\n" in (tmp_path / "docs/product/02-cart/spec.md").read_text(encoding="utf-8")
    assert (tmp_path / "docs/product/requirements.md").read_text(encoding="utf-8") == brief


@pytest.mark.skipif(os.name == "nt", reason="Windows keeps no such modes")
def test_every_file_of_an_area_can_be_read_by_others(root):
    assert {path.name: path.stat().st_mode & 0o777 for path in (root / "docs/product").rglob("*") if path.is_file()} == dict.fromkeys(("requirements.md", "project-manifest.md", "spec.md", "observed.json"), 0o644)


def test_several_areas_are_noted_at_once_and_say_what_they_share(tmp_path):
    shop(tmp_path)
    code, noted = adopt(tmp_path, "area", "cart=src/cart.ts", "Taking back=DELETE *, /returns", "--later")
    assert (code, noted["error"]) == (1, "/returns covers no way in and no file. adopt survey --all lists the names.") and not (tmp_path / "docs").exists()
    code, noted = adopt(tmp_path, "area", "cart=src/cart.ts,/cart", "Taking back=DELETE *", "--later")
    assert code == 0 and [(one["area"], [way["name"] for way in one["list"]], one["elsewhere"]) for one in noted["areas"]] == [("01-cart", ["POST /cart"], {"02-taking-back": 1}), ("02-taking-back", ["DELETE /cart"], {})]
    assert noted["in_no_area"] == {"ways": 1, "examples": ["GET /health"]} and noted["next_action"] == "Take over the first with adopt area 01-cart."
    assert adopt(tmp_path, "check")[1]["waiting"] == {"01-cart": 1, "02-taking-back": 1}
    assert "01-cart waits: 1 way in\n  1 more way in that it covers belongs to 02-taking-back, which names it more closely." in shown(tmp_path, "area", "cart", "--later")
    assert adopt(tmp_path, "area", "taking back")[0] == 0 and (tmp_path / "docs/product/02-taking-back/spec.md").is_file()  # The next one that waits.


def test_a_name_or_an_address_says_more_than_a_file(tmp_path):
    shop(tmp_path)
    assert adopt(tmp_path, "area", "returns=DELETE *", "store=src/cart.ts", "--later")[0] == 0
    assert adopt(tmp_path, "check")[1]["waiting"] == {"01-returns": 1, "02-store": 1}


@pytest.mark.parametrize("cover,kept", [("page /*", "page /[*]"), ("page /shop/[id]", "page /shop/[id]"), ("page /(login|signup)", "page /(login?signup)")])
def test_the_full_name_of_a_way_in_is_for_that_one_alone(tmp_path, cover, kept):
    """Names hold signs that mean something else in a glob, and one that would end a cell of the manifest's table."""
    routes = "".join(f'<Route path="{path}" element={{<Page />}} />' for path in ("/*", "/shop/[id]", "/shop/ab", "/(login|signup)"))
    write(tmp_path, {"package.json": '{"dependencies": {"react-router-dom": "6"}}', "src/app.jsx": f'import {{ Routes, Route }} from "react-router-dom";\nexport const App = () => <Routes>{routes}</Routes>;\n'})
    code, noted = adopt(tmp_path, "area", "shop", "--covers", cover)
    assert code == 0 and noted["areas"][0]["covers"] == [kept] and [one["name"] for one in noted["areas"][0]["list"]] == [cover]


def test_nothing_taken_over_yet_is_no_failure(tmp_path):
    shop(tmp_path)
    code, report = adopt(tmp_path, "check")
    assert (code, report["status"], report["areas"], report["findings"]) == (0, "not-started", [], [])
    assert report["next_action"] == "Nothing of this codebase is taken over yet: begin with adopt survey, then adopt area NAME --covers GLOB."
    assert "Status" not in shown(tmp_path, "check")
    for named in (("--planning-dir", "docs/product"), ("--area", "01-cart")):  # Whoever names it expects it to be there.
        code, report = adopt(tmp_path, "check", *named)
        assert code == 1 and report["error"]


@pytest.mark.parametrize("args,error", [
    (("cart",), "Say what belongs to it, as in --covers '/api/cart' --covers 'src/cart/**' --covers 'table Cart*'."),
    (("cart", "--covers", "/carts"), "/carts covers no way in and no file. Near it: /cart."),
    (("cart=/cart", "basket=/cart"), "cart covers /cart already. Where two areas overlap, a way in belongs to the one with the longer glob, and to a name or address before a file: say more closely what this one has."),
    (("cart=/cart", "Cart=/health"), "cart is there twice."),
    (("cart", "health", "--covers", "/cart"), "--covers is for one area. Name several as in 'cart=/api/cart,src/cart/**' 'sign-in=/login'."),
    (("cart", "--covers", "/(basket|x)"), "/(basket?x) covers no way in and no file. adopt survey --all lists the names."),
    (("cart", "--covers", "/`cart`"), "'/`cart' can't stand in a table: write a * for what it holds."),
    (("!", "--covers", "/cart"), "Give the area a name that a product person would use, such as sign-in.")])
def test_an_area_that_would_cover_nothing_is_refused(tmp_path, args, error):
    shop(tmp_path)
    assert adopt(tmp_path, "area", *args) == (1, {"success": False, "status": "invalid", "error": error})
    assert not (tmp_path / "docs").exists()


def test_two_areas_never_have_the_same_glob(root):
    code, refused = adopt(root, "area", "basket", "--covers", "/health", "--covers", "/cart")
    assert code == 1 and refused["error"].startswith("01-cart covers /cart already.")
    assert adopt(root, "area", "cart", "--covers", "/cart", "--covers", "src/cart.ts")[0] == 0


def test_a_clean_area_passes(root):
    code, report = adopt(root, "check")
    assert (code, report["status"], report["findings"], report["areas"][0]["findings"]) == (0, "clean", [], [])
    assert states(root) == {"REQ-CART-01": "unproven", "REQ-CART-02": "unproven"}
    assert report["in_no_area"] == {"ways": 1, "examples": ["GET /health"]}
    said = shown(root, "check")
    assert "01-cart: 2 requirements: 2 unproven" in said and "  REQ-CART-02 Empty the cart: unproven. no test calls it yet" in said
    assert "| 01-cart | REQ-CART-01, REQ-CART-02 | none |" in (root / "docs/product/project-manifest.md").read_text(encoding="utf-8")


def test_changed_code_makes_its_requirement_stale(root):
    since = json.loads((root / "docs/product/01-cart/observed.json").read_text(encoding="utf-8"))["requirements"]["REQ-CART-01"]["commit"]
    edit(root, "src/cart.ts", "count > 10", "count > 100")
    assert states(root) == {"REQ-CART-01": "stale", "REQ-CART-02": "unproven"}
    assert found(root) == [f"REQ-CART-01 may no longer be true: src/cart.ts#addItem changed. See it with git diff {since[:9]} -- src/cart.ts."]
    code, report = adopt(root, "record", "--area", "01-cart")  # Nobody said that they looked at it.
    assert code == 1 and report["recorded"] == []
    edit(root, PRODUCT, "at most ten", "at most a hundred")
    code, report = adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")
    assert (code, report["recorded"]) == (0, ["REQ-CART-01"])


def test_a_change_within_the_same_lines_asks_for_no_other_numbers(root):
    edit(root, SPEC, "`src/cart.ts#addItem`", "`src/cart.ts#L4-L6`")
    assert adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")[0] == 0
    commit(root)
    edit(root, "src/cart.ts", "export async function addItem(req, res) {\n  const { id, count } = req.body;\n  if (count > 10)", "export async function addItem(req, reply) {\n  const { id, count } = req.query;\n  if (count > 9)")
    assert found(root)[0].endswith(" -- src/cart.ts.")
    assert adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")[0] == 0


def test_comments_layout_and_other_code_change_nothing(root):
    write(root, {"src/cart.ts": "// The cart.\nconst first = 1;\n" + CART.replace("  await db.items.insert({ id, count });", "\n  // Keep it.\n  await db.items.insert({\n    id,\n    count,\n  });")})
    assert adopt(root, "check")[0] == 0


@pytest.mark.parametrize("change,finding", [
    (lambda root: edit(root, PRODUCT, "at most ten", "at most nine"), "its sentence changed."),
    (lambda root: edit(root, "src/cart.ts", "function addItem", "function putItem"), "src/cart.ts defines no addItem any more"),
    (lambda root: (edit(root, SPEC, "`src/cart.ts#emptyCart`", "`src/app.ts#L6`"), edit(root, "src/cart.ts", "deleteAll", "delete")), "src/cart.ts#emptyCart is no longer cited, and its code changed."),
    (lambda root: (root / "src/cart.ts").unlink(), "src/cart.ts is not there any more")])
def test_whatever_a_requirement_rests_on_counts(root, change, finding):
    change(root)
    assert any("may no longer be true" in one and finding in one for one in found(root)), found(root)


@pytest.mark.parametrize("old,new,own", [
    ("`src/cart.ts#addItem`", "`src/cart.ts#addItem`, `src/app.ts#app`", "REQ-CART-01"),
    ("`src/cart.ts#emptyCart`", "`src/app.ts#L6`", "REQ-CART-02")])
def test_an_entry_that_cites_other_code_is_recorded_again_without_being_named(root, old, new, own):
    """The code is as it was, so nobody has to look again whether the sentence holds."""
    edit(root, SPEC, old, new)
    assert found(root) == [f"{own}: its entry cites other code now. Run adopt record --area 01-cart."] and states(root)[own] == "pending"
    code, report = adopt(root, "record", "--area", "01-cart")
    assert (code, report["recorded"]) == (0, [own])


def test_what_is_not_recorded_protects_nothing_and_says_so(root):
    write(root, {PRODUCT: BRIEF + "- REQ-CART-03: Whoever asks for the health of the shop gets an empty answer.\n"})
    edit(root, SPEC, "## Left out\n", "### REQ-CART-03 Answer that it runs\n\n- Ways in: `GET /health`\n- Code: `src/app.ts#app`\n- Proof: none: no test calls it\n\n## Left out\n")
    assert found(root) == ["REQ-CART-03: not recorded yet. Run adopt record --area 01-cart."]
    assert "Run adopt record --area 01-cart." in shown(root, "check")


def test_code_that_moved_says_where_it_went(root):
    write(root, {"src/cart.ts": 'export * from "./items";\n', "src/items.ts": CART})
    assert "The same code stands at src/items.ts#addItem now." in found(root)[0]


def test_lines_that_only_shifted_stay_true_and_say_so(root):
    edit(root, SPEC, "`src/cart.ts#emptyCart`", "`src/cart.ts#L10-L13`")
    assert adopt(root, "check")[0] == 0  # The same code by another name.
    assert adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-02")[0] == 0
    write(root, {"src/cart.ts": "const first = 1;\n" + CART})
    code, report = adopt(root, "check")
    assert (code, report["areas"][0]["notes"]) == (0, ["REQ-CART-02: src/cart.ts#L10-L13 is now src/cart.ts#L11-L14; correct the spec."])


@pytest.mark.parametrize("cart,now,says", [
    ("const first = 1;\n" + CART, "src/cart.ts#L4-L8", "REQ-CART-01: src/cart.ts#L3-L7 is now src/cart.ts#L4-L8; correct the spec."),
    ("const first = 1;\n" + CART.replace("  await db", "  audit(id);\n  await db", 1), "src/cart.ts#L4-L9", STILL),
    (CART.replace("count > 10", "count >= 11").replace("  res.status(201).end();\n", "", 1), "src/cart.ts#L3-L6", STILL),
    (CART.replace("const { id, count } = req.body;\n  if (count > 10) return", "const { id, count } = req.body;\n\n  audit(id);\n  if (count > 10) return"), "src/cart.ts#L3-L9", STILL),
    (CART.replace("export async function addItem(req, res) {", "const most = 10;\nexport async function addItem(req, res, most = 10) {"), "src/cart.ts#L3-L8", STILL),
    (CART.replace('import { db } from "./db";\n\n', 'import { db } from "./db";\n').replace("count > 10", "count > 9"), "src/cart.ts#L2-L6", STILL)])
def test_lines_that_stand_elsewhere_are_corrected_before_they_are_recorded_again(root, cart, now, says):
    """Whoever names a requirement has read what changed, not that its old numbers name other code now."""
    edit(root, SPEC, "`src/cart.ts#addItem`", "`src/cart.ts#L3-L7`")
    assert adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")[0] == 0
    commit(root)
    before = (root / "docs/product/01-cart/observed.json").read_bytes()
    write(root, {"src/cart.ts": cart})
    said = [*found(root), *adopt(root, "check")[1]["areas"][0]["notes"]]
    assert len(said) == 1 and said[0].endswith(says.format(now=now))
    code, report = adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")
    assert (code, report["recorded"], report["not_recorded"]) == (1, [], ["REQ-CART-01"]) and (root / "docs/product/01-cart/observed.json").read_bytes() == before
    assert report["next_action"] == "Put right what the lines above say, then record REQ-CART-01 again."
    edit(root, SPEC, "`src/cart.ts#L3-L7`", f"`{now}`")
    code, report = adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")
    assert (code, report["recorded"], found(root)) == (0, ["REQ-CART-01"], [])


@pytest.mark.parametrize("setting", ["interHunkContext", "-diff"])
def test_no_setting_of_git_changes_where_lines_are_said_to_stand(root, setting):
    edit(root, SPEC, "`src/cart.ts#addItem`", "`src/cart.ts#L3-L7`")
    assert adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")[0] == 0
    if setting == "-diff":
        write(root, {".gitattributes": "*.ts -diff\n"})
    else:
        git(root, "config", f"diff.{setting}", "10")
    commit(root)
    write(root, {"src/cart.ts": "const first = 1;\n" + CART.replace("  await db", "  audit(id);\n  await db", 1)})
    assert found(root)[0].endswith(STILL.format(now="src/cart.ts#L4-L9"))


def test_lines_that_are_gone_leave_nothing_to_others_at_their_numbers(root):
    edit(root, SPEC, "`src/cart.ts#addItem`", "`src/cart.ts#L4-L5`")
    assert adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")[0] == 0
    commit(root)
    edit(root, "src/cart.ts", "  const { id, count } = req.body;\n  if (count > 10) return res.status(400).end();\n", "")
    assert found(root)[0].endswith("If it still is, cite by its name what does it now, as the lines of src/cart.ts#L4-L5 are gone.")
    code, report = adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")
    assert (code, report["recorded"], report["not_recorded"]) == (1, [], ["REQ-CART-01"])


def test_a_way_in_that_the_survey_misses_names_its_file(root):
    write(root, {"templates/bash.txt": "z() {\n  cd \"$1\"\n}\n"})
    edit(root, SPEC, "- Ways in: `DELETE /cart`", "- Ways in: `DELETE /cart`, `z <words>` (`templates/bash.txt`)")
    assert found(root) == []


def test_a_reason_may_name_code(root):
    edit(root, SPEC, "## Left out\n", "## Left out\n\n- `GET /health`, `/status*`: `src/app.ts` answers it with nothing: see `GET /cart`\n")
    assert forge.observed.read(root / "docs/product/01-cart").left_out == dict.fromkeys(["GET /health", "/status*"], "`src/app.ts` answers it with nothing: see `GET /cart`")


def test_record_says_what_it_could_not_record(root):
    edit(root, SPEC, "`src/cart.ts#emptyCart`", "`src/cart.ts#nothing`")
    code, report = adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-02")
    assert (code, report["recorded"], report["not_recorded"]) == (1, [], ["REQ-CART-02"])
    assert "Recorded: nothing new\nNot recorded, for what the lines below say: REQ-CART-02" in shown(root, "record", "--req", "REQ-CART-02")


def test_new_and_vanished_ways_in_are_found(root):
    edit(root, "src/app.ts", 'app.delete("/cart", emptyCart);', 'app.delete("/cart/all", emptyCart);\napp.put("/cart", addItem);')
    assert found(root) == ["New way in: DELETE /cart/all (src/cart.ts:10). Name it in a requirement, or under Left out with a reason.",
                           "New way in: PUT /cart (src/cart.ts:3). Name it in a requirement, or under Left out with a reason.",
                           "Gone: REQ-CART-02 names DELETE /cart, which is not there now. DELETE /cart/all is new: has it a new name?"]
    edit(root, SPEC, "## Left out\n", "## Left out\n\n- `PUT /cart`: the old app still sends it, see src/app.ts\n- `/cart/*`: nothing links to it\n")
    edit(root, SPEC, "- Ways in: `DELETE /cart`", "- Ways in: `DELETE /cart/all`")
    assert found(root) == []


def test_a_new_method_of_a_listed_address_is_new_there(tmp_path):
    """Whoever takes over two methods of an address has to hear of a third, and not of the one that was there before."""
    shop(tmp_path)
    edit(tmp_path, "src/app.ts", 'app.get("/health"', 'app.get("/cart/:id", showCart);\napp.patch("/cart/:id", changeCart);\napp.get("/health"')
    adopt(tmp_path, "area", "cart", "--covers", "GET /cart/:id")
    edit(tmp_path, "docs/product/01-cart/spec.md", "## Left out\n", "## Left out\n\n- `GET /cart/:id`: nobody opens it\n")
    adopt(tmp_path, "record", "--area", "01-cart")
    assert adopt(tmp_path, "check")[1]["in_no_area"]["examples"] == ["POST /cart", "DELETE /cart", "PATCH /cart/:id", "GET /health"]
    edit(tmp_path, "src/app.ts", 'app.get("/health"', 'app.delete("/cart/:id", dropCart);\napp.delete("/cart/:id/lines", dropLines);\napp.get("/health"')
    assert [one for one in found(tmp_path) if "New" in one] == ["New way in: DELETE /cart/:id (src/app.ts:8). Name it in a requirement, or under Left out with a reason."]
    assert "DELETE /cart/:id/lines" in adopt(tmp_path, "check")[1]["in_no_area"]["examples"]


def test_what_takes_every_other_address_claims_nothing(root):
    """`page /*` of an area and the files that another program serves at `/*` have nothing in common."""
    write(root, {"src/pages.tsx": '<Route path="/*" element={<Shop />} />;\n', "tools/serve.ts": 'import express from "express";\nconst app = express();\napp.use(express.static("build"));\n'})
    edit(root, SPEC, "Boundary: `/cart`", "Boundary: `/cart`, `page /*`")
    edit(root, SPEC, "- Ways in: `POST /cart`", "- Ways in: `POST /cart`, `page /*`")
    code, payload = adopt(root, "record", "--req", "REQ-CART-01")
    assert (code, payload["findings"], payload["areas"][0]["findings"]) == (0, [], []) and "GET /*" in payload["in_no_area"]["examples"]


def test_a_way_in_that_was_recorded_later_is_known_to_vanish(root):
    edit(root, SPEC, "## Left out\n", "## Left out\n\n- `GET /health`: only the load balancer asks\n")
    (root / "docs/product/01-cart/observed.json").unlink()
    assert adopt(root, "record", "--area", "01-cart")[0] == 0
    edit(root, "src/app.ts", 'app.delete("/cart", emptyCart);\napp.get("/health", (req, res) => res.end());\n', "")
    assert found(root) == ["Gone: REQ-CART-02 names DELETE /cart, which is not there now.", "Gone: Left out names GET /health, which is not there now."]


@pytest.mark.parametrize("sentence,finding", [
    ("Adding a product probably puts it into the cart.", "REQ-CART-01 guesses (probably): read the code or run it, then say what happens, or list it as odd."),
    ("Adding a product should put it into the cart.", "REQ-CART-01 says what is wanted (should), not what happens today."),
    ("Adding a product to the cart is handled correctly.", "REQ-CART-01 says 'correctly': say what happens instead."),
    ("Adds products.", "REQ-CART-01 says too little: who does what, and what happens then?"),
    ("`count` probably stays under ten in every cart.", "REQ-CART-01 guesses (probably): read the code or run it, then say what happens, or list it as odd."),
    ("`cart.db` holds the items for `7` days.", None),
    ('A cart that is full shows "You might want to pay first" and stays as it is.', None)])
def test_a_sentence_says_what_happens(root, sentence, finding):
    write(root, {PRODUCT: BRIEF.replace("Whoever posts a product and a count of at most ten gets it into the cart and the answer 201.", sentence)})
    assert (finding in found(root)) if finding else [one for one in found(root) if "its sentence changed" not in one] == []


@pytest.mark.parametrize("old,new,finding", [
    ("- Code: `src/cart.ts#emptyCart`\n", "", "REQ-CART-02: say where it lives, as in Code: `src/cart.ts#addItem`."),
    ("- Proof: none: no test calls it yet", "- Proof: none", "REQ-CART-02: name the test that proves it, or write Proof: none, and why."),
    ("### REQ-CART-02 Empty the cart", "### REQ-CART-02", "REQ-CART-02: give it a title of a few words."),
    ("### REQ-CART-02 Empty the cart", "### REQ-CART-01 Empty the cart", "REQ-CART-01 has two entries."),
    ("### REQ-CART-02 Empty the cart", "### REQ-CART-03 Empty the cart", "REQ-CART-03 has no sentence in requirements.md: say there what the product does."),
    ("### REQ-CART-02 Empty the cart", "### REQ-CART-03 Empty the cart", "REQ-CART-02 stands in requirements.md, but no area and no planned unit has it."),
    ("`tests/cart.test.ts#adds a product`,", "`src/cart.ts#emptyCart`, `src/cart.ts#nothing`,", "REQ-CART-01: src/cart.ts defines no nothing."),
    ("- Ways in: `DELETE /cart`", "- Ways in: `DELETE /carts`", "REQ-CART-02 names DELETE /carts, which adopt survey does not list. It has DELETE /cart. If it is a way in all the same, add its file, as in `z` (`templates/bash.txt`)."),
    ("- Ways in: `DELETE /cart`", "- Ways in: `DELETE /cart`, `cartctl` (`bin/cartctl`)", "REQ-CART-02 names cartctl in bin/cartctl, which is not there."),
    ("- Proof: none: no test calls it yet", "- Proof: none: no test calls it yet\n- Break: `deleteAll` to `delete`", "REQ-CART-02: write a break as `old text` -> `new text`, both in backticks."),
    ("## Left out\n", "## Left out\n\n- `GET /health`\n", "Under Left out, write each way in with its reason, as in - `GET /debug`: only answers in development. This does not: - `GET /health`")])
def test_an_entry_that_says_too_little_is_named(root, old, new, finding):
    edit(root, SPEC, old, new)
    assert finding in found(root)


ODD = "|---|---|---|---|---|\n"


@pytest.mark.parametrize("row,finding,note", [
    ("| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | open | |", None, "ODD-CART-01 waits for the user: Emptying needs no sign-in. Keep, fix or drop?"),
    ("| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | keep: REQ-CART-02 | it is a kiosk |", None, None),
    ("| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | keep: REQ-CART-02 | |", "ODD-CART-01: only the user rules on odd behavior; quote their words.", None),
    ("| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | fix | do it |", "ODD-CART-01: name the requirement that its ruling became, as in fix: REQ-CART-07.", None),
    ("| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | fix: REQ-CART-09 | do it |", "ODD-CART-01 became REQ-CART-09, which has no sentence in requirements.md.", None),
    ("| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#gone` | open | |", "ODD-CART-01: src/cart.ts defines no gone.", "ODD-CART-01 waits for the user: Emptying needs no sign-in. Keep, fix or drop?"),
    ("| ODD-CART-01 | Emptying needs no sign-in. | | open | |", "ODD-CART-01: say what happens and in which code, as in `src/cart.ts#addItem`.", "ODD-CART-01 waits for the user: Emptying needs no sign-in. Keep, fix or drop?"),
    ("| 1 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | later | |", "1 under Odd behavior needs an ID such as ODD-CART-01 and a ruling: open, keep, fix or drop.", None)])
def test_odd_behavior_waits_for_the_user(root, row, finding, note):
    edit(root, SPEC, ODD, f"{ODD}{row}\n")
    adopt(root, "record", "--area", "01-cart")
    code, report = adopt(root, "check")
    assert report["areas"][0]["findings"] == ([finding] if finding else []) and code == bool(finding)
    assert report["areas"][0]["notes"] == ([note] if note else [])


def test_an_odd_row_follows_its_code_until_the_user_rules(root):
    waits = "ODD-CART-01 waits for the user: Ten are allowed, eleven are not. Keep, fix or drop?"

    def told():
        report = adopt(root, "check")[1]["areas"][0]
        return report["notes"], [one for one in report["findings"] if "ODD" in one]

    edit(root, SPEC, ODD, f"{ODD}| ODD-CART-01 | Ten are allowed, eleven are not. | `src/cart.ts#L5` | open | |\n")
    assert told() == ([waits], ["ODD-CART-01: not recorded yet. Run adopt record --area 01-cart."])
    assert adopt(root, "record", "--area", "01-cart")[1]["recorded"] == ["ODD-CART-01"] and told() == ([waits], [])
    write(root, {"src/cart.ts": f"// The cart.\n\n{CART}"})
    assert told() == (["ODD-CART-01: src/cart.ts#L5 is now src/cart.ts#L7; correct the spec.", waits], [])
    edit(root, "src/cart.ts", "count > 10", "count > 20")
    [again, _], findings = told()
    assert again.startswith("ODD-CART-01 may no longer happen: src/cart.ts#L5 changed. See it with git diff ") and again.endswith(". If it still does, cite src/cart.ts#L7 instead of src/cart.ts#L5 and run adopt record --req ODD-CART-01. If not, take its row out.") and findings == []
    adopt(root, "record", "--area", "01-cart")  # Only whoever names the row has looked again,
    code, report = adopt(root, "record", "--req", "ODD-CART-01")  # and line 5 holds other code now.
    assert (code, report["not_recorded"], told()[0][0]) == (1, ["ODD-CART-01"], again)
    edit(root, SPEC, "`src/cart.ts#L5`", "`src/cart.ts#L7`")
    assert told()[0][0].startswith("ODD-CART-01 may no longer happen: src/cart.ts#L5 is no longer cited, and its code changed. See it with git diff ")
    assert adopt(root, "record", "--req", "ODD-CART-01")[1]["recorded"] == ["ODD-CART-01"] and told() == ([waits], [])
    commit(root)
    edit(root, "src/cart.ts", "count > 20", "count > 30")
    assert told()[0][0].endswith(" -- src/cart.ts. If it still does, run adopt record --req ODD-CART-01. If not, take its row out.")
    edit(root, SPEC, "| `src/cart.ts#L7` | open | |", "| `src/cart.ts#L7` | keep: REQ-CART-01 | that is on purpose |")
    write(root, {"src/cart.ts": CART})
    assert told() == ([], [])


def test_two_odd_rows_never_share_an_id(root):
    edit(root, SPEC, ODD, ODD + "| ODD-CART-01 | Emptying needs no sign-in. | `src/cart.ts#emptyCart` | open | |\n" * 2)
    assert "ODD-CART-01 has two rows." in found(root)


def test_a_later_change_meets_the_area_as_a_rule(root):
    def met(touched):
        rules = json.loads(helper("rules", "select", "--target-dir", str(root), "--touched", touched)[1])["rules"]
        return [one for one in rules if one["id"] == "OBSERVED-01-cart"]

    [rule] = met("src/cart.ts")
    assert rule["level"] == "MUST" and "REQ-CART-01 Put a product in the cart; REQ-CART-02 Empty the cart" in rule["text"] and "`docs/product/requirements.md`" in rule["text"]
    assert met("src/app.ts") == []
    write(root, {SPEC: (root / SPEC).read_text(encoding="utf-8").replace(ENTRIES, "")})
    adopt(root, "record", "--area", "01-cart")
    assert not list((root / ".nicodeen/rules").glob("observed-*"))


@pytest.mark.parametrize("old,new", [('"version": 1', '"version": 9'), ('"sha": "', '"hash": "'), ('"requirements": {', '"requirements": {"REQ-CART-09": [], '),
                                     ('"sentence": "', '"proof": {"argv": ["npm", "test"]}, "sentence": "')])
def test_a_record_of_another_release_is_refused_not_overwritten(root, old, new):
    path = root / "docs/product/01-cart/observed.json"
    text = path.read_text(encoding="utf-8").replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    assert "is no record this release of nicodeen can read" in found(root)[0]
    code, report = adopt(root, "record", "--area", "01-cart")
    assert code == 1 and "is no record this release" in report["error"] and path.read_text(encoding="utf-8") == text


def rule(root):
    return (root / RULE).read_text(encoding="utf-8")


def third(root):
    """Give the area another requirement, as another agent may while a long run goes on."""
    write(root, {PRODUCT: (root / PRODUCT).read_text(encoding="utf-8") + "- REQ-CART-03: Whoever asks for the health of the shop gets an empty answer.\n"})
    edit(root, SPEC, "\n## Left out\n", "\n### REQ-CART-03 Say that it runs\n\n- Ways in: `GET /health`\n- Code: `src/app.ts#L6`\n- Proof: none: no test calls it yet\n\n## Left out\n")


@pytest.mark.parametrize("old,new,told", [
    ('"/cart", addItem', '"/cart", requireUser, addItem', "POST /cart led to `addItem` and leads to `requireUser, addItem` now (src/app.ts:4)"),
    ('"/cart", addItem', '"/cart", emptyCart', "POST /cart led to `addItem` and leads to `emptyCart` now (src/app.ts:4)")])
def test_a_route_that_leads_elsewhere_is_told(root, old, new, told):
    edit(root, "src/app.ts", old, new)
    told = [f"REQ-CART-01 may no longer be true: {told}. If its sentence still holds, run adopt record --req REQ-CART-01."]
    assert found(root) == told
    assert adopt(root, "record", "--area", "01-cart")[1]["recorded"] == [] and found(root) == told  # Nobody said that they looked at it.
    assert adopt(root, "record", "--req", "REQ-CART-01")[0] == 0 and found(root) == []


def test_a_route_that_is_only_laid_out_anew_leads_where_it_led(root):
    edit(root, "src/app.ts", 'app.post("/cart", addItem);', '// Adds.\napp.post(\n  "/cart",\n  addItem, // The handler.\n);')
    assert found(root) == []


def test_a_name_that_finds_other_code_is_not_recorded_by_mistake(root):
    """A name means the outermost that has it, so a new function can take the name of a method."""
    held = f"{CART}\nexport class Cart {{\n  total(items) {{\n    return items.length * 2;\n  }}\n}}\n"
    write(root, {"src/cart.ts": held})
    edit(root, SPEC, "- Code: `src/cart.ts#emptyCart`", "- Code: `src/cart.ts#emptyCart`, `src/cart.ts#total`")
    assert adopt(root, "record", "--req", "REQ-CART-02")[0] == 0
    commit(root, "record the total")
    write(root, {"src/cart.ts": f"{held}\nexport function total(cart) {{\n  return cart.total([]);\n}}\n"})
    told = "REQ-CART-02 may no longer be true: src/cart.ts#total finds other code now, on line 21: what was recorded is src/cart.ts#Cart.total. Cite that. See it with git diff "
    assert [one[:len(told)] for one in found(root)] == [told]
    assert adopt(root, "record", "--req", "REQ-CART-02")[1]["not_recorded"] == ["REQ-CART-02"] and [one[:len(told)] for one in found(root)] == [told]
    edit(root, SPEC, "`src/cart.ts#total`", "`src/cart.ts#Cart.total`")
    assert found(root) == []  # The same code by a closer name, so nobody has to look again.
    edit(root, "src/cart.ts", "items.length * 2", "items.length * 3")
    assert "REQ-CART-02 may no longer be true: " in found(root)[0]


@pytest.mark.parametrize("old,new", [
    ("/nicodeen:adopt 01-cart in docs/product |", " |"), ("/nicodeen:adopt 01-cart in docs/product |", "done |"),
    ("| 01-cart | REQ-CART-01, REQ-CART-02 | none | `/cart`, `src/cart.ts` | /nicodeen:adopt 01-cart in docs/product |\n", "")])
def test_an_area_whose_row_is_lost_is_missed_and_put_back(root, old, new):
    manifest = (root / MANIFEST).read_text(encoding="utf-8")
    edit(root, MANIFEST, old, new)
    astray = "01-cart holds a list of what the code does, and no row of project-manifest.md has it as an area. adopt area cart puts it back."
    code, report = adopt(root, "check")
    assert code == 1 and report["findings"] == [astray]
    assert adopt(root, "record", "--area", "01-cart")[1]["error"] == astray
    assert adopt(root, "area", "health", "--covers", "/health", "--later")[1]["areas"][0]["area"] == "02-health"  # The number stays taken.
    code, back = adopt(root, "area", "cart")
    assert code == 0 and back["next_action"] == "See what that changed with adopt check --area 01-cart."
    row = "| 02-health | none yet | none | `/health` | /nicodeen:adopt 02-health in docs/product |\n"
    assert (root / MANIFEST).read_text(encoding="utf-8").replace("\n02-health", "").replace(row, "") == manifest and adopt(root, "check")[0] == 0


def test_the_table_of_the_manifest_may_have_other_columns(root):
    text = (root / MANIFEST).read_text(encoding="utf-8")
    [header, line, row] = [line for line in text.splitlines() if line.startswith("|")]
    other = "| Goal | Unit | Reqs | Boundary | Dependencies | Command |\n|---|---|---|---|---|---|\n| Sell | 01-cart | REQ-CART-01 | `/cart`, `src/cart.ts` | none | /nicodeen:adopt 01-cart in docs/product |"
    write(root, {MANIFEST: text.replace("\n".join((header, line, row)), other)})
    assert adopt(root, "area", "health", "--covers", "/health")[0] == 0 and adopt(root, "record", "--area", "01-cart")[0] == 0
    assert [line for line in (root / MANIFEST).read_text(encoding="utf-8").splitlines() if "-" in line and line.startswith("| ")] == [
        "| Sell | 01-cart | REQ-CART-01, REQ-CART-02 | `/cart`, `src/cart.ts` | none | /nicodeen:adopt 01-cart in docs/product |",
        "|  | 02-health | none yet | `/health` | none | /nicodeen:adopt 02-health in docs/product |"]


def test_two_areas_with_one_number_are_told_apart(root):
    """As two branches leave them that each took over an area."""
    adopt(root, "area", "health", "--covers", "/health", "--later")
    adopt(root, "area", "store", "--covers", "src/app.ts", "--later")
    text = (root / MANIFEST).read_text(encoding="utf-8")
    write(root, {MANIFEST: text.replace("03-store", "02-store")})
    assert found(root) == ["project-manifest.md has the number of 02-store twice: make it 03-store, its folder and everywhere in that file, move its line and its row to the end, then run adopt record --area 03-store."]
    write(root, {MANIFEST: text})
    assert found(root) == []


@pytest.mark.parametrize("ignored,named", [("docs/\n", "docs/product/requirements.md"), ("*.json\n", "docs/product/AREA/observed.json"), ("docs/*/project-manifest.md\n", "docs/product/project-manifest.md")])
def test_a_list_that_git_ignores_is_refused(tmp_path, ignored, named):
    shop(tmp_path)
    write(tmp_path, {".gitignore": ignored})
    code, refused = adopt(tmp_path, "area", "cart", "--covers", "/cart")
    assert code == 1 and refused["error"] == f"Git ignores {named}, so nobody else would get the list. Take that out of .gitignore, or name another folder with --planning-dir."
    assert not (tmp_path / "docs").exists()


@pytest.mark.skipif(os.name == "nt", reason="Windows asks for a right to make links")
def test_a_list_never_leaves_the_repository_by_a_link(tmp_path, tmp_path_factory):
    shop(tmp_path)
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    (tmp_path / "docs").symlink_to(elsewhere)
    code, refused = adopt(tmp_path, "area", "cart", "--covers", "/cart")
    assert code == 1 and refused["error"].endswith("lies outside this repository: the list belongs to the code.") and not list(elsewhere.iterdir())


def test_a_rule_that_is_not_there_or_guards_too_much_is_told(root):
    text = rule(root)
    (root / RULE).unlink()
    code, report = adopt(root, "check")
    assert (code, report["areas"][0]["notes"]) == (0, [f"{RULE} is not there, so no later plan or review is told to keep what 01-cart does. adopt record --area 01-cart writes it."])
    adopt(root, "record", "--area", "01-cart")
    assert rule(root) == text and adopt(root, "check")[1]["areas"][0]["notes"] == []
    write(root, {PRODUCT: BRIEF.replace("- REQ-CART-02: Emptying the cart deletes every item in it, whoever put it there.\n", "")})
    edit(root, SPEC, ENTRIES[ENTRIES.index("### REQ-CART-02"):], "")
    edit(root, SPEC, "## Left out\n", "## Left out\n\n- `DELETE /cart`: goes away next week\n")
    assert found(root) == [f"{RULE} still guards REQ-CART-02, which 01-cart has no entry for. adopt record --area 01-cart puts that right.",
                           "The row of 01-cart in project-manifest.md names other requirements than its spec: adopt record --area 01-cart puts that right."]
    assert adopt(root, "record", "--area", "01-cart")[0] == 0 and "REQ-CART-02" not in rule(root)


def test_nobodys_own_rule_is_overwritten(root):
    own = "---\nmetadata:\n  actual:\n    status: active\n---\n- **TEAM-7** MUST: Ask Kim first.\n"
    write(root, {RULE: own})
    says = f"{RULE} holds another rule than OBSERVED-01-cart, which would overwrite it: give that file another name."
    assert found(root) == [says]
    before = (root / "docs/product/01-cart/observed.json").read_bytes()
    assert adopt(root, "record", "--req", "REQ-CART-01")[1]["error"] == adopt(root, "prove", "--area", "01-cart", "--", "npm", "test")[1]["error"] == says
    assert (root / RULE).read_text(encoding="utf-8") == own and (root / "docs/product/01-cart/observed.json").read_bytes() == before


def test_two_folders_with_an_area_of_the_same_name_have_a_rule_each(root):
    kiosk = str(root / "docs/kiosk")
    adopt(root, "area", "cart", "--covers", "/health", "--planning-dir", kiosk)
    write(root, {"docs/kiosk/requirements.md": "# Kiosk\n\n- REQ-KIOSK-01: Asking for the health of the shop gets an empty answer.\n"})
    edit(root, "docs/kiosk/01-cart/spec.md", "## What it does\n", "## What it does\n\n### REQ-KIOSK-01 Say that it runs\n\n- Ways in: `GET /health`\n- Code: `src/app.ts#L6`\n- Proof: none: too small\n")
    code, payload = adopt(root, "record", "--area", "01-cart", "--planning-dir", kiosk)
    assert code == 0 and payload["rule"] == ".nicodeen/rules/observed-docs-kiosk-01-cart.md"
    assert "**OBSERVED-docs-kiosk-01-cart** MUST: " in (root / payload["rule"]).read_text(encoding="utf-8") and "REQ-CART-01" in rule(root)
    for folder in (kiosk, str(root / "docs/product")):
        assert not [one for one in adopt(root, "check", "--planning-dir", folder)[1]["findings"] if "rules/" in one]
    shutil.rmtree(root / "docs/kiosk")
    assert adopt(root, "check")[1]["findings"] == [f"{payload['rule']} guards an area that no list has any more: delete it."]


@pytest.mark.parametrize("line,now", [
    ("**Boundary:** `/cart`, `src/cart.ts`", "**Boundary:** `/cart`, `/health`"), ("- **Boundary: `/cart`, `src/cart.ts`** (Kim's)", "- **Boundary: `/cart`, `/health`** (Kim's)"),
    ("boundary: src/cart.ts", "Boundary: `/cart`, `/health`"), ("Boundary:", "Boundary: `/cart`, `/health`"), ("", "Boundary: `/cart`, `/health`"),
    ("Boundary: `/cart`, `src/cart.ts` (without `/pay`, see `docs`) and more", "Boundary: `/cart`, `/health` (without /pay, see docs) and more"), ("Boundary: `/cart` <!-- was `src/**` -->", "Boundary: `/cart`, `/health` <!-- was src/** -->")])
@pytest.mark.parametrize("end", ["\n", "\r\n"])
def test_an_area_that_covers_more_says_so_however_its_boundary_is_written(root, line, now, end):
    before = (root / SPEC).read_text(encoding="utf-8")
    assert "Boundary: `/cart`, `src/cart.ts`\n" in before
    text = before.replace("Boundary: `/cart`, `src/cart.ts`\n", f"{line}\n" if line else "")
    (root / SPEC).write_bytes(text.replace("\n", end).encode())
    assert adopt(root, "area", "cart", "--covers", "/cart", "--covers", "/health")[0] == 0
    assert (root / SPEC).read_bytes().decode() == before.replace("Boundary: `/cart`, `src/cart.ts`\n", f"{now}\n").replace("\n", end)
    assert any("GET /health" in one for one in found(root))


def test_the_rule_of_an_area_that_was_taken_out_is_told(root):
    shutil.rmtree(root / "docs/product")
    write(root, {".nicodeen/rules/observed-01-weather.md": "---\npaths: [src/**]\n---\n- **WEATHER-01** MUST: Look out of the window.\n"})  # Someone's own.
    code, report = adopt(root, "check")
    assert (code, report["status"], report["findings"]) == (1, "findings", [f"{RULE} guards an area that no list has any more: delete it."])
    (root / RULE).unlink()
    assert adopt(root, "check")[0] == 0


def test_a_sentence_that_stands_twice_is_told(root):
    write(root, {PRODUCT: BRIEF + "- REQ-CART-01: Whoever posts a product gets it into the cart, however many there are.\n"})
    assert "REQ-CART-01 has two sentences in requirements.md: keep the one that says what happens." in found(root)
    write(root, {PRODUCT: BRIEF.replace("the answer 201.", "the answer 201.\n  - REQ-CART-02 says how it goes again.") + "\nREQ-CART-01 holds for the kiosk too.\n"})
    assert not [one for one in found(root) if "two sentences" in one]


def test_the_list_of_a_package_reads_the_same_from_the_top_of_its_repository(tmp_path):
    write(tmp_path, {**{f"packages/shop/{name}": text for name, text in SHOP.items()}, "package.json": '{"private": true, "workspaces": ["packages/*"]}', "packages/blog/src/app.ts": 'app.get("/posts", list);\n'})
    git(tmp_path, "init", "-q")
    package = tmp_path / "packages/shop"
    assert adopt(package, "area", "cart", "--covers", "/cart", "--covers", "src/cart.ts")[0] == 0
    write(package, {PRODUCT: BRIEF})
    edit(package, SPEC, "\n## Left out\n", f"{ENTRIES}\n## Left out\n")
    assert adopt(package, "record", "--area", "01-cart")[0] == 0
    kept = (package / "docs/product/01-cart/observed.json").read_text(encoding="utf-8")
    assert found(tmp_path) == found(package) == [] and adopt(tmp_path, "record", "--area", "01-cart")[0] == 0
    assert (package / "docs/product/01-cart/observed.json").read_text(encoding="utf-8") == kept and not (tmp_path / ".nicodeen").exists()


def test_a_list_may_stand_above_the_code_of_its_package(tmp_path):
    write(tmp_path, {f"packages/shop/{name}": text for name, text in SHOP.items()})
    git(tmp_path, "init", "-q")
    package, docs = tmp_path / "packages/shop", tmp_path / "docs/shop"
    assert adopt(package, "area", "cart", "--covers", "/cart", "--covers", "src/cart.ts", "--planning-dir", str(docs))[0] == 0
    write(docs, {"requirements.md": BRIEF})
    edit(docs, "01-cart/spec.md", "\n## Left out\n", f"{ENTRIES}\n## Left out\n")
    code, report = adopt(package, "record", "--area", "01-cart", "--planning-dir", str(docs))
    assert (code, report["rule"]) == (0, ".nicodeen/rules/observed-docs-shop-01-cart.md")
    assert "as `../../docs/shop/requirements.md` words it" in (package / report["rule"]).read_text(encoding="utf-8")
    assert " 01-cart in ../../docs/shop |" in (docs / "project-manifest.md").read_text(encoding="utf-8")
    assert found(package, "--planning-dir", str(docs)) == found(tmp_path) == []


def test_code_that_git_keeps_counts_wherever_it_stands(root):
    """The survey leaves out folders such as `build`; what an entry cites there counts all the same."""
    write(root, {"src/build/run.ts": "export function run(minutes) {\n  return minutes > 10 ? 400 : 201;\n}\n"})
    edit(root, SPEC, "- Code: `src/cart.ts#emptyCart`", "- Code: `src/cart.ts#emptyCart`, `src/build/run.ts#run`")
    adopt(root, "record", "--req", "REQ-CART-02")
    assert found(root) == []
    write(root, {".gitignore": "build/\n"})
    assert found(root) == ["REQ-CART-02 cites src/build/run.ts, which Git ignores or spells differently."]


def test_a_requirement_recorded_while_another_is_proven_stays(root):
    """The run takes the list as it is when it ends, not as it was when it began."""
    asks = f"""from pathlib import Path
import subprocess, sys
root, done = Path({str(root)!r}), Path({str(root)!r}, "done")
if not done.exists():
    done.touch()
    subprocess.run([sys.executable, "-B", {str(SCRIPT)!r}, "adopt", "record", "--target-dir", str(root), "--area", "01-cart"], check=True, capture_output=True)
sys.exit("count > 10" not in Path("src/cart.ts").read_text(encoding="utf-8"))
"""
    write(root, {"check.py": asks})
    edit(root, SPEC, "- Proof: `tests/cart.test.ts#adds a product`,\n  `tests/cart.test.ts#refuses more than ten`", "- Proof: `check.py`")
    adopt(root, "record", "--area", "01-cart")
    before = forge.adopt_proof._begin

    def begin(*args):
        third(root)
        return before(*args)

    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(forge.adopt_proof, "_begin", begin)
        code, report = adopt(root, "prove", "--req", "REQ-CART-01", "--", sys.executable, "check.py")
    assert code == 0 and (root / "done").exists(), report
    assert "REQ-CART-03" in rule(root) and "| 01-cart | REQ-CART-01, REQ-CART-02, REQ-CART-03 |" in (root / MANIFEST).read_text(encoding="utf-8")
    assert states(root)["REQ-CART-03"] == "unproven"


def test_a_change_says_which_commit_to_compare_with(root):
    """The one that holds the code as it was recorded, though the branch it was recorded on is gone."""
    write(root, {"src/cart.ts": CART + "\nexport const NAME = 'cart';\n"})
    kept = commit(root, "name the cart")
    entry = json.loads((root / "docs/product/01-cart/observed.json").read_text(encoding="utf-8"))
    for held in entry["requirements"].values():
        held["commit"] = "0" * 40  # As a squashed branch leaves it.
    write(root, {"docs/product/01-cart/observed.json": json.dumps(entry)})
    commit(root, "record")
    edit(root, "src/cart.ts", "count > 10", "count > 20")
    commit(root, "allow more")
    [told] = found(root)
    since = told.partition("git diff ")[2].partition(" ")[0]
    assert "count > 10" in git(root, "show", f"{since}:src/cart.ts") and kept
    (root / ".git").rename(root.with_name(f"{root.name}-git"))  # Windows deletes none of its read-only files.
    git(root, "init", "-q")
    assert found(root) == ["REQ-CART-01 may no longer be true: src/cart.ts#addItem changed. No commit here holds it as it was recorded."]


def test_code_that_nobody_cites_is_noted_where_a_way_begins(root):
    edit(root, SPEC, "`src/cart.ts#emptyCart`", "`src/app.ts#L5`")
    adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-02")
    edit(root, SPEC, "- Code: `src/cart.ts#addItem`", "- Code: `src/app.ts#L4`")
    adopt(root, "record", "--area", "01-cart", "--req", "REQ-CART-01")
    code, report = adopt(root, "check")
    assert (code, report["areas"][0]["notes"]) == (0, ["No requirement cites src/cart.ts, where POST /cart, DELETE /cart begin: a break there goes unnoticed. Cite the line that calls the rest."])


def test_the_list_works_from_another_checkout_and_without_git(root, tmp_path_factory):
    other = tmp_path_factory.mktemp("other") / "shop"
    shutil.copytree(root, other, ignore=shutil.ignore_patterns(".git"))
    code, report = adopt(other, "check")
    assert code == 0, report
    edit(other, "src/cart.ts", "count > 10", "count > 11")
    assert adopt(other, "check")[0] == 1
