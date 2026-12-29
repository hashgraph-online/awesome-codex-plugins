"""The addresses that a file's place gives, those of folders that are served, and what is said of all that only settings add."""

from __future__ import annotations

import json

import pytest

from test_route_addresses import routes


def package(*names: str) -> str:
    """The `package.json` of a project that needs these packages."""
    return json.dumps({"private": True, "dependencies": dict.fromkeys(names, "5")})


NEXT, NUXT, KIT, EXPRESS, HONO = (package(name) for name in ("next", "nuxt", "@sveltejs/kit", "express", "hono"))
GET = "export async function GET() {\n  return Response.json([]);\n}\n"
PAGE = "export default function Page() {\n  return null;\n}\n"
ASKED = "export default function handler(req, res) {\n  res.json([]);\n}\n"
EVENT = "export default defineEventHandler(() => []);\n"
LOADER = "export async function loader() {\n  return [];\n}\n"
REMIX = package("@remix-run/node", "@remix-run/react")
ROUTER = package("react-router", "@react-router/dev")
APP = "const express = require('express');\nconst app = express();\n%sapp.listen(3000);\n"
SETS = "Addresses added or changed in %s are not in this list: read the rewrites, redirects, handlers and folders there."
SERVES = "Files served at %s are not in this list: read there which ones, or what else answers, and below which address."
NONE = "No route was found in %s."

