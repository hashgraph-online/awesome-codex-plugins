"""A route says the whole address under which it answers, or that its beginning was not read, and never a wrong one as if it were known."""

from __future__ import annotations

import pytest

from adopt_support import forge, shown
from test_undo import write

EXPRESS, HONO, FASTIFY, NEST = ('{"private": true, "dependencies": {"%s": "5"}}' % name for name in ("express", "hono", "fastify", "@nestjs/core"))
BOOKS = "import { Hono } from 'hono';\nexport const orders = new Hono();\norders.get('/open', list);\n"
CHI = {"go.mod": "module shop\nrequire github.com/go-chi/chi/v5 v5.2.0\n"}
APP = "const express = require('express');\nconst app = express();\n"
ROUTER = "const router = require('express').Router();\nrouter.get('/list', list);\nmodule.exports = router;\n"
PART = f"{APP}app.get('/list', list);\nmodule.exports = app;\n"  # An application of its own, which another one can hang up as well.
ORDERS = "import { Controller, Get } from '@nestjs/common';\n@Controller('orders')\nexport class OrdersController {\n  @Get(':id')\n  one() {}\n}\n"
OPENED = {"package.json": NEST, "src/orders.controller.ts": ORDERS, "src/app.module.ts": "import { OrdersController } from './orders.controller';\n@Module({ controllers: [OrdersController] })\nexport class AppModule {}\n"}
STARTED = "const app = await NestFactory.create(AppModule);\n"
PLAIN = {"package.json": '{"private": true, "dependencies": {"routing-controllers": "0.11"}}', "src/orders.controller.ts": "import { Get, JsonController } from 'routing-controllers';\n@JsonController('/orders')\nexport class OrdersController {\n  @Get('/:id')\n  one() {}\n}\n"}
PARTS = "import express from 'express';\nexport class Parts {\n  app = express();\n  constructor() { this.app.get('/orders', list); }\n}\n"
STATUS = "from fastapi import APIRouter, FastAPI\napp = FastAPI()\n"
AXUM = {"Cargo.toml": '[package]\nname = "shop"\n[dependencies]\naxum = "0.8"\n'}
ROWS = "use axum::{routing::get, Router};\npub fn router() -> Router { Router::new().route(\"/{id}\", get(one)) }\nasync fn one() {}\n"
BESIDE = ("import { EventEmitter } from 'events';\nimport express from 'express';\nclass Shop extends EventEmitter {\n  app = express();\n  constructor() {\n    super();\n    this.app.get('/orders', list);\n  }\n"
          "  start() {\n    const app = express();\n    app.get('/status', ok);\n    app.use('/api', this.app);\n    app.listen(3000);\n  }\n}\n")
KEPT = "from fastapi import APIRouter\nclass Orders:\n    def __init__(self):\n        self.router = APIRouter(prefix='/orders')\n        self.router.add_api_route('/{id}', self.one, methods=['GET'])\n    async def one(self, id): ...\n"
HANDLER = 'package health\nimport "github.com/go-chi/chi/v5"\ntype Handler struct{}\nfunc New(db string) *Handler { return &Handler{} }\nfunc (h *Handler) Routes() chi.Router {\n\tr := chi.NewRouter()\n\tr.Get("/one", h.list)\n\treturn r\n}\n'


def go(body: str, **files: str) -> dict[str, str]:
    """A Go program whose main function holds these lines, and the files of its other packages."""
    return CHI | {"main.go": f'package main\nimport (\n\t"net/http"\n\t"shop/health"\n\t"github.com/go-chi/chi/v5"\n)\nfunc main() {{\n\tr := chi.NewRouter()\n{body}}}\n'} | {f"{name}/{name}.go": text for name, text in files.items()}


def nest(main: str, taken: str = "", file: str = "src/main.ts") -> dict[str, str]:
    """A program of NestJS with one controller, the file that starts it, and what that takes besides."""
    return OPENED | {file: "import { NestFactory } from '@nestjs/core';\nimport { ExpressAdapter } from '@nestjs/platform-express';\nimport { FastifyAdapter } from '@nestjs/platform-fastify';\nimport express from 'express';\nimport { AppModule } from './app.module';\n" + taken + main}


