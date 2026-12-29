"""What `workflow brief` says before an edit: who uses the files, what covers them, and what it could not trace."""
import json
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock

import pytest

from attestation_support import init_quiet_git
from forge_test_helpers import git_out, load_zagrosi_module, run_cmd, run_raw
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable

NOTE = "## Goal\nCancel an order by its number.\n\n## Decided\nThe owner keeps `load_order` in src/orders.py as it is.\n\n## Next\nRun the tests."
LESSON = "## {}\napplies_when: {}\nretire_when: orders are gone\n"


def write(root, files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


def commit(root):
    git_out(root, "add", "-A")
    git_out(root, "-c", "user.name=Test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false", "commit", "-qm", "change")


@pytest.fixture
def shop(tmp_path):
    init_quiet_git(tmp_path, "-b", "main")
    write(tmp_path, {
        "src/orders.py": "def load_order(): return 1\n",
        "src/forms.py": "from pathlib import Path\n\nclass Form: pass\n\ndef load_form(): return Form(Path())\n",
        "tests/test_order.py": "from src.orders import load_order\nassert load_order()\n",
        "ui.py": "from src.orders import load_order\nprint(load_order())\n",
    })
    commit(tmp_path)
    return tmp_path


@pytest.fixture(scope="module")
def module():
    return load_zagrosi_module().workflow_brief


def workflow(root, action, *argv, status=0):
    result = run_raw("workflow", action, "--target-dir", str(root), *argv)
    assert result.returncode == status, result.stdout + result.stderr
    return json.loads(result.stdout)


def brief(root, *files, status=0):
    return workflow(root, "brief", *(part for name in files for part in ("--file", name)), status=status)


def users(report):
    """The files that the answer names as users, each with how sure it is."""
    return {row["path"]: row["confidence"] for row in report["callers"]}


def test_a_brief_names_the_users_the_tests_and_accepted_examples(shop):
    write(shop, {"src/forms.py": "class Unreviewed: pass\n", "bench/orders.py": "import time\n", "bench/forms.py": "import time\n",
                 "tests/orders.test.js": "", "tests/shop/test_orders.py": "", "tests/test_orders_of_magnitude.py": ""})
    report = brief(shop, "src/orders.py")
    assert report["callers"] == [{"path": "ui.py", "line": 1, "uses": ["load_order"], "confidence": "static"}]
    assert report["tests"] == [{"path": "tests/test_order.py", "why": "imports it"}, {"path": "tests/orders.test.js", "why": "has its name"},
                               {"path": "tests/shop/test_orders.py", "why": "has its name"}]
    assert report["workloads"] == ["bench/orders.py"]
    assert report["examples"] == [{"path": "src/forms.py", "symbols": ["Form", "load_form"], "imported_by": 0}]  # As accepted, not as on disk.
    assert (report["depth"], report["rollout"], report["more"], report["gaps"]) == ("lean", [], {}, [])
    text = run_raw("--pretty", "workflow", "brief", "--target-dir", str(shop), "--file", "src/orders.py").stdout
    assert text.startswith("Suggested depth: lean. Few files change, few import them") and "\nUsed by\n  ui.py:1 uses load_order\n" in text


def test_a_user_is_found_however_it_imports_the_file(shop):
    write(shop, {
        "src/settings.py": "LIMIT = 3\nLOW, HIGH = 1, 9\n", "limits.py": "from src.settings import LIMIT\n", "quiet.py": "import src.settings\n",
        "src/__init__.py": "from .settings import *\n", "range.py": "from src import HIGH\n",
        "web/Button.tsx": "const Button = () => null;\nexport default Button;\n", "web/Page.tsx": "import Button from './Button';\n",
        "web/shades.js": "module.exports = { dark: 1 };\n", "web/theme.js": "const shades = require('./shades');\n",
        "web/polyfill.ts": "globalThis.x = 1;\n", "web/main.ts": "import './polyfill';\n"})
    report = brief(shop, "src/settings.py", "web/Button.tsx", "web/shades.js", "web/polyfill.ts")
    assert {path for path, sure in users(report).items() if sure == "static"} == {"limits.py", "quiet.py", "src/__init__.py", "web/Page.tsx", "web/theme.js",
                                                                                  "web/main.ts"}
    assert users(report)["range.py"] == "uncertain"  # It gets the name through a wildcard.
    assert report["gaps"] == []


@pytest.mark.parametrize("files,static,uncertain", [
    # An index that hands on a default, for an .mjs file; a class behind a wildcard; a whole module.
    ({"web/edited.tsx": "const Card = 1;\nexport default Card;\n", "web/index.ts": "import Card from './edited';\nexport default Card;\n",
      "tool.mjs": "import Card from './web/index.js';\n"}, ["tool.mjs", "web/index.ts"], []),
    ({"web/edited.ts": "export abstract class Repo {}\n", "web/index.ts": "export * from './edited';\n", "page.ts": "import { Repo } from './web';\n"},
     ["web/index.ts"], ["page.ts"]),
    ({"web/edited.ts": "export const load = 1;\n", "web/index.ts": "import * as orders from './edited';\nexport { orders };\n",
      "page.ts": "import { orders } from './web';\norders.load;\n"}, ["web/index.ts"], ["page.ts"]),
    # Packs that load it late, below a text whose apostrophe starts nothing; a file of types.
    ({"web/edited.js": "export const load = 1;\n", "web/late.jsx": "const text = <h1>Don't panic</h1>;\nconst late = () => import(/* name: 'it' */ './edited');\n"},
     ["web/late.jsx"], []),
    ({"web/edited.d.ts": "export interface Row {}\n", "web/table.ts": "import { Row } from './edited';\n"}, ["web/table.ts"], []),
    # A package that is used whole, one that hands on what loads, and one at the top.
    ({"kit/edited.py": "def load(): return 1\n", "kit/__init__.py": "from . import edited\n", "main.py": "import kit\nkit.edited.load()\n",
      "desk.py": "from kit import edited\n", "wall.py": "from desk import edited\n"}, ["desk.py", "kit/__init__.py", "main.py"], ["wall.py"]),
    ({"kit/edited.py": "def load(): return 1\n", "kit/__init__.py": "try:\n    from .edited import load\nexcept ImportError:\n    load = None\n",
      "main.py": "from kit import load\n"}, ["kit/__init__.py", "main.py"], []),
    ({"edited.py": "def load(): return 1\n", "__init__.py": "from . import edited\n"}, ["__init__.py"], []),
    # A script takes the file beside it, not one that another folder has under src.
    ({"b/edited.py": "def load(): return 1\n", "b/main.py": "from edited import load\n", "a/src/edited.py": "def load(): return 2\n"}, ["b/main.py"], []),
    # What a folder's own settings call its main file, by whoever takes the folder.
    ({"kit/lib/edited.js": "exports.load = 1;\n", "kit/package.json": '{"main": "./lib/edited"}', "kit/demo/basic.js": "const kit = require('..');\nkit.load;\n",
      "page.ts": "import { load } from './kit/';\n", "kit/lib/a.js": "require('.');\n"}, ["kit/demo/basic.js", "page.ts"], []),
    # In a page, what "browser" names takes the place of the main file or of another one.
    ({"kit/edited.js": "exports.load = 1;\n", "kit/node.js": "exports.load = 2;\n", "kit/package.json": '{"name": "kit", "main": "node", "browser": "./edited.js"}',
      "kit/demo/basic.js": "const kit = require('..');\nkit.load;\n", "page.ts": "import { load } from 'kit';\n"}, [], ["kit/demo/basic.js", "page.ts"]),
    ({"kit/node.js": "exports.load = 2;\n", "kit/web.js": "exports.load = 1;\n", "kit/package.json": '{"browser": {"./node.js": "./web.js", "fs": false}}',
      "kit/a.js": "const { load } = require('./node');\n"}, ["kit/a.js"], []),
    ({"kit/web.js": "exports.load = 1;\n", "kit/node.js": "exports.load = 2;\n", "kit/package.json": '{"browser": {"./node.js": "./web.js", "fs": false}}',
      "kit/a.js": "const { load } = require('./node');\n"}, [], ["kit/a.js"]),
    # What a package names may be built, and so be in no commit. The source of it then goes by the name of the package.
    ({"kit/lib/index.ts": "export const load = 1;\n", "kit/package.json": '{"name": "kit", "main": "dist/index.js", "browser": "dist/web.js"}',
      "page.ts": "import { load } from 'kit';\n", "kit/demo.ts": "import { load } from '.';\n"}, [], ["page.ts"]),
    ({"kit/lib/index.ts": "export const load = 1;\n", "kit/package.json": '{"name": "kit", "main": "./dist/index.js", "browser": {"./dist/index.js": "./dist/web.js"}}',
      "page.ts": "import { load } from 'kit';\n"}, [], ["page.ts"]),
    # A bundler takes one of these for the import, as the system wants it that it builds for. Another has an ending that only its settings know.
    ({"web/edited.ios.tsx": "export const load = 1;\n", "web/edited.tsx": "export const load = 2;\n", "web/page.tsx": "import { load } from './edited';\n"}, [], ["web/page.tsx"]),
    ({"web/edited.tsx": "export const load = 2;\n", "web/edited.ios.tsx": "export const load = 1;\n", "web/page.tsx": "import { load } from './edited';\n"}, ["web/page.tsx"], []),
    ({"web/edited.desktop.ts": "export const load = 1;\n", "web/page.ts": "import { load } from './edited';\n", "kit/page.ts": "import { load } from './edited';\n"},
     [], ["web/page.ts"]),
    ({"web/edited/index.desktop.ts": "export const load = 1;\n", "web/page.ts": "import './edited';\n"}, [], ["web/page.ts"]),
    # One package that two folders hold a part of.
    ({"b/src/acme/edited.py": "def load(): return 1\n", "a/src/acme/shop.py": "from .edited import load\n"}, [], ["a/src/acme/shop.py"]),
    # Git ignores it, and others import it all the same.
    ({"made/edited.ts": "export const load = 1;\n", ".gitignore": "made/\n", "page.ts": "import { load } from './made/edited';\n"}, ["page.ts"], []),
    # The compiler's settings say where an import starts: with a folder that is called like a module of Node, by what they extend, in a jsconfig.json.
    ({"src/events/edited.ts": "export const load = 1;\n", "tsconfig.json": '{"compilerOptions": {"baseUrl": "src"}}',
      "src/main.ts": "import { load } from 'events/edited';\n"}, ["src/main.ts"], []),
    ({"libs/kit/edited.ts": "export const load = 1;\n", "tsconfig.base.json": """{
        // Where each part is. "https://example.org" is no comment.
        "compilerOptions": {"paths": {"@shop/*": ["libs/*"], /* the kit */ "$schema": ["https://example.org/*"],},},
      }""", "apps/web/tsconfig.json": '{"extends": ["../../tsconfig.base"], "compilerOptions": {"strict": true}}',
      "apps/web/main.ts": "import { load } from '@shop/kit/edited';\n"}, ["apps/web/main.ts"], []),
    ({"web/api/edited.js": "export const load = 1;\n", "web/jsconfig.json": '{"compilerOptions": {"paths": {"~/*": ["./*"]}}}',
      "web/main.js": "import { load } from '~/api/edited';\n"}, ["web/main.js"], []),
    ({"web/edited.js": "export const load = 1;\n", "web/package.json": '{"imports": {"#kit": {"browser": "./other.js", "default": "./edited.js"}}}',
      "web/main.js": "import { load } from '#kit';\n"}, ["web/main.js"], []),
    # What only declares the types is no second script. One with another ending is, for an import that names none.
    ({"web/edited.js": "export const load = 1;\n", "web/edited.d.ts": "export const load: number;\n", "web/edited.mjs": "export const load = 2;\n",
      "a.ts": "import { load } from './web/edited.js';\n", "b.ts": "import { load } from './web/edited';\n", "c.ts": "import { load } from './web/edited.mjs';\n"},
     ["a.ts"], ["b.ts"]),
    # A bundler's query, a text in backticks, an address, and a path that only the run completes.
    ({"web/edited.ts": "export const load = 1;\n", "a.ts": "import Work from './web/edited?worker&inline';\n", "b.ts": "const late = () => import(`./web/edited`);\n",
      "c.ts": "new Worker(new URL('./web/edited.ts', import.meta.url));\n", "d.js": "const file = require.resolve('./web/edited');\n"},
     ["a.ts", "b.ts", "c.ts", "d.js"], []),
    ({"web/pages/edited.ts": "export const load = 1;\n", "web/a.ts": "const page = (name) => import(`./pages/${name}.ts`);\n",
      "web/b.js": "const page = (name) => require('./pages/' + name);\n", "web/c.ts": "const pages = import.meta.glob<Page>(['!./old/*', './pages/*.ts']);\n",
      "web/d.js": "const pages = { ...require.context('./pages', true, /ts$/) };\n", "web/e.ts": "const text = (name) => import(`./texts/${name}.ts`);\n",
      "kit/web/pages.ts": "const other = (name) => import(`./pages/${name}.ts`);\n"}, [], ["web/a.ts", "web/b.js", "web/c.ts", "web/d.js"]),
    ({"kit/edited.py": "def load(): return 1\n", "a.py": "from importlib import import_module\nkit = import_module('kit.edited')\n",
      "b.py": "import importlib\nkit = [importlib.import_module(f'kit.{name}') for name in NAMES]\n",
      "kit/c.py": "import importlib\nkit = importlib.import_module('.' + NAME, __package__)\n",
      "kit/d/e.py": "import importlib\nkit = importlib.import_module('..' + NAME, __package__)\nother = importlib.import_module(f'.edited.{NAME}', __package__)\n"},
     ["a.py"], ["b.py", "kit/c.py", "kit/d/e.py"]),
    # A folder that is loaded whole, by a file in it or beside it.
    ({"web/edited.ts": "export const load = 1;\n", "web/index.ts": "const load = (name) => import(`./${name}.ts`);\n", "web/a/b.js": "exports.load = (name) => require('../' + name);\n",
      "web/a/c.ts": "const all = import.meta.glob('./*.ts');\n", "main.ts": "const load = (name) => import(`./${name}.ts`);\n"}, [], ["web/a/b.js", "web/index.ts"]),
    # A neighbour that is called like one of Python's own modules; a package behind its module.
    ({"jobs/queue.py": "class Job: pass\n", "jobs/main.py": "from queue import Job\n", "jobs/a.py": "import queue\n", "jobs/b.py": "from queue import Empty\n"},
     [], ["jobs/a.py", "jobs/main.py"]),
    ({"kit/__init__.py": "def load(): return 1\n", "kit/orders.py": "", "main.py": "import kit.orders\nkit.load()\n", "a.py": "import kit.orders\nkit.orders.x\n"},
     ["main.py"], []),
    # A file of a package takes the one beside it when it is started itself, but not in place of one of Python's own.
    ({"app/edited.py": "def load(): return 1\n", "app/__init__.py": "", "app/main.py": "from edited import load\n", "edited.py": "def load(): return 2\n"}, [], ["app/main.py"]),
    ({"app/edited.py": "def load(): return 1\n", "app/__init__.py": "", "app/main.py": "from edited import load\n", "kit/src/edited.py": "def load(): return 2\n"}, [], ["app/main.py"]),
    ({"app/edited/__init__.py": "def load(): return 1\n", "app/__init__.py": "", "app/main.py": "from edited import load\n"}, [], ["app/main.py"]),
    ({"app/json.py": "def load(): return 1\n", "app/__init__.py": "", "app/main.py": "from json import load\n"}, [], []),
    # One file is sure, by whichever of the folders above it is found.
    ({"src/shop/edited.py": "def load(): return 1\n", "src/shop/__init__.py": "", "src/shop/views.py": "from shop.edited import load\n",
      "src/main.py": "from shop.edited import load\n", "run.py": "import shop.edited\nshop.edited.load()\n"}, ["run.py", "src/main.py", "src/shop/views.py"], []),
    # The file that is started decides which of those above goes first, also where one stands beside the import. The one of another part is not meant.
    ({"b/config.py": "LIMIT = 1\n", "b/app/views.py": "from config import LIMIT\n", "config.py": "LIMIT = 2\n", "a/src/config.py": "LIMIT = 3\n"}, [], ["b/app/views.py"]),
    ({"config.py": "LIMIT = 1\n", "b/app/views.py": "from config import LIMIT\n", "b/config.py": "LIMIT = 2\n"}, [], ["b/app/views.py"]),
    ({"b/config.py": "LIMIT = 1\n", "b/app/views.py": "from config import LIMIT\n", "b/app/config.py": "PORT = 2\n", "b/main.py": "from app import views\n"}, [], ["b/app/views.py"]),
    ({"a/src/config.py": "LIMIT = 1\n", "b/app/views.py": "from config import LIMIT\n", "b/config.py": "LIMIT = 2\n"}, [], []),
    ({"a/src/config.py": "LIMIT = 1\n", "b/app/views.py": "from config import LIMIT\n"}, [], ["b/app/views.py"]),
    # Names behind a wildcard or an index, however they are written.
    ({"web/edited.ts": "export const a = (x, y) => [x, y], /* and */ load = 1;\nexport function *walk() {}\n", "web/index.ts": "export * from './edited';\n",
      "page.ts": "import { load } from './web';\n", "tour.ts": "import { walk } from './web';\n", "x.ts": "import { y } from './web';\n"},
     ["web/index.ts"], ["page.ts", "tour.ts"]),
    # Code behind a path that a value completes, behind a regular expression with a quote in it, without spaces, and behind a text within another.
    ({"web/edited.ts": "export default 1;\nexport const load = 1;\n",
      "a.js": "const text = (name) => require(`./texts/${name}`);\nimport { load } from './web/edited';\nconst mark = `x`;\n",
      "b.js": "const text = (name) => require('./texts/' + name); import { load } from './web/edited'; const mark = 'x';\n",
      "c.js": "const plain = (text) => text.replace(/[/`]/g, '');\nimport { load } from './web/edited';\nconst mark = `x`;\n",
      "d.js": "const mark = '';import{load}from'./web/edited';\n", "e.ts": "import type from './web/edited';\n",
      "f.js": "const none = (name) => `No ${name ? `such \\`${name}\\`` : 'name'}`;\nimport { load } from './web/edited';\nconst mark = `x`;\n",
      "g.js": "const none = (name) => `${name ? `It\\'s no \\\"${name}` : 'none'}`; import { load } from './web/edited'; const mark = 'x' + \"x\";\n",
      "h.js": "const title = `${name ? `${name}'s` : \"Your\"} cart`; const late = import('./web/edited'); const mark = `x`;\n"},
     ["a.js", "b.js", "c.js", "d.js", "e.ts", "f.js", "g.js", "h.js"], []),
    # Nothing is taken by its name, and the file runs or its types count all the same.
    ({"web/edited.ts": "export const load = 1;\n", "a.ts": "import {} from './web/edited';\n", "b.ts": "import type {} from './web/edited';\n",
      "c.ts": "export {} from './web/edited';\n"}, ["a.ts", "b.ts", "c.ts"], []),
    # The types that a comment takes, the list of AMD, what a test keeps of a module it replaces, a bundler's loader, and words of TypeScript and Flow.
    ({"web/edited.js": "export const load = 1;\n", "a.js": "/** @typedef {{ a: import('./other').A, b: Array<import('./web/edited').Load> }} Both */\n",
      "b.js": "/** @import { Load } from './web/edited' */\n", "c.ts": "/// <reference path=\"./web/edited.js\" />\n",
      "d.js": "define('d', ['require', './web/edited'], (require, edited) => edited.load);\n", "e.js": "const real = jest.requireActual('./web/edited');\n",
      "f.js": "import Work from 'worker-loader!./web/edited';\n", "g.ts": "import defer * as late from /* the kit */ './web/edited';\nlate.load;\n",
      "h.js": "import typeof Load from './web/edited';\n",
      "none.js": "/** As `const { load } = await import('./web/edited')` does. */\n// import { load } from './web/edited';\n"},
     ["d.js", "e.js", "f.js", "g.ts", "h.js"], ["a.js", "b.js", "c.ts"]),
    ({"web/edited.ts": "export const load = 1;\n", "web/index.ts": "export {\n  load, // the {first}\n  /* and */ load as save,\n} from './edited';\n",
      "page.ts": "import { save } from './web';\n"}, ["page.ts", "web/index.ts"], []),
    ({"kit/edited.py": "try:\n    import fast\nexcept ImportError:\n    def load(): return 1\nwith open(NAME) as text:\n    for row in text: pass\n",
      "kit/__init__.py": "from .edited import *\n", "main.py": "from kit import load\n", "row.py": "from kit import row\n"}, ["kit/__init__.py"], ["main.py", "row.py"])])
def test_a_user_is_found_behind_whatever_stands_between(shop, files, static, uncertain):
    write(shop, files)
    report = brief(shop, next(iter(files)))
    assert users(report) == dict.fromkeys(static, "static") | dict.fromkeys(uncertain, "uncertain"), report["gaps"]
    assert report["gaps"] == ([] if static or uncertain else [f"No file that was read imports it, so search for what starts it or loads it by name: {next(iter(files))}."])


def test_a_file_that_only_uses_the_same_name_is_no_user(shop):
    write(shop, {
        "src/clock.py": "timezone = 'UTC'\ndef now(): return timezone\n", "views.py": "from django.utils import timezone\nfrom arrow import now\n",
        "job.py": "from company.clock import now\n", "desk.py": "from company import clock\n", "kit/shelf.py": "def clock(): return 1\n", "wall.py": "from shelf import clock\n",
        "package.json": '{"dependencies": {"redis": "5"}}', "web/redis.ts": "export const createClient = 1;\n", "web/events.ts": "export class EventEmitter {}\n",
        "web/cache.ts": "import { createClient } from 'redis';\nimport { EventEmitter } from 'events';\n", "web/tasks.ts": "import { EventEmitter } from '~/events';\n"})
    report = brief(shop, "src/clock.py", "web/redis.ts", "web/events.ts")
    # Their imports name the module, though no file here answers. The one in wall.py leads to kit/shelf.py.
    assert users(report) == dict.fromkeys(("desk.py", "job.py", "web/tasks.ts"), "uncertain")
    assert report["depth"] == "lean"


def test_a_file_that_a_package_names_for_others_is_not_said_to_be_unused(shop):
    names = {"name": "kit", "main": "./src/node", "bin": {"kit": "src/run.js"}, "browser": {"./src/node.js": "./src/web.js", "fs": False},
             "exports": {".": {"import": "./src/node.mjs", "default": "./src/node.js"}, "./parts/*": "./src/parts/*.js", "./none/*": None}}
    named, other = [f"kit/src/{name}" for name in ("node.js", "node.mjs", "parts/a/b.js", "run.js", "web.js")], "kit/src/other.js"
    write(shop, {"kit/package.json": json.dumps(names), other: "", **dict.fromkeys(named, "")})
    for file in named:
        assert brief(shop, file)["gaps"] == [f"Named by a package.json, so whoever uses the package may use it: {file}."]
    assert brief(shop, other)["gaps"] == [f"No file that was read imports it, so search for what starts it or loads it by name: {other}."]


def test_a_file_that_nothing_leads_to_is_named_with_the_reason(shop):
    write(shop, {"src/broken.py": "def (", "main.go": "package main\n", "docs/use.md": "Use it.\n"})
    report = brief(shop, "src/ordrs.py", "src/forms.py", "main.go", "src/broken.py", "docs/use.md", "docs")
    assert report["reason"] == "Few files change, but who uses docs, main.go, src/broken.py and 2 more is unknown."
    assert report["gaps"] == [
        "A folder, so name the files in it to have them traced: docs.", "Not traced, as only imports in Python, JavaScript and TypeScript are read: main.go.",
        "No file that was read imports it, so search for what starts it or loads it by name: src/broken.py.",
        "No import that could be read leads to it, but not every one could, so search for its name: src/forms.py.",
        "Not in this project, so nothing was traced: src/ordrs.py.", "2 more like these."]


@pytest.mark.parametrize("files,said", [
    # Files that import too: some that nothing here reads, one with a name that is computed, one that does not parse, an alias of a bundler.
    ({"edited.py": "", "tour.ipynb": "{}", "types/a.pyi": "", "run.pyw": "", "b.vue": ""}, "Their imports are not read, so search them: run.pyw, tour.ipynb, types/a.pyi."),
    ({"edited.ts": "", "index.html": "", "docs/a.mdx": "", "b.pyi": ""}, "Their imports are not read, so search them: docs/a.mdx, index.html."),
    ({"edited.js": "", "bin/www": "#!/usr/bin/env node\nrequire('../edited');\n", "bin/serve": "#!/usr/bin/python3 -I\n", "bin/x": "#!/bin/sh\nnode .\n", "NOTICE": ""},
     "Their imports are not read, so search them: bin/www."),
    ({"edited.py": "", "bin/www": "#!/usr/bin/env -S bun run\n", "bin/serve": "#! /usr/bin/env -S uv run --script\n"}, "Their imports are not read, so search them: bin/serve."),
    ({"edited.py": "", "web/app.wsgi": "", "cgi/list.cgi": "#!/usr/bin/python3\n", "cgi/count.cgi": "#!/usr/bin/perl\n"},
     "Their imports are not read, so search them: cgi/list.cgi, web/app.wsgi."),
    ({"edited.py": "", "SConstruct": "", "Snakefile": "", "steps/a.smk": "", "MySConstruct": ""}, "Their imports are not read, so search them: SConstruct, Snakefile, steps/a.smk."),
    ({"edited.py": "", "a.py": "import importlib\n\nfor name in NAMES: importlib.import_module(name)\n", "b.py": "import runpy\nrunpy.run_path(NAME)\n"},
     "These load a module by a name that is computed as they run: a.py:3, b.py:2."),
    ({"edited.js": "", "a.js": "exports.load = (name) => require(name);\n", "b.ts": "const all = import.meta.glob(PLACES);\nimport.meta.glob([place('./x')]);\n",
       "c.js": "tool.require(name);\n"}, "These load a module by a name that is computed as they run: a.js:1, b.ts:1, b.ts:2."),
    ({"edited.ts": "", "a.ts": "import { load } from '$kit/orders';\nimport './gone';\nimport 'node:fs';\nimport '@/theme.css';\nimport './App.vue';\n"
       "const here = new URL('./', import.meta.url);\n"}, "These imports lead to no file that was found: ./gone (a.ts:2), $kit/orders (a.ts:1)."),
    ({"edited.py": "", "a.py": "import ("}, "a.py: invalid or unsupported Python. Inspect its imports manually."),
    ({"edited.ts": "", "web/tsconfig.json": "{"}, "web/tsconfig.json: cannot resolve project aliases from this configuration.")])
def test_what_no_import_leads_to_may_be_used_where_one_was_not_read(shop, files, said):
    write(shop, files)
    edited = next(iter(files))
    assert brief(shop, edited)["gaps"] == [f"No import that could be read leads to it, but not every one could, so search for its name: {edited}.", said]


def test_impact_names_the_same_users_and_what_was_not_read(shop):
    write(shop, {"web/Button.ios.tsx": "export const Button = 1;\n", "web/Wide.desktop.tsx": "export const Wide = 1;\n", "app.js": "exports.start = 1;\n",
                 "web/Home.tsx": "import { Button } from './Button';\nimport { Wide } from './Wide';\n", "bin/www": "#!/usr/bin/env node\nrequire('../app');\n"})
    for path, name, by in (("web/Button.ios.tsx", "Button", {"web/Home.tsx": "uncertain"}), ("web/Wide.desktop.tsx", "Wide", {"web/Home.tsx": "uncertain"}), ("app.js", "start", {})):
        impact = json.loads(run_raw("impact", "--target-dir", str(shop), "--file", path, "--symbol", name).stdout)
        report, missing = brief(shop, path), "Their imports are not read, so search them: bin/www."
        assert {row["path"]: row["confidence"] for row in impact["callers"]} == users(report) == by
        assert missing in impact["gaps"] and missing in report["gaps"]


@BOUND_BY_PERMISSIONS
def test_what_is_closed_to_this_user_may_hide_a_user(shop, module):
    """A script without an ending may start either language, and Git says nothing of files that it holds in a folder which it ignores."""
    write(shop, {"app.js": "exports.start = 1;\n", "bin/www": "#!/usr/bin/env node\nrequire('../app');\n", "data/App.vue": "<script>import '../app'</script>\n",
                 "data/www": "", "data/a.txt": ""})
    commit(shop)
    (shop / ".git/info/exclude").write_text("data\n")
    with unreadable(shop / "bin/www", shop / "data"):
        impact = json.loads(run_raw("impact", "--target-dir", str(shop), "--file", "app.js", "--symbol", "start").stdout)
        assert module._as_listed(shop, "Data/a.txt", {"data/a.txt": "data/a.txt"}) == "Data/a.txt"
        missing = "Their imports are not read, so search them: bin/www, data/App.vue, data/www."
        assert brief(shop, "app.js")["gaps"] == ["No import that could be read leads to it, but not every one could, so search for its name: app.js.", missing]
    assert missing in impact["gaps"]


def test_of_many_files_without_an_ending_only_the_first_are_opened_and_the_others_named(shop, monkeypatch):
    """As in a store of data. A script lies nearer to the top, and is among the first."""
    snapshots, looks, look = load_zagrosi_module().change_snapshot, [], os.lstat
    write(shop, {"tools/bin/serve": "#!/usr/bin/env python3\n"})
    monkeypatch.setattr(os, "lstat", lambda path, **kwargs: looks.append(path) or look(path, **kwargs))
    data = [f"data/0/{number}/{number}" for number in range(20000)]
    unread = snapshots.unread(shop, [*data, "tools/bin/serve"])
    assert len(looks) == 5000 and unread[True][0] == "tools/bin/serve" and unread[True][1:] == unread[False] == sorted(sorted(data)[4999:])


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs need POSIX")
def test_a_link_to_a_pipe_is_not_waited_for(shop, tmp_path_factory):
    os.mkfifo(pipe := tmp_path_factory.mktemp("elsewhere") / "pipe")
    (shop / "queue").symlink_to(pipe)
    said = run_raw("workflow", "brief", "--target-dir", str(shop), "--file", "ui.py", timeout=30)
    assert json.loads(said.stdout)["gaps"] == ["No file that was read imports it, so search for what starts it or loads it by name: ui.py."]


def test_an_import_of_an_installed_package_is_none_of_the_project(shop):
    write(shop, {"shop/forms.py": "", "blog/a.py": "from django import forms\n", "blog/b.py": "from rest_framework import forms\n", "blog/c.py": "from wtf import forms\n",
                 "blog/d.py": "from yaml import forms\n", "blog/e.py": "from company import forms\n", "blog/f.py": "from django.shop import forms\n",
                 "requirements/base.txt": "Django>=5\n", "uv.lock": '[[package]]\nname = "djangorestframework"\n\n[[package]]\nname = "company-shop"\n',
                 "pyproject.toml": '[project]\nname = "company_shop"\ndependencies = ["WTF>=1"]\n[tool.poetry.group.dev.dependencies]\npyyaml = "*"\n'})
    assert users(brief(shop, "shop/forms.py")) == {"blog/e.py": "uncertain"}


def test_a_package_is_known_however_a_python_project_asks_for_it(shop):
    lines = ["pinned==1.0 \\\n    --hash=sha256:00", "extras[a,b] >= 2 ; python_version > '3'", "brackets (>=1)", "bare  # why", "built --config-setting=a=b",
             "address @ git+https://example.org/x.git", "git+https://example.org/link.git", "wheels/x.whl", "-r listed.txt", "-e ./folder", "./dotted", "# comment"]
    toml = """[build-system]
requires = ["builder>=1"]
[project]
dependencies = ["main~=1.0"]
[project.optional-dependencies]
docs = ["optional"]
[dependency-groups]
test = ["grouped", {include-group = "docs"}]
[tool.uv]
dev-dependencies = ["uvdev"]
[tool.poetry.dependencies]
poetic = "^2"
beside = {path = "../beside"}
[tool.poetry.dev-dependencies]
poetdev = "*"
"""
    known = ["pinned", "extras", "brackets", "bare", "built", "address", "builder", "main", "optional", "grouped", "uvdev", "poetic", "poetdev", "link", "locked", "numbered"]
    others = ["listed", "folder", "dotted", "wheels", "git", "comment", "beside", "broken", "setting"]
    write(shop, {"shop/forms.py": "", "dev-requirements.txt": "\n".join([*lines, ""]), "pyproject.toml": toml, "lib/poetry.lock": '[[package]]\nname = "locked"\n',
                 "old/pyproject.toml": "[project\ndependencies = ['broken']\n", "odd/pyproject.toml": "[project]\nname = 3\ndependencies = ['numbered']\n",
                 "setup.py": "setting = 1\n", **{f"blog/of_{name}.py": f"from {name} import forms\n" for name in (*known, *others)}})
    assert users(brief(shop, "shop/forms.py")) == {f"blog/of_{name}.py": "uncertain" for name in others}


@pytest.mark.parametrize("file,text", [("pyproject.toml", "[project]\nname = 'acme'\n"), ("setup.cfg", "[metadata]\nname = acme\n"),
                                       ("setup.py", "from setuptools import setup\nsetup(name='acme', package_dir={'acme': 'src'})\n")])
def test_a_project_that_asks_for_itself_is_not_taken_for_an_installed_package(shop, file, text):
    write(shop, {"src/forms.py": "", "blog/a.py": "from acme import forms\n", "requirements.txt": "acme @ git+https://example.org/acme.git\n", file: text})
    assert users(brief(shop, "src/forms.py")) == {"blog/a.py": "uncertain"}


def test_a_model_of_another_app_or_package_is_not_the_one_that_is_edited(shop):
    write(shop, {"shop/models.py": "", "blog/models.py": "from django.db import models\n", "blog/views.py": "from shop.models import Order\n",
                 "apps/__init__.py": "", "apps/shop/models.py": "", "apps/shop/views.py": "from company.shop.models import Order\n"})
    assert users(brief(shop, "shop/models.py")) == {"blog/views.py": "static", "apps/shop/views.py": "uncertain"}


def test_the_projects_own_warnings_stay_out_of_the_answer(shop):
    write(shop, {"src/shapes.py": "import re\nDIGIT = re.compile('\\d')\nif DIGIT is 1: pass\n", "use.py": "import src.shapes\nsrc.shapes.DIGIT is 1\n"})
    result = run_raw("workflow", "brief", "--target-dir", str(shop), "--file", "src/shapes.py")
    assert users(json.loads(result.stdout)) == {"use.py": "static"} and result.stderr == ""


def test_a_path_that_no_reservation_can_hold_stops_nothing(shop, module, monkeypatch):
    write(shop, {"app/items/[id]/page.tsx": "import { load } from '../../../lib/items';\n", "lib/items.ts": "export const load = 1;\n"})
    monkeypatch.setattr(module, "_board", lambda root, gaps: [{"name": "Ann", "paths": ["lib"]}])
    report = module._brief(shop, ["lib/items.ts"], None, module.MOST)
    assert users(report) == {"app/items/[id]/page.tsx": "static"} and report["reserved"] == {"lib/items.ts": ["Ann"]}
    assert report["gaps"] == ["app/items/[id]/page.tsx: cannot compare this path with team reservations."]


def test_what_may_hide_a_user_is_said(shop):
    write(shop, {"web/user.js": "exports.load = 1;\n", "web/index.js": "module.exports = {\n  user: require('./user'),\n};\n", "web/api.js": "exports.user = require('./user');\n",
                 "web/page.js": "const { user } = require('.');\n", "web/App.vue": "<script>import './user'</script>\n", "src/odd.py": "x = 1\n"})
    git_out(shop, "config", "core.sparseCheckout", "true")
    (shop / "src/odd.py").write_bytes(b"x = '\xff'\n")
    report = brief(shop, "web/user.js", "src/odd.py")
    assert report["gaps"] == ["A link, or no UTF-8 text, so not traced: src/odd.py.", "web/api.js, web/index.js may hand on what it loads from web/user.js, so look who uses that.",
                              "Their imports are not read, so search them: web/App.vue.", "This is a sparse checkout, so nothing outside it was read.",
                              "src/odd.py is not UTF-8."], report["gaps"]
    git_out(shop, "config", "core.sparseCheckout", "false")
    assert brief(shop, "src/forms.py")["gaps"] == ["No import that could be read leads to it, but not every one could, so search for its name: src/forms.py.",
                                                   "src/odd.py is not UTF-8."]


def test_files_are_named_from_the_folder_that_is_the_target(shop):
    write(shop, {"shop/src/orders.py": "def pay(): return 1\n", "shop/run.py": "from src.orders import pay\n"})
    assert workflow(shop / "src", "brief", "--file", "orders.py")["files"] == ["src/orders.py"]
    report = workflow(shop / "shop", "brief", "--file", "src/orders.py", "--file", str(shop / "ui.py"))
    assert report["files"] == ["shop/src/orders.py", "ui.py"] and list(users(report)) == ["shop/run.py"]


@pytest.mark.skipif(not Path(__file__.upper()).exists(), reason="this disk tells Orders.py from orders.py")
def test_a_name_in_another_letter_case_is_the_file_that_git_lists(shop):
    for report in (brief(shop, "src/Orders.py", "src/orders.py"), brief(shop.parent / shop.name.upper(), "src/orders.py")):
        assert report["files"] == ["src/orders.py"] and list(users(report)) == ["ui.py"]


@pytest.mark.skipif(sys.platform != "darwin", reason="other systems hold both names")
def test_an_accent_apart_from_its_letter_names_the_same_file(shop):
    write(shop, {"src/caf\u00e9.py": "def pay(): return 1\n", "till.py": "from src.caf\u00e9 import pay\n"})
    git_out(shop, "config", "core.precomposeunicode", "true")
    commit(shop)
    report = brief(shop, "src/cafe\u0301.py")
    assert report["files"] == ["src/caf\u00e9.py"] and list(users(report)) == ["till.py"]


def test_a_test_goes_by_a_name_that_many_folders_hold_where_the_folders_agree(shop):
    write(shop, dict.fromkeys(["main.py", "a/main.py", "tests/test_main.py", "tests/a/test_main.py", "a/tests/test_main.py", "b/tests/test_main.py", "bench/main.py"], ""))
    assert {file: [row["path"] for row in brief(shop, file)["tests"]] for file in ("main.py", "a/main.py")} == {
        "main.py": ["tests/test_main.py"], "a/main.py": ["a/tests/test_main.py", "tests/a/test_main.py"]}
    assert brief(shop, "main.py")["workloads"] == ["bench/main.py"]


def test_a_deleted_file_still_has_its_users(shop):
    (shop / "src/orders.py").unlink()
    report = brief(shop, "src/orders.py")
    assert list(users(report)) == ["ui.py"] and [row["path"] for row in report["tests"]] == ["tests/test_order.py"] and report["gaps"] == []


def test_names_passed_on_by_two_wildcards_are_said_to_be_unknown(shop):
    write(shop, {"web/user.ts": "export class User {}\n", "web/entry.ts": "export * from './user';\n", "web/index.ts": "export * from './entry';\n",
                 "web/page.ts": "import { User } from './index';\n"})
    report = brief(shop, "web/entry.ts")
    assert list(users(report)) == ["web/index.ts"] and "Not every name that web/entry.ts offers is known" in report["gaps"][0]


@pytest.mark.parametrize("files,depth,kinds", [
    (["package.json"], "lean", ["dependencies"]), (["requirements/base.txt", "dev-requirements.txt", "setup.cfg"], "lean", ["dependencies"]),
    (["composer.json", "package-lock.json", "CMakeLists.txt", "shop.gemspec"], "lean", ["dependencies"]), (["go.mod", "uv.lock"], "lean", ["dependencies"]), (["docker-compose.yml"], "lean", ["CI or deployment"]),
    (["billing/charge.py"], "deep", ["payments"]), (["src/login.ts"], "deep", ["sign-in or permissions"]),
    (["src/auth_service.py"], "deep", ["sign-in or permissions"]), (["migrations/001.sql"], "deep", ["database schema"]),
    (["src/useAuth.ts"], "deep", ["sign-in or permissions"]), (["src/SSOButton.tsx"], "deep", ["sign-in or permissions"]), (["lib/refreshTokens.js"], "deep", ["sign-in or permissions"]),
    (["src/createPayment.ts"], "deep", ["payments"]), (["alembic/versions/0001_add_users.py"], "deep", ["database schema"]), (["db/migrate/2_add.rb"], "deep", ["database schema"]),
    (["db/structure.sql"], "deep", ["database schema"]), (["src/theme/tokens.ts", "src/tokenizer.py", "src/authors.py", "aclocal.m4"], "lean", []),
    (["tests/test_login.py", "tests/billing/test_charge.py"], "lean", []), (["README.md"], "lean", []),
    ([f"src/part{number}.py" for number in range(5)], "standard", []), ([f"tests/test_part{number}.py" for number in range(5)], "lean", [])])
def test_only_what_is_edited_decides_the_depth_and_the_rollout_notes(module, files, depth, kinds):
    rollout = module._rollout(files)
    assert {row["kind"]: row["files"] for row in rollout} == dict.fromkeys(kinds, files)
    assert module._depth(files, [], rollout, [])[0] == depth


def test_users_that_are_uncertain_raise_the_depth_too(module):
    callers = [{"confidence": "static"}] * 2 + [{"confidence": "uncertain"}] * 4
    assert module._depth(["src/a.py"], callers, [], []) == ("standard", "6 code files import what changes or may do so.")
    assert module._depth(["src/a.py"], callers[1:], [], [])[0] == "lean"


def test_every_kind_of_risk_that_sorts_pull_requests_has_its_rollout_note(module):
    assert module.ROLLOUT.keys() == module.path_kinds.RISKS.keys() and set(module.DEEP) < module.ROLLOUT.keys()


def test_money_in_a_caller_leaves_the_depth_and_much_use_raises_it(shop):
    write(shop, {f"billing/part{number:03}.py": "from src.forms import load_form\n" for number in range(5)})
    assert brief(shop, "src/forms.py")["depth"] == "lean"
    write(shop, {f"billing/part{number:03}.py": "from src.forms import Form, load_form\nload_form()\nForm()\n" for number in range(300)})
    result = run_raw("workflow", "brief", "--target-dir", str(shop), "--file", "src/forms.py")
    report = json.loads(result.stdout)
    assert (report["depth"], report["reason"]) == ("standard", "300 code files import what changes.")
    assert len(report["callers"]) == 12 and report["more"] == {"callers": 288} and len(result.stdout) < 4000
    everyone = workflow(shop, "brief", "--file", "src/forms.py", "--all")
    assert len(everyone["callers"]) == 300 and everyone["more"] == {}


def test_a_large_file_that_is_no_source_is_not_read(shop):
    with (shop / "tour.mp4").open("wb") as film:
        film.truncate(129 << 20)
    assert list(users(brief(shop, "src/orders.py"))) == ["ui.py"]


@pytest.mark.skipif(os.name == "nt", reason="Windows has no such name")
def test_a_name_that_windows_cannot_have_stops_nothing(shop):
    write(shop, {"a\\b.txt": "", "a\\b.py": ""})
    report = brief(shop, "src/orders.py")
    assert list(users(report)) == ["ui.py"] and report["gaps"] == ["Skipped a\\b.py, a name that not every system can have."]


def test_a_test_that_may_import_it_is_not_said_to(shop):
    write(shop, {f"apps/tests/test_{number:02}.py": "from company.orders import pay\n" for number in range(12)})
    report = brief(shop, "src/orders.py")
    assert report["tests"][0] == {"path": "tests/test_order.py", "why": "imports it"} and {row["why"] for row in report["tests"][1:]} == {"may import it"}


def test_notes_that_cannot_be_read_are_a_gap(shop, module, monkeypatch):
    monkeypatch.setattr(module.handover, "told", Mock(side_effect=ValueError("the store belongs to somebody else")))
    report = module._brief(shop, [str(shop / "src/orders.py")], None, module.MOST)
    assert report["notes"] == [] and report["gaps"] == ["The notes of earlier sessions cannot be read: the store belongs to somebody else"] and report["callers"]


def test_the_brief_shows_notes_of_other_checkouts_and_the_lessons_that_match(shop):
    peer = shop.parent / f"{shop.name}-peer"
    git_out(shop, "worktree", "add", "-qb", "cancel", str(peer))
    (shop.parent / f"{shop.name}.md").write_text(NOTE)
    assert run_raw("handover", "save", "--target-dir", str(peer), "--note", str(shop.parent / f"{shop.name}.md")).returncode == 0
    write(shop, {".nicodeen/lessons.md": LESSON.format("Cancel twice in a test of `src/orders.py`", "changing orders") + LESSON.format("Pin the clock", "testing time")})
    report = brief(shop, "src/orders.py")
    note, = report["notes"]
    assert (note["branch"], note["names"]) == ("cancel", ["src/orders.py"]) and note["path"].startswith(str(peer.resolve()))
    assert (note["goal"], note["decided"]) == ("Cancel an order by its number.", "The owner keeps `load_order` in src/orders.py as it is.")
    assert report["lessons"] == [{"title": "Cancel twice in a test of `src/orders.py`", "source": ".nicodeen/lessons.md:1"}]


@BOUND_BY_PERMISSIONS
def test_a_closed_checkout_hides_only_its_own_notes(shop):
    peers = {name: shop.parent / f"{shop.name}-{name}" for name in ("open", "shut")}
    (shop.parent / f"{shop.name}.md").write_text(NOTE)
    for name, peer in peers.items():
        git_out(shop, "worktree", "add", "-qb", name, str(peer))
        assert run_raw("handover", "save", "--target-dir", str(peer), "--note", str(shop.parent / f"{shop.name}.md")).returncode == 0
    with unreadable(peers["shut"]):
        report = brief(shop, "src/orders.py")
    assert [note["branch"] for note in report["notes"]] == ["open"]
    assert report["gaps"] == [f"These notes of earlier sessions cannot be read: [Errno 13] Permission denied: '{peers['shut'].resolve()}/.nicodeen/handover'"]


def test_without_an_accepted_branch_there_are_no_examples(shop):
    git_out(shop, "branch", "-m", "topic")
    fresh = shop.parent / f"{shop.name}-unborn"
    fresh.mkdir()
    git_out(fresh, "init", "-q", "-b", "main")
    for checkout in (shop, fresh):
        report = brief(checkout, "src/orders.py")
        assert report["base"] is None and not report["examples"] and "No accepted branch is known here" in str(report["gaps"])
    assert workflow(shop, "brief", "--file", "src/orders.py", "--base", "topic")["examples"]


def test_reservations_come_from_the_board_as_last_seen(shop, module, monkeypatch):
    observe = Mock(return_value=None)
    monkeypatch.setattr(module.team, "configured", lambda root: True)
    monkeypatch.setattr(module.team, "workspace", lambda root: nullcontext("board"))
    monkeypatch.setattr(module.team, "_observe", observe)
    monkeypatch.setattr(module.team, "roster", lambda observed: {"sessions": [{"name": "Ann", "paths": ["ui.py"]}, {"name": "Bo", "paths": ["src"]}]})
    report = module._brief(shop, ["src/orders.py"], None, module.MOST)
    observe.assert_called_once_with("board", offline=True)
    assert report["reserved"] == {"src/orders.py": ["Bo"]} and report["callers"][0]["reserved_by"] == ["Ann"]
    assert "Run team status" in report["gaps"][0]


def test_the_catalogue_lists_the_command_and_its_two_actions():
    assert "workflow" in {row["name"] for row in run_cmd("commands", "--phase", "utility")["commands"]}
    said = run_raw("workflow", "--help").stdout
    assert "{brief,checks}" in said, said


@pytest.mark.parametrize("argv,said", [(("--file", "../other.py"), "outside"), (("--file", "ui.py", "--base", "nowhere"), "nowhere names no commit here")])
def test_a_path_outside_and_an_unknown_base_are_refused(shop, argv, said):
    assert said in workflow(shop, "brief", *argv, status=1)["error"]
