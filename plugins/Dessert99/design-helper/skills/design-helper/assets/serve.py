import hashlib, http.server, io, os, pathlib, shutil, sys, time
D = os.path.dirname(os.path.abspath(__file__))
IDLE = 1800            # the server stops this long after the last request, once a person's browser opened it
UNOPENED = 4 * 3600    # and this long after starting when no person's browser ever opened it
KEEP = 7 * 86400       # sheet folders nobody opened or edited for this long are removed when a server starts
SEEN = '.last-seen'    # touched on requests, so an open sheet counts as in use
started = seen = time.monotonic()
touched = float('-inf')
opened = False         # a non-headless browser has requested something
VARIANT_FILES = {'.html', '.css', '.js', '.json'}

class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=D, **k)
    def setup(self):
        super().setup()
        self.connection.settimeout(5)
    def parse_request(self):
        global seen, opened
        ok = super().parse_request()
        if ok:
            seen = time.monotonic()
            mark_seen()
            # 실제 브라우저에서 페이지를 열면 유휴 시간 기준으로 서버를 끈다. 파일은 남는다.
            agent = self.headers.get('User-Agent', '')
            if 'Mozilla' in agent and 'Headless' not in agent: opened = True
        return ok
    def end_headers(self):
        # Never answer a reload from cache: If-Modified-Since has 1s resolution and would
        # serve a stale sheet after two edits within the same second.
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def send_head(self):
        if self.path.split('?', 1)[0] != '/sheet.html':
            return super().send_head()
        try:
            body = pathlib.Path(D, 'sheet.html').read_bytes()
            digest = hashlib.sha256(body)
            # Hash the variant files too (a.html, data.js, CSS), so editing a variant without
            # touching the sheet still gives the sheet a new revision.
            for part in sorted(pathlib.Path(D).rglob('*')):
                if part.suffix not in VARIANT_FILES or part.name == 'sheet.html': continue
                digest.update(str(part.relative_to(D)).encode())
                digest.update(b'\0')
                digest.update(part.read_bytes())
        except OSError:
            self.send_error(503, 'Service Unavailable', 'Cannot read the sheet.')
            return None
        revision = digest.hexdigest()
        # GET and HEAD carry the same revision: the body embeds it, the ETag repeats it.
        meta = f'<meta name="dh-revision" content="{revision}">'.encode()
        body = body.replace(b'<!-- dh:revision -->', meta, 1)
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('ETag', f'"{revision}"')
        self.end_headers()
        return io.BytesIO(body)
    def log_message(self, *a): pass

def mark_seen():
    """Record that the sheet is in use, at most once a minute."""
    global touched
    now = time.monotonic()
    if now - touched < 60: return
    touched = now
    try: pathlib.Path(D, SEEN).touch()
    except OSError: pass

def sweep(parent, now=None):
    """Remove the other sheet folders in parent that nobody opened or edited for KEEP seconds."""
    now = time.time() if now is None else now
    for folder in pathlib.Path(parent).iterdir():
        if not folder.is_dir() or folder.resolve() == pathlib.Path(D).resolve(): continue
        sheet = folder / 'sheet.html'
        # Only folders this skill made: a sheet and its server side by side.
        if not sheet.is_file() or not (folder / 'serve.py').is_file(): continue
        stamps = [p.stat().st_mtime for p in (sheet, folder / SEEN) if p.exists()]
        if now - max(stamps) >= KEEP:
            shutil.rmtree(folder, ignore_errors=True)

def main():
    server = http.server.HTTPServer(('127.0.0.1', int(sys.argv[1])), H)
    server.timeout = 1
    parent = pathlib.Path(D).parent
    # Sweep only inside the sheet store, never next to a copy that runs anywhere else.
    if parent.name == 'sheets' and parent.parent.name == '.design-helper':
        sweep(parent)
    mark_seen()
    try:
        while True:
            now = time.monotonic()
            if opened and now - seen >= IDLE: break
            if not opened and now - started >= UNOPENED: break
            server.handle_request()
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