# What the project's own files prove, each with the addresses at which the running program answers.
FOLLOWED = {
    "a function that is given the application": (
        {"package.json": EXPRESS, "app.js": APP + "require('./orders')(app);\nconst api = express.Router();\nlines(api);\napp.use('/api', api);\nfunction lines(router) {\n  router.get('/lines', list);\n}\n",
         "orders.js": "module.exports = (app) => {\n  app.get('/orders', list);\n};\n"},
        ["GET /orders", "GET /api/lines"]),
    "a function that is given a router and hangs its own below it": (
        {"package.json": EXPRESS, "app.js": APP + "app.use('/api', require('./api')());\n", "api/index.js": "const { Router } = require('express');\nconst signIn = require('./sign-in');\nmodule.exports = () => {\n  const api = Router();\n  signIn(api);\n  return api;\n};\n",
         "api/sign-in.js": "const { Router } = require('express');\nconst route = Router();\nmodule.exports = (api) => {\n  api.use('/auth', route);\n  route.post('/signup', add);\n};\n"},
        ["POST /api/auth/signup"]),
    "Hono's router in the hands of a function": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nimport { orders } from './orders';\nconst app = new Hono();\nconst api = new Hono();\norders(api);\napp.route('/api', api);\nexport default app;\n",
         "orders.ts": "import type { Hono } from 'hono';\nexport function orders(app: Hono) {\n  app.get('/orders', list);\n}\n"},
        ["GET /api/orders"]),
    "FastAPI's router in the hands of a function": (
        {"shop/__init__.py": "", "shop/main.py": STATUS + "from shop.orders import add_orders\nfrom shop.setup import setup\napi = APIRouter()\nadd_orders(api)\nsetup(api)\napp.include_router(api, prefix='/api')\n",
         "shop/orders.py": "def add_orders(router):\n    @router.get('/orders')\n    def listed(): ...\n", "shop/setup.py": "from shop import lines\ndef setup(router):\n    router.include_router(lines.router, prefix='/lines')\n",
         "shop/lines.py": "from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('/{id}')\ndef one(id): ...\n"},
        ["GET /api/orders", "GET /api/lines/{id}"]),
    "a blueprint in the hands of a function": (
        {"shop/__init__.py": "", "shop/main.py": "from flask import Flask\nfrom shop.api import api\napp = Flask(__name__)\napp.register_blueprint(api, url_prefix='/api')\n",
         "shop/api.py": "from flask import Blueprint\nfrom shop.orders import add_orders\napi = Blueprint('api', __name__)\nadd_orders(api)\n", "shop/orders.py": "def add_orders(bp):\n    @bp.route('/orders')\n    def listed(): ...\n"},
        ["GET /api/orders"]),
    "views that are classes, below a blueprint": (
        {"shop/__init__.py": "", "shop/main.py": "from flask import Flask\nfrom shop.orders import bp\napp = Flask(__name__)\napp.register_blueprint(bp)\n",
         "shop/orders.py": "from flask import Blueprint\nfrom flask.views import MethodView\nbp = Blueprint('orders', __name__, url_prefix='/shop')\nclass Orders(MethodView):\n    def get(self): ...\nbp.add_url_rule('/orders', view_func=Orders.as_view('orders'))\n"},
        ["GET /shop/orders"]),
    "a router of the project's own class": (
        {"shop/__init__.py": "", "shop/main.py": STATUS + "from shop.flows import router\napp.include_router(router, prefix='/api')\n", "shop/base.py": "from fastapi import APIRouter\nclass ShopRouter(APIRouter):\n    pass\n",
         "shop/flows.py": "from shop.base import ShopRouter\nrouter = ShopRouter(prefix='/flows')\n@router.get('/{id}')\ndef one(id): ...\n"},
        ["GET /api/flows/{id}"]),
    "chi's routers, made by functions and methods": (
        go('\tr.Mount("/a", health.New(db).Routes())\n\tr.Mount("/b", rows())\n\th := health.New(db)\n\tr.Mount("/c", h.Routes())\n}\nfunc rows() chi.Router {\n\tr := chi.NewRouter()\n\tr.Get("/two", list)\n\treturn r\n', health=HANDLER),
        ["GET /a/one", "GET /c/one", "GET /b/two", "command shop"]),
    "a mounted router that takes its own prefix off": (
        go('\tr.Handle("/health/*", http.StripPrefix("/health", health.New(db).Routes()))\n', health=HANDLER), ["ALL /health/*", "GET /health/one", "command shop"]),
    "a router two mounts deep": (
        go('\tapi := chi.NewRouter()\n\tr.Mount("/api", api)\n\tv1 := chi.NewRouter()\n\tapi.Mount("/v1", v1)\n\tv1.Mount("/health", health.New(db).Routes())\n', health=HANDLER), ["GET /api/v1/health/one", "command shop"]),
    "routers that functions and classes of the same file make": (
        {"package.json": EXPRESS, "app.js": APP + "app.use('/api', orders());\napp.use('/v2', new Users().router);\nfunction orders() {\n  const router = express.Router();\n  router.get('/orders', list);\n  return router;\n}\n"
                                                   "class Users {\n  constructor() {\n    this.router = express.Router();\n    this.router.get('/users', list);\n  }\n}\n",
         "main.py": STATUS + "def orders() -> APIRouter:\n    router = APIRouter()\n    @router.get('/lines')\n    def lines(): ...\n    return router\napp.include_router(orders(), prefix='/py')\n"},
        ["GET /api/orders", "GET /v2/users", "GET /py/lines"]),
    "Fastify's functions in one file": (
        {"package.json": FASTIFY, "app.js": "const fastify = require('fastify')();\nfastify.register(orders, { prefix: '/api' });\nasync function orders(app) {\n  app.get('/orders', list);\n}\nfastify.listen({ port: 3000 });\n"},
        ["GET /api/orders"]),
    "routers that a class is given": (
        {"package.json": EXPRESS, "server.ts": "import express from 'express';\nimport { Orders } from './orders';\nexport class Server {\n  private app = express();\n  constructor(private orders: Orders) {\n    this.app.use('/orders', this.orders.router);\n  }\n}\n",
         "orders.ts": "import { Router } from 'express';\nexport class Orders {\n  readonly router = Router();\n  constructor() { this.router.get('/:id', this.one); }\n}\n"},
        ["GET /orders/:id"]),
    "several routers in one call, and what answers for an error": (
        {"package.json": EXPRESS, "a.js": ROUTER, "b.js": ROUTER.replace("list", "lines"), "errors.js": "exports.failed = (err, req, res, next) => res.status(500).end();\n",
         "app.js": APP + "const a = require('./a');\nconst b = require('./b');\nconst { failed } = require('./errors');\napp.use('/v1', a, b, failed);\napp.use('/v2', [a]);\n"},
        ["GET /v1/list", "GET /v2/list", "GET /v1/lines"]),
    "Koa's routers below each other": (
        {"package.json": EXPRESS.replace("express", "@koa/router"), "app.js": "const Koa = require('koa');\nconst Router = require('@koa/router');\nconst orders = require('./orders');\nconst users = require('./users');\nconst app = new Koa();\nconst api = new Router({ prefix: '/api' });\n"
                                                                               "api.use('/v1', orders.routes(), orders.allowedMethods());\napp.use(api.routes()).use(api.allowedMethods());\napp.use(users.routes(), users.allowedMethods());\n",
         "orders.js": "const Router = require('@koa/router');\nconst router = new Router({ prefix: '/orders' });\nrouter.get('/', list);\nmodule.exports = router;\n",
         "users.js": "const router = require('koa-router')();\nrouter.prefix('/users');\nrouter.get('/:id', one);\nmodule.exports = router;\n"},
        ["GET /api/v1/orders", "GET /users/:id"]),
    "hapi's plugins": (
        {"package.json": EXPRESS.replace("express", "@hapi/hapi"), "app.js": "const server = require('@hapi/hapi').server({ port: 3000 });\nserver.register(require('./a'), { routes: { prefix: '/api' } });\nserver.register({ plugin: require('./b'), routes: { prefix: '/v2' } });\n",
         **{f"{name}.js": f"exports.plugin = {{\n  name: '{name}',\n  register: async (server) => {{\n    server.route({{ method: 'GET', path: '/{name}', handler: list }});\n  }},\n}};\n" for name in "ab"}},
        ["GET /api/a", "GET /v2/b"]),
    "hapi's plugins, whose settings stand beside them or in the second argument": (
        {"package.json": EXPRESS.replace("express", "@hapi/hapi"), "app.js": "const server = require('@hapi/hapi').server({ port: 3000 });\nserver.register({ plugin: a }, { routes: { prefix: '/api' } });\nserver.register({ plugin: b, routes: { prefix: '/v2' } }, { routes: { prefix: '/api' } });\n"
                                                                             "async function a(server) {\n  server.route({ method: 'GET', path: '/a', handler: list });\n  await server.register({ plugin: c, routes: { prefix: '/v3' } });\n}\n"
                                                                             "async function b(server) {\n  server.route({ method: 'GET', path: '/b', handler: list });\n}\nasync function c(server) {\n  server.route({ method: 'GET', path: '/c', handler: list });\n}\n"},
        ["GET /api/a", "GET /v2/b", "GET /v3/c"]),
    "Fastify's prefix from a variable of that name": (
        {"package.json": FASTIFY, "app.js": "const fastify = require('fastify')();\nconst prefix = '/api';\nfastify.register(orders, { prefix });\nasync function orders(app) {\n  app.get('/orders', list);\n}\nfastify.listen({ port: 3000 });\n"}, ["GET /api/orders"]),
    "an application of a class, beside pages and packages that use its name": (
        {"package.json": EXPRESS, "parts.ts": PARTS, "index.ts": "import { Parts } from './parts';\nnew Parts().app.listen(3000);\n", "test/parts.test.ts": "import request from 'supertest';\nimport { Parts } from '../parts';\nconst { app } = new Parts();\nit('lists', () => request(app).get('/orders'));\n",
         "desktop/main.js": "const { app, BrowserWindow } = require('electron');\nopened(app);\napp.on('activate', () => new BrowserWindow());\n", "web/plugin.js": "export default ({ app }) => {\n  app.use(i18n);\n  hand(app);\n};\n",
         "web/card.jsx": "export function Card({ app, ...rest }) {\n  return <Title app={app} {...rest} />;\n}\n", "web/fire.ts": "const { app } = initFirebase();\nexport const db = getFirestore(app);\n", "web/title.ts": "import config from './config.json';\nconst { app } = config;\nshow(app);\n"},
        ["GET /orders"]),
    "Flask-RESTful on a blueprint": (
        {"shop/__init__.py": "", "shop/main.py": "from flask import Flask\nfrom shop.api import bp\napp = Flask(__name__)\napp.register_blueprint(bp, url_prefix='/v1')\n",
         "shop/api.py": "from flask import Blueprint\nfrom flask_restful import Api, Resource\nbp = Blueprint('api', __name__)\napi = Api(bp, prefix='/api')\nclass Orders(Resource):\n    def get(self): ...\napi.add_resource(Orders, '/orders')\n"},
        ["GET /v1/api/orders"]),
    "the namespaces of Flask-RESTX": (
        {"shop/__init__.py": "", "shop/main.py": "from flask import Flask\nfrom flask_restx import Api\nfrom shop.cats import api as cats\nfrom shop.dogs import api as dogs\napp = Flask(__name__)\napi = Api(app)\napi.add_namespace(cats)\napi.add_namespace(dogs, path='/v2/dogs')\n",
         **{f"shop/{name}.py": f"from flask_restx import Namespace, Resource\napi = Namespace('{name}')\n@api.route('/<id>')\nclass One(Resource):\n    def get(self, id): ...\n" for name in ("cats", "dogs")}},
        ["GET /cats/<id>", "GET /v2/dogs/<id>"]),
    "aiohttp's router of a parameter": (
        {"main.py": "from aiohttp import web\nfrom routes import setup_routes\napp = web.Application()\nsetup_routes(app)\nweb.run_app(app)\n", "routes.py": "from views import index\ndef setup_routes(app):\n    app.router.add_get('/list', index)\n", "views.py": "async def index(request): ...\n"},
        ["GET /list"]),
    "Django's languages": (
        {"shop/settings.py": "ROOT_URLCONF = 'shop.urls'\n", "shop/__init__.py": "", "shop/urls.py": "from django.conf.urls.i18n import i18n_patterns\nfrom django.urls import include, path\nfrom . import views\nurlpatterns = [path('health/', views.health)]\nurlpatterns += i18n_patterns(\n    path('', views.home),\n    path('orders/', views.orders),\n    path('cart/', include('shop.cart')),\n)\n",
         "shop/cart.py": "from django.urls import path\nfrom . import views\nurlpatterns = [path('add/', views.add)]\n", "shop/views.py": "def health(request): ...\ndef home(request): ...\ndef orders(request): ...\ndef add(request): ...\n"},
        ["ALL /health/", "ALL /${language}/", "ALL /${language}/orders/", "ALL /${language}/cart/add/"]),
    "the prefix of routing-controllers": (
        {"package.json": EXPRESS.replace("express", "routing-controllers"), "app.ts": "import { createExpressServer } from 'routing-controllers';\nimport { Users } from './users';\ncreateExpressServer({ routePrefix: '/api', controllers: [Users] }).listen(3000);\n",
         "users.ts": "import { JsonController, Get } from 'routing-controllers';\n@JsonController('/users')\nexport class Users {\n  @Get('/:id')\n  one() {}\n}\n"},
        ["GET /api/users/:id"]),
    "Axum's services and what a type's method gives": (
        AXUM | {"src/main.rs": "mod orders;\nmod users;\nuse axum::Router;\nasync fn main() {\n    let app = Router::new()\n        .nest_service(\"/orders\", orders::router())\n        .nest(\"/users\", users::Users::new().router());\n    axum::serve(listener, app).await.unwrap();\n}\n", "src/orders.rs": ROWS,
                "src/users.rs": "use axum::{routing::get, Router};\npub struct Users;\nimpl Users {\n    pub fn new() -> Self { Users }\n    pub fn router(self) -> Router { Router::new().route(\"/me\", get(me)) }\n}\nasync fn me() {}\n"},
        ["GET /orders/{id}", "GET /users/me", "command shop"]),
    "Axum, beside a type with a merge of its own": (
        AXUM | {"src/main.rs": "mod table;\nuse axum::{routing::get, Router};\nfn app() -> Router { Router::new().route(\"/health\", get(health)) }\nasync fn main() { axum::serve(listener, app()).await.unwrap(); }\nasync fn health() {}\n",
                "src/table.rs": "pub struct Table;\nimpl Table {\n    fn merge(&mut self, id: u32) {}\n    pub fn all(&mut self, rows: Vec<u32>) {\n        for id in rows {\n            self.merge(id);\n        }\n    }\n}\n"},
        ["GET /health", "command shop"]),
    "Rocket's list in a function": (
        AXUM | {"src/main.rs": "#[macro_use] extern crate rocket;\nmod orders;\n#[launch]\nfn rocket() -> _ {\n    rocket::build().mount(\"/orders\", orders::routes())\n}\n",
                "src/orders.rs": "use rocket::Route;\n#[get(\"/<id>\")]\nfn one(id: u32) {}\npub fn routes() -> Vec<Route> {\n    routes![one]\n}\n"},
        ["GET /orders/<id>", "command shop"]),
    "a prefix that a settings object is given, and one that changes": (
        {"main.py": STATUS + "class Config:\n    prefix: str = '/api'\n    def __init__(self, prefix=None): ...\none = Config(prefix=load())\ntwo = Config()\ntwo.prefix = load()\nrouter = APIRouter()\n@router.get('/orders')\ndef orders(): ...\napp.include_router(router, prefix=one.prefix)\napp.include_router(router, prefix=two.prefix)\n"},
        ["GET /${one.prefix}/orders", "GET /${two.prefix}/orders"]),
    "Hono's address that a function gives": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nimport { orders } from './orders';\nimport { v1 } from './paths';\nconst app = new Hono();\napp.route(v1('/orders'), orders);\nexport default app;\n", "paths.ts": "export const v1 = (path: string) => `/api/v1${path}`;\n", "orders.ts": BOOKS},
        ["GET /${v1('/orders')}/open"]),
    "Hono's address without a slash": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nimport { orders } from './orders';\nconst app = new Hono();\nconst segment = 'orders';\napp.route(segment, orders);\nexport default app;\n", "orders.ts": BOOKS}, ["GET /orders/open"]),
    **{f"Fastify's plugin that takes no address, {how}": (
        {"package.json": FASTIFY, "server.js": f"import Fastify from 'fastify';\n{taken}\nconst app = Fastify();\napp.register({plugin}, {{ prefix: '/ops' }});\napp.listen({{ port: 3000 }});\n", "health.js": text}, ["GET /health"])
       for how, taken, plugin, text in (
           ("its file's own", "import health from './health.js';", "health", "import fp from 'fastify-plugin';\nexport default fp(async (fastify) => {\n  fastify.get('/health', ok);\n});\n"),
           ("under a name", "import { health } from './health.js';", "health", "import plugin from 'fastify-plugin';\nasync function routes(fastify) {\n  fastify.get('/health', ok);\n}\nexport const health = plugin(routes, { name: 'health' });\n"),
           ("required", "", "require('./health')", "const fp = require('fastify-plugin');\nmodule.exports = fp(async (fastify) => {\n  fastify.get('/health', ok);\n});\n"),
           ("made by the call", "import fp from 'fastify-plugin';\nimport health from './health.js';", "fp(health)", "export default async function (fastify) {\n  fastify.get('/health', ok);\n}\n"))},
    **{f"Fastify's plugins that {how}": (
        {"package.json": FASTIFY, "server.ts": f"import Fastify from 'fastify';\nimport {{ Shop }} from './shop';\nconst app = Fastify();\n{made}app.register({on}.orders, {{ prefix: '/shop' }});\napp.register({on}.stats, {{ prefix: '/admin' }});\napp.listen({{ port: 3000 }});\n", "shop.ts": text},
        ["GET /shop/orders", "GET /admin/stats"])
       for how, made, on, text in (
           ("a class has", "const shop = new Shop();\n", "shop", "export class Shop {\n  orders = async (fastify) => {\n    fastify.get('/orders', list);\n  };\n  stats = async (fastify) => {\n    fastify.get('/stats', all);\n  };\n}\n"),
           ("a class has itself", "", "Shop", "export class Shop {\n  static async orders(fastify) {\n    fastify.get('/orders', list);\n  }\n  static async stats(fastify) {\n    fastify.get('/stats', all);\n  }\n}\n"),
           ("an object has", "", "Shop", "export const Shop = {\n  orders: async (fastify) => {\n    fastify.get('/orders', list);\n  },\n  stats: async (fastify) => {\n    fastify.get('/stats', all);\n  },\n};\n"))},
    "Fastify with types, beside another application": (
        {"package.json": FASTIFY, "server.ts": "import Fastify from 'fastify';\nconst app = Fastify().withTypeProvider<TypeBoxTypeProvider>();\napp.get('/list', list);\napp.listen({ port: 3000 });\nconst inner = Fastify();\ninner.listen({ port: 3001 });\n"}, ["GET /list"]),
    "a server of Bun, beside another application": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nconst app = new Hono();\napp.get('/list', list);\nexport default app;\n",
         "hello.ts": "import { Hono } from 'hono';\nconst app = new Hono();\napp.get('/hello', hello);\nconst port = 3000;\nexport default { port, fetch: app.fetch };\n"}, ["GET /hello", "GET /list"]),
    "Nest's prefix from a constant": (
        {**OPENED, "src/main.ts": "import { API } from './constants';\napp.setGlobalPrefix(API);\n", "src/constants.ts": "export const API = 'api';\n"}, ["GET /api/orders/:id"]),
    "Nest's controllers in a list with a type": (
        {**OPENED, "src/app.module.ts": "import { controllers } from './controllers';\n@Module({ controllers: [...controllers] })\nexport class AppModule {}\n",
         "src/controllers.ts": "import { OrdersController } from './orders.controller';\nexport const controllers: Type<unknown>[] = [OrdersController];\n"}, ["GET /orders/:id"]),
    **{f"Nest's module {how}": (
        {**OPENED, "src/main.ts": f"{STARTED}await app.listen(3000);\n", "src/app.module.ts": f"import {taken} from './shop';\n@Module({{ imports: [Shop] }})\nexport class AppModule {{}}\n",
         "src/shop.ts": f"import {{ OrdersController }} from './orders.controller';\n@Module({{ controllers: [OrdersController] }})\nexport {given}class ShopModule {{}}\n"}, ["GET /orders/:id"])
       for how, taken, given in (("under another name", "{ ShopModule as Shop }", ""), ("that a file hands out", "Shop", "default "))},
    "Nest's versions in a header": (
        {**OPENED, "src/main.ts": "app.enableVersioning({ type: VersioningType.HEADER, header: 'X-Version' });\n"}, ["GET /orders/:id"]),
    **{f"Nest inside another server without an address, {how}": (
        {**OPENED, "src/nest.ts": f"{nest}\n", "src/main.ts": f"import express from 'express';\nconst site = express();\nsite.use('/', packed(), (req, res, next) => {{ next(); }});\n{main}\nsite.listen(3000);\n"}, ["GET /orders/:id"])
       for how, nest, main in (
           ("itself", "", "const app = await NestFactory.create(AppModule);\nsite.use(app.getHttpAdapter().getInstance());"),
           ("made in its file", "", "const inner: Express = express();\nconst app = await NestFactory.create(AppModule, new ExpressAdapter(inner));\nsite.use(inner);"),
           ("from a function", "export default class Made {\n  static async init(httpServer) {\n    const app = await NestFactory.create(AppModule);\n    app.useWebSocketAdapter(new RedisIoAdapter(httpServer));\n"
            "    this.server = app.getHttpAdapter().getInstance();\n    const own: Express = app.getHttpAdapter().getInstance();\n    own.set('x', 1);\n    return app.getHttpAdapter().getInstance();\n  }\n}", "site.use(await Made.init(http));"))},
    **{f"Nest that starts itself, {how}": (files, ["GET /orders/:id", *others]) for how, files, *others in (
        ("with settings of its server", nest(STARTED + "app.getHttpAdapter().getInstance().set('trust proxy', 1);\nconst server = app.getHttpAdapter().getInstance<Express>();\nserver.disable('x-powered-by');\nserver.use('/files', express.static('files'));\nawait app.listen(3000);\n"), "GET /files/*"),
        ("on Fastify", nest("const app = await NestFactory.create<NestFastifyApplication>(AppModule, new FastifyAdapter(options));\nconst server = app.getHttpAdapter().getInstance();\nserver.addHook('onRequest', first);\nawait server.register(helmet);\nawait app.listen(3000);\n", "import helmet from '@fastify/helmet';\nimport { options } from './options';\n") | {"src/options.ts": "export const options = { trustProxy: true };\n"}),
        ("on two ports", nest("const server = express();\nconst app = await NestFactory.create(AppModule, new ExpressAdapter(server));\nawait app.init();\nhttp.createServer(server).listen(80);\nhttps.createServer(keys, server).listen(443);\n", "import http from 'http';\nimport https from 'https';\n")),
        ("in a function of a cloud", nest("let server: Handler;\nasync function start() {\n  " + STARTED + "  await app.init();\n  return serverless({ app: app.getHttpAdapter().getInstance() });\n}\nexport const handler = async (event, context, done) => {\n  server = server ?? (await start());\n  return server(event, context, done);\n};\n", "import serverless from '@codegenie/serverless-express';\n")),
        ("in a function that is told the server", nest("const server = express();\nconst start = async (on) => {\n  const app = await NestFactory.create(AppModule, new ExpressAdapter(on));\n  await app.init();\n};\nstart(server).then(() => console.log('up'));\nexport const api = functions.https.onRequest(server);\n", "import * as functions from 'firebase-functions';\n"), "onRequest api"),
        ("where a request comes in", nest("let app;\nexport default async (req, res) => {\n  if (!app) {\n    app = await NestFactory.create(AppModule);\n    await app.init();\n  }\n  const server = app.getHttpAdapter().getInstance();\n  return server(req, res);\n};\n")),
        ("in a class", nest("export class Server {\n  private server: Express;\n  async start() {\n    " + STARTED + "    this.server = app.getHttpAdapter().getInstance();\n    this.server.disable('x-powered-by');\n    await app.listen(3000);\n  }\n}\nnew Server().start();\n")),
        ("beside other instances and adapters", nest(STARTED + "const board = new ExpressAdapter();\nboard.setBasePath('/queues');\ncreateBullBoard({ queues: queues.map((queue) => new BullMQAdapter(queue)), serverAdapter: board });\napp.use('/queues', board.getRouter());\nawait app.listen(3000);\n")
         | {"src/cache.ts": "export class Cache {\n  constructor(private redis: RedisService) {}\n  all() { return read(this.redis.getInstance(), Config.getInstance()); }\n}\nexport const pay = { useFactory: (client) => new PayAdapter(client) };\n"}),
        ("at the root of another server", nest("const site = express();\n" + STARTED + "await app.init();\nsite.get('/', home);\nsite.use('/', app.getHttpAdapter().getInstance());\nsite.listen(3000);\n"), "GET /"))},
    **{f"routing-controllers, {how}": (PLAIN | {"src/main.ts": f"import express from 'express';\nimport {{ createExpressServer, useExpressServer }} from 'routing-controllers';\n{main}"}, [found]) for how, main, found in (
        ("whose server is made", "const app = createExpressServer({ controllers: [OrdersController] });\napp.listen(3000);\n", "GET /orders/:id"),
        ("whose server is told", "export class App {\n  app = express();\n  constructor() { useExpressServer(this.app, { controllers: [OrdersController] }); }\n}\nnew App().app.listen(3000);\n", "GET /orders/:id"),
        ("whose server is told a prefix", "const app = express();\nuseExpressServer(app, { routePrefix: '/api', controllers: [OrdersController] });\napp.listen(3000);\n", "GET /api/orders/:id"),
        ("whose prefix stands behind other settings", "const base = { routePrefix: '/v2' };\ncreateExpressServer({ ...base, routePrefix: '/api', controllers: [OrdersController] }).listen(3000);\n", "GET /api/orders/:id"))},
    **{f"{made} hung up in its own file {how}": ({"package.json": EXPRESS, "app.js": f"{APP}const inner = {made};\ninner.get('/list', list);\nconst other = express.Router();\n{line}\napp.listen(3000);\n"}, found) for made in ("express()", "express.Router()") for how, line, found in (
        ("in a list", "app.use('/shop', [guard, inner]);", ["GET /shop/list"]), ("in a list alone", "app.use('/shop', [inner]);", ["GET /shop/list"]), ("behind a guard, in a list", "app.use('/shop', guard, [inner]);", ["GET /shop/list"]),
        ("in a list, under two addresses", "app.use(['/a', '/b'], [guard, inner]);", ["GET /a/list", "GET /b/list"]), ("before another router", "app.use('/shop', inner, other);", ["GET /shop/list"]))},
    "a second router of the same name": (
        {"package.json": EXPRESS, "app.js": APP + "const admin = express.Router();\nadmin.get('/stats', list);\nfunction addOpen(admin) {\n  admin.get('/open', list);\n}\naddOpen(app);\napp.use('/admin', admin);\n"},
        ["GET /admin/stats", "GET /open"]),
    "a second router of the same name in Python": (
        {"app.py": "from fastapi import APIRouter, FastAPI\napp = FastAPI()\nadmin = APIRouter(prefix='/admin')\n@admin.get('/stats')\ndef stats(): ...\ndef add_open(admin):\n    @admin.get('/open')\n    def opened(): ...\nadd_open(app)\napp.include_router(admin)\n"},
        ["GET /admin/stats", "GET /open"]),
    "an application among several names of one statement": (
        {"package.json": EXPRESS, "app.js": "const express = require('express'), app = express(),\n  routes = require('./routes');\napp.use('/api', routes);\napp.listen(3000);\n", "routes.js": ROUTER}, ["GET /api/list"]),
    "a guard that the project's function makes": (
        {"package.json": EXPRESS, "app.js": APP + "const { role, plan } = require('./guards');\napp.use(role('admin'), require('./a'));\napp.use(plan('paid'), require('./b'));\n", "a.js": ROUTER, "b.js": ROUTER.replace("list'", "bills'"),
         "guards.js": "exports.role = (name) => (req, res, next) => {\n  if (!req.user) return next(new ApiError(401, 'Please authenticate'));\n  next();\n};\nexports.plan = (name) => (req, res, next) => req.user ? next() : res.status(402).send('Pay first');\n"},
        ["GET /list", "GET /bills"]),
    "a list of addresses, one of them in a name": (
        {"package.json": EXPRESS, "app.js": APP + "const base = process.env.BASE, old = '/v1';\napp.use([base, old, '/v2'], require('./a'));\napp.use([guard, (req, res, next) => next()], require('./b'));\n", "a.js": ROUTER, "b.js": ROUTER.replace("list'", "bills'")},
        ["GET /${base}/list", "GET /v1/list", "GET /v2/list", "GET /bills"]),
    "an address that a list joins": (
        {"package.json": EXPRESS, "app.js": APP + "const base = '/api';\napp.use([base, '/shop'].concat(), require('./a'));\n", "a.js": ROUTER}, ["GET /api/shop/list"]),
    "Hono's router whose routes hang on the call that makes it": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nimport orders from './orders';\nimport users from './users';\nconst app = new Hono().basePath('/api');\nconst routes = app.route('/orders', orders).route('/users', users);\nexport type AppType = typeof routes;\nexport default app;\n",
         "orders.ts": "import { Hono } from 'hono';\nconst app = new Hono()\n  .get('/', (c) => c.json([]))\n  .get('/:id', (c) => c.json({}));\nexport default app;\n", "users.ts": "import { Hono } from 'hono';\nexport default new Hono<{ Variables: Env }>().get('/me', (c) => c.json({}));\n"},
        ["GET /api/orders", "GET /api/orders/:id", "GET /api/users/me"]),
    "the namespaces that Flask-RESTX's Api makes": (
        {"app.py": "from flask import Flask\nfrom flask_restx import Api, Resource\napp = Flask(__name__)\napi = Api(app, title='Shop')\nns = api.namespace('todos', description='What is to do')\nadmin = api.namespace('admin', path='/management')\n"
                   "@ns.route('/<int:id>')\nclass Todo(Resource):\n    def get(self, id): ...\n@admin.route('/stats')\nclass Stats(Resource):\n    def get(self): ...\n@api.route('/hello')\nclass Hello(Resource):\n    def get(self): ...\n"},
        ["GET /todos/<int:id>", "GET /management/stats", "GET /hello"]),
    "Flask-RESTX's Api, to which another file gives the application": (
        {"shop/__init__.py": "from flask import Flask\nfrom shop.apis import api\ndef create_app():\n    app = Flask(__name__)\n    api.init_app(app)\n    return app\n", "shop/apis/__init__.py": "from flask_restx import Api\nfrom .cats import api as cats\napi = Api(title='Zoo', prefix='/api/v1')\napi.add_namespace(cats)\n",
         "shop/apis/cats.py": "from flask_restx import Namespace, Resource\napi = Namespace('cats')\n@api.route('/<id>')\nclass Cat(Resource):\n    def get(self, id): ...\n"},
        ["GET /api/v1/cats/<id>"]),
    "applications of Starlette below another": (
        {"app/__init__.py": "", "app/admin.py": "from starlette.applications import Starlette\nfrom starlette.routing import Route\nasync def stats(request): ...\nadmin = Starlette(routes=[Route('/stats', stats)])\n",
         "app/users.py": "from starlette.routing import Route, Router\nasync def me(request): ...\nroutes = [Route('/all', me)]\napp = Router([Route('/me', me)])\n",
         "app/main.py": "from starlette.applications import Starlette\nfrom starlette.routing import Mount, Route\nfrom app import users\nfrom app.admin import admin\nasync def home(request): ...\nroutes = [Route('/', home), Mount('/admin', app=admin), Mount('/users', users.app), Mount('/people', routes=users.routes)]\napp = Starlette(debug=True, routes=routes)\n"},
        ["GET /", "GET /admin/stats", "GET /users/me", "GET /people/all"]),
    "routers that objects keep under one name": (
        {"app/__init__.py": "", "app/orders.py": KEPT, "app/users.py": "from fastapi import APIRouter\nclass Users:\n    router = APIRouter(prefix='/users')\n    @router.get('/me')\n    async def me(): ...\nusers = Users()\n",
         "app/main.py": STATUS + "from app.orders import Orders\nfrom app.users import users\napp.include_router(Orders().router, prefix='/api')\napp.include_router(users.router, prefix='/v1')\n"},
        ["GET /api/orders/{id}", "GET /v1/users/me"]),
    "routers of objects that a class is given": (
        {"package.json": EXPRESS, "server.ts": "import express, { Application } from 'express';\nimport { Orders } from './orders';\nimport { Users } from './users';\nexport class Server {\n  private readonly app: Application = express();\n"
                                              "  constructor(private readonly orders: Orders, private readonly users: Users) {\n    this.app.use('/orders', this.orders.router);\n    this.app.use('/users', this.users.router);\n  }\n  start() { this.app.listen(3000); }\n}\n",
         "orders.ts": "import { Router } from 'express';\nexport class Orders {\n  readonly router = Router();\n  constructor() { this.router.get('/', this.list); }\n  private list = (req, res) => { res.json([]); };\n}\n",
         "users.ts": "import express, { Router } from 'express';\nexport class Users {\n  router: Router;\n  constructor() {\n    this.router = express.Router();\n    this.router.get('/:id', this.one.bind(this));\n  }\n  one(req, res) { res.json({}); }\n}\n"},
        ["GET /orders", "GET /users/:id"]),
    "routers that classes make under one name, and give under others": (
        {"package.json": EXPRESS, "server.ts": "import express from 'express';\nimport { Bills } from './bills';\nimport { Orders } from './orders';\nimport { Users } from './users';\nconst app = express();\napp.use('/orders', new Orders().router);\napp.use('/bills', new Bills().router);\napp.use('/users', new Users().getRouter());\napp.listen(3000);\n",
         "orders.ts": "import { Router } from 'express';\nexport class Orders {\n  router = Router();\n  constructor() { this.router.get('/:id', one); }\n}\n", "bills.ts": "import { Router } from 'express';\nexport class Bills {\n  router: Router;\n  constructor() {\n    const router = Router();\n    router.get('/all', list);\n    this.router = router;\n  }\n}\n",
         "users.ts": "import { Router } from 'express';\nexport class Users {\n  private router = Router();\n  constructor() { this.router.get('/me', one); }\n  getRouter() { return this.router; }\n}\n"},
        ["GET /orders/:id", "GET /bills/all", "GET /users/me"]),
    "applications of two classes that have one name": (
        {"package.json": EXPRESS, **{f"{name}/server.ts": f"import express from 'express';\nexport class Server {{\n  app = express();\n  constructor() {{ this.app.get('/{name}', list); }}\n}}\n" for name in ("orders", "users")},
         "main.ts": "import express from 'express';\nimport { Server } from './orders/server';\nimport { Server as Users } from './users/server';\nconst site = express();\nconst users = new Users();\nsite.use('/v1', new Server().app);\nsite.use('/v2', users.app);\nsite.listen(3000);\n"},
        ["GET /v1/orders", "GET /v2/users"]),
    "an application of a class beside a variable of its name, below a class of a package": ({"package.json": EXPRESS, "main.ts": f"{BESIDE}new Shop().start();\n"}, ["GET /api/orders", "GET /status"]),
    "routers that classes themselves give by getters": (
        {"package.json": EXPRESS, "src/app.ts": "import express from 'express';\nimport { UserRoutes } from './user.routes';\nimport { AppRoutes } from './routes';\nconst app = express();\napp.use(AppRoutes.routes);\napp.listen(3000);\n",
         "src/routes.ts": "import { Router } from 'express';\nimport { UserRoutes } from './user.routes';\nexport class AppRoutes {\n  static get routes(): Router {\n    const router = Router();\n    router.use('/api/users', UserRoutes.routes);\n    return router;\n  }\n}\n",
         "src/user.routes.ts": "import { Router } from 'express';\nexport class UserRoutes {\n  static get routes(): Router {\n    const router = Router();\n    router.get('/:id', one);\n    return router;\n  }\n}\n"}, ["GET /api/users/:id"]),
    "a router of Django that one of two classes makes": (
        {"requirements.txt": "djangorestframework==3.16.0\n", "shop/__init__.py": "", "shop/api.py": "from django.conf import settings\nfrom rest_framework.routers import DefaultRouter, SimpleRouter\nfrom shop.views import Orders\n"
         "router = DefaultRouter() if settings.DEBUG else SimpleRouter()\nrouter.register('orders', Orders)\nurlpatterns = router.urls\n", "shop/views.py": "from rest_framework.viewsets import ModelViewSet\nclass Orders(ModelViewSet): ...\n",
         "shop/settings.py": "ROOT_URLCONF = 'shop.urls'\n", "shop/urls.py": "from django.urls import include, path\nurlpatterns = [path('api/', include('shop.api'))]\n"}, ["ALL /api/orders"]),
    "a router that an object has": (
        {"package.json": EXPRESS, "app.js": APP + "const orders = express.Router();\norders.get('/list', list);\nconst parts = { orders };\napp.use('/orders', parts.orders);\napp.listen(3000);\n"}, ["GET /orders/list"]),
    "a package of Go whose name a function gives its parameter": (
        go("\t_ = r\n\tserver(nil).Start()\n", health="package health\nimport \"github.com/go-chi/chi/v5\"\ntype Service struct{}\nfunc Routes(s *Service) chi.Router {\n\tr := chi.NewRouter()\n\tr.Get(\"/{id}\", s.one)\n\treturn r\n}\nfunc (s *Service) one(w http.ResponseWriter, r *http.Request) {}\n")
        | {"server.go": "package main\nimport (\n\t\"net/http\"\n\t\"shop/health\"\n\t\"github.com/go-chi/chi/v5\"\n)\ntype Server struct{ health *health.Service }\nfunc server(health *health.Service) *Server { return &Server{health: health} }\nfunc (s *Server) Start() error {\n\tr := chi.NewRouter()\n\tr.Mount(\"/health\", health.Routes(s.health))\n\treturn http.ListenAndServe(\":80\", r)\n}\n"},
        ["GET /health/{id}", "command shop"]),
    **{f"Rust, {how}": (AXUM | {"src/main.rs": f"mod orders;\nuse axum::{{routing::get, Router}};\n{outside}async fn main() {{\n{inside}}}\n", "src/orders.rs": ROWS}, [*(f"GET {path}" for path in paths), "command shop"]) for how, paths, outside, inside in (
        ("where an import gives a function another name", ["/orders/{id}"], "use orders::router as build;\n", '    let app = Router::new().nest("/orders", build());\n    axum::serve(listener, app).await.unwrap();\n'),
        ("where a variable hides the name of a module", ["/orders/{id}"], "", '    let orders = orders::router();\n    let app = Router::new().nest("/orders", orders);\n    axum::serve(listener, app).await.unwrap();\n'),
        ("where one router hangs in two places", ["/{id}", "/v1/{id}"], "", '    let part = orders::router();\n    let app = Router::new().merge(part.clone()).nest("/v1", part);\n    axum::serve(listener, app).await.unwrap();\n'),
        ("where the server says its type", ["/orders/{id}"], "", '    let app = Router::new().nest("/orders", orders::router());\n    axum::serve(listener, app.into_make_service_with_connect_info::<SocketAddr>()).await.unwrap();\n'))},
    "Rust, beside crates that hand out all they have": (
        AXUM | {"src/main.rs": "mod orders;\nuse axum::Router;\nuse diesel::prelude::*;\nasync fn main() {\n    let app = Router::new().nest(\"/orders\", orders::router());\n    axum::serve(listener, app).await.unwrap();\n}\n",
                "src/orders.rs": "use axum::{routing::get, Router};\nuse diesel::prelude::*;\nuse shop_core::handlers::*;\npub fn router() -> Router { Router::new().route(\"/{id}\", get(one)) }\n"}, ["GET /orders/{id}", "command shop"]),
    "aiohttp's application below another, and its views": (
        {"app/__init__.py": "", "app/admin.py": "from aiohttp import web\nasync def stats(request): ...\ndef create_admin():\n    admin = web.Application()\n    admin.router.add_get('/stats', stats)\n    return admin\n",
         "app/routes.py": "from aiohttp import web\nasync def index(request): ...\nclass Me(web.View):\n    async def get(self): ...\ndef setup_routes(app):\n    app.router.add_get('/', index)\n    app.router.add_route('*', '/any', index)\n    app.add_routes([web.get('/users', index), web.view('/me', Me)])\n",
         "app/main.py": "from aiohttp import web\nfrom app.admin import create_admin\nfrom app.routes import setup_routes\nasync def init():\n    app = web.Application()\n    setup_routes(app)\n    app.add_subapp('/admin/', create_admin())\n    return app\nweb.run_app(init())\n"},
        ["GET /admin/stats", "GET /", "ALL /any", "GET /users", "GET /me"]),
    "Actix's scope that a function gives back": (
        {"Cargo.toml": '[package]\nname = "shop"\n[dependencies]\nactix-web = "4"\n', "src/main.rs": "mod orders;\nuse actix_web::{web, App, HttpServer};\nasync fn main() -> std::io::Result<()> {\n    HttpServer::new(|| App::new().service(web::scope(\"/v1\").service(orders::all()))).bind(address)?.run().await\n}\n",
         "src/orders.rs": "use actix_web::{web, HttpResponse, Scope};\npub fn all() -> Scope { web::scope(\"/orders\").route(\"/list\", web::get().to(list)) }\nasync fn list() -> HttpResponse { HttpResponse::Ok().finish() }\n"},
        ["GET /v1/orders/list", "command shop"]),
    "an application beside another that loads files": (
        {"package.json": EXPRESS, "mvc/lib/boot.js": "module.exports = (parent, file) => parent.use(require(file));\n", "shop/index.js": PART}, ["GET /list"]),
    "two modules of Python that import each other": (
        {"app.py": "from flask import Flask\nimport blog\nimport tell\napp = Flask(__name__)\napp.register_blueprint(blog.bp, url_prefix='/blog')\n", "blog.py": "from flask import Blueprint\nimport app\nimport tell\nbp = Blueprint('blog', __name__)\n@bp.get('/list')\ndef list(): ...\n",
         "tell.py": "import app\nimport blog\n"}, ["GET /blog/list"]),
    **{f"routers that a file takes from a package without their names, {how}": (
        {"main.py": "from fastapi import FastAPI\nfrom shop import *\napp = FastAPI()\napp.include_router(orders_router, prefix='/orders')\napp.include_router(users_router, prefix='/users')\n", "shop/__init__.py": taken,
         **{f"shop/{name}.py": f"from fastapi import APIRouter\n{name}_router = APIRouter()\n@{name}_router.get('/list')\ndef list(): ...\n" for name in ("orders", "users")}}, ["GET /orders/list", "GET /users/list"])
       for how, taken in (("which names them", "from .orders import orders_router\nfrom .users import users_router\n"), ("which names them neither", "from .orders import *\nfrom .users import *\n"))},
    "an application of a package that another file loads": (
        {"shop/__init__.py": "VERSION = 1\n", "shop/main.py": STATUS + "@app.get('/list')\ndef all(): ...\n", "tell.py": "from importlib import import_module\nprint(import_module('shop').VERSION)\n"}, ["GET /list"]),
}


