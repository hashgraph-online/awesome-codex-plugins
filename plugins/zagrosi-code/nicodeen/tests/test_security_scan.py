"""Every way into a project is listed, harmless code is not, no secret is shown, and each way in keeps one proven answer."""

import base64
import hashlib
import json
import re

import pytest

from forge_test_helpers import ROOT, SCRIPT, run_raw
from runtime_support import load_runtime
from test_undo import git, write

SUPABASE = {"supabase/config.toml": "project_id = 'x'\n"}
# Joined here, so that no scanner takes this file for a leak.
STRIPE = "sk" + "_live_" + "A1b2C3d4E5f6G7h8I9j0"
WORD = "h7Gk29ds"
ODD = "h7$Gk29ds"
KEY_BODY = "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7VJTUt9Us8cKjMzEfYyjiWA4R4bM2bS1GB4t7NXp98C3SC6dVMvDu"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def scan(forge, tmp_path):
    root = (tmp_path / "app").resolve()
    root.mkdir()

    def run(files):
        write(root, files)
        return forge.security_scan.scan(root)[0]

    run.root = root
    return run


def doors(report):
    return sorted((f"{row['method']} {row['path']}", bool(row["check"])) for row in report["doors"])


@pytest.mark.parametrize("files,found", [
    ({"app/(shop)/api/orders/[id]/route.ts": "export async function GET(req: Request): Promise<{ ok: boolean }> {\n  await requireUser();\n}\n"
      "export const DELETE = async () => {\n  await db.drop();\n};\n"}, [("DELETE /api/orders/[id]", False), ("GET /api/orders/[id]", True)]),
    ({"app/api/auth/route.ts": "const handler = NextAuth(options);\nexport { handler as GET, handler as POST };\n"}, [("GET /api/auth", False), ("POST /api/auth", False)]),
    ({"pages/api/users/index.ts": "export default async function handler(req, res) {\n  const session = await getServerSession(req, res);\n}\n"}, [("ALL /api/users", True)]),
    ({"src/routes/pay/+server.ts": "export const POST = async ({ request }) => {};\n", "src/routes/pay/+page.server.ts": "export const actions = {\n  default: async () => {},\n};\n"},
     [("ACTIONS /pay", False), ("POST /pay", False)]),
    ({"app/routes/orders.$id.tsx": "export async function loader() {}\nexport const action = async () => { await requireUserId(request); };\n"}, [("ACTION /orders/$id", True), ("LOADER /orders/$id", False)]),
    ({"server/api/users.ts": "export default defineEventHandler(async (event) => {});\n"}, [("ALL /api/users", False)]),
    ({"src/pages/feed.ts": "export async function GET() {}\n"}, [("GET /feed", False)]),
    ({"supabase/functions/notify/index.ts": "Deno.serve(async (req) => {});\n"}, [("ALL /notify", False)]),
    ({"src/app.js": 'const { login } = require("./login");\nconst app = express();\napp.get("/me", requireAuth, show);\napp.post("/login", login);\n', "src/login.js": "function login(req, res) {\n  res.end();\n}\nmodule.exports = { login };\n"},
     [("GET /me", True), ("POST /login", False)]),
    ({"src/app.js": 'import { update } from "./me.js";\nconst app = express();\napp.put("/me", update);\n', "src/me.js": "export async function update(req, res)\n{\n  if (!req.user) return res.end();\n}\n"}, [("PUT /me", True)]),
    ({"src/app.ts": 'const app = new Hono()\n  .get("/a", (c) => c.text("a"))\n  .post("/b", authMiddleware, (c) => c.text("b"));\n'}, [("GET /a", False), ("POST /b", True)]),
    ({"app/actions.ts": '"use server";\nexport async function rename(name: string) {\n  await db.rename(name);\n}\nexport const wipe = authedAction(async () => {});\n'},
     [("action rename", False), ("action wipe", True)]),
    ({"app/page.tsx": 'async function save(form: FormData) {\n  "use server";\n  await db.save(form);\n}\n'}, [("action save", False)]),
    ({"server/post.ts": "export const post = router({\n  all: publicProcedure.query(() => []),\n  add: protectedProcedure.mutation(() => 1),\n});\n"},
     [("protectedProcedure add", True), ("publicProcedure all", False)]),
    ({"convex/notes.ts": "export const list = query({ args: {}, handler: async (ctx) => {} });\n"}, [("query list", False)]),
    ({"functions/src/index.ts": "export const pay = functions.https.onCall(async (data, context) => {\n  if (!context.auth) throw new Error();\n});\n"}, [("onCall pay", True)]),
    ({"src/users.controller.ts": '@Controller("users")\nexport class UsersController {\n  @UseGuards(JwtGuard)\n  @Get(":id")\n  one() {}\n\n  @Delete(":id")\n  drop() {}\n}\n'},
     [("DELETE /users/:id", False), ("GET /users/:id", True)]),
    ({"api.py": '@app.get("/items/{id}")\nasync def one(id: int, user=Depends(get_current_user)):\n    return 1\n\n\n@app.route("/pay", methods=["POST", "PUT"])\ndef pay():\n    return 2\n'},
     [("GET /items/{id}", True), ("POST|PUT /pay", False)]),
    ({"shop/urls.py": 'from . import views\nurlpatterns = [\n    path("admin/", admin.site.urls),\n    path("me/", views.me),\n    path("all/", views.All.as_view()),\n    path("api/", include("api.urls")),\n]\n',
      "shop/views.py": "@login_required\ndef me(request):\n    return 1\n\n\nclass All(View):\n    def get(self, request):\n        return 2\n"}, [("ALL /all/", False), ("ALL /me/", True)]),
    ({"main.go": 'func main() {\n\tmux.HandleFunc("POST /orders", create)\n\tr.Get("/me", requireUser(me))\n}\nfunc create(w http.ResponseWriter, r *http.Request) {\n\tsave(r)\n}\n'},
     [("GET /me", True), ("POST /orders", False)]),
    ({"src/main.rs": 'fn app() -> Router {\n    Router::new()\n        .route("/me", get(me).post(rename))\n}\nasync fn me(user: AuthUser) -> String {\n    user.name\n}\n'
      'async fn rename(body: String) {\n    save(body);\n}\n\n#[delete("/all")]\nasync fn wipe() {\n    drop();\n}\n'}, [("DELETE /all", False), ("GET /me", True), ("POST /me", False)]),
], ids=lambda value: next(iter(value)) if isinstance(value, dict) else "")
def test_each_framework_shows_its_doors(scan, files, found):
    assert doors(scan(files)) == found


def listed(report):
    """Every door by its method and address, and whether it asks."""
    return ", ".join(sorted(f"{row['method']} {row['path']}" + (" asks" if row["check"] else "") for row in report["doors"]))


