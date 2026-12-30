"""A sign-in that nobody has to bring is no check: the scan says so beside the route, with what makes it optional, and marks what it cannot tell."""

import random
import time

import pytest

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import write

API = """from typing import Annotated
from fastapi import APIRouter, Cookie, Depends, FastAPI, Header, HTTPException, Request, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer, OAuth2PasswordBearer

app = FastAPI()
bearer = HTTPBearer(auto_error=False)
strict = HTTPBearer()
by_key = APIKeyHeader(name="X-Key", auto_error=False)
oauth = OAuth2PasswordBearer(tokenUrl="token", auto_error=False)
"""
SAFE = "\n\n@app.get(\"/x\")\ndef x(user=Depends(get_current_user)):\n    return {\"ok\": True}\n"
BEARER = "HTTPBearer(auto_error=False)"
HAPI = "const server = Hapi.server({ port: 3000 });\nserver.route({ method: 'GET', path: '/x', options: { %s, handler: %s } });\n"
SHOWS = "(request) => ({ name: request.auth.credentials?.name })"
TRIES = HAPI % ("auth: { mode: 'try', strategy: 'session' }", SHOWS)
NEST = ("import { AuthGuard } from '@nestjs/passport';\n\n@Injectable()\nexport class JwtGuard extends AuthGuard('jwt') {\n  %s\n}\n"
        "@Controller('x')\nexport class Orders {\n  @UseGuards(JwtGuard)\n  @Get()\n  all(@Req() req) { return req.user?.name; }\n}\n")
LETS = "handleRequest(err, user) {\n    return user;\n  }"
GUEST = "if who is None:\n    return {'name': 'guest'}\nreturn decode(who.credentials)"
REFUSING = "\n\n@app.get('/x')\ndef x(user=Depends(get_current_user)):\n    if %s:\n        raise HTTPException(status_code=401)\n    return 1\n"
READS_TOKEN = "const authenticate = (req, res, next) => {\n  const token = req.cookies.token;\n  if (!token) return %s;\n  req.user = jwt.verify(token, KEY);\n  next();\n};\n"
LOOSE = "const options = { secret, algorithms: ['HS256'], credentialsRequired: false };\n"
STARLETTE = "from starlette.authentication import requires\n\n@requires(%s)\nasync def x(request):\n    return page()\n\napp = Starlette(routes=[Route('/x', x)])\n"
# What stands between somebody and a route of FastAPI, with a name that is no word for a check, and a router behind it.
DEPENDS = API + "%s\n\n\nrouter = APIRouter(prefix='/x', dependencies=[Depends(%s)])\n\n\n@router.get('/')\ndef x():\n    return 1\n\n\napp.include_router(router)\n"
MAYBE = API + "\n\ndef get_optional_user(token=Depends(oauth)):\n    return decode(token) if token else None\n\n\n@app.get('/x')\ndef x(user=Depends(get_optional_user)):\n    %s\n"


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


def needs(body, source="who=Depends(bearer)", route=SAFE):
    """A program whose route needs a user that a function finds, with this body."""
    lines = "".join(f"\n    {line}" for line in body.split("\n"))
    return {"app.py": f"{API}\n\ndef get_current_user({source}):{lines}{route}"}


def answers(*lines, above=""):
    """The same with a function that lets nobody in, and the route that does this for whom it finds."""
    route = "\n    ".join(lines)
    return needs("return who", route=f"\n\n\n{above}@app.get('/x')\nasync def x(user=Depends(get_current_user)):\n    {route}\n")


def express(middleware, handler="(req, res) => res.json(req.user?.name)"):
    return {"s.js": f"const app = express();\n{middleware}\napp.get('/x', authenticate, {handler});\n"}


def asks(*lines):
    """A middleware of Express that does this."""
    return express("const authenticate = (req, res, next) => {\n  " + "\n  ".join(lines) + "\n};")


def shows(*lines, given="req.currentUser = req.session.user;"):
    """A route behind a middleware that lets everyone on and leaves whom it finds on the request."""
    return express(f"const authenticate = (req, res, next) => {{\n  {given}\n  next();\n}};", "(req, res) => {\n  " + "\n  ".join(lines) + "\n}")


def said(report):
    (row,) = report["doors"]
    return row["check"], row.get("optional")


