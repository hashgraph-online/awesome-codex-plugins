"""The offline HTTP kit has no Documenso application or document store."""


def respond(service, route, request):
    return 501, {"detail":"This provider requires an isolated Documenso application in the hosted runner."}, {}