@pytest.mark.parametrize("files,found", [
    ({"routes/orders.js": 'const router = express.Router();\nconst c = require("../controllers/orders");\nrouter.route("/").get(c.list).post(c.add);\nrouter.route("/:id")\n  .all(requireUser)\n  .delete(c.drop);\n',
      "controllers/orders.js": "exports.list = async (req, res) => res.json(1);\nexports.add = async (req, res) => {\n  if (!req.user) return res.end();\n};\n"},
     "DELETE /:id asks, GET /, POST / asks"),
    ({"src/server.ts": "export class Server {\n  private app = express();\n  constructor() {\n    this.app.get('/me', this.me);\n  }\n  me = async (req, res) => res.json(req.user);\n}\n"}, "GET /me asks"),
    ({"app.js": 'const app = require("express")();\nconst API = "/api";\napp.get(["/a", "/b"], (req, res) => res.end());\napp.get(/fly$/, (req, res) => res.end());\napp.post(API + "/c", (req, res) => res.end());\n'
      'app.put(`${API}/d`, (req, res) => res.end());\napp.post(ROUTES.pay, (req, res) => res.end());\napp.use("/raw", (req, res) => res.json(1));\napp.use("/log", (req, res, next) => next());\n'},
     "ALL /raw, GET /a, GET /b, GET /fly$/, POST ${ROUTES.pay}, POST /api/c, PUT /api/d"),
    ({"app.js": 'const app = express();\nconst admin = express.Router();\nadmin.get("/users", (req, res) => res.end());\napp.use("/admin", requireAdmin, admin);\n'}, "GET /admin/users asks"),
    ({"app.ts": 'const app = express();\nconst protectRoute = (req, res, next) => (req.user ? next() : res.sendStatus(401));\nconst basePath = process.env.BASE;\nconst apiPath = (name) => `/api/${name}`;\n' + "".join(
        f'const {name} = express.Router();\n{name}.get("/{name}", (req, res) => res.end());\napp.use({front}, {name});\n' for name, front in (("one", "protectRoute"), ("two", "protectRoute as RequestHandler"), ("three", "[protectRoute, log]"), ("four", "basePath as string"), ("five", '[apiPath("five"), "/old"]'), ("six", "[log, protectRoute]")))},
     'GET /${apiPath("five")}/five, GET /${basePath}/four, GET /old/five, GET /one asks, GET /six asks, GET /three asks, GET /two asks'),
    ({"app.js": 'const cartRoute = require("./carts");\nconst app = express(), userRoute = express.Router(), orderRoute = express.Router(), lineRoute = express.Router();\nuserRoute.get("/users", list);\norderRoute.get("/orders", list);\nlineRoute.get("/lines", list);\napp.use(userRoute, orderRoute);\napp.use(cartRoute, lineRoute);\n',
      "carts.js": 'const { Router } = require("express");\nconst carts = Router();\ncarts.get("/carts", list);\nmodule.exports = carts;\n'}, "GET /carts, GET /lines, GET /orders, GET /users"),
    ({"app.js": 'const app = express(), api = new Router({ prefix: "/api" });\napi.get("/me", (req, res) => res.end());\napp.use("/v1", api);\napp.use(["/v2", "/v3"], requireUser, api);\n'},
     "GET /v1/api/me, GET /v2/api/me asks, GET /v3/api/me asks"),
    ({"src/orders.ts": 'export default async function orders(app: FastifyInstance) {\n  app.route({\n    method: ["POST", "PUT"],\n    url: "/pay",\n    async handler(req) { return 1; },\n  });\n'
      '  app.get<{ Params: P }>("/x", { onRequest: [app.authenticate] }, async (req) => 1);\n}\n'}, "GET /x asks, POST /pay, PUT /pay"),
    ({"src/app.ts": 'const api = new Hono().basePath("/api");\napi.on(["PUT", "DELETE"], "/post", (c) => c.text("x"));\nconst authed = new Hono().use(authMiddleware);\nauthed.get("/me", (c) => c.text("x"));\n'
      'api.on(VERBS, "/any", list);\napi.on([...VERBS], "/all", list);\napi.on("purge", "/old", drop);\n'},
     "ALL /api/all, ALL /api/any, DELETE /api/post, GET /me asks, PURGE /api/old, PUT /api/post"),
    ({"src/app.ts": 'const app = new OpenAPIHono();\nconst list = createRoute({ method: "get", path: "/users", request: {} });\napp.openapi(list, (c) => c.json(1));\n'}, "GET /users"),
    ({"server.js": 'const orders = new Router({ prefix: "/orders" });\norders.del("/:id", async (ctx) => { ctx.body = 1; });\n'}, "DELETE /orders/:id"),
    ({"server.js": 'const router = new Router();\nrouter.get("order", "/orders/:id", requireUser, async (ctx) => { ctx.body = 1; });\n'}, "GET /orders/:id asks"),
    ({"guards.js": "exports.signedIn = async (ctx, next) => {\n  if (!ctx.state.user) ctx.throw(401);\n  await next();\n};\n",
      "server.js": 'const Router = require("@koa/router");\nconst { signedIn } = require("./guards");\nconst router = new Router();\nconst ORDER = "/orders/:id", late = process.env.LATE;\nrouter.get("news", given, news);\nrouter.get("order", ORDER, show);\nrouter.get("late", late, show);\nrouter.get("orders", ORDERS_PATH, requireUser, list);\nrouter.get("slack", signedIn, passport.authenticate("slack"));\n'},
     "GET ${ORDERS_PATH} asks, GET ${given}, GET ${late}, GET /orders/:id, GET slack asks"),
    ({"src/app.ts": 'import { list, listed } from "./routes";\nconst app = new OpenAPIHono();\nconst one = createRoute({ method: "get", path: where.one });\napp.openapi(one, (c) => c.json(1));\napp.openapi(list, (c) => c.json(1));\napp.openapi(listed, (c) => c.json(1));\n',
      "src/routes.ts": 'import { other } from "./other";\nconst ORDERS = "/orders";\nexport const list = createRoute({ method: "get", path: ORDERS });\nexport const listed = createRoute({ method: "get", path: other });\n'}, "GET ${other}, GET ${where.one}, GET /orders"),
    ({"src/app.ts": 'import { list, add, drop, news, late, kept, move } from "./routes";\nconst API = "/v2";\nconst app = new OpenAPIHono();\n' + "".join(f"app.openapi({one}, (c) => c.json(1));\n" for one in ("list", "add", "drop", "news", "late", "kept", "move", 'tell({ path: "/told" })')),
      "src/routes.ts": 'import { get } from "./lib";\nimport { API, BASE } from "./paths";\nexport const list = get({ path: "/orders", request: { query: z.object({ method: z.string(), path: z.string() }) } });\nexport const add = createRoute({ method: "post", path: "/orders" });\n'
                       'const v1 = (options) => createRoute({ ...options, path: `/v1${options.path}` });\nexport const drop = v1({ method: "delete", path: "/orders" });\n'
                       'export const news = createRoute({ method: "get", path: `${API}/news` });\nexport const late = createRoute({ method: "put", path: `${BASE}/late` });\n'
                       'function under(options) {\n  options.path = "/v1" + options.path;\n  return createRoute(options);\n}\nexport const kept = under({ method: "get", path: "/kept" });\n'
                       'const either = (live, options) => live ? createRoute({ method: "get", ...options }) : createRoute({ method: "post", ...options });\nexport const move = either(false, { path: "/move" });\n',
      "src/lib.ts": 'export function get<P extends string, R extends Omit<RouteConfig, "path" | "method"> & { path: P }>(options: R) {\n  return createRoute({ method: "get", ...options });\n}\n'}, "GET /orders, POST /orders, PUT ${BASE}/late"),
    ({"src/app.ts": 'import { list, old } from "./routes";\nimport { BASE } from "./paths";\nconst app = new OpenAPIHono();\napp.get(`${BASE}/health`, (c) => c.text("ok"));\napp.openapi(list, (c) => c.json(1));\napp.openapi(old, (c) => c.json(1));\n',
      "src/routes.ts": 'import { BASE } from "./paths";\nexport const list = createRoute({ method: "get", path: `${BASE}/orders` });\nconst v1 = (route) => ({ ...route, path: `/v1${route.path}` });\nexport const old = v1(createRoute({ method: "get", path: "/old" }));\n',
      "src/paths.ts": 'export const BASE = process.env.BASE;\n'}, "GET ${BASE}/health, GET ${BASE}/orders"),
    ({"src/app.ts": 'const tell = (options) => createRoute({ method: "patch", ...options });\nconst v1 = (options) => createRoute({ ...options, path: "/v1" + options.path });\nconst show = (options) => v1({ method: "get", ...options });\n'
                    'const low = (options) => ({ ...options, path: "/low" + options.path });\nconst put = (options) => createRoute({ ...low(options), method: "put" });\n'
                    'const late = (options) => low(createRoute({ method: "get", ...options }));\nconst high = <R extends RouteConfig>(route: R) => ({ ...route, path: `/high${route.path}` });\n'
                    'const guard = (role) => async (c, next) => c.req.path === "/open" ? next() : c.json(role, 401);\nconst safe = <R extends RouteConfig>(route: R): R => ({ ...route, middleware: [guard("admin")] });\n'
                    'const app = new OpenAPIHono();\napp.openapi(tell({ path: "/told" }), (c) => c.json(1));\napp.openapi(show({ path: "/shown" }), (c) => c.json(1));\n'
                    'app.openapi(put({ path: "/all" }), (c) => c.json(1));\napp.openapi(createRoute(low({ method: "get", path: "/some" })), (c) => c.json(1));\napp.openapi({ method: "delete", path: "/old" }, (c) => c.json(1));\n'
                    'app.openapi(late({ path: "/late" }), (c) => c.json(1));\napp.openapi(high(createRoute({ method: "get", path: "/top" })), (c) => c.json(1));\n'
                    'app.openapi(createRoute(safe({ method: "get", path: "/safe" })), (c) => c.json(1));\n'}, "DELETE /old, GET /safe, PATCH /told"),
    ({"src/app.ts": 'import { copied, joined, kept, parts, strict, tagged } from "./lib";\nconst app = new OpenAPIHono();\n' + "".join(f'app.openapi({one}({{ method: "get", path: "/{one}" }}), (c) => c.json(1));\n' for one in ("copied", "joined", "kept", "parts", "strict", "tagged")),
      "src/lib.ts": 'const low = (route) => ({ ...route, path: `/low${route.path}` });\nconst under = (path) => ({ path: `/v1${path}` });\nexport const copied = (route) => {\n  const next = { ...route };\n  return createRoute(low(next));\n};\n'
                    'export const joined = (route) => createRoute({ ...route, ...under(route.path) });\nexport const kept = (options) => createRoute({ method: options.method, path: options.path, responses: {} });\n'
                    'export const parts = ({ method, path, ...rest }) => createRoute({ method, path, ...rest });\nexport const tagged = (route) => createRoute({ ...route, tags: [route.path.split("/")[1]] });\n'
                    'const problems = (schema) => z.object({ issues: z.array(z.object({ path: z.array(z.string()) })), schema });\nexport const strict = (route) => {\n  const asked = route.request;\n  return createRoute({ ...route, responses: { ...route.responses, 422: problems(asked) } });\n};\n'}, "GET /kept, GET /parts, GET /strict, GET /tagged"),
    ({"resources/js/pages/orders.tsx": 'import { router } from "@inertiajs/react";\nexport default function Orders({ url }) {\n  const save = (order) => router.post("/orders", order);\n  return <form onSubmit={save} onReset={() => router.get(url, {})} />;\n}\n', "resources/js/add.ts": 'import { useForm, router as app } from "@inertiajs/vue3";\nexport const add = (order) => app.post("/orders", order, () => 1);\n',
      "src/index.tsx": 'import { createInertiaApp } from "@inertiajs/react";\nconst app = new Hono();\napp.get("/health", (c) => c.json(1));\n'}, "GET /health"),
    ({"src/health.js": 'module.exports = async function (fastify, options) {\n  fastify.get(options.where, async () => "ok");\n};\n'}, "GET ${options.where}"),
    ({"src/app.ts": 'const app = new OpenAPIHono();\nconst BASE = "/api";\nconst path = "/lines";\nconst add = createRoute({ request: { params: z.object({ path: z.string() }) }, method: "post", path: BASE + "/orders" });\napp.openapi(add, (c) => c.json(1));\n'
      'app.openapi(createRoute({ method: "get", path }), (c) => c.json(1));\napp.openapi(createRoute({ method: "put", path: "/late" as const }), (c) => c.json(1));\n'}, "GET /lines, POST /api/orders, PUT /late"),
    ({"server.js": 'const Router = require("@koa/router");\nconst router = new Router();\nconst ORDERS = "/orders";\nrouter.get("order", ORDERS + "/:id", show);\nrouter.get("late", BASE + LATE, late);\nrouter.get("old", /^\\/old/, old);\nrouter.get("all", paths.ALL, list);\nrouter.post("add", `${ORDERS}/new`, add);\n'},
     "GET ${BASE}${LATE}, GET ${paths.ALL}, GET /^\\/old/, GET /orders/:id, POST /orders/new"),
    ({"web.py": 'from aiohttp import web\n\nlines = app.router.add_resource("/lines")\nlines.add_route("POST", add)\ncarts = app.router.add_resource("/carts", name="carts")\ncarts.add_route("POST", add)\n'}, "ALL /carts, ALL /lines"),
    ({"main.py": 'from fastapi import FastAPI\nfrom fastapi.routing import APIRoute\nfrom models import Route\n\napp = FastAPI()\n\n\n@app.post("/trips")\ndef plan(origin: str, destination: str):\n    return Route(origin, destination)\n',
      "web.py": "import starlette.routing\n\nroutes = [starlette.routing.Route(ORDERS, orders)]\n", "late.py": "from starlette.routing import (\n    Mount,\n    Route,\n)\n\nroutes = [Route(where, late)]\n"}, "ALL ${ORDERS}, ALL ${where}, POST /trips"),
    ({"web.py": 'from aiohttp import (\n    hdrs,\n    web,\n)\n\nfor method in METHODS:\n    app.router.add_route(method, BASE + "/all", forward)\napp.router.add_route(hdrs.METH_POST, ORDERS, add)\napp.router.add_route(hdrs.METH_ANY, "/any", any)\napp.router.add_route("get", "/low", low)\napp.router.add_route("PUT", "/new", handler=put)\napp.add_routes([web.route("*", "/each", handler=each)])\n',
      "shop.py": 'app = Flask(__name__)\napp.add_url_rule("/some", view_func=some, methods=SOME)\n'}, "ALL ${BASE}/all, ALL /any, ALL /each, ALL /some, GET /low, POST ${ORDERS}, PUT /new"),
    ({"app.py": 'bp = Blueprint("bp", __name__, url_prefix="/v1")\nif DEBUG: bp.add_url_rule("/orders", view_func=orders)\nrule = bp.add_url_rule("/lines", view_func=lines)\n(bp\n .add_url_rule("/late", view_func=late))\n'}, "ALL /v1/late, ALL /v1/lines, ALL /v1/orders"),
    ({"routes.py": 'def includeme(config):\n    config.add_route("new", "/new", request_method="POST")\n'}, "POST /new"),
    ({"main.py": 'import aiohttp\nimport falcon.asgi\n\nHEALTH = "/health"\napp = falcon.asgi.App()\napp.add_route(HEALTH, Health())\n'}, "ALL /health"),
    ({"web.py": 'web = Blueprint("web", __name__)\n\n\n@web.route("/orders")\n@login_required\ndef orders():\n    pass\n', "mock.py": 'mock = Flask(__name__)\n\n\n@mock.route("/charges", methods=["POST"])\ndef charge():\n    pass\n\n\n@mock.patch("/charges/<id>")\ndef change(id):\n    pass\n'},
     "GET /orders asks, PATCH /charges/<id>, POST /charges"),
    ({"web.py": 'from aiohttp import web\n\napp.router.add_head("/a", a)\napp.add_routes([web.options("/b", b)])\n'}, "HEAD /a, OPTIONS /b"),
    ({"main.py": 'from starlette.routing import Route\n\n\nclass Orders(HTTPEndpoint):\n    async def get(self, request):\n        return 1\n\n    async def post(self, request):\n        return 2\n\n\nroutes = [Route("/orders", endpoint=Orders), Route("/token", endpoint=cors(give, ["POST", "OPTIONS"]), methods=["POST", "OPTIONS"])]\n'},
     "GET /orders, POST /orders, POST|OPTIONS /token"),
    ({"main.py": 'def orders(user=Depends(current_user)):\n    return []\n\n\napp = FastAPI(routes=[APIRoute("/orders", endpoint=orders, methods=["PUT"])])\n', "late.py": 'app = FastAPI()\n\n\ndef late(user=Depends(current_user)):\n    return []\n\n\napp.add_api_route("/late", endpoint=late)\n',
      "shop.py": 'app = Flask(__name__)\napi = Api(app)\n\n\nclass Lines(Resource):\n    def get(self):\n        return []\n\n    def post(self):\n        return []\n\n\napi.add_resource(Lines, "/lines", endpoint=LINES)\n'}, "GET /late asks, GET /lines, POST /lines, PUT /orders asks"),
    ({"main.go": 'package main\n\nfunc main() {\n\tmux := http.NewServeMux()\n\tmux.HandleFunc(http.MethodPost+" /orders", add)\n\tmux.HandleFunc(http.MethodPut+" shop.example/orders", change)\n\tmux.HandleFunc(verb+" /lines", list)\n}\n'}, "ALL /lines, POST /orders, PUT /orders"),
    ({"main.go": 'package main\n\nfunc main() {\n\thttp.HandleFunc(http.MethodPost+" /orders", add)\n\thttp.Handle(where, list)\n}\n'}, "ALL ${where}, POST /orders"),
    ({"app/routes.ts": 'import { index, prefix, route } from "@react-router/dev/routes";\nconst LOGIN = "/login";\nexport default [\n  route(LOGIN, "login.tsx"),\n  route(paths.shop, "shop.tsx", [route("orders", "orders.tsx")]),\n  ...prefix(paths.api, [route("lines", "lines.ts")]),\n'
                       '  route(null, "frame.tsx", [route("about", "about.tsx")]),\n];\n', **{f"app/{name}": "export const loader = async () => 1;\n" for name in ("login.tsx", "shop.tsx", "orders.tsx", "lines.ts", "about.tsx")}},
     "LOADER /${paths.api}/lines, LOADER /${paths.shop}, LOADER /${paths.shop}/orders, LOADER /about, LOADER /login"),
    ({"src/app.ts": 'import { Hono } from "hono";\nconst app = new Hono();\napp.get("/orders", (c) => c.json(1)).post(requireUser, (c) => c.json(2)).delete("/orders/:id", (c) => c.json(3));\n'}, "DELETE /orders/:id, GET /orders, POST /orders asks"),
    ({"server.js": 'const list = (request) => 1;\nserver.route([\n  { method: "GET", path: "/a", handler: list },\n  {\n    method: "POST",\n    // Pays an order.\n    path: "/b",\n    options: { cors: true, handler: list },\n  },\n  { url: "/c", method: "PUT", handler: list },\n]);\n'}, "GET /a, POST /b, PUT /c"),
    ({"docs.js": 'export const calls = [\n  { method: "GET", path: "/v1/orders", description: "Lists orders" },\n  { method: "POST", path: "/v1/orders", options: { body: true } },\n];\n'}, ""),
    ({"vercel.json": "{}", "api/index.js": 'const app = require("../server");\napp.use((req, res, next) => next());\nmodule.exports = app;\n', "api/ping.js": "module.exports = (req, res) => res.end();\n"}, "ALL /api/ping"),
    ({"package.json": '{"dependencies": {"next": "16"}}', "app/api/a/route.ts": "export function GET() {}\n", "app/api/_lib/route.ts": "export function GET() {}\n"}, "GET /api/a"),
    ({"main.py": 'ORDERS = "/orders"\nrouter = APIRouter(prefix="/shop")\n\n\ndef listed():\n    return []\n\n\nrouter.add_api_route("", listed)\nrouter.add_api_route(ORDERS, listed, methods=["POST"])\n'}, "GET /shop, POST /shop/orders"),
    ({"web.py": 'from aiohttp import web\n\nMETHOD = "PUT"\napp.router.add_get(where, listed)\napp.router.add_route(METHOD, ORDERS, change)\nweb.route("PATCH", late, change)\n', "main.py": 'from starlette.routing import Route, WebSocketRoute\n\nroutes = [Route(home, show), WebSocketRoute(news, tell)]\n',
      "shop.py": 'from sanic import Sanic\n\napp.add_route(show, shop, methods=["POST"])\n', "views.py": 'from .auth import auth, bp\n\n\n@bp.get(rules.login)\ndef login():\n    return 1\n\n\n@auth.route(rules.out, methods=["POST"])\n@mock.patch(NAME)\ndef leave():\n    return 1\n', "trips.py": 'from fastapi import FastAPI\n\ntrip = Route(start, end)\nplan.add_route(start, end)\n',
      "routing.py": 'from fastapi.routing import APIRoute\n\n\nclass Route(APIRoute, Timed):\n    pass\n'},
     "ALL ${ORDERS}, ALL ${home}, GET ${rules.login}, GET ${where}, PATCH ${late}, POST ${rules.out}, POST ${shop}, WEBSOCKET ${news}"),
    ({"main.go": 'package main\n\nfunc main() {\n\tapp := fiber.New()\n\tapp.All("/a", list)\n\tapp.Add(fiber.MethodPost, "/b", list)\n\tapp.Put(join("a", "b"), list)\n}\n'}, "ALL /a, POST /b, PUT ${join(\"a\", \"b\")}"),
    ({"go.mod": "module shop\n", "server.go": "package shop\n\ntype Server struct {\n\tengine *gin.Engine\n}\n", "orders.go": 'package shop\n\nfunc (s *Server) orders() {\n\ts.engine.GET("/orders", list)\n}\n'}, "GET /orders"),
    ({"src/main.rs": 'const ORDERS: &str = "/orders";\n\nfn app() -> Router {\n    trace!(GET "/logged");\n    Router::new().route(ORDERS, get(list)).route("/a", get(list))\n}\n\nfn old() -> App {\n    App::new().service(web::resource(ORDERS).route(web::post().to(add)))\n}\n'}, "GET /a, GET /orders, POST /orders"),
    ({"src/a.controller.ts": 'import { Get } from "@nestjs/common";\n@Controller({ path: "a", version: "1" })\n@UseGuards(AuthGuard("jwt"))\nexport class A {\n  @Public()\n  @Get("open")\n  open() { return 1; }\n  @Delete()\n'
      '  @ApiOperation({ summary: "}" })\n  wipe() { return 2; }\n}\n', "src/b.ts": '@Resolver()\nexport class B {\n  @Query(() => [Message])\n  all() { return 1; }\n}\n@WebSocketGateway()\nexport class C {\n'
      '  @SubscribeMessage("wipe")\n  wipe() { return 1; }\n}\n'}, "DELETE /a asks, GET /a/open, Query all, message wipe"),
    ({"server/users.ts": "export const users = t.router({ all: t.procedure.query(() => 1), posts: router({ list: publicProcedure.query(() => 1) }) });\nexport const drop = publicProcedure.input(z.string()).mutation(() => 1);\n"
      "export const publicProcedure = t.procedure.use(timing);\n"}, "procedure all, publicProcedure drop, publicProcedure posts.list"),
    ({"app/api/a/route.ts": "async function list() { await requireUser(); }\nexport { list as GET };\n", "app/api/b/route.ts": 'export { POST } from "@/lib/handlers";\n', "app/api/c/route.ts": "export const { GET } = handlers;\n",
      "lib/handlers.ts": "export async function POST() { await auth(); }\n", "app/orders/[id]/page.tsx": "export default async function Page() { return null; }\n", "app/about/page.tsx": "export default function Page() { return null; }\n",
      "app/live/page.tsx": '"use client";\nexport default async function Page() { return null; }\n', "pages/bill.tsx": "export async function getServerSideProps() { return {}; }\n", "pages/api/me.ts": "async function me(req) { return req.user; }\nexport default me;\n"},
     "ALL /api/me asks, GET /api/a asks, GET /api/c, GET /bill, GET /orders/[id], POST /api/b asks"),
    ({"app/actions.ts": '"use server";\nexport default async function wipe() {}\nasync function drop(id) {}\nexport { drop as remove };\nexport const act = actionClient.action(async () => 1);\nexport const maxDuration = 60;\n',
      "app/form.tsx": 'const Form = () => <form action={async (data) => {\n  "use server";\n  await save(data);\n}} />;\n'}, "action act, action inline, action remove, action wipe"),
    ({"src/routes/a/+page.server.ts": "export const load = async () => 1;\n", "src/routes/a/x.remote.ts": "export const one = query(z.string(), async (id) => 1);\nexport const drop = command(async () => 1);\n",
      "src/routes/b/+server.ts": "export const fallback = async () => 1;\n"}, "ALL /b, LOAD /a, command drop, query one"),
    ({"app/routes/orders/route.tsx": "export const loader = async () => 1;\n", "app/routes/_auth.orders_.$id.tsx": "export async function action() {}\n"}, "ACTION /orders/$id, LOADER /orders"),
    ({"server/api/orders/[id].delete.ts": "export default defineEventHandler(async (event) => 1);\n", "server/routes/feed.ts": "const feed = eventHandler(() => 1);\nexport default feed;\n",
      "server/api/ping.ts": "export default (event) => 'pong';\n", "server/api/kinds.ts": "export default { a: 1 };\n"}, "ALL /api/ping, ALL /feed, DELETE /api/orders/[id]"),
    ({"src/pages/api/a.ts": "export const ALL = async () => 1;\n", "src/pages/me.astro": "---\nconst me = Astro.locals.user;\n---\n<p>x</p>\n", "src/pages/index.astro": "<p>x</p>\n",
      "src/actions/index.ts": "export const server = {\n  drop: defineAction({ handler: async () => 1 }),\n};\n"}, "ALL /api/a, GET /me asks, defineAction drop"),
    ({"convex/http.ts": 'const http = httpRouter();\nhttp.route({ path: "/hook", method: "POST", handler: httpAction(async () => 1) });\n', "convex/a.ts": "export const a = authedQuery({});\nexport const b = internalMutation({});\n"}, "POST /hook, authedQuery a asks"),
    ({"functions/index.js": "exports.a = onRequest(async (req, res) => res.end());\nexports.b = functions.region(\"x\").https.onCall((data) => 1);\nexports.c = onDocumentCreated(\"x\", () => 1);\n"}, "onCall b, onRequest a"),
    ({"api/a.ts": "export default function handler(req, res) { res.end(); }\n", "netlify/functions/b.mts": "export default async (req: Request) => new Response();\n"}, "ALL /.netlify/functions/b, ALL /api/a"),
    ({"api.py": 'router = APIRouter(\n    prefix="/orders",\n    dependencies=[Depends(get_current_user)],\n)\n\n\n@router.get(\n    "/{id}",\n    response_model=Order,\n)\nasync def one(id: int):\n    return 1\n\n\n'
      'app.add_api_route("/report", report, methods=["POST"])\n\n\n@app.websocket("/ws")\nasync def ws(socket: WebSocket):\n    pass\n'}, "GET /orders/{id} asks, POST /report, WEBSOCKET /ws"),
    ({"api.py": '@app.patch("/dags/{id}", dependencies=[Depends(may_edit(method="PUT"))])\ndef change(id):\n    return 1\n\n\n@app.route("/any", methods=METHODS)\ndef any():\n    return 2\n\n\n'
      '@app.api_route("/two", methods=[HTTPMethod.GET, "DELETE"])\ndef two():\n    return 3\n'}, "ALL /any, GET|DELETE /two, PATCH /dags/{id}"),
    ({"views.py": 'bp = Blueprint("x", __name__, url_prefix="/x")\n\n\n@bp.route(\n    "/a",\n    methods=["DELETE"],\n)\ndef a():\n    pass\n\n\n@bp.route("/b")\n@roles_required("admin")\ndef b():\n    pass\n\n\n'
      'class Item(MethodView):\n    def get(self, id):\n        pass\n\n    @jwt_required()\n    def delete(self, id):\n        pass\n\n\nbp.add_url_rule("/c", view_func=Item.as_view("c"))\napi.add_resource(Item, "/d", "/e")\n'},
     "DELETE /d asks, DELETE /e asks, DELETE /x/a, DELETE /x/c asks, GET /d, GET /e, GET /x/b asks, GET /x/c"),
    ({"shop/urls.py": 'from shop import views\nrouter.register(r"orders", views.Orders)\nurlpatterns = [\n    path("me/", login_required(views.me)),\n    path("hook/", csrf_exempt(views.hook)),\n    path("board/", login_required(TemplateView.as_view())),\n'
      '    path("about/", TemplateView.as_view()),\n    path("staff/", views.staff),\n]\n', "shop/views.py": "def me(request):\n    pass\n\n\ndef hook(request):\n    pass\n\n\n@staff_member_required\ndef staff(request):\n    pass\n\n\n"
      "class Orders(ModelViewSet):\n    permission_classes = [IsAuthenticated]\n"}, "ALL /board/ asks, ALL /hook/, ALL /me/ asks, ALL /orders asks, ALL /staff/ asks"),
    ({"main.go": 'func (s *Server) routes() {\n\tr := chi.NewRouter()\n\tr.With(requireAdmin).Delete("/users/{id}", s.drop)\n\tr.Route("/orders", func(r chi.Router) {\n\t\tr.Get("/", s.list)\n\t})\n\tr.Method("DELETE", "/all", s.wipe())\n'
      '\ts.mux.HandleFunc(\n\t\t"PUT /x", s.x)\n}\n', "gin.go": 'func gin() {\n\tr := gin.Default()\n\tauthorized := r.Group("/a")\n\tauthorized.POST("/pay", pay)\n\tadmin := r.Group("/b", AuthRequired())\n\tadmin.Any("/any", h)\n'
      '\tr.Handle("DELETE", "/raw", h)\n}\n', "mux.go": 'func g() {\n\tr.HandleFunc("/books", add).Methods("POST")\n}\n'},
     "ALL /b/any asks, DELETE /all, DELETE /raw, DELETE /users/{id} asks, GET /orders, POST /a/pay, POST /books, PUT /x"),
    ({"src/main.rs": 'fn app() -> Router {\n    let orders = Router::new().route("/", get(list).post(orders::add));\n    Router::new().nest("/orders", orders).route("/x/{id}", axum::routing::delete(drop))\n}\nasync fn drop(user: Claims) {}\n',
      "src/web.rs": 'fn app() {\n    App::new().service(web::scope("/api").service(web::resource("/pay").route(web::post().to(pay)))).route("/me", web::get().to(me));\n}\n\n#[route("/multi", method = "GET", method = "POST")]\nasync fn multi() {}\n'},
     "DELETE /x/{id} asks, GET /me, GET /orders, GET|POST /multi, POST /api/pay, POST /orders"),
    ({"shop/apps.py": 'class Shop(AppConfig):\n    def get_urls(self):\n        return [\n            path("cart/", self.cart_view.as_view()),\n            path("mine/", login_required(self.mine_view.as_view())),\n        ]\n'}, "ALL /cart/, ALL /mine/ asks"),
    ({"router.go": 'func Create() {\n\tg := gin.New()\n\tg.Group("/user").Use(RequireAdmin).POST("", add)\n\tg.Group("/open").GET("/a", list)\n\tg.Match([]string{http.MethodGet, "HEAD"}, "/health", health)\n\tg.Match(verbs, "/any", any)\n}\n',
      "some.go": 'package a\n\nfunc some() {\n\tr := gin.New()\n\tr.Match(verbs, "/some", some)\n}\n',
      "safe.go": 'package a\n\nfunc safe(router *gin.Engine, conf *Config) {\n\trouter.Match(MethodsGetHead, conf.BaseUri("/"), safe)\n}\n\nfunc fits(ctx context.Context, kind, name string) bool {\n\tm := match.New()\n\treturn m.Match(ctx, kind, name)\n}\n',
      "asked.go": 'package a\n\nimport "github.com/go-chi/chi/v5"\n\nfunc known(r chi.Router, req *http.Request) bool {\n\treturn r.Match(chi.NewRouteContext(), req.Method, req.URL.Path)\n}\n',
      "rules/rules.go": 'package rules\n\nfunc allowed(rules []Rule, method, path, role string) bool {\n\tfor _, r := range rules {\n\t\tif r.Match(method, path, role) {\n\t\t\treturn true\n\t\t}\n\t}\n\treturn false\n}\n',
      "asked/mux.go": 'package asked\n\nfunc known(r *mux.Router, req *http.Request) bool {\n\tvar found mux.RouteMatch\n\treturn r.Match(req, &found)\n}\n'},
     'ALL ${conf.BaseUri("/")}, ALL /any, ALL /some, GET /health, GET /open/a, HEAD /health, POST /user asks'),
    ({"web.go": 'func routes(m *web.Router) {\n\tm.Group("/orders", func() {\n\t\tm.Get("/{id}", show)\n\t\tm.Combo("/{id}/lines").Get(lines).Post(add)\n\t}, requireUser)\n\tm.Group("/open", func() {\n\t\tm.Combo("/b", requireAdmin).Delete(drop)\n\t\tm.Get("/a", list)\n\t})\n'
      '\tm.Methods("GET, HEAD", "/health", health)\n\tm.Methods("PUT", "/all", requireAdmin, all)\n\tm.Methods(someOf, "/any", any)\n\tm.Methods(http.MethodPut, "/set", set)\n}\n'},
     "ALL /any, DELETE /open/b asks, GET /health, GET /open/a, GET /orders/{id} asks, GET /orders/{id}/lines asks, HEAD /health, POST /orders/{id}/lines asks, PUT /all asks, PUT /set"),
    ({"src/lib.rs": 'fn app() -> Router {\n    Router::new().route("/a", get(list))\n}\n\n#[cfg(test)]\nmod tests {\n    fn one() -> Router {\n        Router::new().route("/made-up", get(list))\n    }\n}\n'}, "GET /a"),
    ({"src/app.ts": 'import { Hono } from "hono";\nconst orders = new Hono().get("/open", list).use(requireUser).post("/", add);\nconst staff = new Hono().get("/all", all);\nconst app = new Hono();\napp.route("/orders", orders);\napp.use("/staff", requireAdmin, staff);\n'},
     "GET /orders/open, GET /staff/all asks, POST /orders asks"),
    ({"src/create.rs": 'pub const ROUTE: Route = route!(\n    POST "/v1/orders",\n    name: "create",\n    responses: &[(201, "order")],\n    serve: Rust(action)\n);\n\npub async fn action(context: &mut Context) -> Response {\n    require_user(context);\n}\n',
      "src/all.rs": 'routes! { GET "/a" => list, PUT "/b" => change }\n\nfn list() {}\n\nfn change(user: Claims) {}\n\nfn told() {\n    println!("GET \\"/x\\"");\n}\n'}, "GET /a, POST /v1/orders asks, PUT /b asks"),
    ({"shop/urls.py": 'from . import views\nBASE = "shop/"\nurlpatterns = [\n    path(_("about/"), views.about),\n    path(BASE + "orders/", views.orders),\n    path(BASE, views.shop),\n    path(settings.STAFF_URL, views.staff),\n'
      '    re_path(\n        r"^pictures/(?P<id>\\d+)/"\n        r"(?P<size>\\d+)/$",\n        views.picture),\n    re_path((r"^thumb/" r"(?P<id>\\d+)/$"), views.thumb),\n]\n\n\nclass Picture:\n    def url(self, name):\n        return storage.url(name, None)\n',
      "shop/views.py": "".join(f"def {name}(request):\n    pass\n\n\n" for name in ("about", "orders", "shop", "picture", "thumb")) + "@staff_member_required\ndef staff(request):\n    pass\n"},
     "ALL /${settings.STAFF_URL} asks, ALL /about/, ALL /pictures/(?P<id>\\d+)/(?P<size>\\d+)/, ALL /shop/, ALL /shop/orders/, ALL /thumb/(?P<id>\\d+)/"),
    ({"server.js": 'const Hapi = require("@hapi/hapi");\nconst server = Hapi.server({ port: 3000 });\nserver.route([\n  { method: "GET", path: "/orders", handler: list },\n  { method: ["POST", "PUT"], path: "/orders/{id}", options: { handler: change } },\n]);\nfunction list() {}\n'
      'function change(request) {\n  requireUser(request);\n}\n', "parts/users.js": 'const { show } = require("./show");\nmodule.exports = [\n  { path: "/users/{id}", method: "GET", handler: show },\n];\n', "parts/show.js": "exports.show = (request) => requireUser(request);\n",
      "client.js": 'export const calls = [{ method: "GET", path: "/elsewhere" }];\naxios({ method: "POST", url: "/elsewhere", data: {} });\n'},
     "GET /orders, GET /users/{id} asks, POST /orders/{id} asks, PUT /orders/{id} asks"),
    ({"src/files.controller.ts": '@Controller("files")\nexport class FilesController {\n  @Get(":id") show() {}\n  @UseGuards(AuthGuard)\n  @Head(":id") has() {}\n  @Get("all")\n  @Header("Cache-Control", "no-store") all() {}\n}\n'}, "GET /files/:id, GET /files/all, HEAD /files/:id asks"),
], ids=lambda value: next(iter(value)) if isinstance(value, dict) else "")
def test_the_usual_ways_to_declare_a_route_are_read(scan, files, found):
    assert listed(scan(files)) == found


