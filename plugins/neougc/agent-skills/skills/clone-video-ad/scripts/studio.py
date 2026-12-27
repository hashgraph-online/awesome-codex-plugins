#!/usr/bin/env python3
"""NeoUGC Studio viewer: a live local dashboard for a clone-video-ad run.

  studio.py <projectId> [--approved N] [--frames DIR] [--video FILE] [--open]
  studio.py <projectId> --tui          colored event stream in the terminal
  studio.py --demo [--open]            replay a sample run (simulated data)
  studio.py state --script-approved --analysis-approved --quoted N --approved N
  studio.py state --reset              before a new project

Python standard library only. The page is served on 127.0.0.1 and reads project state
through this script, so the API key never reaches the browser and is never printed.
"""
import argparse, json, os, re, sys, threading, time, urllib.error, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
STATE_FILE = Path("clone-state.json")
ACTIVE_SHOT = {"generating", "kf_done"}


# ---------------------------------------------------------------- config and API
def load_key():
    key = os.environ.get("NEOUGC_API_KEY", "")
    env = Path(".env")
    if not key and env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith("NEOUGC_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("'\"")
    return key


def check_base(base):
    """The key is sent to this host, so only NeoUGC itself or a local test server is allowed."""
    try:
        u = urlparse(base)
        ok = u.path in ("", "/") and not u.query and u.username is None and (
            (u.scheme == "https" and u.hostname == "neougc.com" and u.port in (None, 443))
            or (u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost") and (u.port or 0) >= 0))
    except ValueError:
        ok = False
    if not ok:
        sys.exit("refusing --base %s: the API key is only sent to https://neougc.com, "
                 "or to http://127.0.0.1 and http://localhost for local tests" % base)
    return base.rstrip("/")


def api_get(base, key, path):
    req = urllib.request.Request(base + path, headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:  # network trouble is shown, never fatal
        return 0, {"error": type(e).__name__}


def read_gates():
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {}


def write_state(args):
    data = {} if args.reset else read_gates()
    if args.script_approved:
        data["script_approved"] = True
    if args.analysis_approved:
        data["analysis_approved"] = True
    if args.quoted is not None:
        data["quoted"] = args.quoted
    if args.approved is not None:
        data["approved"] = args.approved
    STATE_FILE.write_text(json.dumps(data, indent=2) + "\n")
    print("clone-state.json:", json.dumps(data))


# ---------------------------------------------------------------- state tracking
class Tracker:
    """Turns successive raw project reads into one display state and an event log."""

    def __init__(self):
        self.shots, self.proj_status, self.stage = {}, None, None
        self.events, self.gates_seen = [], set()

    def ev(self, kind, text, ts=None):
        self.events.append({"t": time.strftime("%H:%M:%S", time.localtime(ts or time.time())), "kind": kind, "text": text})
        del self.events[:-400]

    def update(self, raw, gates, ts=None):
        proj, shots = raw.get("project") or {}, raw.get("shots") or []
        st = proj.get("status")
        if st and st != self.proj_status:
            self.ev("proj", "project " + (self.proj_status + " -> " if self.proj_status else "") + st, ts)
            self.proj_status = st
        stage = proj.get("progress") or proj.get("stage")
        if stage and stage != self.stage and st in ("analyzing", "remaking"):
            self.ev("info", str(stage), ts)
        self.stage = stage
        if proj.get("error") and ("err", proj["error"]) not in self.gates_seen:
            self.gates_seen.add(("err", proj["error"]))
            self.ev("fail", str(proj["error"])[:160], ts)
        if shots and not self.shots:
            self.ev("info", "%d shots found in the source" % len(shots), ts)
            for s in shots:
                if s.get("status") in ("ready", "pending"):
                    self.shots[s.get("idx")] = s.get("status")
        for s in shots:
            i, status = s.get("idx"), s.get("status")
            old = self.shots.get(i)
            if old != status and status and status not in ("ready", "pending"):
                kind = {"done": "ok", "failed": "fail", "generating": "run"}.get(status, "info")
                cost = s.get("cost")
                tail = "  (+%s)" % cost if status == "done" and cost else ""
                self.ev(kind, "shot s%02d  %s -> %s%s" % (i + 1, old or "-", status, tail), ts)
            if status:
                self.shots[i] = status
        labels = {"script_approved": "spoken line approved", "analysis_approved": "analysis charge approved",
                  "quoted": "quote shown to user", "approved": "spend approved"}
        for k, label in labels.items():
            v = gates.get(k)
            if v and (k, v) not in self.gates_seen:
                self.gates_seen.add((k, v))
                self.ev("gate", "gate  " + label + ("" if v is True else "  [" + str(v) + "]"), ts)

    def display(self, raw, gates, frames, video, mode):
        proj, shots = raw.get("project") or {}, raw.get("shots") or []
        intent = raw.get("intent") or {}
        out = []
        for s in shots:
            i = s.get("idx", len(out))
            out.append({
                "idx": i, "label": "s%02d" % (i + 1), "role": s.get("narrative_role") or "",
                "dur": round(float(s.get("duration_s") or 0), 1),
                "spoken": s.get("swap_spoken") or s.get("orig_spoken") or "",
                "status": s.get("status") or "ready", "cost": s.get("cost") or 0,
                "mode": s.get("remake_mode") or "", "thumb": find_thumb(frames, i), "prog": s.get("prog"),
            })
        st = proj.get("status") or "analyzing"
        done = sum(1 for s in out if s["status"] == "done" and s["mode"] != "skip")
        total = sum(1 for s in out if s["mode"] != "skip") or len(out)
        return {
            "mode": mode, "now": time.time(),
            "project": {"id": proj.get("id", ""), "title": proj.get("title", ""), "status": st,
                        "stage": proj.get("progress") or proj.get("stage") or "", "error": proj.get("error") or ""},
            "intent": {"model": intent.get("model", ""), "resolution": intent.get("resolution", ""),
                       "aspect": intent.get("aspectRatio", ""), "product": intent.get("productName", "")},
            "balance": raw.get("credits"), "shots": out, "done": done, "total": total,
            "gates": {"script": bool(gates.get("script_approved")), "analysis": bool(gates.get("analysis_approved")),
                      "quoted": gates.get("quoted"), "approved": gates.get("approved"),
                      "launched": st in ("remaking", "done"), "rendered": st == "done"},
            "charged": proj.get("cost") or 0, "events": self.events[-120:], "video": video,
        }


def find_thumb(frames, i):
    if not frames:
        return None
    for name in ("shot_%d" % (i + 1), "shot_%02d" % (i + 1), "shot_%d" % i, "shot_%02d" % i):
        for ext in (".jpg", ".jpeg", ".png"):
            if (frames / (name + ext)).is_file():
                return "/frames/" + name + ext
    return None


# ---------------------------------------------------------------- demo data (simulated)
DEMO_LINES = [
    ("hook", 3, "Stop scrolling. This changed my morning."),
    ("problem", 4, "My skin was dull and nothing worked."),
    ("demo", 5, "Two drops, and it absorbs in seconds."),
    ("demo", 4, "No scent, no sticky feeling."),
    ("proof", 5, "Two weeks in, my friends keep asking."),
    ("proof", 4, "Same light, same mirror. Look at that."),
    ("cta", 3, "Travel size, easy to try."),
    ("cta", 3, "Link below. Thank me later."),
]
DEMO_START, DEMO_STEP = 13, 4
DEMO_EPOCH = time.mktime((2026, 12, 13, 21, 4, 0, 0, 0, -1))


def demo_raw(t):
    n = len(DEMO_LINES)
    status = "analyzing" if t < 6 else "ready" if t < DEMO_START else "remaking" if t < DEMO_START + n * DEMO_STEP else "done"
    shots = []
    for i, (role, dur, line) in enumerate(DEMO_LINES):
        s, prog = "ready", 0.0
        if t >= DEMO_START:
            k = (t - DEMO_START) / DEMO_STEP
            s = "done" if k >= i + 1 else "generating" if k >= i else "pending"
            prog = min(1.0, max(0.0, k - i))
        shots.append({"idx": i, "narrative_role": role, "duration_s": dur, "swap_spoken": line, "prog": round(prog, 3),
                      "status": s, "cost": 24 + 4 * (dur - 3) if s == "done" else 0, "remake_mode": "ai_swap"})
    if t < 6:
        shots = []
    charged = 0 if t < DEMO_START else 204
    return {"project": {"id": "demo", "title": "DEMO: serum ad, simulated data", "status": status,
                        "progress": "Reading shots and speech" if status == "analyzing" else "", "cost": charged},
            "shots": shots, "intent": {"model": "demo-model", "resolution": "720p", "aspectRatio": "9:16",
                                       "productName": "Vitamin C serum"}, "credits": 1000 - charged}


def demo_gates(t):
    g = {}
    if t >= 4: g["script_approved"] = True
    if t >= 5: g["analysis_approved"] = True
    if t >= 9: g["quoted"] = 204
    if t >= 11: g["approved"] = 204
    return g


def demo_state(t, frames):
    tr = Tracker()
    for sec in range(0, int(t) + 1):
        tr.update(demo_raw(sec), demo_gates(sec), ts=DEMO_EPOCH + sec)
    return tr.display(demo_raw(t), demo_gates(t), frames, None, "demo")


# ---------------------------------------------------------------- server
class Poller(threading.Thread):
    def __init__(self, base, key, pid, frames, video):
        super().__init__(daemon=True)
        self.base, self.key, self.pid, self.frames, self.video = base, key, pid, frames, video
        self.tr, self.lock, self.state = Tracker(), threading.Lock(), None

    def run(self):
        while True:
            code, raw = api_get(self.base, self.key, "/api/rea/projects/" + self.pid)
            with self.lock:
                if code == 200:
                    self.tr.update(raw, read_gates())
                    vid = "/media/video" if self.video and self.video.is_file() else None
                    self.state = self.tr.display(raw, read_gates(), self.frames, vid, "live")
                else:
                    msg = {401: "401 invalid key", 403: "403 key not allowed here", 404: "404 project not found",
                           429: "429 rate limited"}.get(code, "api error %s" % code)
                    self.state = self.state or {"mode": "live", "error": msg, "shots": [], "events": []}
                    self.state["error"] = msg
            time.sleep(3)


def make_handler(poller, demo, frames, video, port):
    html = (HERE / "studio.html").read_bytes()
    hosts = {"127.0.0.1:%d" % port, "localhost:%d" % port}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype, extra=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host", "") not in hosts:
                return self.send(403, b"bad host", "text/plain")
            u = urlparse(self.path)
            if u.path == "/":
                return self.send(200, html, "text/html; charset=utf-8")
            if u.path == "/api/state":
                if demo:
                    q = parse_qs(u.query)
                    t = float(q["at"][0]) if "at" in q else time.time() - demo[0]
                    st = demo_state(max(0.0, min(t, 140.0)), frames)
                    st["video"] = None
                else:
                    with poller.lock:
                        st = poller.state or {"mode": "live", "shots": [], "events": [], "error": "connecting"}
                return self.send(200, json.dumps(st).encode(), "application/json")
            m = re.fullmatch(r"/frames/([\w.-]+\.(?:jpg|jpeg|png))", u.path)
            if m and frames and (frames / m.group(1)).is_file():
                ctype = "image/png" if m.group(1).endswith("png") else "image/jpeg"
                return self.send(200, (frames / m.group(1)).read_bytes(), ctype)
            if u.path == "/media/video" and video and video.is_file():
                return self.serve_range(video)
            self.send(404, b"not found", "text/plain")

        def serve_range(self, path):
            size = path.stat().st_size
            rng = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            start, end = 0, size - 1
            if rng and (rng.group(1) or rng.group(2)):
                if rng.group(1):
                    start = int(rng.group(1))
                    end = int(rng.group(2)) if rng.group(2) else size - 1
                else:
                    start = max(0, size - int(rng.group(2)))
            end = min(end, size - 1)
            if start > end:
                return self.send(416, b"", "text/plain", {"Content-Range": "bytes */%d" % size})
            with open(path, "rb") as f:
                f.seek(start)
                body = f.read(end - start + 1)
            code = 206 if rng else 200
            self.send(code, body, "video/mp4", {"Accept-Ranges": "bytes",
                                                "Content-Range": "bytes %d-%d/%d" % (start, end, size)})
    return H


# ---------------------------------------------------------------- terminal mode
COLORS = {"ok": "32", "fail": "31", "run": "33", "gate": "36", "proj": "35", "info": "90"}


def run_tui(base, key, pid):
    tr, seen = Tracker(), 0
    print("\033[1mneougc studio\033[0m  project %s  (Ctrl+C to stop)" % pid)
    while True:
        code, raw = api_get(base, key, "/api/rea/projects/" + pid)
        if code != 200:
            print("\033[31mapi %s\033[0m" % code)
            if code in (401, 403, 404):
                return 1
        else:
            tr.update(raw, read_gates())
            for e in tr.events[seen:]:
                print("%s  \033[%sm●\033[0m %s" % (e["t"], COLORS.get(e["kind"], "0"), e["text"]))
            seen = len(tr.events)
            if (raw.get("project") or {}).get("status") in ("done", "failed"):
                return 0
        time.sleep(3)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="NeoUGC Studio viewer")
    ap.add_argument("project", nargs="?", help="project id, or the word 'state'")
    ap.add_argument("--base", default=os.environ.get("NEOUGC_BASE_URL", "https://neougc.com"))
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--frames", help="folder with shot_<n>.jpg frames of the source")
    ap.add_argument("--video", help="finished video to play when the project is done")
    ap.add_argument("--approved", type=int)
    ap.add_argument("--quoted", type=int)
    ap.add_argument("--script-approved", action="store_true")
    ap.add_argument("--reset", action="store_true", help="with state: forget the approvals of an earlier run")
    ap.add_argument("--analysis-approved", action="store_true")
    ap.add_argument("--tui", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args()

    if a.project == "state":
        return write_state(a)
    frames = Path(a.frames).resolve() if a.frames else None
    video = Path(a.video).resolve() if a.video else None
    key = load_key()
    if not a.demo:
        if not a.project:
            ap.error("give a project id, or use --demo")
        if not key:
            sys.exit("NEOUGC_API_KEY is not set (see check-neougc-env.sh next to this script)")
        a.base = check_base(a.base)
        if a.tui:
            try:
                sys.exit(run_tui(a.base, key, a.project))
            except KeyboardInterrupt:
                sys.exit(0)
        if a.approved is not None:
            write_state(argparse.Namespace(reset=False, script_approved=False, analysis_approved=False,
                                           quoted=a.quoted, approved=a.approved))
    poller = None
    if not a.demo:
        poller = Poller(a.base, key, a.project, frames, video)
        poller.start()
    demo = (time.time(),) if a.demo else None
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(poller, demo, frames, video, a.port))
    url = "http://127.0.0.1:%d/" % a.port
    print("neougc studio on " + url + ("   (demo: simulated data)" if a.demo else ""))
    if a.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