# Each with the routes and pages that are certain, those that are marked, and a line that is said of what is not in the list.
PLACED = {
    "Next in a folder that is called app": ({"package.json": package(), "apps/app/package.json": NEXT, "apps/app/app/orders/page.tsx": PAGE, "apps/app/app/api/orders/route.ts": GET}, ["GET /api/orders", "page /orders"], [], ""),
    "Next below src in such a folder": ({"package.json": package(), "app/package.json": NEXT, "app/src/app/orders/page.tsx": PAGE, "app/src/app/api/orders/route.ts": GET}, ["GET /api/orders", "page /orders"], [], ""),
    "Next that is told how its pages end": (
        {"package.json": NEXT, "next.config.js": "module.exports = { pageExtensions: ['page.tsx', 'api.ts'] };\n", "pages/orders/index.page.tsx": PAGE, "pages/orders/table.tsx": PAGE, "pages/api/orders.api.ts": ASKED, "pages/api/shared.ts": ASKED},
        ["ALL /api/orders", "page /orders"], [], ""),
    "a folder of Next that is called index": ({"package.json": NEXT, "app/index/route.ts": GET}, ["GET /index"], [], ""),
    "a folder of pages/api that begins with a line": ({"package.json": NEXT, "pages/api/_old/orders.ts": ASKED}, ["ALL /api/_old/orders"], [], ""),
    "types beside the routes of Next": ({"package.json": NEXT, "pages/api/orders.ts": ASKED, "pages/api/types.d.ts": "export default function handler(req: Request): void;\n"}, ["ALL /api/orders"], [], ""),
    "a page of Next that shows above another": ({"package.json": NEXT, "app/photo/[id]/page.tsx": PAGE, "app/feed/(..)photo/[id]/page.tsx": PAGE}, ["page /photo/[id]"], [], ""),
    "what Nitro reads from the end of a name": (
        {"package.json": NUXT, "server/api/orders.head.ts": EVENT, "server/routes/debug.dev.ts": EVENT, "server/routes/feed.get.prod.ts": EVENT}, ["ALL /debug", "GET /feed", "HEAD /api/orders"], [], ""),
    "a file that Nuxt passes over": ({"package.json": NUXT, "pages/orders/index.vue": "<template/>", "pages/orders/-row.vue": "<template/>", "pages/-parts/list.vue": "<template/>"}, ["page /-parts/list", "page /orders"], [], ""),
    "a folder of Nuxt that is called index": ({"package.json": NUXT, "pages/index.vue": "<template/>", "pages/index/[shop].vue": "<template/>", "server/api/index/orders.get.ts": EVENT}, ["GET /api/index/orders", "page /", "page /[shop]"], [], ""),
    "a sign of SvelteKit in its code": ({"package.json": KIT, "src/routes/[x+2e]well-known/security.txt/+server.ts": GET}, ["GET /.well-known/security.txt"], [], ""),
    "files of Remix beside a route": (
        {"package.json": REMIX, "app/routes/orders/route.tsx": LOADER, "app/routes/orders/queries.ts": LOADER, "app/routes/_auth.api.me.ts": LOADER, "app/routes/orders/login.server.ts": LOADER}, ["GET /api/me", "GET /orders"], [], ""),
    "a route below another in React Router's list": (
        {"package.json": ROUTER, "app/routes.ts": "import { route } from '@react-router/dev/routes';\nexport default [route('/orders', './orders.ts', [route('/orders/export', './export.ts')])];\n", "app/orders.ts": LOADER, "app/export.ts": LOADER},
        ["GET /orders", "GET /orders/export"], [], ""),
    "a helper of Astro": ({"package.json": package("astro"), "src/pages/orders.json.ts": GET, "src/pages/_lib/fetch.ts": GET}, ["GET /orders.json"], [], ""),
    "a function of Netlify that names its address": (
        {"netlify/functions/orders.mts": "export default async (request: Request) => new Response();\nexport const config = { path: '/api/orders' };\n", "netlify/functions/hello/hello.js": "exports.handler = async () => ({ statusCode: 200 });\n",
         "netlify/functions/lib/db.js": "exports.handler = async () => null;\n"}, ["ALL /.netlify/functions/hello", "ALL /api/orders"], [], ""),
    "a function of Vercel beside its helpers": ({"vercel.json": "{}", "api/orders.ts": ASKED, "api/_lib/db.ts": ASKED}, ["ALL /api/orders"], [], ""),
    "a function in api that no host is named for": ({"package.json": package("pg"), "api/orders.ts": ASKED}, [], ["ALL /api/orders"], ""),
    "a router and a middleware of Express in api": (
        {"package.json": EXPRESS, "server.js": APP % "app.use('/orders', require('./api/orders'));\n", "api/orders.js": "const router = require('express').Router();\nrouter.get('/list', list);\nmodule.exports = router;\n",
         "api/errors.js": "module.exports = (error, req, res, next) => res.end();\n"}, ["GET /orders/list"], [], ""),
    "a client in server/api": ({"package.json": package("axios"), "src/server/api/client.ts": "export default (path) => fetch(path);\n"}, [], [], ""),
    "a client in pages/api": ({"package.json": package("vite"), "src/pages/api/index.tsx": "export default function Docs() {\n  return <p>API</p>;\n}\n"}, [], [], ""),
    "a router of HonoX": ({"package.json": package("honox", "hono"), "app/routes/orders.ts": "import { Hono } from 'hono';\nconst app = new Hono();\napp.get('/', (c) => c.json([]));\nexport default app;\n"}, [], ["GET /"], ""),
    "a route of TanStack Start beside a page": (
        {"package.json": package("@tanstack/react-start"), "src/routes/index.tsx": "export const Route = createFileRoute('/')({ component: Home });\n", "src/routes/orders.ts": "export const Route = createFileRoute('/orders')({ server: { handlers: { GET: list } } });\n"},
        ["page /"], [], "TanStack Start's server routes are not in this list: read the handlers of each route."),
}
SERVED = {
    "Express": ({"package.json": EXPRESS, "app.js": APP % "app.use('/files', auth, express.static('files'));\nconst v1 = express.Router();\nv1.use('/docs', express.static('docs'));\napp.use('/v1', v1);\n"}, ["GET /files/*", "GET /v1/docs/*"], [], ""),
    "Express with a list": ({"package.json": EXPRESS, "app.js": APP % "app.use(['/a', '/b'], express.static('files'));\n"}, ["GET /a/*", "GET /b/*"], [], ""),
    "Express with a list behind it": ({"package.json": EXPRESS, "app.js": APP % "app.use('/files', [auth, express.static('files')]);\n"}, [], [], SERVES % "app.js:3"),
    "Hono": (
        {"package.json": HONO, "src/index.ts": "import { Hono } from 'hono';\nimport { serveStatic } from 'hono/bun';\nconst app = new Hono();\nconst admin = new Hono();\nadmin.use('/files/*', serveStatic({ root: './' }));\n"
         "app.use('/favicon.ico', serveStatic({ path: './favicon.ico' }));\napp.route('/admin', admin);\nexport default app;\n"}, ["GET /admin/files/*", "GET /favicon.ico"], [], ""),
    "Koa": ({"package.json": package("koa", "koa-static"), "app.js": "const Koa = require('koa');\nconst app = new Koa();\napp.use(require('koa-static')('files'));\napp.listen(3000);\n"}, [], [], SERVES % "app.js:3"),
    "Fastify": ({"package.json": package("fastify", "@fastify/static"), "app.js": "const app = require('fastify')();\napp.register(require('@fastify/static'), { root: '/www', prefix: '/files' });\napp.listen({ port: 3000 });\n"}, [], [], SERVES % "app.js:2"),
    "NestJS": (
        {"package.json": package("@nestjs/core"), "src/main.ts": "import { NestFactory } from '@nestjs/core';\nimport { AppModule } from './app.module';\nconst app = await NestFactory.create(AppModule);\napp.useStaticAssets('public');\nawait app.listen(3000);\n",
         "src/app.module.ts": "@Module({})\nexport class AppModule {}\n"}, [], [], SERVES % "src/main.ts:4"),
    "FastAPI": (
        {"main.py": "from fastapi import FastAPI\nfrom admin import admin\napp = FastAPI()\napp.mount('/admin', admin)\n",
         "admin.py": "from fastapi import FastAPI\nfrom fastapi.staticfiles import StaticFiles\nadmin = FastAPI()\nadmin.mount('/files', StaticFiles(directory='files'))\n"}, ["GET /admin/files/*"], [], ""),
    "Starlette": (
        {"main.py": "from starlette.applications import Starlette\nfrom starlette.routing import Mount\nfrom starlette.staticfiles import StaticFiles\napp = Starlette(routes=[Mount('/files', app=StaticFiles(directory='files'))])\n"}, ["GET /files/*"], [], ""),
    "aiohttp": ({"main.py": "from aiohttp import web\napp = web.Application()\napp.router.add_static('/files', 'files')\nweb.run_app(app)\n"}, [], [], SERVES % "main.py:3"),
    "gin": (
        {"go.mod": "module shop\n", "main.go": 'package main\nimport (\n\t"github.com/gin-gonic/gin"\n)\nfunc main() {\n\tr := gin.New()\n\tadmin := r.Group("/admin")\n\tadmin.Static("/files", "files")\n\tadmin.StaticFile("/logo.png", "logo.png")\n\tr.Run()\n}\n'},
        ["GET /admin/files/*", "GET /admin/logo.png"], [], ""),
    "Echo": (
        {"go.mod": "module shop\n", "main.go": 'package main\nimport (\n\t"github.com/labstack/echo/v4"\n)\nfunc main() {\n\te := echo.New()\n\tapi := e.Group("/api")\n\tapi.Static("/files", "files")\n\te.File("/", "index.html")\n\te.Start(":80")\n}\n'},
        ["GET /", "GET /api/files/*"], [], ""),
    "Axum": (
        {"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": 'mod admin;\nasync fn main() {\n    let app = Router::new().nest("/admin", admin::router()).nest_service("/files", ServeDir::new("files"));\n    axum::serve(listener, app).await.unwrap();\n}\n',
         "src/admin.rs": 'pub fn router() -> Router {\n    Router::new().nest_service("/docs", ServeDir::new("docs"))\n}\n'}, ["GET /admin/docs/*", "GET /files/*"], [], ""),
    "Axum with a folder in a variable": (
        {"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": 'async fn main() {\n    let files = ServeDir::new("files");\n    let app = Router::new().fallback_service(files);\n    axum::serve(listener, app).await.unwrap();\n}\n'}, [], [], SERVES % "src/main.rs:2"),
    "Actix": (
        {"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": 'async fn main() {\n    HttpServer::new(|| App::new().service(web::scope("/shop").service(Files::new("/files", "files")))).run().await;\n}\n'}, ["GET /shop/files/*"], [], ""),
}
READ = {
    **{f"a name behind a star, {how}": (
        {"package.json": EXPRESS, "src/index.ts": "import express from 'express';\nimport { ordersRouter } from './routes';\nconst app = express();\napp.use('/orders', ordersRouter);\napp.listen(3000);\n", "src/routes/index.ts": "export * from './orders';\n",
         "src/routes/orders.ts": f"import {{ Router }} from 'express';\n{text}"}, ["GET /orders/list"], [], "") for how, text in (
        ("handed out where it stands", "export const ordersRouter = Router();\nordersRouter.get('/list', list);\n"), ("handed out below", "const ordersRouter = Router();\nordersRouter.get('/list', list);\nexport { ordersRouter };\n"))},
    "a name that one file hands out behind stars, and one that two do": (
        {"package.json": EXPRESS, "src/index.ts": "import express from 'express';\nimport { billsRouter, router } from './routes';\nconst app = express();\napp.use('/bills', billsRouter);\napp.use('/orders', router);\napp.listen(3000);\n",
         "src/routes/index.ts": "export * from './bills';\nexport * from './orders';\nexport * from './users';\n"}
        | {f"src/routes/{file}.ts": f"import {{ Router }} from 'express';\nexport const {name} = Router();\n{name}.get('/{file}', list);\n" for file, name in (("bills", "billsRouter"), ("orders", "router"), ("users", "router"))},
        ["GET /bills/bills"], ["GET /orders", "GET /users"], ""),
    "a router that waits for its functions": (
        {"package.json": package("express", "express-async-router"), "app.ts": "import express from 'express';\nimport { AsyncRouter } from 'express-async-router';\nconst app = express();\nconst api = AsyncRouter();\napi.get('/orders', list);\napp.use('/api', api);\napp.listen(3000);\n"},
        ["GET /api/orders"], [], ""),
    "Hono's address in front of a router with a name of its own": (
        {"package.json": HONO, "src/index.ts": "import { Hono } from 'hono';\nconst app = new Hono();\nconst api = app.basePath('/api');\napi.get('/orders', list);\napp.get('/health', ok);\nexport default app;\n"}, [], ["GET /api/orders", "GET /health"], ""),
    "a blueprint of Sanic": ({"server.py": "from sanic import Blueprint, Sanic\nbp = Blueprint('orders', url_prefix='/orders')\n@bp.get('/list')\nasync def listed(request): ...\napp = Sanic('shop')\napp.blueprint(bp)\n"}, ["GET /orders/list"], [], ""),
    "a version of Sanic": ({"server.py": "from sanic import Sanic\napp = Sanic('shop')\n@app.get('/orders', version=1)\nasync def listed(request): ...\n"}, [], ["GET /orders"], ""),
    "a resource with several addresses": (
        {"app.py": "from flask import Flask\nfrom flask_restx import Api, Resource\napp = Flask(__name__)\napi = Api(app)\n@api.route('/cats', '/kittens')\nclass Cats(Resource):\n    def get(self): ...\n"}, ["GET /cats", "GET /kittens"], [], ""),
    "an own function that adds a route": (
        {"app.py": "from flask import Flask\napp = Flask(__name__)\ndef api(path):\n    return app.route('/api' + path)\n@api('/orders')\ndef listed(): ...\n@app.get('/health')\ndef ok(): ...\n"}, ["GET /health"], [], "Not every route could be read in app.py (see api): list them by hand."),
}