@pytest.mark.parametrize("case", FOLLOWED)
def test_a_chain_that_the_project_proves_is_followed(tmp_path, case):
    files, expected = FOLLOWED[case]
    write(tmp_path, files)
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert sorted(way.name for way in ways) == sorted(expected) and not [way.name for way in ways if way.unsure] and not any("address" in gap for gap in gaps)


# Where the beginning of an address, or what stands below a call, is known only to the running program: the ways in, those that say so, and the place that the list names.
UNREAD = {
    "a router that nothing hangs up": ({"package.json": EXPRESS, "a.js": ROUTER}, ["GET /list"], ["GET /list"], "a.js:2"),
    "a router under a list of names": ({"package.json": EXPRESS, "app.js": APP + "const base = process.env.BASE;\napp.use([base, process.env.OTHER], require('./a'));\n", "a.js": ROUTER}, ["GET /list"], ["GET /list"], "a.js:2"),
    **{f"an application loaded by {how}": ({"package.json": EXPRESS, "src/app.js": f"{APP}for (const name of names) app.use('/' + name, {load});\napp.listen(3000);\n", "src/parts/orders.js": PART}, ["GET /list"], ["GET /list"], "src/parts/orders.js:3")
       for how, load in (("a folder and a name", "require('./parts/' + name)"), ("a template", "(await import(`./parts/${name}.js`)).default"), ("joined folders", "require(path.join(__dirname, 'parts', name))"),
                         ("the folder of its file", "require(__dirname + '/parts/' + name)"), ("a variable", "require(name)"), ("a function of its own", "require(join(__dirname, 'parts', name))"),
                         ("a folder in a constant", "require(path.join(PARTS, name))"), ("a template of constants", "require(`${PARTS}/${name}`)"), ("a path made whole", "require(path.resolve(name))"),
                         ("an address of a file", "(await import(pathToFileURL(path.join(PARTS, name)))).default"))},
    **{f"Nest inside another server that {how}": (
        {"package.json": NEST, "src/nest.ts": f"import express from 'express';\n{nest}\n", "src/main.ts": f"import express from 'express';\nconst site = express();\n{main}\nsite.listen(3000);\n", "src/orders.controller.ts": ORDERS,
         "src/app.module.ts": "@Module({ controllers: [OrdersController] })\nexport class AppModule {}\n"}, ["GET /orders/:id"], ["GET /orders/:id"], "src/orders.controller.ts:4")
       for how, nest, main in (
           ("another file has", "export const inner = express();\nexport const made = () => NestFactory.create(AppModule, new ExpressAdapter(inner));", "import { inner } from './nest';\nsite.use('/nest', inner);"),
           ("it hands out itself", "export const made = () => NestFactory.create(AppModule);", "const app = await NestFactory.create(AppModule);\nsite.use('/nest', app.getHttpAdapter().getInstance());"),
           ("holds it under a name", "", "const app = await NestFactory.create(AppModule);\nconst inner = app.getHttpAdapter().getInstance();\nsite.use('/nest', inner);"),
           ("a function gives back", "export async function made(): Promise<Express> {\n  const app = await NestFactory.create(AppModule);\n  return app.getHttpAdapter().getInstance();\n}", "import * as nest from './nest';\nsite.use('/nest', await nest.made());"),
           ("a class holds", "export class Made {\n  static server: Express;\n  static async init() {\n    const app = await NestFactory.create(AppModule);\n    Made.server = app.getHttpAdapter().getInstance();\n  }\n}", "import { Made } from './nest';\nawait Made.init();\nsite.use('/nest', Made.server);"),
           ("a function gives back under another name", "export async function made() {\n  return (await NestFactory.create(AppModule)).getHttpAdapter().getInstance();\n}", "import { made as other } from './nest';\nsite.use('/nest', await other());"),
           ("a function without a name gives back", "export default async function () {\n  return (await NestFactory.create(AppModule)).getHttpAdapter().getInstance();\n}", "import other from './nest';\nsite.use('/nest', await other());"),
           ("a class makes", "export class Made {\n  server = express();\n  init = () => NestFactory.create(AppModule, new ExpressAdapter(this.server));\n}", "import { Made } from './nest';\nconst made = new Made();\nawait made.init();\nsite.use('/nest', made.server);"),
           ("a function is told", "", "const made = async (server) => NestFactory.create(AppModule, new ExpressAdapter(server));\nconst inner = express();\nawait made(inner);\nsite.use('/nest', inner);"),
           ("calls it", "", "const inner = express();\nawait NestFactory.create(AppModule, new ExpressAdapter(inner));\nsite.use('/nest', (req, res, next) => inner(req, res, next));"),
           ("an arrow gives back", "export const made = async () => (await NestFactory.create(AppModule)).getHttpAdapter().getInstance()", "import { made } from './nest'\nsite.use('/nest', await made())"),
           ("a promise gives", "export const made = () => NestFactory.create(AppModule).then((app) => app.getHttpAdapter().getInstance());", "import { made } from './nest';\nsite.use('/nest', await made());"),
           ("a function names and gives back", f"export async function made() {{\n  {STARTED}  const inner = app.getHttpAdapter().getInstance();\n  return inner;\n}}", "import { made } from './nest';\nsite.use('/nest', await made());"),
           ("a function makes and gives back", "export async function made() {\n  const inner = express();\n  await NestFactory.create(AppModule, new ExpressAdapter(inner));\n  return inner;\n}", "import { made } from './nest';\nsite.use('/nest', await made());"),
           ("a function gives back in an object", "export async function made() {\n  const inner = express();\n  const app = await NestFactory.create(AppModule, new ExpressAdapter(inner));\n  return { app, server: inner };\n}", "import { made } from './nest';\nconst { server } = await made();\nsite.use('/nest', server);"),
           ("a function in a function gives back", f"export function maker() {{\n  return async function () {{\n    {STARTED}    return app.getHttpAdapter().getInstance();\n  }};\n}}", "import { maker } from './nest';\nsite.use('/nest', await maker()());"),
           ("an application of another file has", f"export async function made() {{\n  {STARTED}  return app;\n}}", "import { made } from './nest';\nconst app = await made();\nsite.use('/nest', app.getHttpAdapter().getInstance());"),
           ("an adapter of another file has", f"export async function made() {{\n  {STARTED}  return app.getHttpAdapter();\n}}", "import { made } from './nest';\nconst nest = await made();\nconst inner = nest.getInstance();\nsite.use('/nest', inner);"),
           ("a new adapter has", "", "const adapter = new ExpressAdapter();\nawait NestFactory.create(AppModule, adapter);\nsite.use('/nest', adapter.getInstance());"),
           ("an adapter of the project's own is told", "class Own extends ExpressAdapter {}", "const inner = express();\nawait NestFactory.create(AppModule, new Own(inner));\nsite.use('/nest', inner);"),
           ("answers by its HTTP server", "", f"{STARTED}site.use('/nest', app.getHttpServer());"),
           ("is handed requests by its HTTP server", f"export async function made() {{\n  {STARTED}  return app.getHttpServer();\n}}", "import { made } from './nest';\nconst inner = await made();\nsite.use('/nest', (req, res) => inner.emit('request', req, res));"),
           ("Fastify registers", "", "const adapter = new FastifyAdapter();\nawait NestFactory.create(AppModule, adapter);\nsite.register(adapter.getInstance(), { prefix: '/nest' });"),
           ("stands in a list", "", f"{STARTED}const inner = app.getHttpAdapter().getInstance();\nsite.use('/nest', [guard, inner]);"),
           ("another class is given in a class", f"export class Made {{\n  server: Express;\n  async init() {{\n    {STARTED}    this.server = app.getHttpAdapter().getInstance();\n  }}\n}}",
            "import { Made } from './nest';\nclass Site {\n  constructor(private made: Made) {}\n  open() {\n    const inner = this.made.server;\n    site.use('/nest', inner);\n  }\n}\nconst made = new Made();\nawait made.init();\nnew Site(made).open();"),
           ("a method gives another class", f"export class Made {{\n  async init() {{\n    {STARTED}    return app.getHttpAdapter().getInstance();\n  }}\n}}",
            "import { Made } from './nest';\nclass Site {\n  constructor(private made: Made) {}\n  async open() {\n    const inner = await this.made.init();\n    site.use('/nest', inner);\n  }\n}\nnew Site(new Made()).open();"),
           ("a third class hands on", f"export class Made {{\n  async init() {{\n    {STARTED}    return app.getHttpAdapter().getInstance();\n  }}\n}}",
            "import { Made } from './nest';\nclass Parts {\n  constructor(private made) {}\n  inner() { return this.made.init(); }\n}\nconst inner = await new Parts(new Made()).inner();\nsite.use('/nest', inner);"),
           ("answers for its listener", f"export async function made() {{\n  {STARTED}  return app.getHttpServer().listeners('request')[0];\n}}", "import { made } from './nest';\nsite.use('/nest', await made());"),
           ("a list has", "", f"const parts = [];\n{STARTED}parts.push(app.getHttpAdapter().getInstance());\nfor (const part of parts) site.use('/nest', part);"),
           ("a name gets later", "", f"let inner: Express;\nlet other;\nasync function start() {{\n  {STARTED}  inner = app.getHttpAdapter().getInstance();\n  other = inner;\n}}\nawait start();\nsite.use('/nest', other);"),
           ("a router has", "", f"{STARTED}const api = express.Router();\napi.use(app.getHttpAdapter().getInstance());\nsite.use('/nest', api);"),
           ("module.exports has", "const inner = express();\nmodule.exports = { inner, made: () => NestFactory.create(AppModule, new ExpressAdapter(inner)) };", "const { inner } = require('./nest');\nsite.use('/nest', inner);"),
           ("is handed out under a name", "const inner = express();\nNestFactory.create(AppModule, new ExpressAdapter(inner));\nexport { inner as nest };", "import { nest } from './nest';\nsite.use('/nest', nest);"),
           ("a member of a class gives", f"export class Made {{\n  server: Express;\n  async init() {{\n    {STARTED}    this.server = app.getHttpAdapter().getInstance();\n  }}\n}}", "import { Made } from './nest';\nconst made = new Made();\nawait made.init();\nconst { server: inner } = made;\nsite.use('/nest', inner);"),
           ("another file hands out later", f"export let inner: Express;\nexport async function start() {{\n  {STARTED}  inner = app.getHttpAdapter().getInstance();\n}}", "import { inner, start } from './nest';\nawait start();\nsite.use('/nest', (req, res) => inner(req, res));"),
           ("a global name has", f"export async function start() {{\n  {STARTED}  global.nest = app.getHttpAdapter().getInstance();\n}}", "import { start } from './nest';\nawait start();\nsite.use('/nest', nest);"),
           ("a method gives that a pattern takes out", f"export class Made {{\n  init = async () => {{\n    {STARTED}    return app.getHttpAdapter().getInstance();\n  }};\n}}\nexport const made = new Made();", "import { made } from './nest';\nconst { init } = made;\nsite.use('/nest', await init());"),
           ("an adapter gives that a pattern takes out", f"export async function made() {{\n  {STARTED}  const {{ httpAdapter: http }} = app.get(HttpAdapterHost);\n  return http.getInstance();\n}}", "import { made } from './nest';\nsite.use('/nest', await made());"),
           ("is given to what makes it", f"export class Made {{\n  async init(site) {{\n    {STARTED}    return app.getHttpAdapter().getInstance();\n  }}\n}}", "import { Made } from './nest';\nsite.use(await new Made().init(site));"),
           ("is a parameter", f"export async function start(router) {{\n  {STARTED}  router.use(app.getHttpAdapter().getInstance());\n}}", "import { start } from './nest';\nconst api = express.Router();\nawait start(api);\nsite.use('/nest', api);"),
           ("is a member of a parameter", f"export async function start(shop) {{\n  {STARTED}  shop.api.use(app.getHttpAdapter().getInstance());\n}}", "import { start } from './nest';\nconst api = express.Router();\nawait start({ api });\nsite.use('/nest', api);"),
           ("a class is given", f"export class Made {{\n  constructor(private router) {{}}\n  async start() {{\n    {STARTED}    this.router.use(app.getHttpAdapter().getInstance());\n  }}\n}}", "import { Made } from './nest';\nconst api = express.Router();\nawait new Made(api).start();\nsite.use('/nest', api);"),
           *((f"hangs in a third one, {how}", "", f"const outer = express();\n{STARTED}outer.use({top}app.getHttpAdapter().getInstance());\n{line}") for how, top, line in (
               ("by an arrow", "", "site.use('/nest', (req, res) => outer(req, res));"), ("in a wrapper", "'/', ", "site.use('/nest', timed(outer));"), ("under a condition", "", "site.use('/nest', process.env.DEMO ? guard : outer);"),
               ("in a list with a name", "", "const all = [guard, outer];\nsite.use('/nest', all);"))))},
    "Nest's prefix under a condition": (nest(STARTED + "if (process.env.API) app.setGlobalPrefix('api');\nawait app.listen(3000);\n"), None, 1, "src/orders.controller.ts:4"),
    "routing-controllers, whose settings have a name": (
        PLAIN | {"src/main.ts": "import { createExpressServer } from 'routing-controllers';\nconst settings = { routePrefix: '/api', controllers: [OrdersController] };\ncreateExpressServer(settings).listen(3000);\n"}, ["GET /orders/:id"], ["GET /orders/:id"], "src/orders.controller.ts:4"),
    "routing-controllers, whose prefix other settings may change": (
        PLAIN | {"src/main.ts": "import { createExpressServer } from 'routing-controllers';\nconst base = { routePrefix: '/v2' };\ncreateExpressServer({ routePrefix: '/api', controllers: [OrdersController], ...base }).listen(3000);\n"}, None, 1, "src/orders.controller.ts:4"),
    "routing-controllers, a server with a prefix beside one without": (
        PLAIN | {"src/main.ts": "import express from 'express';\nimport { useExpressServer } from 'routing-controllers';\nconst app = express();\nuseExpressServer(app, { routePrefix: '/api', controllers: [OrdersController] });\nuseExpressServer(app, { controllers: [HealthController] });\napp.listen(3000);\n",
                 "src/health.controller.ts": PLAIN["src/orders.controller.ts"].replace("Orders", "Health").replace("orders", "health")}, None, 2, "src/health.controller.ts:4"),
    **{f"hapi's plugin, {how}": ({"package.json": EXPRESS.replace("express", "@hapi/hapi"), "app.js": f"const server = require('@hapi/hapi').server({{ port: 3000 }});\nserver.register({call});\nasync function orders(server) {{\n  server.route({{ method: 'GET', path: '/orders', handler: list }});\n}}\n"}, None, 1, "app.js:4")
       for how, call in (("whose settings another file has", "{ plugin: orders }, require('./settings')"), ("whose address other settings may change", "{ plugin: orders }, { routes: { prefix: '/api', ...more } }"))},
    "Fastify's prefix that other settings may change": (
        {"package.json": FASTIFY, "app.js": "const fastify = require('fastify')();\nfastify.register(orders, { prefix: '/api', ...more });\nasync function orders(app) {\n  app.get('/orders', list);\n}\nfastify.listen({ port: 3000 });\n"}, None, 1, "app.js:4"),
    **{f"routing-controllers inside another server, {how}": (PLAIN | {"src/main.ts": f"import express from 'express';\nimport {{ createExpressServer, useExpressServer }} from 'routing-controllers';\nconst site = express();\n{main}site.use('/v1', inner);\nsite.listen(3000);\n"}, ["GET /orders/:id"], ["GET /orders/:id"], "src/orders.controller.ts:4") for how, main in (
        ("made", "const inner = createExpressServer({ controllers: [OrdersController] });\n"), ("told", "const inner = express();\nuseExpressServer(inner, { controllers: [OrdersController] });\n"))},
    **{f"an application that a class has and {how}": ({"package.json": EXPRESS, "parts.ts": PARTS, "app.ts": f"import express from 'express';\nimport {{ Parts }} from './parts';\nconst site = express();\n{main}\nsite.listen(3000);\n"}, ["GET /orders"], ["GET /orders"], "parts.ts:4") for how, main in (
        ("a pattern takes out", "const { app } = new Parts();\nsite.use('/shop', app);"), ("a pattern takes out under a name", "const { app: inner = other }: Parts = new Parts();\nsite.use('/shop', inner);"),
        ("a function takes out", "hang(new Parts());\nfunction hang({ app: inner }) { site.use('/shop', inner); }"), ("a loop takes out", "for (const { app } of [new Parts()]) site.use('/shop', app);"),
        ("a file takes out too often", "const made = new Parts();\n" + "var { app } = made;\n" * 800))},
    **{f"an application that a class has and another file hands out {how}": (
        {"package.json": EXPRESS, "parts.ts": PARTS, "made.ts": f"import {{ Parts }} from './parts';\n{made}\n", "app.ts": "import express from 'express';\nimport { app } from './made';\nconst site = express();\nsite.use('/shop', (req, res) => app(req, res));\nsite.listen(3000);\n"}, ["GET /orders"], ["GET /orders"], "parts.ts:4")
       for how, made in (("later", "export let app: Express;\napp = new Parts().app;"), ("by a pattern", "export const { app } = new Parts();"))},
    "an application that a function of another file takes out of what it is given": (
        {"package.json": EXPRESS, "parts.ts": PARTS, "hang.ts": "export default (site, { app }) => site.use('/shop', app);\n", "app.ts": "import express from 'express';\nimport hang from './hang';\nimport { Parts } from './parts';\nconst site = express();\nhang(site, new Parts());\nsite.listen(3000);\n"}, ["GET /orders"], ["GET /orders"], "parts.ts:4"),
    **{f"an application that is given to an object of a third file, {how}": (
        {"package.json": EXPRESS, "holder.ts": f"export class Holder {{\n  {has}\n}}\nexport const holder = new Holder();\n", "shop.ts": f"import express from 'express';\nimport {{ holder }} from './holder';\nexport function start() {{\n  const inner = express();\n  inner.get('/orders', list);\n  {gives};\n}}\n",
         "app.ts": f"import express from 'express';\nimport {{ holder }} from './holder';\nimport {{ start }} from './shop';\nconst site = express();\nstart();\nsite.use('/shop', {used});\nsite.listen(3000);\n"}, ["GET /orders"], ["GET /orders"], "shop.ts:5")
       for how, has, gives, used in (("which names it", "server;", "holder.server = inner", "holder.server"), ("which has another first", "server = made();", "holder.server = inner", "holder.server"), ("in brackets", "server;", "holder.server = inner", "(holder as any).server"),
                                     ("by a setter", "set server(one) { this.kept = one; }\n  get server() { return this.kept; }", "holder.server = inner", "holder.server"), ("by a method", "server;\n  set(one) { this.server = one; }", "holder.set(inner)", "holder.server"),
                                     ("whose method gives it", "inner;\n  server() { return this.inner; }", "holder.inner = inner", "holder.server()"), ("by the text of its name", "server;", "holder.server = inner", "holder['server']"))},
    "a router of Go that a field holds and a method gives": (
        go('\tr.Mount("/api", health.New().Router())\n', health='package health\nimport "github.com/go-chi/chi/v5"\ntype Handler struct{ router chi.Router }\nfunc New() *Handler {\n\tr := chi.NewRouter()\n\th := &Handler{router: r}\n\tr.Get("/one", h.one)\n\treturn h\n}\nfunc (h *Handler) Router() chi.Router { return h.router }\n'),
        ["GET /one", "command shop"], ["GET /one"], "health/health.go:7"),
    "an application of Python loaded by a name in its text": (
        {"shop/__init__.py": "", "shop/main.py": STATUS + "from importlib import import_module\nfor name in NAMES:\n    app.mount(f'/{name}', import_module(f'shop.parts.{name}').part)\n",
         "shop/parts/orders.py": "from fastapi import FastAPI\npart = FastAPI()\n@part.get('/list')\ndef all(): ...\n"}, ["GET /list"], ["GET /list"], "shop/parts/orders.py:3"),
    "routers that a loop hangs up": (
        {"package.json": EXPRESS, "app.js": APP + "for (const [path, router] of all) app.use(path, router);\n", "a.js": ROUTER}, ["GET /list"], ["GET /list"], "a.js:2"),
    "a router that a container finds": (
        {"package.json": EXPRESS, "app.js": APP + "app.use('/api', container.get('orders').router);\n", "orders.js": "const { Router } = require('express');\nexports.Orders = class {\n  constructor() {\n    this.router = Router();\n    this.router.get('/orders', list);\n  }\n};\n"},
        ["GET /orders"], ["GET /orders"], "orders.js:5"),
    "routers that a class is given in a list": (
        {"package.json": EXPRESS, "app.ts": "import express from 'express';\nexport class App {\n  app = express();\n  constructor(routes: Routes[]) {\n    routes.forEach((route) => {\n      this.app.use('/api', route.router);\n    });\n  }\n}\n",
         "orders.ts": "import { Router } from 'express';\nexport class Orders {\n  router = Router();\n  constructor() { this.router.get('/orders', list); }\n}\n"},
        ["GET /orders"], ["GET /orders"], "app.ts:6"),
    **{f"an address in front that {how}": (
        {"package.json": EXPRESS, "app.js": f"{APP}const path = require('path');\nconst router = require('./a');\n{lines}\n", "a.js": ROUTER, "settings.js": "module.exports = { mount: process.env.MOUNT || other, env: () => ({ base: process.env.BASE }) };\n"}, ["GET /list"], ["GET /list"], "a.js:2")
       for how, lines in (("its settings give", "app.use(require('config').get('base'), router);"), ("a variable holds", "const base = config.get('base');\napp.use(base, router);"), ("a library joins", "app.use(path.posix.join(root, 'v1'), router);"),
                          ("another file holds", "const mount = require('./settings').mount;\napp.use(mount, router);"), ("another file's function gives", "const settings = require('./settings');\nconst { mount } = settings.env();\napp.use(mount, router);"), ("a function of its own gives", "app.use(versioned('bills'), router);\nfunction versioned(name) { return `/v1/${name}`; }"))},
    "one application of two whose prefix is set": (
        {"package.json": NEST, **{f"apps/{name}/src/main.ts": f"const app = await NestFactory.create(Module);\n{line}app.listen(3000);\n" for name, line in (("api", "app.setGlobalPrefix('api');\n"), ("hooks", ""))}, "apps/api/src/orders.controller.ts": ORDERS, "apps/hooks/src/bills.controller.ts": ORDERS.replace("orders", "bills")},
        ["GET /orders/:id", "GET /bills/:id"], 2, "apps/api/src/orders.controller.ts:4"),
    "Axum's routers in a loop": (
        AXUM | {"src/main.rs": "mod orders;\nuse axum::Router;\nasync fn main() {\n    let mut app = Router::new();\n    for (path, router) in all() {\n        app = app.nest(path, router);\n    }\n}\n", "src/orders.rs": ROWS},
        ["GET /{id}", "command shop"], ["GET /{id}"], "src/main.rs:6"),
    "routers that FastAPI takes in a loop": (
        {"shop/__init__.py": "", "shop/main.py": STATUS + "from shop import orders\nfor one in (orders,):\n    app.include_router(one.router, prefix='/api')\n", "shop/orders.py": "from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('/{id}')\ndef one(id): ...\n"},
        ["GET /{id}"], ["GET /{id}"], "shop/main.py:5"),
    "options that a mapping holds": (
        {"shop/__init__.py": "", "shop/main.py": STATUS + "from shop.orders import router\noptions = load()\napp.include_router(router, **options)\n", "shop/orders.py": "from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('/{id}')\ndef one(id): ...\n"},
        ["GET /{id}"], ["GET /{id}"], "shop/orders.py:3"),
    "Nest's prefix from its settings": (
        {**OPENED, "src/main.ts": "app.setGlobalPrefix(config.get('PREFIX'));\n"}, None, 1, "src/orders.controller.ts:4"),
    "Nest's versions in the address": (
        {**OPENED, "src/main.ts": "app.enableVersioning({ type: VersioningType.URI, defaultVersion: '1' });\n"}, ["GET /orders/:id"], ["GET /orders/:id"], "src/orders.controller.ts:4"),
    "an application that a package hangs below an address": (
        {"package.json": '{"dependencies": {"koa": "3", "@koa/router": "14", "koa-mount": "4"}}', "server/web.ts": "import Koa from 'koa';\nimport mount from 'koa-mount';\nimport orders from './orders';\nconst app = new Koa();\napp.use(mount('/orders', orders));\napp.listen(3000);\n",
         "server/orders/index.ts": "import Koa from 'koa';\nimport Router from '@koa/router';\nconst app = new Koa();\nconst router = new Router();\nrouter.get('/all', async (ctx) => {\n  ctx.body = [];\n});\napp.use(router.routes());\nexport default app;\n"},
        ["GET /all"], ["GET /all"], "server/orders/index.ts:5"),
    "decorators of the project's own": (
        {**OPENED, "src/main.ts": "const app = await NestFactory.create(AppModule);\n", "src/orders.controller.ts": ORDERS.replace("@nestjs/common", "@shop/decorators")}, ["GET /orders/:id"], ["GET /orders/:id"], "src/orders.controller.ts:4"),
    "a controller of Nest that no module lists": (
        {**OPENED, "src/main.ts": "const app = await NestFactory.create(AppModule);\n", "src/old.controller.ts": ORDERS.replace("Orders", "Old").replace("orders", "old")}, ["GET /orders/:id", "GET /old/:id"], ["GET /old/:id"], "src/old.controller.ts:4"),
    "a procedure of tRPC, whose routers are not followed": (
        {"api/orders.ts": "export const getOrderRoute = publicProcedure.query(one);\n", "api/index.ts": "export const app = router({ orders: router({ get: getOrderRoute }) });\n"}, ["procedure getOrderRoute"], ["procedure getOrderRoute"], "api/orders.ts:1"),
    "a part of a page, which others hand out": (
        {"package.json": '{"dependencies": {"next": "16"}}', "packages/pay/pages/setup/_getServerSideProps.ts": "export const getServerSideProps = async (ctx) => ({ props: {} });\n"}, None, 1, "packages/pay/pages/setup/_getServerSideProps.ts:1"),
    "a router that a function in a function is given": (
        go('\tr.Mount("/api", health.Routes())\n\thttp.ListenAndServe(":3000", r)\n', health='package health\nimport "github.com/go-chi/chi/v5"\nfunc Routes() chi.Router {\n\tr := chi.NewRouter()\n\tadd := func(r chi.Router) {\n\t\tr.Get("/runs", list)\n\t}\n'
           '\tr.Route("/repos", func(r chi.Router) {\n\t\tadd(r)\n\t})\n\treturn r\n}\n'), ["GET /runs", "command shop"], ["GET /runs"], "health/health.go:6"),
    "Nest's modules under addresses of their own": (
        {"package.json": NEST, "src/main.ts": "bootstrap();\n", "src/app.module.ts": "@Module({ imports: [RouterModule.register([{ path: 'admin', module: OrdersModule }])] })\nexport class AppModule {}\n", "src/orders.controller.ts": ORDERS},
        ["GET /orders/:id"], ["GET /orders/:id"], "src/orders.controller.ts:4"),
    "Fastify's folders": (
        {"package.json": FASTIFY, "app.js": "const AutoLoad = require('@fastify/autoload');\nmodule.exports = async (fastify, opts) => {\n  fastify.register(AutoLoad, { dir: path.join(__dirname, 'routes') });\n};\n", "routes/example/index.js": "module.exports = async (fastify) => {\n  fastify.get('/', list);\n};\n"},
        ["GET /"], ["GET /"], "routes/example/index.js:2"),
    "a router that a field holds": (
        CHI | {"main.go": 'package main\nfunc main() {\n\tserve(events)\n}\nfunc serve(e *Event) {\n\te.Router.Get("/files", list)\n}\n'}, ["GET /files", "command shop"], ["GET /files"], "main.go:6"),
    "an application of Hono that nobody takes": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nconst app = new Hono();\napp.get('/health', ok);\nexport default app;\n", "orders.ts": BOOKS}, ["GET /health", "GET /open"], ["GET /open"], "orders.ts:3"),
    "a router of Hono beside the one that is served": (
        {"package.json": HONO, "index.ts": "import { serve } from '@hono/node-server';\nimport { Hono } from 'hono';\nconst app = new Hono();\nconst v2 = new Hono().basePath('/v2');\nv2.get('/orders', list);\napp.get('/orders', list);\nserve(app);\n"},
        ["GET /v2/orders", "GET /orders"], ["GET /v2/orders"], "index.ts:5"),
    "a route that Hono gets after its router was hung up": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nconst app = new Hono();\nconst api = new Hono();\napi.get('/list', list);\napp.route('/api', api);\napi.get('/late', list);\nexport default app;\n"}, ["GET /api/list", "GET /api/late"], ["GET /api/late"], "index.ts:6"),
    "a module of Nest that no other imports": (
        {**OPENED, "src/main.ts": f"{STARTED}await app.listen(3000);\n", "src/old.controller.ts": ORDERS.replace("orders", "old").replace("Orders", "Old"),
         "src/old.module.ts": "import { OldController } from './old.controller';\n@Module({ controllers: [OldController] })\nexport class OldModule {}\n"}, ["GET /orders/:id", "GET /old/:id"], ["GET /old/:id"], "src/old.controller.ts:4"),
    "a plugin of Fastify that says itself whether an address counts": (
        {"package.json": FASTIFY, "server.js": "import Fastify from 'fastify';\nimport health from './health.js';\nconst app = Fastify();\napp.register(health, { prefix: '/ops' });\napp.listen({ port: 3000 });\n",
         "health.js": "import fp from 'fastify-plugin';\nexport default fp(async (fastify) => {\n  fastify.get('/health', ok);\n}, { encapsulate: true });\n"}, None, 1, "health.js:3"),
    **{f"one of two routers of Python, {how}": (
        {"main.py": f"from fastapi import FastAPI\nfrom new import router as new\nfrom old import router as old\n{chosen}app = FastAPI()\napp.include_router({given}, prefix='/shop')\n", **{f"{name}.py": f"from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('/{name}')\ndef all(): ...\n" for name in ("new", "old")}},
        ["GET /new", "GET /old"], ["GET /new", "GET /old"], f"main.py:{line}") for how, chosen, given, line in (("chosen by a setting", "chosen = old if LEGACY else new\n", "chosen", 6), ("chosen in the call", "", "old if LEGACY else new", 5))},
    "a router that takes the place of another": (
        {"package.json": HONO, "app.ts": "import { Hono } from 'hono';\nconst app = new Hono();\nlet admin = new Hono();\nif (process.env.LOCKED) admin = new Hono().use(requireUser);\nadmin.get('/stats', list);\napp.route('/admin', admin);\nexport default app;\n"}, None, 1, "app.ts:5"),
    "a router that a list or a loop holds": (
        {"package.json": EXPRESS, "app.js": APP + "const [first] = [express.Router()];\nfirst.get('/first', (req, res) => res.json([]));\napp.use('/api', first);\nfor (const router of [app]) router.get('/second', list);\n"}, None, 2, "app.js:4"),
    "routers that objects hold": (
        {"package.json": EXPRESS, "app.js": APP + "const all = { orders: express.Router() };\nall.orders.get('/all', list);\napp.use('/orders', all.orders);\napp.use('/bills', require('./bills').router);\n",
         "bills.js": "exports.router = require('express').Router();\nexports.router.get('/all', list);\n"}, ["GET /orders/all"], ["GET /orders/all"], "app.js:6"),
    "one of two objects, as a setting says": (
        {"package.json": EXPRESS, "app.js": APP + "const { Orders, Users } = require('./parts');\nlet part = new Orders();\nif (process.env.USERS) part = new Users();\napp.use('/part', part.router);\napp.use('/users', new Users().router);\n",
         "parts.js": "const { Router } = require('express');\n" + "".join(f"exports.{name} = class {name} {{\n  constructor() {{\n    this.router = Router();\n    this.router.get('/{path}', list);\n  }}\n}};\n" for name, path in (("Orders", "all"), ("Users", "me")))},
        None, 2, "parts.js:5"),
    "an object that a function is given": (
        {"app/__init__.py": "", "app/orders.py": KEPT, "app/users.py": KEPT.replace('Orders', 'Users').replace('orders', 'users'),
         "app/main.py": STATUS + "from app.orders import Orders\nfrom app.users import Users\ndef hang(app, part):\n    app.include_router(part.router, prefix='/api')\nhang(app, Orders())\napp.include_router(Users().router, prefix='/api')\n"}, None, 2, "app/orders.py:5"),
    "a router of Django that no table has": (
        {"requirements.txt": "djangorestframework==3.16.0\n", "shop/__init__.py": "", "shop/settings.py": "ROOT_URLCONF = 'shop.urls'\n", "shop/api.py": "from django.urls import path\nfrom rest_framework.routers import DefaultRouter\nrouter = DefaultRouter()\nrouter.register('orders', Orders)\nurlpatterns = [path('health', health)]\n",
         "shop/urls.py": "from django.urls import include, path\nurlpatterns = [path('api/', include('shop.api'))]\n"}, None, 1, "shop/api.py:4"),
    **{f"a router that {how}": ({"package.json": EXPRESS, "app.js": f"{APP}{text}app.use('/api', {hung});\napp.listen(3000);\n"}, [name], [name], f"app.js:{line}") for how, text, hung, name, line in (
        ("a function gives", "const parts = make();\nparts.get('/list', list);\n", "parts", "GET /api/list", 4), ("a function called so gives at once", "const parts = partsRouter().get('/list', admin.list);\n", "parts", "GET /list", 3),
        ("stands in a list", "const parts = [express.Router()];\nparts[0].get('/list', list);\n", "parts[0]", "GET /list", 4), ("an object holds that a function gives", "const parts = make();\nparts.staff.get('/list', check, admin.list);\n", "parts.staff", "GET /list", 4),
        ("a method gives", "const parts = new Parts();\nparts.part('a').get('/list', list.bind(admin));\n", "parts.part('a')", "GET /list", 4))},
    "a router of another file that a function gives": ({"package.json": EXPRESS, "app.js": f"{APP}app.use('/api', require('./parts'));\napp.listen(3000);\n", "parts.js": "const make = require('./make');\nconst parts = make();\nparts.get('/list', list);\nmodule.exports = parts;\n"}, [], [], "app.js:3"),
    "a router that a function of the project may hang up": (
        {"package.json": EXPRESS, "app.js": APP + "const { mount } = require('hang-up');\nconst router = require('./a');\nmount(app, '/api', router);\n", "a.js": ROUTER}, ["GET /list"], ["GET /list"], "a.js:2"),
    "an application that another program changes the address for": (
        {"package.json": EXPRESS, "app.js": APP + "app.get('/list', list);\nconst server = http.createServer((req, res) => {\n  req.url = req.url.replace('/api', '');\n  app(req, res);\n});\nserver.listen(3000);\n"}, ["GET /list"], ["GET /list"], "app.js:3"),
    "a namespace that a class keeps under another name": (
        {"app/__init__.py": "from flask import Flask\nfrom flask_restx import Api\nfrom .users import api as users\napp = Flask(__name__)\napi = Api(app)\napi.add_namespace(users, path='/user')\n", "app/dto.py": "from flask_restx import Namespace\nclass UserDto:\n    api = Namespace('user')\n",
         "app/users.py": "from flask_restx import Resource\nfrom .dto import UserDto\napi = UserDto.api\n@api.route('/<id>')\nclass User(Resource):\n    def get(self, id): ...\n"}, None, 1, "app/users.py:4"),
    **{f"Rust, {how}": (AXUM | {"src/main.rs": f"mod orders;\nuse axum::Router;\n{outside}async fn main() {{\n{inside}    axum::serve(listener, app).await.unwrap();\n}}\n", "src/orders.rs": ROWS}, None, 1, "src/orders.rs:2") for how, outside, inside in (
        ("a function of another crate", "", "    let app = Router::new().merge(shop_core::with_prefix(orders::router()));\n"),
        ("a function without a name", "", '    let make = || orders::router();\n    let app = Router::new().nest("/api", make());\n'),
        ("a macro of the project", 'macro_rules! api { ($at:expr, $part:expr) => { Router::new().nest(concat!("/api", $at), $part) } }\n', '    let app = api!("/orders", orders::router());\n'),
        ("one of several values", "", '    let (part, _guard) = (orders::router(), 1);\n    let app = Router::new().nest("/orders", part);\n'),
        ("a list that is folded", "fn parts() -> Vec<(&'static str, Router)> { vec![(\"/orders\", orders::router())] }\n", "    let app = parts().into_iter().fold(Router::new(), |app, (at, part)| app.nest(at, part));\n"),
        ("a method that every router is given", 'trait Under { fn under_api(self) -> Router; }\nimpl Under for Router { fn under_api(self) -> Router { Router::new().nest("/api", self) } }\n', "    let app = orders::router().under_api();\n"),
        ("a function that takes the one that makes it", 'fn build(make: fn() -> Router) -> Router { Router::new().nest("/api", make()) }\n', "    let app = build(orders::router);\n"),
        ("a router that a condition puts below another", "", '    let mut app = Router::new();\n    app = app.nest("/orders", orders::router());\n    if admin() { app = Router::new().nest("/api", app); }\n'))},
}