@pytest.mark.parametrize("name,text,found", [
    ("app/api/json/route.js", "export const POST = async (req) => /^[{[]/.test(await req.text()) ? ok() : bad();\nexport function count(text) {\n  return [...text].map((one) => { return one; });\n}\n", "POST /api/json"),
    ("app/x/actions.js", "'use server'\nexport const check = async (s) => /^\\{/.test(s);\nexport const names = ['a'];\n", "action check"),
    ("src/cats.controller.ts", '@Controller("cats")\nexport class Cats {\n  @Get("one")\n  one(@Param("id") id:     return this.cats.one(id);\n  }\n}\n', "GET /cats/one"),
    ("src/app.js", 'const app = express();\napp.get("/a", (req, res) => {\n  res.end(")");\napp.get("/b", list);\n', "GET /a, GET /b"),
    ("app.py", 'app = Flask(__name__)\n@app.get("/a")\ndef a():\n    return (1\n', "GET /a")])
def test_a_bracket_that_nothing_closes_stops_nothing(scan, name, text, found):
    """One in a regular expression, or in a file that someone is in the middle of writing."""
    assert listed(scan({name: text})) == found


@pytest.mark.parametrize("files,check", [
    ({"s.js": 'const app = express();\nconst user = (req, res) => res.json(req.user);\napp.get("/me", user);\n'}, "req.user"),
    ({"main.go": 'func f() {\n\tr := gin.Default()\n\tr.GET("/me", user)\n}\nfunc user(c *gin.Context) {\n\tc.JSON(200, c.MustGet("user"))\n}\n'}, 'c.MustGet("user")'),
    ({"api.py": '@app.get("/keys", dependencies=[ServiceToken, Bundle], responses={status.HTTP_401_UNAUTHORIZED: {}})\ndef keys():\n    return []\n'}, "dependencies=[ServiceToken, Bundle]"),
    ({"a.ts": '@Controller("a")\n@UseGuards(RolesGuard)\nclass A {\n  @Roles(["admin"])\n  @Get()\n  a() {}\n}\n'}, "UseGuards(RolesGuard)"),
    ({"a.ts": '@Controller("a")\n@UseGuards(PermissionsGuard)\n@SetMetadata("permissions", ["read"])\nclass A {\n  @Get()\n  a() {}\n}\n'}, "UseGuards(PermissionsGuard)"),
    ({"a.ts": '@Controller("a")\n@UseGuards(PermissionsGuard)\nclass A {\n  @UseGuards(OwnerGuard)\n  @Get()\n  a() {}\n}\n'}, "UseGuards(OwnerGuard)"),
    ({"a.ts": '@Controller("a")\n@UseGuards(AdminRoleGuard)\nclass A {\n  @Get()\n  a() {}\n}\n'}, "UseGuards(AdminRoleGuard)"),
    ({"a.ts": '@Controller("a")\n@UseGuards(OptionalAuthGuard)\nclass A {\n  @UseGuards(OwnerGuard)\n  @Get()\n  a() {}\n}\n'}, "UseGuards(OwnerGuard)"),
    ({"s.js": 'const app = express();\napp.get("/me", optionalAuth, (req, res) => {\n  if (!req.user) return res.sendStatus(401);\n  res.json(req.user);\n});\n'}, "401"),
    ({"urls.py": 'from views import Hook\nurlpatterns = [path("hook/", Hook.as_view())]\n', "views.py": "from rest_framework.views import APIView\n\n\nclass Hook(APIView):\n    permission_classes = ()\n\n    def post(self, request):\n        log(request.user)\n        verify_signature(request)\n"}, "verify_signature"),
    ({"urls.py": 'import views\nurlpatterns = [path("orders/", views.Orders.as_view())]\n',
      "views.py": '@method_decorator(\n    name="post",\n    decorator=extend_schema(tags=["Orders"]),\n)\n# Orders\nclass Orders(generics.CreateAPIView):\n    permission_required = "shop.add_order"\n\n\nclass Other(APIView):\n    pass\n'}, "permission_required"),
    ({"urls.py": 'import views\nurlpatterns = [path("orders/", views.orders)]\n', "views.py": "@csrf_exempt\n\n    # Only the shop's own staff.\n@require_POST\n# Orders\ndef orders(request):\n    check_permission(request)\n\n\ndef other(request):\n    pass\n"}, "check_permission")],
    ids=["script", "go", "a list of dependencies", "a guard told by a decorator", "a guard told by metadata", "a guard beside one that nothing tells", "a guard that names who may",
         "a guard beside an optional one", "a refusal behind an optional one", "a signature where everyone may call", "a class below a mark and a comment", "a function below marks and comments"])
def test_what_asks_is_named_beside_words_that_do_not(scan, files, check):
    assert [row["check"] for row in scan(files)["doors"]] == [check]


def test_code_that_answers_nobody_is_no_door(scan):
    assert doors(scan({
        "server/api/endpoints/tags.js": "const controller = { browse: { query() {} }, edit: { eventHandler: (event) => {} } };\nmodule.exports = controller;\n", "server/api/files/one.ts": "const route = make();\nexport default route;\n",
        "cache.go": "package shop\nfunc keep() {\n\tcache := lru.New(100)\n\tcache.Add(key(), one)\n}\n", "src/accounts.ts": "class Accounts {\n  async remove(req, id) {\n    await this.accounts.delete(req.user, id, req.ctx ?? {});\n  }\n}\n",
        "shop/config.py": 'class Shop:\n    def get_urls(self):\n        urlpatterns = [path("basket/", self.basket_app.urls)]\n        return urlpatterns\n',
        "src/client.ts": 'const users = await axios.get("/api/users", options);\nawait api.post("/api/users", body);\n// app.get("/old", old);\n',
        "src/tasks.py": '@mock.patch("shop.pay")\ndef run():\n    pass\n\n\n@cache.get("name")\ndef other():\n    pass\n',
        "tests/app.test.ts": 'const app = express();\napp.get("/x", (req, res) => res.end());\n', "dist/app.js": 'const app = express();\napp.get("/x", (req, res) => res.end());\n'})) == []


@pytest.mark.parametrize("body,asks", [
    ("await requireUser();", True), ("const { userId } = await auth();", True), ("const user = await getUser(request);", True), ("if (!req.user) return;", True),
    ("const s = await getServerSession(options);", True), ("stripe.webhooks.constructEvent(body, sig, key);", True), ("jwt.verify(token, key);", True),
    ("await supabase.auth.getUser();", True), ('if (request.headers.get("authorization") !== key) return;', True), ("if (!locals.user) redirect();", True),
    ("const user = await getUserById(req.params.id);", False), ("const rows = await getUsers();", False), ("validateUserInput(body);", False), ("checkUserExists(email);", False),
    ("await db.user.delete({ where: { id } });", False), ("return Response.json({ author: 1 });", False),
    ("const { payload } = await jwtVerify(cookie, key);", True), ("const token = await getToken({ req });", True), ('if (key !== process.env.API_KEY) return;', True), ('throw new Error("Unauthorized");', True),
    ("return new Response(null, { status: 401 });", True), ("const session = await getSession();", True), ("const chat = await getSession(id);", False), ("if (answer.status === 401) retry();", False),
    ("// TODO: requireUser()\n  /* await auth(); */", False), ('log("requireUser");', False), ("const checkoutSession = await pay(items);", False), ("await withdrawUserBalance(body.amount);", False),
    ("const token = issueToken(body.id);", False), ("save(hashToken(body.token));", False), ("await verifyCaptchaToken(body.token);", False), ("await post(url, { withCredentials: true });", False),
    ('await send({ headers: { Authorization: "x" } });', False), ("await supabase.auth.signUp(body);", False), ("session.cart.push(1);", False),
    ("if (isWithinUsersLimit(count)) return;", False), ("if (!isLoginEnabled()) return;", False), ("redirect(authorizeUrl(client));", False), ("const authors = getAuthors();", False), ("const user = getUserOrThrow(request);", True),
    ("const header = get_authorization_header(request);", True), ("const data = getAuthorizationData(request);", True), ("redirect(getAuthorizationUrl(request));", False), ("const all = getAllBlogAuthors();", False),
    ("return Response.json(auth.providers);", False), ("if (hasUsers()) return;", False), ("if (!session.hasUser()) return;", True), ("use(isApiKeyAuthEnabledMiddleware);", False), ("if (auth.isErrNotFound(e)) return;", False), ("check_limit_login(ip);", False), ("if (!isSmsLoginSupported()) return;", False),
    ("const source = auth.getSourceByName(name);", False), ("const user = auth.getUserByToken(token);", True), ("return Response.json({ authorization_servers: [] });", False), ("if (isErr(e) && IsErrFileForbidden(e)) return;", False),
    ("if (isStatusError(e)) retry();", False), ("if (isUnknownError(e, Code.Forbidden)) retry();", False), ("save({ allowEmbedSession: true });", False), ("checkOAuthSettings();", False), ("if (isAuthRoute(request.url)) skip();", False),
    ("await verifyCodeUnauthenticated(body.code);", False), ("await handleUnauthenticatedWebhook(body);", False), ("checkLimitUnauthenticated(ip);", False), ("validateCheckoutSessionRequest(body);", False), ("handlers.set(CheckRunEventWebhook);", False),
    ("const devices = await Authenticator.list();", False), ("const one: AuthenticatedMeResponse = {};", False), ("if (isSystemWebhook) skip();", False), ("if (user.isOAuth2()) skip();", False), ("const kind = auth.PAM;", False), ("await auth.sealVisitor(app);", False),
    ("if (isClearingSignature) clear();", False), ("if (!isValidSignature(text)) return;", True), ("const id = auth.UserID(request);", True), ("if (!isSuperuser) return;", True), ("if (!isLogIn()) return;", True), ("if (!verifyWebHook(text)) return;", True)])
def test_a_check_is_told_from_its_look_alikes(scan, body, asks):
    assert doors(scan({"app/api/x/route.ts": f"export async function POST(request: Request) {{\n  {body}\n}}\n"})) == [("POST /api/x", asks)]


@pytest.mark.parametrize("files", [
    {"api.py": '@app.delete("/all")\nasync def wipe():\n    """Needs authorization: is_admin."""\n    # TODO: check_permission()\n    return 1\n'},
    {"api.py": '@api_view(["GET"])\n@permission_classes([AllowAny])\ndef all(request):\n    pass\n', "urls.py": 'urlpatterns = [path("all/", all)]\n'},
    {"urls.py": 'urlpatterns = [path("wipe/", Wipe.as_view())]\n', "views.py": "class Wipe(APIView):\n    authentication_classes = []\n    permission_classes = [permissions.AllowAny]\n"},
    {"s.js": 'const app = express();\napp.delete("/authorizations/requireUser", (q, r) => drop(q));\n'}, {"a.ts": '@Controller("a")\nclass A {\n  @UseGuards(ThrottlerGuard)\n  @Get()\n  a() {}\n}\n'},
    {"main.go": 'func f() {\n\tr := gin.Default()\n\tauthorized := r.Group("/")\n\tauthorized.POST("/pay", pay)\n}\n'},
    {"a.ts": '@Controller("a")\nclass A {\n  @UseGuards(ApiLimiterGuard, ThrottlerGuard)\n  @Get()\n  a() {}\n}\n'},
    {"a.ts": '@Controller("a")\n@Authenticated()\nclass A {\n  @Get("/", { allowUnauthenticated: true })\n  a() {}\n}\n'},
    {"a.ts": '@Controller("a")\n@UseGuards(RolesGuard)\nclass A {\n  @Get()\n  a() {}\n}\n'},
    {"a.ts": '@Controller("a")\nclass A {\n  @ApiForbiddenResponse({ description: "Forbidden" })\n  @Get()\n  a() {}\n}\n'},
    {"api.py": '@app.get("/a", responses=errors([status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]))\ndef a():\n    return 1\n'},
    {"api.py": '@app.get("/me")\ndef read_current_user():\n    return {}\n'},
    {"urls.py": 'from views import current_user\nurlpatterns = [path("me/", current_user)]\n', "views.py": "def current_user(request):\n    return page(request)\n"},
    {"a.ts": '@Controller("a")\nclass A {\n  @Get()\n  async getCurrentUser(@Res() res: Response) {\n    res.json({});\n  }\n}\n'},
    {"main.go": 'func f() {\n\tr := gin.Default()\n\tr.GET("/login", auth.WebAuthn)\n}\n'},
    {"main.go": 'func f() {\n\tr := gin.Default()\n\tr.GET("/users", list)\n}\nfunc list(c *gin.Context) {\n\tif IsErrUserNotExist(find(c)) {\n\t\tc.Status(404)\n\t}\n}\n'},
    {"urls.py": 'from views import Login\nurlpatterns = [path("login/", Login.as_view())]\n', "views.py": "class Login(BaseView):\n    auth_required = False\n\n    def get(self, request):\n        return page(request)\n"},
    {"app.py": '@app.post("/login")\ndef login():\n    session["user_id"] = find(request.form["name"])["id"]\n    return "ok"\n'},
    {"s.js": 'const app = express();\napp.delete("/session", (req, res, next) => next(req.headers.authorization ? "route" : undefined), (req, res) => res.end());\n'},
    {"s.js": 'const app = express();\napp.param("user", find);\napp.get("/users/:user", (req, res) => res.json(req.user));\n'},
    {"a.ts": '@Controller("a")\nclass A {\n  @UseGuards(OrderUidGuard, OptionalAuthGuard)\n  @Get(":uid")\n  a(@Req() req) {\n    return find(req.user);\n  }\n}\n'},
    {"s.ts": 'import { auth } from "./auth";\nconst router = new Router();\nrouter.post("files.info", auth({ optional: true }), (ctx) => find(ctx.state.auth.user));\n',
     "auth.ts": "export function auth(options = {}) {\n  return (ctx, next) => {\n    if (!ctx.token && !options.optional) throw new UnauthenticatedError();\n    return next();\n  };\n}\n"},
    {"app.py": '@app.get("/feed")\n@jwt_required(optional=True)\ndef feed():\n    return page(get_jwt_identity())\n'},
    {"app/api/x/route.ts": "export async function GET(request: Request) {\n  const { user } = await getOptionalSession(request);\n  return Response.json(page(user));\n}\n"},
    {"urls.py": 'from views import Join\nurlpatterns = [path("join/", Join.as_view())]\n', "views.py": "from rest_framework.views import APIView\n\n\nclass Join(APIView):\n    permission_classes = ()\n\n    def post(self, request):\n        if full():\n            return Response(status=403)\n        return Response(shown(request.user))\n"},
    {"urls.py": 'from views import Login\nurlpatterns = [path("login/", Login.as_view())]\n', "views.py": "from django.views import View\n\n\nclass Login(View):\n    auth_required = False\n\n    def get(self, request):\n        return onward() if request.user.is_authenticated else page()\n"},
    {"src/main.rs": 'fn app() -> Router {\n    Router::new().route("/purge", get(purge))\n}\n\nasync fn purge(org: OrgIdGuard) {\n    let held = EntryMapGuard::new();\n}\n'},
    {"a.ts": '@Controller("a")\n@Authenticated()\nclass A {\n  @Authenticated({ public: true })\n  @Get("ping")\n  ping() {}\n}\n'},
    {"a.ts": '@Controller("a")\nclass A {\n  @Post("/login", { skipAuth: true })\n  login(req: AuthenticatedRequest) {}\n}\n'},
    {"api.py": '@app.get("/pages", auth=[Token(), AllowAnonymous()])\ndef pages(request):\n    return shown(request.user)\n'},
    {"main.go": 'func f() {\n\tr := gin.Default()\n\tr.GET("/keys", webAuth.AllowOAuth2, keys)\n}\nfunc keys(c *gin.Context) {\n\tif errors.Is(find(c), ErrPermissionDenied) {\n\t\tc.Status(404)\n\t}\n}\n'},
    {"app.py": '@app.get("/hooks")\ndef hooks():\n    from shop.auth.helper import Helper\n    return Helper.all()\n'}],
    ids=["comments", "allow any", "allow any class", "path", "throttle", "group's name", "limits", "for everyone", "told by no decorator", "described", "described in Python", "own name", "own name in a table", "a method's name",
         "a package of handlers", "an error", "switched off", "signs in", "sends the others on", "whom the address names", "an optional guard", "a check told to be optional", "an optional token", "an optional session",
         "a refusal for another reason where everyone may call", "a name where nobody has to sign in", "a guard of something else",
         "a decorator told to be public", "a route that skips it", "one of a list lets everyone in", "what is allowed and what another refused", "an import"])