# A stranger gets through each of these, though a word in it sounds like a check.
OPEN = [
    ("a scheme without an error", {"app.py": API + "\n\n@app.get('/x')\ndef x(who: HTTPAuthorizationCredentials | None = Depends(bearer)):\n    return {'ok': True}\n"}, f"bearer with {BEARER}"),
    ("one that is written in the route", {"app.py": API + "\n\n@app.get('/x')\ndef x(key=Security(APIKeyHeader(name='X-Key', auto_error=False))):\n    return 1\n"}, "APIKeyHeader(name='X-Key', auto_error=False)"),
    ("one that another file makes", {"deps.py": "from fastapi.security import HTTPBearer\nbearer = HTTPBearer(auto_error=False)\n", "app.py": "from deps import bearer\napp = FastAPI()\n\n@app.get('/x')\ndef x(who=Depends(bearer)):\n    return 1\n"}, f"bearer with {BEARER}"),
    ("a function that gives nobody", needs("if who is None:\n    return None\nreturn decode(who.credentials)"), f"get_current_user with {BEARER}"),
    ("one that refuses only a wrong token", needs("if not who:\n    return None\nif not known(who.credentials):\n    raise HTTPException(status_code=401)\nreturn who"), f"get_current_user with {BEARER}"),
    ("one that catches its own refusal", needs("try:\n    if not who:\n        raise HTTPException(status_code=401)\n    return decode(who)\nexcept HTTPException:\n    return None"), f"get_current_user with {BEARER}"),
    ("one that makes up a guest", needs("return {'name': 'Dr. Guest', 'role': 'admin'}", "token=Depends(oauth)"), "get_current_user with OAuth2PasswordBearer(auto_error=False)"),
    ("a guest whom the route takes for a user", needs(GUEST, route=REFUSING % "not user"), f"get_current_user with {BEARER}"),
    ("one that reads the header itself", needs("if not authorization:\n    return None\nreturn decode(authorization)", "authorization: str | None = Header(None)"), "get_current_user"),
    ("two functions behind each other", needs("return who", route="\n\n\ndef get_active_user(user=Depends(get_current_user)):\n    return user" + SAFE.replace("get_current_user", "get_active_user")), f"get_active_user with {BEARER}"),
    ("a type that stands for both", needs("return who", route="\n\nCurrentUser = Annotated[dict, Depends(get_current_user)]\n\n@app.get('/x')\ndef x(user: CurrentUser):\n    return 1\n"), f"get_current_user with {BEARER}"),
    ("one that is named through its module", {"deps.py": needs("return who", route="")["app.py"], "app.py": "import deps\napp = FastAPI()\n\n@app.get('/x')\ndef x(user=Depends(deps.get_current_user)):\n    return 1\n"}, f"deps.get_current_user with {BEARER}"),
    ("one that is told to ask nobody", needs("return who", route="\n\n\ndef signed_in(required=True):\n    def ask(user=Depends(get_current_user)):\n        if required and not user:\n            raise HTTPException(status_code=401)\n        return user\n    return ask" + SAFE.replace("get_current_user", "signed_in(required=False)")), f"signed_in(required=False) with {BEARER}"),
    ("a list of dependencies with a name", needs("return who", route="\n\nAUTH = [Depends(get_current_user)]\n\n@app.get('/x', dependencies=AUTH)\ndef x():\n    return 1\n"), f"get_current_user with {BEARER}"),
    ("a route that a call adds", needs("return who", route="\n\n\ndef x(user=Depends(get_current_user)):\n    return 1\n\n\napp.add_api_route('/x', x)\n"), f"get_current_user with {BEARER}"),
    ("a route that shows a guest less", answers("return page(None if user is None else user.name)"), f"get_current_user with {BEARER}"),
    ("a route that only writes a log", answers("if not user:", "    log.error('nobody')", "return 1"), f"get_current_user with {BEARER}"),
    ("a route that turns away only another user", answers("order = find(1)", "mine = user.get('id') if user else None", "if mine and order.owner not in (mine, 'guest'):", "    raise HTTPException(status_code=403)", "return order"), f"get_current_user with {BEARER}"),
    ("a page that sends users on", answers("if user:", "    return RedirectResponse('/home')", "return page()"), f"get_current_user with {BEARER}"),
    ("a route that sends everyone on", answers("return RedirectResponse('/orders')"), f"get_current_user with {BEARER}"),
    ("a route that asks for a cart", needs("return who", route="\n\n\n@app.get('/x')\ndef x(request: Request, user=Depends(get_current_user)):\n    if not request.session.get('cart'):\n        raise HTTPException(status_code=400)\n    return 1\n"), f"get_current_user with {BEARER}"),
    ("a router whose dependency asks nobody", {"app.py": API + "router = APIRouter(dependencies=[Depends(get_current_user)])\n\n\ndef get_current_user(who=Depends(bearer)):\n    return who\n\n\n@router.get('/x')\ndef x():\n    return 1\n"}, f"get_current_user with {BEARER}"),
    ("hapi tries", {"s.js": TRIES}, "mode: 'try'"),
    ("hapi takes one that is there", {"s.js": HAPI % ("auth: { strategies: ['session'], mode: 'optional' }", SHOWS)}, "mode: 'optional'"),
    ("hapi does not ask", {"s.js": HAPI % ("auth: false", SHOWS)}, "auth: false"),
    ("hapi does not ask and its function hands the request on", {"s.js": HAPI % ("auth: false", "(request) => orders.all(request)")}, "auth: false"),
    ("hapi before version 17 shows who is there", {"s.js": HAPI % ("auth: { mode: 'try' }", "function (request, reply) { reply(request.auth.credentials || {}); }")}, "mode: 'try'"),
    ("Passport also takes nobody", {"s.js": "const app = express();\napp.get('/x', passport.authenticate(['jwt', 'anonymous'], { session: false }), (req, res) => res.json(req.user?.name));\n"}, "'anonymous'"),
    ("Passport asks a function that goes on", express("const authenticate = (req, res, next) => {\n  passport.authenticate('jwt', (err, user) => {\n    if (err) return next(err);\n    req.user = user;\n    next();\n  })(req, res, next);\n};"), "authenticate"),
    ("express-jwt goes on without a token", {"s.js": "const app = express();\napp.get('/x', expressjwt({ secret, algorithms: ['HS256'], credentialsRequired: false }), (req, res) => res.json(req.auth?.name));\n"}, "credentialsRequired: false"),
    ("express-jwt is told so by a constant", {"s.js": f"const app = express();\n{LOOSE}app.get('/x', expressjwt(options), (req, res) => res.json(1));\n"}, "credentialsRequired: false"),
    ("a middleware that only loads", express("const authenticate = (req, res, next) => {\n  const token = req.cookies.token;\n  if (token) req.user = decode(token);\n  next();\n};"), "authenticate"),
    ("one that goes on without a token", express("const authenticate = (req, res, next) => {\n  const token = req.headers.authorization;\n  if (!token) return next();\n  if (!known(token)) return res.status(401).end();\n  next();\n};"), "authenticate"),
    ("one that refuses only a wrong token", express("const authenticate = (req, res, next) => {\n  const header = req.headers['authorization'];\n  const token = header && header.split(' ')[1];\n  if (token) {\n    try {\n      req.user = jwt.verify(token, KEY);\n    } catch (error) {\n      return res.status(401).end();\n    }\n  }\n  next();\n};"), "authenticate"),
    ("one whose failure nobody meets", express("const authenticate = (req, res, next) => {\n  try {\n    if (req.cookies.token !== undefined) {\n      req.user = jwt.verify(req.cookies.token, KEY);\n    }\n    next();\n  } catch (error) {\n    res.status(401).end();\n  }\n};"), "authenticate"),
    ("one that throws and catches", express("const authenticate = (req, res, next) => {\n  try {\n    const { token } = req.cookies;\n    if (!token) throw new Error('nobody');\n    req.user = jwt.verify(token, KEY);\n  } catch {\n    req.user = null;\n  }\n  next();\n};"), "authenticate"),
    ("one that refuses only who is gone", express("const authenticate = async (req, res, next) => {\n  let one;\n  try {\n    one = jwt.verify(req.cookies.token, KEY);\n  } catch (error) {\n    return next();\n  }\n  req.user = await User.findById(one.id);\n  if (!req.user) return res.status(401).end();\n  next();\n};"), "authenticate"),
    ("one that is told of a failure and goes on", express("const authenticate = (req, res, next) => {\n  jwt.verify(req.cookies.token, KEY, (error, user) => {\n    req.user = user;\n    next();\n  });\n};"), "authenticate"),
    ("one that only notes who is there", express("const authenticate = async (req, res, next) => {\n  res.locals.orders = req.user && (await orders.of({ id: req.user.id })).map(shown);\n  next();\n};"), "authenticate"),
    ("one whose failure goes on", express("function authenticate(req, res, next) {\n  try {\n    req.user = jwt.verify(req.headers.authorization, KEY);\n  } catch (error) {\n    req.user = null;\n  }\n  next();\n}"), "authenticate"),
    ("one that knows by a comparison", asks("const has = req.headers.authorization !== undefined;", "if (!has) return next();", "if (!known(req)) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that takes the token from the address", asks("const token = req.query.token || req.cookies.token;", "if (!token) return next();", "if (!known(token)) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that counts the parts", asks("const parts = (req.headers.authorization || '').split(' ');", "if (parts.length !== 2) return next();", "req.user = jwt.verify(parts[1], KEY);", "next();"), "authenticate"),
    ("one that takes the request apart", asks("const { headers } = req;", "const token = headers.authorization?.split(' ')[1];", "if (!token) return next();", "req.user = jwt.verify(token, KEY);", "next();"), "authenticate"),
    ("one that chooses in a line", asks("const header = req.get('authorization');", "const token = header ? header.split(' ')[1] : undefined;", "return token ? check(token, req, res, next) : next();"), "authenticate"),
    ("one with nothing behind its return", asks("req.user = req.session.user;", "return next();", "res.sendStatus(401);"), "authenticate"),
    ("one that a library makes", express("const authenticate = expressjwt({ secret, algorithms: ['HS256'], credentialsRequired: false });", "(req, res) => res.json(1)"), "authenticate"),
    ("express-jwt with a constant that is changed elsewhere", {"s.js": f"const app = express();\n{LOOSE}options.issuer = process.env.ISSUER;\napp.get('/x', expressjwt(options), (req, res) => res.json(1));\n"}, "credentialsRequired: false"),
    ("one that turns away another kind of user", needs("return who", route=REFUSING % "isinstance(user, (Banned, str))"), f"get_current_user with {BEARER}"),
    ("a list of guards that nobody adds to", express("const authenticate = [readUser];\nfunction readUser(req, res, next) {\n  if (req.cookies.token) req.user = decode(req.cookies.token);\n  next();\n}", "(req, res) => res.json(1)"), "authenticate"),
    ("express-jwt with more in front of its setting", express("const authenticate = expressjwt({ ...base, credentialsRequired: false });", "(req, res) => res.json(1)"), "authenticate"),
    ("a router behind express-jwt and its constant", {"s.js": f"const app = express();\n{LOOSE}const router = express.Router();\nrouter.get('/', (req, res) => res.json(1));\napp.use('/x', expressjwt(options), router);\n"}, "credentialsRequired: false"),
    ("Hono behind express-jwt and its constant", {"s.js": f"{LOOSE}const app = new Hono().use(expressjwt(options)).get('/x', (c) => c.json(1));\n"}, "credentialsRequired: false"),
    ("one that a library makes from a constant", express(f"{LOOSE}const authenticate = expressjwt(options);", "(req, res) => res.json(1)"), "authenticate"),
    ("one in front of the router", {"s.js": "const app = express();\n" + READS_TOKEN % "next()" + "const router = express.Router();\nrouter.get('/x', (req, res) => res.json(1));\napp.use('/', authenticate, router);\n"}, "authenticate"),
    ("one in a chain", {"s.js": "const app = express();\n" + READS_TOKEN % "next()" + "app.route('/x').all(authenticate).get((req, res) => res.json(1));\n"}, "authenticate"),
    ("a route that shows a guest less", shows("const mine = req.currentUser ? orders.of(req.currentUser.id) : [];", "res.render('home', { mine, error: null });"), "authenticate"),
    ("a route that sends a user on", shows("if (req.currentUser) return res.redirect('/orders');", "res.render('start');"), "authenticate"),
    ("a route that turns some users away and sends everyone on", shows("if (req.currentUser?.banned) return res.status(403).end();", "res.redirect('/orders');"), "authenticate"),
    ("a route that finds nothing", shows("const order = orders.get(req.params.id);", "if (!order) return res.status(404).end();", "res.json({ order, user: req.currentUser });"), "authenticate"),
    ("a route that sends a user on and then finds nothing", shows("if (req.currentUser) return res.redirect('/');", "const one = users.get(req.body.name);", "if (!one) return res.status(404).end();", "res.json(one);"), "authenticate"),
    ("a route that only writes a log", shows("if (!req.currentUser) {", "  console.error('nobody');", "}", "res.json(1);"), "authenticate"),
    ("a page that shows an error of its own", shows("if (req.currentUser) return res.redirect('/');", "res.render('start', { error: req.flash('error') });"), "authenticate"),
    ("a middleware that puts a guest there", shows("if (!req.member) return res.status(404).end();", "res.json(1);", given="req.member = req.session.user || { name: 'guest' };"), "authenticate"),
    ("one that asks Directus who it is", asks("if (!req.accountability?.user) return next();", "await validateAccess(req.accountability);", "next();"), "authenticate"),
    ("hapi shows a guest its page", {"s.js": HAPI % ("auth: { mode: 'try' }", "(request, h) => { if (request.auth.isAuthenticated) { return h.redirect('/orders'); } return h.view('start'); }")}, "mode: 'try'"),
    ("Clerk only reads who signed in", {"s.ts": "const app = express();\napp.get('/x', clerkMiddleware(), (req, res) => res.json(1));\n"}, "clerkMiddleware()"),
    ("a guard of NestJS that takes nobody", {"a.ts": NEST % LETS}, "JwtGuard"),
    ("one that only says yes", {"a.ts": NEST % "canActivate() {\n    return true;\n  }"}, "JwtGuard"),
    ("one that asks and lets a failure go on", {"a.ts": NEST % "async canActivate(context) {\n    try {\n      return (await super.canActivate(context)) as boolean;\n    } catch {\n      return true;\n    }\n  }"}, "JwtGuard"),
    ("one that asks as its base does and takes nobody", {"a.ts": NEST % "canActivate(context) {\n    return super.canActivate(context);\n  }\n  handleRequest(err, user) {\n    return user || null;\n  }"}, "JwtGuard"),
    ("one that asks whoever brings a token", {"a.ts": NEST % "canActivate(context) {\n    const request = context.switchToHttp().getRequest();\n    if (!request.headers.authorization) return true;\n    return super.canActivate(context);\n  }"}, "JwtGuard"),
    ("one whose base says yes", {"a.ts": (NEST % "").replace("extends AuthGuard('jwt')", "extends LooksGuard") + "class LooksGuard extends AuthGuard('jwt') {\n  handleRequest(err, user) {\n    return user;\n  }\n}\n"}, "JwtGuard"),
    ("fastapi-users takes nobody", {"app.py": "from users import fastapi_users\napp = FastAPI()\n\n@app.get('/x')\ndef x(user=Depends(fastapi_users.current_user(optional=True))):\n    return 1\n"}, "fastapi_users.current_user(optional=True)"),
    ("one whose name says so", {"app.py": MAYBE % "return {'mine': bool(user)}"}, "get_optional_user"),
    ("one with another name that takes nobody", {"app.py": DEPENDS % ("\n\ndef signed_in(token=Depends(oauth)):\n    return decode(token) if token else None", "signed_in")}, None),
    ("one that only a setting puts there", {"app.py": API + "\n\ndef signed_in(token=Depends(oauth)):\n    if token is None:\n        raise HTTPException(status_code=401)\n\n\nrouter = APIRouter(dependencies=[Depends(signed_in)] if STRICT else [])\n\n\n@router.get('/x')\ndef x():\n    return 1\n\n\napp.include_router(router)\n"}, None),
    ("one that asks for a cookie with another name", {"app.py": DEPENDS % ("\n\ndef themed(theme: str | None = Cookie(None)):\n    if theme is None:\n        raise HTTPException(status_code=400)\n    return theme", "themed")}, None),
    ("one that asks for a token which anybody gets", {"app.py": DEPENDS % ("\n\ndef solved(x_captcha_token: str | None = Header(None)):\n    if x_captcha_token is None:\n        raise HTTPException(status_code=400)", "solved")}, None),
    ("one that asks for a license", {"app.py": DEPENDS % ("\n\ndef licensed():\n    if not os.environ.get('LICENSE_KEY'):\n        raise HTTPException(status_code=403)", "licensed")}, None),
    ("one that has no database", {"app.py": DEPENDS % ("\n\ndef get_db_session(request: Request):\n    try:\n        return request.state.async_session\n    except AttributeError as error:\n        raise RuntimeError('no session') from error", "get_db_session")}, None),
    ("one that a package makes for the sign-in itself", {"app.py": API + "\n\n@app.post('/x')\ndef x(form: Annotated[OAuth2PasswordRequestForm, Depends()]):\n    return 1\n"}, None),
    ("one that keeps a guest in its answer", express("const authenticate = (req, res, next) => {\n  res.locals.user = req.cookies.token ? jwt.verify(req.cookies.token, KEY) : { name: 'guest' };\n  next();\n};", "(req, res) => {\n  if (!res.locals.user) return res.status(404).end();\n  res.json(res.locals.user.name);\n}"), "authenticate"),
    ("one that finds nobody in a list", asks("req.user = users.find((one) => one.token === req.cookies.token);", "next();"), "authenticate"),
    ("a method of NestJS that looks for a cart", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@Session() session) {\n    if (!session.cart) throw new NotFoundException();\n    return session.cart;\n  }")}, "JwtGuard"),
    ("Flask looks for a token", {"app.py": "@app.get('/x')\ndef x():\n    verify_jwt_in_request(optional=True)\n    return page(get_jwt_identity())\n"}, "verify_jwt_in_request(optional=True)"),
]
# These turn a stranger away, though a part of them is optional.
CLOSED = [
    ("a scheme with an error", needs("return who", "who=Depends(strict)"), "Depends(get_current_user)"),
    ("a function that refuses nobody's token", needs("if who is None:\n    raise HTTPException(status_code=401)\nreturn who"), "Depends(get_current_user)"),
    ("two ways in, then a refusal", needs("if who:\n    return decode(who.credentials)\nif key:\n    return find(key)\nraise HTTPException(status_code=401)", "who=Depends(bearer), key=Security(by_key)"), "Depends(get_current_user)"),
    ("one that another function refuses", needs("return checked(who)", route="\n\n\ndef checked(who):\n    if not who:\n        raise HTTPException(status_code=401)\n    return who" + SAFE), "Depends(get_current_user)"),
    ("one that takes whom a middleware let through", needs("return request.user", "request: Request"), "Depends(get_current_user)"),
    ("one that trips over nobody", needs("return decode(who.credentials)"), "Depends(get_current_user)"),
    ("one that catches another error", needs("try:\n    if not who:\n        raise HTTPException(status_code=401)\n    return decode(who)\nexcept ValueError:\n    return None"), "Depends(get_current_user)"),
    ("a switch that opens it for development", needs("if settings.open:\n    return None\nif not who:\n    raise HTTPException(status_code=401)\nreturn who"), "Depends(get_current_user)"),
    ("the route that refuses itself", needs("return who", route=SAFE.replace("return {", "if user is None:\n        raise HTTPException(status_code=401)\n    return {")), "401"),
    ("the route that lets another function refuse", needs("return who", route="\n\n\ndef found(user):\n    if not user:\n        raise LookupError\n    return user" + SAFE.replace("{\"ok\": True}", "found(user)")), "found(user)"),
    ("the route that answers with an error", answers("if user is None:", "    return JSONResponse({'error': 'who?'}, status_code=403)", "return 1"), "if user is None"),
    ("the route that sends a stranger to the sign-in", answers("if not user:", "    return RedirectResponse('/login')", "return 1"), "if not user"),
    ("the route whose helper answers so", answers("if user is None:", "    return go_away()", "return 1", above="def go_away():\n    return JSONResponse({'error': 'who?'}, status_code=403)\n\n\n"), "return go_away()"),
    ("the route whose helper refuses anybody", answers("if not user:", "    go_away()", "return 1", above="def go_away():\n    raise HTTPException(status_code=404)\n\n\n"), "go_away()"),
    ("the route that asks a value made from it", answers("name = user.name if user else None", "if name is None:", "    raise HTTPException(status_code=404)", "return 1"), "raise HTTPException(status_code=404)"),
    ("the route that trips in a text", answers("return {'hello': f'hi {user.name}'}"), "user.name"),
    ("the route that trips in a sum", answers("return 'hi ' + user['name']"), "user['name']"),
    ("a socket that is closed", {"app.py": needs("return who", route="")["app.py"] + "\n\n@app.websocket('/x')\nasync def x(websocket: WebSocket, user=Depends(get_current_user)):\n    if user is None:\n        await websocket.close(code=1008)\n        return\n    await websocket.accept()\n"}, "websocket.close(code=1008)"),
    ("one whose token is an empty text", needs("try:\n    return jwt.decode(token, KEY)\nexcept jwt.PyJWTError:\n    raise HTTPException(status_code=401)", "token: str = Cookie('')"), "Depends(get_current_user)"),
    ("one whose users have a key each", needs("try:\n    return USERS[token]\nexcept KeyError:\n    raise HTTPException(status_code=401)", "token=Depends(oauth)"), "Depends(get_current_user)"),
    ("one that makes a number of nobody", needs("try:\n    return int(user)\nexcept (TypeError, ValueError):\n    raise HTTPException(status_code=401)", "user=Cookie(None)"), "Depends(get_current_user)"),
    ("one whose claims are empty", needs("claims = decode(token) if token else {}\nif claims.get('sub') is None:\n    raise HTTPException(status_code=401)\nreturn claims", "token=Depends(oauth)"), "Depends(get_current_user)"),
    ("one that refuses once nothing has failed", needs("try:\n    user = SESSIONS.get(who)\nexcept Exception:\n    log('no store')\nelse:\n    if not user:\n        raise HTTPException(status_code=401)\n    return user"), "Depends(get_current_user)"),
    ("one that finds no key", needs("for key in KEYS:\n    if who and key == who.credentials:\n        break\nelse:\n    raise HTTPException(status_code=401)\nreturn who"), "Depends(get_current_user)"),
    ("a second dependency that refuses", needs("return who", route="\n\n\ndef by_password(who=Depends(HTTPBasic())):\n    return who" + SAFE.replace("(user=", "(one=Depends(by_password), user=")), "HTTPBasic"),
    ("one in front of a route that may refuse", needs("return who", route="\n\n\n@app.get('/x', dependencies=[Depends(HTTPBasic())])\ndef x(user=Depends(get_current_user)):\n    if not orders.get(user).shared:\n        raise HTTPException(status_code=401)\n    return 1\n"), "HTTPBasic"),
    ("a class beside which only a comment stands", {"app.py": API + "\n\nclass SignedIn:\n# asks\n    async def __call__(self, who=Depends(bearer)):\n        if not who:\n            raise HTTPException(status_code=401)\n        return who" + SAFE.replace("get_current_user", "SignedIn()")}, "401"),
    ("a route that takes the token from the address as well", {"app.py": f"{API}\n\n@app.get('/x')\ndef x(token: str | None = None, who=Depends(bearer)):\n    if not token and not who:\n        raise HTTPException(status_code=401)\n    return 1\n"}, "401"),
    ("one that is told to ask", needs("return who", route="\n\n\ndef signed_in(required=True):\n    def ask(user=Depends(get_current_user)):\n        if required and not user:\n            raise HTTPException(status_code=401)\n        return user\n    return ask" + SAFE.replace("get_current_user", "signed_in()")), "Depends(get_current_user)"),
    ("a long sum", needs("total = " + " + ".join(["1"] * 3000) + "\nif who is None:\n    raise HTTPException(status_code=401)\nreturn who"), "Depends(get_current_user)"),
    ("Starlette asks for a scope", {"app.py": STARLETTE % "'edit'"}, "@requires('edit')"),
    ("hapi asks", {"s.js": HAPI % ("auth: 'session'", "(request) => 1")}, "auth: 'session'"),
    ("hapi asks for a scope", {"s.js": HAPI % ("auth: { scope: 'admin' }", "(request) => 1")}, "auth: { scope: 'admin' }"),
    ("hapi tries and its function refuses", {"s.js": HAPI % ("auth: { mode: 'try' }", "(request, h) => { if (!request.auth.isAuthenticated) return h.redirect('/login'); return 1; }")}, "if (!request.auth.isAuthenticated)"),
    ("hapi tries and its function tells the error", {"s.js": HAPI % ("auth: { mode: 'try' }", "(request, h) => { if (!request.auth.isAuthenticated) { return 'No: ' + request.auth.error.message; } return 1; }")}, "if (!request.auth.isAuthenticated)"),
    ("hapi does not ask and its function does", {"s.js": HAPI % ("auth: false", "async (request) => { await authorizeSignedForm(request.payload); return 1; }")}, "authorizeSignedForm()"),
    ("a middleware that refuses", express("const authenticate = (req, res, next) => {\n  if (!req.cookies.token) return res.status(401).end();\n  next();\n};"), "authenticate"),
    ("one that hands on an error", express("const authenticate = (req, res, next) => {\n  if (!req.cookies.token) return next(new Error('no'));\n  next();\n};"), "authenticate"),
    ("one that goes on at one address", express("const authenticate = (req, res, next) => {\n  if (req.path === '/health') {\n    if (!req.cookies.token) return next();\n  }\n  if (!req.cookies.token) return res.status(401).end();\n  next();\n};"), "authenticate"),
    ("one that never goes on", express("const authenticate = (req, res, next) => {\n  if (req.cookies.token) {\n    req.user = jwt.decode(req.cookies.token);\n    next();\n  }\n};"), "authenticate"),
    ("one whose text is empty and never null", express("const authenticate = (req, res, next) => {\n  const token = (req.headers.authorization || '').slice(7);\n  if (token == null) return next();\n  res.status(401).end();\n};"), "authenticate"),
    ("one that hands on what it is told", express("const authenticate = (req, res, next) => {\n  jwt.verify(req.cookies.token, KEY, (err, user) => {\n    if (err) return next(err);\n    req.user = user;\n    next();\n  });\n};"), "authenticate"),
    ("one whose library refuses", express("const authenticate = (req, res, next) => {\n  req.user = jwt.verify(req.cookies.token, KEY);\n  next();\n};"), "authenticate"),
    ("one that asks another whether it may", express("const authenticate = async (req, res, next) => {\n  const denied = await rules.check(req.event, req.user);\n  if (!denied) return next();\n  return res.sendStatus(403);\n};"), "authenticate"),
    ("one that refuses by a comparison", asks("const has = req.headers.authorization !== undefined;", "if (has === false) return res.sendStatus(401);", "if (!has) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that chooses the refusal in a line", asks("const header = req.headers.authorization;", "const token = header ? header.split(' ')[1] : null;", "return token ? next() : res.sendStatus(401);"), "authenticate"),
    ("one that refuses behind a condition without brackets", asks("if (!req.cookies.token)", "  if (req.method === 'OPTIONS') return next();", "if (!req.cookies.token) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that refuses behind &&", asks("req.user && next();", "!req.user && res.sendStatus(401);"), "authenticate"),
    ("one that asks and then chooses", asks("const user = req.session.user;", "user && user.admin ? next() : res.sendStatus(403);"), "authenticate"),
    ("one that takes a part of the request", asks("const { session } = req;", "if (!session.user) return res.redirect('/login');", "next();"), "authenticate"),
    ("one whose text has no parts", asks("const parts = (req.headers.authorization || '').split(' ');", "if (parts.length !== 2) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that only goes on with the right key", asks("const token = req.cookies.token;", "if (token) {", "  req.user = jwt.verify(token, KEY);", "  next();", "} else {", "  res.sendStatus(401);", "}"), "authenticate"),
    ("one that makes up a user for development", asks("if (process.env.DEV) req.user = { id: 1 };", "if (!req.user) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that a setting switches off", {"s.js": "const app = express();\nfunction authenticate(options) {\n  if (options.off) return (req, res, next) => next();\n  return (req, res, next) => {\n    if (!req.cookies.token) return res.sendStatus(401);\n    next();\n  };\n}\napp.get('/x', authenticate({ off: false }), (req, res) => res.json(1));\n"}, "authenticate"),
    ("one with several ways to sign in", asks("if (req.user) return next();", "const key = await keys.find(req.get('x-api-key'));", "if (key) return next();", "res.sendStatus(401);"), "authenticate"),
    ("one with a function for the token", asks("const tokenOf = (one) => one.cookies.token;", "const token = tokenOf(req);", "if (!token) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that clears the cookie first", asks("users.find(req.cookies.token).then((user) => {", "  if (!user) return res.clearCookie('token').redirect('/login');", "  next();", "});"), "authenticate"),
    ("one that reads a text that is not there", asks("try {", "  req.user = JSON.parse(req.cookies.user);", "} catch {", "  return res.redirect('/login');", "}", "next();"), "authenticate"),
    ("one that is no call of Passport", {"s.js": "const app = express();\n" + READS_TOKEN % "res.sendStatus(401)" + "app.get('/x', authenticate((err, user) => 1), (req, res) => res.json(1));\n"}, "authenticate"),
    ("the route that answers with 404", shows("if (!req.currentUser) return res.status(404).end();", "res.json(1);"), "if (!req.currentUser)"),
    ("the route that looks for the user itself", shows("const user = await getUser(req);", "if (!user) return res.status(401).end();", "res.json(user.orders);"), "401"),
    ("the route that throws", shows("const user = req.currentUser;", "if (!user) throw new Error('who?');", "res.json(1);"), "if (!user)"),
    ("the route that refuses at last", shows("if (req.currentUser) return res.json(1);", "if (!orders.has(req.params.id)) return res.status(404).end();", "res.status(403).end();"), "if (req.currentUser)"),
    ("the route that asks Auth0", shows("if (!req.oidc.isAuthenticated()) return res.redirect('/login');", "res.json(1);"), "if (!req.oidc.isAuthenticated())"),
    ("the route behind a library that lets on", {"s.js": f"const app = express();\n{LOOSE}app.get('/x', expressjwt(options), (req, res) => {{\n  if (!req.auth) return res.status(404).end();\n  res.json(1);\n}});\n"}, "if (!req.auth)"),
    ("the route that looks at what a middleware kept", express("const authenticate = (req, res, next) => {\n  if (req.cookies.token) res.locals.user = jwt.verify(req.cookies.token, KEY);\n  next();\n};", "(req, res) => {\n  if (!res.locals.user) return res.status(404).end();\n  res.json(1);\n}"), "if (!res.locals.user)"),
    ("a route behind one that lets on in a chain", {"s.js": f"const app = express();\n{LOOSE}app.route('/x').all(expressjwt(options)).get((req, res) => {{\n  if (!req.auth) throw new Error('who?');\n  res.json(1);\n}});\n"}, "if (!req.auth)"),
    ("a router behind one that lets on", {"s.js": "const app = express();\nconst router = express.Router();\nrouter.get('/', (req, res) => {\n  if (!req.auth) return res.status(403).end();\n  res.json(1);\n});\napp.use('/x', expressjwt({ secret, algorithms: ['HS256'], credentialsRequired: false }), router);\n"}, "if (!req.auth)"),
    ("a route behind one whose guest nobody becomes", express("const authenticate = (req, res, next) => {\n  try {\n    req.user = jwt.verify(req.cookies.token, KEY);\n  } catch {\n    return next();\n  }\n  req.user = req.user || { guest: true };\n  next();\n};", "(req, res) => {\n  if (!req.user) return res.status(401).end();\n  res.json(1);\n}"), "401"),
    ("a library with a constant that changes", express(f"{LOOSE.replace('const', 'let')}if (strict) options = {{ secret }};\nconst authenticate = expressjwt(options);", "(req, res) => res.json(1)"), "authenticate"),
    ("the route that refuses in the other branch", shows("if (req.currentUser) {", "  res.json(1);", "} else {", "  res.json({ success: false });", "}"), "if (req.currentUser)"),
    ("the route that chooses in a line", express("const authenticate = (req, res, next) => {\n  req.userId = req.session.userId;\n  next();\n};", "({ userId }, res) => userId ? res.json(1) : res.status(404).end()"), "userId"),
    ("the route in another file", {"s.js": "const { orders } = require('./orders');\nconst app = express();\n" + READS_TOKEN % "next()" + "app.get('/x', authenticate, orders);\n", "orders.js": "exports.orders = async (req, res) => {\n  if (!req.user) return res.status(404).end();\n  res.json(1);\n};\n"}, "if (!req.user)"),
    ("hapi before version 17", {"s.js": HAPI % ("auth: { mode: 'try' }", "function (request, reply) { if (!request.auth.credentials) { return reply(Boom.notFound()); } reply(1); }")}, "if (!request.auth.credentials)"),
    ("a guard of NestJS that answers itself", {"a.ts": NEST % "handleRequest(err, user, info, context) {\n    if (err || !user) {\n      const res = context.switchToHttp().getResponse();\n      return res.status(401).redirect('/login');\n    }\n    return user;\n  }"}, "UseGuards(JwtGuard)"),
    ("a guard of NestJS that refuses", {"a.ts": NEST % "handleRequest(err, user) {\n    if (err || !user) throw err || new UnauthorizedException();\n    return user;\n  }"}, "UseGuards(JwtGuard)"),
    ("a method of NestJS that finds nobody", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@CurrentUser() user) {\n    if (!user) throw new NotFoundException();\n    return 1;\n  }")}, "if (!user)"),
    ("one that takes nobody and then refuses", {"a.ts": NEST % "handleRequest(err, user) {\n    return user;\n  }\n  async canActivate(context) {\n    await super.canActivate(context);\n    if (!context.getRequest().user) return false;\n    return true;\n  }"}, "UseGuards(JwtGuard)"),
    ("one that asks and then says yes", {"a.ts": NEST % "async canActivate(context) {\n    await super.canActivate(context);\n    return true;\n  }"}, "UseGuards(JwtGuard)"),
    ("a method of NestJS that takes the request apart", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@Req() { user }: Request) {\n    if (!user) throw new NotFoundException();\n    return 1;\n  }")}, "if (!user)"),
    ("a method of NestJS that looks into the session", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@Session() session) {\n    if (!session.user) throw new NotFoundException();\n    return 1;\n  }")}, "if (!session.user)"),
    ("a method of NestJS that asks for a cookie", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@Cookies('token') value: string) {\n    if (!value) throw new NotFoundException();\n    return 1;\n  }")}, "if (!value)"),
    ("one that clears the cookie with its path first", asks("users.find(req.cookies.token).then((user) => {", "  if (!user) return res.clearCookie('token', { path: '/' }).redirect('/login');", "  next();", "});"), "authenticate"),
    ("one that signs a demo in", asks("if (process.env.DEMO) res.locals.user = { id: 1 };", "if (!res.locals.user) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that takes apart whom it finds", asks("try {", "  req.user = users.find((one) => one.token === req.cookies.token).id;", "} catch {", "  return res.redirect('/login');", "}", "next();"), "authenticate"),
    ("one that goes on where nothing is known", asks("const authenticated = req.isAuthenticated() ?? true;", "if (!authenticated) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that goes on where its helper knows nothing", asks("const known = hasToken(req) ?? true;", "if (!known) return res.sendStatus(401);", "next();"), "authenticate"),
    ("one that never gets to its other way", asks("req.isAuthenticated() ?? next();", "res.sendStatus(401);"), "authenticate"),
    ("express-jwt with a constant that is changed", {"s.js": f"const app = express();\n{LOOSE}options.credentialsRequired = true;\nconst authenticate = expressjwt(options);\napp.get('/x', authenticate, (req, res) => res.json(1));\n"}, "authenticate"),
    ("one that refuses a missing user", needs("return who", route=REFUSING % "isinstance(user, type(None))"), "401"),
    ("one that asks whether it is nothing", needs("return who", route=REFUSING % "isinstance(user, (str, type(None)))"), "401"),
    ("one that another takes the place of", {"app.py": API + "\n\ndef get_current_user():\n    pass\n\n\napp.dependency_overrides[get_current_user] = real_user" + SAFE}, "Depends(get_current_user)"),
    ("a list of guards that is added to", express("const authenticate = [readUser];\nauthenticate.push(refuses);\nfunction readUser(req, res, next) {\n  if (req.cookies.token) req.user = decode(req.cookies.token);\n  next();\n}", "(req, res) => res.json(1)"), "authenticate"),
    ("Passport with a list that is cut short", {"s.js": "const app = express();\nconst ways = ['jwt', 'anonymous'];\nif (STRICT) ways.pop();\napp.get('/x', passport.authenticate(ways), (req, res) => res.json(1));\n"}, "authenticate"),
    ("Passport with a message that sounds so", {"s.js": "const app = express();\napp.get('/x', passport.authenticate('jwt', { session: false, failureMessage: 'anonymous' }), (req, res) => res.json(1));\n"}, "authenticate"),
    ("the route behind one whose name says that it takes nobody", {"app.py": MAYBE % "if not user:\n        raise HTTPException(status_code=404)\n    return 1"}, "raise HTTPException(status_code=404)"),
    ("one of a router with a name that is no word for a check", {"app.py": DEPENDS % ("\n\ndef signed_in(token=Depends(oauth)):\n    if token is None:\n        raise HTTPException(status_code=401)\n    return decode(token)", "signed_in")}, "signed_in"),
    ("one that asks for the cookie of a session", {"app.py": DEPENDS % ("\n\ndef seen(sid: str | None = Cookie(None)):\n    if sid is None:\n        raise HTTPException(status_code=404)", "seen")}, "seen"),
    ("one that asks whom a package finds", {"app.py": DEPENDS % ("\n\ndef staff(user=Depends(current_active_user)):\n    if not user.is_staff:\n        raise HTTPException(status_code=403)", "staff")}, "staff"),
    ("Starlette asks", {"app.py": STARLETTE % "'authenticated'"}, "@requires('authenticated')"),
    ("Starlette asks for more", {"app.py": STARLETTE % "['authenticated', 'admin'], status_code=404"}, "@requires(['authenticated', 'admin'], status_code=)"),
    ("a list of dependencies with a name", {"app.py": "app = FastAPI()\nAUTH_DEPENDENCIES = [Depends(signed_in)]\n\n@app.get('/x', dependencies=AUTH_DEPENDENCIES)\ndef x():\n    return 1\n"}, "dependencies=AUTH_DEPENDENCIES"),
]
# What the project's own code does not say: the check stays, with a mark.
UNSURE = [
    ("nobody is handed to code out of reach", needs("return who", route=SAFE.replace("{\"ok\": True}", "vault.show(user)")), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a cookie that nobody has to bring goes to code out of reach", needs("token = request.cookies.get('token')\nreturn vault.find(token)", source="request: Request"), "Depends(get_current_user)", "get_current_user"),
    ("a header that may be missing goes there through a helper", needs("return vault.find(token_of(request))", source="request: Request", route=f"\n\n\ndef token_of(request: Request):\n    return request.headers.get('Authorization'){SAFE}"), "Depends(get_current_user)", "get_current_user"),
    ("a function out of reach may refuse", needs("return vault.whoever(who)"), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a route behind one that only sounds like a check", needs("return vault.whoever(who)", route=SAFE.replace("return {\"ok\": True}", "return permission_service.shown(user)")), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a route that asks for a role", answers("require_role('admin')", "return 1"), "require_role", f"get_current_user with {BEARER}"),
    ("a route that asks for a secret", needs("return who", route="\n\n\n@app.get('/x')\ndef x(body: Deploy, user=Depends(get_current_user)):\n    if body.secret != settings.SECRET:\n        raise HTTPException(status_code=403)\n    return 1\n"), "!= settings.SECRET", f"get_current_user with {BEARER}"),
    ("one that turns away whoever comes too often", needs("if limits.hit():\n    raise HTTPException(status_code=429)\nreturn who"), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a scheme of the project with a switch", {"app.py": API + "\n\nclass ByCookie(OAuth2):\n    async def __call__(self, request: Request):\n        token = request.cookies.get('token')\n        if not token and self.auto_error:\n            raise HTTPException(status_code=401)\n        return token\n\n\nby_cookie = ByCookie(auto_error=False)\n\n\ndef get_current_user(token=Depends(by_cookie)):\n    return token" + SAFE}, "Depends(get_current_user)", "get_current_user with ByCookie(auto_error=False)"),
    ("nobody goes through a helper", needs("return who", route="\n\n\nasync def retried(what, *args):\n    return await what(*args)" + SAFE.replace("return {\"ok\": True}", "return retried(load, user)")), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a class of the project gets nobody", needs("return who", route="\n\n\nclass Chat:\n    def __init__(self, user):\n        self.user = user" + SAFE.replace("return {\"ok\": True}", "return Chat(user).start()")), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a middleware calls code out of reach", express("const authenticate = async (req, res, next) => {\n  req.user = await users.current(req);\n  next();\n};"), "authenticate", "authenticate"),
    ("one that asks what Directus says of everyone", asks("if (req.accountability) await validateAccess(req.accountability);", "next();"), "authenticate", "authenticate"),
    ("one that turns away who comes too often", asks("if (limits.full(req.ip)) return res.status(429).end();", "if (req.cookies.token) req.user = jwt.verify(req.cookies.token, KEY);", "next();"), "authenticate", "authenticate"),
    ("one that a setting makes strict", asks("const token = req.cookies.token;", "if (!token) {", "  if (settings.strict) return res.sendStatus(401);", "  return next();", "}", "req.user = jwt.verify(token, KEY);", "next();"), "authenticate", "authenticate"),
    ("one that a setting opens in a line", asks("const token = req.cookies.token;", "if (!token) return settings.guests ? next() : res.sendStatus(401);", "req.user = jwt.verify(token, KEY);", "next();"), "authenticate", "authenticate"),
    ("one that answers some requests itself", asks("if (req.method === 'OPTIONS') return res.sendStatus(204);", "if (!shops.has(req.hostname)) return res.status(404).end();", "if (req.cookies.token) req.user = jwt.verify(req.cookies.token, KEY);", "next();"), "authenticate", "authenticate"),
    ("one that takes the token from a helper", asks("const token = tokenOf(req);", "if (!token) return next();", "req.user = jwt.verify(token, KEY);", "next();"), "authenticate", "authenticate"),
    ("a route that answers users first", shows("if (req.currentUser) return res.json(orders.all());", "res.json([]);"), "authenticate", "authenticate"),
    ("a route that shows a stranger the sign-in", shows("if (req.currentUser) {", "  return res.json(1);", "}", "res.render('login');"), "authenticate", "authenticate"),
    ("a route that answers in a line", shows("return req.currentUser ? res.json(orders.all()) : res.json([]);"), "authenticate", "authenticate"),
    ("one that lets on whom a key names", asks("const key = req.get('x-api-key');", "if (key === settings.key) next();"), "authenticate", "authenticate"),
    ("a finder that may throw", asks("req.user = await users.findOrThrow({ token: req.cookies.token });", "next();"), "authenticate", "authenticate"),
    ("a route that trips over nobody", shows("res.json(orders.of(req.currentUser.id));"), "authenticate", "authenticate"),
    ("a route that trips over what a middleware kept", express("const authenticate = (req, res, next) => {\n  if (req.cookies.token) res.locals.user = jwt.verify(req.cookies.token, KEY);\n  next();\n};", "(req, res) => res.json(orders.of(res.locals.user.id))"), "authenticate", "authenticate"),
    ("a route that looks somebody up and is called back", shows("User.findById(req.session.userId, (error, user) => {", "  if (!user) return res.status(404).end();", "  res.json(user);", "});"), "authenticate", "authenticate"),
    ("a route that hands on who asks", shows("res.json(orders.of(req.currentUser));"), "authenticate", "authenticate"),
    ("a route that hands on the request", shows("res.json(viewer(req).orders);"), "authenticate", "authenticate"),
    ("a route that hands on who asks in a chain", shows("res.json(await services.get(Orders).of(req.currentUser));"), "authenticate", "authenticate"),
    ("one behind another that turns away", {"s.js": "const app = express();\nconst authenticate = (req, res, next) => {\n  req.customer = req.session.customer;\n  next();\n};\nconst needsCustomer = (req, res, next) => {\n  if (!req.customer) return res.redirect('/start');\n  next();\n};\napp.get('/x', authenticate, needsCustomer, (req, res) => res.json(1));\n"}, "authenticate", "authenticate"),
    ("a route that takes nobody apart", shows("const { id } = req.currentUser;", "res.json(orders.of(id));"), "authenticate", "authenticate"),
    ("a route behind one that names a guest too late", express("const authenticate = async (req, res, next) => {\n  try {\n    req.user = await User.findOne({ token: req.cookies.token });\n    return next();\n  } catch {\n    req.user = null;\n  }\n  req.user = { guest: true };\n  next();\n};", "(req, res) => {\n  if (!req.user) throw new Error('who?');\n  res.json(1);\n}"), "authenticate", "authenticate"),
    ("a route that trips behind a library", {"s.js": f"const app = express();\n{LOOSE}app.get('/x', expressjwt(options), (req, res) => res.json(orders.of(req.auth.sub)));\n"}, "expressjwt()", "credentialsRequired: false"),
    ("a route that gives a stranger no answer", shows("if (req.currentUser) {", "  orders.add(req.body);", "  res.json(1);", "}"), "authenticate", "authenticate"),
    ("a route of FastAPI that gives a stranger none", answers("if user:", "    return 1"), "Depends(get_current_user)", f"get_current_user with {BEARER}"),
    ("a guest whom the route may turn away", needs(GUEST, route=REFUSING % "user['name'] == 'guest'"), "401", f"get_current_user with {BEARER}"),
    ("a route of FastAPI that refuses for another reason as well", answers("order = orders.get(user)", "if not order.shared:", "    raise HTTPException(status_code=401)", "return order"), "401", f"get_current_user with {BEARER}"),
    ("a route that keeps some records to itself", shows("const order = orders.get(req.params.id);", "if (!req.currentUser) {", "  if (order.hidden) return res.status(403).end();", "}", "res.json(order);"), "authenticate", "authenticate"),
    ("a route that lets on whom a code names", shows("if (req.currentUser) return res.json(1);", "if (shares.ok(req.params.id)) return res.json(1);", "res.status(403).end();"), "authenticate", "authenticate"),
    ("a route that refuses in a loop", shows("if (req.currentUser) return res.json(1);", "for (const name of req.body.names) {", "  if (!names.ok(name)) return res.status(400).end();", "}", "res.json(2);"), "authenticate", "authenticate"),
    ("a route that answers strangers first", shows("if (!req.currentUser) {", "  return res.json([]);", "}", "res.json(orders.all());"), "authenticate", "authenticate"),
    ("a route that refuses whom a record is not for", shows("const order = orders.get(req.params.id);", "if (order.owner !== req.currentUser?.id) return res.status(404).end();", "res.json(order);"), "authenticate", "authenticate"),
    ("a method of NestJS that trips over nobody", {"a.ts": (NEST % LETS).replace("req.user?.name", "orders.of(req.user.id)")}, "UseGuards(JwtGuard)", "JwtGuard"),
    ("a method of NestJS that hands on who asks", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@CurrentUser() user) { return this.orders.of(user); }")}, "UseGuards(JwtGuard)", "JwtGuard"),
    ("a method of NestJS that takes apart who asks", {"a.ts": (NEST % LETS).replace("@Req() req) { return req.user?.name; }", "@CurrentUser() { id }: User) { return this.orders.of(id); }")}, "UseGuards(JwtGuard)", "JwtGuard"),
    ("a route that finds whom the address names", shows("const user = await getUser(req);", "if (!user) return res.status(404).end();", "res.json(user);"), "authenticate", "authenticate"),
    ("a route that hands on who asks and waits for an error", shows("ordersOf(req.currentUser, (error, orders) => {", "  if (error) return next(error);", "  res.json(orders);", "});"), "authenticate", "authenticate"),
    ("a route that adds something for who asks", shows("res.json(orders.add(req.currentUser, req.body));"), "authenticate", "authenticate"),
    ("a route that makes something for who asks and runs it", shows("res.json(new Orders(req.currentUser).all());"), "authenticate", "authenticate"),
    ("a route that makes something for who asks and runs it later", shows("const orders = new Orders(req.currentUser);", "res.json(orders.all());"), "authenticate", "authenticate"),
    ("a middleware that goes either way in one word", asks("if (!req.cookies.token) return settings.guests?next():res.sendStatus(401);", "req.user = jwt.verify(req.cookies.token, KEY);", "next();"), "authenticate", "authenticate"),
    ("a route that turns away whom it does not find", needs("return who", route="\n\n@app.get('/x')\ndef x(request: Request, user=Depends(get_current_user)):\n    try:\n        return SESSIONS[request.cookies.get('session')]\n    except KeyError:\n        raise HTTPException(status_code=401)\n"), "cookies.get('session')", f"get_current_user with {BEARER}"),
    ("a guard of NestJS calls code out of reach", {"a.ts": NEST % "handleRequest(err, user) {\n    return this.users.checked(user);\n  }"}, "UseGuards(JwtGuard)", "JwtGuard"),
    ("a guard of NestJS that is closed at times", {"a.ts": NEST.replace("extends AuthGuard('jwt')", "implements CanActivate") % "canActivate(context) {\n    const request = context.switchToHttp().getRequest();\n    if (this.settings.closed) throw new ServiceUnavailableException();\n    if (request.headers.authorization) request.user = decode(request.headers.authorization);\n    return true;\n  }"}, "UseGuards(JwtGuard)", "JwtGuard"),
    ("a setting with more behind it", express("const authenticate = expressjwt({ secret, credentialsRequired: false, ...own });", "(req, res) => res.json(1)"), "authenticate", "authenticate"),
    ("a setting that a constant changes behind it", {"s.js": "const app = express();\nconst options = { secret, credentialsRequired: false, ...own };\napp.get('/x', expressjwt(options), (req, res) => res.json(1));\n"}, "expressjwt()", "credentialsRequired: false"),
    ("strategies that a switch picks", {"s.js": "const app = express();\napp.get('/x', passport.authenticate(STRICT ? 'jwt' : ['jwt', 'anonymous']), (req, res) => res.json(1));\n"}, "authenticate", "'anonymous'"),
    ("a scheme made strict unconditionally", {"app.py": API + "\nbearer.auto_error = True\n\n\n@app.get('/x')\ndef x(who=Depends(bearer)):\n    return 1\n"}, "HTTPBearer", f"bearer with {BEARER}"),
    ("a scheme that is made strict later", {"app.py": API + "\nbearer.auto_error = settings.strict\n\n\n@app.get('/x')\ndef x(who=Depends(bearer)):\n    return 1\n"}, "HTTPBearer", f"bearer with {BEARER}"),
    ("one that asks for kinds with a name", needs("return who", route=REFUSING % "isinstance(user, NOBODIES)"), "401", f"get_current_user with {BEARER}"),
    ("a setting decides", {"app.py": API.replace("HTTPBearer(auto_error=False)", "HTTPBearer(auto_error=settings.strict)") + "\n\n@app.get('/x')\ndef x(who=Depends(bearer)):\n    return 1\n"}, "HTTPBearer", "bearer with HTTPBearer(auto_error=settings.strict)"),
    ("hapi goes by a setting", {"s.js": HAPI % ("auth: { mode: local ? 'try' : 'required' }", "(request) => 1")}, "auth: { mode: local ? 'try' : 'required' }", "mode: local ? 'try' : 'required'"),
    ("everyone reads, only some write", {"urls.py": "from views import Orders\nurlpatterns = [path('x/', Orders.as_view())]\n", "views.py": "class Orders(ListCreateAPIView):\n    permission_classes = [IsAuthenticatedOrReadOnly]\n"}, "permission_classes = [IsAuthenticatedOrReadOnly]", "IsAuthenticatedOrReadOnly"),
]


@pytest.mark.parametrize("files,why", [case[1:] for case in OPEN], ids=[case[0] for case in OPEN])
def test_a_sign_in_that_is_optional_is_no_check(scan, files, why):
    assert said(scan(files)) == (None, why)


@pytest.mark.parametrize("files,check", [case[1:] for case in CLOSED], ids=[case[0] for case in CLOSED])
def test_what_turns_a_stranger_away_stays_a_check(scan, files, check):
    assert said(scan(files)) == (check, None)


@pytest.mark.parametrize("files,check,why", [case[1:] for case in UNSURE], ids=[case[0] for case in UNSURE])
def test_a_check_that_nobody_can_follow_is_marked(scan, files, check, why):
    assert said(scan(files)) == (check, why)


def test_the_report_says_what_lets_everyone_through(forge, scan):
    scan({"s.js": TRIES, "a/app.py": UNSURE[0][1]["app.py"], "b/app.py": CLOSED[1][1]["app.py"]})
    text = "\n".join(forge.security_scan._text(forge.security_scan.scan(scan.root)[0]))
    assert text.startswith("3 doors, 1 with no check in sight and 1 whose check may let everyone through. 0 tables")
    assert "ask as a stranger\n  GET /x  s.js:2 (mode: 'try' lets everyone through)\n" in text
    assert f"A check that may let everyone through: ask as a stranger\n  GET /x  a/app.py:15 (Depends(get_current_user), get_current_user with {BEARER} may let everyone through)\n" in text
    assert "whether it really asks\n  GET /x  b/app.py:17 (Depends(get_current_user))" in text


def test_a_file_that_python_cannot_read_is_named(forge, scan):
    app = needs(GUEST)["app.py"]
    report = scan({"app.py": f"{app}\ndef broken(:\n"})
    assert said(report) == ("Depends(get_current_user)", None)
    assert [gap for gap in report["gaps"] if gap.startswith("app.py is no Python that ") and gap.endswith(" can read, so a sign-in there counts by its name, optional or not.")]
    assert not scan({"app.py": app})["gaps"]


@pytest.mark.parametrize("files,shared", [
    ({"s.js": "server.auth.default('session');\n"}, ["auth.default('session')"]),
    ({"s.js": "server.auth.default({ strategy: 'session', mode: 'try' });\n"}, []),
    ({"s.py": "import google.auth\n\nkey, project = google.auth.default()\n"}, []),
    ({"middleware.ts": "import { clerkMiddleware } from '@clerk/nextjs/server';\nexport default clerkMiddleware();\n"}, []),
    ({"middleware.ts": "export default clerkMiddleware(async (auth) => {\n  await auth.protect();\n});\n"}, ["clerkMiddleware, before the addresses it is set for"]),
    ({"middleware.ts": "import { NextRequest } from 'next/server';\nexport default authkitMiddleware();\n"}, []),
    ({"middleware.ts": "export { auth as middleware } from '@/auth';\n", "auth.ts": "export const { auth } = NextAuth({ providers: [] });\n"}, []),
    ({"middleware.ts": "export { auth as middleware } from '@/auth';\n", "auth.ts": "export const { auth } = NextAuth({ callbacks: { authorized: ({ auth }) => !!auth } });\n"}, ["auth as middleware, before the addresses it is set for"]),
    ({"middleware.ts": "export { auth as middleware } from '@/auth';\n", "auth.ts": "const authorized = ({ auth }) => !!auth;\nexport const { auth } = NextAuth({ callbacks: { authorized } });\n"}, ["auth as middleware, before the addresses it is set for"]),
    ({"s.js": "const app = express();\napp.use(expressjwt({ secret, algorithms: ['HS256'], credentialsRequired: false }));\n"}, []),
    ({"s.js": "const app = express();\napp.use(auth({ authRequired: false }));\n"}, []),
    ({"s.js": "const app = express();\napp.use(auth({ authRequired: false, ...own }));\n"}, ["auth()"]),
    ({"s.js": "const app = express();\nconst config = {\n  authRequired: false, // the pages ask\n  auth0Logout: true,\n};\napp.use(auth(config));\n"}, []),
    ({"s.js": "const app = express();\nconst config = { authRequired: true };\napp.use(auth(config));\n"}, ["auth()"]),
    ({"middleware.ts": "import { NextRequest } from 'next/server';\nexport default authkitMiddleware({ middlewareAuth: { enabled: true, unauthenticatedPaths: [] } });\n"}, ["authkitMiddleware, before the addresses it is set for"]),
    ({"s.js": "const app = express();\n" + READS_TOKEN % "next()" + "app.use(authenticate);\n"}, []),
    ({"s.js": "const app = express();\n" + READS_TOKEN % "res.status(401).end()" + "app.use('/api', authenticate);\n"}, ["authenticate, for /api"]),
    ({"auth.js": READS_TOKEN % "next()" + "module.exports = { authenticate };\n", "s.js": "const { authenticate } = require('./auth');\nconst router = express.Router();\nrouter.use(authenticate);\n"}, []),
    ({"s.js": "const app = express();\n" + READS_TOKEN % "next()" + "app.use(authenticate, requireLogin);\n"}, ["requireLogin"]),
    ({"main.ts": NEST % LETS + "app.useGlobalGuards(new JwtGuard());\n"}, []),
    ({"main.ts": NEST % "" + "app.useGlobalGuards(new JwtGuard());\n"}, ["JwtGuard"]),
    ({"main.ts": NEST % LETS + "@Module({ providers: [{ provide: APP_GUARD, useClass: JwtGuard }] })\nexport class App {}\n"}, []),
    (needs("return who", route="\n\nrouter = APIRouter(dependencies=[Depends(get_current_user)])\n"), []),
    ({"main.py": "app.include_router(orders.router, dependencies=[Depends(get_optional_current_user)])\n"}, []),
    (needs("return who", "who=Depends(strict)", "\n\nrouter = APIRouter(dependencies=[Depends(get_current_user)])\n"), ["Depends(get_current_user)"]),
    (needs("return who", route="\n\napp.include_router(\n    orders.router,\n    dependencies=[Depends(get_current_user), Depends(require_admin)],\n)\n"), ["Depends(require_admin)"]),
])
def test_a_check_in_front_of_several_doors_asks_as_well(scan, files, shared):
    assert [row["text"] for row in scan(files)["shared_checks"]] == shared


LONG = needs("if who is None:\n    return None\nreturn decode(who.credentials)")["app.py"]
GUARD = NEST % LETS
LOOKS = asks("const token = req.headers.authorization;", "if (!token) return next();", "next();")["s.js"]


@pytest.mark.parametrize("name,text,at,more", [
    ("app.py", LONG, "    if who is None", "".join(f"    if user.get('a{number}'):\n        user = seen(user, 'a{number}')\n" for number in range(400))),
    ("s.js", LOOKS, "  if (!token)", "".join(f"  if (req.get('a{number}') && token) {{\n    req.a{number} = seen(token) || req.a{number};\n  }}\n" for number in range(400))),
    ("a.ts", GUARD, " user;", " " * 40_000),
    ("s.js", TRIES.replace("name: ", "name: page(\n("), "request.auth.credentials", "(" * 4_000),
    ("s.js", LOOKS.replace("const token", "const one = two;\n  const token"), "two;", "auth" * 1_000),
], ids=["a dependency", "a middleware", "blanks behind a return", "brackets that never close", "a word over and over"])
def test_twice_the_code_takes_about_twice_the_time(scan, name, text, at, more):
    took = []
    for many in (1, 2, 4):
        begun = time.process_time()
        scan({name: text.replace(at, more[:len(more) * many // 4] + at)})
        took.append(time.process_time() - begun)
    assert took[2] < 8 * took[0] + 1


def test_a_file_that_breaks_off_anywhere_stops_nothing(scan):
    chance = random.Random(4)
    for text, name in [(LONG, "app.py"), (LOOKS, "s.js"), (shows("const { id } = req.currentUser;", "if (!id) return res.redirect('/login');")["s.js"], "s.js"), (GUARD, "a.ts"), (TRIES, "s.js")]:
        for _ in range(12):
            start = chance.randrange(len(text))
            scan({name: text[:start] + text[start + chance.randrange(1, 40):]})
            (scan.root / name).unlink()
