"""Which function a name leads to: the one that the project's own imports, exports and types name, and never a neighbour that is only called the same."""

import json
import re
from pathlib import Path

import pytest

from adopt_support import forge
from test_undo import write

PACKAGE = {"package.json": '{"name": "shop", "type": "module", "dependencies": {"express": "4"}}'}
OPEN = "export async function remove(req, res) {\n  await db.users.delete(req.params.id);\n}\n"
# Beside the caller stands a function of the same name that does ask who is calling.
BESIDE = {"src/orders.ts": "import { requireUser } from './auth';\nexport async function remove(req, res) {\n  await requireUser(req);\n}\n"}
PY_OPEN = "def remove(request, id):\n    User.objects.get(pk=id).delete()\n"
PY_BESIDE = {"shop/orders.py": "@login_required\ndef remove(request, id):\n    pass\n", "shop/__init__.py": ""}
GO_OPEN = "type Handler struct{ db *DB }\n\nfunc New(db *DB) *Handler { return &Handler{db} }\n\nfunc (h *Handler) Remove(c *gin.Context) {\n\th.db.Delete(1)\n}\n"
GO_BESIDE = {"go.mod": "module shop\n", "orders.go": "package main\n\ntype Orders struct{ db *DB }\n\nfunc (o *Orders) Remove(c *gin.Context) {\n\trequireUser(c)\n}\n"}


def script(imported: str, use: str = "remove", **files: str) -> dict[str, str]:
    return {**PACKAGE, **BESIDE, "src/app.ts": f"{imported}\nconst app = express();\napp.delete('/admin/:id', {use});\n", **files}


def python(imported: str, use: str = "remove", **files: str) -> dict[str, str]:
    return {**PY_BESIDE, "shop/urls.py": f"{imported}\n\nurlpatterns = [path('admin/<int:id>/', {use})]\n", **files}


def go(body: str, use: str, **files: str) -> dict[str, str]:
    return {**GO_BESIDE, "main.go": f'package main\n\nimport "shop/admin"\n\n{body}\n\tr := gin.New()\n\tr.DELETE("/admin/:id", {use})\n}}\n', "admin/admin.go": f"package admin\n\n{GO_OPEN}", **files}


FOLLOWED = {
    "a file, with the ending it is built to": script("import { remove } from './admin/admin.js';", **{"src/admin/admin.ts": OPEN}),
    "a folder": script("import { remove } from './admin';", **{"src/admin/index.ts": OPEN}),
    "a folder's index, spelled out": script("import { remove } from './admin/index.js';", **{"src/admin/index.ts": OPEN}),
    "require": script("const { remove } = require('./admin/index');", **{"src/admin/index.js": "exports.remove = async (req, res) => {\n  await db.users.delete(1);\n};\n"}),
    "one export of what is required": script("const drop = require('./admin').remove;", "drop", **{"src/admin.js": "const wipe = (req, res) => db.wipe();\nmodule.exports = { remove: wipe };\n"}),
    "a file that hands on all of another": script("import { remove } from './admin';", **{"src/admin/index.ts": "export * from './remove.js';\n", "src/admin/remove.ts": OPEN}),
    "two that hand on each other": script("import { remove } from './admin';", **{"src/admin/index.ts": "export * from './all';\n", "src/admin/all.ts": "export * from './index';\nexport * from './remove';\n", "src/admin/remove.ts": OPEN}),
    "another name on the way": script("import { removeUser as drop } from './admin';", "drop", **{"src/admin/index.ts": "export { remove as removeUser } from './remove';\n", "src/admin/remove.ts": OPEN}),
    "a name of the export alone": script("import { drop } from './admin';", "drop", **{"src/admin.ts": f"{OPEN.removeprefix('export ')}\nexport {{ remove as drop }};\n"}),
    "a path of tsconfig.json": script("import { remove } from '@app/admin/admin';", **{"tsconfig.json": '{\n  // where the code lies\n  "compilerOptions": { "baseUrl": ".", "paths": { "@app/*": ["src/*"], } },\n}\n', "src/admin/admin.ts": OPEN}),
    "one that tsconfig.json takes from another": script("import { remove } from '@app/admin';", **{"tsconfig.json": '{"extends": "./base"}', "base.json": "{}", "tsconfig.base.json": '{"compilerOptions": {"paths": {"@app/*": ["src/*"]}}}', "src/admin.ts": OPEN}),
    "an import of package.json": script("import { remove } from '#admin';", **{"package.json": '{"imports": {"#admin": {"default": "./src/admin/admin.js"}}, "dependencies": {"express": "4"}}', "src/admin/admin.ts": OPEN}),
    "the folder from which paths begin": script("import { remove } from 'admin/admin';", **{"tsconfig.json": '{"compilerOptions": {"baseUrl": "src"}}', "src/admin/admin.ts": OPEN}),
    "a package of the workspace": script("import { remove } from '@shop/admin';", **{"libs/admin/package.json": '{"name": "@shop/admin", "main": "dist/index.js"}', "libs/admin/src/index.ts": "export * from './remove';\n", "libs/admin/src/remove.ts": OPEN}),
    "a part of such a package": script("import { remove } from '@shop/admin/users';", **{"libs/admin/package.json": '{"name": "@shop/admin", "exports": {"./users": {"import": "./dist/users.js"}}}', "libs/admin/src/users.ts": OPEN}),
    "what a function hands back": script("import { makeAdmin } from './admin';\nconst { remove } = makeAdmin(db);", **{"src/admin.ts": "export const makeAdmin = (db) => ({\n  async remove(req, res) {\n    await db.users.delete(1);\n  },\n});\n"}),
    "a method of an object": script("import admin from './admin';\nconst users = new admin.Users(db);", "users.remove", **{"src/admin.ts": "class Users {\n  remove(req, res) {\n    db.users.delete(1);\n  }\n}\nexport default { Users };\n"}),
    "a method of the class above": script("import { Users } from './admin';\nconst users = new Users(db);", "users.remove", **{"src/admin.ts": "class All {\n  remove = async (req, res) => {\n    db.users.delete(1);\n  };\n}\nexport class Users extends All {}\n"}),
    "a module of Python": python("from shop.admin.views import remove", **{"shop/admin/views.py": PY_OPEN}),
    "a package of Python that hands it on": python("from shop.admin import remove", **{"shop/admin/__init__.py": "from .views import remove\n", "shop/admin/views.py": PY_OPEN}),
    "a package under its own name": python("from . import admin", "admin.remove", **{"shop/admin/__init__.py": "from .views import *\n", "shop/admin/views.py": PY_OPEN}),
    "a module by its whole path": python("import shop.admin.views", "shop.admin.views.remove", **{"shop/admin/views.py": PY_OPEN}),
    "two modules in one import": python("import os, shop.admin.views as users", "users.remove", **{"shop/admin/views.py": PY_OPEN}),
    "a folder for the code": {f"src/{name}": text for name, text in python("from shop.admin.views import remove", **{"shop/admin/views.py": PY_OPEN}).items()},
    "a field of another package's type": go("type Server struct {\n\tadmin  *admin.Handler\n\torders *Orders\n}\n\nfunc (s *Server) routes() {", "s.admin.Remove"),
    "a field that another file declares": go("func (s *Server) routes() {", "s.admin.Remove", **{"server.go": 'package main\n\nimport "shop/admin"\n\ntype Server struct {\n\tadmin  *admin.Handler\n\torders *Orders\n}\n'}),
    "what New hands back": go("func main() {\n\th := admin.New(db)", "h.Remove"),
    "New and its method in one": go("func main() {", "admin.New(db).Remove"),
    "a parameter": go("func routes(h *admin.Handler) {", "h.Remove"),
    "a value of the type": go("func main() {\n\th := &admin.Handler{db}", "h.Remove"),
    "a type within a type": go("type Admin struct {\n\t*admin.Handler\n}\n\nfunc main() {\n\th := Admin{}", "h.Remove")}


@pytest.mark.parametrize("case", FOLLOWED)
def test_a_name_leads_where_the_project_says(tmp_path, case):
    write(tmp_path, FOLLOWED[case])
    [door] = forge.security_scan.scan(tmp_path)[0]["doors"]
    assert (door["check"], door.get("not_found")) == (None, None)


@pytest.mark.parametrize("files,name", [
    (script("import { remove } from 'some-package';"), "remove"), (script("import { remove } from './gone';"), "remove"), (script(""), "remove"),
    (script("import * as admin from 'some-package/admin';", "admin.remove"), "admin.remove"), (script("const { remove } = makeAdmin(db);"), "remove"),
    (python("from some_package.views import remove"), "remove"), (python(""), "remove"), (python("import orders", "orders.remove", **{"requirements.txt": "orders==2.0\n"}), "orders.remove"),
    (go("func main() {\n\th := other.New(db)", "h.Remove"), "h.Remove"), (go("func main() {", "other.Remove"), "other.Remove"), (go("func main() {", "Remove"), "Remove")])
