"""What a framework's own rules, and what the project or a package makes of its routers, do to the address that a route is listed with."""

from __future__ import annotations

import re

import pytest

from adopt_support import forge
from test_undo import write

KOA, FASTIFY, EXPRESS, HONO, NEST = ('{"private": true, "dependencies": {"%s": "5"}}' % name for name in ("koa", "fastify", "express", "hono", "@nestjs/core"))
FAST = "from fastapi import APIRouter, FastAPI\n"
OPEN = "from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('/open')\ndef listed(): ...\n"
FLASK = "from flask import Blueprint, Flask\nbp = Blueprint('orders', __name__%s)\n@bp.get('/open')\ndef listed(): ...\napp = Flask(__name__)\n"
SETTINGS = "from fastapi import FastAPI\nfrom config import settings\nfrom orders import router\napp = FastAPI()\napp.include_router(router, prefix=settings.PREFIX)\n"
OWN = "app = FastAPI()\nrouter = ShopRouter()\n@router.get('/open')\ndef listed(): ...\napp.include_router(router, prefix='/shop')\n"
PLUGIN = "import Fastify from 'fastify';\nimport orders from './orders';\nconst app = Fastify();\napp.register(orders, { prefix: '/orders' });\napp.listen({ port: 3000 });\n"
START = "import { NestFactory } from '@nestjs/core';\nimport { AppModule } from './app.module';\nconst app = await NestFactory.create(AppModule);\n%sawait app.listen(3000);\n"
CATS = "import { Controller, Get } from '@nestjs/common';\n%s@Controller('cats')\nexport class CatsController%s {\n  @Get('all')\n  every() {}\n%s}\n"
NEW = "&Router{mux: chi.NewRouter()}"
TWICE = "const express = require('express');\nconst app = express();\nconst api = express.Router();\nconst users = express.Router();\nusers.get('/list', list);\napp.use('/api', api);\n%smodule.exports = { app, users };\n"
CHI = "package chi\ntype Mux struct {\n\ttree *node\n}\nfunc NewRouter() *Mux {\n\treturn NewMux()\n}\nfunc NewMux() *Mux {\n\tmux := &Mux{tree: &node{}}\n\treturn mux\n}\nfunc (mx *Mux) Get(pattern string, h http.HandlerFunc) {\n\tmx.handle(mGET, pattern, h)\n}\n"
SERVED = 'func main() {\n\tr := web.NewRouter()\n\tr.Get("/%s", list)\n\thttp.ListenAndServe(":80", r)\n}\n'
OWN_TYPE = "type Router struct {\n\tmux chi.Router\n\tcurrent string\n}\nfunc (r *Router) Get(pattern string, h http.HandlerFunc) { r.mux.Get(%s, h) }\nfunc NewRouter() *Router {\n\treturn %s\n}\n%s"


def told(found: list[str]) -> list[str]:
    """These routes but for what an own type of Go hands on, `r.mux.Get(pattern, h)`."""
    return [one for one in found if not re.search(r"\$\{.*\bpattern\b", one)]


def koa(body: str, **files: str) -> dict[str, str]:
    """A Koa program that hangs up the `router` of these lines."""
    return {"package.json": KOA, "app.js": f"const Koa = require('koa');\nconst Router = require('@koa/router');\n{body}const app = new Koa();\napp.use(router.routes());\napp.listen(3000);\n"} | {f"{name}.js": text for name, text in files.items()}


def django(urls: str, **files: str) -> dict[str, str]:
    """A Django project with this first table."""
    return {"config/settings.py": "ROOT_URLCONF = 'config.urls'\n", "config/urls.py": f"from django.urls import include, path\nfrom shop import views\n{urls}", "shop/views.py": "def listed(request): ...\n"} | {f"shop/{name}.py": text for name, text in files.items()}


def golang(body: str, frame: str = "github.com/go-chi/chi/v5", **files: str) -> dict[str, str]:
    """A Go program with these functions, and the files of its other packages."""
    return {"go.mod": f"module shop\nrequire {frame} v5.0.0\n", "main.go": f'package main\nimport (\n\t"net/http"\n\t"shop/web"\n\t"{frame}"\n)\n{body}'} | {f"{name}/{name}.go": f'package {name}\nimport "{frame}"\n{text}' for name, text in files.items()}


def hono(lib: str) -> dict[str, str]:
    """A Hono program whose routes hang on what a function of its own makes."""
    return {"package.json": HONO, "src/index.ts": "import { Hono } from 'hono';\nimport { orders } from './orders';\nconst app = new Hono();\napp.route('/orders', orders);\nexport default app;\n",
            "src/orders.ts": "import { createRouter } from './lib';\nexport const orders = createRouter();\norders.get('/open', list);\n", "src/lib.ts": f"import {{ Hono }} from 'hono';\n{lib}"}


