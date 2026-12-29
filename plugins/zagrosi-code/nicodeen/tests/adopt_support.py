"""A small shop that nicodeen never planned, and one of its areas taken over, for the adopt tests."""

from __future__ import annotations

import contextlib
import functools
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import write

forge = load_runtime(SCRIPT)

CART = '''import { db } from "./db";

export async function addItem(req, res) {
  const { id, count } = req.body;
  if (count > 10) return res.status(400).end();
  await db.items.insert({ id, count });
  res.status(201).end();
}

export async function emptyCart(req, res) {
  await db.items.deleteAll();
  res.status(204).end();
}
'''
APP = '''import express from "express";
import { addItem, emptyCart } from "./cart";
const app = express();
app.post("/cart", addItem);
app.delete("/cart", emptyCart);
app.get("/health", (req, res) => res.end());
app.listen(3000);
'''
TESTS = '''import { addItem, emptyCart } from "../src/cart";

it("adds a product", async () => {
  expect(await call(addItem, { id: "a", count: 1 })).toBe(201);
});

it("refuses more than ten", async () => {
  expect(await call(addItem, { id: "a", count: 11 })).toBe(400);
});
'''
SHOP = {"package.json": '{"name": "shop", "private": true, "dependencies": {"express": "5"}}', "src/app.ts": APP, "src/cart.ts": CART, "tests/cart.test.ts": TESTS}
BRIEF = '''# What shop does today

## Cart

- REQ-CART-01: Whoever posts a product and a count of at most ten gets it into the cart and the answer 201.
- REQ-CART-02: Emptying the cart deletes every item in it, whoever put it there.
'''
ENTRIES = '''
### REQ-CART-01 Put a product in the cart

- Ways in: `POST /cart`
- Code: `src/cart.ts#addItem`
- Proof: `tests/cart.test.ts#adds a product`,
  `tests/cart.test.ts#refuses more than ten`

### REQ-CART-02 Empty the cart

- Ways in: `DELETE /cart`
- Code: `src/cart.ts#emptyCart`
- Proof: none: no test calls it yet
'''


def helper(*args: str) -> tuple[int, str]:
    """Run the helper in this process: its exit code and what it printed."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        code = forge.cli.main(list(args))
    return code, printed.getvalue()


def _asked(root: Path, action: str, *args: str) -> list[str]:
    budget = ["--budget", "900"] if action == "prove" and "--budget" not in args else []  # A busy computer must not cut a run off.
    return ["adopt", action, "--target-dir", str(root), *budget, *args]


def adopt(root: Path, *args: str) -> tuple[int, dict]:
    code, printed = helper(*_asked(root, *args))
    return code, json.loads(printed)


def shown(root: Path, action: str, *args: str) -> str:
    return helper(*_asked(root, action, "--pretty", *args))[1]


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def begin(root: Path) -> None:
    """Make the folder a repository whose commits have an author, as a computer may know none, and which Git does not tidy while a test copies it."""
    for command in (["init", "-q"], ["config", "user.email", "a@example.com"], ["config", "user.name", "A"], ["config", "maintenance.auto", "false"], ["config", "gc.auto", "0"]):
        git(root, *command)


def commit(root: Path, message: str = "change") -> str:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def edit(root: Path, name: str, old: str, new: str) -> None:
    text = (root / name).read_text(encoding="utf-8")
    assert text.count(old) == 1, (name, old)
    write(root, {name: text.replace(old, new)})


def shop(root: Path) -> Path:
    """The shop before anyone took it over."""
    write(root, SHOP)
    begin(root)
    commit(root, "a shop")
    return root


@functools.cache
def _adopted() -> tempfile.TemporaryDirectory:
    folder = tempfile.TemporaryDirectory(prefix="adopted-shop-")
    root = Path(folder.name) / "shop"
    root.mkdir()
    shop(root)
    assert adopt(root, "area", "cart", "--covers", "/cart", "--covers", "src/cart.ts")[0] == 0
    write(root, {"docs/product/requirements.md": BRIEF})
    edit(root, "docs/product/01-cart/spec.md", "\n## Left out\n", f"{ENTRIES}\n## Left out\n")
    code, report = adopt(root, "record", "--area", "01-cart")
    assert code == 0, report
    commit(root, "adopt the cart")
    return folder


def adopted_shop(root: Path) -> Path:
    """The shop with its cart taken over and recorded; made once and copied."""
    shutil.copytree(Path(_adopted().name) / "shop", root, dirs_exist_ok=True)
    return root