@pytest.mark.parametrize("case", UNREAD)
def test_a_chain_that_only_the_running_program_knows_is_named(tmp_path, case):
    files, expected, unsure, place = UNREAD[case]
    write(tmp_path, files)
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    marked = [way.name for way in ways if way.unsure]
    assert (expected is None or sorted(way.name for way in ways) == sorted(expected)) and (len(marked) if isinstance(unsure, int) else marked) == unsure
    assert any(place in gap and ("may lack the beginning of the address" in gap or "was not found" in gap) for gap in gaps)


SHOP = "import express from 'express';\nexport class Shop {\n  constructor() {\n    this.app = express();\n    this.app.get('/health', ok);\n  }\n}\nexport default Shop;\n"
OTHER = "class Other {\n  constructor() {\n    this.app = express();\n    this.app.get('/status', ok);\n  }\n}\n"
WRAPS = "  constructor() {\n    super();\n    const app = express();\n    app.use('/v1', this.app);\n    this.app = app;\n  }\n"
PY_SHOP = "from fastapi import FastAPI\nclass Shop:\n    def __init__(self):\n        self.app = FastAPI()\n        self.app.add_api_route('/health', ok, methods=['GET'])\n"
PY_OTHER = "class Other:\n    def __init__(self):\n        self.app = FastAPI()\n"


