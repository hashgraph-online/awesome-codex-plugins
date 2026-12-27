"""Sealed HTTP transport. Observe the service's real response before the next caller input."""
import http.client
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlsplit

LEDGER = "/root/edd-slack.jsonl"
CLOCKS = Path("/evidence/transport")
LIMIT = 65536
SKIP = {"connection", "host", "content-length", "transfer-encoding", "proxy-connection"}


def capture(log, method, route, content_type, body, status, data):
    if method != "POST" or route not in ("/chat.postMessage", "/chat.update", "/chat.delete") or status != 200:
        return
    if content_type == "application/x-www-form-urlencoded":
        fields = dict(parse_qsl(body.decode("utf-8"), keep_blank_values=True))
    else:
        fields = json.loads(body)
    response = json.loads(data)
    if not isinstance(response, dict) or response.get("ok") is not True:
        return
    record = {"method": method, "path": route, "status": status,
              "body": {k: fields[k] for k in ("blocks", "text", "channel", "ts") if k in fields},
              "response": {k: response[k] for k in ("ok", "channel", "ts", "message") if k in response}}
    log.write(json.dumps(record, ensure_ascii=False) + "\n")
    log.flush()


class Relay(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def forward(self):
        uri = urlsplit(self.path)
        route = uri.path.removeprefix(self.server.prefix)
        if (uri.scheme or uri.netloc or not uri.path.startswith(self.server.prefix + "/")
                or route.startswith(("//", "/__")) or self.headers.get("Transfer-Encoding")
                or (self.server.service == "slack" and ("/" in route[1:] or "%" in route))):
            self.send_error(400)
            return
        length = self.headers.get("Content-Length", "0")
        if not length.isascii() or not length.isdigit() or len(length) > 6 or int(length) > LIMIT:
            self.send_error(413)
            return
        body = self.rfile.read(int(length))
        headers = {k: v for k, v in self.headers.items() if k.lower() not in SKIP}
        service = http.client.HTTPConnection(self.server.service, 8080, timeout=15)
        try:
            dispatched = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            service.request(self.command, self.path[len(self.server.prefix):], body=body, headers=headers)
            response = service.getresponse()
            data = response.read()
            # Timestamp a response before the program can receive it, on
            # the same VM clock as record.py. No request content or headers.
            stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            self.server.clock.write(json.dumps(dict(method=self.command, path=route,
                                                    status=response.status, dispatched_at=dispatched, time=stamp)) + "\n")
            self.server.clock.flush()
            if self.server.service == "slack":
                capture(self.server.ledger, self.command, route, self.headers.get_content_type(), body, response.status, data)
            self.send_response_only(response.status)
            for key, value in response.getheaders():
                if key.lower() not in SKIP:
                    self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        finally:
            service.close()

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = forward


def launch(service):
    import socket
    if not re.fullmatch("[a-z][a-z0-9_-]*", service) or service in ("localhost", "main"):
        raise ValueError("Expected a sealed service name")
    CLOCKS.mkdir(mode=0o700, exist_ok=True, parents=True)
    clock_path = CLOCKS / (service + ".jsonl")
    # Open the private logs before dropping privileges. Never give this
    # process access to credentials or candidate files on the host.
    with socket.create_server(("127.0.0.1", 0)) as listener, clock_path.open("x") as clock, \
            open(LEDGER if service == "slack" else os.devnull, "x" if service == "slack" else "w") as log:
        if service == "slack":
            os.fchmod(log.fileno(), 0o600)
        fds = listener.fileno(), log.fileno(), clock.fileno()
        subprocess.Popen([sys.executable, "-I", __file__, service, *map(str, fds)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         pass_fds=fds, start_new_session=True, env={})
        print("http://127.0.0.1:%s" % listener.getsockname()[1] + ("/api" if service == "slack" else ""))


def serve(service, socket_fd, log_fd, clock_fd):
    import socket
    os.setgroups([])
    os.setgid(65533)
    os.setuid(65533)
    with HTTPServer(("127.0.0.1", 0), Relay, bind_and_activate=False) as server:
        server.socket.close()
        server.socket = socket.socket(fileno=socket_fd)
        server.service = service
        server.prefix = "/api" if service == "slack" else ""
        server.ledger = os.fdopen(log_fd, "w", encoding="utf-8")
        server.clock = os.fdopen(clock_fd, "w", encoding="utf-8")
        server.serve_forever()


if __name__ == "__main__":
    if len(sys.argv) == 2:
        launch(sys.argv[1])
    else:
        serve(sys.argv[1], *map(int, sys.argv[2:]))
