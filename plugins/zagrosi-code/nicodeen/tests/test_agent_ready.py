"""How easily an agent finds its way: past changes replayed as searches, what held them up, and what was not looked at."""

import json
import re
from types import SimpleNamespace

import pytest

from forge_test_helpers import run_raw
from search_support import ask, commit, forge, shop
from test_undo import git, write


def test_past_changes_are_replayed_as_searches(shop):
    report = ask(shop)
    measure = report["measure"]
    assert (measure["changes"], measure["search"]["within"], measure["search"]["first"], measure["where"]["within"]) == (3, 2, 2, 2)
    # Its words stand in the lines that the change itself brought, which nobody could have searched for.
    assert [(item["asked"], item["files"]) for item in measure["failed"]] == [("Give wholesalers a faster thingamajig", ["shop/mail.py"])]
    assert "none of its words" in measure["failed"][0]["why"]
    assert measure["left_out"] == {"edits no code that was there before": 2, "a release, a merge or housekeeping": 1, "made by a bot": 1}
    assert report["answer"].startswith("For 2 of the last 3 changes")
    assert ask(shop) == report


@pytest.mark.parametrize("kind", ["LITERAL", "GLOB", "NOGLOB", "ICASE"])
def test_a_shell_may_tell_git_how_to_read_paths(shop, monkeypatch, kind):
    report = ask(shop)
    monkeypatch.setenv(f"GIT_{kind}_PATHSPECS", "1")
    assert ask(shop) == report


def test_what_floods_a_search_comes_first(shop):
    words = "remind customers of overdue invoices, reserve only free items\n"
    write(shop, {**{f"shop/static/vendor/editor{number}.js": f"// {words}" * 9 + "var a = 1;\n" * 5000 for number in range(3)}, "shop/static/shop.css": "body { color: red }\n"})
    git(shop, "add", "-A")
    git(shop, "commit", "-qm", "Add the editor")
    before = ask(shop)
    assert before["measure"]["search"]["within"] == 0
    first = before["obstacles"][0]
    assert (first["kind"], first["path"], first["files"], first["finds"]) == ("flood", "shop/static/vendor/", 3, 2)
    assert first["saves"] > 0 and ".ignore" in first["fix"]
    write(shop, {".ignore": "shop/static/vendor/\n"})
    after = ask(shop)
    assert after["measure"]["search"]["within"] == 2 and not [item for item in after["obstacles"] if item["kind"] == "flood"]


def test_the_report_in_words(shop):
    write(shop, {**{f"shop/static/vendor/editor{number}.js": "// remind customers of overdue invoices, reserve only free items\n" * 9 + "var a = 1;\n" * 5000 for number in range(3)}, "shop/static/logo.svg": "<svg/>\n"})
    git(shop, "add", "-A")
    git(shop, "commit", "-qm", "Add the editor")
    flood = "3 files with its words came first, 120 KB: shop/static/vendor/editor0.js, shop/static/vendor/editor1.js and 1 more"
    assert re.sub(r"\b[0-9a-f]{9}\b", "COMMIT", run_raw("agent-ready", "--target-dir", str(shop), "--pretty").stdout) == f"""\
For 0 of the last 3 changes that can be replayed, searching for the words of the request brings up the lines to change within 100 KB of reading, about 40,000 tokens; for 2 a file to change is among the first ten.
With nicodeen's where command it is 2; with the fixes below plain search gets to 2.
So few changes say little; read the reasons rather than the share.

What held the searches up, by the reading a fix saves
  37.5%  shop/static/vendor/ (3 files, 167 KB): a tool wrote them, or they come from elsewhere. Helps 2 changes, finds 2 more.
  Put shop/static/vendor/ into .ignore, which rg reads, and nothing else changes. What a build can write again may leave Git instead.

Found late or not at all
  COMMIT Give wholesalers a faster thingamajig: none of its words stand in shop/mail.py, but for those it brought
  COMMIT fix(warehouse): reserve only free items (#12): {flood}
  COMMIT Remind customers of overdue invoices: {flood}

No instructions for agents: agents-md writes the commands and traps an agent can't work out by itself.
Changes left out, by reason: edits no code that was there before (3); made by a bot (1); a release, a merge or housekeeping (1).
Not looked at: 2 files taken for no code by the ending: .md, .svg
"""


