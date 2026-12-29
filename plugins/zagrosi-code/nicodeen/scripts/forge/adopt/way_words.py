"""List what a program does with a router that hangs it nowhere, by the words of the frameworks and servers that these four languages use.

`Uses` lets a router pass only where one of these words stands. A method or a function that is missing here marks the router's routes, and nothing worse."""

from __future__ import annotations

from ..security import route_files as _route_files

VERBS = "get post put patch delete head options trace"
KEEPS = frozenset("fetch handle handler callback routes middleware router wsgi_app asgi_app urls BuildMux RouterGroup".split())  # The router as a function, or what it gives another one to hang up.
BEGUN = frozenset("listen start ready inject request server compile fetch handle handler callback".split())  # How a script starts one, asks it something or hands it on to what does.
LATER = frozenset("then catch finally bind call apply".split())  # What a script does with it at another time, or in another way.

SAME = {  # The methods that give the router itself back,
    "script": frozenset(f"{VERBS} {' '.join(_route_files.METHODS)} use route on openapi guard group param set enable disable mount onError notFound addHook decorate decorateRequest decorateReply derive resolve state "
                        "setErrorHandler setNotFoundHandler setValidatorCompiler setSerializerCompiler addSchema withTypeProvider engine register onBeforeHandle onAfterHandle onRequest onStart onStop model macro "
                        "trace".split()),
    ".go": frozenset("Use Bind BindFunc Unbind StrictSlash SkipClean UseEncodedPath".split()), ".py": frozenset()}
OTHER = {  # and those that give something else, or only tell of the router.
    "script": frozenset(("listen close ready inject request log address addresses locals server emit once off after printRoutes hasRoute getSchema addContentTypeParser swagger errorHandler path mountpath enabled "
                         "disabled authenticate authorize db prisma redis mongo pg jwt config httpErrors io start initialize auth ext events render context env keys proxy silent stack allowedMethods redirect url name showRoutes getOpenAPIDocument getOpenAPI31Document openAPIRegistry doc doc31 compile stop headers").split()),
    ".go": frozenset(("Handle HandleFunc Handler HandlerFunc Method MethodFunc Methods Match Any All Add Group Party Route Mount With PathPrefix Path Host Queries Headers Name NotFound MethodNotAllowed NoRoute NoMethod "
                      "Static StaticFS StaticFile ServeFiles File Run RunTLS RunListener RunUnix Start StartTLS StartServer StartAutoTLS Listen ListenTLS Listener Shutdown ShutdownWithContext Close LoadHTMLGlob LoadHTMLFiles "
                      "SetHTMLTemplate BeforeRouting AfterRouting Combo PathGroup SetTrustedProxies SetFuncMap HTTPErrorHandler Validator Binder Renderer Logger Debug Server Routes Pre Walk Test Hooks HasRoute").split())
    | {form(verb) for verb in VERBS.upper().split() for form in (str, str.title)},
    ".py": frozenset((f"{VERBS} route api_route websocket websocket_route run config logger state app_context test_client test_request_context test_cli_runner cli extensions jinja_env url_map url_for view_functions on_event "
                      "middleware middlewares add_middleware exception_handler add_exception_handler include_router mount host register register_blueprint blueprint add_url_rule add_api_route add_api_websocket_route "
                      "add_websocket_route add_resource add_namespace namespace add_route add_routes add_view add_get add_post add_put add_patch add_delete add_head add_options add_router add_event_handler add_subapp "
                      "add_static add_task before_request after_request before_first_request before_app_request after_app_request teardown_appcontext teardown_request context_processor app_context_processor errorhandler "
                      "app_errorhandler register_error_handler template_filter template_global app_template_filter dependency_overrides openapi openapi_schema on_startup on_shutdown on_cleanup cleanup_ctx static "
                      "secret_key testing debug name title version description json json_encoder lifespan record record_once url_path_for init_app model schema_model parser expect doc root_path instance_path "
                      "static_folder create_response register_listener register_middleware listener ctx frontend payload abort").split())}

ASKS = frozenset("typeof not if elif while assert".split())  # What stands in front of a value and only asks about it,
CONTROLS = frozenset("if while switch for".split())  # or in front of brackets around it.
STARTS = frozenset("createServer createSecureServer ListenAndServe ListenAndServeTLS Serve ServeTLS NewServer NewUnstartedServer run_simple make_server WSGIServer TestClient".split())  # What serves a router,
SERVES = frozenset("Server serve fire run run_app Run".split())  # also under an address, if it is given one.
HANDLES = frozenset("Handle HandleFunc Handler HandlerFunc".split())  # In Go these leave the address of a request as it is.
WRAPS = frozenset("Then ThenFunc".split())  # and these of a chain give a handler that has it: `standard.Then(router)`.
TOLD = frozenset("print isinstance hasattr id repr str type len log info debug warn error init_app applyMiddleware add_middleware Api CORS SocketIO Admin Swagger Limiter ExpressAdapter FastifyAdapter useExpressServer useKoaServer NestedSimpleRouter NestedDefaultRouter".split())  # What is given a router and stands beside it, or on it.