def test_words_about_a_check_are_none(scan, files):
    [row] = scan(files)["doors"]
    assert row["check"] is None


ASKED = "        if not request.user.is_authenticated:\n            return HttpResponseForbidden()\n"
VIEWS = "from django.views.generic import DeleteView, DetailView, FormView, ListView, TemplateView, View\nfrom django.views.generic.detail import SingleObjectMixin\nfrom rest_framework import generics, mixins, viewsets\nfrom shop_kit import JsonView\n"


@pytest.mark.parametrize("base,methods,view,said", [
    ("SingleObjectMixin, View", "post", "", "asks"), ("Panel", "get", "", "asks"), ("mixins.ListModelMixin, generics.GenericAPIView", "get", "", "asks"), ("generics.CreateAPIView", "post", "", "asks"),
    ("generics.CreateAPIView", "create", "", "asks"), ("generics.UpdateAPIView", "put", "", "open"), ("generics.UpdateAPIView", "update", "", "asks"), ("FormView", "get post", "", "asks"), ("FormView", "post", "", "open"),
    ("ListView", "post", "", "open"), ("DeleteView", "get post", "", "open"), ("viewsets.ViewSet", "list retrieve", "set", "asks"), ("viewsets.ModelViewSet", "destroy", "set", "open"),
    ("viewsets.ModelViewSet", "destroy", '{"delete": "destroy"}', "asks"), ("viewsets.ModelViewSet", "destroy", '{"get": "list", "delete": "destroy"}', "open"), ("JsonView", "post", "", "not found: JsonView"), ("Panel, JsonView", "get post", "", "not found: JsonView")])
def test_a_ready_made_class_answers_what_nobody_wrote(scan, base, methods, view, said):
    text = f"{VIEWS}\n\nclass Panel(TemplateView):\n    pass\n\n\nclass Orders({base}):\n" + "\n".join(f"    def {method}(self, request):\n{ASKED}        return show(request)\n" for method in methods.split())
    route = 'router.register("orders", Orders)' if view == "set" else f'path("orders/", Orders.as_view({view}))'
    [row] = scan({"shop/views.py": text, "shop/urls.py": f"from .views import Orders\nurlpatterns = [{route}]\n" if view != "set" else f"from .views import Orders\nrouter = DefaultRouter()\n{route}\n"})["doors"]
    assert ("asks" if row["check"] else f"not found: {row['not_found']}" if "not_found" in row else "open") == said


@pytest.mark.parametrize("files,missing", [
    ({"src/lib.rs": 'pub const ROUTE: Route = route!(\n    DELETE "/orders/:id",\n    scopes: ORDERS_WRITE,\n    action: action\n);\n\nasync fn action(context: &mut Context) {}\n'}, "route!"),
    ({"src/lib.rs": 'routes! { DELETE "/orders/:id" => drop }\n\nasync fn drop(context: &mut Context) {}\n'}, None),
    ({"shop/urls.py": 'api = OrdersRouter("orders")\nurlpatterns = [path("orders/", api.urls)]\n'}, "api.urls")], ids=["a macro told more", "a macro told nothing", "a package's table"])
def test_what_only_other_code_says_is_not_found(scan, files, missing):
    [row] = scan(files)["doors"]
    assert (row["check"], row.get("not_found")) == (None, missing)


@pytest.mark.parametrize("line,check", [
    ("if (!user || !isAdmin(user)) { throw gone(); }", "!isAdmin"), ("if (!(await team.hasPermission(user, 'write'))) return null;", "!(await team.hasPermission)"),
    ("if (!user) throw redirect('/login');", "if (!user)"), ("if (!session?.user) {\n    throw new AuthError('no');\n  }", "if (!session?.user)"),
    ("if (!user) redirect('/login');", "if (!user)"), ("if (!user) return NextResponse.redirect(new URL('/login', request.url));", "if (!user)"),
    ("if (!user) {\n    return Response.json(\n      { error: 'no' },\n      { status: 403 },\n    );\n  }", "if (!user)"), ("if (!isSignedUser(request)) return res.redirect('/login');", "if (!isSignedUser(request))"),
    ("if (!user) return Response.json({ shown: status(403) + 1 }); audit(403);", None), ("if (!user) return page(); audit(403);", None),
    ("if (user) return own(user);", None), ("const admin = !!user && isAdmin(user);", None), ("if (!user) return page();", None), ("if (!isLoggedIn) return page();", None), ("if (!user.isAdmin) notes.push('ask an admin');", None),
    ("if (!user) throw new NotFoundError('no such user');", None), ("if (!order) throw redirect('/orders');", None)])
def test_a_refusal_counts_behind_an_optional_sign_in(scan, line, check):
    [row] = scan({"app/api/x/route.ts": f"export async function GET(request: Request) {{\n  const {{ user }} = await getOptionalSession(request);\n  {line}\n  return Response.json(shown(user));\n}}\n"})["doors"]
    assert row["check"] == check


@pytest.mark.parametrize("line,check", [
    ("if not self.is_allowed_member(request):\n            raise Gone()", "not self.is_allowed_member"), ("if not request.user.is_active:\n            raise PermissionDenied", "if not request.user.is_active"),
    ("if not request.user.is_authenticated:\n            raise PermissionDenied()", "if not request.user.is_authenticated"), ("if not request.user:\n            return redirect('login')", "if not request.user"),
    ("if request.user is None:\n            raise HTTPException(status_code=403)", "if request.user is None"), ("if request.user is None:\n            return page()", None),
    ("if not user_agent:\n            raise Gone()", None), ("if not access.has_global_access and full:\n            warn()", None), ("if request.user.is_staff:\n            note()", None)])
def test_a_refusal_counts_in_a_view_for_everyone(scan, line, check):
    view = f"from rest_framework.views import APIView\n\n\nclass Join(APIView):\n    permission_classes = ()\n\n    def post(self, request):\n        {line}\n        return Response(shown(request.user))\n"
    [row] = scan({"urls.py": 'from views import Join\nurlpatterns = [path("join/", Join.as_view())]\n', "views.py": view})["doors"]
    assert row["check"] == check


GUARDS = ("module.exports = { auth: (req, res, next) => { if (!req.session.uid) return res.status(401).end(); next(); },\n"
          "  optionalAuth: (req, res, next) => { if (bad(req)) return res.status(401).end(); next(); } };\n")
ONLY_ITSELF = {
    "a word in the body": ("app.post('/x', auth, (req, res) => res.json(updateUserProfile({ public: true })));", "auth"),
    "a package's guard before such a word": ("app.post('/x', isLoggedIn, (req, res) => res.json(listTokens({ public: true })));", "isLoggedIn"),
    "a package's guard beside an optional one": ("app.get('/x', optionalAuth, isLoggedIn, (req, res) => res.json(shown(req.user)));", "isLoggedIn"),
    "a guard beside an optional one": ("app.get('/x', optionalAuth, auth, (req, res) => res.json(shown(req.user)));", "auth"),
    "the optional one alone": ("app.get('/x', optionalAuth, (req, res) => res.json(shown(req.user)));", None),
    "an option of a guard": ("app.get('/x', requireUser({ optional: true }), (req, res) => res.json(shown(req.user)));", None),
    "a guard that need not find anyone": ("app.get('/x', auth({ required: false }), (req, res) => res.json(shown(req.user)));", None),
    "a token that may be missing": ("app.get('/x', jwt({ secret, passthrough: true }), (req, res) => res.json(shown(req.user)));", None),
    "a member that is optional": ("app.get('/x', auth.optional, (req, res) => res.json(shown(req.user)));", None),
    "a caller there may be": ("app.get('/x', maybeAuthenticated, (req, res) => res.json(shown(req.user)));", None),
    "a guard for all beside an optional one": ("app.use('/x', optionalAuth, auth);\napp.get('/x', (req, res) => res.json(1));", "auth, for /x"),
    "an optional one for all": ("app.use('/x', optionalAuth);\napp.get('/x', (req, res) => res.json(1));", None),
}


@pytest.mark.parametrize("line,check", ONLY_ITSELF.values(), ids=ONLY_ITSELF)
def test_what_is_optional_cancels_only_itself(scan, line, check):
    found = scan({"app.js": f"const {{ auth, optionalAuth }} = require('./guards');\nconst app = require('express')();\n{line}\n", "guards.js": GUARDS})
    assert [*(row["check"] for row in found["doors"] if row["check"]), *(row["text"] for row in found["shared_checks"])] == ([check] if check else [])


def test_an_optional_viewer_hides_nothing_that_a_router_of_fastapi_demands(scan):
    found = scan({"app.py": """from fastapi import APIRouter, Depends, HTTPException, Request

def get_optional_user(request: Request):
    if request.headers.get("x") == "bad":
        raise HTTPException(401)

admin = APIRouter(dependencies=[Depends(require_admin)])
site = APIRouter()

@admin.get("/orders")
def orders(viewer=Depends(get_optional_user)):
    return []

@site.get("/news")
def news(viewer=Depends(get_optional_user)):
    return shown(viewer)
"""})
    assert {row["path"]: row["check"] for row in found["doors"]} == {"/orders": "Depends(require_admin)", "/news": None}


def test_a_hook_of_fastify_is_no_answer(scan):
    found = scan({"app.js": """const app = require('fastify')();
const slow = async (request, reply) => { if (busy()) return reply.status(503).send(); };
const show = async (request, reply) => { if (!request.session.uid) return reply.status(401).send(); return find(request.params.id); };
app.route({ method: 'GET', url: '/orders/:id', preHandler: slow, handler: show });
"""})
    assert [(row["check"], row["takes_id"]) for row in found["doors"]] == [("request.session", True)]


DOCUMENTED = {
    "FastAPI": ("app.py", 'from fastapi import FastAPI\napp = FastAPI()\n\n@app.get("/x", responses={401: {"description": "No", "content": {"application/json": {"example": {"detail": {"why": ["Not authenticated"]}}}}}})\ndef x():\n    return []\n'),
    "NestJS": ("a.controller.ts", 'import { Controller, Get } from "@nestjs/common";\n@Controller("x")\nexport class A {\n  @Get()\n  @ApiResponse({ status: 401, schema: { properties: { error: { properties: { code: { type: "string" } } } } } })\n  all() { return []; }\n}\n'),
    "Rust": ("main.rs", 'use axum::{routing::get, Router};\n#[utoipa::path(get, path = "/x", responses((status = 200, body = Order, example = json!({"id": [{"n": 1}]})), (status = 401, description = "Unauthorized")))]\nasync fn list() -> String { String::new() }\nfn app() -> Router { Router::new().route("/x", get(list)) }\n')}


@pytest.mark.parametrize("name,text", DOCUMENTED.values(), ids=DOCUMENTED)
def test_an_answer_that_is_only_documented_asks_nobody(scan, name, text):
    assert [row["check"] for row in scan({name: text})["doors"]] == [None]


VIEWS = {
    "a mixin before a view": ("class B(Saves, DetailView):\n    def get(self, request):\n        return own(request.user)\n", None),
    "a mixin behind a view": ("class B(DetailView, Saves):\n    def get(self, request):\n        return own(request.user)\n", None),
    "a mixin nobody can follow": ("class B(Odd, DetailView):\n    def get(self, request):\n        return own(request.user)\n", None),
    "no mixin": ("class B(DetailView):\n    def get(self, request):\n        return own(request.user)\n", "request.user"),
    "a permission for each action": ("class B(ModelViewSet):\n    def get_permissions(self):\n        if self.action == 'create':\n            return [AllowAny()]\n        return [IsAuthenticated()]\n", None),
    "nothing but an action": ("class B(ModelViewSet):\n    @action(detail=False)\n    def mine(self, request):\n        return own(request.user)\n", None),
    "an action of a set": ("class B(ModelViewSet):\n    permission_classes = [AllowAny]\n\n    @action(detail=False, permission_classes=[IsAuthenticated])\n    def mine(self, request):\n        return own(1)\n\n    def list(self, request):\n        return rows()\n", None),
    "a set that asks beside an action": ("class B(ModelViewSet):\n    permission_classes = [IsAuthenticated]\n\n    @action(detail=False)\n    def mine(self, request):\n        return own(1)\n\n    def list(self, request):\n        return rows()\n", "permission_classes = [IsAuthenticated]"),
}


@pytest.mark.parametrize("view,check", VIEWS.values(), ids=VIEWS)
def test_a_view_asks_only_where_all_its_methods_do(scan, view, check):
    views = ("from django.views.generic import DetailView\nfrom rest_framework.viewsets import ModelViewSet\n\n\nclass Saves:\n    def post(self, request):\n        return save(request.POST)\n\n\n"
             f"class Odd:\n    post = made(1)\n    post = made(2)\n\n\n{view}")
    urls = "from views import B\nfrom rest_framework.routers import DefaultRouter\nrouter = DefaultRouter()\nrouter.register('b', B)\nurlpatterns = router.urls\n" if "ModelViewSet" in view else "from django.urls import path\nfrom views import B\nurlpatterns = [path('b/', B.as_view())]\n"
    [row] = scan({"urls.py": urls, "views.py": views})["doors"]
    assert (row["check"], row.get("not_found")) == (check, None)


CLOSED = "const closed = (req, res, next) => {\n  if (!req.user) return res.sendStatus(401);\n  next();\n};\n"
CHECKED = "def closed(request):\n    if not request.user:\n        raise HTTPException(401)\n    return []\n"


@pytest.mark.parametrize("files,said", [
    ({"a.js": f'{CLOSED}const app = express();\napp.get("/a", opened, (req, res) => (req.user ? res.json(1) : res.sendStatus(401)));\n'}, "asks"),
    ({"a.js": f'{CLOSED}const app = express();\napp.use(live && closed);\napp.get("/a", (req, res) => res.json(1));\n'}, "open"),
    ({"a.js": f'{CLOSED}const load = (req, res, next) => next();\nconst app = express();\napp.get("/a", load, closed);\n'}, "asks"),
    ({"a.js": f'{CLOSED}const failed = (error, req, res, next) => next(error);\nconst app = express();\napp.get("/a", failed, closed);\n'}, "asks"),
    ({"a.js": f'{CLOSED}const show = (ctx, next) => next();\nconst router = new Router();\nrouter.get("/a", show, closed);\n'}, "asks"),
    *(({"a.js": f'{CLOSED}{wrapper}\nconst app = express();\napp.get("/a", caught(closed));\n'}, said) for wrapper, said in (
        ("const caught = (run) => (req, res) => res.json(1);", "open"), ("const caught = (run) => (req, res, next) => run(req, res, next);", "asks"),
        ("function caught(run) {\n  return (req, res) => res.json(1);\n}", "open"), ("function caught(run) {\n  return wrap.apply(this, arguments);\n}", "asks"),
        ("declare function caught(run: Handler): Handler;\nfunction other() {}", "asks"))),
    ({"a.js": f'{CLOSED}const caught = (run) => (req, res) => res.json(1);\nconst list = caught(closed);\nconst app = express();\napp.get("/a", list);\n'}, "open"),
    *(({"a.py": f"{CHECKED}def made({given}):\n    {body}\napp.add_api_route('/a', made(closed), methods=['GET'])\n"}, said) for given, body, said in (
        ("run", "return lambda request: []", "open"), ("run", "return functools.wraps(run)(run)", "asks"), ("*runs", "return runs[0]", "asks"))),
    *(({"a.py": f"def wrap(run):\n    {body}\n\n\n@app.get('/a')\n@wrap\ndef a(user=Depends(current_user)):\n    return []\n"}, said) for body, said in (
        ("return lambda: []", "not found: @wrap"), ("return lambda: run()", "asks"))),
    *(({"a.py": f"def told(what):\n    {body}\n\n\n@app.get('/a')\n@told('x')\ndef a(user=Depends(current_user)):\n    return []\n"}, said) for body, said in (
        ("return lambda run: what", "not found: @told"), ("return lambda run: run", "asks"), ("def inner(run):\n        return run\n    return inner", "asks"),
        ("def failed(error):\n        print('no')\n    def inner(run):\n        return run\n    return inner", "asks"), ("what = what or (lambda _: 'all')\n    def inner(run):\n        return run\n    return inner", "asks"),
        ("def failed(error):\n        print(error)\n    def inner(run):\n        return what\n    return inner", "not found: @told"))),
    *(({"a.py": f"@app.get('/a')\ndef a(request):\n{inner}    return {given}\n"}, said) for inner, given, said in (
        ("    def shut():\n        if not request.user:\n            raise HTTPException(401)\n\n", "[]", "open"), ("    def shut():\n        if not request.user:\n            raise HTTPException(401)\n\n", "shut()", "asks"),
        ("    @events.on\n    def shut():\n        if not request.user:\n            raise HTTPException(401)\n\n", "[]", "asks"))),
    ({"a.py": f"{CHECKED}globals().update(load())\napp.add_api_route('/a', closed, methods=['GET'])\n"}, "not found: closed"),
    ({"a.py": f"{CHECKED}print(globals()['closed'])\napp.add_api_route('/a', closed, methods=['GET'])\n"}, "asks"),
    ({"src/main.rs": '#[get("/a")]\nasync fn a(user: Option<User>) -> Result<String, Error> {\n    user.ok_or(ErrorUnauthorized("no"))?;\n    Ok(String::new())\n}\n'}, "asks"),
    ({"src/main.rs": '#[cfg(unix)]\nuse std::os;\nmod shop;\nfn app() -> Router {\n    Router::new().route("/a", get(shop::list))\n}\n', "src/shop.rs": "pub async fn list(user: Option<User>) -> StatusCode {\n    StatusCode::UNAUTHORIZED\n}\n",
      "Cargo.toml": '[package]\nname = "shop"\n'}, "asks"),
    ({"go.mod": "module shop\n", "main.go": 'package main\n\nimport "shop/go-orders"\n\nfunc main() {\n\tr := gin.New()\n\tr.GET("/a", orders.List)\n}\n', "go-orders/gen.go": "//go:build ignore\n\npackage main\n\nfunc main() {}\n",
      "go-orders/orders.go": 'package orders\n\nfunc List(c *gin.Context) {\n\tif c.GetString("user") == "" {\n\t\tc.AbortWithStatus(401)\n\t}\n}\n'}, "asks")],
    ids=["a condition in the handler", "a guard under a condition", "a handler that goes on", "one for errors in front", "Koa's next", "a wrapper without it", "a wrapper with it", "a function without it", "a function that hands on all", "a function that is only declared",
         "a wrapped one under a name", "Python's without it", "Python's with it", "Python's with a list", "a decorator without it", "a decorator with it", "a told decorator without it", "a told one with it", "a told one with a def",
         "a told one with a helper", "a told one with a helper in its text", "a told one with a helper and without it",
         "a def nobody calls", "a def that is called", "a def that is handed on", "names from elsewhere", "names only read", "an attribute with the address", "a module that is always there", "a package beside its generator"])