def test_only_the_newest_failures_are_shown(shop):
    friends = ["bakers", "brewers", "dentists", "drivers", "farmers", "florists", "teachers", "tailors"]
    commit(shop, {f"shop/desk_{number}.py": f"gadget_{number} = 'whatsit'\n" for number in range(8)}, "Open the desks")
    for number, friend in enumerate(friends):
        commit(shop, {f"shop/desk_{number}.py": f"gadget_{number} = 'whatsit, please'\n"}, f"Give {friend} a quicker gizmo")
    measure = ask(shop)["measure"]
    assert (len(measure["failed"]), measure["more_failed"], measure["failed"][0]["asked"]) == (8, 1, "Give tailors a quicker gizmo")
    assert "Found late or not at all (9, the newest 8)\n" in run_raw("agent-ready", "--target-dir", str(shop), "--pretty").stdout


def test_it_says_what_it_did_not_look_at(shop):
    words = "# remind customers of overdue invoices\n"
    write(shop, {"shop/huge.py": words * 450_000, "shop/checker.py": words * 30_000, ".gitmodules": '[submodule "till"]\n\tpath = libs/till\n\turl = ../till\n'})
    report = ask(shop)
    assert [item for item in report["not_looked_at"] if "/" in item] == ["the code of 1 submodule: libs/till", "shop/huge.py: all past its first 16 MiB"]
    assert report["measure"]["search"]["first"] == 1  # Those of over a megabyte are read, and come before the invoices.


def big(kinds, lines=130):
    """A file of functions that call one another within a family, the families taking turns."""
    rows = "".join(f"    total += {number}  # a line as long as the ones that people write\n" for number in range(lines))
    return "\n\n".join(f"def {kind}_{step}(total):\n{rows}    return {f'{kind}_{step - 1}(total)' if step else 'total'}\n" for step in range(6) for kind in kinds)


def test_a_file_too_big_for_one_read_is_listed_when_a_split_would_help(shop):
    kinds = ["receipt", "shelf", "parcel", "voucher"]
    commit(shop, {"shop/desk.py": big(kinds)}, "Open the desk")
    for kind in ("parcel", "voucher"):
        commit(shop, {"shop/desk.py": (shop / "shop/desk.py").read_text().replace(f"    return {kind}_4(total)", f"    total = whole_cents(total, {kind!r})\n    return {kind}_4(total)")},
               f"Round what a {kind} costs")
    report = ask(shop)
    first = report["obstacles"][0]
    assert (first["kind"], first["path"], first["helps"]) == ("big", "shop/desk.py", 2) and first["bytes"] > 100_000 and "--split shop/desk.py" in first["fix"]
    assert report["measure"]["with_fixes"]["within"] > report["measure"]["search"]["within"]
    late = next(item["why"] for item in report["measure"]["failed"] if "voucher" in item["asked"])
    assert late.startswith("its lines stand ") and late.endswith("into shop/desk.py")


def test_big_files_that_no_split_would_help_are_named_with_the_reason(shop):
    kinds = ["receipt", "shelf", "parcel", "voucher"]
    commit(shop, {"shop/desk.py": big(kinds), "shop/rates.py": '"""Rates."""\nRATES = {\n' + "".join(f"    {number}: 'a rate that customers pay',\n" for number in range(1500)) + "}\n"}, "Open the desk")
    for path, word in (("shop/desk.py", "voucher"), ("shop/rates.py", "rates")):
        text = (shop / path).read_text()
        commit(shop, {path: text.replace("}\n", "    'x': 'a rate for friends',\n}\n") if word == "rates" else text.replace(f"    return {word}_4(total)", f"    total = whole(total)\n    return {word}_4(total)")},
               f"Lower what {word} cost our customers")
    report = ask(shop)
    assert (report["obstacles"], report["big_but_fine"], report["big_without_seam"]) == ([], ["shop/desk.py"], ["shop/rates.py"])


