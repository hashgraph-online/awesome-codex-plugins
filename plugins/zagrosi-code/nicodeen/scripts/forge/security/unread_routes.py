"""Say which routes the security scan could not read, and how to list them: other frameworks, large files, computed addresses."""

from __future__ import annotations

from collections.abc import Callable
import re
from pathlib import PurePosixPath

from ..changes import integrity as _integrity
from ..core import wording as _wording
from .caller_checks import Door
from .project_code import Sources
from .route_files import HOSTED, JS, ROUTE_CALL, is_addressed, placed
from .script_routes import is_hosted
from .security_doors import READERS
from .unread_calls import unread_calls

# Servers whose routes this list leaves out: what they are, the files that show one, what stands in them, and how to list the routes.
_SCRIPT = r".*\.[cm]?[jt]sx?$"
_MANIFEST = (r"(?:^|/)(?:package|composer)\.json$|(?:^|/)(?:Gemfile|go\.mod|Cargo\.toml|pyproject\.toml|requirements[\w.-]*\.txt|project\.clj|deps\.edn|pubspec\.yaml)$")
UNREAD = tuple((what, re.compile(files), re.compile(content, re.MULTILINE), how) for what, files, content, how in (
    ("Rails routes", r"(?:^|/)config/routes(?:/.+)?\.rb$", "", "run bin/rails routes"), ("Laravel routes", r"\.php$", r"\bRoute::(?:get|post|put|patch|delete|any|match|resource|apiResource|view|prefix|middleware|group|controller)\(", "run php artisan route:list"),
    ("Phoenix routes", r"\.ex$", r":router\b|\bPhoenix\.Router\b|\bPlug\.Router\b|\bdefmodule\s+\w*Web\.Router\b", "run mix phx.routes"), ("Symfony routes", r"\.php$", r"#\[Route\(|@Route\(", "run php bin/console debug:router"),
    ("WordPress routes", r"\.php$", r"\bregister_rest_route\s*\(|[\"'](?:wp_ajax|admin_post)_", "read each register_rest_route, wp_ajax_ and admin_post_"),
    ("Routes in plain PHP", r"\.php$", r"\$_(?:GET|POST|REQUEST|FILES)\b|php://input|\$(?:app|router|group)->(?:get|post|put|patch|delete|any|map)\(", "read each file that the web server hands out"),
    ("Sinatra routes", r"\.rb$", r"\brequire\s*\(?[\"']sinatra|\bSinatra::", "read each get, post, put, patch and delete block"), ("Grape routes", r"\.rb$", r"\bGrape::API\b", "read each resource block"),
    ("Spring routes", r"\.(?:java|kt|groovy)$", r"@(?:Rest)?Controller\b|@(?:Get|Post|Put|Patch|Delete|Request)Mapping\b", "open /actuator/mappings or read each mapping"),
    ("JAX-RS, Micronaut and servlet routes", r"\.(?:java|kt)$", r"\b(?:jakarta|javax)\.(?:ws\.rs|servlet)\b|\bio\.micronaut\.http\b", "read each annotated class"),
    ("Ktor routes", r"\.kts?$", r"\brouting\s*\{|\bio\.ktor\.server\b", "read each routing block"),
    ("ASP.NET routes", r"\.(?:cs|fs)$", r"\bMap(?:Get|Post|Put|Patch|Delete|Methods|Controllers|Group|Hub|RazorPages)\(|\[(?:Http(?:Get|Post|Put|Patch|Delete|Trigger)|ApiController|Route)\b|:\s*Controller(?:Base)?\b", "read each controller and Map call"),
    ("Addresses that a server of Node, Bun or Deno tells apart itself", r"^(?!.*supabase/functions/)" + _SCRIPT, r"\bcreate(?:Secure)?Server\(\s*(?:\{[^}]*\}\s*,\s*)?(?:async\b|\(|function\b)|\b(?:Bun|Deno)\.serve\(",
     "read what its function does with each"),
    ("Addresses that a Worker tells apart", _SCRIPT, r"^[ \t]*(?:async\s+)?fetch\s*\(\s*\w+\s*(?::\s*Request\b|,\s*env\b)|(?<!self\.)\baddEventListener\(\s*[\"']fetch[\"']", "read what its fetch function does with each"),
    ("Lambda handlers", r"^(?!.*netlify/).*\.(?:[cm]?[jt]s|py)$", r"\bexports\.handler\s*=|\bexport\s+const\s+handler\b[^=\n]*=\s*(?:\w+\()?\s*(?:async\s*)?\(?\s*_?event\b|\bdef\s+\w*handler\(\s*_?event\b",
     "read serverless.yml, template.yaml or the code that deploys them for what calls each"),
    ("Azure's and Google's functions", r"\.(?:[cm]?[jt]sx?|py)$", r"\b(?:app|functions)\.http\(\s*[\"']|\bfunc\.(?:FunctionApp|Blueprint)\(", "read each call of http or route"),
    ("Answers to HEAD and OPTIONS", r"\.(?:[cm]?[jt]sx?|py|go)$", r"^export\s+(?:(?:async\s+)?function|const)\s+(?:HEAD|OPTIONS)\b|^export\s*(?:const\s*)?\{[^{}]*\b(?:HEAD|OPTIONS)\b|@Options\(|\.\s*[oO]ptions\(\s*[\"'`][/*][^\"'`\n]*[\"'`]\s*(?!,\s*cors\b)[,)]",
     "read each one"),
    ("Files that Next writes, such as /sitemap.xml,", r"(?:^|/)app/(?:.*/)?(?:sitemap|robots|manifest|(?:opengraph|twitter)-image|(?:apple-)?icon)\.[jt]sx?$", r"\bexport\s+default\b", "read sitemap, robots and their like in app"),
    ("Routes in folders of Nitro", r"^(?!(?:.*/)?server/)(?:.*/)?(?:api|routes)/.+\.[cm]?[jt]s$", r"\b(?:define\w*|lazy)?[eE]ventHandler\s*[(<]", "read each file there"),
    ("Routes that Expo answers", r"(?:^|/)app/.*\+api\.[jt]sx?$", "", "read each file whose name ends in +api"),
    ("TanStack Start's server routes", _SCRIPT, r"\bserver\s*:\s*\{\s*(?:middleware\s*:\s*\[[^\]]*\]\s*,\s*)?handlers\s*:|\bcreate(?:API|Server)FileRoute\(", "read the handlers of each route"),
    ("React Router's routes", r"(?:^|/)app/routes\.[jt]s$", r"\A(?![\s\S]*@react-router/dev/routes)[\s\S]*\b(?:route|index|layout)\(|\.\.\.\s*(?!\(?\s*(?:await\s+)?(?:prefix|flatRoutes)\b)|\b(?:route\(\s*[^,()]{1,200},|(?:index|layout)\()\s*(?![\"'\s])", "run npx react-router routes"), ("Qwik's loaders and actions", _SCRIPT, r"\b(?:routeLoader|routeAction|globalAction|server)\$\(", "read each one"),
    ("Flask-AppBuilder's routes", r"\.py$", r"\bflask_appbuilder\b", "run flask routes"), ("Tornado routes", r"\.py$", r"\btornado\.web\b", "read the list its Application is given"), ("Streamlit, Gradio and Dash pages", r"\.py$", r"^[ \t]*(?:import|from)\s+(?:streamlit|gradio|dash)\b", "whoever reaches the page can use all of it"),
    ("GraphQL fields", r"(?:" + _MANIFEST + r")|\.py$", r"\"graphql\"\s*:|\"[\w@/-]*(?:apollo-server|apollo/server|graphql-yoga|type-graphql|lighthouse)[\w-]*\"|\bgraphql-ruby\b|\bgqlgen\b|\b(?:async-graphql|juniper)\b|^[ \t]*(?:import|from)\s+(?:strawberry|graphene|ariadne)\b|(?:^|[\"'])(?i:strawberry-graphql|graphene|ariadne)\b",
     "ask who may read or change each one in its resolver"),
    ("gRPC services", r"\.proto$", r"^[ \t]*service\s+\w+", "read each rpc and what its code asks"),
    ("Messages over a socket", _SCRIPT, r"\bio\.on\(\s*[\"']connection[\"']|\bnew\s+(?:WebSocketServer|WebSocket\.Server)\(", "read what each message may do"),
    ("Meteor methods", _SCRIPT, r"\bMeteor\.(?:methods|publish)\(", "read each method and publication"), ("Vapor routes", r"\.swift$", r"\bimport\s+Vapor\b", "run swift run App routes"),
    ("Play routes", r"(?:^|/)conf/routes$", "", "read conf/routes"), ("Routes in a C++ server", r"\.(?:cc|cpp|cxx|h|hpp)$", r"\bCROW_ROUTE\(|\bhttplib::(?:SSL)?Server\b|\bdrogon::app\(", "read each route"),
    ("Routes in {}", _MANIFEST, r"[\"'](@strapi/strapi|payload|@keystone-6/core|@feathersjs/feathers|@loopback/rest|sails|@adonisjs/core|@redwoodjs/api|blitz|@midwayjs/core|@foal/core|@tsed/(?:common|platform-http)|@medusajs/medusa|@solidjs/start|@(?:nestjsx|dataui)/crud|@ts-rest/nest|inversify-express-utils|encore\.dev|moleculer-web|egg|cakephp/cakephp|codeigniter4/framework|yiisoft/yii2|laminas/laminas-mvc|drupal/core)[\"']\s*:"
     r"|\bgem\s+[\"'](hanami|roda|padrino|cuba)[\"']|\b(gobuffalo/buffalo|beego/beego|revel/revel|zeromicro/go-zero|gogf/gf|danielgtaylor/huma|connectrpc\.com/connect|kataras/iris)\b"
     r"|^(warp|poem|salvo|tide|gotham|ntex|loco-rs)\s*=|(?:^|[\"'])(?i:(cherrypy|web2py|masonite|robyn|litestar|falcon|pyramid))(?=[\"'\[<>=~!;\s]|$)|\b(compojure|metosin/reitit|pedestal)\b|^[ \t]+(shelf_router|dart_frog|serverpod)\s*:", "read its route files or run its own listing")))
