"""Which lines past changes wrote, where those stand today, and what a change brought itself, in histories of every shape."""

import json
import os
import shutil

import pytest

from search_support import INVOICES, STOCK, ask, commit, forge, shop
from test_undo import git, write


def changes(forge, root, most=300):
    sources, history = forge.own_code.read(root), forge.past_changes.read(root)
    return {change.subject: change for change in forge.past_changes.requests(root, sources, history, most=most)[0]}


def test_a_change_to_two_files_is_found_by_either(shop):
    commit(shop, {"shop/stock.py": (shop / "shop/stock.py").read_text().replace("    return", "    item.count_what_was_promised()\n    return"),
                  "shop/mail.py": (shop / "shop/mail.py").read_text().replace("return address, text", "return address, text, promised_until(address)")}, "Hold what was promised to customers in letters")
    report = ask(shop)["measure"]
    assert report["search"]["within"] == 3 and report["changes"] == 4


def test_words_that_a_change_brought_itself_do_not_count(forge, shop):
    commit(shop, {"shop/stock.py": (shop / "shop/stock.py").read_text() + "\n\nrefunds = 1\nreturned = [item for item in SHELVES if item.returned_by_customer]\n"}, "Count refunds of returned parcels")
    change = changes(forge, shop)["Count refunds of returned parcels"]
    assert change.right.keys() == {"shop/stock.py"} and change.own["shop/stock.py"].said == {"refund": 1, "return": 2}
    assert "none of its words" in ask(shop)["measure"]["failed"][0]["why"]


def test_words_that_stood_there_before_a_change_do_count(forge, shop):
    commit(shop, {"shop/tax.py": "due = invoice.total\n", "shop/till.py": "def close_the_till(till):\n    return till.coins + till.notes\n"}, "Begin with taxes")
    commit(shop, {"shop/tax.py": "due = round(invoice.total)\n"}, "Round invoice total")
    # One line comes from another file as it is, and one is new here.
    commit(shop, {"shop/tax.py": "due = round(invoice.total)\n\n\ndef coins_of(till):\n    return till.coins + till.notes\n", "shop/till.py": "def close_the_till(till):\n    return coins_of(till)\n"}, "Count coins of the till beside taxes")
    done = changes(forge, shop)
    assert done["Round invoice total"].own["shop/tax.py"].said == {"round": 1}
    moved = done["Count coins of the till beside taxes"]
    assert moved.own["shop/tax.py"].said == {"coin": 1, "till": 1} and moved.own["shop/tax.py"].defines == {"coin": 1}
    # What the till lost and got again stood there before.
    assert not moved.own["shop/till.py"].said
    assert ask(shop)["measure"]["search"]["within"] == 4


@pytest.mark.skipif(os.name != "posix", reason="only a POSIX name may hold any byte")
def test_files_and_names_that_are_not_utf_8(forge, shop):
    text = "# coding: latin-1\n# Preis je Stück\ndef price(parcel):\n    return parcel.weight  # für Größe\n".encode("latin-1")
    (shop / "shop/prices.py").write_bytes(text)
    commit(shop, {}, "Weigh parcels")
    (shop / "shop/prices.py").write_bytes(text.replace(b"parcel.weight", b"parcel.weight * parcel.height"))
    commit(shop, {}, "Height of parcels counts as well")
    assert forge.own_code.read(shop).code["shop/prices.py"].encode() == (shop / "shop/prices.py").read_bytes().replace(b"\xfc", b"?").replace(b"\xf6", b"?").replace(b"\xdf", b"?")
    change = changes(forge, shop)["Height of parcels counts as well"]
    assert change.right.keys() == {"shop/prices.py"} and change.own["shop/prices.py"].said == {"height": 1, "parcel": 1}


def test_where_a_change_stands_is_counted_in_bytes(forge, shop):
    text = '"""Größen von Päckchen."""\n\n\ndef size(parcel):\n    return parcel.width\n'
    commit(shop, {"shop/sizes.py": text}, "Measure parcels")
    commit(shop, {"shop/sizes.py": (text := text.replace("parcel.width", "parcel.width * parcel.height"))}, "Use the height of parcels as well")
    assert changes(forge, shop)["Use the height of parcels as well"].right == {"shop/sizes.py": text.encode().index(b"    return")}


