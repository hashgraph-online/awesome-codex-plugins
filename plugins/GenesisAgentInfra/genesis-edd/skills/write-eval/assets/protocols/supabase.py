"""Never emulate successful SQL execution in an offline HTTP fixture."""


def respond(service, route, request):
    return 501, {"error": "This service requires an isolated Supabase Postgres sandbox on the hosted runner."}, {}