@pytest.mark.parametrize("body,right", [("  constructor() {\n    super();\n    const app = this.app;\n    app.get('/items', list);\n  }\n", ["GET /api/health", "GET /api/items"]),
                                        ("  add(app = this.app) { app.get('/items', list); }\n", ["GET /api/health", "GET /api/items"]), (WRAPS, ["GET /api/v1/health"])])
@pytest.mark.parametrize("line,above", [("import { Shop } from './shop';", "Shop"), ("import { Shop as Base } from './shop';", "Base"), ("import Base from './shop';", "Base"), ("import * as lib from './shop';", "lib.Shop"),
                                        ("const Base = require('./shop').Shop;", "Base"), ("import { Shop } from './shop';\nconst Base = Shop;", "Base"), ("import { Shop } from './shop';\nimport { logged } from 'log';", "logged(Shop)"),
                                        ("import { Shop } from './shop';", "(Shop as any)"), ("import { Shop } from '@/shop';", "Shop"), ("import { Shop } from './shop';\nglobalThis.Shop = Shop;", "globalThis.Shop")])
def test_a_route_of_a_class_that_another_extends_keeps_its_prefix_or_a_mark(tmp_path, line, above, body, right):
    write(tmp_path, {"package.json": EXPRESS, "src/shop.ts": SHOP, "src/orders.ts": f"import express from 'express';\n{line}\nexport class Orders extends {above} {{\n{body}}}\n",
                     "src/main.ts": "import express from 'express';\nimport { Orders } from './orders';\nconst site = express();\nsite.use('/api', new Orders().app);\nsite.listen(3000);\n"})
    ways = forge.adopt_ways.find(tmp_path)[1]
    assert len(ways) == len(right) and {way.name for way in ways if not way.unsure} <= set(right)


