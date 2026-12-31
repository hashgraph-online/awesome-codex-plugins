"""What a codebase's structure keeps to is found from its imports, confirmed by the user and checked again: `adopt structure`."""

from __future__ import annotations

import json

import pytest

from adopt_support import adopt, adopted_shop, begin, commit, edit, forge, helper, shown
from test_undo import write

GO = "module example.org/me/shop/v2\n"
RUST = '[package]\nname = "nav"\n[dependencies]\nserde = "1"\nserde_json = "1"\n[dev-dependencies]\nrstest = "1"\n'
WORKSPACE = {"package.json": '{"name": "all", "workspaces": ["packages/*"]}', "packages/ui/package.json": '{"name": "@acme/ui", "main": "index.ts"}', "packages/ui/index.ts": "export const a = 1"}

# What one file holds, among which others, and what it uses then. A package stands in angle brackets.
USES = {
    "script": ("src/a.ts", {"src/b.ts": "", "src/c/index.ts": ""}, 'import x from "./b";\nexport * from "./c";\nimport "react";\nconst p = await import("@acme/pay/client");', ["src/b.ts", "src/c/index.ts", "<react>", "<@acme/pay>"]),
    "script with the suffix it is built to": ("src/a.ts", {"src/b.ts": ""}, 'import x from "./b.js";', ["src/b.ts"]),
    "commonjs": ("a.js", {"b.js": ""}, 'const b = require("./b"), pg = require("pg");', ["b.js", "<pg>"]),
    "what a comment or a string says": ("a.ts", {"b.ts": ""}, '// import b from "./b";\nconst s = \'from "./b"\';', []),
    "alias": ("src/app/a.ts", {"src/lib/db.ts": "", "tsconfig.json": '{\n  // Where it starts\n  "compilerOptions": {"baseUrl": ".", "paths": {"#db": ["./src/lib/db.ts"],}}\n}'}, 'import db from "#db";', ["src/lib/db.ts"]),
    "alias without a map": ("src/app/a.vue", {"src/lib/db.ts": ""}, '<script setup>\nimport db from "@/lib/db";\n</script>', ["src/lib/db.ts"]),
    "from the source folder": ("src/app/a.ts", {"src/lib/db.ts": ""}, 'import db from "lib/db";', ["src/lib/db.ts"]),
    "a package of the same repository": ("apps/web/a.ts", WORKSPACE, 'import { a } from "@acme/ui";', ["packages/ui/index.ts"]),
    "node's own": ("a.ts", {}, 'import fs from "node:fs";\nimport { exec } from "child_process";', ["<child_process>"]),
    "svelte": ("src/routes/+page.svelte", {"src/lib/cart.ts": ""}, '<script>\nimport { cart } from "$lib/cart";\nimport { page } from "$app/state";\n</script>', ["src/lib/cart.ts"]),
    "python": ("shop/cart/views.py", {"shop/__init__.py": "", "shop/cart/__init__.py": "", "shop/cart/models.py": "", "shop/db.py": ""},
               "import os, subprocess\nfrom . import models\nfrom ..db import connect\nfrom shop.db import (\n    close,\n)\nimport stripe.error as wrong", ["<subprocess>", "shop/cart/models.py", "shop/db.py", "<stripe>"]),
    "python below a source folder": ("src/shop/a.py", {"src/shop/__init__.py": "", "src/shop/core/loading.py": "", "src/shop/core/__init__.py": ""}, "from shop.core.loading import get_class", ["src/shop/core/loading.py"]),
    "python script beside another": ("tools/__init__.py", {"tools/settings.py": ""}, "from settings import DEBUG", ["tools/settings.py"]),
    "a package that a file here is named like": ("shop/a.py", {"shop/__init__.py": "", "shop/stripe/client.py": "", "shop/stripe/__init__.py": ""}, "import stripe", ["shop/stripe/__init__.py"]),
    "django": ("shop/urls.py", {"shop/cart/urls.py": "", "shop/cart/models.py": "", "shop/pay/models.py": ""},
               'path("cart/", include("shop.cart.urls"))\nPay = get_model("pay", "Payment")\nline = models.ForeignKey(\n    "cart.Line", on_delete=models.CASCADE)', ["shop/cart/urls.py", "shop/pay/models.py", "shop/cart/models.py"]),
    "go": ("api/user.go", {"go.mod": GO, "database/user.go": "package database"}, 'package api\n\nimport (\n\t"fmt"\n\t"os/exec"\n\tdb "example.org/me/shop/v2/database"\n\t"github.com/gin-gonic/gin/binding"\n\t"gorm.io/gorm"\n)\n',
           ["<os/exec>", "database", "<github.com/gin-gonic/gin>", "<gorm.io/gorm>"]),
    "rust": ("src/cmd/add.rs", {"Cargo.toml": RUST, "src/main.rs": "mod cmd;\nmod db;", "src/cmd/mod.rs": "mod add;\nmod cmd;", "src/cmd/cmd.rs": "", "src/db/mod.rs": "", "src/db/dir.rs": ""},
             "use std::process::Command;\nuse crate::db::{Database, dir::{Dir, Rank}};\nuse super::cmd::Add;\nfn a() { serde_json::to_string(&1) }", ["<std::process>", "src/db/mod.rs", "src/db/dir.rs", "src/cmd/cmd.rs", "<serde_json>"]),
    "rust's modules": ("src/main.rs", {"Cargo.toml": RUST, "src/db.rs": ""}, "mod db;\nuse db::Database;\nuse nav::x;", ["src/db.rs"]),
    "java": ("src/main/java/org/shop/web/Cart.java", {"src/main/java/org/shop/db/Store.java": "package org.shop.db;", "pom.xml": "<dependency><groupId>com.stripe</groupId></dependency>"},
             "package org.shop.web;\nimport java.util.List;\nimport org.shop.db.Store;\nimport static org.shop.db.Store.open;\nimport com.stripe.model.Charge;", ["src/main/java/org/shop/db/Store.java", "<com.stripe>"]),
    "kotlin": ("app/Main.kt", {"db/A.kt": "package org.shop.db", "db/B.kt": "package org.shop.db"}, "package org.shop.app\nimport org.shop.db.*\nimport io.ktor.server.routing.get\n", ["db", "<io.ktor>"]),
    "c#": ("Web/Cart.cs", {"Data/Store.cs": "namespace Shop.Data;", "Shop.csproj": '<PackageReference Include="Dapper" Version="2" />'}, "using System;\nusing Shop.Data;\nusing Dapper;\nnamespace Shop.Web;", ["Data/Store.cs", "<Dapper>"]),
    "php": ("app/Http/Cart.php", {"app/Models/Order.php": "<?php\nnamespace App\\Models;\nclass Order {}"}, "<?php\nnamespace App\\Http;\nuse App\\Models\\Order;\nuse Illuminate\\Support\\Str;\nuse Stripe\\Charge;\nuse Exception;", ["app/Models/Order.php", "<Illuminate\\Support>", "<Stripe>"]),
    "rails": ("app/controllers/carts_controller.rb", {"app/models/cart.rb": "", "app/models/shop/order_line.rb": "", "Gemfile": 'gem "stripe"\n'}, 'class CartsController\n  def show = Cart.find(1) || Shop::OrderLine.new || Stripe::Charge.create\nend', ["app/models/cart.rb", "app/models/shop/order_line.rb", "<stripe>"]),
    "ruby": ("bin/run.rb", {"lib/shop/pay.rb": "", "bin/help.rb": "", "Gemfile": 'gem "pg"\n'}, 'require "shop/pay"\nrequire_relative "help"\nrequire "pg"\nrequire "json"', ["lib/shop/pay.rb", "bin/help.rb", "<pg>"]),
    "environment": ("src/a.ts", {}, "const key = process.env.KEY;", ["<environment variables>"]),
}