@pytest.mark.parametrize(("sizes", "at", "read", "within"), [
    ({"a.py": 90_000, "till.py": 100_000}, 10_000, 80_000, True),  # One read shows at most 40,000 bytes of a file.
    ({"a.py": 20_000, "till.py": 90_000}, 50_000, 100_000, True),  # The second read of the right one brings its lines up.
    ({"a.py": 20_001, "till.py": 90_000}, 50_000, 100_001, False),
    ({"a.py": 1_000, "till.py": 50_000}, 45_000, 51_000, True)])
def test_reading_is_counted_as_tools_show_files(forge, sizes, at, read, within):
    replay, place = forge.replay, forge.code_search.Place
    change = forge.past_changes.Change("1", "Round", ("round",), {"till.py": at}, {}, frozenset(), 0)
    found, seen = replay.opened([place(path, size, {}, frozenset(), {}) for path, size in sizes.items()], change)
    assert (found.rank, found.read, found.within, sum(seen.values())) == (2, read, within, read)


def test_what_a_change_brought_to_a_big_file_goes_with_its_part(forge):
    text, search = big(["receipt", "shelf", "parcel", "voucher"]), forge.code_search
    fix = forge.obstacles.split("shop/desk.py", text, {"parcel", "tariff"})
    brought = search.place("shop/desk.py", "tariff\n", {"tariff"})
    change = forge.past_changes.Change("1", "Add a tariff", ("tariff",), {"shop/desk.py": text.index("parcel_3"), "shop/mail.py": 7}, {"shop/desk.py": brought}, frozenset(), 0)
    turned = fix.turn(change)
    [part] = [place.path for place in fix.puts.places if place.path in turned.right]
    assert part in turned.own and turned.own[part] is brought and turned.right["shop/mail.py"] == 7
    assert fix.puts.by_path[part].said["parcel"]


def test_the_big_files_that_searches_read_most_are_tried_first(forge, monkeypatch, tmp_path):
    monkeypatch.setattr(forge.obstacles, "PLANNED", 1)
    places = [forge.code_search.Place(path, 90_000, {}, frozenset(), {}) for path in ("shop/a.py", "shop/desk.py")]
    done = SimpleNamespace(sources=forge.own_code.Sources(code={place.path: "" for place in places}), changes=[], search=forge.code_search.Search(places),
                           read={"shop/a.py": 40_000, "shop/desk.py": 80_000}, spent=120_000)
    found = forge.obstacles.find(tmp_path, done)
    assert (found.whole, found.untried) == (["shop/desk.py"], ["shop/a.py"])


def test_a_fix_is_listed_when_it_finds_more_or_saves_much(forge, tmp_path):
    def fix(path, saves, finds, helps=9):
        return forge.obstacles.Fix("flood", path, frozenset({path}), forge.code_search.Search([]), saves=saves, finds=finds, helps=helps)

    done = SimpleNamespace(search=None, changes=[], spent=1000)
    fixes = [fix("saves little", 40, 0), fix("finds one more", 20, 1), fix("saves much", 60, 0), fix("saves nearly nothing", 5, 3), fix("helps one odd commit", 90, 1, helps=1)]
    assert [item.path for item in forge.obstacles.worth(tmp_path, done, fixes)] == ["saves much", "finds one more"]


def test_code_that_moved_since_is_found_where_it_is_now(shop):
    commit(shop, {"shop/invoices.py": '"""Nothing here any more."""\n', "shop/billing/reminders.py": (shop / "shop/invoices.py").read_text()}, "Move the invoices")
    report = ask(shop)
    assert report["measure"]["search"]["within"] == 2
    commit(shop, {"shop/billing/reminders.py": '"""Gone."""\n'}, "Drop the reminders")
    report = ask(shop)
    assert report["measure"]["changes"] == 2 and report["measure"]["left_out"]["none of what it wrote is found in code that people write"] == 1