FAST = "from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('')\ndef listed(): ...\n"
FASTAPI = "from fastapi import FastAPI\nfrom fastapi.staticfiles import StaticFiles\nfrom orders import router\napp = FastAPI()\napp.include_router(router, prefix='/orders')\n%s"
FRONT = "Addresses that all pages have in front are not in this list: read %s."
LEFT = "%s left out: they show the product, they are not it."


def pages(settings: str, text: str, needs: str = NEXT) -> dict[str, str]:
    """An app of Next whose settings say this, with an Express server beside it."""
    return {"package.json": needs, settings: text, "app/orders/page.tsx": PAGE, "app/api/orders/route.ts": GET, "server.js": APP % "app.get('/health', ok);\n"}


BEHIND = (["GET /health"], ["GET /api/orders", "page /orders"])
USUAL = {
    "Next with an address in front": (pages("next.config.js", "module.exports = { basePath: '/shop' };\n"), *BEHIND, FRONT % "basePath in next.config.js"),
    "Next with a name in front": (pages("next.config.mjs", "const basePath = live ? '/shop' : '';\nexport default { basePath, reactStrictMode: true };\n"), *BEHIND, FRONT % "basePath in next.config.mjs"),
    "Next that takes its settings from another file": (pages("next.config.js", "const shared = require('./shared');\nmodule.exports = { ...shared };\n") | {"shared.js": "module.exports = { basePath: '/shop' };\n"}, *BEHIND, FRONT % "basePath in shared.js"),
    "Next with what the environment puts in front": (pages("next.config.js", "module.exports = { basePath: process.env.BASE_PATH || '' };\n"), ["GET /api/orders", "GET /health", "page /orders"], [], FRONT % "basePath in next.config.js"),
    "SvelteKit with an address in front": (
        {"package.json": KIT, "svelte.config.js": "const config = { kit: { paths: { base: dev ? '' : '/shop' } } };\nexport default config;\n", "src/routes/orders/+server.ts": GET}, [], ["GET /orders"], FRONT % "base in svelte.config.js"),
    "Next that once had an address in front": (pages("next.config.js", "module.exports = {\n  // basePath: '/shop',\n};\n"), ["GET /api/orders", "GET /health", "page /orders"], [], ""),
    "two apps of Next, one with an address in front": (
        {"package.json": package(), "apps/web/package.json": NEXT, "apps/web/next.config.js": "module.exports = { basePath: '/shop' };\n", "apps/web/app/orders/page.tsx": PAGE,
         "apps/admin/package.json": NEXT, "apps/admin/next.config.js": "module.exports = {};\n", "apps/admin/app/staff/page.tsx": PAGE}, ["page /staff"], ["page /orders"], FRONT % "basePath in apps/web/next.config.js"),
    "Nuxt with an address in front": (
        {"package.json": NUXT, "nuxt.config.ts": "export default defineNuxtConfig({ app: { baseURL: '/portal/' } });\n", "pages/orders.vue": "<template/>", "server/api/orders.get.ts": EVENT}, [], ["GET /api/orders", "page /orders"], FRONT % "baseURL in nuxt.config.ts"),
    "Astro with an address in front, beside a function of Netlify": (
        {"package.json": package("astro"), "astro.config.mjs": "export default defineConfig({ base: '/docs' });\n", "src/pages/orders.json.ts": GET, "netlify/functions/hello.js": "exports.handler = async () => ({ statusCode: 200 });\n"},
        ["ALL /.netlify/functions/hello"], ["GET /orders.json"], FRONT % "base in astro.config.mjs"),
    "React Router with an address in front": (
        {"package.json": package("react-router-dom", "express"), "src/main.tsx": "render(<BrowserRouter basename=\"/app\"><App /></BrowserRouter>);\n", "src/App.tsx": "export const App = () => <Routes><Route path=\"/orders\" element={<Orders />} /></Routes>;\n",
         "server.js": APP % "app.get('/api/orders', list);\n"}, ["GET /api/orders"], ["page /orders"], FRONT % "what the router is given in src/main.tsx"),
    "Vue's router with the address of Vite": (
        {"package.json": package("vue-router"), "web/vite.config.ts": "export default defineConfig({ base: '/admin/' });\n", "src/router.ts": "export default createRouter({ history: createWebHistory(import.meta.env.BASE_URL), routes: [{ path: '/orders', component: Orders }] });\n"},
        [], ["page /orders"], FRONT % "base in web/vite.config.ts"),
    "functions of Vercel that ask for nothing": (
        {"package.json": package("@vercel/node", "vite"), "api/og.tsx": "export default async function handler() {\n  return new ImageResponse(<p>Shop</p>);\n}\n", "api/config.ts": GET, "api/time.js": "import { now } from './clock.js';\nexport default () => new Response(now());\n",
         "api/now.ts": "const handler = async () => new Response('now');\nexport default handler;\n", "api/clock.js": "export default function now() {\n  return Date.now();\n}\n"}, ["ALL /api/now", "ALL /api/og", "ALL /api/time", "GET /api/config"], [], ""),
    "functions of Netlify that a clock starts": (
        {"netlify.toml": "[functions.\"nightly\"]\n  schedule = \"@daily\"\n[functions.\"hello\"]\n  node_bundler = \"esbuild\"\n", "netlify/functions/nightly.ts": "export default async () => clean();\n", "netlify/functions/hourly.ts": "export const handler = schedule('@hourly', clean);\n",
         "netlify/functions/weekly.mts": "export default async (request: Request) => clean();\nexport const config: Config = { schedule: '@weekly' };\n", "netlify/functions/hello.ts": "export default async () => new Response();\n"},
        ["ALL /.netlify/functions/hello", "schedule @daily", "schedule @hourly", "schedule @weekly"], [], ""),
    "a function of Netlify with its methods": (
        {"netlify/functions/items.mts": "export default async (request: Request) => new Response();\nexport const config = {\n  method: ['GET', 'POST'],\n  path: '/items',\n};\n"}, ["GET|POST /items"], [], ""),
    "FastAPI's front end": ({"main.py": FASTAPI % "app.frontend('/', directory='dist', fallback='index.html')\n", "orders.py": FAST}, ["GET /*", "GET /orders"], [], ""),
    "FastAPI's front end on a router": ({"main.py": FASTAPI % "", "orders.py": f"{FAST}router.frontend('/ui', directory=DIST)\n"}, ["GET /orders", "GET /orders/ui/*"], [], ""),
    "FastAPI with an address by its name": ({"main.py": FASTAPI % "app.mount(app=StaticFiles(directory='files'), path='/files')\n", "orders.py": FAST}, ["GET /files/*", "GET /orders"], [], ""),
    "Flask-RESTX that ends a request": (
        {"app.py": "from flask import Flask\nfrom flask_restx import Api\nfrom cats import api as cats\napp = Flask(__name__)\napi = Api(app)\napi.add_namespace(cats, path='/cats')\n",
         "cats.py": "from flask_restx import Namespace, Resource\napi = Namespace('cats')\n@api.route('/<id>')\nclass Cat(Resource):\n    def put(self, id):\n        return save(api.payload) or api.abort(404)\n"}, ["PUT /cats/<id>"], [], ""),
    **{f"Django with files, {how}": (
        {"config/settings.py": "ROOT_URLCONF = 'config.urls'\n", "config/urls.py": "from django.conf import settings\nfrom django.conf.urls.static import static\nfrom django.urls import path\nfrom shop import views\nurlpatterns = [path('orders/', views.listed)]\n"
         f"if settings.DEBUG:\n    urlpatterns += {files}\n", "shop/views.py": "def listed(request): ...\n"}, ["ALL /orders/"], [], SERVES % "config/urls.py:7") for how, files in (
        ("as the settings say", "static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)"), ("by their address", "static('/media/', document_root='media')"), ("of its apps", "staticfiles_urlpatterns()"))},
    "a page of Next below docs": (
        {"package.json": package(), "apps/web/package.json": NEXT, "apps/web/app/docs/page.tsx": PAGE, "apps/web/app/api/samples/route.ts": GET, "apps/docs/package.json": NEXT, "apps/docs/app/guide/page.tsx": PAGE},
        ["GET /api/samples", "page /docs"], [], LEFT % "1 way in under docs"),
    "a router in a folder called samples": (
        {"package.json": EXPRESS, "app.js": APP % "app.use('/samples', require('./routes/samples'));\n", "routes/samples/index.js": "const router = require('express').Router();\nrouter.get('/list', list);\nmodule.exports = router;\n",
         "examples/server.js": APP % "app.get('/demo', demo);\n"}, ["GET /samples/list"], [], LEFT % "1 way in under examples"),
    "an app of Django called snippets": (
        {"config/settings.py": "ROOT_URLCONF = 'config.urls'\n", "config/urls.py": "from django.urls import include, path\nfrom config import views\nurlpatterns = [path('health/', views.ok), path('code/', include('snippets.urls'))]\n", "config/views.py": "def ok(request): ...\n", "snippets/urls.py": "from django.urls import path\nfrom snippets import views\nurlpatterns = [path('new/', views.new)]\n",
         "snippets/views.py": "def new(request): ...\n", "snippets/models.py": "from django.db import models\nclass Snippet(models.Model):\n    code = models.TextField()\n"}, ["ALL /code/new/", "ALL /health/", "table Snippet"], [], ""),
}


