"""Offline HTTP fixtures do not contain a document processor."""


def respond(service, route, request):
    return 501, {"detail":"This provider requires the hosted Unstructured parser sandbox."}, {}