def test_a_name_that_the_project_does_not_explain_leads_nowhere(tmp_path, files, name):
    """The function beside it asks who is calling, which says nothing about the one that is meant."""
    write(tmp_path, files)
    [door] = forge.security_scan.scan(tmp_path)[0]["doors"]
    assert (door["check"], door["not_found"]) == (None, name)


ASKS = "if (!req.user) return res.status(401).end();"
GIN = "package main\n\nimport \"github.com/gin-gonic/gin\"\n\n"
GO_ASKS = "(c *gin.Context) {\n\tif c.GetHeader(\"Authorization\") == \"\" {\n\t\tc.AbortWithStatus(401)\n\t}\n}\n"


def js(**files: str) -> dict[str, str]:
    """An Express application whose files are named without their ending: `orders` is src/orders.ts."""
    return PACKAGE | {f"src/{name.replace('__', '/')}.ts": text for name, text in files.items()}


# Two functions of one name, only one of which asks who is calling. What each address says: whether its function asks, or the name whose function nothing in the project shows.
TWO_OF_A_NAME = {
    "a parameter of each function": (
        js(routes="import { Admin } from './admin';\nimport type { Orders } from './orders';\nexport function adminRoutes(app, c: Admin) {\n  app.get('/admin', c.list);\n}\nexport const orderRoutes = (app, c: Orders) => {\n  app.get('/orders', c.list);\n};\n",
           admin=f"export class Admin {{\n  list = (req, res) => {{ {ASKS} }};\n}}\n", orders="export class Orders {\n  list = (req, res) => { res.json([]); };\n}\n"),
        {"/admin": True, "/orders": False}),
    "a field that each class is given": (
        js(routes="import { Admin } from './admin';\nimport { Orders } from './orders';\nexport class AdminRoutes {\n  constructor(private readonly c: Admin) {\n    router.get('/admin', this.c.list);\n  }\n}\n"
                  "export class OrderRoutes {\n  constructor(private readonly c: Orders) {\n    router.get('/orders', this.c.list);\n  }\n}\n",
           admin=f"export class Admin {{\n  list = (req, res) => {{ {ASKS} }};\n}}\n", orders="export class Orders {\n  list = (req, res) => { res.json([]); };\n}\n"),
        {"/admin": True, "/orders": False}),
    "a parameter of each function in Python": (
        {"shop/__init__.py": "", "shop/users.py": "class Users:\n    async def list(self, request):\n        if not request.state.user:\n            raise HTTPException(status_code=401)\n", "shop/orders.py": "class Orders:\n    async def list(self):\n        return []\n",
         "shop/routes.py": "from fastapi import FastAPI\nfrom shop.users import Users\nfrom shop.orders import Orders\n\ndef user_routes(app: FastAPI, c: Users = Users()):\n    app.add_api_route('/users', c.list, methods=['GET'])\n\n"
                           "def order_routes(app: FastAPI, c: Orders = Orders()):\n    app.add_api_route('/orders', c.list, methods=['GET'])\n"},
        {"/users": True, "/orders": False}),
    "a variable of each function": (
        js(routes="const { Users } = require('./users');\nexports.userRoutes = (app) => {\n  const handler = new Users();\n  app.get('/users', handler.list);\n};\nexports.orderRoutes = (app) => {\n  const handler = container.resolve('orders');\n  app.get('/orders', handler.list);\n};\n",
           users=f"class Users {{\n  list(req, res) {{ {ASKS} }}\n}}\nmodule.exports = {{ Users }};\n"),
        {"/users": True, "/orders": "handler.list"}),
    "what each function requires": (
        js(routes="exports.users = (app) => {\n  const { list } = require('./users');\n  app.get('/users', list);\n};\nexports.orders = (app) => {\n  const { list } = require('./orders');\n  app.get('/orders', list);\n};\n",
           users="exports.list = (req, res) => res.json([]);\n", orders=f"exports.list = (req, res) => {{ {ASKS} }};\n"),
        {"/users": False, "/orders": True}),
    "a function that a module keeps for itself": (
        js(app="import { getUser } from './users';\napp.get('/users/:id', getUser);\n", users__index="export * from './session';\nexport * from './people';\n",
           users__session=f"const getUser = (req, res) => {{ {ASKS} }};\nexport const signOut = (req, res) => getUser(req, res);\n", users__people="export const getUser = (req, res) => res.json(db.one(req.params.id));\n"),
        {"/users/:id": False}),
    "a function that its module hands out bare and, in an object, behind a check": (
        js(app="import { remove } from './orders';\napp.delete('/orders/:id', remove);\n",
           orders=f"const requireUser = (next) => (req, res) => {{ {ASKS} next(req, res); }};\nexport async function remove(req, res) {{\n  await db.orders.delete(1);\n}}\nexport default {{ remove: requireUser(remove) }};\n"),
        {"/orders/:id": False}),
    "an import that is only a comment": (
        js(app="import { list } from './open';\n// import { list } from './closed';\napp.get('/orders', list);\n", open="export function list(req, res) { res.json([]); }\n", closed=f"export function list(req, res) {{ {ASKS} }}\n"),
        {"/orders": False}),
    "a method that a class takes from the one above it": (
        js(orders=f"import {{ Base }} from './base';\nconst admin = {{\n  list(req, res) {{ {ASKS} }},\n}};\nexport class Orders extends Base {{\n  constructor() {{\n    super();\n    router.get('/orders', this.list);\n    router.get('/admin', admin.list);\n  }}\n}}\n",
           base="export class Base {\n  list = (req, res) => { res.json([]); };\n}\n"),
        {"/orders": False, "/admin": True}),
    "a value that only holds under a condition": (
        js(app="import { closed, open } from './orders';\nlet list = closed;\nif (process.env.DEMO) list = open;\napp.get('/orders', list);\n", orders=f"export const open = (req, res) => res.json([]);\nexport const closed = (req, res) => {{ {ASKS} }};\n"),
        {"/orders": "list"}),
    "two values that Go gives at once": (
        {"go.mod": "module shop\n", "main.go": f'{GIN}func main() {{\n\tr := gin.New()\n\tusers, orders := NewUsers(), NewOrders()\n\tr.GET("/users", users.List)\n\tr.GET("/orders", orders.List)\n}}\n\ntype Users struct{{}}\ntype Orders struct{{}}\n\n'
                   f"func NewUsers() *Users {{ return &Users{{}} }}\nfunc NewOrders() *Orders {{ return &Orders{{}} }}\n\nfunc (h *Users) List{GO_ASKS}\nfunc (h *Orders) List(c *gin.Context) {{ c.JSON(200, nil) }}\n"},
        {"/users": True, "/orders": False}),
    "a variable of Go that another package makes": (
        {"go.mod": "module shop\n", "main.go": 'package main\n\nimport (\n\t"github.com/gin-gonic/gin"\n\t"shop/users"\n\t"example.com/other/orders"\n)\n\nfunc main() {\n\tr := gin.New()\n\t{\n\t\th := users.New()\n\t\tr.GET("/users", h.List)\n\t}\n\t{\n\t\th := orders.New()\n\t\tr.GET("/orders", h.List)\n\t}\n}\n',
         "users/users.go": f'package users\n\nimport "github.com/gin-gonic/gin"\n\ntype API struct{{}}\n\nfunc New() *API {{ return &API{{}} }}\n\nfunc (h *API) List{GO_ASKS}'},
        {"/users": True, "/orders": "h.List"}),
    "a parameter of Go beside a function": (
        {"go.mod": "module shop\n", "main.go": f'{GIN}func main() {{\n\tr := gin.New()\n\tadd(r, open)\n\tr.GET("/admin", list)\n}}\n\nfunc add(r *gin.Engine, list gin.HandlerFunc) {{\n\tr.GET("/orders", list)\n}}\n\nfunc open(c *gin.Context) {{ c.JSON(200, nil) }}\n\nfunc list{GO_ASKS}'},
        {"/admin": True, "/orders": "list"}),
    "a method of Rust beside a function": (
        {"Cargo.toml": '[package]\nname = "shop"\n[dependencies]\naxum = "0.8"\n', "src/handlers.rs": "pub async fn list() -> &'static str { \"orders\" }\n",
         "src/main.rs": "mod handlers;\nuse axum::{routing::get, Router};\nuse crate::handlers::*;\n\nstruct Admin;\n\nimpl Admin {\n    async fn list(user: Option<User>) -> StatusCode {\n        if user.is_none() { return StatusCode::UNAUTHORIZED; }\n        StatusCode::OK\n    }\n}\n\n"
                        "async fn main() {\n    let app = Router::new().route(\"/orders\", get(list)).route(\"/admin\", get(Admin::list));\n}\n"},
        {"/orders": False, "/admin": True}),
}