def test_it_reads_what_agents_are_told(forge, shop):
    assert "agents-md writes" in run_raw("agent-ready", "--target-dir", str(shop), "--pretty").stdout
    commit(shop, {"package.json": '{"scripts": {"test": "node --test"}}', "AGENTS.md": "# Shop\n\nRun `npm run lint` first. See [the desk](desk.md).\n" + "Be kind.\n" * 220}, "Tell agents")
    told = ask(shop)["instructions"]
    assert told["files"] == ["AGENTS.md"] and [(item["kind"], item["line"]) for item in told["wrong"]] == [("broken-link", 3), ("no-such-command", 3)]
    assert told["long"] == [{"path": "AGENTS.md", "lines": 223}]
    write(shop, {"AGENTS.md": "# Shop\n" + "Be kind.\n" * 210})  # A few lines over the advised 200 are not worth a word.
    assert forge.agent_ready._instructions(shop, {"AGENTS.md"})["long"] == []


def test_instructions_that_git_ignores_are_read_as_well(shop):
    commit(shop, {".gitignore": "CLAUDE.md\n"}, "Let everybody have their own")
    write(shop, {"CLAUDE.md": "Read [the guide](missing.md).\n"})
    told = ask(shop)["instructions"]
    assert told["files"] == ["CLAUDE.md"] and [(item["path"], item["kind"]) for item in told["wrong"]] == [("CLAUDE.md", "broken-link")]


@pytest.mark.parametrize("left_out", ["blob:none", "tree:0"])
def test_a_partial_clone_says_what_to_fetch(shop, tmp_path, left_out):
    git(shop, "config", "uploadpack.allowFilter", "true")
    git(tmp_path, "clone", "-q", f"--filter={left_out}", shop.as_uri(), "partial")
    assert "git fetch --refetch --no-filter" in ask(tmp_path / "partial", code=1)["error"]


@pytest.mark.parametrize(("subject", "meets", "misses"), [
    ("fix(portal): show the user's OAuth2 tokens (#12)", ["getUser", "oauth_token", "OAuthClient"], ["portal", "show", "fix"]),
    ("[mail] Handle rate-limit errors in src/mail/send.py", ["RateLimit", "ratelimit", "errors"], ["mail", "send", "handle"]),
    ("feat!: parse GraphQL queries", ["parse_query", "GraphQL", "graphql"], ["feat"]), ("Make it work again", [], ["make", "work"])])
def test_the_words_somebody_would_search_for(forge, subject, meets, misses):
    words, stems = set(forge.request_words.asked(subject)), forge.request_words.stems
    assert [name for name in meets if words.isdisjoint(stems(name))] == [] and [name for name in misses if not words.isdisjoint(stems(name))] == []