def controller(marks: str = "", extends: str = "", more: str = "", start: str = "") -> dict[str, str]:
    """A program of NestJS with one controller."""
    return {"package.json": NEST, "src/main.ts": START % start, "src/app.module.ts": "import { CatsController } from './cats.controller';\n@Module({ controllers: [CatsController] })\nexport class AppModule {}\n", "src/cats.controller.ts": CATS % (marks, extends, more)}


def routes(tmp_path, files: dict[str, str], *more: str) -> tuple[list[str], list[str], str]:
    """The addresses that are certain, those that are marked, and all that was said of what could not be read: of routes and of these further kinds."""
    write(tmp_path, files)
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    found = [way for way in ways if way.kind in ("route", *more)]
    return sorted(way.name for way in found if not way.unsure), sorted(way.name for way in found if way.unsure), "\n".join(gaps)


# Each with the addresses at which the running program answers.
RIGHT = {
    "a blueprint under its own address and another": ({"main.py": FLASK % ", url_prefix='/orders'" + "app.register_blueprint(bp)\napp.register_blueprint(bp, url_prefix='/v2', name='v2')\n"}, ["GET /orders/open", "GET /v2/open"]),
    "a blueprint that is told no address": ({"main.py": FLASK % ", url_prefix='/orders'" + "app.register_blueprint(bp, url_prefix=None)\n"}, ["GET /orders/open"]),
    "a blueprint made with none": ({"main.py": FLASK % ", url_prefix=None" + "app.register_blueprint(bp)\n"}, ["GET /open"]),
    "Koa's prefix behind the routes": (koa("const router = new Router();\nrouter.get('/me', one);\nrouter.prefix('/users');\n"), ["GET /users/me"]),
    "Koa's prefix by a name": (koa("const BASE = '/users';\nconst router = new Router();\nrouter.prefix(BASE);\nrouter.get('/me', one);\n"), ["GET /users/me"]),
    "Koa's prefix in one chain with a route": (koa("const router = new Router();\nrouter.prefix('/users').get('/me', one);\n"), ["GET /users/me"]),
    "Koa's prefixes of two functions": (
        {"package.json": KOA, "app.js": "const Koa = require('koa');\nconst Router = require('@koa/router');\nfunction orders() {\n  const router = new Router();\n  router.prefix('/orders');\n  router.get('/open', list);\n  return router;\n}\n"
         "function users() {\n  const router = new Router();\n  router.prefix('/users');\n  router.get('/me', one);\n  return router;\n}\nconst app = new Koa();\napp.use(orders().routes());\napp.use(users().routes());\napp.listen(3000);\n"},
        ["GET /orders/open", "GET /users/me"]),
    **{f"a router that its file hangs up twice, {how}": ({"package.json": EXPRESS, "app.js": TWICE % calls, "server.js": f"const {{ app, users }} = require('./app');\n{more}app.listen(3000);\n"}, expected) for how, calls, more, expected in (
        ("once below another one", "api.use('/users', users);\napp.use('/people', users);\n", "", ["GET /api/users/list", "GET /people/list"]),
        ("under one address", "api.use('/users', users);\napp.use('/users', users);\n", "", ["GET /api/users/list", "GET /users/list"]),
        ("once without an address", "api.use(users);\napp.use('/users', users);\n", "", ["GET /api/list", "GET /users/list"]),
        ("with one address in front of the other", "users.get('/users/new', add);\napi.use('/users', users);\napp.use('/', users);\n", "", ["GET /api/users/list", "GET /api/users/users/new", "GET /list", "GET /users/new"]),
        ("and another file once more", "app.use('/a', users);\napi.use('/a/b', users);\n", "app.use('/old', users);\n", ["GET /a/list", "GET /api/a/b/list", "GET /old/list"]))},
    "a router of Hono that its file hangs up twice": (
        {"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nconst app = new Hono();\nconst api = new Hono();\nconst users = new Hono();\nusers.get('/list', list);\napi.route('/users', users);\napp.route('/api', api);\napp.route('/people', users);\nexport default app;\n"},
        ["GET /api/users/list", "GET /people/list"]),
    "two base paths of Hono": ({"package.json": HONO, "index.ts": "import { Hono } from 'hono';\nconst app = new Hono().basePath('/a').basePath('/b');\napp.get('/open', list);\nexport default app;\n"}, ["GET /a/b/open"]),
    "the base of an itty router": ({"package.json": '{"dependencies": {"itty-router": "5"}}', "index.js": "import { Router } from 'itty-router';\nconst router = Router({ base: '/api' });\nrouter.get('/orders', list);\nexport default { fetch: router.fetch };\n"}, ["GET /api/orders"]),
    "settings that a class holds": ({"main.py": SETTINGS, "orders.py": OPEN, "config.py": "class Settings:\n    PREFIX = '/api'\nsettings = Settings()  # one for all\n"}, ["GET /api/open"]),
    "settings chosen by a condition": ({"main.py": SETTINGS, "orders.py": OPEN, "config.py": "class Live:\n    PREFIX = '/v1'\nclass Test:\n    PREFIX = '/api'\nsettings = Live() if LIVE else Test()\n"}, ["GET /${settings.PREFIX}/open"]),
    "settings changed as they are made": ({"main.py": SETTINGS, "orders.py": OPEN, "config.py": "class Settings:\n    PREFIX = '/api'\n    def but(self, prefix): ...\nsettings = Settings().but('/v1')\n"}, ["GET /${settings.PREFIX}/open"]),
    "a router of an own class that says nothing of an address": ({"main.py": f"{FAST}class ShopRouter(APIRouter):\n    def __init__(self, **more):\n        super().__init__(tags=['shop'], **more)\n{OWN}"}, ["GET /shop/open"]),
    "Django's entries by keywords": (django("urlpatterns = [path(route='health/', view=views.listed), path(view=views.listed, route='orders/')]\n"), ["ALL /health/", "ALL /orders/"]),
    "a list of Django with a name of its own": (
        django("from shop.routes import shop_routes\nurlpatterns = [path('shop/', include(shop_routes))]\n", routes="from django.urls import path\nfrom shop import views\nshop_routes = [path('orders/', views.listed)]\n"), ["ALL /shop/orders/"]),
    "routers of Django's REST framework by names of their own": (
        django("from rest_framework import routers\nfrom shop.api import api\nstaff = routers.SimpleRouter()\nstaff.register('lines', views.listed)\nurlpatterns = [path('api/', include(api.urls)), path('staff/', include(staff.urls))]\n",
               api="from rest_framework.routers import DefaultRouter\nfrom shop import views\napi = DefaultRouter()\napi.register('orders', views.listed)\n"), ["ALL /api/orders", "ALL /staff/lines"]),
    "what a Django app hands out": (
        django("from django.apps import apps\nurlpatterns = [path('shop/', apps.get_app_config('shop').urls)]\n",
               apps="from django.apps import AppConfig\nfrom django.urls import path\nclass Shop(AppConfig):\n    name = 'shop'\n    def get_urls(self):\n        from shop import views\n        return [path('cart/', views.listed)]\n    @property\n    def urls(self):\n        return self.get_urls(), 'shop', 'shop'\n"),
        ["ALL /shop/cart/"]),
    "a socket in a list of routes": ({"main.py": "from starlette.applications import Starlette\nfrom starlette.routing import Mount, Route, WebSocketRoute\nasync def feed(socket): ...\napp = Starlette(routes=[Mount('/api', routes=[Route('/users', feed), WebSocketRoute('/feed', feed)])])\n"}, ["GET /api/users", "WEBSOCKET /api/feed"]),
    "an example that hangs up the product's router": (
        {"main.py": "from fastapi import FastAPI\nfrom orders import router\napp = FastAPI()\napp.include_router(router, prefix='/orders')\n", "orders.py": OPEN, "examples/shop.py": "from fastapi import FastAPI\nfrom orders import router\napp = FastAPI()\napp.include_router(router, prefix='/example')\n"},
        ["GET /orders/open"]),
    "a router that only an example hangs up": ({"orders.py": OPEN, "examples/shop.py": "from fastapi import FastAPI\nfrom orders import router\napp = FastAPI()\napp.include_router(router, prefix='/example')\n"}, ["GET /example/open"]),
    "a program that asks other servers": ({"main.py": "import requests\nfrom flask import Flask\nsession = requests.Session()\nsession.mount('https://', adapter)\napp = Flask(__name__)\n@app.get('/orders')\ndef listed(): ...\n"}, ["GET /orders"]),
    **{f"an own function that only makes a router, {kind}": (hono(text), ["GET /orders/open"]) for kind, text in (
        ("an arrow", "export const createRouter = () => new Hono<Env>({ strict: false });\n"), ("an arrow with a block", "export const createRouter = () => {\n  return new Hono<Env>();\n};\n"),
        ("with a hook", "export function createRouter() {\n  return new OpenAPIHono<Env>({\n    defaultHook: (result, c) => {\n      if (!result.success) {\n        return c.json(result.error, 422);\n      }\n    },\n  });\n}\n"),
        ("by a name", "export function createRouter(): Hono<Env> {\n  const router = new Hono<Env>();\n  router.use(logger());\n  return router;\n}\n"))},
    "the package that makes the router, copied into the project": (
        {**golang('func main() {\n\tr := chi.NewRouter()\n\tr.Get("/orders", list)\n\thttp.ListenAndServe(":80", r)\n}\n'), "vendor/github.com/go-chi/chi/v5/go.mod": "module github.com/go-chi/chi/v5\n", "vendor/github.com/go-chi/chi/v5/chi.go": CHI}, ["GET /orders"]),
    "an example in the package that makes the router": (
        {"go.mod": "module github.com/go-chi/chi/v5\n", "chi.go": CHI, "_examples/shop/main.go": 'package main\nimport (\n\t"net/http"\n\t"github.com/go-chi/chi/v5"\n)\nfunc main() {\n\tr := chi.NewRouter()\n\tr.Get("/orders", list)\n\thttp.ListenAndServe(":80", r)\n}\n'}, ["GET /orders"]),
    **{f"an own type of Go, {what}": (golang(SERVED % "orders", web=OWN_TYPE % (puts, NEW, more)), ["GET /orders"]) for what, puts, more in (
        ("the address of its groups", "r.current + pattern", "func (r *Router) Group(pattern string, fn func()) {\n\tbefore := r.current\n\tr.current += pattern\n\tfn()\n\tr.current = before\n}\n"),
        ("a slash in front", "r.clean(pattern)", 'func (r *Router) clean(pattern string) string {\n\treturn "/" + strings.Trim(pattern, "/")\n}\n'))},
    "two routers of an own type of Go": (
        golang('func main() {\n\troot := web.NewRouter()\n\tapi := web.NewRouter()\n\tapi.Get("/orders", list)\n\troot.Get("/health", ok)\n\troot.Mount("/api", api)\n\thttp.ListenAndServe(":80", root)\n}\n',
               web="type Router struct{ mux chi.Router }\nfunc (r *Router) Get(pattern string, h http.HandlerFunc) { r.mux.Get(pattern, h) }\nfunc (r *Router) Mount(pattern string, sub *Router) { r.mux.Mount(pattern, sub.mux) }\n"
                   "func NewRouter() *Router {\n\tr := chi.NewRouter()\n\treturn &Router{mux: r}\n}\n"),
        ["GET /api/orders", "GET /health"]),
    **{f"a plugin of Fastify that says what it gives back, {text.split('(')[0]}": ({"package.json": FASTIFY, "src/server.ts": PLUGIN, "src/orders.ts": f"import type {{ FastifyInstance }} from 'fastify';\n{text}  app.get('/open', list);\n}}{after}\n"}, ["GET /orders/open"]) for text, after in (
        ("export default async function orders(app: FastifyInstance): Promise<void> {\n", ""), ("const orders = async (app: FastifyInstance): Promise<void> => {\n", ";\nexport default orders;"))},
    "routes that a typed function adds": ({"package.json": EXPRESS, "app.ts": "import express, { Express } from 'express';\nconst app = express();\nadd(app);\napp.listen(3000);\nfunction add(app: Express): void {\n  app.get('/orders', list);\n}\n"}, ["GET /orders"]),
    **{f"a guard whose name sounds like an address, {how}": ({"package.json": EXPRESS, "app.ts": f"import express, {{ RequestHandler }} from 'express';\nimport {{ orders }} from './orders';\nimport {{ protectRoute, adminRoute, basePath }} from './lib';\nconst app = express();\n{call}\napp.listen(3000);\n",
          "orders.ts": "import { Router } from 'express';\nexport const orders = Router();\norders.get('/open', list);\n", "lib.ts": "export const basePath = '/shop';\nexport const protectRoute = async (req, res, next) => {\n  if (!req.user) return res.sendStatus(401);\n  next();\n};\nexport const adminRoute = asyncHandler(async (req, res, next) => {\n  next();\n});\n"}, [f"GET {right}"]) for how, call, right in (
        ("alone", "app.use(protectRoute, orders);", "/open"), ("with a type", "app.use(protectRoute as RequestHandler, orders);", "/open"), ("in a list", "app.use([protectRoute], orders);", "/open"),
        ("in brackets", "app.use((protectRoute as RequestHandler), orders);", "/open"), ("made by a call", "app.use(adminRoute, orders);", "/open"), ("behind one", "app.use(basePath as string, protectRoute, orders);", "/shop/open"))},
    **{f"two routers in one call, {how}": ({"package.json": EXPRESS, "app.js": f"const express = require('express');\n{taken}const app = express();\n{call}\napp.listen(3000);\n", "users.js": "const router = require('express').Router();\nrouter.get('/users', list);\nmodule.exports = router;\n",
          "orders.js": "const router = require('express').Router();\nrouter.get('/orders', list);\nmodule.exports = router;\n"}, right) for how, taken, call, right in (
        ("both of a file", "const userRoute = require('./users');\nconst orderRoute = require('./orders');\n", "app.use(userRoute, orderRoute);", ["GET /orders", "GET /users"]),
        ("behind an address", "const userRoute = require('./users');\nconst orderRoute = require('./orders');\n", "app.use('/v1', userRoute, orderRoute);", ["GET /v1/orders", "GET /v1/users"]),
        ("both made here", "const userRoute = express.Router();\nconst orderRoute = express.Router();\nuserRoute.get('/me', show);\norderRoute.get('/mine', list);\n", "app.use('/x', require('./users'));\napp.use('/x', require('./orders'));\napp.use(userRoute, orderRoute);", ["GET /me", "GET /mine", "GET /x/orders", "GET /x/users"]))},
    "routers of Koa in files of their own": (koa("const router = new Router();\nconst orders = require('./orders');\nconst lines = require('./lines');\nrouter.use(orders.routes(), orders.allowedMethods());\nrouter.use(lines.routes());\n", **{
        one: f"const Router = require('@koa/router');\nconst router = new Router({{ prefix: '/{one}' }});\nrouter.get('/open', list);\nmodule.exports = router;\n" for one in ("orders", "lines")}), ["GET /lines/open", "GET /orders/open"]),
    **{f"an address that no file explains, {how}": ({"package.json": EXPRESS, "app.js": f"const express = require('express');\nconst orders = require('./orders');\n{given}\nconst app = express();\napp.use({name}, orders);\napp.listen(3000);\n",
          "orders.js": "const router = require('express').Router();\nrouter.get('/open', list);\nmodule.exports = router;\n"}, [f"GET /${{{name}}}/open"]) for how, given, name in (
        ("one of several", "const { ROUTES } = require('@shop/shared');", "ROUTES.orders"), ("in capitals", "const { API } = require('@shop/shared');", "API"), ("behind an alias", "const { PATHS } = require('@/paths');", "PATHS.orders"), ("out of settings", "const settings = require('./settings.json');\nconst basePath = settings.api;", "basePath"))},
    "a list of addresses that a package has": ({"package.json": EXPRESS, "app.js": "const express = require('express');\nconst orders = require('./orders');\nconst { ROUTES } = require('@shop/shared');\nconst app = express();\napp.use([ROUTES.orders, ROUTES.old], orders);\napp.listen(3000);\n",
          "orders.js": "const router = require('express').Router();\nrouter.get('/open', list);\nmodule.exports = router;\n"}, ["GET /${ROUTES.old}/open", "GET /${ROUTES.orders}/open"]),
    "a router that an own function of Go gives back": (golang("func main() {\n\tr := web.New()\n\tr.Get(\"/orders\", list)\n\thttp.ListenAndServe(\":80\", r)\n}\n", web="func New() chi.Router {\n\tr := chi.NewRouter()\n\tr.Get(\"/health\", ok)\n\treturn r\n}\n"), ["GET /health", "GET /orders"]),
}