def test_only_as_many_changes_as_asked_for_are_looked_at(shop):
    measure = ask(shop, "--changes", "1")["measure"]
    assert (measure["changes"], measure["failed"][0]["asked"]) == (1, "Give wholesalers a faster thingamajig")
    assert measure["left_out"] == {"edits no code that was there before": 1, "made by a bot": 1, "a release, a merge or housekeeping": 1}  # Those that are newer than it.


def test_the_new_name_of_a_file_does_not_count_either(forge, shop):
    text = (shop / "shop/stock.py").read_text()
    git(shop, "mv", "shop/stock.py", "shop/warehouse.py")
    commit(shop, {"shop/warehouse.py": text.replace("return item.free", "return item.on_the_shelf + item.free")}, "Look on every shelf of the warehouse")
    change = changes(forge, shop)["Look on every shelf of the warehouse"]
    assert change.right.keys() == {"shop/warehouse.py"} and change.own["shop/warehouse.py"].named == {*forge.request_words.stems("warehouse")}


def test_files_that_moved_without_git_are_followed(shop):
    before = ask(shop)["measure"]["search"]
    (shop / "shop/billing").mkdir()
    shutil.move(shop / "shop/invoices.py", shop / "shop/billing/open_invoices.py")
    assert ask(shop)["measure"]["search"] == before


def test_names_are_followed_from_a_commit_on(forge, shop):
    for name in ("shop/warehouse.py", "shop/cellar.py"):
        git(shop, "mv", "shop/stock.py", name)
        git(shop, "commit", "-qm", "Set the stock aside")
        commit(shop, {"shop/stock.py": f"LYING_IN = '{name}'\nCOUNTED = True\n"}, "Begin the stock anew")
    git(shop, "mv", "shop/warehouse.py", "shop/attic.py")
    git(shop, "commit", "-qm", "Clear the warehouse")
    commit(shop, {"shop/till.py": "OPEN = True\n"}, "Open the till")
    for old, new in (("stock", "shelves"), ("mail", "post")):  # And before anything is committed.
        git(shop, "mv", f"shop/{old}.py", f"shop/{new}.py")
    history, moved = forge.past_changes.read(shop), {"shop/mail.py": "shop/post.py"}
    last = [commit.sha for commit in history.commits]
    assert history.renamed(()) == moved | {"shop/stock.py": "shop/shelves.py"}
    assert history.renamed(last[:4]) == moved | {"shop/stock.py": "shop/cellar.py", "shop/warehouse.py": "shop/attic.py"}
    assert history.renamed(last[:6]) == moved | {"shop/stock.py": "shop/attic.py", "shop/warehouse.py": "shop/attic.py"}


@pytest.mark.parametrize("lost", ["HEAD~1^{tree}", "HEAD~1:shop/stock.py"])
def test_a_history_with_a_hole_is_no_partial_clone(shop, lost):
    sha = git(shop, "rev-parse", lost).strip()
    hole = shop / ".git/objects" / sha[:2] / sha[2:]
    hole.chmod(0o644)
    hole.unlink()
    assert "partial clone" not in ask(shop, code=1)["error"]


def test_a_user_may_have_set_git_to_print_otherwise(forge, shop, tmp_path):
    commit(shop, {"shop/größe.py": "def size(parcel):\n    return parcel.width\n"}, "Measure parcels")
    commit(shop, {"shop/größe.py": "def size(parcel):\n    return parcel.width * parcel.height\n"}, "Use the height of parcels as well")
    before = ask(shop)["measure"], forge.past_changes.read(shop)
    assert before[0]["changes"] == 4
    write(tmp_path, {"attributes": "*.py -diff\n", "order": "shop/version.py\nshop/stock.py\n"})
    for name, value in (("core.attributesFile", str(tmp_path / "attributes")), ("diff.orderFile", str(tmp_path / "order")), ("log.showRoot", "false"),
                        ("color.ui", "always"), ("diff.noprefix", "true"), ("diff.mnemonicPrefix", "true"), ("core.quotePath", "true"), ("diff.algorithm", "histogram"), ("diff.renames", "false"),
                        ("log.showSignature", "true"), ("diff.context", "9"), ("grep.lineNumber", "true")):
        git(shop, "config", name, value)
    assert (ask(shop)["measure"], forge.past_changes.read(shop)) == before