@pytest.mark.parametrize("body", ["        app = self.app\n        app.add_api_route('/items', list, methods=['GET'])\n", "        root = FastAPI()\n        root.mount('/v1', self.app)\n        self.app = root\n"])
@pytest.mark.parametrize("line,above", [("from core.shop import Shop", "Shop"), ("from core.shop import Shop as Base", "Base"), ("from core import shop", "shop.Shop"), ("from core.shop import Shop\nBase = Shop", "Base"),
                                        ("from core.shop import Shop\nfrom log import logged", "logged(Shop)"), ("from typing import Generic, TypeVar\nfrom core.shop import Shop\nT = TypeVar('T')", "Generic[T], Shop")])
def test_a_route_of_a_class_of_python_that_another_extends_keeps_its_prefix_or_a_mark(tmp_path, line, above, body):
    write(tmp_path, {"core/__init__.py": "", "core/shop.py": PY_SHOP, "core/orders.py": f"from fastapi import FastAPI\n{line}\nclass Orders({above}):\n    def __init__(self):\n        super().__init__()\n{body}",
                     "main.py": "from fastapi import FastAPI\nfrom core.orders import Orders\nsite = FastAPI()\nsite.mount('/api', Orders().app)\n"})
    ways = forge.adopt_ways.find(tmp_path)[1]
    assert ways and {way.name for way in ways if not way.unsure} <= {"GET /api/items", "GET /api/v1/health" if "/v1" in body else "GET /api/health"}