@pytest.mark.parametrize(("path", "text", "made"), [
    ("a.go", "// Code generated by protoc-gen-go. DO NOT EDIT.\npackage a\n", True), ("A.cs", "\ufeff// <auto-generated />\nclass A {}\n", True), ("a_pb2.py", "# Generated by the protocol buffer compiler.\n", True),
    ("a.ts", "/* This file was automatically generated by the schema tool. */\n", True), ("dist/a.js", "var a;\n", True), ("vendor/a.php", "<?php\n", True), ("a.min.js", "var a;\n", True),
    ("a.js", "var a=1;" * 2000, True), ("docs/a.html", '<html><head><meta name="generator" content="x"></head></html>', True),
    ("a.go", "// Command gen_api writes api.go, which is generated: do not edit it by hand.\npackage a\n", False), ("a.h", "// NOTE: This header is machine generated from the schema, do not modify it.\n", True),
    ("a.py", "class Order:\n    # Generated by the server when it is paid.\n    # Auto-generated.\n    number = 0\n", False), ("a.py", "# Generated by Django 4.2 on 2024-01-01\n", True),
    ("a.py", "# Generated by Django 4.2 on 2024-01-01\nclass Migration(migrations.Migration):\n    operations = [migrations.RunPython(fill_totals)]\n", False),
    ("a.rb", "# Dom ids are generated for each record\nclass A\nend\n", False), ("a.py", '"""Tell generated files from others."""\nMARK = "generated by"\n', False),
    ("tools/gen.js", "const top = `\n// Code generated by gen.js. DO NOT EDIT.\n`;\n", False), ("gen.sh", "cat <<EOF\n# Code generated by gen.sh. DO NOT EDIT.\nEOF\n", False),  # What a generator writes.
    # In a comment that goes on over lines these need no sign of their own, but what follows it does.
    ("a.ts", "/**\n    This file is autogenerated using the command `yarn build --watch`.\n    Don't modify this file manually.\n**/\nimport dynamic from 'next/dynamic';\n", True),
    ("a.html", "<!--\n\nThis file was generated by a tool. Do not edit.\n-->\n<p>\n", True), ("a.py", '"""\nThis file was generated by a tool. Do not edit.\n"""\nA = 1\n', True),
    ("a.html", "<!-- The desk. -->\nThis file was generated by a tool. Do not edit.\n", False), ("a.html", "<!--\nThe desk.\n-->\nThis file was generated by a tool. Do not edit.\n", False),
    # Go has a rule for that line, and in such a file people write what each function does.
    ("schema.resolvers.go", "package shop\n\n// This file will be automatically regenerated based on the schema, any resolver implementations\n// will be copied through.\n// Code generated by gqlgen version v0.17.40\n", False),
    # It stands at the top: what a file belongs to and brings in may come before it, and no other code.
    ("a.ts", "import {\n  one,\n} from './one.js';\nimport { two } from './two.js';\n\n// This file is automatically generated by tools/icons.js\n", True), ("a.js", '"use strict";\n// Generated by apigen v2\n', True),
    ("a.h", "#if !defined(SHOP_H) && !defined(DESK_H)\n// automatically generated by the FlatBuffers compiler, do not modify\n", True), ("a.rs", "#![allow(dead_code, unused, missing_docs)]\n// generated by build.rs\n", True),
    ("a.py", "import re\n\nPRICES = 'prices.json'\n#: This file was generated by tools/prices.py\n", False), ("a.sh", "set -e\nfiles=()\nsed -i '1i\\\n// Code generated by a.sh. DO NOT EDIT.' $1\n", False),
    ("vendors.py", "def vendors(): ...\n", False), ("shop/vendors/orders.py", "def order(): ...\n", False), ("migrations/0001_a.py", "class Migration: ...\n", False)])
def test_files_that_a_tool_wrote_are_told_from_others(forge, path, text, made):
    sources = forge.own_code.Sources({path}, forge.whose_files.Others([path, "vendor/composer/installed.php"]))
    assert sources.add(path, forge.own_code.plain(text.encode())) is not made


@pytest.mark.parametrize("comment", [
    "// DO NOT EDIT -- auto-generated by scripts/sync.ts", "// DO NOT EDIT THIS FILE. IT IS GENERATED BY gen.sh", "// Do not edit this file, it was generated by mockery v2", "# DO NOT EDIT! This file was auto-generated by build.py",
    "// Generated from Java.g4 by ANTLR 4.7.2", "// Generated using SwiftGen — https://example.com", "// Generated by the gRPC C++ plugin.", "/* The following code was generated by JFlex 1.4.3 */", "// This file is\n// generated by codegen.",
    "// WARNING: this file is generated", "# Types generated from the schema. Do not edit.", "// Shop client\n// Generated by swagger-codegen 2.3", "// GENERATED CODE - DO NOT MODIFY BY HAND", "// !!! THIS FILE IS AUTO-GENERATED !!!",
    "// This is an autogenerated file by scripts/fonts.js", "# Automatically generated file; DO NOT EDIT.", "// Generated from types/actions.ts — do not edit", "// This source file, api.ts, is generated from the schema.",
    "// Generated by scripts/ai/client.ts", "// Generated by cursor-codegen 2.1", "// Generated by apigen v0.4", "// Generated by Claude. DO NOT EDIT.",
    "# generated by datamodel-codegen:\n#   filename:  shop.json", "# flake8: noqa\n# generated by apigen", "/*\nThe shop's interface\n\nThe version of the document: 1.3\nGenerated by apigen (https://apigen.example)\n*/",
    "/*\nSummary: what the shop was built with, among it the desk\nthis module is autogenerated.\n*/", "/*\nCreate Orders API\n\nGenerated by apigen\n*/", "// Prices of the shop.\n// generated by apigen",
    "/*\nThe shop's interface\n\nGenerated by: https://apigen.example\n*/", "// This file contains generated code. Do not edit directly.", "# file generated by setuptools-scm",
    "// Generated by apigen. It is not safe to edit this file.", "// Generated by apigen, not to be changed by hand."])