@pytest.mark.parametrize("case", TWO_OF_A_NAME)
def test_a_name_means_what_it_stands_for_where_it_is_used(tmp_path, case):
    files, expected = TWO_OF_A_NAME[case]
    write(tmp_path, files)
    assert {door["path"]: door.get("not_found") or bool(door["check"]) for door in forge.security_scan.scan(tmp_path)[0]["doors"]} == expected


# Handlers that each case below leads to: `open` answers anyone, `closed` asks who is calling.
HANDLERS = {"src/handlers.ts": f"export const open = (req, res) => res.json([]);\nexport const closed = (req, res) => {{ {ASKS} }};\nexport const requireUser = (req, res, next) => {{ {ASKS} next(); }};\n"}
CLASSES = {"src/classes.ts": f"export class Orders {{\n  list = (req, res) => {{ res.json([]); }};\n}}\nexport class Admin {{\n  list = (req, res) => {{ {ASKS} }};\n}}\nexport const orders = new Orders();\n"}
PY_HANDLERS = {"shop/__init__.py": "", "shop/handlers.py": "def open(request):\n    return []\n\n\ndef closed(request):\n    if not request.state.user:\n        raise HTTPException(status_code=401)\n"}
GO_HANDLERS = f"func open(c *gin.Context) {{ c.JSON(200, nil) }}\n\nfunc closed{GO_ASKS}"


def ts(app: str, **files: str) -> dict[str, str]:
    return HANDLERS | CLASSES | js(app=f"import {{ closed, open, requireUser }} from './handlers';\n{app}", **files)