@pytest.mark.parametrize("case", [*PLACED, *SERVED, *READ, *USUAL])
def test_an_address_is_right_marked_or_named_as_left_out(tmp_path, case):
    files, certain, marked, said = (PLACED | SERVED | READ | USUAL)[case]
    found = routes(tmp_path, files, "page", "schedule", "table")
    assert found[:2] == (certain, marked) and said in found[2]


# What a file of settings, or one of its like, adds without the address standing anywhere that is read.
ADDED = {
    "next.config.js": "module.exports = { async rewrites() { return rules; } };\n", "astro.config.mjs": "export default defineConfig({ redirects: { '/old': '/new' } });\n", "nuxt.config.ts": "export default defineNuxtConfig({ serverHandlers: [{ route: '/x', handler: './x.ts' }] });\n",
    "svelte.config.js": "export default { kit: { files: { routes: 'src/pages' } } };\n", "react-router.config.ts": "export default { appDirectory: 'src' };\n", "integrations/shop.mjs": "export default () => injectRoute({ pattern: '/x', entrypoint: './x.ts' });\n",
    "vercel.json": '{"rewrites": [{"source": "/a", "destination": "/b"}]}\n', "netlify.toml": '[[redirects]]\nfrom = "/a"\nto = "/b"\n', "serverless.yml": "functions:\n  list:\n    events:\n      - http: GET /orders\n", "template.yaml": "Resources:\n  List:\n    Type: AWS::Serverless::Function\n"}