def test_a_tool_signs_what_it_wrote(forge, comment):
    assert forge.own_code._made("a.ts", f"{comment}\ncode();\n".encode())


@pytest.mark.parametrize("comment", [
    "/**\n * One-time codes for people without a password.\n * The code is generated on the server and sent by text message.\n */", "// The code is automatically generated and sent by text message.", "// This code is generated on the server.",
    "# Generated by default for every new account.", "# Password generated on sign-up. Do not change its length.", "// The file name is generated from the month and the shop.", "// The file is generated on demand and sent to the customer.",
    "# Note that not all possible configuration values are present in this\n# autogenerated file.", "# These ids are\n# generated by Stripe.", "# Generated code goes to out/.", "# Auto-generated from the environment.",
    "// Do not edit generated files by hand.", "// Do not edit the generated files; run make gen instead.", "/** Generated tokens expire after an hour. */", "// Generated by hand from the census of 2020.",
    # In the middle of a sentence, over a listing that tells how the numbers below were found, and in quotation of what a script writes.
    "# Checks the tokens of customers, especially ones\n# generated by Google infrastructure.", "/*\nReads the tables of keys (only those\ngenerated by OpenSSL).\n*/", "/**\nSine of pi times x\n\nGenerated by Sollya:\nd = [0, 0.5];\n*/",
    "/*\nWrites prices.ts from prices.csv. That begins with\n\nCode generated by prices.mjs. DO NOT EDIT.\n*/", "# This script brings the prices up to date.\n#\n#     Code generated by prices.sh. DO NOT EDIT.",
    # Written once, and people's from then on.
    "// Generated by Claude", "# This file was generated by the `rails generate rspec:install` command.", "// Generated by GitHub Copilot.", "# This file was generated by ChatGPT (GPT-5).", "# Generated using AI", "// This code was generated by v0 by Vercel.", "// Generated by v0.dev", "// Generated by apigen as a start. Feel free to edit it.", "// Generated by apigen, and\n// now kept by hand.", "/*\n * This source file was generated by the Gradle 'init' task\n */"])
def test_a_comment_may_speak_of_something_else_that_is_generated(forge, comment):
    assert not forge.own_code._made("a.ts", f"{comment}\ncode();\n".encode())


@pytest.mark.parametrize(("names", "lent"), [
    (["vendor/assets/javascripts/x.js", "go/vendor/github.com/a/LICENSE", "php/vendor/autoload.php", "x/vendor/modules.txt", "y/vendor/pkg/LICENSE-MIT", "y/vendor/pkg/x.c", "ios/Pods/Manifest.lock"],
     ("go/vendor/", "ios/Pods/", "php/vendor/", "vendor/", "x/vendor/", "y/vendor/")), (["a/vendor/b/vendor/x.php", "a/vendor/b/vendor/autoload.php"], ("a/vendor/b/vendor/",)),
    # A shop calls its sellers so as well: one app of the project, with pages and scripts of its own.
    (["vendors/models.py", "vendors/static/vendors/style.css", "vendors/templates/vendors/license.html", "vendors/templates/vendors/license_upload.html", "vendors/api/license.py", "vendors/api/views.py"], ()),
    (["vendor/views.py", "vendor/public/favicon.ico", "vendor/static/vendor/orders.js", "vendor/static/vendor/orders.css", "vendor/static/js/LICENSE"], ()),
    (["package.json", "apps/buyer/package.json", "apps/vendor/api/package.json", "apps/vendor/api/orders.ts", "apps/vendor/web/package.json", "apps/vendor/web/orders.ts"], ()),
    # Among the files that a site shows, but not among those that all may call.
    (["shop/static/vendor/x.js", "shop/static/shop.css"], ("shop/static/vendor/",)), (["src/api/public/vendor/orders.js", "src/api/public/basket.js"], ()), (["src/public/vendor/orders.tsx", "src/public/logo.svg"], ()),
    (["vendor/orders.py", "vendors.py", "myvendor/LICENSE"], ()), (["vendor/till/LICENSE", "vendor/till/a.py", "vendor/desk/a.py", "vendor/stock/a.py"], ())])