# The same, where a name gets a second meaning in one of the ways a language has. No address may say that it asks because of what the name means elsewhere.
SECOND_MEANING = {
    "a parameter, whatever stands behind it in the header": (
        ts("import { orders, Admin } from './classes';\nexport function build(orders: Admin): string\nexport function build(orders: Admin, x?: string): string {\n  return x!;\n}\nexport declare function made(orders: Admin): void;\n"
           "export function given(orders: Admin): (req: Request, res: Response) => void {\n  return (req, res) => orders.list(req, res);\n}\nexport function named(orders: Admin): Promise<(string | null)[]> {\n  return orders.names();\n}\napp.get('/orders', orders.list);\n"
           "export function add(app: Express, closed: RequestHandler): { ok: boolean } {\n  app.get('/given', closed);\n  return { ok: true };\n}\n"),
        {"/orders": False, "/given": "closed"}),
    "a parameter or a receiver of Go": (
        {"go.mod": "module shop\n", "main.go": f"{GIN}type Orders struct{{}}\ntype Admin struct{{}}\n\nvar orders = &Orders{{}}\n\nfunc build(orders *Admin) error {{ return nil }}\nfunc both(orders *Admin) (string, error) {{ return \"\", nil }}\nfunc typed[T any](orders *Admin, x T) T {{ return x }}\n\n"
                   f"type Builds func(orders *Admin) error\n\nvar kept = func(orders *Admin) error {{ return nil }}\n\nfunc (orders *Admin) Name() string {{ return \"\" }}\n\nfunc main() {{\n\tr := gin.New()\n\tr.GET(\"/orders\", orders.List)\n}}\n\nfunc (o *Orders) List(c *gin.Context) {{ c.JSON(200, nil) }}\n\nfunc (o *Admin) List{GO_ASKS}"},
        {"/orders": False}),
    "a parameter of Go with the name of a package": (
        {"go.mod": "module shop\n", "main.go": 'package main\n\nimport (\n\t"github.com/gin-gonic/gin"\n\t"shop/admin"\n\t"shop/orders"\n)\n\nfunc NewAdmin(orders *admin.Orders) *gin.Engine {\n\tr := gin.New()\n\tr.GET("/admin", orders.List)\n\treturn r\n}\n\nfunc Register(r *gin.Engine) {\n\tr.GET("/orders", orders.List)\n}\n',
         "admin/admin.go": f'package admin\n\nimport "github.com/gin-gonic/gin"\n\ntype Orders struct{{}}\n\nfunc (o *Orders) List{GO_ASKS}', "orders/orders.go": 'package orders\n\nimport "github.com/gin-gonic/gin"\n\nfunc List(c *gin.Context) { c.JSON(200, nil) }\n'},
        {"/admin": True, "/orders": False}),
    "a value that takes the place of a missing one": (
        ts("export function add(app, list, guard) {\n  if (!list) list = closed;\n  if (!guard) guard = requireUser;\n  app.get('/given', list);\n  app.get('/guarded', guard, open);\n}\nlet first = open;\nif (process.env.LOCKED) first = closed;\napp.get('/first', first);\n"
           "let second = open;\nexport function later(app) {\n  if (process.env.LOCKED) second = closed;\n  app.get('/later', second);\n}\nvar third = open;\nif (process.env.LOCKED) {\n  var third = closed;\n}\napp.get('/third', third);\nlet fourth = open;\nfourth ||= closed;\napp.get('/fourth', fourth);\n"),
        {"/given": "list", "/guarded": False, "/first": "first", "/later": "second", "/third": "third", "/fourth": "fourth"}),
    "a value that takes the place of a missing one in Python": (
        PY_HANDLERS | {"shop/main.py": "from fastapi import FastAPI\nfrom shop.handlers import closed, open\napp = FastAPI()\n\ndef add(app, view=None):\n    if view is None:\n        view = closed\n    app.add_api_route('/given', view)\n\nindex = open\nif LOCKED: index = closed\napp.add_api_route('/index', index)\n\n"
                                       "def lock():\n    global listed\n    listed = closed\n\nlisted = open\napp.add_api_route('/listed', listed)\n\ntry:\n    from shop.extra import shown\nexcept ImportError:\n    from shop.handlers import closed as shown\napp.add_api_route('/shown', shown)\n"},
        {"/given": "view", "/index": "index", "/listed": "listed", "/shown": "shown"}),
    "a handler of Go whose address another function is given": (
        {"go.mod": "module shop\n", "main.go": "package main\nimport (\n\t\"github.com/gin-gonic/gin\"\n\t\"shop/api\"\n)\nfunc main() {\n\tr := gin.New()\n\torders := api.Orders{DB: db}\n\tstream := api.NewStream(&orders)\n\tr.GET(\"/orders\", orders.List)\n\tr.GET(\"/stream\", stream.Run)\n"
                                                "\tlist := closed\n\tpick(&list)\n\tr.GET(\"/list\", list)\n\tr.Run()\n}\nfunc closed" + GO_ASKS,
         "api/api.go": f"package api\nimport \"github.com/gin-gonic/gin\"\ntype Orders struct {{ DB string }}\ntype Stream struct {{ orders *Orders }}\nfunc NewStream(orders *Orders) *Stream {{ return &Stream{{orders}} }}\nfunc (o *Orders) List{GO_ASKS}func (s *Stream) Run(c *gin.Context) {{ c.JSON(200, nil) }}\n"},
        {"/orders": True, "/stream": False, "/list": "list"}),
    "a value that Go sets again": (
        {"go.mod": "module shop\n", "main.go": f"{GIN}func main() {{\n\tr := gin.New()\n\tlist := closed\n\tif demo {{\n\t\tlist = open\n\t}}\n\tr.GET(\"/orders\", list)\n\tshow := closed\n\tset(&show)\n\tr.GET(\"/shown\", show)\n}}\n\n{GO_HANDLERS}"},
        {"/orders": "list", "/shown": "show"}),
    "the default of a pattern": (
        ts("export function add(app, options) {\n  const { list = closed } = options;\n  const { guard = requireUser } = options;\n  app.get('/given', list);\n  app.get('/guarded', guard, open);\n}\nexport function more(app, { open = closed } = {}) {\n  app.get('/more', open);\n}\napp.get('/orders', open);\n"),
        {"/given": "list", "/guarded": False, "/more": "open", "/orders": False}),
    "several values in one statement": (
        PACKAGE | {"app.js": "const express = require('express'), list = require('./list'), requireUser = require('./auth');\nconst app = express();\napp.get('/orders', list);\napp.get('/mine', requireUser, list);\n"
                             f"const show = (req, res) => res.json([]), remove = (req, res) => {{ {ASKS} }};\napp.get('/shown', show);\napp.delete('/removed', remove);\n",
                   "list.js": "module.exports = (req, res) => res.json([]);\n", "auth.js": f"module.exports = (req, res, next) => {{ {ASKS} next(); }};\n"},
        {"/orders": False, "/mine": True, "/shown": False, "/removed": True}),
    "several functions on one line": (
        PACKAGE | {"app.js": f"const express = require('express');\nconst {{ show, gone }} = require('./handlers');\nconst app = express();\nconst first = (req, res) => {{ {ASKS} }}, second = (req, res) => res.json([]);\nfunction third(req, res) {{ {ASKS} }} function fourth(req, res) {{ res.json([]); }}\n"
                             f"class Orders {{ remove(req, res) {{ {ASKS} }} list(req, res) {{ res.json([]); }} }}\nconst orders = new Orders();\n" + "".join(f"app.get('/{path}', {name});\n" for path, name in (("show", "show"), ("gone", "gone"), ("first", "first"), ("second", "second"), ("third", "third"), ("fourth", "fourth"), ("list", "orders.list"), ("remove", "orders.remove"))),
                   "handlers.js": f"module.exports = {{ gone: (req, res) => {{ {ASKS} }}, show: (req, res) => res.json([]) }};\n"},
        {"/show": False, "/gone": True, "/first": True, "/second": False, "/third": True, "/fourth": False, "/list": False, "/remove": True}),
    "a member that hides the one of the class above": (
        ts("import { Admin } from './classes';\nexport abstract class Base {\n  protected controller = new Admin();\n  list = closed;\n}\nexport class Given extends Base {\n  constructor(app: Express, protected controller: Api) {\n    super();\n    app.get('/given', this.controller.list);\n  }\n}\n"
           "export class Set extends Base {\n  constructor(app: Express) {\n    super();\n    this.controller = container.resolve('orders');\n    app.get('/set', this.controller.list);\n  }\n}\n"
           "export class Own extends Base {\n  constructor(app: Express) {\n    super();\n    app.get('/own', this.list);\n  }\n  async list(req: Request<{ id: string }>, res: Response) {\n    res.json([]);\n  }\n}\n"),
        {"/given": "this.controller.list", "/set": "this.controller.list", "/own": False}),
    "a loop or a function with a word such as record in its header": (
        ts("const handler = closed;\nfor (const record of all) {\n  const handler = open;\n  app.get('/loop', handler);\n}\nexport function add(app, namespace) {\n  const handler = open;\n  app.get('/added', handler);\n}\napp.get('/kept', handler);\n"),
        {"/loop": "handler", "/added": "handler", "/kept": True}),
    "a function of Go with such a word in its header": (
        {"go.mod": "module shop\n", "main.go": f"{GIN}type Orders struct{{}}\ntype Admin struct{{}}\n\nvar h = &Admin{{}}\n\nfunc Register(r *gin.Engine, namespace string) {{\n\th := &Orders{{}}\n\tr.GET(\"/orders\", h.List)\n}}\n\nfunc (o *Orders) List(c *gin.Context) {{ c.JSON(200, nil) }}\n\nfunc (o *Admin) List{GO_ASKS}"},
        {"/orders": False}),
    "an array of handlers": (
        ts("import { create } from './create';\nconst guards = [requireUser];\napp.post('/orders', create);\napp.get('/mine', ...guards, open);\n",
           create=f"export const create = [\n  (req, res, next) => {{ {ASKS} next(); }},\n  body('title').trim().isLength({{ min: 1 }}),\n  asyncHandler(async (req, res) => {{ res.redirect('/'); }}),\n];\n"),
        {"/orders": True, "/mine": True}),
    "entries of an object, each with code of its own": (
        ts("import { orders } from './orders';\napp.get('/list', orders.list);\napp.get('/short', orders.short);\napp.get('/bare', orders.bare);\napp.get('/remove', orders.remove);\n",
           orders=f"import {{ open }} from './handlers';\nexport const orders = {{\n  list: asyncHandler(async (req, res) => {{ res.json([]); }}),\n  short: (req, res) => res.json([]),\n  bare: wrap(open),\n  remove: asyncHandler(async (req, res) => {{ {ASKS} }}),\n}};\n"),
        {"/list": False, "/short": False, "/bare": False, "/remove": True}),
    "a whole module beside its default export": (
        ts("import * as orders from './orders';\napp.delete('/orders', orders.remove);\nconst late = await import('./orders');\napp.delete('/late', late.remove);\n",
           orders="import { requireUser } from './handlers';\nexport async function remove(req, res) {\n  res.end();\n}\nexport default { remove: requireUser(remove) };\n"),
        {"/orders": False, "/late": False}),
    "one member, in whatever way it is named": (
        ts("import { Orders, orders } from './orders';\napp.get('/bound', orders.list.bind(orders));\napp.get('/index', orders['list']);\napp.get('/cast', (orders as any).list);\napp.get('/maybe', orders?.list);\napp.get('/static', Orders.all.bind(Orders));\napp.get('/new', new Orders().index);\n",
           orders=f"export const orders = {{\n  list: (req, res) => res.json([]),\n  remove: (req, res) => {{ {ASKS} }},\n}};\nexport class Orders {{\n  static all(req, res) {{ res.json([]); }}\n  index = (req, res) => {{ res.json([]); }};\n  remove(req, res) {{ {ASKS} }}\n}}\n"),
        {"/bound": False, "/index": "orders['…']", "/cast": "(orders as any).list", "/maybe": False, "/static": False, "/new": "Orders().index"}),
    "an object that gets its member twice": (
        ts("const handlers = { list: requireUser(open) };\nif (process.env.DEMO) handlers.list = open;\napp.get('/changed', handlers.list);\nconst spread = { list: closed, ...given };\napp.get('/spread', spread.list);\nfunction make(demo) {\n  if (demo) return { list: open };\n  return { list: closed };\n}\n"
           "const made = make(process.env.DEMO);\napp.get('/made', made.list);\nconst controllers = { list: closed, orders: { list: open } };\nconst { orders: { list } } = controllers;\napp.get('/deep', list);\n"),
        {"/changed": "handlers.list", "/spread": "spread.list", "/made": "made.list", "/deep": "list"}),
    "what each function and module of Rust uses": (
        {"Cargo.toml": '[package]\nname = "shop"\n[dependencies]\naxum = "0.8"\n', "src/orders.rs": "pub async fn list() -> &'static str { \"orders\" }\n",
         "src/users.rs": "pub async fn list(user: Option<User>) -> StatusCode {\n    if user.is_none() { return StatusCode::UNAUTHORIZED; }\n    StatusCode::OK\n}\n",
         "src/main.rs": "mod orders;\nmod users;\nuse axum::{routing::get, Router};\n\nfn orders_router() -> Router {\n    use crate::orders::list;\n    Router::new().route(\"/orders\", get(list))\n}\n\nfn users_router() -> Router {\n    use crate::users::list;\n    Router::new().route(\"/users\", get(list))\n}\n"},
        {"/orders": False, "/users": True}),
    "a router of Hono that another one may be": (
        {"package.json": '{"type": "module", "dependencies": {"hono": "4"}}', "auth.js": "export const requireUser = async (c, next) => { if (!c.req.header('authorization')) return c.json({}, 401); await next(); };\n",
         "app.js": "import { Hono } from 'hono';\nimport { requireUser } from './auth.js';\nimport * as open from './open.js';\nconst app = new Hono();\nconst admin = new Hono().use(requireUser);\nadmin.get('/stats', (c) => c.json([]));\nfunction addOpen(admin) { admin.get('/open', (c) => c.json([])); }\naddOpen(app);\napp.route('/admin', admin);\n"
                   "{\n  const router = new Hono().use(requireUser);\n  router.get('/bills', (c) => c.json([]));\n  app.route('/pay', router);\n}\n{\n  const { router } = open;\n  router.get('/list', (c) => c.json([]));\n  app.route('/shop', router);\n}\n"
                   "let changed = new Hono().use(requireUser);\nif (process.env.OPEN) changed = new Hono();\nchanged.get('/late', (c) => c.json([]));\napp.route('/changed', changed);\nlet locked = new Hono();\nif (process.env.LOCKED) locked = new Hono().use(requireUser);\nlocked.get('/late', (c) => c.json([]));\napp.route('/locked', locked);\nexport default app;\n",
         "open.js": "import { Hono } from 'hono';\nexport const router = new Hono();\n"},
        {"/admin/stats": True, "/open": False, "/pay/bills": True, "/shop/list": False, "/changed/late": False, "/locked/late": False}),
    "a router that two classes keep": (
        {"package.json": '{"type": "module", "dependencies": {"hono": "4"}}', "auth.js": "export const requireUser = async (c, next) => { if (!c.req.header('authorization')) return c.json({}, 401); await next(); };\n",
         "app.js": "import { Hono } from 'hono';\nimport { requireUser } from './auth.js';\nconst app = new Hono();\nclass Admin {\n  router = new Hono().use(requireUser);\n}\nclass Open {\n  constructor(router) { this.router = router; this.router.get('/open', (c) => c.json([])); }\n}\napp.route('/admin', new Admin().router);\nnew Open(app);\nexport default app;\n"},
        {"/open": False}),
    "a router of FastAPI that another one may be": (
        {"app/__init__.py": "", "app/main.py": "from fastapi import APIRouter, Depends, FastAPI, HTTPException\ndef require_user(token: str):\n    if not token:\n        raise HTTPException(status_code=401)\napp = FastAPI()\nadmin = APIRouter(prefix='/admin', dependencies=[Depends(require_user)])\n@admin.get('/stats')\ndef stats(): ...\n"
                                                "def add_open(admin):\n    @admin.get('/open')\n    def opened(): ...\nadd_open(app)\napp.include_router(admin)\nchanged = APIRouter(prefix='/changed', dependencies=[Depends(require_user)])\nif OPEN:\n    changed = APIRouter(prefix='/changed')\n@changed.get('/late')\ndef late(): ...\napp.include_router(changed)\n"
                                                "locked = APIRouter(prefix='/locked')\nif LOCKED:\n    locked = APIRouter(prefix='/locked', dependencies=[Depends(require_user)])\n@locked.get('/late')\ndef later(): ...\napp.include_router(locked)\n"},
        {"/admin/stats": True, "/open": False, "/changed/late": False, "/locked/late": False}),
    "a group of gin that a setting locks": (
        {"go.mod": "module shop\n", "main.go": f"package main\nimport \"github.com/gin-gonic/gin\"\nfunc requireUser{GO_ASKS}func main() {{\n\tr := gin.New()\n\tadmin := r.Group(\"/admin\")\n\tif locked {{\n\t\tadmin = r.Group(\"/admin\", requireUser)\n\t}}\n\tadmin.GET(\"/stats\", func(c *gin.Context) {{ c.JSON(200, nil) }})\n\tr.Run()\n}}\n"},
        {"/admin/stats": False}),
    "two modules of Python that hand out one name": (
        {"shop/__init__.py": "", "shop/admin.py": "def index(request):\n    if not request.state.user:\n        raise HTTPException(status_code=401)\n", "shop/orders.py": "def index(request):\n    return []\n",
         "shop/main.py": "from fastapi import FastAPI\nfrom .admin import *\nfrom .orders import *\napp = FastAPI()\napp.add_api_route('/orders', index)\n"},
        {"/orders": "index"}),
}