def test_a_subject_may_hold_any_sign(forge, shop):
    subject = "Split a barcode at \x1d, \x1e and \x1f as its standard says"
    commit(shop, {"shop/stock.py": (shop / "shop/stock.py").read_text() + "\n\ndef parts(barcode):\n    return barcode.split(SEPARATOR)\n"}, subject)
    assert forge.past_changes.read(shop).commits[0].subject == subject and ask(shop)["measure"]["changes"] == 4


@pytest.mark.skipif(os.name == "nt", reason="Windows allows no such name")
def test_names_that_git_quotes(shop):
    for where, name in (("abroad", 'shop/a "quoted" name.py'), ("overseas", "shop/a\\b.py")):
        commit(shop, {name: "def price(parcel):\n    return parcel.weight\n"}, "Weigh parcels")
        commit(shop, {name: f"def price(parcel):\n    return parcel.weight * country_factor({where!r})\n"}, f"Parcels sent {where} cost more")
    report = ask(shop)["measure"]
    assert report["changes"] == 5 and not any("Parcels sent" in item["asked"] for item in report["failed"])


def test_a_project_of_one_file_keeps_its_changes(tmp_path):
    git(tmp_path, "init", "-q")
    text = '"""A shop in one file."""\n'
    for word in ("kettle", "ladder", "mirror", "napkin", "orange", "pillow", "quilt", "rocket", "saddle", "teapot", "umbrella", "violin", "window", "xylophone", "yacht", "zipper", "anchor", "basket",
                 "candle", "drum", "engine", "feather"):
        commit(tmp_path, {"shop.py": (text := text + f"\n\ndef sell_{word}(customer):\n    return customer.pays_for({word!r})\n")}, f"Sell every {word} on the shelf")
    assert ask(tmp_path)["measure"]["changes"] == 21


def test_a_file_that_nearly_every_change_edits_is_no_answer(shop):
    shelves = [f"{letter}{letter}shelf" for letter in "abcdefghijklmnopqrstuvwx"]
    commit(shop, {f"shop/{name}.py": f"def {name}(item): ...\n" for name in shelves} | {"shop/ledger.py": "HASHES = {}\n"}, "Put shelves up")
    for number, name in enumerate(shelves):
        commit(shop, {"shop/ledger.py": f"HASHES = measured_hashes(of_all={number})\n", f"shop/{name}.py": f"def {name}(item):\n    return item.stands_on({name!r})\n"}, f"Put items on {name}")
    commit(shop, {"shop/ledger.py": "HASHES = measured_hashes(of_all='them')\n"}, "Measure hashes only once")
    report = ask(shop)["measure"]
    assert (report["changes"], report["search"]["within"], report["left_out"]["edits only what nearly every change edits"]) == (27, 26, 1)


def test_a_shallow_clone_does_not_take_its_first_commit_for_a_change(shop, tmp_path):
    commit(shop, {"shop/stock.py": STOCK.replace("item.free >= count", "item.free - item.lost >= count")}, "Items that got lost can't be reserved")
    git(tmp_path, "clone", "-q", "--depth", "2", shop.as_uri(), "clone")
    report = ask(tmp_path / "clone")
    assert report["measure"]["changes"] == 1 and any("shallow clone" in gap for gap in report["not_looked_at"])
    assert "fetch-depth: 0" in ask(tmp_path / "clone", "--keep", code=1)["error"]
    assert ask(tmp_path / "clone", "--keep", "--changes", "1")["written"]  # It holds all that this asks for.