# Settings that add addresses, change them or say where the files are whose place is one: the files, and what stands in them.
SETS = tuple((re.compile(files), re.compile(content, re.MULTILINE)) for files, content in (
    (r"(?:^|/)next\.config\.[cm]?[jt]s$", r"\b(?:rewrites|redirects|i18n)\b"), (r"(?:^|/)astro\.config\.[cm]?[jt]s$", r"\b(?:redirects|i18n|srcDir)\s*:"),
    (r"(?:^|/)(?:nuxt|nitro)\.config\.[cm]?[jt]s$", r"\b(?:\w*[hH]andlers|serverDir|scanDirs|apiDir|routesDir|i18n|proxy|redirect)\s*:|\bignore\s*:[^\]]*\bpages/"), (r"(?:^|/)svelte\.config\.[cm]?[jt]s$", r"\broutes\s*:"),
    (r"(?:^|/)(?:react-router|remix|vite)\.config\.[cm]?[jt]s$", r"\bappDirectory\b|\bdefineRoutes\b"), (r"(?:^|/)app/routes\.[jt]s$", r"\brootDirectory\b"), (_SCRIPT, r"injectRoute\("),
    (r"(?:^|/)(?:vercel|firebase)\.json$", r"\"(?:rewrites|redirects|routes)\""), (r"(?:^|/)netlify\.toml$", r"^[ \t]*\[\[(?:redirects|edge_functions)\]\]|^[ \t]*(?:functions|directory)\s*="),
    (r"(?:^|/)serverless\.ya?ml$", r"\bhttp(?:Api)?\s*:"), (r"(?:^|/)template\.ya?ml$", r"\bAWS::Serverless::")))