def test_only_what_runs_for_a_route_asks(scan, files, said):
    [row] = scan(files)["doors"]
    assert (f"not found: {row['not_found']}" if "not_found" in row else "asks" if row["check"] else "open") == said


@pytest.mark.parametrize("text,found", [
    ("const app = new Elysia({ prefix: '/api' })\n  .guard({ beforeHandle: requireUser }, (app) =>\n    app.post('/orders', () => add()).get('/orders', () => list()))\n  .get('/', () => 'hi');\napp.get('/ping', () => 'pong');\n",
     "GET /api, GET /api/orders asks, GET /api/ping, POST /api/orders asks"),
    ("new Elysia()\n  .guard({ body: t.Object({}) }, (app) =>\n    app.guard({ beforeHandle: [requireUser] }, (app) => app.post('/orders', () => add())).get('/open', () => 1))\n  .listen(3000);\n", "GET /open, POST /orders asks"),
    ("new Elysia().get('/', () => 1).guard({ beforeHandle: requireUser }).get('/orders', () => list());\n", "GET /, GET /orders asks")], ids=["its callback alone", "one in another", "what follows"])
def test_a_guard_holds_where_it_stands(scan, text, found):
    assert listed(scan({"src/app.ts": f'import {{ Elysia, t }} from "elysia";\n{text}'})) == found


@pytest.mark.parametrize("imported,file,text", [
    ('import auth from "../lib/auth";', "src/lib/auth.ts", "export default function (req, res, next) {\n  if (!req.user) return;\n}\n"),
    ('const auth = require("../lib/auth")', "src/lib/auth/index.js", "const check = (req, res, next) => {\n  if (!req.user) return;\n};\nmodule.exports = check;\n"),
    ('import { gate as auth } from "@/lib/gate";', "src/lib/gate.ts", "export const gate = (req, res, next) => {\n  if (!req.user) return;\n};\n"),
    ('import type { X } from "x";\nimport {\n  other,\n  auth,\n} from "../lib/gate.js";', "src/lib/gate.ts", "export function auth(req, res, next) {\n  if (!req.user) return;\n}\n")])
def test_a_function_from_another_file_is_read(scan, imported, file, text):
    other = {"src/other.ts": "export const auth = 1;\nexport function drop() {}\n", "src/a/b.ts": "export function drop() {}\n"}
    report = scan({**other, file: text, "src/routes/x.ts": f'{imported}\nconst router = Router();\nrouter.get("/", wrap(auth), (req, res) => res.end());\nrouter.put("/", drop);\n'})
    assert listed(report) == "GET / asks, PUT /"
    assert [row.get("not_found") for row in report["doors"]] == ["drop", None]  # Two files have one, and this file imports neither.


@pytest.mark.parametrize("files,found", [
    ({f"{app}/{file}": text for app in ("shop", "blog") for file, text in {"urls.py": 'from . import views\nurlpatterns = [path("' + app + '/", views.all)]\n',
      "views.py": ("@login_required\n" if app == "shop" else "") + "def all(request):\n    pass\n"}.items()}, "ALL /blog/, ALL /shop/ asks"),
    ({"shop/api/urls.py": 'from ..orders import views\nurlpatterns = [path("a/", views.all)]\n', "shop/orders/views.py": "@login_required\ndef all(request):\n    pass\n", "shop/bills/views.py": "def all(request):\n    pass\n"}, "ALL /a/ asks"),
    ({"urls.py": 'import views\nurlpatterns = [path("mine/", views.mine), path("all/", views.every)]\n', "views.py": "@login_required\n@cache_control(private=True,\n               max_age=60)\ndef mine(request):\n    pass\n\n\n@cache_control(private=True,\n               max_age=60)\ndef every(request):\n    pass\n"},
     "ALL /all/, ALL /mine/ asks"),
    ({"go.mod": "module shop\n", "main.go": 'import (\n\t"shop/orders"\n\t"shop/users"\n)\n\nfunc main() {\n\tr := gin.Default()\n\tr.GET("/a", users.List)\n\tr.GET("/b", orders.List)\n}\n', "users/list.go": "package users\nfunc List(c *gin.Context) {\n\trequireUser(c)\n}\n",
      "orders/list.go": "package orders\nfunc List(c *gin.Context) {\n}\n"}, "GET /a asks, GET /b"),
    ({"go.mod": "module shop\n", "main.go": 'import "shop/users"\n\nfunc List() {\n\tr := gin.Default()\n\tpeople := users.Handler{DB: db}\n\tr.GET("/a", people.List)\n}\n', "users/list.go": "package users\nfunc (h *Handler) List(c *gin.Context) {\n\trequireUser(c)\n}\n",
      "database/list.go": "package database\nfunc (d *DB) List() {\n}\n"}, "GET /a asks"),
    ({"go.mod": "module shop\n", "main.go": 'import "shop/handlers"\n\nfunc main() {\n\tr := gin.Default()\n\torders := handlers.NewOrders(db)\n\tusers := handlers.NewUsers(db)\n\tr.DELETE("/orders/:id", orders.Delete)\n\tr.DELETE("/users/:id", users.Delete)\n}\n',
      "handlers/users.go": "package handlers\nfunc NewUsers(db *DB) *Users { return &Users{db} }\nfunc (h *Users) Delete(c *gin.Context) {\n\th.db.Delete(1)\n}\n",
      "handlers/orders.go": "package handlers\nfunc NewOrders(db *DB) *Orders { return &Orders{db} }\nfunc (h *Orders) Delete(c *gin.Context) {\n\trequireAdmin(c)\n}\n"},
     "DELETE /orders/:id asks, DELETE /users/:id"),
    ({"shop/admin.py": 'class OrderAdmin(admin.ModelAdmin):\n    def get_urls(self):\n        return [path("mine/", self.admin_site.admin_view(self.mine)), path("open/", self.mine)]\n\n    def mine(self, request):\n        return render(request)\n'},
     "ALL /mine/ asks, ALL /open/"),
    ({"src/app.ts": 'import Fastify from "fastify";\nconst app = Fastify();\napp.register(async (api) => {\n  api.get("/me", { preHandler: [requireUser] }, show);\n  api.get("/ping", ping);\n}, { prefix: "/inner" });\n'}, "GET /me asks, GET /ping"),
    ({"api/main.py": 'from core.auth import gate as asks\nfrom core import deps\n\n\n@app.get("/a")\ndef a(user=Depends(asks)):\n    pass\n', "core/auth.py": "def gate(request):\n    return request.user\n", "core/deps.py": "def gate():\n    pass\n"}, "GET /a asks"),
    ({"app.py": 'from lib.marks import gate, timed\n\n\n@app.route("/a")\n@gate\ndef a():\n    pass\n\n\n@app.route("/b")\n@timed\ndef b():\n    pass\n', "lib/marks.py": "def gate(view):\n    @wraps(view)\n    def inner(**named):\n        if g.user is None:\n            abort(401)\n        return view(**named)\n    return inner\n\n\n"
      "def timed(view):\n    return view\n"}, "GET /a asks, GET /b"),
    ({"src/main.rs": 'mod admin;\nmod orders;\n\nfn app() -> Router {\n    Router::new().route("/admin", get(admin::list)).route("/orders", get(orders::list)).route("/users", get(Users::list))\n}\n\nimpl Repo for Carts {\n    async fn list(user: Claims) {}\n}\n\nimpl Users {\n    async fn list() {}\n}\n',
      "src/admin/mod.rs": "pub async fn list() {}\n", "src/orders.rs": "pub async fn list(user: Claims) {}\n"}, "GET /admin, GET /orders asks, GET /users"),
    ({"src/main.rs": 'use shop::{all, lines::{self, one as first}};\n\nfn app() -> Router {\n    Router::new().route("/a", get(all)).route("/b", get(first)).route("/c", get(lines::drop)).route("/d", get(axum_extra::list))\n}\n\nfn list(user: Claims) {}\n',
      "src/shop/mod.rs": "mod rows;\npub mod lines;\npub use rows::*;\n", "src/shop/rows.rs": "pub async fn all(user: Claims) {}\n\npub async fn one(user: Claims) {}\n",
      "src/shop/lines.rs": "pub async fn one() {}\n\npub async fn drop(user: Claims) {}\n\npub async fn all() {}\n"}, "GET /a asks, GET /b, GET /c asks, GET /d")])
def test_the_right_one_of_several_functions_of_a_name_is_read(scan, files, found):
    assert listed(scan(files)) == found


@pytest.mark.parametrize("handler,takes", [
    ("db.cancel(req.body.orderId)", True), ("db.bill(req.query.id)", True), ("db.bill(req.get('x-order-id'))", False), ("db.bill(req.headers['x-request-id'])", False), ("save(req.body.name)", False),
    ("{ const { orderId, note } = req.body; db.cancel(orderId); }", True), ("{ const { note } = req.body; save(note, valid); }", False)])
def test_an_id_the_caller_sends_is_seen(scan, handler, takes):
    [row] = scan({"s.js": f'const app = express();\napp.post("/x", requireUser, async (req, res) => {handler});\n'})["doors"]
    assert row["takes_id"] is takes and row["owner"] is False


@pytest.mark.parametrize("path,body,owner", [
    ("[id]", "const user = await requireUser();\n  return db.order.find({ id: params.id });", False),
    ("[id]", "const user = await requireUser();\n  return db.order.find({ id: params.id, userId: user.id });", True),
    ("[userId]", "await requireUser();\n  return db.order.find({ userId: params.userId });", False),
    ("[id]", "const { user } = await auth();\n  if (!user.id) return;\n  return db.order.find({ id: params.id });", False), ("[id]", "await requireOwner(params.id);\n  return db.order.find({ id: params.id });", True)])
def test_a_check_that_forgets_the_owner_comes_first(scan, path, body, owner):
    [row] = scan({f"app/api/orders/{path}/route.ts": f"export async function GET(req, {{ params }}) {{\n  {body}\n}}\n"})["doors"]
    assert row["takes_id"] and row["owner"] is owner


def test_sql_that_stops_halfway_is_read_as_far_as_it_goes(scan):
    halves = "create table a (id int);\ngrant all on a;\nalter default privileges in schema public;\ncreate view b\n;\ndrop table;\ncreate policy c on a using (\n"
    assert [(row["table"], row["line"]) for row in scan({"supabase/migrations/1.sql": halves, "firestore.rules": "allow read: if"})["tables"]] == [("a", 1)]


def test_who_signs_in_is_not_whose_the_record_is(scan):
    """A middleware that notes the caller's id has not compared it with anything yet."""
    app = """const app = express();
const requireAuth = (req, res, next) => {
  const claims = jwt.verify(req.cookies.token, key);
  req.userId = claims.userId;
  next();
};
const loadOrder = async (req, res, next) => {
  req.order = await Order.findOne({ id: req.params.id, userId: req.userId });
  next();
};
app.get("/a/:id", requireAuth, (req, res) => res.json(find(req.params.id)));
app.get("/b/:id", requireAuth, loadOrder, (req, res) => res.json(req.order));
app.get("/c/:id", requireAuth, (req, res) => res.json(find(req.params.id, req.userId)));
"""
    assert {row["path"]: (row["check"], row["owner"]) for row in scan({"src/app.js": app})["doors"]} == {"/a/:id": ("requireAuth", False), "/b/:id": ("requireAuth", True), "/c/:id": ("requireAuth", True)}


def test_doors_that_ask_nobody_and_change_something_lead_the_list(scan):
    report = scan({"src/app.js": 'const app = express();\napp.get("/", (q, r) => r.end());\napp.get("/me", requireAuth, (q, r) => r.end());\napp.delete("/all", (q, r) => r.end());\n'})
    assert [row["path"] for row in report["doors"]] == ["/all", "/", "/me"]


def test_checks_in_front_of_several_doors_are_listed(scan):
    report = scan({"middleware.ts": 'import { NextResponse } from "next/server";\nexport async function middleware(req) {\n  const token = await getToken({ req });\n  if (!token) requireLogin();\n}\n',
                   "src/app.js": 'const app = express();\napp.use("/admin", requireAdmin);\napp.use(express.json());\n', "lib/i18n/middleware.ts": "export const x = 1;\n",
                   "shop/settings.py": 'REST_FRAMEWORK = {"DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"]}\n'})
    assert [(row["file"], row["line"]) for row in report["shared_checks"]] == [("middleware.ts", 3), ("shop/settings.py", 1), ("src/app.js", 2)]


@pytest.mark.parametrize("file,text", [
    ("src/app.ts", 'app.addHook("preHandler", async (req) => {\n  if (!req.user) throw new Error();\n});\n'), ("src/main.ts", "app.useGlobalGuards(new JwtAuthGuard());\n"),
    ("src/app.module.ts", "@Module({ providers: [{ provide: APP_GUARD, useClass: RolesGuard }] })\nexport class AppModule {}\n"), ("middleware.ts", 'export { default } from "next-auth/middleware";\n'),
    ("middleware.ts", 'export { auth as middleware } from "@/auth";\n'), ("app/admin/layout.tsx", "export default async function Layout() {\n  await requireAdmin();\n}\n"),
    ("app.py", '@bp.before_request\ndef load():\n    if g.user is None:\n        abort(401)\n'), ("main.py", "app.include_router(users.router, dependencies=[Depends(get_current_user)])\n"),
    ("main.go", "func f() {\n\tr := gin.Default()\n\tr.Use(AuthRequired())\n}\n"), ("src/main.rs", "fn app() {\n    router.route_layer(middleware::from_fn(require_auth));\n}\n"),
    ("src/app.js", "const gate = (req, res, next) => {\n  if (!req.user) return;\n  next();\n};\napp.use(gate);\n")], ids=lambda value: value if "\n" not in value else "")
def test_each_framework_shows_what_stands_in_front(scan, file, text):
    [row] = scan({file: text})["shared_checks"]
    assert row["file"] == file and row["line"] == (5 if "gate" in text else 3 if ".Use(" in text else 2 if "layout" in file or file.endswith(".rs") else 1)


@pytest.mark.parametrize("line", ['// app.use("/admin", requireAdmin);', "app.use(express.json());", 'app.use("/auth", auth);', 'app.use(cors({ credentials: true }));', 'log("app.use(requireAdmin)");',
                                  "app.use(authMiddleware({ optional: true }));", 'app.use("/", auth.routes());', "app.use(cors(auth.corsConfig(settings)));"])
def test_what_stands_in_front_and_asks_nobody_is_no_check(scan, line):
    assert scan({"src/app.js": f"{line}\n"})["shared_checks"] == []


@pytest.mark.parametrize("file,text", [("src/app.module.ts", 'import { APP_GUARD} from "@nestjs/core";\nexport class AppModule {}\n'), ("src/app.module.ts", "@Module({ providers: [{ APP_GUARD}] })\nexport class AppModule {}\n"),
                                       ("settings.py", "KEPT = [DEFAULT_PERMISSION_CLASSES]\n")])
def test_a_name_that_is_given_no_check_is_no_check(scan, file, text):
    assert scan({file: text})["shared_checks"] == []


def test_a_door_behind_a_shared_check_says_so_and_stays_on_the_list(scan):
    report = scan({"src/app.js": 'const app = express();\napp.get("/admin/early", (q, r) => r.end());\napp.use("/admin", requireAdmin);\napp.get("/admin/late", (q, r) => r.end());\napp.get("/open", (q, r) => r.end());\n'})
    assert {row["path"]: row.get("maybe") for row in report["doors"]} == {"/admin/early": None, "/admin/late": "requireAdmin in line 3", "/open": None}
    assert not any(row["check"] for row in report["doors"])


ENABLED = "create table notes (id int);\nalter table notes enable row level security;\n"


@pytest.mark.parametrize("sql,problem", [
    ("create table public.notes (id int);", "no row security"),
    (ENABLED + "alter table notes disable row level security;", "no row security"),
    (ENABLED + 'create policy "all" on public.notes for select using (true);', "lets anyone read every row"),
    (ENABLED + "create policy p on notes for update to authenticated using (true) with check (true);", "lets everyone signed in change every row"),
    (ENABLED + "create policy p on notes using ((auth.jwt() -> 'user_metadata' ->> 'role') = 'admin');", "trusts user_metadata"),
    ("create view v as select * from notes;", "set security_invoker"),
    ("create or replace function all_notes() returns setof notes language sql security definer as $$ select * from notes; $$;", "anyone may call it"),
    ('create table if not exists "public"."Notes" (id int);', "no row security"), ("create unlogged table notes as select 1;", "no row security"), ("create materialized view v as select 1;", "row security can't protect it"),
    (ENABLED + "alter table notes rename to old;\ncreate table notes (id int);", "no row security"), (ENABLED + "create policy p on notes for select using (user_id = auth.uid() or true);", "lets anyone read every row"),
    (ENABLED + "create policy p on notes for select using ((select auth.uid()) is not null);", "lets everyone signed in read every row"), (ENABLED + "create policy p on notes for all using (((1 = 1)));", "lets anyone read and change every row"),
    (ENABLED + "create policy p on notes for insert with check (auth.role() = 'authenticated'::text);", "lets everyone signed in add rows in anyone's name"),
    (ENABLED + "create policy p on notes for update using (user_id = auth.uid()) with check (true);", "turn a row of theirs into someone else's"),
    (ENABLED + "create policy p on notes for select using (user_id = auth.uid());\nalter policy p on notes using (true);", "lets anyone read every row (supabase/migrations/1.sql:4)"),
    (ENABLED + "create policy p on notes for select to service_role using (true);\nalter policy p on notes to anon;", "lets anyone read every row"), (ENABLED + "create policy p on notes using (true);\nalter policy p on notes rename to q;", "lets anyone read and change"),
    ("create policy p on made_elsewhere for delete using (true);", "lets anyone delete every row"),
    ("insert into storage.buckets (id, name, public) values ('bills', 'bills', true), ('own', 'own', false);", "is public"), ("insert into storage.buckets (id, name) values ('bills', 'bills');\nupdate storage.buckets set public = true where id = 'bills';", "is public"),
    ("create policy p on storage.objects for select using (bucket_id = 'bills');", "lets anyone read every file"),
    ("create function f() returns int language sql security definer as $$ select 1; $$;\nrevoke execute on function f from anon;\ngrant execute on function f to public;", "anyone may call it")])
def test_open_tables_are_found(scan, sql, problem):
    [table] = [table for table in scan({**SUPABASE, "supabase/migrations/1.sql": sql})["tables"] if table["problems"]]
    assert problem in table["problems"][0]