@pytest.mark.parametrize("case", SECOND_MEANING)
def test_a_name_with_a_second_meaning_leads_to_the_right_one_or_to_none(tmp_path, case):
    files, expected = SECOND_MEANING[case]
    write(tmp_path, files)
    assert {door["path"]: door.get("not_found") or bool(door["check"]) for door in forge.security_scan.scan(tmp_path)[0]["doors"]} == expected


# What the small projects of the fixture share: handlers that answer anyone and others that ask who is calling, and what a language's projects begin with.
SHORT = {
    "@@js": 'const express = require("express");\nconst app = express();\nfunction open(req, res) { res.json([]); }\nfunction closed(req, res) { if (!req.user) return res.status(401).end(); res.json([]); }',
    "@@mjs": 'import express from "express";\nconst app = express();\nfunction open(req, res) { res.json([]); }\nfunction closed(req, res) { if (!req.user) return res.status(401).end(); res.json([]); }',
    "@@end": "app.listen(3000);",
    "@@py": "from fastapi import FastAPI, HTTPException, Request\napp = FastAPI()\ndef opened(request: Request):\n    return []\ndef closed(request: Request):\n    if not request.state.user:\n        raise HTTPException(status_code=401)\n    return []",
    "@@goh": f"{GO_HANDLERS}",
    "@@rsh": "async fn open() -> &'static str { \"[]\" }\nasync fn closed(headers: HeaderMap) -> Result<&'static str, StatusCode> {\n    if headers.get(\"authorization\").is_none() { return Err(StatusCode::UNAUTHORIZED); }\n    Ok(\"[]\")\n}"}
BEGUN = {"py": {"requirements.txt": "fastapi\ndjango\n"}, "go": {"go.mod": "module shop\n"}, "rs": {"Cargo.toml": '[package]\nname = "shop"\n[dependencies]\naxum = "0.8"\n'}}
ANSWERS = (Path(__file__).parent / "fixtures" / "route_answers.txt").read_text(encoding="utf-8")
ANSWERED = dict(one.split("\n", 1) for one in ANSWERS.removeprefix("=== ").split("\n=== "))


@pytest.mark.parametrize("case", ANSWERED)
def test_what_a_route_asks_and_where_it_answers(tmp_path, case):
    """Each case says of every route whether it `asks` who is calling, is `open` or leads to a function that is `not found`; behind `at` stands the address
    that the survey gives, with `...` where its beginning was not read."""
    said, *parts = re.split(r"^--- ", ANSWERED[case], flags=re.MULTILINE)
    files = {name: "\n".join(SHORT.get(line, line) for line in text.split("\n")) for name, text in (part.split("\n", 1) for part in parts)}
    used = {name: "1" for name in ("express", "fastify", "hono", "koa", "@koa/router", "@nestjs/core", "elysia") if f'"{name}"' in "".join(files.values())}
    write(tmp_path, {"package.json": json.dumps({"dependencies": used})} | {key: text for name in files for key, text in BEGUN.get(name.rpartition(".")[2], {}).items()} | files)
    found = [f"{door['method']} {door['path']} " + (f"not found: {door['not_found']}" if door.get("not_found") else "asks" if door["check"] else "open") for door in forge.security_scan.scan(tmp_path)[0]["doors"]]
    if "\nat " in said:
        found += [f"at {way.name}" + " ..." * way.unsure for way in forge.adopt_ways.find(tmp_path)[1] if way.kind == "route"]
    assert sorted(found) == sorted(said.split("\n")[:-1])