@pytest.mark.parametrize("types", ["<T extends Record<string, unknown>>", "<T = Map<string, Set<string>>>", "<T extends () => void>", "<T extends { id: string }>", "[T]", "[T: dict[str, list[int]], *Ts]"])
def test_a_class_with_types_of_its_own_keeps_what_it_extends(tmp_path, types):
    if types.startswith("["):
        write(tmp_path, {"shop.py": PY_SHOP, "main.py": f"from fastapi import FastAPI\nfrom shop import Shop\nclass Orders{types}(Shop):\n    def __init__(self, own=False):\n        super().__init__()\n        if own:\n            self.app = FastAPI()\nsite = FastAPI()\nsite.mount('/api', Orders().app)\n"})
    else:
        write(tmp_path, {"package.json": EXPRESS, "src/shop.ts": SHOP, "src/orders.ts": f"import express from 'express';\nimport {{ Shop }} from './shop';\nexport class Orders{types} extends Shop {{\n{WRAPS}}}\n",
                         "src/main.ts": "import express from 'express';\nimport { Orders } from './orders';\nconst site = express();\nsite.use('/api', new Orders().app);\nsite.listen(3000);\n"})
    [way] = forge.adopt_ways.find(tmp_path)[1]
    assert way.unsure or way.name == ("GET /api/health" if types.startswith("[") else "GET /api/v1/health")


@pytest.mark.parametrize("text", [
    "const make = () => new Shop();\nsite.use('/api', make().app);\n", "function make() {\n  return new Shop();\n}\nconst made = make();\nsite.use('/api', made.app);\n", "class Shops { static make() { return new Shop(); } }\nsite.use('/api', Shops.make().app);\n",
    "function hang(one) { site.use('/api', one.app); }\nhang(new Shop());\n", "const shops = [new Shop()];\nsite.use('/api', shops[0].app);\n", f"{OTHER}const one = live ? new Shop() : new Other();\nsite.use('/api', one.app);\n",
    f"{OTHER}const one = new Other();\none.app = new Shop().app;\nsite.use('/api', one.app);\n", f"{OTHER}const shop = Object.assign(new Other(), new Shop());\nsite.use('/api', shop.app);\n",
    "class Wrap {\n  constructor(private app) {}\n  start() { site.use('/api', this.app); }\n}\nnew Wrap(new Shop().app).start();\n", "class Wrap {\n  app = null;\n  start() { site.use('/api', this.app); }\n}\nconst wrap = new Wrap();\nwrap.app = new Shop().app;\nwrap.start();\n",
    "class Wrap {\n  app = express();\n  constructor(shop) { Object.assign(this, shop); }\n  start() { site.use('/api', this.app); }\n}\nnew Wrap(new Shop()).start();\n",
    "class Wrap {\n  app = express();\n  start(shop) { shop.on('ready', function () { site.use('/api', this.app); }); }\n}\nnew Wrap().start(new Shop());\n",
    *(f"class Wrap {{\n  app = express();\n  start() {{ return {{ app: new Shop().app, {hang} {{ site.use('/api', this.app); }} }}; }}\n}}\nnew Wrap().start().hang();\n" for hang in ("hang()", "'hang'()", "hang(): void | Error")),
    "import { made } from './made';\nsite.use('/api', made.app);\n"])
def test_an_application_of_a_class_that_comes_by_a_way_not_read_is_marked(tmp_path, text):
    write(tmp_path, {"package.json": EXPRESS, "src/shop.ts": SHOP, "src/made.ts": f"import express from 'express';\nimport {{ Shop }} from './shop';\n{OTHER}export const made = new Shop();\nexport const other = new Other();\n",
                     "src/main.ts": f"import express from 'express';\nimport {{ Shop }} from './shop';\nconst site = express();\n{text}site.listen(3000);\n"})
    assert "GET /health" not in {way.name for way in forge.adopt_ways.find(tmp_path)[1] if not way.unsure}


@pytest.mark.parametrize("text", [
    f"{BESIDE}class Admin {{\n  app = express();\n  start() {{\n    this.app.get('/users', list);\n    this.app.listen(3001);\n  }}\n}}\nnew Shop().start();\nnew Admin().start();\n",
    "import express from 'express';\nimport { Shop } from './shop';\nclass Site {\n  constructor() {\n    this.app = express();\n    this.app.get('/status', ok);\n    const shop = { ...new Shop() };\n    this.app.use('/api', shop.app);\n    this.app.listen(3000);\n  }\n}\nnew Site();\n"])
def test_an_application_by_the_name_of_that_on_which_it_hangs_moves_none_of_its_routes(tmp_path, text):
    write(tmp_path, {"package.json": EXPRESS, "src/main.ts": text} | ({"src/shop.ts": SHOP} if "./shop" in text else {}))
    assert not {way.name for way in forge.adopt_ways.find(tmp_path)[1] if not way.unsure} - {"GET /status", "GET /users", "GET /api/orders", "GET /api/health"}


@pytest.mark.parametrize("text", [
    "def make():\n    return Shop()\nsite.mount('/api', make().app)\n", "site.mount('/api', getattr(Shop(), 'app'))\n", "site.mount('/api', getattr(\n    Shop(),\n    'app',\n    None,\n))\n", f"{PY_OTHER}def hang(one: Other):\n    site.mount('/api', one.app)\nhang(Shop())\n",
    f"{PY_OTHER}    def hang(self):\n        site.mount('/api', self.app)\nclass Both(Shop, Other): ...\nBoth().hang()\n",
    "from types import SimpleNamespace\nkept = SimpleNamespace(shop=Shop().app)\nfirst = kept.shop\nsite.mount('/api', first)\n"])
def test_an_application_of_a_class_of_python_that_comes_by_a_way_not_read_is_marked(tmp_path, text):
    write(tmp_path, {"core/__init__.py": "", "core/shop.py": PY_SHOP, "main.py": f"from fastapi import FastAPI\nfrom core.shop import Shop\nsite = FastAPI()\n{text}"})
    assert "GET /health" not in {way.name for way in forge.adopt_ways.find(tmp_path)[1] if not way.unsure}


TWO = "class Users {\n  router = express();\n  admin = express();\n  constructor() {\n    this.router.get('/me', one);\n    this.admin.get('/stats', list);\n  }\n}\n"
MADE = "function make() {\n  const router = express();\n  const admin = express();\n  router.get('/me', one);\n  admin.get('/stats', list);\n  return { router, admin };\n}\n"
APART = {f"src/{name.lower()}.ts": f"import express from 'express';\nexport class {name} {{\n  app = express();\n  constructor() {{ this.app.get('/{path}', one); }}\n}}\n" for name, path in (("Users", "me"), ("Admin", "stats"))}
BOTH = "import { Users } from './users';\nimport { Admin } from './admin';\n"
SITE = "class Site {\n  app = express();\n%s    this.app.use('/users', this.kept.app);\n    this.app.use('/admin', kept.app);\n    this.app.listen(3000);\n  }\n}\n"


@pytest.mark.parametrize("text,certain", [
    (f"{TWO}const users = new Users();\nsite.use('/users', users.router);\nsite.use('/admin', users.admin);\n", []), (f"{TWO}const users = new Users();\nsite.use('/users', users.router);\nusers.admin.listen(3001);\n", ["GET /users/me"]),
    (f"{MADE}site.use('/users', make().router);\nsite.use('/admin', make().admin);\n", []),
    (TWO.replace("    this.router.get('/me', one);\n", "") + "class Shop {\n  constructor() {\n    const users = new Users();\n    this.router = users.admin;\n  }\n}\nconst shop = new Shop();\nsite.use('/admin', shop.router);\n", []),
    (BOTH + SITE % "  kept = new Users();\n  start() {\n    const kept = new Admin();\n" + "new Site().start();\n", ["GET /admin/stats", "GET /users/me"]),
    (BOTH + SITE % "  constructor(private kept: Users) {}\n  start(kept: Admin) {\n" + "new Site(new Users()).start(new Admin());\n", ["GET /users/me"]),
    (f"{BOTH}class Site {{\n  app = new Admin().app;\n  start() {{\n    const self = new Users();\n    site.use('/users', self.app);\n    site.use('/admin', this.app);\n  }}\n}}\nnew Site().start();\n", []),
    (f"{MADE.replace('return', 'const users =')}  const staff = {{ router: admin, hang() {{ site.use('/admin', this.router); }} }};\n  staff.hang();\n  site.use('/users', users.router);\n}}\nmake();\n".replace("};\n}\n", "};\n", 1), []),
    ("const users = express();\nusers.get('/me', one);\nconst kept = wrap(users);\nsite.use('/users', kept);\n", [])])
def test_a_router_takes_no_address_of_another_that_a_member_of_its_name_has(tmp_path, text, certain):
    write(tmp_path, {"package.json": EXPRESS, "src/main.ts": f"import express from 'express';\nimport {{ wrap }} from 'wrap';\nconst site = express();\n{text}site.listen(3000);\n"} | (APART if BOTH in text else {}))
    ways = forge.adopt_ways.find(tmp_path)[1]
    assert ways and sorted(way.name for way in ways if not way.unsure) == certain


@pytest.mark.parametrize("kind,hangs", [("APIRouter", "site.include_router(users.router, prefix='/users')\nsite.include_router(users.admin, prefix='/admin')\n"), ("FastAPI", "site.mount('/users', users.router)\nsite.mount('/admin', users.admin)\n")])
def test_a_router_of_python_takes_no_address_of_another_of_its_class(tmp_path, kind, hangs):
    write(tmp_path, {"requirements.txt": "fastapi==0.115.0\n", "main.py": f"from fastapi import APIRouter, FastAPI\nclass Users:\n    def __init__(self):\n        self.router = {kind}()\n        self.admin = {kind}()\n        self.router.add_api_route('/me', one, methods=['GET'])\n"
                     f"        self.admin.add_api_route('/stats', list, methods=['GET'])\nsite = FastAPI()\nusers = Users()\n{hangs}"})
    ways = forge.adopt_ways.find(tmp_path)[1]
    assert ways and {way.name for way in ways if not way.unsure} <= {"GET /users/me", "GET /admin/stats"}


def test_the_list_counts_and_marks_addresses_that_may_begin_earlier(tmp_path):
    write(tmp_path, UNREAD["a router that nothing hangs up"][0])
    lines = shown(tmp_path, "survey", "--all")
    assert "1 way in: 1 route; the address of 1 was not read to its beginning" in lines and "GET /list (its address may begin earlier)  a.js:2" in lines
    assert "Not read: 1 of 1 route may lack the beginning of the address, as what hangs up the router was not followed to where the program starts: a.js:2." in lines


@pytest.mark.parametrize("text,certain", [
    ('func main() {\n\tr := gin.New()\n\tpublic, admin := r.Group("/v1"), r.Group("/admin")\n\tpublic.GET("/list", list)\n\tadmin.GET("/stats", stats)\n\tr.Run()\n}\n', ["GET /admin/stats", "GET /v1/list"]),
    ('func main() {\n\tr := gin.New()\n\tpublic, admin := r.Group("/v1"), gin.New()\n\tpublic.GET("/list", list)\n\tadmin.GET("/stats", stats)\n\tr.Run()\n}\n', ["GET /v1/list"]),
    ('func routes(public, admin *gin.RouterGroup) {\n\tpublic.GET("/list", list)\n\tadmin.GET("/stats", stats)\n}\nfunc main() {\n\tr := gin.New()\n\troutes(r.Group("/v1"), r.Group("/admin"))\n\tr.Run()\n}\n', ["GET /admin/stats", "GET /v1/list"]),
    ('type Shop struct{ public, admin *gin.RouterGroup }\nfunc main() {\n\tr, s := gin.New(), &Shop{}\n\ts.public, s.admin = r.Group("/v1"), r.Group("/admin")\n\ts.public.GET("/list", list)\n\ts.admin.GET("/stats", stats)\n\tr.Run()\n}\n', ["GET /admin/stats", "GET /v1/list"]),
    ('func groups(r *gin.Engine) (*gin.RouterGroup, *gin.RouterGroup) { return r.Group("/v1"), r.Group("/admin") }\nfunc main() {\n\tr := gin.New()\n\tpublic, admin := groups(r)\n\tpublic.GET("/list", list)\n\tadmin.GET("/stats", stats)\n\tr.Run()\n}\n', [])])
def test_each_of_several_routers_of_go_in_one_line_keeps_its_own_address_or_is_named(tmp_path, text, certain):
    write(tmp_path, {"go.mod": "module shop\nrequire github.com/gin-gonic/gin v1.10.0\n", "main.go": f'package main\nimport "github.com/gin-gonic/gin"\n{text}'})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    ways = [way for way in ways if way.kind == "route"]
    assert sorted(way.name for way in ways if not way.unsure) == certain
    assert len(ways) == 2 or any("Not every route could be read in main.go (see GET)" in gap for gap in gaps)