@pytest.mark.parametrize("sql", [
    ENABLED, ENABLED + "create policy p on notes for select to authenticated using (auth.uid() = user_id);",
    ENABLED + "create policy p on notes to service_role using (true);", ENABLED + "create policy p on notes to app_server using (true);",
    ENABLED + 'create policy "all" on notes using (true);\ndrop policy if exists "all" on notes;', "create table old (id int);\ndrop table old;", "create table private.notes (id int);",
    "-- create table notes (id int);", "create view v with (security_invoker = true) as select 1;", "create view v as select 1;\nalter view v set (security_invoker = on);",
    "create function f() returns trigger language plpgsql security definer as $$ begin return new; end; $$;",
    "create function f() returns int language sql security definer as $$ select 1 where auth.uid() is not null; $$;",
    "create function f() returns int language sql security definer as $$ select 1; $$;\nrevoke execute on function f from public, anon;",
    "alter default privileges in schema public revoke execute on functions from public;\ncreate function f() returns int language sql security definer as $$ select 1; $$;",
    ENABLED + "alter table notes rename to old;", "create table notes (id int);\nalter table only notes add column x int, enable row level security, force row level security;", "create table notes (id int);\nalter table notes set schema private;", "create table notes (id int);\nrevoke all on table notes from anon, authenticated;",
    ENABLED + "create policy p on notes to service_role using (true);\nalter policy p on notes using (true);", ENABLED + "create policy p on notes as restrictive for select using (true);", ENABLED + "create policy p on notes for select using (true and user_id = auth.uid());", ENABLED + "comment on table notes is 'policy p on notes using (true)';",
    "create table parts (id int) partition by range (id);\nalter table parts enable row level security;", "insert into storage.buckets (id, name, public) values ('bills', 'bills', true);\nupdate storage.buckets set public = false where id = 'bills';"])
def test_guarded_tables_are_left_alone(scan, sql):
    assert [table for table in scan({**SUPABASE, "supabase/migrations/1.sql": sql})["tables"] if table["problems"]] == []


@pytest.mark.parametrize("files,found", [
    ({"supabase/config.toml": "[storage.buckets.bills]\nfile_size_limit = '5MiB'\npublic = true\n\n[storage.buckets.own]\npublic = false\n"}, ["bucket bills"]),
    ({**SUPABASE, "lib/files.ts": 'await supabase.storage.createBucket("bills", { public: true });\nawait supabase.storage.createBucket("own", { public: false });\n'}, ["bucket bills"]),
    ({"supabase/config.toml": '[api]\nschemas = ["public", "shop"]\n', "supabase/migrations/1.sql": "create table shop.notes (id int);\ncreate table hidden.notes (id int);"}, ["notes"])])
def test_what_else_the_browsers_key_reaches(scan, files, found):
    assert [table["table"] for table in scan(files)["tables"] if table["problems"]] == found


@pytest.mark.parametrize("file,tables", [("tests/teardown.sql", ["notes"]), ("supabase/tests/x.sql", ["notes"]), ("supabase/migrations/2_test.sql", [])])
def test_sql_that_only_tests_run_changes_no_table(scan, file, tables):
    files = {**SUPABASE, "supabase/migrations/1.sql": "create table notes (id int);", file: "drop table notes;"}
    assert [table["table"] for table in scan(files)["tables"]] == tables


def test_row_security_that_a_loop_turns_on_is_named(scan):
    loop = "do $$ declare t text; begin for t in select tablename from pg_tables loop execute format('alter table %I enable row level security', t); end loop; end $$;"
    assert "supabase/1.sql turns on row security in a loop" in scan({**SUPABASE, "supabase/1.sql": f"create table notes (id int);\n{loop}"})["gaps"][0]


def test_a_database_that_only_the_server_reaches_has_no_open_tables(scan):
    assert scan({"db/1.sql": "create table notes (id int);"})["tables"] == []


def test_a_project_without_its_migrations_says_so(scan):
    assert "Supabase's security advisor" in scan({"package.json": '{"dependencies": {"@supabase/supabase-js": "2"}}'})["gaps"][0]