TS, TSX, JS, PY, GO, RS = ".ts", ".tsx", ".js", ".py", ".go", ".rs"
# How the `x` behind @@ gets what it means there, and in which line: "" where nothing in the file gives it that, "?" where the file does not prove it.
MEANINGS = [
    (TS, "imported 1", "import { x } from './a';\nuse(@@x);"),
    (TS, "imported 1", "import x, { y } from './a';\nuse(@@x);"),
    (TS, "imported 3", "import {\n  y,\n  x,\n} from './a';\nfunction f() { use(@@x); }"),
    (TS, "", "import { x as y } from './a';\nuse(@@x);"),
    (TS, "imported 1", "import { y as x } from './a';\nuse(@@x);"),
    (TS, "imported 1", "import * as x from './a';\nuse(@@x.y);"),
    (JS, "taken 1", "const { x } = require('./a');\nuse(@@x);"),
    (JS, "", "const { x: y } = require('./a');\nuse(@@x);"),
    (JS, "taken 1", "const { y: x } = require('./a');\nuse(@@x);"),
    (JS, "assigned 1", "const x = require('./a').x;\nuse(@@x);"),
    (JS, "assigned 1", "const a = require('a'), x = require('./x'),\n  c = require('./c');\nuse(@@x);"),
    (JS, "assigned 2", "const a = require('a'),\n  x = require('./x');\nuse(@@x);"),
    (JS, "assigned 2", "var a = 1\n  , x = open\n  , b = 2\nuse(@@x)"),
    (JS, "taken 2", "function a() {\n  const { x } = require('./a');\n  use(@@x);\n}\nfunction b() {\n  const { x } = require('./b');\n}\n"),
    (TS, "", "export { x } from './a';\nuse(@@x);"),
    (TS, "declared 1", "function x() {}\nuse(@@x);"),
    (TS, "declared 2", "use(@@x);\nexport default async function x() {}"),
    (TS, "declared 1", "export abstract class x {}\nuse(@@x)"),
    (TS, "", "class A {\n  x() {}\n  y = () => { use(@@x); };\n}"),
    (TS, "assigned 1", "const x = 1;\nuse(@@x);"),
    (TS, "assigned 1", "const x: Handler<{ id: string }, Y> = async (a) => {};\nuse(@@x);"),
    (TS, "assigned 1", "const x: (req: Request, res: Response) => Promise<void> = async (a) => {};\nuse(@@x);"),
    (TS, "assigned 1", "let x: { a: string; b: number } = y;\nuse(@@x);"),
    (TS, "taken 1", "const { x } = makeX(db);\nuse(@@x);"),
    (TS, "?", "const { y: { x } } = makeX(db);\nuse(@@x);"),
    (TS, "?", "const [y, x] = makeX(db);\nuse(@@x);"),
    (TS, "", "const { y = x } = makeX(db);\nuse(@@x);"),
    (TS, "?", "const { x = closed } = options;\nuse(@@x);"),
    (TS, "?", "const { ...x } = options;\nuse(@@x);"),
    (TS, "?", "const { y: x = closed } = options;\nuse(@@x);"),
    (TS, "?", "import { x } from './a';\nexport function f(app, x: Admin) {\n  use(@@x.y);\n}"),
    (TS, "bound 2", "function f(app, x: Admin) {}\nfunction g(app, x: Orders) {\n  use(@@x.y);\n}"),
    (TS, "imported 1", "import { x } from './a';\nfunction f(app: x.App, y: x) {\n  use(@@x.y);\n}"),
    (TS, "bound 1", "function f({ x }: Deps) {\n  use(@@x.y);\n}"),
    (TS, "bound 1", "const f = ({ y: x }) => {\n  use(@@x.y);\n};"),
    (TS, "imported 1", "import { x } from './a';\nconst f = (app: App, x: Admin): Router => {\n  use(x.y);\n};\nuse(@@x)"),
    (TS, "bound 1", "const f = x => use(@@x.y);"),
    (TS, "bound 1", "const f = async (x: Admin) => use(@@x.y);"),
    (TS, "imported 1", "import { x } from './a';\nclass A {\n  constructor(private readonly x: Admin) {\n    use(x.y);\n  }\n  b() { use(@@x); }\n}"),
    (TS, "?", "import { x } from './a';\nfunction f(x: A): { ok: boolean } {\n  use(@@x);\n}"),
    (TS, "?", "import { x } from './a';\nfunction f(x: A): Promise<{ a: string }> {\n  use(@@x);\n}"),
    (TS, "?", "import { x } from './a';\nfunction f(x: A): (a: B) => void {\n  use(@@x);\n}"),
    (TS, "?", "import { x } from './a';\nfunction f(x: A): { a: string } | null {\n  use(@@x);\n}\n"),
    (TS, "imported 1", "import { x } from './a';\nfunction f(x: A): { ok: boolean } {\n  use(x);\n}\nuse(@@x)"),
    (JS, "?", "const x = 1;\nfunction f({ x = closed } = {}) {\n  use(@@x);\n}"),
    (JS, "imported 1", "import x from './x';\nfunction f({ x = closed } = {}) {\n  a();\n}\nuse(@@x)"),
    (TS, "imported 1", "import x from './x';\nfunction f(x: A): void;\nfunction f(x: any) { a(); }\nuse(@@x)"),
    (TS, "imported 1", "import x from './x';\ndeclare function f(x: A): void;\nuse(@@x)"),
    (JS, "?", "import x from './x';\ntry { a(); } catch (x) {\n  use(@@x);\n}"),
    (JS, "imported 1", "import x from './x';\ntry { a(); } catch (x) {\n  use(x);\n}\nuse(@@x)"),
    (JS, "?", "import x from './x';\ntry { a(); } catch ({ x }) {\n  use(@@x);\n}"),
    (JS, "?", "import x from './x';\nlist.forEach(function (a, x) {\n  use(@@x);\n});"),
    (JS, "?", "import x from './x';\nconst o = { f(a, x) {\n  use(@@x);\n} };"),
    (JS, "?", "import x from './x';\nclass A { set f(x) {\n  use(@@x);\n} }"),
    (JS, "?", "import x from './x';\nfor (const x of list) {\n  use(@@x);\n}"),
    (JS, "?", "let x = a;\nfor (x of list) {\n  use(@@x);\n}"),
    (JS, "?", "let x = a;\nfor ([x] of list) {\n  use(@@x);\n}"),
    (JS, "?", "let x = a;\nfor ({ x } of list) {}\nuse(@@x)"),
    (JS, "?", "let x = a;\n[x, b] = [b, x];\nuse(@@x)"),
    (JS, "?", "let x = a;\n({ x } = b);\nuse(@@x)"),
    (JS, "?", "let x = a;\n({ y: [x] } = b);\nuse(@@x)"),
    (JS, "?", "let x = a;\nif (c) x = b;\nuse(@@x)"),
    (JS, "?", "let x = a;\nc && (x = b);\nuse(@@x)"),
    (JS, "?", "let x = a;\nx ||= b;\nuse(@@x)"),
    (JS, "?", "let x = a;\nx ??= b;\nuse(@@x)"),
    (JS, "?", "let x = 1;\nx++;\nuse(@@x)"),
    (JS, "?", "let x = 1;\n--x;\nuse(@@x)"),
    (JS, "?", "let x = a;\nfunction g() { x = b }\nuse(@@x)"),
    (JS, "?", "let x;\nx = b;\nuse(@@x)"),
    (JS, "?", "var x = a;\nif (c) {\n  var x = b;\n}\nuse(@@x)"),
    (JS, "?", "import x from './x';\nfunction f() {\n  if (c) {\n    var x = b;\n  }\n  use(@@x);\n}"),
    (JS, "?", "import x from './x';\nfunction f() {\n  try { a() } catch (e) {\n    var x = b;\n  }\n  use(@@x);\n}"),
    (JS, "?", "function x() {}\nx = b;\nuse(@@x)"),
    (JS, "?", "import x from './x';\nif (a) {\n  function x() {}\n}\nuse(@@x)"),
    (JS, "?", "function f() {\n  let x = a;\n  switch (b) {\n    case 1: [x] = [c];\n  }\n  use(@@x);\n}"),
    (JS, "?", "function f() {\n  let x = a;\n  switch (b) {\n    case 1: {\n      [x] = [c];\n    }\n  }\n  use(@@x);\n}"),
    (JS, "?", "let x = a;\nif (b) c(); else [x] = [d];\nuse(@@x)"),
    (JS, "?", "let x = a;\nfor (const k in o) { ({ k: x } = o); }\nuse(@@x)"),
    (TS, "?", "enum x { A }\nimport { x } from './x';\nuse(@@x)"),
    (TS, "?", "namespace x { export const a = 1 }\nuse(@@x)"),
    (TS, "imported 1", "import x = require('./x');\nuse(@@x)"),
    (TS, "?", "function x(a: A): void;\nfunction x(a: B): void {}\nuse(@@x)"),
    (JS, "?", "import x from './x';\nexport const f = (a, { b: [, x] }) => { use(@@x) }"),
    (JS, "?", "import x from './x';\nconst { a: { b: x } } = c;\nuse(@@x)"),
    (JS, "?", "const x = open;\n{\n  const x = closed;\n  use(@@x);\n}"),
    (JS, "assigned 1", "const x = open;\n{\n  const x = closed;\n}\nuse(@@x)"),
    (JS, "imported 1", "import x from './x';\nclass A { static { [x] = a } }\nuse(@@x)"),
    (JS, "?", "let x = a;\nclass A { y = x = b }\nuse(@@x)"),
    (JS, "?", "let x = a;\nconst f = (y = x = b) => {};\nuse(@@x)"),
    (JS, "imported 1", "import x from './x';\nuse(x, a); b(a, x); [x]; ({ x }); ({ a: x }); ({ x: 1 }); a = x; a = !x; if (x) b(); if (x && y) c(); y ? x : z; return x;\nuse(@@x)"),
    (JS, "assigned 1", "let x = wrap(a);\napp.get('/', x);\nexport { x };\nmodule.exports = { x, y: x };\nx.b = 1;\nx?.c();\nif (!x) d();\nreturn x\nuse(...x);\nuse(@@x)"),
    (JS, "assigned 1", "const x = a;\nexport default x;\nuse(@@x)"),
    (JS, "assigned 1", "const x = a;\nmodule.exports = x\nuse(@@x)"),
    (TS, "assigned 1", "const x = a;\nuse(@@x as any, x as B)"),
    (JS, "assigned 1", "let x = a\nx\nuse(@@x)"),
    (JS, "assigned 1", "let x = a;\nconst b = { list: x, c };\nconst d = [x, b];\nd[x];\nuse(@@x)"),
    (JS, "assigned 1", "let x = a;\nconst b = { x };\nuse(@@x)"),
    (JS, "assigned 1", "let x = a;\ntypeof x;\nx instanceof B;\n`${x}`;\nuse(@@x)"),
    (TSX, "?", "let x = a;\nconst B = () => <A x={x} y='1'>{x}</A>;\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nuse(@@x)"),
    (PY, "imported 3", "from a import (\n    y,\n    x,\n)\nuse(@@x)"),
    (PY, "imported 1", "from a import y as x\nuse(@@x)"),
    (PY, "", "from a import x as y\nuse(@@x)"),
    (PY, "imported 1", "import x.y\nuse(@@x.y.z)"),
    (PY, "imported 1", "import a.b as x\nuse(@@x.y.z)"),
    (PY, "declared 1", "def x():\n    pass\nuse(@@x)"),
    (PY, "declared 5", "class A:\n    def b(self):\n        return 1\n\ndef x():\n    pass\nuse(@@x)"),
    (PY, "", "class A:\n    def x(self):\n        pass\nuse(@@x)\n"),
    (PY, "declared 1", "async def x(a: int) -> int:\n    pass\nuse(@@x)"),
    (PY, "bound 1", "def f(app, x: Orders = Orders()):\n    use(@@x.y)\n"),
    (PY, "imported 1", "from a import x\ndef f(app, y: x = x()):\n    use(@@x.y)\n"),
    (PY, "imported 1", "from a import x\ndef f(app, x):\n    use(x.y)\n\nuse(@@x)"),
    (PY, "?", "from a import x\ndef f(app, x):\n    use(@@x.y)\n"),
    (PY, "?", "from a import x\ndef f(\n    app,\n    x,\n):\n    use(@@x.y)\n"),
    (PY, "imported 1", "from a import x\ndef f(\n    app,\n    x,\n):\n    use(x.y)\n\n@app.get('/')\ndef g(): use(@@x)"),
    (PY, "bound 1", "def f(app, *, x=None):\n    use(@@x.y)\n"),
    (PY, "bound 1", "def f(app, **x):\n    use(@@x.y)\n"),
    (PY, "?", "a, x = f(), g()\nuse(@@x)"),
    (PY, "?", "x, b = f(), g()\nuse(@@x)"),
    (PY, "?", "(a, x) = f()\nuse(@@x)"),
    (PY, "?", "[a, x] = f()\nuse(@@x)"),
    (PY, "?", "a, (b, x), c = f()\nuse(@@x)"),
    (PY, "?", "a, *x = f()\nuse(@@x)"),
    (PY, "?", "y = x = f()\nuse(@@x)"),
    (PY, "?", "a, \\\n  x = f()\nuse(@@x)"),
    (PY, "?", "a, x, \\\n  b = f()\nuse(@@x)"),
    (PY, "assigned 1", "x = g()\nuse(@@x)"),
    (PY, "assigned 1", "x: Orders = g()\nuse(@@x)"),
    (PY, "?", "x = a\nx = b\nuse(@@x)"),
    (PY, "?", "x = a\nif c: x = b\nuse(@@x)"),
    (PY, "?", "x = a\nif c:\n    pass\nelse: x = b\nuse(@@x)"),
    (PY, "?", "x = a\nif c:\n    pass\nelse: x, d = b\nuse(@@x)"),
    (PY, "?", "x = a\nx += b\nuse(@@x)"),
    (PY, "?", "x = a\nfor x in y:\n    pass\nuse(@@x)"),
    (PY, "?", "x = a\nfor b, x in y:\n    pass\nuse(@@x)"),
    (PY, "?", "x = a\nfor (b, x) in y:\n    pass\nuse(@@x)"),
    (PY, "?", "from a import x\nuse([x for x in y])\nuse(@@x)"),
    (PY, "?", "from a import x\nuse([a for a, x, b in y])\nuse(@@x)"),
    (PY, "?", "from a import x\nuse(lambda a, x, b: x(a))\nuse(@@x)"),
    (PY, "?", "from a import x\nh = lambda a, x, b: x(a)\nuse(@@x)"),
    (PY, "?", "from a import x\nwith open(b) as x:\n    use(@@x)"),
    (PY, "?", "from a import x\nwith open(b) as (c, x):\n    use(@@x)"),
    (PY, "?", "from a import x\ntry:\n    b()\nexcept E as x:\n    pass\nuse(@@x)"),
    (PY, "?", "from a import x\nif (x := b()):\n    pass\nuse(@@x)"),
    (PY, "?", "from a import x\nmatch b:\n    case [c, x]:\n        pass\nuse(@@x)"),
    (PY, "?", "from a import x\nmatch b:\n    case {'k': x}:\n        pass\nuse(@@x)"),
    (PY, "?", "from a import x\nmatch b:\n    case x:\n        pass\nuse(@@x)"),
    (PY, "?", "from a import x\ndel x\nuse(@@x)"),
    (PY, "?", "from a import x\ndef f():\n    global x\n    x = b\nuse(@@x)"),
    (PY, "?", "from a import x\ndef f():\n    global y, x\n    x = b\nuse(@@x)"),
    (PY, "?", "try:\n    from a import x\nexcept ImportError:\n    from b import x\nuse(@@x)"),
    (PY, "imported 1", "from a import x\ndef f():\n    x = b\n    use(x)\nuse(@@x)"),
    (PY, "?", "from a import x\ndef f():\n    x = b\n    use(@@x)\n"),
    (PY, "assigned 2", "if a:\n    x = 1\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nclass A:\n    x = b\nuse(@@x)"),
    (PY, "?", "from a import x\nfor a.b, x in y:\n    pass\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nasync def f(x): return x\nuse(@@x)"),
    (PY, "?", "from a import x\ndef x2():\n    pass; x = 3\n    use(@@x)"),
    (PY, "?", "from a import x\nif b: pass; x = c\nuse(@@x)"),
    (PY, "?", "from a import x\nuse(b, y := x, x := 1)\nuse(@@x)"),
    (PY, "?", "from a import x\nimport b as x\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nuse(b, x); use(x=1); c = x; d = [x, y]; e = {'a': x}; f = x if x else y; g = not x\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nh: x = x()\ndef f(b: x, c=x) -> x:\n    return x\nx[0] = 1\nx.b = 2\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nif x is None:\n    pass\nassert x == b\nraise x\nuse(*x, **x)\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nfor b in x:\n    pass\nc = [b for b in x if x]\nuse(@@x)"),
    (PY, "imported 1", "from a import x\n__all__ = ['x']\nurls = [\n    path('a', x),\n    path('b', x, name='c'),\n]\nuse(@@x)"),
    (PY, "imported 1", "from a import x\nuse(lambda: x)\nx\nuse(@@x)"),
    (PY, "imported 1", "from a import x\norders: x = b\nuse(@@x)"),
    (GO, "declared 3", "package a\n\nfunc x() {}\n\nfunc main() {\n\tuse(@@x)\n}\n"),
    (GO, "", 'package a\n\nimport "b/x"\n\nfunc main() {\n\tuse(@@x.List)\n}\n'),
    (GO, "", 'package a\n\nimport x "b/c"\n\nfunc main() {\n\tuse(@@x.List)\n}\n'),
    (GO, "", 'package a\n\nimport (\n\tx "b/c"\n)\n\nfunc main() {\n\tuse(@@x.List)\n}\n'),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\tx := x.New(db)\n\tuse(@@x.List)\n}\n"),
    (GO, "", "package a\n\nfunc main() {\n\tx := @@x.New(db)\n\tuse(x.List)\n}\n"),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\ta, x := both()\n\tuse(@@x.List)\n}\n"),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\tx, err := both()\n\tuse(@@x.List)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = closed\n\nfunc main() {\n\tuse(@@x)\n}\n"),
    (GO, "assigned 5", "package a\n\nvar (\n\ta = 1\n\tx = closed\n)\n\nfunc main() {\n\tuse(@@x)\n}\n"),
    (GO, "bound 3", "package a\n\nvar x Handler\n\nfunc main() {\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nvar x = closed\n\nfunc init() { x = open }\n\nfunc main() {\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nfunc main() {\n\tx := closed\n\tif a {\n\t\tx = open\n\t}\n\tuse(@@x)\n}\n"),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\tx := closed\n\tif a {\n\t\tx := open\n\t}\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nfunc main() {\n\tx := closed\n\ta, x, b = all()\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nfunc main() {\n\tx := closed\n\tx, b.c = all()\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nfunc main() {\n\tx := closed\n\tset(&x)\n\tuse(@@x)\n}\n"),
    (RS, "declared 2", 'const A: Route = route!(GET "/a", x: @@x);\nasync fn x() {}\n'),
    (RS, "?", 'const A: Route = route!(GET "/a", x: y, run: @@x);\nasync fn x() {}\n'),
    (RS, "?", "async fn x() {}\nfn main() { let f = |a, x: x| route(@@x); }\n"),
    (GO, "assigned 6", "package a\n\nfunc f(x *Admin) {}\n\nfunc main() {\n\tx := &Orders{}\n\tuse(@@x.List)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = &Orders{}\n\nfunc build(x *Admin) error { return nil }\nfunc main() {\n\tuse(@@x.List)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = &Orders{}\n\nfunc build(x *Admin) (a interface{}, err error) {\n\treturn nil\n}\nfunc main() {\n\tuse(@@x.List)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = &Orders{}\n\nfunc build[T any](x *Admin) interface{} {\n\treturn nil\n}\nfunc main() {\n\tuse(@@x.List)\n}\n"),
    (GO, "bound 5", "package a\n\nvar x = &Orders{}\n\nfunc build(x *Admin) interface{} {\n\tuse(@@x.List)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = &Orders{}\n\nfunc (x *Admin) build() {}\nfunc main() {\n\tuse(@@x.List)\n}\n"),
    (GO, "bound 6", "package a\n\nvar x = &Orders{}\n\nfunc main() {\n\teach(func(x *Admin) {\n\t\tuse(@@x.List)\n\t})\n}\n"),
    (GO, "bound 6", "package a\n\nvar x = &Orders{}\n\nfunc main() {\n\teach(func(x ...Admin) {\n\t\tuse(@@x)\n\t})\n}\n"),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\tfor _, x := range all {\n\t\tuse(@@x)\n\t}\n}\n"),
    (GO, "assigned 6", "package a\n\nvar x = a\n\nfunc main() {\n\tif x := y(); x != nil {\n\t\tuse(@@x)\n\t}\n}\n"),
    (GO, "assigned 6", "package a\n\nvar x = a\n\nfunc main() {\n\tswitch x := y.(type) {\n\tcase B:\n\t\tuse(@@x)\n\t}\n}\n"),
    (GO, "assigned 7", "package a\n\nvar x = a\n\nfunc main() {\n\tselect {\n\tcase x := <-y:\n\t\tuse(@@x)\n\t}\n}\n"),
    (GO, "bound 7", "package a\n\nvar x = a\n\nfunc f(\n\ta A,\n\tx B,\n) error {\n\tuse(@@x)\n}\n"),
    (GO, "bound 5", "package a\n\nvar x = a\n\nfunc f() (x B, err error) {\n\tuse(@@x)\n}\n"),
    (GO, "bound 6", "package a\n\nvar x = a\n\nfunc main() {\n\tvar x B\n\tuse(@@x)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc main() {\n\tuse(@@x)\n\tx := b\n\tuse(x)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc main() {\n\tuse(b, x); y(x, 1); z := x; w := T{a: x, b: 1}; v := []T{x, y}; if x != nil {}; return x\n\tuse(@@x)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc f() (int, string) {\n\tuse(x+b, x + b); use(x[1:]); use(x == b, x || b)\n\tswitch b {\n\tcase 1:\n\t\treturn 1, x\n\tcase 2:\n\t}\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nvar x = a\n\nfunc main() {\n\tx[0] = b\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nvar x = a\n\nfunc main() {\n\ty := &x\n\tuse(@@x)\n}\n"),
    (GO, "assigned 7", "package a\n\ntype T struct {\n\tx int\n}\n\nvar x = a\n\nfunc main() {\n\tt := T{x: 1}\n\tt.x = 3\n\tuse(@@x)\n}\n"),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\tx := a\n\tuse(@@x)\n}\n\nfunc f(x B) {\n\tx = x.With(c)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc f(x B) {\n\tx = x.With(c)\n}\n\nfunc main() {\n\tuse(@@x)\n}\n"),
    (GO, "?", "package a\n\nfunc main() {\n\tx := a\n\tuse(@@x)\n\teach(func() {\n\t\tx = b\n\t})\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc f(do func(x B)) {\n\tuse(@@x)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc f(do func(x B) interface{}, c int) error {\n\tuse(@@x)\n}\n"),
    (GO, "assigned 3", "package a\n\nvar x = a\n\nfunc f(c int) func(x B) error {\n\tuse(@@x)\n}\n"),
    (GO, "bound 5", "package a\n\nvar x = a\n\nfunc f(do func(c int)) (x B, err error) {\n\tuse(@@x)\n}\n"),
    (GO, "bound 6", "package a\n\nvar x = a\n\nfunc f(c int) func(x B) error {\n\treturn func(x B) error { return use(@@x) }\n}\n"),
    (GO, "assigned 4", "package a\n\nfunc main() {\n\tx := a\n\tuse(@@x)\n\tvar do func(x B) error\n}\n"),
    (RS, "imported 1", "use crate::a::x;\nfn main() { use_it(@@x) }"),
    (RS, "imported 1", "use crate::a::{x, y};\nfn main() { use_it(@@x) }"),
    (RS, "imported 1", "use crate::{user::{self, used, x}};\nfn main() { use_it(@@x) }"),
    (RS, "", "use crate::a::x as y;\nfn main() { use_it(@@x) }"),
    (RS, "declared 1", "async fn x() {}\nfn main() { get(@@x) }"),
    (RS, "imported 2", "fn a() {\n    use crate::a::x;\n    get(@@x);\n}\nfn b() {\n    use crate::b::x;\n}\n"),
    (RS, "imported 5", "fn a() {\n    use crate::a::x;\n}\nfn b() {\n    use crate::b::x;\n    get(@@x);\n}\n"),
    (RS, "declared 4", "fn main() {\n    let x = get(@@x);\n}\nasync fn x() {}"),
    (RS, "assigned 2", "fn main() {\n    let x = get(list);\n    route(@@x);\n}\n"),
    (RS, "?", "async fn x() {}\nfn main() {\n    let (a, x) = both();\n    route(@@x);\n}\n"),
    (RS, "?", "async fn x() {}\nfn main() {\n    all.fold(0, |a, x, b| route(@@x));\n}\n"),
    (RS, "?", "async fn x() {}\nfn main() {\n    if let Some(x) = a {\n        route(@@x);\n    }\n}\n"),
    (RS, "?", "async fn x() {}\nfn main() {\n    match a {\n        x => route(@@x),\n    }\n}\n"),
    (RS, "bound 2", "async fn x() {}\nfn f(x: A) {\n    route(@@x);\n}\n"),
    (RS, "assigned 3", "fn main() {\n    let x = one();\n    let x = two(x);\n    route(@@x);\n}\n"),
    (RS, "assigned 2", "fn main() {\n    let x = one();\n    let x = two(@@x);\n    route(x);\n}\n"),
    (RS, "assigned 2", "fn main() {\n    let x = one();\n    {\n        let x = two();\n    }\n    route(@@x);\n}\n"),
    (RS, "?", "fn main() {\n    let x = one();\n    let mut x = two();\n    if a {\n        x = three();\n    }\n    route(@@x);\n}\n"),
    (RS, "assigned 4", "async fn x() {}\nfn f(x: A) {\n    x = one();\n    let x = two();\n    route(@@x);\n}\n"),
    (RS, "declared 1", "async fn x() {}\nfn f(x: A) {\n    route(x);\n}\nfn main() { route(@@x) }"),
    (RS, "?", "async fn x() {}\nfn main() {\n    for x in all {\n        route(@@x);\n    }\n}\n"),
    (RS, "?", "async fn x() {}\nfn main() {\n    if let x = a {\n        route(@@x);\n    }\n}\n"),
    (RS, "declared 1", 'async fn x() {}\nfn main() {\n    Router::new().route("/", get(x).post(y)).route("/b", post(y).get(x));\n    routes![x, y];\n    let h = x;\n    route(@@x);\n}\n'),
    (RS, "declared 1", "async fn x() {}\nimpl A {\n    fn x(&self) {}\n}\nfn main() { route(@@x) }"),
    (RS, "?", "async fn x() {}\nfn main() {\n    let A { x, b } = c;\n    route(@@x);\n}\n"),
    (RS, "assigned 2", "fn main() {\n    let mut x = a();\n    use_it(@@x);\n}\n\nfn other() {\n    let mut x = b();\n    x = c(x);\n}\n"),
    (RS, "?", "fn main() {\n    let mut x = a();\n    if b {\n        x = c(x);\n    }\n    use_it(@@x);\n}\n"),
    (RS, "assigned 2", "fn main() -> A {\n    let x = a();\n    use_it(@@x);\n    x\n}\n"),
    (RS, "assigned 2", "fn main() -> A {\n    let x = a();\n    if use_it(@@x) {\n        return x;\n    }\n    b()\n}\n"),
    (RS, "?", "fn main() {\n    let x = a();\n    let A { x } = b;\n    use_it(@@x);\n}\n"),
]


@pytest.mark.parametrize("suffix", [TS, TSX, JS, PY, GO, RS])
def test_what_a_file_proves_of_a_name(suffix):
    def said(text):
        code = forge.scanned_code.Code(text.replace("@@", "", 1), suffix)
        try:
            given = forge.meanings.meaning(code, "x", text.index("@@"))
        except forge.meanings.Unsure:
            return "?"
        return f"{given.how} {code.line(given.start)}" if given else ""

    assert [(text, said(text)) for kind, expected, text in MEANINGS if kind == suffix and said(text) != expected] == []


def test_a_function_without_its_last_brace_leads_nowhere(tmp_path):
    """As a file is while somebody writes in it."""
    write(tmp_path, {**PACKAGE, "src/handlers.ts": "export function handlers() {\n  return { remove: async (req, res) => { await db.users.delete(req.params.id); } };\n",
                     "src/app.ts": "import { handlers } from './handlers';\nconst app = express();\nconst { remove } = handlers();\napp.delete('/admin/:id', remove);\n"})
    [door] = forge.security_scan.scan(tmp_path)[0]["doors"]
    assert (door["path"], door["not_found"]) == ("/admin/:id", "remove")