@pytest.mark.parametrize("name", USES)
def test_what_a_file_uses(tmp_path, name):
    file, others, text, expected = USES[name]
    write(tmp_path, {**others, file: text})
    project = forge.way.Project(tmp_path)
    found = forge.code_uses.Uses(project.sources.code, project.manifests, project.sources.read).found
    assert [f"<{use.name}>" if use.outside else use.name for use in found if use.file == file] == expected


def test_what_is_not_read_is_said(tmp_path):
    write(tmp_path, {"App.swift": "import Foundation", "a.py": "import importlib\nimportlib.import_module(name)", "b.ts": "const load = (name: string) => import(`./${name}`);"})
    assert shown(tmp_path, "structure").count("Not read:") == 2
    assert adopt(tmp_path, "structure")[1]["gaps"] == ["1 .swift file: what they use isn't read", "Code loaded by a name that is made at run time: a.py:2, b.ts:1"]


def layered(root, extra=None):
    """Three routes over a database layer, which alone talks to the database, and one route that does so too."""
    route = 'import { save } from "../db/orders";\nexport const %s = () => save();\n'
    write(root, {"package.json": '{"dependencies": {"knex": "3"}}', "src/db/orders.ts": 'import knex from "knex";\nexport const save = () => knex("orders");\n', "src/db/users.ts": 'import knex from "knex";\n', "src/db/carts.ts": 'import knex from "knex";\n',
                 **{f"src/api/{name}.ts": route % name for name in ("pay", "ship", "list", "find", "drop")}, "src/api/report.ts": 'import knex from "knex";\n', "src/main.ts": 'import "./api/pay";\n', **(extra or {})})
    begin(root)
    commit(root)
    return root