STARS = re.compile(r"\bexport\s*\*\s*from\b")
LISTENS = re.compile(r"\.listen\(\s*(?:\d|\{|\w*(?:port|PORT)\b|process\.env|Number\()|\bListenAndServe(?:TLS)?\(|\buvicorn\.run\(|\bserve_forever\(|\bapp\.run\(|\bmake_server\(")
ROUTE_FILE = re.compile(r"(?:^|/)routes?/(?!\+)[^/]+\.[cm]?[jt]s$|(?:^|/)routes?/[^/]+\.(?:py|go)$|\.(?:routes?|router)\.[cm]?[jt]s$")
# `router[method](path, handler)`, `router.route("/orders")[method](list)`, `const orders = router.route("/orders");`
ANY_ROUTE = re.compile(r"\b(?:app|router|server|fastify)\s*\[\s*[\w.]+(?:\(\))?\s*\]\s*\(|\.\s*+openapiRoutes\s*+\("
                       r"|(?P<kept>=\s*+[\w$]++\s*+)?\.\s*+route\(\s*+([\"'`])/[^\"'`\n]*+\2\s*+\)(?(kept)(?!\s*+\.)|\s*+\[)")


def _holds(sources: Sources, name: str, pattern: re.Pattern[str]) -> re.Match[str] | None:
    """Where a file says this, and not in a comment if the file is of a kind whose routes are read."""
    text = sources.code.get(name)
    found = pattern.search(sources.text(name) if text is None else text)
    return pattern.search(sources.read(name).text) if found and text and PurePosixPath(name).suffix.lower() in READERS else found