@pytest.mark.parametrize("case", RIGHT)
def test_a_route_is_listed_with_the_address_that_answers(tmp_path, case):
    files, expected = RIGHT[case]
    certain, marked, gaps = routes(tmp_path, files)
    assert (told(certain), told(marked), "What is hung up" in gaps) == (expected, [], False)


# What can put an address in front that is not read, each with what is marked for it.
MARKED = {
    "Koa's prefix of a router that another file has": (koa("const router = require('./orders');\nrouter.prefix('/api');\n", orders="const Router = require('@koa/router');\nconst router = new Router();\nrouter.get('/open', list);\nmodule.exports = router;\n"), "GET /open"),
    "Koa's prefix under a condition": (koa("const router = new Router();\nif (process.env.PROXY) {\n  router.prefix('/api');\n}\nrouter.get('/users', list);\n"), "GET /users"),
    "a second prefix behind the routes": (koa("const router = new Router({ prefix: '/users' });\nrouter.get('/me', one);\nrouter.prefix('/api');\n"), "GET /users/me"),
    "an own class with an address": ({"main.py": f"{FAST}class ShopRouter(APIRouter):\n    def __init__(self):\n        super().__init__(prefix='/v1')\n{OWN}"}, "GET /shop/open"),
    "an own class of one with an address": ({"main.py": f"{FAST}class Base(APIRouter):\n    def __init__(self):\n        super().__init__(prefix='/v1')\nclass ShopRouter(Base):\n    pass\n{OWN}"}, "GET /shop/open"),
    "an own function that is called like the package's": (
        {"package.json": EXPRESS, "server.js": "const express = require('./express');\nconst app = express();\napp.get('/orders', list);\napp.listen(3000);\n", "express.js": "const make = require('express');\nmodule.exports = function express() {\n  const app = make();\n  make().use('/api', app);\n  return app;\n};\n"}, "GET /orders"),
    "an own function of Go that gives a group": (golang("func main() {\n\tr := web.New()\n\tr.GET(\"/orders\", list)\n\tweb.Run()\n}\n", "github.com/gin-gonic/gin", web="var e = gin.New()\nfunc New() *gin.RouterGroup {\n\treturn e.Group(\"/api\")\n}\nfunc Run() { e.Run() }\n"), "GET /orders"),
    "an own function of Go that hangs up what it gives": (golang("func main() {\n\tr := web.NewRouter()\n\tr.Get(\"/orders\", list)\n\thttp.ListenAndServe(\":80\", web.Root)\n}\n", web="var Root = chi.NewRouter()\nfunc NewRouter() chi.Router {\n\tr := chi.NewRouter()\n\tRoot.Mount(\"/api\", r)\n\treturn r\n}\n"), "GET /orders"),
    "a router below an entry of another": (
        django("from rest_framework_nested import routers\nrouter = routers.SimpleRouter()\nlines = routers.NestedSimpleRouter(router, 'orders', lookup='order')\nlines.register('lines', views.listed)\nurlpatterns = [path('api/', include(lines.urls))]\n"), "ALL /api/lines"),
    "an own function that hangs up what it makes": (hono("export const root = new Hono();\nexport function createRouter() {\n  const router = new Hono();\n  root.route(V1, router);\n  return router;\n}\n"), "GET /orders/open"),
    "an own function that gives one of two": (hono("export function createRouter(live) {\n  if (live) return new Hono();\n  return other;\n}\n"), "GET /orders/open"),
    "two own functions that call each other": (hono("export function createRouter() {\n  return Router();\n}\nfunction Router() {\n  return createRouter();\n}\n"), "GET /orders/open"),
    **{f"an own type of Go, {what}": (golang(SERVED % "orders", web=OWN_TYPE % (puts, made, more)), "GET /orders") for what, puts, made, more in (
        ("an address in its maker", "pattern", '&Router{mux: chi.NewRouter(), current: "/api"}', ""), ("a constant in its maker", "r.current + pattern", "&Router{mux: chi.NewRouter(), current: base}", ""),
        ("an address in its method", '"/api" + pattern', NEW, ""), ("a constant in its method", "base + pattern", NEW, ""), ("a setting joined in its method", "path.Join(config.Base, pattern)", NEW, ""),
        ("what another method puts in front", "r.full(pattern)", NEW, "func (r *Router) full(pattern string) string {\n\treturn base + pattern\n}\n"),
        ("what a method sets for all", "r.current + pattern", NEW, "func (r *Router) At(place string) { r.current = place }\n"))},
    **{f"an own function that hands a router its options, {how}": (koa("const { createRouter } = require('./lib');\nconst router = createRouter();\nrouter.get('/open', list);\n", lib=f"const Router = require('@koa/router');\nconst options = {{ prefix: '/api' }};\n{text}exports.createRouter = createRouter;\n"), "GET /open") for how, text in (
        ("by name", "const createRouter = () => new Router(options);\n"), ("spread", "function createRouter() {\n  const router = new Router({ ...options, strict: true });\n  return router;\n}\n"))},
    **{f"an address that is put together, {how}": ({"package.json": EXPRESS, "app.js": f"const express = require('express');\nconst {{ version }} = require('./version');\nconst app = express();\nconst orders = express.Router();\norders.get('/open', list);\nconst base = {value};\napp.use(base, orders);\napp.listen(3000);\n"}, "GET /open") for how, value in (
        ("of a text and a name", "'/api' + version"), ("as a pattern", "/^\\/(shop|store)/"), ("out of a list", "['/a', '/b'][version]"),
        ("in brackets", "(process.env.BASE || '').replace(/\\/$/, '')"), ("out of an object", "{ a: '/a', b: '/b' }[version]"))},
    **{f"what a package gives in front of a router, {how}": ({"package.json": EXPRESS, "app.js": f"const express = require('express');\nconst orders = require('./orders');\nconst {{ {name} }} = require('@shop/shared');\nconst app = express();\napp.use({name}, orders);\napp.listen(3000);\n",
          "orders.js": "const router = require('express').Router();\nrouter.get('/open', list);\nmodule.exports = router;\n"}, "GET /open") for how, name in (("perhaps an address", "ordersRoute"), ("perhaps a guard", "protectRoute"))},
    "what a file of settings holds, in front of a router": ({"package.json": EXPRESS, "config.json": '{"API": "/api"}', "app.js": "const express = require('express');\nconst orders = require('./orders');\nconst config = require('./config.json');\nconst app = express();\napp.use(config.API, orders);\napp.listen(3000);\n",
          "orders.js": "const router = require('express').Router();\nrouter.get('/open', list);\nmodule.exports = router;\n"}, "GET /open"),
    "an own class of FastAPI that hands on options": ({"main.py": FAST + "OPTIONS = {'prefix': '/api'}\nclass ShopRouter(APIRouter):\n    def __init__(self):\n        super().__init__(**OPTIONS)\n" + OWN}, "GET /shop/open"),
}