@pytest.mark.parametrize("name", ADDED)
def test_what_settings_add_is_said(tmp_path, name):
    assert SETS % name in routes(tmp_path, {name: ADDED[name], "src/shop.js": "export const open = 1;\n"})[2]


@pytest.mark.parametrize("files,said", [
    ({"package.json": NEXT, "next.config.js": "const base = require('./base');\nmodule.exports = { ...base };\n", "base.js": "module.exports = { basePath: '/shop' };\n"}, "Addresses that all pages have in front are not in this list: read basePath in base.js."),
    ({"package.json": NEXT, "app/api/orders/route.ts": "export * from '../../../lib/orders';\n", "lib/orders.ts": GET}, "Not every route could be read in app/api/orders/route.ts: list them by hand."),
    ({"package.json": NEXT, "app/sitemap.ts": "export default function sitemap() {\n  return [];\n}\n"}, "Files that Next writes, such as /sitemap.xml, are not in this list: read sitemap, robots and their like in app."),
    ({"package.json": package("nitropack"), "api/orders.ts": EVENT}, "Routes in folders of Nitro are not in this list: read each file there."),
    ({"package.json": package("expo-router"), "app/orders+api.ts": GET}, "Routes that Expo answers are not in this list: read each file whose name ends in +api."),
    ({"package.json": package("@tsed/common"), "src/orders.ts": "export class Orders {}\n"}, "Routes in @tsed/common are not in this list: read its route files or run its own listing."),
    ({"package.json": EXPRESS, "app.js": APP % "app.options('/orders', allow);\n"}, "Answers to HEAD and OPTIONS are not in this list: read each one."),
    ({"package.json": NUXT, "nuxt.config.ts": "export default defineNuxtConfig({ ignore: live ? ['pages/demo/**'] : [] });\n", "pages/demo/index.vue": "<template/>"}, SETS % "nuxt.config.ts"),
    ({"schema.sql": "CREATE TABLE orders (id int);\n", "shop.py": "TOTAL = 1\n"}, NONE % "1 code file")],
    ids=["settings of another file", "a star", "files that Next writes", "Nitro alone", "Expo", "a package", "OPTIONS", "pages that Nuxt leaves out", "tables alone"])