def _hands_on(sources: Sources, name: str) -> bool:
    """Whether a file whose place is an address only says `export * from "./orders"`."""
    return (bool(STARS.search(sources.code[name])) and is_addressed(name, sources.settings, sources.others)
            and any(is_hosted(sources, name) if place is HOSTED else not place.needs.pattern for place, _, _ in placed(name, sources.settings)))


def unread(sources: Sources, found: list[Door], aside: Callable[[str], object] = lambda name: None) -> list[str]:
    """What this list leaves out, and how to list it. Files that stand `aside` say nothing about the program."""
    gaps: dict[str, str] = {}
    for name in [name for name in sources.names if not aside(name)]:
        for what, files, content, how in UNREAD if name not in sources.tests else ():
            if what not in gaps and files.search(name) and (shown := _holds(sources, name, content)):
                kind = next(filter(None, shown.groups()), "") if shown.re.groups else ""
                gaps[what.format(kind)] = f"{what.format(kind)} are not in this list: {how}."
    rows = list(gaps.values())
    files = {door.file for door in found}
    listens = [name for name in sources.code if _holds(sources, name, LISTENS)] if not found and not gaps else []
    calls = unread_calls(sources, found)
    if any(row.startswith("Flask-AppBuilder") for row in rows):  # Its views name every route in this way, and one row says so.
        calls = {name: left for name, some in calls.items() if (left := [call for call in some if call != "expose"])}
    if silent := [f"{name} (see {', '.join(calls[name][:3])})" if name in calls else name for name in sources.code if not aside(name)
                  and (name in calls or name not in files and ROUTE_FILE.search(name) and _holds(sources, name, ROUTE_CALL)
                       or PurePosixPath(name).suffix.lower() in JS and (_holds(sources, name, ANY_ROUTE) or name not in files and _hands_on(sources, name)))]:
        rows.append(f"Not every route could be read in {_wording.some(silent)}: list them by hand.")
    if told := [name for name in sources.names if not aside(name) and name not in sources.tests and any(files.search(name) and _holds(sources, name, content) for files, content in SETS)]:
        rows.append(f"Addresses added or changed in {_wording.some(told)} are not in this list: read the rewrites, redirects, handlers and folders there.")
    if sources.large:
        rows.append(f"Files larger than 1 MiB: {_wording.some(sources.large)}.")
    code = [name for name in sources.code if PurePosixPath(name).suffix.lower() in _integrity.CODE_SUFFIXES]
    if code and not found:
        rows.append(f"No route was found in {_wording.plural(len(code), 'code file')}" + (f", though {_wording.some(listens)} listens for requests: list them by hand." if listens else "."))
    return rows