def lines(root, *args):
    payload = adopt(root, "structure", *args)[1]
    return {row["id"]: row for row in payload["found"]}


def test_one_way_uses_and_their_breaks(tmp_path):
    found = lines(layered(tmp_path))
    assert [(row["says"], row["breaks"]) for row in found.values()] == [
        ("Only `src/db/**` uses `knex`.", ["src/api/report.ts:1"]), ("`src/db/**` uses nothing from the rest of `src/**`.", [])]
    write(tmp_path, {"src/db/audit.ts": '\nimport { pay } from "../api/pay";\n'})
    row = lines(tmp_path)["ARCH-src-db-below"]
    assert (row["says"], row["breaks"]) == ("`src/db/**` uses nothing from `src/api/**`.", ["src/db/audit.ts:2 uses src/api/pay.ts"])
    printed = shown(tmp_path, "structure")
    assert "Not so in src/db/audit.ts:2 uses src/api/pay.ts" in printed and "not yet what anybody decided" in printed


def test_a_confirmed_line_is_a_rule_that_later_work_is_held_to(tmp_path):
    layered(tmp_path)
    code, payload = adopt(tmp_path, "structure", "--confirm", "ARCH-knex-in-src-db")
    assert code == 0 and [(row["id"], row["says"], row["breaks"]) for row in payload["confirmed"]] == [("ARCH-knex-in-src-db", "Only `src/db/**` uses `knex`, apart from `src/api/report.ts`.", [])]
    assert "ARCH-knex-in-src-db" not in lines(tmp_path, "--all")
    rules = helper("rules", "select", "--target-dir", str(tmp_path), "--touched", "src/api/pay.ts")[1]
    assert "ARCH-knex-in-src-db" in rules and "Ask the user before a change goes against it." in rules
    before = (tmp_path / payload["confirmed"][0]["rule"]).read_bytes()
    assert adopt(tmp_path, "structure", "--confirm", "ARCH-knex-in-src-db")[0] == 0 and (tmp_path / payload["confirmed"][0]["rule"]).read_bytes() == before


@pytest.mark.parametrize("old,new,told", [
    ("**ARCH-knex-in-src-db**", "**TEAM-7**", "holds another rule than ARCH-knex-in-src-db"), ("status: active", "status: superseded", "is there already, and its rule is not in force")])
def test_confirming_never_overwrites_what_someone_made_of_a_rule(tmp_path, old, new, told):
    layered(tmp_path)
    adopt(tmp_path, "structure", "--confirm", "ARCH-knex-in-src-db")
    edit(tmp_path, ".nicodeen/rules/arch-knex-in-src-db.md", old, new)
    before = (tmp_path / ".nicodeen/rules/arch-knex-in-src-db.md").read_bytes()
    code, payload = adopt(tmp_path, "structure", "--confirm", "ARCH-src-db-below", "--confirm", "ARCH-knex-in-src-db")
    assert code == 1 and payload["error"].startswith(".nicodeen/rules/arch-knex-in-src-db.md ") and told in payload["error"]
    assert (tmp_path / ".nicodeen/rules/arch-knex-in-src-db.md").read_bytes() == before and not (tmp_path / ".nicodeen/rules/arch-src-db-below.md").exists()


def test_the_check_names_what_goes_against_a_confirmed_line(tmp_path):
    root = adopted_shop(tmp_path)
    layered(root)
    adopt(root, "structure", "--confirm", "ARCH-knex-in-src-db", "--confirm", "ARCH-src-db-below")
    assert not [one for one in adopt(root, "check")[1]["findings"] if "ARCH-" in one]
    edit(root, "src/api/pay.ts", "import", 'import knex from "knex";\nimport')
    write(root, {"src/db/audit.ts": 'import { pay } from "../api/pay";\n'})
    code, payload = adopt(root, "check")
    assert code == 1 and [one for one in payload["findings"] if "ARCH-" in one] == [
        "ARCH-knex-in-src-db is broken in src/api/pay.ts:1. The rule: Only `src/db/**` uses `knex`, apart from `src/api/report.ts`. Put the code right, or ask the user to change the rule.",
        "ARCH-src-db-below is broken in src/db/audit.ts:1 uses src/api/pay.ts. The rule: `src/db/**` uses nothing from the rest of `src/**`. Put the code right, or ask the user to change the rule."]
    assert not [one for one in adopt(root, "check", "--area", "01-cart")[1]["findings"] if "ARCH-" in one]