def test_what_is_not_read_has_a_line(tmp_path, files, said):
    assert said in routes(tmp_path, files)[2]


@pytest.mark.parametrize("files,word", [
    ({"package.json": EXPRESS, "api/index.ts": "export * from './orders';\n", "api/orders.ts": "export const open = 1;\n"}, "api/index.ts"),
    ({"package.json": EXPRESS, "src/functions/index.ts": "export * from './orders';\n", "src/functions/orders.ts": "export const open = 1;\n"}, "functions/index.ts"),
    ({"package.json": package("express", "@medusajs/admin-sdk"), "app.js": APP % ""}, "@medusajs"),
    ({"package.json": NEXT, "next.config.js": "const base = require('./base');\nmodule.exports = { ...base, basePath: '/shop' };\n", "base.js": "module.exports = { basePath: '/a' };\n"}, "base.js"),
    (pages("next.config.mjs", "import { wrapped } from './wrapped.mjs';\nexport default wrapped({});\n") | {"wrapped.mjs": "export function wrapped(config) {\n  if (config.basePath) {\n    process.env.BASE = config.basePath\n  }\n  return config;\n}\n"}, "in front"),
    ({"package.json": package("astro"), "astro.config.mjs": "export default defineConfig({ markdown: { plugins: [[links, { base: DOCS }]] } });\n", "src/pages/orders.json.ts": GET}, "in front"),
    ({"shop/views.py": "from django.templatetags.static import static\ndef logo(request):\n    return static(settings.LOGO)\n"}, "Files served")],
    ids=["a star in a folder that no host reads", "a star among functions", "a package without routes", "settings that say it themselves", "a helper that asks for the base path", "a plugin with a base of its own", "the address of one file"])
def test_no_line_names_what_it_is_not_about(tmp_path, files, word):
    assert word not in routes(tmp_path, files)[2]