def test_what_comes_from_elsewhere_is_told_by_what_lies_with_it(forge, names, lent):
    assert forge.whose_files.Others(names).folders == lent


def test_endings_that_are_not_known_as_code_are_named(shop):
    write(shop, {"shop/desk.zig": "const std = 1;\n", "shop/till.qqq": "till\n", "Makefile": "all:\n"})
    assert ask(shop)["not_looked_at"] == ["3 files taken for no code by the ending: no ending, .md, .qqq"]


def test_floods_are_named_by_folder_or_ending(forge):
    sources = forge.own_code.Sources()
    for path in ("db/1.Designer.cs", "db/2.Designer.cs", "db/one.cs", "web/lib/vendor/a/x.js", "web/lib/vendor/b/y.js", "web/app.js", "api/client.js"):
        sources.add(path, b"// Code generated by a tool. DO NOT EDIT.\n" if path != "db/one.cs" and path != "web/app.js" else b"class One {}\n")
    assert sorted((fix.path, len(fix.hides)) for fix in forge.obstacles.floods(sources, [])) == [("*.Designer.cs", 2), ("api/client.js", 1), ("web/lib/vendor/", 2)]


def test_what_people_wrote_among_generated_files_is_named(shop):
    page = '<html><head><meta name="generator" content="docs"></head><body>remind customers of overdue invoices, reserve only free items</body></html>\n'
    commit(shop, {**{f"site/{number}.html": page * 300 for number in range(20)}, "site/theme.js": "const colour = 1;\n", "site/CNAME": "shop.example\n", "site/start.md": "# Start\n"}, "Publish the pages")
    [flood] = ask(shop)["obstacles"]
    assert (flood["path"], flood["files"], flood["others"]) == ("site/", 20, ["site/theme.js", "site/CNAME", "site/start.md"])
    assert flood["fix"].startswith("Put /site/ into .ignore") and "no sign of that in site/theme.js, site/CNAME, site/start.md" in flood["why"]
    assert flood["but"] == "/site/*, !site/theme.js"


def test_a_folder_of_a_tool_may_hold_settings_and_tests_of_people(shop):
    code = "# Code generated by a tool. DO NOT EDIT.\n" + "# remind customers of overdue invoices, reserve only free items\n" * 1200
    commit(shop, {f"api/{number}.py": code for number in range(3)} | {"api/routes.json": '{"routes": ["invoice"]}\n', "api/tests/test_api.py": "def test_routes(): ...\n", "api/tests/test_1.py": code,
                                                                      "api/logo.png": "\0"}, "Bring the interface")
    flood = ask(shop)["obstacles"][0]
    assert flood["path"] == "api/" and flood["others"] == ["api/routes.json", "api/tests/test_api.py"] and "api/routes.json" in flood["why"]
    assert flood["but"] == "/api/*, !api/routes.json"


