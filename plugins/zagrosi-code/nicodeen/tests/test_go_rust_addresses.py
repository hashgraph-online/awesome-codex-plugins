"""The addresses of routes in Go and Rust: what wraps a router, chains its groups, keeps it in a type or gives another one its name."""

from __future__ import annotations

import pytest

from test_route_addresses import routes

CHI, GIN, MUX = "github.com/go-chi/chi/v5", "github.com/gin-gonic/gin", "github.com/gorilla/mux"
LOGGING = "func logging(next http.Handler) http.Handler {\n\treturn http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {\n\t\tlog.Println(r.URL.Path)\n\t\tnext.ServeHTTP(w, r)\n\t})\n}\n"
STRIPPED = 'func main() {\n\tapi := http.NewServeMux()\n\tapi.HandleFunc("GET /orders", list)\n\troot := http.NewServeMux()\n\troot.Handle("/api/", http.StripPrefix("/api", %s))\n\thttp.ListenAndServe(":80", root)\n}\n'
STATS = 'func admin() http.Handler {\n\tr := chi.NewRouter()\n\tr.Get("/stats", show)\n\treturn r\n}\n'
SERVER = "type Server struct{ router *http.ServeMux }\nfunc (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {%s s.router.ServeHTTP(w, r) }\n"
SERVED = 'func NewServer() *Server {\n\ts := &Server{router: http.NewServeMux()}\n\ts.router.HandleFunc("GET /orders", list)\n\treturn s\n}\n'
KEPT = "type server struct {\n\tengine *gin.Engine\n\tapi    *gin.RouterGroup\n}\nfunc (s *server) orders() { s.api.GET(\"/orders\", list) }\n"
MAINLY = 'func main() {\n\thttp.HandleFunc("GET "+prefix+"/orders", list)\n\thttp.ListenAndServe(":80", nil)\n}\n'
OWN = "type Mux struct {\n\t*http.ServeMux\n\tbase string\n}\nfunc (m *Mux) Get(path string, h http.HandlerFunc) { m.HandleFunc(\"GET \"+m.base+path, h) }\n"
ADDED = "Routes that a function or a package adds elsewhere are not in this list: read what is handed a router in main.go."


def server(body: str, *packages: str, **files: str) -> dict[str, str]:
    """A program of Go with these functions, which imports these packages besides `net/http`, and its other files."""
    imports = "".join(f'\t{one}\n' if '"' in one else f'\t"{one}"\n' for one in ("net/http", *packages))
    return {"go.mod": "module shop\n", "main.go": f"package main\nimport (\n{imports})\n{body}"} | {f"{name.replace('_', '/')}.go": text for name, text in files.items()}


def mounting(how: str, kind: str = "*http.ServeMux", made: str = "http.NewServeMux()", *packages: str) -> dict[str, str]:
    """A program of Go whose routers are of its own type, that has another one in it, and hangs one of them up below another as this line says."""
    field, routed = kind.rpartition(".")[2], '.HandleFunc("GET /orders"' if "Mux" in kind else '.Get("/orders"'
    own = f"func (r *Router) Mount(path string, sub http.Handler) {{ {how} }}\n" if how else ""
    imports = "".join(f'\t"{one}"\n' for one in ("net/http", *packages))
    return server(f'func main() {{\n\troot := web.New()\n\tapi := web.New()\n\tapi{routed}, list)\n\troot.Mount("/api", api)\n\thttp.ListenAndServe(":80", root)\n}}\n', "shop/web",
                  web_web=f"package web\nimport (\n{imports})\ntype Router struct{{ {kind} }}\nfunc New() *Router {{ return &Router{{{field}: {made}}} }}\n{own}")


def chi(body: str, above: str = "", *packages: str, **files: str) -> dict[str, str]:
    return server(f'{above}func main() {{\n\tr := chi.NewRouter()\n{body}\thttp.ListenAndServe(":80", r)\n}}\n', CHI, *packages, **files)


def gin(body: str, above: str = "", *packages: str) -> dict[str, str]:
    return server(f"{above}func main() {{\n\tr := gin.New()\n{body}\tr.Run()\n}}\n", GIN, *packages)