def test_what_a_sparse_checkout_leaves_out_is_named_and_nothing_is_kept_from_there(shop):
    commit(shop, {"desk/orders.py": '"""Orders."""\n' + "ORDER = 1\n" * 5000, "desk/README.md": "# Desk\n"}, "Take orders")
    ask(shop, "--keep")
    held = (shop / ".nicodeen/agent-ready.json").read_text()
    git(shop, "sparse-checkout", "set", "--no-cone", "/*", "!/desk/")
    assert not (shop / "desk").exists() and "1 file that this sparse checkout leaves out: desk/orders.py" in ask(shop)["not_looked_at"]
    assert "leaves out 1 file with code" in ask(shop, "--keep", code=1)["error"] and ask(shop, "--check")["success"]
    git(shop, "sparse-checkout", "disable")
    ask(shop, "--keep")
    assert (shop / ".nicodeen/agent-ready.json").read_text() == held and json.loads(held)["sizes"] == {"desk/orders.py": 50_014}


def test_a_line_that_brings_something_in_does_not_make_another_file_right(forge, shop):
    commit(shop, {"shop/mail.py": '"""Letters to customers."""\nfrom shop.invoices import remind_customers_of_invoices\n\n\ndef send(address, text):\n    return address, text, remind_customers_of_invoices\n'}, "Send reminders as letters")
    commit(shop, {"shop/phone.py": '"""Calls."""\nfrom shop.invoices import remind_customers_of_invoices\n'}, "Call customers")
    assert changes(forge, shop)["Send reminders as letters"].right.keys() == {"shop/mail.py"}


def test_code_is_followed_to_where_it_went(forge, shop):
    commit(shop, {"shop/invoices.py": INVOICES.split("def remind")[0], "shop/letters.py": "def remind" + (shop / "shop/invoices.py").read_text().split("def remind")[1]}, "Move the reminders out")
    assert changes(forge, shop)["Remind customers of overdue invoices"].right.keys() == {"shop/letters.py"}


@pytest.mark.parametrize("longest", [20_000, 0])
def test_ignore_rules_are_weighed_as_rg_weighs_them(forge, shop, monkeypatch, longest):
    monkeypatch.setattr(forge.own_code, "ARGUMENTS", longest)
    write(shop, {".gitignore": "shop/*.py\napi/\n", ".ignore": "Mail.py\n", "api/a.py": "", "api/v[1]/b.py": "", "api/v[1]/deep/b.py": "", "api/v[1]/c.py": "", "api/v[1]/d.py": "",
                 "api/v[1]/.ignore": "# Only some.\n/c.py\nb.py\n", "Mail.py": "", "shop/Mail.py": ""})
    git(shop, "add", "-fA")
    # Git tracks these, and `rg --files` leaves them out. Where a rule lies in the folder of another, it starts from there, and letters have to match.
    assert forge.own_code._hidden(shop, names := forge.own_code._listed(shop).names) == {name for name in names if name.startswith("api/") or name.startswith("shop/")} | {"Mail.py"}
    write(shop, {".gitignore": "shop/*.py\n"})
    ours = {"api/v[1]/b.py", "api/v[1]/deep/b.py", "api/v[1]/c.py", "Mail.py"}
    assert forge.own_code._hidden(shop, names) == {name for name in names if name.startswith("shop/")} | ours
    if longest:  # What one lets in again counts over what one of the files before hides.
        write(shop, {".rgignore": "!b.py\n!shop/stock.py \n", "new/b.py": "", "new/Mail.py": "", "new/e.py": ""})
        names = forge.own_code._listed(shop).names
        assert forge.own_code._hidden(shop, names) == {name for name in names if name.startswith("shop/") and name != "shop/stock.py"} | {"api/v[1]/c.py", "Mail.py", "new/Mail.py"}


def test_what_an_ignore_rule_hides_counts_as_not_found(shop):
    write(shop, {".ignore": "shop/invoices.py\n"})
    report = ask(shop)
    assert report["measure"]["search"]["within"] == 1 and any("an ignore rule hides shop/invoices.py from rg" == item["why"] for item in report["measure"]["failed"])
    assert "1 file that .gitignore, .ignore or .rgignore hides from a search: shop/invoices.py" in report["not_looked_at"]


@pytest.mark.parametrize("name", ["HEAD", "main"])
def test_a_file_may_be_called_like_a_branch(shop, name):
    commit(shop, {name: "x\n"}, "Name a file badly")
    assert ask(shop)["measure"]["changes"] == 3