@pytest.mark.parametrize("case", MARKED)
def test_an_address_that_may_begin_elsewhere_is_marked(tmp_path, case):
    files, expected = MARKED[case]
    certain, marked, gaps = routes(tmp_path, files)
    assert (told(certain), marked) == ([], [expected]) and "may lack the beginning" in gaps


ECHO, MUX = "github.com/labstack/echo/v4", "github.com/gorilla/mux"
GROUP = "func main() {\n\te := echo.New()\n%s\tg := e.Group(\"/users\")\n\tg.GET(\"/\", list)\n\tg.GET(\"/all\", list)\n\tg.POST(\"\", add)\n\te.Start(\":80\")\n}\n"
SUB = "func main() {\n\tr := mux.NewRouter()%s\n\ts := r.PathPrefix(\"/users\").Subrouter()\n\ts.HandleFunc(\"/\", list).Methods(\"GET\")\n\thttp.ListenAndServe(\":80\", r)\n}\n"
SCOPE = "use actix_web::{web, App, HttpServer};\nasync fn main() {\n    HttpServer::new(|| App::new()%s.service(web::scope(\"/users\").route(\"/\", web::get().to(list)).route(\"\", web::post().to(add)))).run().await;\n}\n"
AIOHTTP = "from aiohttp import web\nsub = web.Application()\nsub.router.add_get('/', listed)\napp = web.Application(%s)\napp.add_subapp('/users', sub)\nweb.run_app(app)\n"
SLASHED = f"{FAST}router = APIRouter()\n@router.get('/')\ndef listed(): ...\n@router.post('')\ndef add(): ...\napp = FastAPI(%s)\napp.include_router(router, prefix='/users')\n"