def test_a_rule_that_can_no_longer_be_checked_says_so(tmp_path):
    root = adopted_shop(tmp_path)
    layered(root)
    adopt(root, "structure", "--confirm", "ARCH-knex-in-src-db", "--confirm", "ARCH-src-db-below")
    edit(root, ".nicodeen/rules/arch-src-db-below.md", "uses nothing from the rest of", "keeps away from the rest of")
    edit(root, ".nicodeen/rules/arch-knex-in-src-db.md", "`src/db/**` uses", "`src/store/**` uses")
    code, payload = adopt(root, "check")
    assert code == 1 and [one for one in payload["findings"] if "ARCH-" in one] == [
        "ARCH-knex-in-src-db is about src/store/**, which is gone. Word it again, or remove .nicodeen/rules/arch-knex-in-src-db.md if the user drops it.",
        "ARCH-src-db-below can't be checked as .nicodeen/rules/arch-src-db-below.md words it. Give its first sentence the form that adopt structure wrote, with what may go against it at the end: ..., apart from `src/a.ts`, `src/b/**`. "
        "Or take ARCH- off its ID, and only reviews hold the code to it."]
    printed = shown(root, "structure")
    assert "keeps away from the rest of" in printed and "Can't be checked as it is worded" in printed
    edit(root, ".nicodeen/rules/arch-src-db-below.md", "**ARCH-src-db-below**", "**DB-BELOW**")
    assert not [one for one in adopt(root, "check")[1]["findings"] if "arch-src-db-below" in one]


def test_a_rule_whose_other_side_is_gone_says_so(tmp_path):
    root = adopted_shop(tmp_path)
    layered(root)
    adopt(root, "structure", "--confirm", "ARCH-src-db-below", "--confirm", "ARCH-knex-in-src-db")
    rule = ".nicodeen/rules/arch-src-db-below.md"
    edit(root, rule, "the rest of `src/**`", "`src/web/**`")
    write(root, dict.fromkeys(("src/db/orders.ts", "src/db/users.ts", "src/db/carts.ts", "src/api/report.ts"), 'import pg from "pg";\n'))
    assert [one for one in adopt(root, "check")[1]["findings"] if "ARCH-" in one] == [
        "ARCH-knex-in-src-db is about knex, which nothing here uses. Word it again, or remove .nicodeen/rules/arch-knex-in-src-db.md if the user drops it.",
        f"ARCH-src-db-below is about src/web/**, which is gone. Word it again, or remove {rule} if the user drops it."]


@pytest.mark.parametrize("ending,through", [
    (", apart from `src/api/report.ts`", True), (" except `src/api/report.ts`", True), (" (except for `src/api/report.ts`)", True), (", other than `src/api/report.ts` and `src/main.ts`", True),
    (", except in `src/main.ts`, `src/api/report.ts`, and `src/old/**`, which go next year", True), (", but not `src/api/report.ts`", True), (" excluding `src/main.ts`", False), ("", False)])
def test_what_may_go_against_a_line_is_read_however_a_person_puts_it(tmp_path, ending, through):
    root = adopted_shop(tmp_path)
    layered(root)
    adopt(root, "structure", "--confirm", "ARCH-knex-in-src-db")
    edit(root, ".nicodeen/rules/arch-knex-in-src-db.md", "uses `knex`, apart from `src/api/report.ts`.", f"uses `knex`{ending}.")
    findings = [one for one in adopt(root, "check")[1]["findings"] if "ARCH-" in one]
    assert (not findings) if through else len(findings) == 1 and findings[0].startswith("ARCH-knex-in-src-db is broken in src/api/report.ts:1.")