def test_no_more_is_promised_than_the_fixes_that_are_listed(shop):
    kinds = ("amber", "beech", "coral", "daisy", "elm", "fern", "garnet", "hazel", "indigo")
    commit(shop, {f"shop/{kind}.py": f"# {kind} rounding counting\n" for kind in kinds}
           | {f"{kind}/{number}.py": "# Code generated by a tool. DO NOT EDIT.\n" + f"# {kind} rounding counting\n" * 1900 for kind in kinds for number in range(3)}, "Open departments")
    for step in ("rounding", "counting"):
        for kind in kinds:
            commit(shop, {f"shop/{kind}.py": (shop / f"shop/{kind}.py").read_text() + f"{kind}_{step}_done = 1\n"}, f"{kind} {step}")
    report = ask(shop)
    found, promised = report["measure"]["search"]["within"], report["measure"]["with_fixes"]["within"]
    assert len(report["obstacles"]) == 8 and report["more_obstacles"] == 1 and promised == found + 16
    assert "  and 1 more that would save less: " in run_raw("agent-ready", "--target-dir", str(shop), "--pretty").stdout
    write(shop, {".ignore": "\n".join(item["line"] for item in report["obstacles"]) + "\n"})
    after = ask(shop)
    assert after["measure"]["search"]["within"] == promised and len(after["obstacles"]) == 1 and not after["more_obstacles"]


def test_a_file_far_down_can_stay_in_searches(shop, forge):
    write(shop, {".gitignore": forge.obstacles._but("site/", "site/js/own/theme.js").replace(", ", "\n")})  # Which Git reads as rg does.
    assert git(shop, "check-ignore", "--no-index", "site/js/own/theme.js", "site/1.html", "site/js/a.js", "site/js/own/b.js").split() == ["site/1.html", "site/js/a.js", "site/js/own/b.js"]
    write(shop, {".gitignore": forge.obstacles._but("*.Designer.cs", "shop/Main.Designer.cs").replace(", ", "\n")})
    assert git(shop, "check-ignore", "--no-index", "shop/Main.Designer.cs", "shop/One.Designer.cs", "Two.Designer.cs").split() == ["shop/One.Designer.cs", "Two.Designer.cs"]


def test_issue_titles_are_searched_as_well(forge, shop, monkeypatch, capsys):
    asked = []  # The title of the second one says nothing that the code says, unlike the subject of its commit.

    def gh(host, *args):
        asked.append(args)
        query = next(word for word in args if word.startswith("query="))
        titles = dict(zip(re.findall(r"(c[0-9a-f]{12}): object", query), ["A thing nobody can name", "Two people got the last lamp", "Customers forget overdue invoices"]))
        return json.dumps({"data": {"repository": {name: {"associatedPullRequests": {"nodes": [{"closingIssuesReferences": {"nodes": [{"title": title}]}}]}} for name, title in titles.items()}}})

    monkeypatch.setattr(forge.pull_requests, "_gh", gh)
    git(shop, "remote", "add", "origin", "https://github.com/acme/shop")
    assert forge.entrypoint.main(["agent-ready", "--target-dir", str(shop), "--issues"]) == 0
    issues = json.loads(capsys.readouterr().out)["measure"]["issues"]
    assert (issues["changes"], issues["within"], issues["by_commit"]["within"]) == (3, 1, 2) and issues["answer"].startswith("3 of these changes closed an issue")
    assert len(asked) == 1 and "mutation" not in asked[0][-1]


def test_without_a_repository_on_github_its_issues_are_told_as_not_read(shop):
    assert "the issues that these changes closed: No remote here points at a GitHub repository." in ask(shop, "--issues")["not_looked_at"]


@pytest.mark.parametrize(("subject", "routine"), [
    ("Release 1.2.0", True), ("release: v3", True), ("Merge branch 'main' into desk", True), ("Merged PR 12: totals", True), ("Revert \"Count the stock\"", True), ("Bump lodash from 4.1 to 4.2", True),
    ("docs: explain refunds", True), ("Address review comments", True), ("fix pr feedback", True), ("Sync with upstream", True), ("Update dependencies", True), ("chore(deps): pin the tools", True),
    ("Release reserved stock after an hour", False), ("Merge duplicate contacts of one customer", False), ("Fix comment count under an order", False), ("Sync calendars of the drivers", False),
    ("Revert button for an order that was sent", False), ("Version the price lists of wholesalers", False), ("Update snapshot when the stock changes", False)])
def test_only_what_asks_for_no_code_is_left_out(forge, subject, routine):
    assert bool(forge.past_changes.ROUTINE.search(subject)) is routine