@pytest.mark.parametrize("files,expected", [
    (golang(GROUP % "", ECHO), ["GET /users/", "GET /users/all", "POST /users"]), (golang(GROUP % "\te.Pre(middleware.RemoveTrailingSlash())\n", ECHO), ["GET /users", "GET /users/all", "POST /users"]),
    (golang(SUB % "", MUX), ["GET /users/"]), (golang(SUB % ".StrictSlash(true)", MUX), ["GET /users"]),
    ({"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": SCOPE % ""}, ["GET /users/", "POST /users"]), ({"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": SCOPE % ".wrap(NormalizePath::trim())"}, ["GET /users", "POST /users"]),
    ({"main.py": AIOHTTP % ""}, ["GET /users/"]), ({"main.py": AIOHTTP % "middlewares=[web.normalize_path_middleware()]"}, ["GET /users"]),
    ({"main.py": SLASHED % "redirect_slashes=False"}, ["GET /users/", "POST /users"]), ({"main.py": SLASHED % ""}, ["GET /users", "POST /users"])],
    ids=["Echo", "Echo without the slash", "gorilla", "gorilla with both", "actix", "actix without the slash", "aiohttp", "aiohttp with both", "FastAPI without redirects", "FastAPI"])
def test_a_slash_at_the_end_shows_where_nothing_else_answers(tmp_path, files, expected):
    assert routes(tmp_path, files)[0] == expected