def token(**claims):
    return ".".join(base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=") for part in ({"alg": "HS256", "typ": "JWT"}, claims)) + ".c2lnbmF0dXJl"


SERVICE = token(role="service_role", iss="supabase", ref="abcdefgh")
PRIVATE = "-----BEGIN " + "PRIVATE KEY-----"
MIXED = "Zq8Rt1vN4xKk7Lm2Pw9Bc3Dd5Ff6Gg0HhJj" * 3
HEX = hashlib.sha256(b"nicodeen").hexdigest()


@pytest.mark.parametrize("name,text,kind", [
    ("src/pay.ts", f'const key = "{STRIPE}";\n', "a key that starts with sk_l"), ("src/pay.ts", f'const key = "{STRIPE.replace("live", "test")}";\n', "a test key"),
    ("tests/pay.test.ts", f'const key = "{STRIPE}";\n', "in a test"), ("lib/db.ts", f'createClient(url, "{SERVICE}");\n', "skips every row rule"),
    ("config.py", f'URL = "postgres://admin:{WORD}@db.shop.io/main"\n', "a password inside an address"), ("config.py", f'URL = "postgres://admin:{WORD}@%2Fcloudsql%2Facme/main"\n', "a password inside an address"),
    ("key.pem", f"{PRIVATE}\n{KEY_BODY}\n", "a private key"),
    ("maps.ts", f'const key = "AIza{KEY_BODY[20:55]}";\n', "a Google key")])
def test_secrets_are_named_and_never_shown(scan, name, text, kind):
    report = scan({name: text})
    [found] = [row for row in report["findings"] if row["kind"] == "secret"]
    assert found["file"] == name and kind in found["text"]
    assert not any(secret in json.dumps(report) for secret in (STRIPE, STRIPE[8:], SERVICE, "h7Gk29ds", KEY_BODY, KEY_BODY[20:55]))
    assert set(found) == {"kind", "file", "line", "text"}  # Nor a fingerprint, by which a weak one could be guessed.


@pytest.mark.parametrize("start,rest", [
    ("sk_" + "live_", MIXED[:24]), ("rk_" + "live_", MIXED[:24]), ("whsec_", MIXED[:32]), ("sk-" + "ant-", "api03-" + MIXED[:60]), ("sk-" + "proj-", MIXED[:60]), ("ghp_", MIXED[:36]), ("AKIA", "Q7ZT1VN4XRK7LM2P"),
    ("SG.", f"{MIXED[:22]}.{MIXED[22:65]}"), ("GOCSPX-", MIXED[:28]), ("re_", f"{MIXED[:8]}_{MIXED[8:32]}"), ("gsk_", MIXED[:52]), ("xai-", MIXED[:80]), ("r8_", MIXED[:37]), ("shpat_", HEX[:32]), ("sbp_", HEX[:40]),
    ("dop_" + "v1_", HEX), ("SK", HEX[:32]), ("key-", HEX[:32])])
@pytest.mark.parametrize("line", ['const key = "{}";', "key: {}  # see https://example.com/your-test-page", 'send("https://api.shop.io/?key={}&placeholder=1")'], ids=["code", "words around it", "in an address"])
def test_a_key_is_judged_by_itself_and_only_its_makers_mark_is_shown(scan, start, rest, line):
    report = scan({"src/pay.ts": line.format(start + rest) + "\n"})
    assert [(row["kind"], row["line"], start in row["text"]) for row in report["findings"]] == [("secret", 1, True)]
    assert rest[:6] not in json.dumps(report)


@pytest.mark.parametrize("line", ['const db = { host: "db.shop.io", password: "h7Gk29ds!x" };', 'DB_PASSWORD = "h7Gk29ds!x"', f'url = "postgres://shop:{ODD}@db.shop.io:5432/main"', f'url = "postgres://shop:{ODD}@localhost.shop.io/main"', f'url = "postgres://shop:{ODD}@prod-db/main"', f'url = "mongodb+srv://shop:{WORD}@shop.x1y2.mongodb.net/main?retryWrites=true"', f'url = "mongodb+srv://a:{WORD[0]}@shop.mongodb.net/x"'])
def test_a_password_in_the_code_is_a_secret(scan, line):
    [found] = scan({"src/db.py": line + "\n"})["findings"]
    assert found["kind"] == "secret" and "a password" in found["text"] and "Gk29ds" not in json.dumps(found)


SETTINGS = {".env": "NODE_ENV=production\nAPI_SECRET=q8Zt1vN4xRk7\n"}


@pytest.mark.parametrize("ignored,commands,said", [
    (False, [("init", "-q"), ("add", "-A")], "Git keeps this file"), (False, [("init", "-q")], "Git does not ignore this file, so the next commit"), (True, [("init", "-q")], None),
    (True, [("init", "-q"), ("add", "-f", "-A")], "Git keeps this file"), (False, [], "no .gitignore names this file, so the first commit"), (True, [], None)])
def test_a_settings_file_leaks_when_git_takes_it(scan, ignored, commands, said):
    write(scan.root, {**SETTINGS, ".gitignore": ".env*\n" if ignored else "dist\n"})
    for command in commands:
        git(scan.root, *command)
    report = scan({})
    assert [row["text"].startswith(said) for row in report["findings"]] == ([True] if said else [])
    assert "q8Zt1vN4xRk7" not in json.dumps(report)


@pytest.mark.parametrize("line", ["API_SECRET=q8Zt1vN4xRk7", f"DATABASE_URL=postgres://shop:{ODD}@db.shop.io/main", "export STRIPE_KEY='q8Zt1vN4xRk7'", "SMTP_PASSWORD=h7Gk29ds", "DB_HOST=db.shop.io\nDB_PASSWORD=h7Gk29ds",
                                  # A database on this computer says nothing about any other password.
                                  "DB_HOST=localhost\nSMTP_HOST=smtp.shop.io\nSMTP_PASSWORD=h7Gk29ds", "DB_HOST=localhost\nADMIN_PASSWORD=h7Gk29ds", "HOST=localhost\nSMTP_PASSWORD=h7Gk29ds",
                                  "DB_HOST=localhost\nMYSQL_HOST=db.shop.io\nMYSQL_PASSWORD=h7Gk29ds", "DB_HOST=localhost\nDB_REPLICA_HOST=db.shop.io\nDB_REPLICA_PASSWORD=h7Gk29ds",
                                  f"DATABASE_URL=postgres://shop:{ODD}@localhost/main?host=/cloudsql/acme:us-central1:main"])
def test_one_real_value_makes_a_settings_file_secret(scan, line):
    assert len(scan({".env": f"# your settings, for example\nNEXT_PUBLIC_KEY=pk_{MIXED[:20]}\n{line}\n"})["findings"]) == 1


def test_the_files_here_hold_nothing_that_github_warns_the_owner_about(forge):
    """It goes by form alone, so a test joins its made-up keys from parts."""
    names = json.loads((ROOT / ".codex-plugin/package-files.json").read_text(encoding="utf-8"))
    names += [path.relative_to(ROOT).as_posix() for path in (ROOT / "docs7").glob("*.mdx")]
    texts = {name: (ROOT / name).read_bytes().decode("utf-8", "replace") for name in names}
    assert [(name, line, what) for name, text in texts.items() for line, what, _ in forge.security_scan.secrets_in(name, text, code=True)] == []


@pytest.mark.parametrize("name,text", [
    (".env.example", f"API_SECRET=q8Zt1vN4xRk7\nKEY=\"{PRIVATE}\\n...\\n-----END\"\n"), (".env", "NODE_ENV=production\nAPI_KEY=your-api-key-here\nDATABASE_URL=postgres://postgres:postgres@localhost:5432/app\n"),
    ("src/pay.ts", 'const key = "sk_live_xxxxxxxxxxxxxxxx";\n'), ("lib/db.ts", f'createClient(url, "{token(role="anon", iss="supabase")}");\n'),
    ("lib/local.ts", f'createClient(url, "{token(role="service_role", iss="supabase-demo")}");\n'), ("lib/pem.ts", 'const encoded = value.startsWith("LS0t' + 'LS1CRUdJTiBQ");\n'), ("docker-compose.yml", "url: postgres://app:password1@db:5432/app\n"),
    (".env", "DATABASE_URL=mysql://root:h7Gk29ds@localhost/app\nDB_PASSWORD=${VAULT_PASSWORD}\nNEXT_PUBLIC_API_KEY=q8Zt1vN4xRk7\n"), (".env", "DB_HOST=127.0.0.1\nDB_PASSWORD=h7Gk29ds\n"), (".env", "DB_HOST=localhost:5432\nDB_PASSWORD=h7Gk29ds\n"),
    (".env", "DB_HOST=db\nPOSTGRES_PASSWORD=h7Gk29ds\nREDIS_HOST=127.0.0.1\nREDIS_PASSWORD=h7Gk29ds\nSMTP_SERVER=localhost\nSMTP_PASS=h7Gk29ds\nPGHOST=/tmp\nPGPASSWORD=h7Gk29ds\nAPI_KEY_FILE=/run/secrets/api_key\n"),
    ("src/db.ts", 'const url = `postgres://${user}:${password}@db.shop.io/main`;\n'), ("src/form.tsx", 'const text = { password: "auth.password.label1", newPassword: "/account/password2" };\n'),
    ("src/fire.ts", f'const firebaseConfig = {{ authDomain: "a", apiKey: "AIza{KEY_BODY[20:55]}" }};\n'), ("src/saml.rs", f'let pem = "{PRIVATE}\\nMIIBVgIBADANBg==\\n";\n')])
def test_what_looks_like_a_secret_and_is_none(scan, name, text):
    assert [row for row in scan({name: text})["findings"] if row["kind"] == "secret"] == []


@pytest.mark.parametrize("gone", [("rm", "-q", "--cached", "caf\u00e9/.env"), ("mv", "caf\u00e9/.env", "caf\u00e9/.env.example")], ids=lambda gone: gone[0])
def test_a_deleted_settings_file_still_leaks_from_the_history(scan, gone):
    """Also when the project is one folder of its repository."""
    write(scan.root, {"caf\u00e9/.env": f"KEY={STRIPE}\n", "a.py": ""})
    git(scan.root.parent, "init", "-q")
    for command in (("add", "-A"), ("commit", "-qm", "one"), gone, ("commit", "-qm", "two")):
        git(scan.root, *command)
    write(scan.root, {".gitignore": ".env\n"})
    [found] = [row for row in scan({})["findings"] if row["file"] == "caf\u00e9/.env"]
    assert found["line"] is None and "the history still holds its secrets" in found["text"]


@pytest.mark.parametrize("kind,name,text", [
    ("exposed-secret", "src/a.ts", "const k = process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY;"), ("exposed-secret", "src/a.ts", "const k = import.meta.env.VITE_OPENAI_API_KEY;"),
    ("exposed-secret", "src/a.ts", "new OpenAI({ apiKey, dangerouslyAllowBrowser: true });"), ("known-secret", "src/a.ts", 'const s = process.env.JWT_SECRET || "supersecretkey";'),
    ("known-secret", "a.py", 'SECRET = os.getenv("SECRET_KEY", "change-me")'), ("known-secret", "shop/settings.py", 'SECRET_KEY = "django-insecure-abc"'),
    ("known-secret", "src/a.ts", 'const t = jwt.sign({ id: 1, role: "a" }, "secret");'), ("sql-text", "src/a.ts", "await db.query(`select * from t where id = ${id}`);"),
    ("sql-text", "a.py", 'cur.execute(f"delete from t where id = {id}")'), ("sql-text", "a.py", 'cur.execute("select * from t where id = %s" % id)'),
    ("shell-text", "src/a.ts", "exec(`convert ${file} out.png`);"), ("raw-html", "src/a.tsx", "<div dangerouslySetInnerHTML={{ __html: post.body }} />"),
    ("runs-code", "a.py", "value = eval(text)"), ("open-origin", "src/a.ts", "app.use(cors({ origin: true, credentials: true }));"),
    ("no-certificate-check", "src/a.ts", "new Agent({ rejectUnauthorized: false });"), ("unverified-token", "a.py", 'jwt.decode(t, options={"verify_signature": False})'),
    ("debug-on", "shop/settings.py", "DEBUG = True"), ("weak-cookie", "src/a.ts", "res.cookie('s', s, { httpOnly: false });"),
    ("guessable", "src/a.ts", "const resetToken = Math.random().toString(36);"), ("weak-password-hash", "a.py", "stored = hashlib.md5(password.encode())"),
    ("open-fetch", "src/a.ts", "const r = await fetch(req.query.url);"), ("open-redirect", "src/a.ts", "res.redirect(req.query.next);"),
    ("trusts-caller", "app/api/x/route.ts", "export async function POST(req) { const { price } = await req.json(); }"),
    ("open-rules", "firestore.rules", "    allow read, write: if true;"), ("open-rules", "database.rules.json", '{"rules": {".write": true}}'),
    ("any-account-rules", "firestore.rules", "    allow read, write: if request.auth != null;"), ("open-rules", "firestore.rules", "service cloud.firestore { match /{path=**} { allow read, write: if true; } }"),
    ("open-rules", "storage.rules", "match /{file} { allow get, list; }"), ("open-rules", "firestore.rules", "allow read, write: if request.time < timestamp.date(2027, 1, 1);"),
    ("open-rules", "firestore.rules", "allow read: if resource.data.shared == true || (true);"), ("any-account-rules", "firestore.rules", "function known() { return request.auth.uid != null; } match /a { allow write: if known(); }"),
    ("any-account-rules", "database.rules.json", '{"rules": {"notes": {".read": "auth !== null"}}}'), ("no-gateway-check", "supabase/config.toml", "verify_jwt = false"),
    ("source-maps", "next.config.js", "module.exports = { productionBrowserSourceMaps: true };"), ("wipes-data", "package.json", '{"scripts": {"reset": "prisma migrate reset --force"}}'),
    ("wipes-data", "infra/main.tf", "  deletion_protection = false")])
def test_risky_lines_are_leads(scan, kind, name, text):
    assert [(row["kind"], row["file"], row["line"]) for row in scan({name: text + "\n"})["findings"]] == [(kind, name, 1)]


@pytest.mark.parametrize("name,text", [
    ("src/a.ts", 'const url = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "http://localhost:54321";'), ("src/a.ts", 'const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "public-anon-key";'),
    ("src/a.ts", 'const mode = process.env.NODE_ENV || "development";'), ("src/a.ts", "const s = process.env.JWT_SECRET;"), ("a.py", 'SECRET_KEY = os.environ["SECRET_KEY"]'),
    ("src/a.ts", "await db.query('select * from t where id = $1', [id]);"), ("src/a.ts", "await sql`select * from t where id = ${id}`;"), ("a.py", 'cur.execute("select * from t where id = %s", (id,))'),
    ("a.py", "jwt.decode(token, key, algorithms=['HS256'])"), ("src/a.tsx", "<script dangerouslySetInnerHTML={{ __html: JSON.stringify(ld) }} />"), ("src/a.ts", 'el.innerHTML = "";'),
    ("src/a.tsx", "<Row key={Math.random()} />"), ("shop/settings/dev.py", "DEBUG = True"), ("src/a.ts", "// eval(text)"), ("scripts/build.py", "subprocess.run(command, shell=True)"),
    ("tests/a.test.ts", 'const s = jwt.sign({}, "secret");'), ("src/form.tsx", "const total = input.price;"), ("firestore.rules", "    allow read: if request.auth.uid == userId;"),
    ("firestore.rules", "// allow read: if true;"), ("firestore.rules", "allow read, write: if false;"), ("firestore.rules", "allow read: if request.auth != null && request.auth.uid == userId;"),
    ("firestore.rules", "function mine() { return request.auth.uid == resource.data.owner; } allow read: if mine();"), ("database.rules.json", '{"rules": {".read": "auth.uid === $id", ".write": false}}'),
    ("src/a.ts", "app.use(cors({ origin: 'https://shop.io', credentials: true }));"), ("rollup.config.js", "export default { output: { sourcemap: true } };")])
def test_ordinary_lines_are_not(scan, name, text):
    assert scan({name: text + "\n"})["findings"] == []


def test_what_starting_the_project_would_touch_is_named_without_its_value(scan):
    report = scan({".gitignore": ".env*\n", "package.json": "{}", ".env.local": f"DATABASE_URL=postgres://a:{WORD}@db.shop.io/main\nSTRIPE_KEY={STRIPE}\nRESEND_API_KEY=re_8dh3kd93kdl2\n"
                   "REDIS_URL=redis://localhost:6379\nNEXT_PUBLIC_SUPABASE_URL=https://abcd.supabase.co\nPORT=3000\n",
                   ".env.production": f"DATABASE_URL=postgres://a:{WORD}@db.shop.io/main\n", ".env.example": "DATABASE_URL=postgres://a:b@db.shop.io/main\n"})
    assert [(row["file"], row["name"], row["text"]) for row in report["starting_it_touches"]] == [
        (".env.local", "DATABASE_URL", "a database that is not on this computer, the one production uses"), (".env.local", "STRIPE_KEY", "live payments"),
        (".env.local", "RESEND_API_KEY", "a service that sends real messages"), (".env.local", "NEXT_PUBLIC_SUPABASE_URL", "a hosted Supabase project"),
        (".env.production", "DATABASE_URL", "a database that is not on this computer")]
    assert "h7Gk29ds" not in json.dumps(report) and STRIPE not in json.dumps(report)


@pytest.mark.parametrize("line,named", [
    ("PGHOST=db.shop.io", "a database"), ("DB_HOST='db.shop.io'", "a database"), ("DB_HOST=db-production", "a database"), (f"REDIS_URL=rediss://:{WORD}@cache.shop.io:6379", "a database"), (f"DATABASE_URL=postgres://a:{ODD[:5]}/29ds@db.shop.io/main", "a database"),
    ("DATABASE_URL=postgresql:///main?host=db.shop.io", "a database"), ("DATABASE_URL=postgresql://localhost/main?sslmode=require&host=db.shop.io", "a database"),
    ("DATABASE_URL=postgresql:///main?hostaddr=10.20.30.40", "a database"), ("DATABASE_URL=postgresql://localhost/main?hostaddr=10.20.30.40", "a database"), ("DB_HOST=[::1]:5432", None), ("DB_HOST=$OTHER", None),
    ("DATABASE_URL=postgresql://app@%2Fcloudsql%2Facme/main", "a database"), ("DATABASE_URL=postgresql://localhost/main?%68ost=db.shop.io", "a database"),
    ("DATABASE_URL=postgresql:///main?host=/var/run/postgresql", None), ("DATABASE_URL=postgresql:///main?host=%2Ftmp", None), ("DATABASE_URL=postgresql://app@%2Ftmp/main", None), ("DATABASE_URL=postgresql:///main?host=${HOST}", None),
    ("export DATABASE_URL=mysql://a:b@10.20.30.40/main", "a database"), ("SMTP_HOST=smtp.shop.io", "a service that sends real messages"), ("PGHOST=localhost", None), ("SMTP_HOST=sandbox.smtp.mailtrap.io", None),
    ("DATABASE_URL=postgres://a:b@127.0.0.1/main", None), ("DATABASE_URL=file:./dev.db", None), ("API_URL=https://api.shop.io", None)])
def test_a_server_somewhere_else_is_named_by_host_or_address(scan, line, named):
    report = scan({".gitignore": ".env\n", ".env": f"PORT=3000\n{line}\n"})
    assert [(row["line"], row["text"].startswith(named)) for row in report["starting_it_touches"]] == ([(2, True)] if named else [])
    assert "Gk" not in json.dumps(report)


def test_a_plan_in_a_comment_is_no_safeguard(scan):
    door = {"src/app.js": '// TODO: helmet, zod, sentry, rate limit\nconst app = express();\napp.get("/", (q, r) => r.end());\n'}
    assert len(scan(door)["absent"]) == 5


def test_missing_safeguards_are_named_until_the_project_has_them(scan):
    door = {"package.json": "{}", "src/app.js": 'const app = express();\napp.get("/", (q, r) => r.end());\n'}
    assert len(scan(door)["absent"]) == 6
    assert scan({"package.json": '{"dependencies": {"zod": "4", "@sentry/node": "10", "helmet": "8", "express-rate-limit": "8"}}', "package-lock.json": "{}",
                 "tests/access.test.js": 'expect(response.status).toBe(403);\n'})["absent"] == []


def test_routes_it_cannot_read_are_named(scan):
    gaps = " ".join(scan({"config/routes.rb": "resources :orders\n", "package.json": '{"dependencies": {"graphql": "16"}}'})["gaps"])
    assert "Rails routes are not in this list" in gaps and "GraphQL fields" in gaps


@pytest.mark.parametrize("file,text,said", [
    ("app.rb", 'require "sinatra"\nget("/") { "x" }\n', "Sinatra routes"), ("api.rb", "class API < Grape::API\nend\n", "Grape routes"), ("routes/web.php", "Route::get('/', fn () => 1);\n", "php artisan route:list"),
    ("save.php", "<?php echo $_POST['a'];\n", "Routes in plain PHP"), ("src/A.php", "#[Route('/a')]\n", "php bin/console debug:router"), ("plugin.php", "register_rest_route('a', 'b', []);\n", "WordPress routes"),
    ("lib/web/router.ex", "defmodule Web.Router do\n  use Phoenix.Router\nend\n", "mix phx.routes"), ("src/A.java", '@GetMapping("/a")\n', "Spring routes"), ("src/A.kt", 'routing { get("/") {} }\n', "Ktor routes"),
    ("Program.cs", 'app.MapGet("/", () => 1);\n', "ASP.NET routes"), ("server.js", "http.createServer((req, res) => res.end()).listen(3000);\n", "tells apart itself"), ("worker.js", "export default {\n  async fetch(request, env) {}\n};\n", "a Worker tells apart"),
    ("index.js", "exports.handler = async (event) => 1;\n", "Lambda handlers"), ("app/routes.ts", 'export default [route("/a", "a.tsx")];\n', "npx react-router routes"),
    ("app/routes.ts", 'import { route } from "@react-router/dev/routes";\nexport default [route("/a", page)];\n', "npx react-router routes"), ("main.py", "import tornado.web\n", "Tornado routes"),
    ("requirements.txt", "litestar==2.1\n", "Routes in litestar"), ("package.json", '{"dependencies": {"@strapi/strapi": "5"}}', "Routes in @strapi/strapi"), ("api.proto", "service Orders {\n}\n", "gRPC services"),
    ("src/routes/orders.js", 'module.exports = (x) => {\n  x.get("/orders", list);\n};\n', "Not every route could be read in src/routes/orders.js"), ("src/a.js", "for (const [method, path] of table) app[method](path, run);\n", "Not every route could be read in src/a.js"),
    ("src/a.js", 'app.route("/orders")[method](list);\n', "Not every route could be read in src/a.js"), ("src/a.js", 'const orders = app.route("/orders");\norders.get(list);\n', "Not every route could be read in src/a.js"),
    ("src/a.ts", "const app = new OpenAPIHono();\napp.openapiRoutes([list, show] as const);\n", "Not every route could be read in src/a.ts"),
    ("src/a.js", "app.listen(3000);\n", "No route was found in 1 code file, though src/a.js listens for requests"), ("src/a.js", "export const a = 1;\n", "No route was found in 1 code file."),
    ("src/big.js", "//" + "x" * 1024 * 1024, "larger than 1 MiB: src/big.js"), ("src/fire.ts", 'import { getFirestore } from "firebase/firestore";\n', "Firebase's rules are not in this project")], ids=lambda value: value[:30].strip())
def test_what_is_left_out_is_said(scan, file, text, said):
    assert any(said in gap for gap in scan({file: text})["gaps"])


@pytest.mark.parametrize("file,text", [("src/a.js", "// app[method](path, run) and http.createServer((req, res) => 1)\n"), ("a.py", '"""How tornado.web compares."""\n# import strawberry\n')])
def test_a_server_in_a_comment_is_none(scan, file, text):
    assert scan({file: text})["gaps"] == ["No route was found in 1 code file."]


@pytest.mark.parametrize("file,text,calls", [
    ("app.ts", 'const app = express();\napp.get("/a", (req, res) => res.end());\napp.head("/a", has);\napp.sse("/news", tell);\napp.sse("/more", tell);\n', "head, sse"),
    ("app.ts", 'const app = new Hono().get("/a", list).sse("/news", tell);\n', "sse"),
    ("app.ts", 'const app = new OpenAPIHono();\napp.openapi(createRoute(orders), list);\n', "openapi"), ("app.ts", 'const app = new OpenAPIHono();\napp.openapi({ ...orders, path: "/a" }, list);\n', "openapi"),
    ("users.ts", 'export default createRouter()\n  .openapi(ROUTES.list, list)\n  .openapi(ROUTES.one, one);\n', "openapi"), ("users.ts", 'const users = createRouter();\nusers.openapi(ROUTES.list, list);\n', "openapi"),
    ("app.ts", 'const app = new OpenAPIHono().openapi(routes.list, list).openapi(createRoute({ method: "get", path: "/a" }), show);\n', "openapi"),
    ("app.ts", 'const app = express();\napp.get("/a", (req, res) => res.end());\napp.openapi(made, answer);\napp.route(more());\nserver.route(table);\n', "openapi, route"),
    ("main.go", 'func routes() {\n\tr := chi.NewRouter()\n\tr.Get("/a", list)\n\tr.PathGroup("/npm/*", func(g *web.Group) {\n\t\tg.MatchPath("GET", "/<name>", show)\n\t})\n\tr.Announce("SUBSCRIBE", "/a", tell)\n}\n', "PathGroup, Announce"),
    ("main.py", 'app = FastAPI()\n\n\n@app.get("/a")\ndef a():\n    pass\n\n\n@mcp.custom_route("/health", methods=["GET"])\ndef health(request):\n    pass\n\n\napp.add_api_route(prefix + "/late", a)\n', "custom_route, add_api_route"),
    ("main.py", 'app = Flask(__name__)\n\nfor path, view in PARTS:\n    app.add_url_rule(path, view_func=view)\n\napi.add_resource(Orders, *PATHS)\n', "add_url_rule, add_resource"),
    ("main.py", 'app = web.Application()\napp.router.add_get("/a", a)\n\nfor path, view in PARTS:\n    app.router.add_post(path, view)\n', "add_post"),
    ("urls.py", "urlpatterns = [\n    path(settings.HOOK, shop.hook),\n]\n", "path"),
    ("main.go", 'import "github.com/gin-gonic/gin"\n\nfunc main() {\n\tr := gin.New()\n\tr.GET("/a", list)\n\tstaff := admins(r)\n\tstaff.POST("/a", add)\n}\n', "POST"),
    ("main.go", 'import "github.com/gin-gonic/gin"\n\nfunc main() {\n\tr := gin.New()\n\tr.GET("/a", list)\n\tr.Match([]string{"GET", "HEAD"}, "/b", ok)\n\tr.Match(allowed, where, all)\n}\n', "Match"),
    ("main.go", 'import (\n\t"github.com/gin-gonic/gin"\n\t"github.com/go-chi/chi/v5"\n)\n\nfunc main() {\n\tr := gin.New()\n\tr.GET("/a", list)\n\tr.Match(allowed, where, all)\n}\n', "Match"),
    ("main.go", 'import "github.com/go-chi/chi/v5"\n\nfunc main() {\n\tr := chi.NewRouter()\n\tstaff := r.With(auth)\n\tstaff.Get("/a", list)\n}\n', "Get"),
    ("main.go", 'func (r *systemRouter) initRoutes() {\n\tr.routes = []router.Route{\n\t\trouter.NewGetRoute("/version", r.getVersion),\n\t\trouter.NewPostRoute("/auth", r.postAuth),\n\t}\n}\n', "NewGetRoute, NewPostRoute"),
    ("main.rs", 'fn app() -> OpenApiRouter {\n    OpenApiRouter::new().routes(routes!(list, add)).route("/a", get(list))\n}\n', "routes!"),
    ("app.js", 'const fastify = require("fastify")();\nfastify.get("/a", (req, reply) => reply.send(1));\nfastify.route(orders);\n', "route"),
    ("orders.js", 'module.exports = (app) => {\n  app.get(where, list);\n  app.post(where, signedIn, add);\n};\n', "get, post"),
    ("orders.js", 'module.exports = (app, base) => {\n  app.get(`${base}/orders`, list);\n  app.post(base + "/orders", signedIn, add);\n};\n', "get, post"),
    ("orders.js", 'module.exports = (app, base) => {\n  app.get(path.join(base, "orders"), list);\n  app.post([url("/orders")], signedIn, add);\n  app.put(`${base}orders`, change);\n  app.set(name(base), 1);\n};\n', "get, post, put"),
    ("orders.ts", 'export default (app) => {\n  app.delete(url<Shop>("/orders"), drop);\n};\n', "delete"),
    ("app.ts", 'const v1 = (options) => createRoute({ ...options, path: `/v1${options.path}` });\nconst app = new OpenAPIHono();\napp.get("/a", list);\napp.openapi(v1({ method: "get", path: "/b" }), list);\n', "openapi"),
    ("web.py", 'from aiohttp import web\n\napp.router.add_get("/a", a)\napp.router.add_resource(where).add_route("GET", b)\n', "add_resource"),
    ("web.py", 'from aiohttp import web\n\n\n@routes.get("/a")\nasync def a(request):\n    return 1\n\n\n@routes.route("*", "/b")\nasync def b(request):\n    return 2\n', "route"),
    ("a.controller.ts", 'import { Controller, Get, RequestMapping } from "@nestjs/common";\n@Controller("a")\nexport class A {\n  @Get("x")\n  x() {}\n  @RequestMapping({ path: "b", method: RequestMethod.POST })\n  b() {}\n}\n', "RequestMapping"),
    ("main.py", 'app = FastAPI()\napp.add_api_route("/a", a)\nfor route in ROUTES:\n    app.add_api_route(**route)\n', "add_api_route"),
    ("main.py", 'from starlette.routing import Route\n\nroutes = [Route(endpoint=a, path="/a"), Route("/b", b)]\n', "Route"), ("main.py", 'from sanic import Sanic\n\napp.add_route(handler=a, uri="/a")\n', "add_route"),
    ("main.rs", 'fn app() -> Router {\n    Router::new().route("/a", get(list)).route("/made", made()).route(PATH, get(list))\n}\n\n#[head("/b")]\nasync fn b() {}\n', "route, head")])
def test_calls_that_add_a_route_in_an_unknown_way_are_named(scan, file, text, calls):
    assert f"Not every route could be read in {file} (see {calls}): list them by hand." in scan({file: text})["gaps"]


@pytest.mark.parametrize("file,text", [
    ("app.ts", 'const app = express();\napp.get("/a", (req, res) => res.end());\napp.options("/a", cors());\napp.use("/api", limit, log);\napp.use("/files", express.static("public"));\napp.set("/x", 1);\nconst found = path.join("/a", name);\nfetchAll("/a", 1);\nrouter.push("/a", undefined);\nres.redirect("/a", 302);\napp.emit("/a", 1);\n'),
    ("main.ts", 'import { NestFactory } from "@nestjs/core";\nconst log = app.get(Log, { strict: false });\nconst port = app.get(PORT);\nconst config = app.get(ConfigService<Settings, true>);\nconst found = await server.get(url, { headers });\n'), ("a.ts", 'const route = subject.route("all");\nrouter.resolve(route);\n'),
    ("orders.ts", 'export const Id = z.string().openapi("Id");\nexport const Order = z.object({ id: Id.openapi({ example: "1" }) }).openapi("Order", { description: "One order" });\nexport const Late = Order.openapi({ title: "Late" }, { type: "object" });\nexport const Kept = Order.openapi(kept);\n'), ("trips.py", 'from fastapi import FastAPI\n\ntrip = Route(path=start, end=end)\n'),
    ("orders.tsx", 'import { router } from "@inertiajs/react";\nexport const save = (url, order) => router.post(url, order);\n'), ("late.ts", 'import { router } from "@inertiajs/react";\nexport const late = (id, order) => router.put(`${id}/late`, order);\n'),
    ("routing.py", 'from fastapi.routing import APIRoute\n\n\nclass Route(APIRoute, Timed):\n    def add_route(self, path=None, view=None):\n        pass\n'),
    ("web.go", 'func routes(m *web.Router) {\n\tm.Combo("/a", mayRead).Get(list).Post(add)\n}\n'),
    ("asked.go", 'import "github.com/go-chi/chi/v5"\n\nfunc known(r chi.Router, req *http.Request) bool {\n\treturn r.Match(chi.NewRouteContext(), req.Method, req.URL.Path)\n}\n'), ("views.py", 'from flask_appbuilder import expose\n\n\nclass Orders(BaseView):\n    @expose("/a")\n    def a(self):\n        pass\n'),
    ("main.go", 'func routes() {\n\thttp.HandleFunc("/a", list)\n\thttp.Handle("/files/", http.StripPrefix("/files/", files))\n\tr, err := http.NewRequest("GET", "/a", nil)\n\tr.Group("/b", func() {\n\t\tr.Get("/c", list)\n\t})\n\tfmt.Sprintf("/a/%d", 1)\n}\n'),
    ("main.py", 'app = FastAPI()\n\n\n@app.get("/a")\n@app.post("/b", status_code=201)\n@limits("/a")\n@cached("/tmp/a", 60)\ndef a():\n    pass\n\n\nadmin.add_view(Orders, "a/b")\napp.add_api_route("/late", a)\n'),
    ("urls.py", 'urlpatterns = [\n    path("a/", views.a),\n    path(settings.ADMIN, admin.site.urls),\n    path(settings.SHOP, include("shop.urls")),\n]\n'),
    ("main.rs", 'fn app() -> Router {\n    Router::new().route("/a", get(list)).nest("/b", b())\n}\n\nfn way(map: Map) {\n    map.route(from);\n}\n')])
def test_calls_that_add_no_route_are_not_named(scan, file, text):
    assert not any("Not every route" in gap for gap in scan({file: text})["gaps"])


def test_a_project_whose_routes_are_all_read_has_no_gaps(scan):
    assert scan({"package.json": '{"dependencies": {"express": "5"}}', "src/app.js": 'const app = express();\napp.get("/", (q, r) => r.end());\napp.listen(3000);\n', "tests/server.js": "http.createServer((req, res) => res.end());\n"})["gaps"] == []


def test_doors_are_found_whatever_the_file_is_called_or_written_in(scan):
    route = "export async function DELETE() {}\n"
    write(scan.root, {"src/latin.js": 'const app = express();\napp.get("/caf\u00e9", (q, r) => r.end());\n'.encode("latin-1"), "src/wide.js": 'const app = express();\napp.get("/wide", (q, r) => r.end());\n'.encode("utf-16"),
                      "app/api/test/route.ts": route, "app/api/build/[id]/route.ts": route, "app/api/orders/route.test.ts": route, "routes/test.js": 'const router = Router();\nrouter.get("/t", (q, r) => r.end());\n'})
    git(scan.root, "init", "-q")
    assert listed(scan({})) == "DELETE /api/build/[id], DELETE /api/test, GET /caf\u00e9, GET /t, GET /wide"
    git(scan.root, "add", "-A")
    (scan.root / "app/api/test/route.ts").unlink()  # Git still lists it until that is staged.
    assert listed(scan({})) == "DELETE /api/build/[id], GET /caf\u00e9, GET /t, GET /wide"


APP = {"src/app.js": 'const app = express();\napp.get("/", (q, r) => r.end());\napp.delete("/users/:id", (q, r) => { drop(q.params.id); r.end(); });\n'}


@pytest.fixture
def sheet(forge, scan):
    """Run the sheet again, after changing files or filling in rows by the start of their first cell."""
    path = scan.root / ".nicodeen" / "security" / "check.md"

    def run(files=None, **answers):
        write(scan.root, files or {})
        if answers:
            lines = path.read_text(encoding="utf-8").splitlines()
            for start, (verdict, shown) in answers.items():
                [at] = [number for number, line in enumerate(lines) if line.startswith(f"| {start}")]
                lines[at] = " | ".join([*lines[at].split(" | ")[:2], verdict, f"{shown} |"])
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        report, ways_in = forge.security_scan.scan(scan.root)
        return forge.security_sheet.update(scan.root, ways_in, report["shared_checks"])

    run.path = path
    return run


GET, DELETE = "GET / in src/app.js", "DELETE /users/:id in src/app.js"
TEST = {"tests/access.test.js": "// refuses\nexpect(status).toBe(403);\n"}


def test_every_way_in_wants_an_answer_and_a_test_that_shows_it(sheet):
    first = sheet(APP)
    assert first["unanswered"] == [DELETE, GET] and not first["complete"]
    second = sheet(TEST, GET=("public", "the owner said the home page is for everyone"), DELETE=("refused", "requireAdmin in src/app.js:3"))
    assert second["unanswered"] == [] and second["unproven"] == [f"{DELETE}: name the test that shows it"]
    assert sheet(DELETE=("fixed", "tests/access.test.js:9"))["unproven"] == [f"{DELETE}: tests/access.test.js has 2 lines"]
    assert sheet(DELETE=("Fixed", "`tests/access.test.js:2`"))["complete"]


@pytest.mark.parametrize("verdict,shown,listed", [("open", "", "open"), ("unseen", "needs a live account", "unseen"), ("safe", "it looks fine", "unproven"), ("public", "", "unproven")])
def test_other_verdicts(sheet, verdict, shown, listed):
    sheet(APP)
    report = sheet(GET=("public", "home page"), DELETE=(verdict, shown))
    assert len(report[listed]) == 1 and report["complete"] is (verdict == "unseen")


def test_changed_code_is_asked_about_again_and_moved_code_is_not(sheet):
    sheet({**APP, **TEST})
    assert sheet(GET=("public", "home page"), DELETE=("refused", "tests/access.test.js:2"))["complete"]
    moved = {"src/app.js": "// a note\n" + APP["src/app.js"]}
    assert sheet(moved)["complete"] and "src/app.js:4" in sheet.path.read_text(encoding="utf-8")
    report = sheet({"src/app.js": moved["src/app.js"].replace("drop(q", "archive(); drop(q")})
    assert report["changed"] == [DELETE] and not report["complete"]


FIRESTORE = "service cloud.firestore {\n  match /databases/{db}/documents {\n    match /posts/{id} {\n      allow read: if true;\n    }\n  }\n}\n"


@pytest.mark.parametrize("name,text,old,new,kind", [
    (".env", "NODE_ENV=production\nAPI_SECRET=q8Zt1vN4xRk7\n", "q8Zt", "t2Wq", "secret"), ("key.pem", f"{PRIVATE}\n{KEY_BODY}\n", "7VJTUt9U", "9XKUVu1V", "secret"),
    ("firestore.rules", FIRESTORE, "/posts/", "/users/", "open-rules"), ("src/a.py", '"""\f"""\nimport os\nos.system(f"rm {name}")\n', "rm", "cat", "shell-text")])
def test_a_lead_is_asked_about_again_when_what_it_is_about_changes(sheet, name, text, old, new, kind):
    """Not all of that stands on the line it names."""
    assert sheet({name: text})["unanswered"] == [f"{kind} in {name}"]
    assert sheet(**{kind: ("harmless", "it opens nothing")})["complete"]
    assert sheet({name: text.replace(old, new)})["changed"] == [f"{kind} in {name}"]


def test_a_note_in_the_rules_asks_nothing_again(sheet):
    sheet({"firestore.rules": FIRESTORE})
    sheet(open=("public", "the owner said posts are for everyone"))
    assert sheet({"firestore.rules": "// a note\n" + FIRESTORE})["complete"]


def test_a_settings_file_is_asked_about_again_once_git_keeps_it(sheet, scan):
    write(scan.root, SETTINGS)
    git(scan.root, "init", "-q")
    sheet()
    assert sheet(secret=("harmless", "only this computer has it"))["complete"]
    git(scan.root, "add", "-A")
    assert sheet()["changed"] == ["secret in .env"]


def test_an_answer_about_the_history_stays_until_another_secret_gets_there(sheet, scan):
    def leak(value):
        write(scan.root, {".env": f"API_SECRET={value}\n"})
        for command in (("add", "-f", ".env"), ("commit", "-qm", "in"), ("rm", "-q", "--cached", ".env"), ("commit", "-qm", "out")):
            git(scan.root, *command)

    write(scan.root, {".gitignore": ".env\n"})
    git(scan.root, "init", "-q")
    leak("q8Zt1vN4xRk7")
    sheet()
    assert sheet(secret=("fixed", "the owner replaced it on 20 December"))["complete"]
    git(scan.root, "branch", "old")
    git(scan.root, "commit", "-q", "--amend", "-m", "the same in another commit, as a squash merge leaves it")
    assert sheet({".env": "API_SECRET=t2Wq5pN8xRk1\n"})["complete"]
    git(scan.root, "branch", "-qD", "old")
    assert sheet()["complete"]
    leak("m4Lp9sH2vTz6")
    assert sheet()["changed"] == ["secret in .env"]


ANSWERS = {"GET": ("public", "home page"), "DELETE": ("refused", "tests/access.test.js:2")}


@pytest.mark.parametrize("files,asked", [
    ({"src/app.js": APP["src/app.js"].replace("\n", "\napp.use(requireAdmin);\n", 1)}, [DELETE, GET]),
    ({"src/app.js": APP["src/app.js"].replace("\n", "\napp.use((req, res, next) => req.user?.staff ? next() : res.end());\n", 1)}, [DELETE, GET]),
    ({"src/app.js": APP["src/app.js"].replace("\n", '\napp.use("/users", requireAdmin);\n', 1)}, [DELETE]), ({"src/app.js": APP["src/app.js"] + "app.use(requireAdmin);\n"}, []),
    ({"src/server.js": 'import { staffOnly } from "./staff.js";\napp.use("/api", staffOnly, routes);\n', "src/staff.js": "export function staffOnly(req, res, next) { return req.user?.staff ? next() : res.end(); }\n"}, []),
    ({"api/main.py": "app.include_router(orders.router, dependencies=[Depends(get_current_user)])\n"}, [])], ids=["above", "written there", "for some", "below", "in another file", "in Python"])
def test_a_check_that_comes_asks_again_about_what_it_covers_and_one_that_goes_about_all(sheet, files, asked):
    """A new one opens no door, while one that went may have closed any, in whichever file."""
    sheet({**APP, **TEST})
    assert sheet(**ANSWERS)["complete"]
    assert sheet(files)["changed"] == asked
    assert sheet(**ANSWERS)["complete"]
    changed = {name: text.replace("requireAdmin", "requireUser").replace("user?.staff", "user").replace("get_current_user", "get_current_admin") for name, text in files.items()}
    assert sheet(changed)["changed"] == [DELETE, GET]
    assert sheet(**ANSWERS)["complete"]
    assert sheet({**dict.fromkeys(files, ""), **APP})["changed"] == [DELETE, GET]


def test_a_middleware_that_lets_more_addresses_through_asks_again(sheet):
    gate = 'import { NextResponse } from "next/server";\nexport async function middleware(req) {\n  await requireUser(req);\n}\nexport const config = { matcher: ["/users/:path*"] };\n'
    layout = "export default async function Layout() {\n  await requireUser();\n  return <p>a</p>;\n}\n"
    sheet({**APP, **TEST, "middleware.ts": gate, "app/(shop)/layout.tsx": layout})
    assert sheet(**ANSWERS)["complete"]
    assert sheet({"middleware.ts": "// a note\n" + gate, "app/(shop)/layout.tsx": layout.replace("<p>a", "<p>b")})["complete"]
    assert sheet({"middleware.ts": gate.replace("/users", "/admin")})["changed"] == [DELETE, GET]


def test_a_check_before_a_whole_router_is_no_part_of_its_routes(sheet):
    routes = 'export function routes() {\n  const api = Router();\n  api.get("/a", (q, r) => r.end("a"));\n  api.get("/b", (q, r) => r.end("b"));\n  return api;\n}\n'
    asks = "export function onlyUs(req, res, next) {\n  return req.user ? next() : res.end();\n}\n"
    sheet({"src/server.js": 'import { onlyUs } from "./asks.js";\nimport { routes } from "./routes.js";\napp.use("/api", onlyUs, routes());\n', "src/routes.js": routes, "src/asks.js": asks})
    answers = {"GET /a": ("public", "home page"), "GET /b": ("public", "home page")}
    assert sheet(**answers)["complete"]
    assert sheet({"src/routes.js": routes.replace('end("a")', 'end("A")')})["changed"] == ["GET /a in src/routes.js"]
    assert sheet(**answers)["complete"]
    assert sheet({"src/asks.js": asks.replace("req.user", "req.user || req.query.demo")})["changed"] == ["GET /a in src/routes.js", "GET /b in src/routes.js"]


def test_a_table_that_a_browser_reaches_wants_an_answer(sheet):
    file = "supabase/migrations/1.sql"
    own = ENABLED + "create policy p on notes for select to authenticated using (auth.uid() = owner);\n"
    assert sheet({**SUPABASE, **TEST, file: own})["unanswered"] == [f"table notes in {file}"]
    assert sheet(table=("refused", "tests/access.test.js:2"))["complete"]
    assert sheet({file: "-- a note\n" + own})["complete"]
    assert sheet({file: own.replace("= owner", "= author")})["changed"] == [f"table notes in {file}"]
    for closed in (ENABLED, own.replace("authenticated", "service_role"), own + "revoke all on table notes from anon, authenticated;"):
        assert sheet({file: closed})["rows"] == 0


def answer(sheet, **by_line):
    """Fill in the rows of `src/app.js` by their lines, for doors that share a name."""
    text = sheet.path.read_text(encoding="utf-8")
    for line, (verdict, shown) in by_line.items():
        text, count = re.subn(rf"(\| src/app\.js:{line[1:]} \|).*", rf"\1 {verdict} | {shown} |", text)
        assert count == 1
    sheet.path.write_text(text, encoding="utf-8")
    return sheet()


ROUTERS = 'const a = Router(), b = Router();\na.get("/", (q, r) => r.end("a"));\nb.get("/", (q, r) => r.end("b"));\n'


def test_doors_that_share_a_name_keep_their_own_answers(sheet):
    assert sheet({"src/app.js": ROUTERS, **TEST})["unanswered"] == ["GET / in src/app.js:2", "GET / in src/app.js:3"]
    report = answer(sheet, _2=("public", "home page"), _3=("open", ""))
    assert report["open"] == ["GET / in src/app.js:3"] and not report["complete"] and not report["unanswered"]
    report = sheet({"src/app.js": "// a note\n" + ROUTERS.replace('"a"', '"A"')})
    assert report["changed"] == ["GET / in src/app.js:3"] and report["open"] == ["GET / in src/app.js:4"]


def test_a_door_that_takes_a_known_name_is_asked_about(sheet):
    sheet({"src/app.js": ROUTERS, **TEST})
    assert answer(sheet, _2=("public", "home page"), _3=("public", "the other home page"))["complete"]
    report = sheet({"src/app.js": ROUTERS.replace("a.get(", 'b.get("/", (q, r) => r.end("new"));\na.get(')})
    assert report["unanswered"] == ["GET / in src/app.js:2"] and report["rows"] == 3


@pytest.mark.parametrize("code,asked", [(ROUTERS, ["GET / in src/app.js:2", "GET / in src/app.js:3"]), (ROUTERS.replace('b.get("/"', 'b.get("/b"'), [])])
def test_an_older_sheet_keeps_an_answer_only_where_it_is_clear_whose_it_was(sheet, code, asked):
    sheet({"src/app.js": code, **TEST})
    assert answer(sheet, _2=("public", "home page"), _3=("public", "home page"))["complete"]
    text = sheet.path.read_text(encoding="utf-8")
    saved = {f"{name} in src/app.js": [code, answered, kind] for name, _, code, answered, kind in json.loads(re.search(r"nicodeen-security (.*) -->", text)[1])}
    sheet.path.write_text(re.sub(r"(nicodeen-security ).*( -->)", lambda match: match[1] + json.dumps(saved) + match[2], text), encoding="utf-8")
    assert sheet()["unanswered"] == asked


def test_an_answer_written_with_its_fix_counts(sheet):
    sheet({**APP, **TEST})
    fixed = {"src/app.js": APP["src/app.js"].replace('"/users/:id", ', '"/users/:id", requireAdmin, ')}
    assert sheet(fixed, GET=("public", "home page"), DELETE=("fixed", "tests/access.test.js:2"))["complete"]


def test_a_new_door_is_added_to_a_finished_sheet(sheet):
    sheet({**APP, **TEST})
    sheet(GET=("public", "home page"), DELETE=("refused", "tests/access.test.js:2"))
    assert sheet({"src/more.js": 'const app = express();\napp.post("/more", (q, r) => r.end());\n'})["unanswered"] == ["POST /more in src/more.js"]


def test_a_row_added_by_hand_stays_until_someone_deletes_it(sheet):
    orders = {"app/orders_controller.rb": "def create; end\n"}
    sheet({**APP, **TEST, **orders})
    added = "| POST /orders | app/orders_controller.rb:1 | refused | tests/access.test.js:2 |"
    text = sheet.path.read_text(encoding="utf-8")
    sheet.path.write_text(text.replace("\n\n<!--", f"\n{added}\n| the admin port | | unseen | it only opens in production |\n\n<!--"), encoding="utf-8")
    report = sheet(GET=("public", "home page"), DELETE=("refused", "tests/access.test.js:2"))
    assert report["complete"] and report["rows"] == 4 and report["unseen"] == ["the admin port in "]
    assert sheet()["complete"] and added in sheet.path.read_text(encoding="utf-8")
    assert sheet({"app/orders_controller.rb": "def create; Order.create!(params); end\n"})["changed"] == ["POST /orders in app/orders_controller.rb"]
    sheet.path.write_text("".join(line for line in sheet.path.read_text(encoding="utf-8").splitlines(True) if "/orders |" not in line), encoding="utf-8")
    assert sheet()["complete"] and sheet({"src/app.js": APP["src/app.js"].splitlines()[0]})["rows"] == 1


def test_notes_and_whole_answers_stay(sheet):
    """Around the table, in a column of one's own, behind a bar, and in a row that lacks its last one."""
    sheet({**APP, **TEST})
    shown = "`curl /users/1 || exit | jq .error`, held by tests/access.test.js:2"
    text = re.sub(r"(\| DELETE .*?\| .*?\|).*", rf"\1 refused | {shown}", sheet.path.read_text(encoding="utf-8"))
    text = re.sub(r"(\| GET .*?\| .*?\|).*", r"\1 public | home page |", text)
    text = text.replace("check\n", "check\n\nFor the launch on Monday.\n", 1).replace("Shown by |\n|---|", "Shown by | Asked |\n|---|---|", 1)
    text = text.replace("\n\n<!--", "\n| the admin port | | unseen | it only opens in production | Kim |\n\n## Later\n\nThe old | new shop.\n\n<!--") + "Pay Kim.\n"
    sheet.path.write_text(text, encoding="utf-8")
    report = sheet()
    assert report["complete"] and report["rows"] == 3 and report["unseen"] == ["the admin port in "]
    kept = sheet.path.read_text(encoding="utf-8")
    for note in ("# Security check\n\nFor the launch on Monday.\n", shown.replace("|", "\\|"), "it only opens in production \\| Kim |", "\n## Later\n\nThe old | new shop.\n", "\nPay Kim.\n"):
        assert kept.count(note) == 1, note
    assert sheet()["complete"] and sheet.path.read_text(encoding="utf-8") == kept


def test_a_sheet_whose_table_is_not_found_is_kept_whole(sheet):
    sheet({**APP, **TEST})
    text = sheet.path.read_text(encoding="utf-8").replace("| Way in | Where |", "| Where | Way in |")
    sheet.path.write_text(text, encoding="utf-8")
    assert sheet()["unanswered"] == [DELETE, GET]
    kept = sheet.path.read_text(encoding="utf-8")
    assert kept.startswith(text.partition("\n\n<!--")[0]) and kept.count("| Way in | Where |") == 1
    assert sheet()["unanswered"] == [DELETE, GET] and sheet.path.read_text(encoding="utf-8") == kept


def test_the_printed_report_hides_nothing_and_no_secret(scan):
    risky = "".join(f"const a{number} = eval(text);\n" for number in range(70))
    write(scan.root, {"src/risky.js": risky, "src/app.js": f"""const app = express();
app.post("/hooks/{STRIPE}", (q, r) => r.end());
app.put("/x", elsewhere);
app.use("/admin", requireAdmin);
app.get("/admin/all", (q, r) => r.end());
app.get("/me", requireAuth, (q, r) => r.end());
app.get("/orders/:id", requireAuth, (q, r) => r.end());
"""})
    text = run_raw("security-scan", "--target-dir", str(scan.root), "--pretty").stdout
    assert text.startswith("5 doors, 3 with no check in sight. 0 tables, 0 open. 71 other leads.")
    blocks = {block.partition("\n")[0]: block for block in text.split("\n\n")}
    assert "POST /hooks/[REDACTED]  src/app.js:2" in text and STRIPE not in text and "  and 11 more" in blocks["Leads"]
    assert len(blocks["No check in sight, though one further down may stand in front of it: ask as a stranger"].splitlines()) == 4
    assert "PUT /x  src/app.js:3 (the code of elsewhere was not found)" in text and "GET /admin/all  src/app.js:5 (maybe covered by requireAdmin in line 4)" in text
    assert blocks["Takes an id: ask for another customer's"].splitlines()[1:] == ["  GET /orders/:id  src/app.js:7 (requireAuth, no owner in sight)"]
    assert list(blocks)[-1].startswith("Counted as checked") and list(blocks.values())[-1].splitlines()[1:] == ["  GET /me  src/app.js:6 (requireAuth)"]


def test_the_command_prints_a_list_and_keeps_the_sheet_out_of_git(scan):
    write(scan.root, APP)
    git(scan.root, "init", "-q")
    plain = run_raw("security-scan", "--target-dir", str(scan.root), "--pretty")
    assert plain.returncode == 0 and "2 doors, 2 with no check in sight" in plain.stdout and "DELETE /users/:id  src/app.js:3" in plain.stdout
    kept = run_raw("security-scan", "--target-dir", str(scan.root), "--sheet", "--pretty")
    assert kept.returncode == 1 and ".nicodeen/security/check.md: 2 ways in, not finished." in kept.stdout
    assert git(scan.root, "status", "--short", "--untracked-files=all").split() == ["??", "src/app.js"]
    missing = run_raw("security-scan", "--target-dir", str(scan.root / "gone"))
    assert missing.returncode == 1 and json.loads(missing.stdout)["success"] is False