def test_a_modules_own_file_beside_its_folder_is_part_of_it(tmp_path):
    """As `src/db.rs` is for `src/db/`: what it uses and who uses it counts for the folder."""
    write(tmp_path, {"Cargo.toml": RUST, "src/main.rs": "mod cmd;\nmod db;\nmod import;\n", "src/db.rs": "mod dir;\nuse serde_json::Value;\n", "src/db/dir.rs": "use serde_json::Value;\n",
                     "src/import.rs": "mod z;\nuse crate::db::Db;\n", "src/import/z.rs": "use crate::db::Db;\n", "src/import/fasd.rs": "use crate::db::dir::Dir;\n", "src/cmd.rs": "mod add;\nuse crate::db::Db;\n", "src/cmd/add.rs": "use crate::db::Db;\n"})
    found = lines(tmp_path, "--all")
    assert {own: (row["says"], row["support"], row["breaks"]) for own, row in found.items()} == {
        "ARCH-serde-json-in-src-db": ("Only `src/db/**` uses `serde_json`.", "2 files there; 5 files elsewhere go through them", []),
        "ARCH-src-db-below": ("`src/db/**` uses nothing from the rest of `src/**`.", "5 files elsewhere use `src/db/**`", [])}
    adopt(tmp_path, "structure", "--confirm", "ARCH-src-db-below")
    assert "ARCH-src-db-below" in helper("rules", "select", "--target-dir", str(tmp_path), "--touched", "src/db.rs")[1]
    write(tmp_path, {"src/db/dir.rs": "use crate::import::Importer;\n", "src/db.rs": "mod dir;\nuse crate::cmd::add::run;\n"})
    assert adopt(tmp_path, "structure")[1]["confirmed"][0]["breaks"] == ["src/db.rs:2 uses src/cmd/add.rs", "src/db/dir.rs:1 uses src/import.rs"]
    rule = tmp_path / ".nicodeen/rules/arch-src-db-below.md"
    assert "at its end: ..., apart from `src/a.ts`, `src/b/**`." in rule.read_text(encoding="utf-8")


def test_folders_kept_apart(tmp_path):
    names = ("cart", "orders", "users", "search", "coupons")
    layered(tmp_path, {**{f"src/features/{name}/view.ts": 'import { button } from "../shared/button";\nimport "./state";\n' for name in names}, **{f"src/features/{name}/state.ts": "" for name in names},
                       "src/features/shared/button.ts": "", "src/features/shared/colors.ts": ""})
    row = lines(tmp_path)["ARCH-src-features-apart"]
    assert (row["says"], row["support"], row["breaks"]) == ("The folders in `src/features/**` use nothing from each other, apart from `src/features/shared/**`.", "5 folders", [])
    adopt(tmp_path, "structure", "--confirm", "ARCH-src-features-apart")
    write(tmp_path, {"src/features/cart/total.ts": 'import { rate } from "../coupons/state";\n', "src/features/index.ts": 'import "./cart/view";\n'})
    assert adopt(tmp_path, "structure")[1]["confirmed"][0]["breaks"] == ["src/features/cart/total.ts:1 uses src/features/coupons/state.ts"]


def test_weak_lines_wait_behind_all(tmp_path):
    layered(tmp_path, {"src/ids.ts": 'import { nanoid } from "nanoid";\n', **{f"src/pages/p{number}.ts": 'import "../ids";\n' for number in range(4)}})
    payload = adopt(tmp_path, "structure")[1]
    assert payload["more"] == 1 and "ARCH-nanoid-in-src-ids-ts" not in {row["id"] for row in payload["found"]} and "1 weaker line: --all" in shown(tmp_path, "structure")
    assert lines(tmp_path, "--all")["ARCH-nanoid-in-src-ids-ts"]["says"] == "Only `src/ids.ts` uses `nanoid`."


def test_a_small_or_mixed_project_claims_nothing(tmp_path):
    write(tmp_path, {"a.py": "import requests", "b.py": "import a", "vite.config.ts": 'import vite from "vite";\nconst a = process.env.A;', "docs/conf.py": "import sphinx"})
    printed = shown(tmp_path, "structure")
    assert "Nothing more here is kept to clearly enough to call it a decision." in printed and "ARCH-" not in printed


def test_an_unknown_line_is_refused(tmp_path):
    code, payload = adopt(layered(tmp_path), "structure", "--confirm", "ARCH-no")
    assert code == 1 and payload["error"] == "Nothing here has the ID ARCH-no. Run adopt structure --all to see them."
    assert not (tmp_path / ".nicodeen").exists()


Rule = forge.adopt_structure.Rule


@pytest.mark.parametrize("rule", [
    Rule("kept", "src/db/**", ("knex",)), Rule("kept", "config/**", ("environment variables",), ("a.go",)), Rule("lowest", "model/**"), Rule("lowest", "src/a/**", ("src/**",), ("src/a/b.ts", "src/c/**")),
    Rule("below", "src/a/**", ("src/b/**", "src/c.ts")), Rule("apart", "src/**", (), ("src/shared/**",))])
def test_a_sentence_is_read_back_as_it_was_meant(rule):
    said = forge.adopt_structure.say(rule)
    assert forge.adopt_structure.heard(f"{said} Ask the user before a change goes against it.") == rule
    assert json.loads(json.dumps(said)) == said and forge.adopt_structure.heard(f"Mostly: {said}") is None