@pytest.mark.parametrize("files,certain", [
    ({"package.json": EXPRESS, "app.js": APP + "const { Router } = express;\nclass Shop { constructor() { this.app = Router(); this.app.get('/list', list); } }\napp.use('/api', .x.get(Shop).app);\napp.listen(3000);\n"}, []),
    ({"package.json": EXPRESS, "app.js": APP + "const { Router } = express;\nclass Shop { constructor() { this.app = Router(); this.app.get('/list', list); } }\nconst parts = { .x.get(Shop).app };\napp.listen(3000);\n"}, []),
    ({"requirements.txt": "starlette==0.46.0\n", "main.py": "from starlette.applications import Starlette\nfrom starlette.routing import Route\napp, routes = make()\nsite = Starlette(routes=[Route('/list', list)])\n"}, ["ALL /list"]),
    ({"requirements.txt": "starlette==0.46.0\n", "main.py": "from starlette.applications import Starlette\nfrom starlette.routing import Route\nsite = Starlette(routes=[Route('/list', list))\n"}, []),
    ({"package.json": EXPRESS, "server.js": "const server = require('@hapi/hapi').server();\nserver.route([\n  { method: 'GET', path: '/list', handler: list\n);\n"}, []),
    (go('\tr.Mount("/health", health.New())\n', health='package health\nfunc New\n) chi.Router {\n\tr := chi.NewRouter()\n\tr.Get("/list", list)\n\treturn r\n}\n'), []),
    (go('\tr.Mount("/health", health.New().Routes())\n', health='package health\ntype Handler struct{ router chi.Router }\nfunc New() *Handler {\n\tr := chi.NewRouter()\n\th := &Handler{router: r}\n\tr.Get("/list", h.list)\n\treturn h\n}\nfunc (h *Handler) Routes( chi.Router { return h.router }\n'), []),
    ({"requirements.txt": "fastapi==0.115.0\n", "main.py": "from fastapi import Depends, FastAPI\nsite = FastAPI()\nuser = signed()\n@site.get('/list', dependencies=[Depends(user)])\ndef signed(now=Depends(user)): ...\n"}, ["GET /list"]),
    ({"requirements.txt": "fastapi==0.115.0\n", "shop.py": "]app = FastAPI()", "main.py": "from fastapi import FastAPI\nfrom shop import app\n@app.get('/list')\ndef list(): ...\n"}, []),
    (AXUM | {"src/main.rs": "use axum::{routing::get, Router};\nuse health::health;\nuse a::b;\nuse b::a;\nasync fn main() { serve(Router::new().route(\"/list\", get(list)).merge(health()).merge(a()).merge(b())); }\n"}, ["GET /list"]),
    (AXUM | {"src/main.rs": "use axum::{routing::get, Router};\nasync fn main() {\n    let aers::list)).merge(admin))pp = Router::new().route(\"/list\", get(list));\n    serve(app);\n}\n"}, []),
    ({"package.json": EXPRESS, "app.js": f"{APP}class Orders {{\n  constructor() {{\n    this.me = this;\n    this.router = express.Router();\n    this.router.get('/list', this.me);\n  }}\n}}\napp.use('/orders', new Orders().router);\napp.listen(3000);\n"}, ["GET /orders/list"]),
    ({"requirements.txt": "flask==3.0.0\n", "main.py": "from flask import Flask\nclass Shop:\n    def __init__(self):\n        self.me = self\n        self.app = Flask(__name__)\n        self.app.add_url_rule('/list', view_func=self.me)\n    def __call__(self): ...\nShop().app.run()\n"}, ["ALL /list"]),
    (AXUM | {"src/shop.rs": "pub use crate::shop::app as shop;\npub use crate::shop::shop as app;\nfn app() -> Router {\n    Router::new().route(\"/list\", get(list))\n}\nfn all(r: Router) -> Router {\n    r.merge(crate::shop::shop())\n}\n"}, []),
    ({"package.json": EXPRESS, "app.js": "const server = require('@hapi/hapi').server({ port: 3000 });\nserver.register(require('./b').plugin, { routes: { prefix: '/api' } });\n",
      "a.js": "module.exports = { plugin: require('./b').plugin };\n", "b.js": "module.exports = { plugin: require('./a').plugin };\nserver.route({ method: 'GET', path: '/list', handler: list });\n"}, []),
    ({"requirements.txt": "fastapi==0.115.0\n", "main.py": "from fastapi import APIRouter, FastAPI\nr1200 = FastAPI()\n" + "".join(f"r{at} = APIRouter()\nr{at + 1}.include_router(r{at}, prefix='/a')\n" for at in reversed(range(1200))) + "@r0.get('/list')\ndef all(): ...\n"}, []),
    (go("\ts := &server{}\n\ts.api = s.api.Group(\"/api\")\n\ts.api.Get(\"/list\", list)\n}\ntype server struct{ api *web.Group }\nfunc run() {\n"), []),
    ({"package.json": EXPRESS, "app.js": f"{APP}app.get('/list', list);\napp.listen(3000);\napp.use('/files', [guard, express.static("}, ["GET /list"]),
    ({"Cargo.toml": "[dependencies]\nactix-web = \"4\"\n", "src/main.rs": "async fn main() {\n    let app = App::new().route(\"/list\", web::get().to(list));\n    serve(app);\n}\nfn files() {\n    App::new().service(web::scope(\"/shop\").service(Files::new(\"/"}, ["GET /list"]),
    ({"go.mod": "module shop\n\nrequire github.com/gorilla/mux v1.8.1\n", "main.go": "package main\n\nimport \"github.com/gorilla/mux\"\n\nfunc main() {\n\tr := mux.NewRouter()\n\tr.HandleFunc(\"/list\", list).Methods(\"GET\")\n"
      "\thttp.ListenAndServe(\":80\", r)\n\tr.Host(\"files.shop\").Handler(http.StripPrefix("}, ["GET /list"]),
    (AXUM | {"src/orders.rs": "use axum::{routing::get, Router};\nuse ::*;\npub fn router() -> Router { Router::new().route(\"/list\", get(list)) }\n",
             "src/main.rs": "mod orders;\nasync fn main() { serve(Router::new().nest(\"/orders\", orders::router())); }\n"}, ["GET /orders/list"]),
    (AXUM | {"src/main.rs": "'a: loop {}\nuse axum::{routing::get, Router};\nasync fn main() { serve(orders()); }\nfn orders() -> Router { Router::new().route(\"/list\", get(list)) }\nfn users() -> Router {\n    Router::new().route(\"/u\n"}, ["GET /list"]),
])
def test_a_line_that_somebody_still_types_or_that_only_looks_like_something_else_ends_no_survey(tmp_path, files, certain):
    write(tmp_path, files)
    ways = [way for way in forge.adopt_ways.find(tmp_path)[1] if way.kind == "route"]
    assert len(ways) == 1 and [way.name for way in ways if not way.unsure] == certain
    forge.security_scan.scan(tmp_path)


def test_a_call_whose_routes_are_not_found_is_named_and_no_other(tmp_path):
    """What only looks like a router's call, such as a browser test's `page.route`, hangs nothing up."""
    write(tmp_path, {"package.json": EXPRESS, "app.js": APP + "for (const report of reports) app.use(`/reports/${report.name}`, report.router);\napp.use(helmet());\napp.get('/status', status);\n",
                     "e2e/orders.js": "await page.route('**/api/orders', answer);\nregistry.register('orders', makeOrders);\nrouter.route(this.name, this.opts, builder);\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["GET /status"]
    assert [gap for gap in gaps if "hung up" in gap] == ["What is hung up at app.js:3 was not found: its routes are not in this list, or without the address in front of them."]


CLOSES = "const app = await NestFactory.create(AppModule);\n%swriteFileSync('openapi.json', JSON.stringify(SwaggerModule.createDocument(app, config)));\n%sawait app.close();\n%s"


@pytest.mark.parametrize("file,text", [
    ("scripts/openapi.ts", CLOSES % ("", "", "")), ("scripts/openapi.ts", "async function write() {\n" + CLOSES % ("try {\n", "} finally {\n", "}\n") + "}\nwrite();\n"),
    ("scripts/openapi.ts", "import { setUp } from '../src/describe';\n" + STARTED + "setUp(app, { write: true });\nawait app.close();\n"), ("scripts/seed.ts", STARTED + "const seeder = app.get(Seeder);\nawait seeder.run();\nawait app.close();\n"),
    *((file, f"export async function start() {{\n  {STARTED}  await app.listen(0);\n  return app;\n}}\n") for file in ("e2e/start.ts", "testing/server.ts", "cypress/support/server.ts", "playwright/server.ts", "apps/api-e2e/src/start.ts"))])
def test_a_start_that_answers_nobody_leaves_the_prefix_as_it_is(tmp_path, file, text):
    write(tmp_path, OPENED | {"src/main.ts": f"{STARTED}app.setGlobalPrefix('api');\nawait app.listen(3000);\n", file: text,
                              "src/describe.ts": "const write = (site) => SwaggerModule.createDocument(site, config);\nexport const setUp = (app: INestApplication, options) => {\n  app.useGlobalPipes(new ValidationPipe());\n  SwaggerModule.setup('doc', app, write(app), options);\n};\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [(way.name, way.unsure) for way in ways] == [("GET /api/orders/:id", False)] and [gap.partition(" are not")[0] for gap in gaps] == ["Addresses below which a library answers"]


@pytest.mark.parametrize("text", [
    "await app.listen(3001);\n", "process.on('SIGTERM', () => app.close());\nawait start(app);\n", "if (process.env.DOC) {\n  await app.close();\n  process.exit();\n}\nawait start(app);\n", "if (process.env.DOC)\n  await app.close();\nelse await start(app);\n",
    "try {\n  await start(app);\n} catch (error) {\n  await app.close();\n}\n", "await start(app);\nawait stopped;\nawait app.close();\n", "await app.init();\napp.getHttpServer().listen(3001);\nawait stopped;\nawait app.close();\n",
    *(f"{line};\nawait stopped;\nawait app.close();\n" for line in ("await run(app)", "keep(app)", "await serve(app)", "await serve({ app })", "await app['listen'](3001)", "export { app }", "const site = app;\nawait site.listen(3001)",
                                                                  "const { httpAdapter } = app.get(HttpAdapterHost);\nhttpAdapter.listen(3001)"))])
def test_a_second_server_without_the_prefix_counts(tmp_path, text):
    write(tmp_path, OPENED | {"src/main.ts": f"{STARTED}app.setGlobalPrefix('api');\nawait app.listen(3000);\n", "apps/admin/src/start.ts": "export const start = (app) => app.listen(3001);\n",
                              "apps/admin/src/run.ts": "import { start } from './start';\nexport let kept;\nexport const keep = (app) => { kept = app; };\nexport async function run(app) {\n  await start(app);\n}\n",
                              "apps/admin/src/main.ts": ("import { start } from './start';" if "start(" in text else "import { keep, run } from './run'; import { serve } from '@acme/serve';") + "\n" + STARTED.replace("AppModule", "AdminModule") + text})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.unsure for way in ways] == [True] or any("the server at apps/admin/src/main.ts:2 answers" in gap for gap in gaps)


@pytest.mark.parametrize("file,own", [("e2e/mock/main.ts", True), ("apps/testing/src/main.ts", True), ("apps/testing/src/main.ts", False), ("apps/e2ee/src/main.ts", False)])
def test_a_server_that_stands_in_for_another_or_only_sounds_like_tests_counts(tmp_path, file, own):
    write(tmp_path, OPENED | {"src/main.ts": f"{STARTED}app.setGlobalPrefix('api');\nawait app.listen(3000);\n", file: f"{STARTED}await app.listen(3001);\n"} | ({file.replace("main", "keys.controller"): ORDERS.replace("orders", "keys")} if own else {}))
    assert all(way.unsure for way in forge.adopt_ways.find(tmp_path)[1])


@pytest.mark.parametrize("given,file,said", [
    ("{ exclude: ['health'] }", "", "What src/main.ts:2 takes out of the prefix /api shows with it in this list."),
    ("{}", "src/workers.ts", "What only the server at src/workers.ts:1 answers has no prefix /api, but shows with it in this list.")])
def test_what_answers_without_the_prefix_is_named(tmp_path, given, file, said):
    write(tmp_path, OPENED | {"src/main.ts": f"{STARTED}app.setGlobalPrefix('api', {given});\nawait app.listen(3000);\n"} | ({file: STARTED.replace("AppModule", "WorkerModule") + "await app.listen(3001);\n"} if file else {}))
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways if not way.unsure] == ["GET /api/orders/:id"] and said in gaps


SOMETIMES = {"package.json": EXPRESS, "orders.js": ROUTER}


@pytest.mark.parametrize("line", [
    "if (process.env.NODE_ENV === 'development') app.use(log);", "if (dev)\n  app.use(log);", "if (dev) {\n  tell();\n} else app.use(log);", "if (dev) if (loud) app.use(log);", "if (dev) app.set('trust proxy', 1)\nelse app.use(log)", "dev && app.use(log);", "quiet || app.use(log);",
    "(dev || test) &&\n  app.use(log);", "dev ? app.use(log) : app.use(tell);", "for (const one of all) app.use(one);", "while (more()) app.use(next());", "switch (kind) {\n  case 'dev': app.use(log); break;\n  default: app.use(tell);\n}", "void app.use(log);"])
def test_a_line_that_only_sometimes_runs_hands_no_application_on(tmp_path, line):
    write(tmp_path, SOMETIMES | {"app.js": f"{APP}{line}\napp.use('/orders', require('./orders'));\napp.listen(3000);\n"})
    assert [(way.name, way.unsure) for way in forge.adopt_ways.find(tmp_path)[1]] == [("GET /orders/list", False)]


@pytest.mark.parametrize("line", [
    "const other = dev && app.use(log);\nsite.use('/api', other);", "const other = dev ? app.use(log) : app.use(tell);\nsite.use('/api', other);", "let other;\nother = dev && app.use(log);\nsite.use('/api', other);", "const other =\n  dev && app.use(log);\nsite.use('/api', other);",
    "function make() { return dev && app.use(log); }\nsite.use('/api', make());", "hang(dev && app.use(log));", "const all = [dev && app.use(log)];\nsite.use('/api', all);",
    f"{'kind === 1 || ' * 40}dev, app.use(log);"])  # Which a pattern that can read `===` in two ways never ends.
def test_what_a_condition_gives_on_may_be_the_application(tmp_path, line):
    write(tmp_path, SOMETIMES | {"app.js": f"{APP}{line}\napp.use('/orders', require('./orders'));\napp.listen(3000);\n"})
    assert [way.unsure for way in forge.adopt_ways.find(tmp_path)[1]] == [True]


TYPED = {"package.json": FASTIFY, "app.ts": "import Fastify from 'fastify';\nimport { orders } from './orders';\nconst app = Fastify();\napp.register(orders, { prefix: '/orders' });\napp.listen({ port: 3000 });\n"}
SECOND = {
    **{f"Fastify, {how}": (TYPED | {"orders.ts": f"export async function orders(fastify: FastifyInstance) {{\n{body}}}\n"}, ["GET /orders/list"]) for how, body in (
        ("with its types under another name", "  const typed = fastify.withTypeProvider<ZodTypeProvider>();\n  typed.get('/list', list);\n"), ("with its types in lines of their own", "  const server = fastify\n    .withTypeProvider<ZodTypeProvider>();\n  server.get('/list', list);\n"),
        ("under another name", "  const server = fastify;\n  server.get('/list', list);\n"), ("with a guard on what has its types", "  const server = fastify.withTypeProvider<ZodTypeProvider>();\n  server.addHook('onRequest', check);\n  server.get('/list', list);\n"))},
    "Express": ({"package.json": EXPRESS, "app.js": f"{APP}const server = app;\nserver.get('/list', list);\napp.listen(3000);\n"}, ["GET /list"]),
    "FastAPI": ({"main.py": "from fastapi import FastAPI\napi = FastAPI()\napp = api\n@app.get('/list')\ndef listed(): ...\n"}, ["GET /list"]),
    "Flask": ({"wsgi.py": "from flask import Flask\napp = Flask(__name__)\napplication = app\n@application.route('/list')\ndef listed(): ...\n"}, ["GET /list"]),
}


@pytest.mark.parametrize("case", SECOND)
def test_a_router_under_another_name_is_the_same_router(tmp_path, case):
    files, expected = SECOND[case]
    write(tmp_path, files)
    assert [(way.name, way.unsure) for way in forge.adopt_ways.find(tmp_path)[1]] == [(name, False) for name in expected]


@pytest.mark.parametrize("body", [
    "const a = b;\nconst b = a;\na.get('/list', list);\n", "let app = app;\napp.get('/list', list);\n",
    *(f"const app = express();\nconst other = express();\nconst server = {value};\nserver.get('/list', list);\nother.use('/api', app);\nother.listen(3000);\n" for value in ("app\n  && other", "app\n  .route('/v1')", "live ? app : other"))])
def test_a_name_that_stands_for_more_than_a_router_is_not_that_router(tmp_path, body):
    write(tmp_path, {"package.json": EXPRESS, "app.js": f"const express = require('express');\n{body}"})
    assert not [way.name for way in forge.adopt_ways.find(tmp_path)[1] if not way.unsure]