def axum(app: str, above: str = "", **files: str) -> dict[str, str]:
    """A program of Axum that serves what these lines make of `app`, with these functions, and its other files."""
    mods = "".join(f"mod {name};\n" for name in files)
    return {"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": f"use axum::{{routing::get, Router}};\n{mods}{above}#[tokio::main]\nasync fn main() {{\n{app}    axum::serve(listener, app).await.unwrap();\n}}\n"} | {
        f"src/{name}.rs": f"use axum::{{routing::get, Router}};\npub fn router() -> Router {{ Router::new().route(\"{path}\", get(list)) }}\n" for name, path in files.items()}


def actix(service: str) -> dict[str, str]:
    return {"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": f"use actix_web::{{guard, web, App, HttpServer}};\nasync fn main() {{\n    HttpServer::new(|| App::new().service({service})).run().await;\n}}\n"}


# Each with the routes that are certain, those that are marked, and a line that is said of what is not in the list.
CASES = {
    # Go: what wraps a router
    "an own function around a router": (server(LOGGING + STRIPPED % "logging(api)"), ["ALL /api/", "GET /api/orders"], [], ""),
    "an own function around a router in a variable": (server(LOGGING + STRIPPED.replace("\troot :=", "\tlogged := logging(api)\n\troot :=") % "logged"), ["ALL /api/", "GET /api/orders"], [], ""),
    "a method around a router": (server("type guard struct{}\n" + LOGGING.replace("func logging", "func (g guard) logging") + STRIPPED % "guard{}.logging(api)"), ["ALL /api/", "GET /api/orders"], [], ""),
    "a function of another package around a router": (
        chi('\tapi := chi.NewRouter()\n\tapi.Get("/orders", list)\n\tr.Mount("/api", web.Logging(api))\n', "", "shop/web", web_web='package web\nimport "net/http"\n' + LOGGING.replace("logging", "Logging")), ["GET /api/orders"], [], ""),
    "a function that changes the address of a request": (server(LOGGING.replace("log.Println(r.URL.Path)", 'r.URL.Path = "/v1" + r.URL.Path') + STRIPPED % "logging(api)"), ["ALL /api/"], ["GET /orders"], ""),
    "a function that hangs up the router which it takes": (
        chi('\tr.Mount("/api", orders())\n', 'func orders() http.Handler {\n\tr := chi.NewRouter()\n\tr.Get("/orders", list)\n\treturn versioned(r)\n}\nfunc versioned(h http.Handler) http.Handler {\n\tr := chi.NewRouter()\n\tr.Mount("/v1", h)\n\treturn r\n}\n'),
        [], ["GET /api/orders"], "What is hung up at main.go:"),
    "an address taken off that has the name of something else": (
        server('const version = "/v1"\nfunc main() {\n\tmux := http.NewServeMux()\n\tmux.HandleFunc("GET /orders", list)\n\thttp.ListenAndServe(":80", http.StripPrefix(version, mux))\n}\n'), [], ["GET /orders"], ""),
    "one method that an address lets pass": (server(STRIPPED.replace('"/api/"', '"GET /api/"').replace('"GET /orders"', '"/orders"') % "api"), ["GET /api/"], ["ALL /api/orders"], ""),
    "a router of Go's own below one that takes nothing off": (chi('\tapi := http.NewServeMux()\n\tapi.HandleFunc("GET /api/orders", list)\n\tr.Mount("/api", api)\n'), ["GET /api/orders"], [], ""),
    # Go: a router hung up as it is
    "a router that a map has under a word": (
        chi('\tr.Get("/orders", list)\n\tusers := chi.NewRouter()\n\tusers.Get("/users", list)\n\tfor name, one := range map[string]http.Handler{"shop": users} {\n\t\tr.Mount("/"+name, one)\n\t}\n'), ["GET /orders"], ["GET /users"], "What is hung up at main.go:"),
    "a router that a list has first": (
        chi('\tr.Get("/orders", list)\n\tusers := chi.NewRouter()\n\tusers.Get("/users", list)\n\tfor _, one := range []mount{\n\t\t{users, "/shop"},\n\t} {\n\t\tr.Mount(one.path, one.router)\n\t}\n'), ["GET /orders"], ["GET /users"], "What is hung up at main.go:"),
    "a request that a client puts together": (chi('\tr.Get("/orders", list)\n\tapi := client.New()\n\tapi.Path("/users").Method("GET")\n'), ["GET /orders"], [], ""),
    "a router for each check, all behind one address": (server(
        LOGGING + 'func main() {\n\trouter := http.NewServeMux()\n\trouter.HandleFunc("GET /orders", list)\n\tadmin := http.NewServeMux()\n\tadmin.HandleFunc("DELETE /orders/{id}", remove)\n\trouter.Handle("/", logging(admin))\n'
        '\tv1 := http.NewServeMux()\n\tv1.Handle("/v1/", http.StripPrefix("/v1", router))\n\thttp.ListenAndServe(":80", v1)\n}\n'), ["ALL /v1", "ALL /v1/", "DELETE /v1/orders/{id}", "GET /v1/orders"], [], ""),
    "a router that a function makes, below one behind an address": (server(
        'func users() http.Handler {\n\tm := http.NewServeMux()\n\tm.HandleFunc("GET /users/open", list)\n\treturn m\n}\nfunc main() {\n\tapi := http.NewServeMux()\n\tapi.Handle("/users/", users())\n'
        '\troot := http.NewServeMux()\n\troot.Handle("/api/", http.StripPrefix("/api", api))\n\thttp.ListenAndServe(":80", root)\n}\n'), ["ALL /api/", "ALL /api/users/", "GET /api/users/open"], [], ""),
    "an address of which the router in front hands on nothing": (server(
        'func main() {\n\tapi := http.NewServeMux()\n\tapi.HandleFunc("GET /orders", list)\n\tapi.HandleFunc("GET /api/open", open)\n\troot := http.NewServeMux()\n\troot.Handle("/api/", api)\n\thttp.ListenAndServe(":80", root)\n}\n'),
        ["ALL /api/", "GET /api/open"], ["GET /orders"], ""),
    "two addresses taken off, with chi between them": (server(
        'func main() {\n\tfiles := http.NewServeMux()\n\tfiles.HandleFunc("GET /list", list)\n\tr := chi.NewRouter()\n\tr.Get("/orders", list)\n\tr.Handle("/files/*", http.StripPrefix("/files", files))\n'
        '\troot := http.NewServeMux()\n\troot.Handle("/api/", http.StripPrefix("/api", r))\n\thttp.ListenAndServe(":80", root)\n}\n', CHI), ["ALL /api/", "ALL /api/files/*", "GET /api/files/list", "GET /api/orders"], [], ""),
    "Go's own router in a group of chi, which takes nothing off": (chi(
        '\tm := http.NewServeMux()\n\tm.HandleFunc("GET /api/files/list", list)\n\tr.Route("/api", func(r chi.Router) {\n\t\tr.Handle("/files/*", m)\n\t})\n'), ["ALL /api/files/*", "GET /api/files/list"], [], ""),
    "chi's router hung up by chi as it is, in a group": (chi(
        '\to := chi.NewRouter()\n\to.Get("/orders/open", list)\n\tr.Route("/api", func(r chi.Router) {\n\t\tr.Handle(`/orders/*`, o)\n\t})\n'), ["ALL /api/orders/*", "GET /api/orders/open"], [], ""),
    "chi's router behind Go's own, below chi": (chi(  # It still looks at what the first `Mount` left.
        '\to := chi.NewRouter()\n\to.Get("/open", list)\n\tm := http.NewServeMux()\n\tm.Handle("/api/orders/", http.StripPrefix("/api/orders", o))\n\tr.Mount("/api", m)\n'), ["ALL /api/orders/"], ["GET /api/orders/open"], ""),
    "a handler of gorilla behind an address": (server(
        'func main() {\n\tapi := http.NewServeMux()\n\tapi.HandleFunc("GET /orders", list)\n\tr := mux.NewRouter()\n\tr.PathPrefix("/api").Handler(http.StripPrefix("/api", api))\n\thttp.ListenAndServe(":80", r)\n}\n', MUX), ["ALL /api", "GET /api/orders"], [], ""),
    "a handler of gorilla below one behind an address": (server(
        'func main() {\n\tapi := mux.NewRouter()\n\tapi.HandleFunc("/admin/orders", list).Methods("GET")\n\tr := mux.NewRouter()\n\tr.PathPrefix("/admin").Handler(api)\n'
        '\troot := http.NewServeMux()\n\troot.Handle("/v1/", http.StripPrefix("/v1", r))\n\thttp.ListenAndServe(":80", root)\n}\n', MUX), ["ALL /v1/", "ALL /v1/admin", "GET /v1/admin/orders"], [], ""),
    "an own type whose Mount takes the address off": (mounting('r.Handle(path+"/", http.StripPrefix(path, sub))'), ["GET /api/orders"], ["ALL ${path}/"], ""),
    "an own type whose Mount takes nothing off": (mounting('r.Handle(path+"/", sub)'), [], ["ALL ${path}/", "GET /api/orders"], ""),
    "an own type whose Mount puts something in front": (mounting('r.Handle("/v1"+path+"/", http.StripPrefix("/v1"+path, sub))'), [], ["ALL /v1${path}/", "GET /api/orders"], ""),
    "an own type with chi's router in it": (mounting("", "chi.Router", "chi.NewRouter()", CHI), ["GET /api/orders"], [], ""),
    "an own type whose Mount takes nothing off, in its own package": (
        server('type Router struct{ *http.ServeMux }\nfunc New() *Router { return &Router{ServeMux: http.NewServeMux()} }\nfunc (r *Router) Mount(path string, sub http.Handler) { r.Handle(path+"/", sub) }\n'
               'func main() {\n\troot := New()\n\tapi := New()\n\tapi.HandleFunc("GET /orders", list)\n\troot.Mount("/api", api)\n\thttp.ListenAndServe(":80", root)\n}\n'), [], ["ALL ${path}/", "GET /orders"], ""),
    # Go: a name that something else has as well
    "a request that a middleware changes, called like the router": (chi(
        '\tr.Use(versioned)\n\tr.Get("/orders", list)\n\tr.Get("/open", func(w http.ResponseWriter, r *http.Request) {\n\t\trender.JSON(w, r, open(r))\n\t})\n',
        "func versioned(next http.Handler) http.Handler {\n\treturn http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {\n\t\tr = r.WithContext(context.WithValue(r.Context(), key, 1))\n\t\tnext.ServeHTTP(w, r)\n\t})\n}\n"),
        ["GET /open", "GET /orders"], [], ""),
    "an address that another file of the package begins": (server(
        'func main() {\n\tmux := http.NewServeMux()\n\tmux.HandleFunc(orders, list)\n\tmux.HandleFunc(orders+"/open", list)\n\thttp.ListenAndServe(":80", mux)\n}\nfunc rest(path string) (bool, string) { return orders != path, path[len(orders):] }\n',
        paths='package main\n\nconst (\n\tshop   = "/shop"\n\torders = "/orders"\n)\n'), ["ALL /orders", "ALL /orders/open"], [], ""),
    "a router that a handler in place hides": (chi(
        '\tfiles := http.FileServer(http.Dir("files"))\n\tr.Get("/orders", list)\n\tr.Get("/files/*", func(w http.ResponseWriter, r *http.Request) {\n\t\tfiles.ServeHTTP(w, r)\n\t})\n'), ["GET /files/*", "GET /orders"], [], ""),
    "the group with which gin begins": (gin('\tr.GET("/open", list)\n\torders(&r.RouterGroup)\n', 'func orders(g *gin.RouterGroup) { g.GET("/orders", list) }\n'), ["GET /open", "GET /orders"], [], ""),
    "what each of several types adds": (gin(
        '\tr.GET("/open", list)\n\tapi := r.Group("/api")\n\tfor _, one := range parts {\n\t\tone.Register(api)\n\t}\n',
        'type part interface {\n\tRegister(g *gin.RouterGroup)\n}\nfunc (Orders) Register(g *gin.RouterGroup) { g.GET("/orders", list) }\nfunc (*Users) Register(g *gin.RouterGroup) { g.GET("/users", list) }\n'),
        ["GET /open"], ["GET /api/orders", "GET /api/users"], ""),
    "a type that answers with its router": (server(SERVER % "" + SERVED + 'func main() { http.ListenAndServe(":80", NewServer()) }\n'), ["GET /orders"], [], ""),
    "a type that answers with its router, beside files": (server(
        SERVER % "" + SERVED + 'func main() {\n\ts := NewServer()\n\ts.router.Handle("/files/", http.StripPrefix("/files/", http.FileServer(http.Dir("files"))))\n\thttp.ListenAndServe(":80", s)\n}\n'), ["ALL /files/", "GET /orders"], [], ""),
    "a type that answers with its router, below an address": (server(
        SERVER % "" + SERVED + 'func main() {\n\troot := http.NewServeMux()\n\troot.Handle("/api/", http.StripPrefix("/api", NewServer()))\n\thttp.ListenAndServe(":80", root)\n}\n'), ["ALL /api/"], ["GET /api/orders"], ""),
    "a type that takes an address off itself": (server(SERVER % ' r.URL.Path = strings.TrimPrefix(r.URL.Path, "/api");' + SERVED + 'func main() { http.ListenAndServe(":80", NewServer()) }\n'), [], ["GET /orders"], ""),
    # Go: groups
    "a function that gives a function with routes": (chi('\tr.Route("/orders", orders(db))\n', 'func orders(db *DB) func(chi.Router) {\n\treturn func(r chi.Router) {\n\t\tr.Get("/open", list)\n\t}\n}\n'), ["GET /orders/open"], [], ""),
    "a group behind what stands in front of it": (
        chi('\tr.Mount("/api", api())\n', 'func api() http.Handler {\n\tr := chi.NewRouter()\n\tr.With(auth).Route("/admin", func(r chi.Router) {\n\t\tr.Get("/stats", show)\n\t})\n\treturn r\n}\n'), ["GET /api/admin/stats"], [], ""),
    "a router hung up behind what stands in front of it": (chi('\tr.With(auth).Mount("/admin", admin())\n', STATS), ["GET /admin/stats"], [], ""),
    "a group of a group": (gin('\tv1 := r.Group("/api").Group("/v1")\n\tv1.GET("/orders", list)\n'), ["GET /api/v1/orders"], [], ""),
    "a group of a group handed on": (gin('\torders(r.Group("/api").Group("/orders"))\n', 'func orders(g *gin.RouterGroup) { g.GET("/open", list) }\n'), ["GET /api/orders/open"], [], ""),
    "a route on a group without a name": (
        server('func main() {\n\tr := mux.NewRouter()\n\tr.PathPrefix("/api").Subrouter().HandleFunc("/orders", list).Methods("GET")\n\thttp.ListenAndServe(":80", r)\n}\n', MUX), ["GET /api/orders"], [], ""),
    "a router that begins with an address": (
        server('func main() {\n\tr := mux.NewRouter().PathPrefix("/api").Subrouter()\n\tr.HandleFunc("/orders", list).Methods("GET")\n\thttp.ListenAndServe(":80", r)\n}\n', MUX), ["GET /api/orders"], [], ""),
    "a group that a type keeps": (
        server(KEPT + 'func (s *server) routes() {\n\ts.api = s.engine.Group("/api")\n\ts.orders()\n}\nfunc main() {\n\ts := &server{engine: gin.New()}\n\ts.routes()\n\ts.engine.Run()\n}\n', GIN), ["GET /api/orders"], [], ""),
    "a group that a type gets twice": (
        server(KEPT + 'func (s *server) open() { s.api = s.engine.Group("/open") }\nfunc (s *server) staff() { s.api = s.engine.Group("/staff") }\nfunc main() {\n\ts := &server{engine: gin.New()}\n\ts.open()\n\ts.orders()\n\ts.engine.Run()\n}\n', GIN), [], ["GET /orders"], ""),
    "a slash at the end below a group": (chi('\tr.Route("/api", func(r chi.Router) {\n\t\tr.Get("/orders/", list)\n\t})\n'), ["GET /api/orders/"], [], ""),
    # Go: names and patterns
    "an address that another file changes": (server('var prefix = ""\n' + MAINLY, setup='package main\nfunc init() { prefix = "/api" }\n'), ["GET ${prefix}/orders"], [], ""),
    "an address that a flag sets in another file": (server('var prefix = ""\n' + MAINLY, setup='package main\nimport "flag"\nfunc init() { flag.StringVar(&prefix, "prefix", "", "") }\n'), ["GET ${prefix}/orders"], [], ""),
    "an address that another package changes": (
        server('func main() {\n\tconfig.Prefix = "/shop"\n\tweb.Routes()\n\thttp.ListenAndServe(":80", nil)\n}\n', "shop/config", "shop/web", config_config='package config\nvar Prefix = ""\n',
               web_web='package web\nimport (\n\t"net/http"\n\t"shop/config"\n)\nfunc Routes() { http.HandleFunc("GET "+config.Prefix+"/orders", list) }\n'), ["GET ${config.Prefix}/orders"], [], ""),
    "an address that stands in a type without its name": (server(OWN + 'func main() {\n\tmux := &Mux{http.NewServeMux(), version}\n\tmux.Get("/orders", list)\n\thttp.ListenAndServe(":80", mux)\n}\n'), [], ["GET /orders"], ""),
    "a pattern with a host": (server('func main() {\n\thttp.HandleFunc("GET api.example.com/orders", list)\n\thttp.ListenAndServe(":80", nil)\n}\n'), ["GET /orders"], [], ""),
    "Go's own router, which nobody serves": (
        server('func init() { http.HandleFunc("GET /orders", list) }\nfunc main() {\n\tmux := http.NewServeMux()\n\tmux.HandleFunc("GET /health", ok)\n\thttp.ListenAndServe(":80", mux)\n}\n'), ["GET /health"], ["GET /orders"], ""),
    "Go's own router, which a server has": (server('func main() {\n\thttp.HandleFunc("GET /orders", list)\n\tsrv := &http.Server{Addr: ":80"}\n\tsrv.ListenAndServe()\n}\n'), ["GET /orders"], [], ""),
    # Go: what a package adds
    "a package that is handed the router": (gin('\tr.GET("/orders", list)\n\tpprof.Register(r)\n', "", "github.com/gin-contrib/pprof"), ["GET /orders"], [], ADDED),
    "a package that only shows the router": (gin('\tr.GET("/orders", list)\n\tfmt.Println(r)\n\tkit.PrintRoutes(r)\n', "", "fmt", "github.com/acme/kit"), ["GET /orders"], [], ""),
    "a package that an import adds": (server(MAINLY.replace('"+prefix+"', ""), '_ "net/http/pprof"'), ["GET /orders"], [], "main.go (see net/http/pprof)"),
    "what answers in front of the routes": (chi('\tr.Use(middleware.Heartbeat("/ping"))\n\tr.Get("/orders", list)\n', "", f"{CHI}/middleware"), ["GET /orders"], [], "main.go (see Heartbeat)"),
    # Rust: names
    "a router that a function gives back by its name": (
        axum("    let app = orders().merge(users(true));\n",
             'fn orders() -> Router {\n    let routes = Router::new().route("/orders", get(list));\n    let routes = routes.route("/open", get(list));\n    routes\n}\n'
             'fn users(all: bool) -> Router {\n    let mut app = Router::new().route("/users", get(show));\n    if all {\n        app = app.route("/stats", get(show));\n    }\n    return app;\n}\n'),
        ["GET /open", "GET /orders", "GET /stats", "GET /users"], [], ""),
    "one name for the router of the program and that of a test server": (
        axum('    let mut app = Router::new().route("/orders", get(list));\n    app = app.route("/users", get(show));\n',
             'pub async fn admin() {\n    let mut app = Router::new().route("/stats", get(show));\n    app = app.layer(trace());\n    axum::serve(other, app).await.unwrap();\n}\n'), ["GET /orders", "GET /stats", "GET /users"], [], ""),
    "one name in two functions": (
        axum("    let app = public().merge(admin());\n", 'fn public() -> Router {\n    let api = Router::new().route("/orders", get(list));\n    Router::new().nest("/public", api)\n}\nfn admin() -> Router {\n    let api = Router::new().route("/stats", get(show));\n    Router::new().nest("/admin", api)\n}\n'),
        ["GET /admin/stats", "GET /public/orders"], [], ""),
    "one name twice in a function": (
        axum('    let app = Router::new();\n    let part = Router::new().route("/orders", get(list));\n    let app = app.nest("/a", part);\n    let part = Router::new().route("/users", get(show));\n    let app = app.nest("/b", part);\n'), ["GET /a/orders", "GET /b/users"], [], ""),
    "a function whose router hangs in two places": (
        axum('    let app = Router::new().nest("/api", api()).nest("/people", users());\n', 'fn users() -> Router { Router::new().route("/list", get(list)) }\nfn api() -> Router { Router::new().nest("/users", users()) }\n'), ["GET /api/users/list", "GET /people/list"], [], ""),
    "a function whose nested router hangs in two places": (
        axum('    let app = Router::new().nest("/v1", api()).nest("/v2", Router::new().nest("/in", api()));\n', 'fn api() -> Router { Router::new().nest("/users", Router::new().route("/list", get(list))) }\n'), ["GET /v1/users/list", "GET /v2/in/users/list"], [], ""),
    "a router that takes the one of its name in": (
        axum('    let routes = Router::new().route("/orders", get(list));\n    let routes = routes.route("/users", get(show));\n    let routes = Router::new().nest("/v1", routes);\n    let app = Router::new().nest("/api", routes);\n'), ["GET /api/v1/orders", "GET /api/v1/users"], [], ""),
    "a function of the name of a variable": (
        axum('    let app = Router::new().nest("/v1", v1()).merge(internal());\n', 'fn v1() -> Router { Router::new().route("/orders", get(list)) }\nfn internal() -> Router {\n    let v1 = Router::new().route("/stats", get(show));\n    Router::new().nest("/internal", v1)\n}\n'), ["GET /internal/stats", "GET /v1/orders"], [], ""),
    "a router of a package that goes on under its name": (axum('    let routes = kit::router();\n    let routes = routes.route("/orders", get(list));\n    let app = routes;\n'), [], ["GET /orders"], ""),
    "two routers in one argument": (axum('    let app = Router::new().nest("/api", orders::router().merge(users::router()));\n', orders="/orders", users="/users"), ["GET /api/orders", "GET /api/users"], [], ""),
    # Rust: what the frameworks do
    "a slash at the end below an address": (axum('    let app = Router::new().nest("/api", orders::router()).nest("/v1/", users::router());\n', orders="/orders/", users="/"), ["GET /api/orders/", "GET /v1/"], [], ""),
    "a slash at the end of an address": (axum('    let app = Router::new().nest("/v1", Router::new().nest("/api/", Router::new().route("/", get(list)).route("/orders", get(list))));\n'), ["GET /v1/api/", "GET /v1/api/orders"], [], ""),
    "Actix's guards": (actix('web::scope("/v1").route("/orders", web::route().guard(guard::Get()).to(list)).service(web::resource("/users").guard(guard::Post()).to(add)).route("/all", web::route().guard(guard::Not(guard::Get())).to(list))'), ["ALL /v1/all", "GET /v1/orders", "POST /v1/users"], [], ""),
    "Rocket's functions called like what makes something": (
        {"Cargo.toml": '[package]\nname = "shop"\n', "src/main.rs": '#[macro_use] extern crate rocket;\nmod orders;\n#[launch]\nfn rocket() -> _ { rocket::build().mount("/orders", routes![orders::new, orders::delete]) }\n',
         "src/orders.rs": '#[post("/")]\npub fn new() -> String { String::new() }\n#[delete("/<id>")]\npub fn delete(id: i32) -> String { String::new() }\n'}, ["DELETE /orders/<id>", "POST /orders"], [], ""),
    "Actix's list of addresses": (actix('web::resource(["/a", "/b"]).route(web::get().to(list))'), ["GET /a", "GET /b"], [], ""),
}


@pytest.mark.parametrize("case", CASES)
def test_a_route_of_go_or_rust_has_the_address_that_answers_or_a_mark(tmp_path, case):
    files, certain, marked, said = CASES[case]
    found = routes(tmp_path, files)
    assert found[:2] == (certain, marked) and said in found[2] and (bool(said) or marked or not found[2])


def test_the_router_of_a_project_names_no_call_that_it_hands_on(tmp_path):
    """The `Mount` of an own type calls that of the package, and what is hung up there stands where the project calls the own one."""
    own = 'package web\nimport "github.com/go-chi/chi/v5"\ntype Router struct{ chi chi.Router }\nfunc (r *Router) Mount(pattern string, sub *Router) { r.chi.With(first).Mount(pattern, sub.chi) }\n'
    assert "hung up" not in routes(tmp_path, chi('\tr.Get("/orders", list)\n', web_web=own))[2]


def test_a_route_that_axum_takes_with_its_description_is_read(tmp_path):
    files = axum('    let app = ApiRouter::new().api_route("/orders", get_with(list, about)).route_with_tsr("/users", get(show));\n')
    certain, marked, gaps = routes(tmp_path, files)
    assert sorted(certain + marked) == ["GET /orders", "GET /users"] and "Not every route" not in gaps