ONE = "@app.get('/orders')\ndef listed(): ...\n"
HUNG = "What is hung up at %s was not found"
SEEN = "Not every route could be read in %s"


@pytest.mark.parametrize("files,expected,said", [
    ({"main.py": f"from fastapi import FastAPI\nfrom prometheus_client import make_asgi_app\nmetrics = make_asgi_app()\napp = FastAPI()\napp.mount('/metrics', metrics)\n{ONE}"}, ["GET /orders"], HUNG % "main.py:5"),
    ({"main.py": f"from flask import Flask\nfrom flask_dance.contrib.github import make_github_blueprint\nblueprint = make_github_blueprint()\napp = Flask(__name__)\napp.register_blueprint(blueprint, url_prefix='/login')\n{ONE}"}, ["GET /orders"], HUNG % "main.py:5"),
    ({"main.py": f"from fastapi import FastAPI\nfrom fastapi_users import FastAPIUsers\nusers = FastAPIUsers(manager, [])\napp = FastAPI()\napp.include_router(users.get_auth_router(jwt), prefix='/auth')\n{ONE}"}, ["GET /orders"], HUNG % "main.py:5"),
    (django("from django.contrib.admin import AdminSite\nsite = AdminSite(name='intranet')\nurlpatterns = [path('admin/', site.urls), path('orders/', views.listed)]\n"), ["ALL /orders/"], HUNG % "config/urls.py:5"),
    (django("from shop.admin import site\nurlpatterns = [path('admin/', site.urls)]\n", admin="from django.contrib import admin\nfrom django.urls import path\nclass ShopSite(admin.AdminSite):\n    def get_urls(self):\n        return [path('stats/', self.stats)] + super().get_urls()\nsite = ShopSite()\n"), ["ALL /admin/stats/"], HUNG % "config/urls.py:4"),
    ({"main.py": f"from fastapi import FastAPI\nfrom fastapi.staticfiles import StaticFiles\napp = FastAPI()\napp.mount('/static', StaticFiles(directory='static'))\n{ONE}"}, ["GET /orders", "GET /static/*"], ""),
    ({"main.py": f"from flask import Flask\nfrom flask_sqlalchemy import SQLAlchemy\ndb = SQLAlchemy()\napp = Flask(__name__)\ndb.init_app(app)\n{ONE}"}, ["GET /orders"], ""),
    ({"main.py": f"from fastapi import FastAPI\napp = FastAPI()\n{ONE}app.get('/users')(everyone)\n"}, ["GET /orders"], SEEN % "main.py (see get)"),
    ({"main.py": f"from flask import Flask\napp = Flask(__name__)\n{ONE}app.route('/users', methods=['GET'])(everyone)\n"}, ["GET /orders"], SEEN % "main.py (see route)"),
    ({"package.json": FASTIFY, "server.js": "const app = require('fastify')();\napp.register(require('@fastify/cors'), { origin: true });\napp.register(require('@fastify/static'), { root: '/www', prefix: '/public/' });\napp.get('/orders', list);\napp.listen({ port: 3000 });\n"}, ["GET /orders"], HUNG % "server.js:3"),
    ({"package.json": FASTIFY, "server.js": "const app = require('fastify')();\napp.register(require('@fastify/cors'), { origin: true });\napp.register(require('@fastify/jwt'), { secret: key });\napp.get('/orders', list);\napp.listen({ port: 3000 });\n"}, ["GET /orders"], ""),
    (koa("const router = new Router();\nrouter.get('/orders', list);\nrouter.redirect('/old', '/orders');\n"), ["GET /orders"], SEEN % "app.js (see redirect)"),
    (koa("const router = new Router();\nrouter.get('/orders', list);\nrouter.register('/raw', ['GET'], list);\n"), ["GET /orders"], SEEN % "app.js (see register)"),
    (controller(extends=" extends Base", marks="import { Base } from './base';\n") | {"src/base.ts": "import { Get } from '@nestjs/common';\nexport class Base {\n  @Get(':id')\n  one() {}\n}\n"}, ["GET /cats/all"], SEEN % "src/base.ts (see Get)"),
    (controller(marks="import { Open } from './open';\n", more="  @Open('new')\n  latest() {}\n") | {"src/open.ts": "import { applyDecorators, Get, SetMetadata } from '@nestjs/common';\nexport const Open = (path: string) => applyDecorators(Get(path), SetMetadata('open', true));\n"}, ["GET /cats/all"], SEEN % "src/open.ts (see Get)"),
    (controller(start="app.getHttpAdapter().get('/ping', pong);\n"), ["GET /cats/all"], SEEN % "src/main.ts (see get)"),
    (controller(marks="import { Options } from '@nestjs/common';\n", more="  @Options()\n  asked() {}\n"), ["GET /cats/all"], "Answers to HEAD and OPTIONS are not in this list: read each one."),
    (controller(), ["GET /cats/all"], "")],
    ids=["an application of a package", "a blueprint of a package", "a router of a package", "Django's own pages", "an own site for Django's pages", "files", "an extension", "a decorator called", "a route of Flask called", "a plugin with an address", "plugins without one", "Koa's redirect", "Koa's register", "a method of a base", "an own decorator", "the server below", "what a browser asks first", "nothing"])
def test_a_route_that_is_not_read_is_said(tmp_path, files, expected, said):
    certain, marked, gaps = routes(tmp_path, files)
    assert (certain, marked) == (expected, []) and said in gaps and (bool(said) or not gaps)
