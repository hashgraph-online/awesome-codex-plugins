"""The servers that `design compare --serve` starts in a copy of each version: what the copies get, how a server is known, and what stays once it ends."""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import pytest

from design_support import FORGE, MAP, compare, held, server  # noqa: F401
from forge_test_helpers import SCRIPT, git_out
from test_design_compare import FILES, WIDE, commit, says, write

SERVERS = FORGE.version_servers
# Works as the tools of a real project do: it builds, patches a package, writes its own settings, asks Git for the commit, names the server its data comes from, and takes a while to start.
SERVE = """import http.server, pathlib, subprocess, sys, time
here, port, data = pathlib.Path.cwd(), int(sys.argv[1]), sys.argv[2]
owner = (here / ".env").read_text()
for name in ("built.txt", ".env", "node_modules/kit/kit.js"):
    (here / name).write_text("written by the command")
subprocess.run(["git", "rev-parse", "HEAD"], check=True, stdout=subprocess.DEVNULL)
print(f"Data from {data}", flush=True)
time.sleep(1)
class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        page = {"/": "index.html", "/our%20team": "team.html"}.get(self.path)
        body = (here / page).read_text().replace("{{owner}}", owner) if page else ""
        self.send_response(200 if page else 404); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body.encode())
    def log_message(self, *_): pass
print(f"Shop at http://localhost:{port}/", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), Shop).serve_forever()
"""
PAGE = "<!doctype html><title>Shop</title><h1>Shop of {{owner}}</h1><a href='/our team'>Team</a>"
RED = PAGE.replace("<h1>", "<h1 style='color:#c00'>")


def kept(folder):
    """Every file of a project but Git's own, with what is in it."""
    return {path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8") for path in folder.rglob("*") if path.is_file() and ".git" not in path.relative_to(folder).parts}


@pytest.fixture
def shop(tmp_path):
    shop = write(tmp_path / "shop", {"serve.py": SERVE, "index.html": PAGE, "team.html": "<!doctype html><title>Team</title><h1>Team</h1>", ".gitignore": ".env\nnode_modules\ngenerated\n"})
    git_out(shop, "init", "-q", "-b", "main")
    commit(shop)
    return write(shop, {".env": "Ada", "node_modules/kit/kit.js": "as it was installed", "index.html": RED})


def test_a_server_runs_in_a_copy_of_each_version_and_leaves_the_project_as_it_is(shop, compare):
    before, key = kept(shop), "k7" * 12
    with server(lambda _: "[]") as data:
        code, got = compare(shop, "--serve", f'"{sys.executable}" serve.py {{port}} {data} --token={key}', *WIDE)
    assert "serve.py {port}" in compare.told and key not in compare.told
    assert (code, got["changed"], got["same"], got["notes"]) == (0, ["/"], ["/our%20team"], [])
    assert says(got) == [(["/"], "h1 “Shop of Ada”: color #000000 → #cc0000")]
    assert kept(shop) == before


def serves(shop, command):
    """Has another command from the start of the branch on, so that both versions run it."""
    write(shop, {"serve.py": command, "index.html": PAGE})
    commit(shop)
    write(shop, {"index.html": RED})


def test_a_command_that_fails_is_told_as_the_servers_fault_with_its_own_words(shop, compare):
    serves(shop, "print('No table of prices\\nAsk Ada'); raise SystemExit(3)")
    code, data = compare(shop, "--serve", f'"{sys.executable}" serve.py', *WIDE)
    assert code == 126 and re.search(r"ended with code 3 in a copy of (the old|this) version\. Both copies may have asked for the same port: write \{port\} in the command", data["error"]), data
    assert data["error"].endswith("It said:\nNo table of prices\nAsk Ada")


def test_where_every_page_fails_nothing_was_compared_and_what_the_copies_lack_is_named(shop, compare):
    write(shop, {"generated/prices.json": "{}"})
    serves(shop, SERVE.replace("200 if page else 404", "200 if (here / 'generated').exists() else 500"))
    code, data = compare(shop, "--serve", f'"{sys.executable}" serve.py {{port}} here', "/", *WIDE)
    assert code == 126 and data["error"].startswith("Nothing was compared: / cannot be opened in either version: the server answers 5"), data
    assert data["error"].endswith(" Neither copy has generated/, which Git ignores.")


def test_a_page_that_misses_a_file_git_ignores_is_not_compared(shop, compare):
    page = PAGE.replace("<h1>", "<link rel=stylesheet href=/app.css><h1>")
    write(shop, {".gitignore": ".env\nnode_modules\n*.css\n", "index.html": page, "static/app.css": "h1{color:#00c}"})
    commit(shop)
    write(shop, {"index.html": page.replace("<h1>", "<h1 style='color:#c00'>")})
    code, data = compare(shop, "--before", "HEAD", "--serve", f'"{sys.executable}" serve.py {{port}} here', *WIDE)
    assert (code, data["same"], data["blocked"]) == (1, ["/our%20team"], {
        "/": "loads static/app.css, which Git ignores, so neither copy has it. Have the --serve command build it before it starts the server."}), data
    # Without a picture the rest of a page still looks like itself.
    page = PAGE.replace("<h1>", "<img src=/app.css alt=Map><h1>")
    write(shop, {"index.html": page})
    commit(shop)
    write(shop, {"index.html": page.replace("<h1>", "<h1 style='color:#c00'>")})
    code, data = compare(shop, "--before", "HEAD", "--serve", f'"{sys.executable}" serve.py {{port}} here', *WIDE)
    assert (code, says(data)) == (0, [(["/"], "h1 “Shop of Ada”: color #000000 → #cc0000")])
    assert data["notes"] == ["Left out of both copies, as Git ignores it, and so not compared: static/app.css."]


def test_a_style_sheet_that_neither_copy_has_is_never_passed_over(shop, compare):
    page = PAGE.replace("/our team", "/team.html").replace("<h1>", "<link rel=stylesheet href='/static/dist/app.css?v=3'><h1>")
    write(shop, {".gitignore": ".env\nnode_modules\nstatic/dist/\n", "index.html": page, "team.html": "<!doctype html><title>Team</title><link rel=stylesheet href=/gone.css><h1>Team</h1><img src=/map.png alt=Map>"})
    commit(shop)
    write(shop, {"src/app.scss": "h1 { color: red }", ".github/ci.yml": "on: push", ".eslintrc.js": "1", ".vitepress/theme/shop.css": "h1{color:red}", "tests/prices.html": "None", "views/a.py": "1", "views/b.py": "2", "views/c.py": "3", "views/d.py": "4"})
    code, data = compare(shop, "--before", "HEAD", "--serve", FILES, *WIDE)
    assert (code, data["same"], data["blocked"]) == (1, ["/team.html"], {
        "/": "loads static/dist/app.css, which Git ignores, so neither copy has it. Have the --serve command build it before it starts the server."}), data
    assert data["notes"] == [".vitepress/theme/shop.css, src/app.scss, views/a.py, views/b.py and 3 more changed, and only the server knows which screens show them. Name those screens, if they are not among the ones here.",
                             "Neither version has /gone.css and /map.png, which a page asks for."]


@pytest.mark.parametrize("asked, ignores, found", [
    ("/static/dist/app.css", "static/dist/", "static/dist/app.css"), ("/assets/app.css", "/web/public/assets", "web/public/assets/app.css"), ("/themes/shop/dist/app.js", "/dist/", "dist/app.js"), ("/app.min.js", "*.min.js", "app.min.js"),
    ("/static/app.css", "static/dist/", None), ("/app.css", "/web/app.css.map", None), ("/", "dist/", None)])
def test_a_file_that_was_never_built_here_is_known_by_what_git_ignores(tmp_path, asked, ignores, found):
    write(tmp_path, {".gitignore": f"{ignores}\n", "logs/.gitignore": "*\n!.gitignore\n", "web/public/robots.txt": "Come in", "static/map.svg": MAP, "web/themes/shop.css": RED})
    for repo in (tmp_path / "web/themes", tmp_path):  # Git answers nothing on what lies in a submodule.
        git_out(repo, "init", "-q", "-b", "main")
        commit(repo)
    assert SERVERS.LeftOut(tmp_path).unmade(asked) == found


CHART = """<!doctype html><meta name=viewport content="width=device-width"><title>Till</title><link rel=stylesheet href=styles.css><div class=app><aside>Menu</aside><main><h1>Till</h1><svg height=100 aria-label=Orders></svg><canvas height=40></canvas><img src=map.svg alt=Quay></main></div>
<script>fetch("rows.json").then(got => got.json()).then(rows => { const svg = document.querySelector("svg"), wide = document.querySelector("main").clientWidth; document.querySelector("canvas").width = wide;
  svg.innerHTML = `<path fill=none stroke=#246 d="M${rows.map((row, i) => `${i * wide / rows.length} ${100 - row * 6}`).join("L")}"/>`; });</script>"""


def test_what_a_server_gave_tells_a_drawing_that_only_has_other_room_from_one_that_changed(shop, compare):
    looks, menu, rows = ".app{display:flex}aside{width:%dpx;flex:none}main{flex:1;min-width:0}svg,canvas{display:block;width:100%%}", "aside “Menu”: width 120px → 160px, 120 → 160 px wide", "[3, 7, 4, 9]"
    write(shop, {"index.html": CHART, "styles.css": looks % 120, "rows.json": rows, "map.svg": MAP})
    commit(shop)
    write(shop, {"styles.css": looks % 160})
    for files, more in (({}, []), ({"rows.json": "[3, 7, 4, 1]"}, [f"{one}: drawn differently, 664 → 624 px wide" for one in ("svg “Orders”", "canvas")]),
                        ({"rows.json": rows, "map.svg": MAP.replace("#246", "#c33")}, ["canvas: drawn differently, 664 → 624 px wide", "img “Quay”: drawn differently"])):  # Nobody knows whether it is drawn there too.
        write(shop, files)
        code, data = compare(shop, "/", "--before", "HEAD", "--serve", FILES, *WIDE)
        assert (code, [text for _, text in says(data)]) == (0, [menu, *more]) and (more or any(line.startswith("svg “Orders”") for line in data["followed"])), data


# Pictures come by a redirect, from an address that names them after its question mark alone, out of a file of many, or through a script; and numbers come one by one.
WAYS = """import http.server, pathlib, sys
from urllib.parse import parse_qs, urlsplit
here = pathlib.Path.cwd()
class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        asked = urlsplit(self.path)
        if asked.path == "/photo": self.send_response(302); self.send_header("Location", "/quay.svg"); self.end_headers(); return
        file = here / (parse_qs(asked.query)["url"][0] if asked.path == "/image" else asked.path[1:] or "index.html")
        body = f"data\\n\\ndata: {file.read_text()}\\n\\n".encode() if file.name == "tide.txt" else file.read_bytes() if file.is_file() else b""
        kind = {".svg": "image/svg+xml", ".css": "text/css", ".txt": "text/event-stream"}.get(file.suffix, "text/html")
        self.send_response(200 if body else 404); self.send_header("Content-Type", kind); self.end_headers(); self.wfile.write(body)
    def log_message(self, *_): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Shop).serve_forever()
"""
GIVEN = """<!doctype html><meta name=viewport content="width=device-width"><title>Tide</title><link rel=stylesheet href=/styles.css><link rel=prefetch href=/next.html><div class=app><aside>Menu</aside><main><h1>Tide</h1><img src=/photo alt=Photo>
<img src="/image?url=crane.svg" alt=Crane><img src="/image?url=boat.svg" alt=Boat loading=lazy><img src="/image?url=rope.svg" alt=Rope><svg width=40 height=40 aria-label=Cart><use href=/icons.svg#cart /></svg><img id=fetched alt=Fetched><div class=bar></div></main></div>
<script>fetch("/fetched.svg").then(got => got.blob()).then(blob => { document.querySelector("#fetched").src = URL.createObjectURL(blob); }); new EventSource("/tide.txt").onmessage = event => { document.querySelector(".bar").style.width = `${event.data}%`; };</script>"""


def test_what_a_server_gave_is_known_however_it_came(shop, compare):
    looks, icons = ".app{display:flex}aside{width:%dpx;flex:none}main{flex:1;min-width:0}.bar{height:8px;background:#246}img{width:100px}", '<svg xmlns="http://www.w3.org/2000/svg"><symbol id="cart" viewBox="0 0 24 24"><path d="M3 4h3l3 11h9"/></symbol></svg>'
    pictures = {f"{name}.svg": MAP.replace("50", str(place)) for place, name in enumerate(("quay", "crane", "boat", "rope", "fetched"), 40)}
    write(shop, {"serve.py": WAYS, "index.html": GIVEN, "styles.css": looks % 120, "icons.svg": icons, "tide.txt": "40", "next.html": "<!doctype html>", **pictures})
    commit(shop)
    write(shop, {"styles.css": looks % 160})
    started = "/", "--before", "HEAD", "--serve", f'"{sys.executable}" serve.py {{port}}', *WIDE
    menu = "aside “Menu”: width 120px → 160px, 120 → 160 px wide"
    code, data = compare(shop, *started, "--meant", "aside")
    assert (code, [text for _, text in says(data)]) == (0, [menu]), data
    write(shop, {"icons.svg": icons.replace("11h9", "14h6"), "tide.txt": "70", **{name: pictures[name].replace("#246", "#c33") for name in ("quay.svg", "boat.svg", "fetched.svg")}})
    code, data = compare(shop, *started, "--meant", "aside")
    told = " ".join(text for _, text in says(data))
    assert code == 1 and all(name in told for name in ("“Photo”", "“Boat”", "“Fetched”", "“Cart”", "div.bar: width 40% → 70%")) and "Crane" not in told and "Rope" not in told, data


def test_what_nobody_can_compare_is_said(shop, compare):
    # A server by its other name is another site, whose pictures keep a script from reading what it drew.
    page = """<!doctype html><title>Till</title><link rel=stylesheet href=styles.css><div class=app><aside>Menu</aside><main><canvas width=600 height=200></canvas></main></div><script>fetch("rows.json").then(got => got.json()).then(rows => {
      const pen = document.querySelector("canvas").getContext("2d"), logo = new Image(); logo.onload = () => { pen.drawImage(logo, 0, 0, 40, 20); rows.forEach((row, i) => pen.fillRect(60 + i * 200, 0, 150, row)); };
      logo.src = `http://127.0.0.1:${location.port}/map.svg`; });</script>"""
    looks = ".app{display:flex}aside{width:%dpx;flex:none}main{flex:1;min-width:0}canvas{display:block;width:100%%}"
    write(shop, {"index.html": page, "styles.css": looks % 120, "rows.json": "[190, 60]", "map.svg": MAP})
    commit(shop)
    write(shop, {"styles.css": looks % 160})
    for rows, code, more in (("[190, 60]", 0, []), ("[60, 190]", 1, ["canvas: may show something else, which nobody could compare"])):
        write(shop, {"rows.json": rows})
        got, data = compare(shop, "/", "--before", "HEAD", "--serve", FILES, *WIDE, "--meant", "aside")
        assert got == code and [text for _, text in says(data)][:-1] == more, data


@pytest.mark.parametrize("asked, found", [
    ("/static/app.css", "shop/static/app.css"), ("/shop/static/app.css", "shop/static/app.css"), ("/under/shop/static/app.css", "shop/static/app.css"), ("/assets/main.js", "dist/assets/main.js"),
    ("/dist/assets/main.js", "dist/assets/main.js"), ("/", None), ("/api/prices", None), ("/assets/other.js", None)])
def test_a_file_that_was_left_out_is_known_by_what_a_page_asked_for(tmp_path, asked, found):
    write(tmp_path, {"dist/assets/main.js": "one"})
    assert SERVERS.LeftOut(tmp_path, ["dist/"], ["shop/static/app.css"]).named(asked) == found


@pytest.mark.skipif(os.name == "nt", reason="Windows stops a program with all that it started")
def test_a_command_that_is_asked_to_end_stops_what_it_started_elsewhere(tmp_path):
    with FORGE.left_behind.Watch() as watch, SERVERS._Server(f'exec "{sys.executable}" -c "{RUNNER.format(tmp_path)}"', tmp_path, tmp_path / "log", watch):
        deadline = time.monotonic() + 30
        while not (started := [*tmp_path.glob("at-*")]) and time.monotonic() < deadline:
            time.sleep(0.02)
    assert started and not _runs(int(started[0].name.removeprefix("at-")))


def test_a_submodule_whose_old_files_are_out_of_reach_is_the_same_in_both_copies(tmp_path):
    shop, copies = write(tmp_path / "shop", {"index.html": PAGE}), [tmp_path / "now", tmp_path / "before"]
    theme = write(shop / "theme", {"theme.css": "h1{color:#246}"})
    for repo in (theme, shop):
        git_out(repo, "init", "-q", "-b", "main")
        commit(repo)
    here = [(copy / "theme/theme.css") for copy in copies]
    assert SERVERS._copied(shop, *copies, {"theme"})[0] == [] and [file.is_file() for file in here] == [True, False]  # The old version has its own already.
    assert SERVERS._copied(shop, *copies, set())[0] == [] and all(file.is_file() for file in here)


def test_installed_packages_are_copied_and_those_of_a_workspace_lead_into_the_copy(tmp_path):
    repo, copy = tmp_path / "shop", tmp_path / "copy"
    write(repo, {"packages/ui/button.js": "ours", "node_modules/kit/kit.js": "kit", "node_modules/.cache/old.js": "old", "node_modules/@shop/tool/tool.js": "tool"})
    write(copy, {"packages/ui/button.js": "ours before"})
    try:
        (repo / "node_modules/@shop/ui").symlink_to(Path("../../packages/ui"), target_is_directory=True)
    except OSError:
        pytest.skip("This system lets this person make no links.")
    SERVERS._packages(repo.resolve(), repo.resolve() / "node_modules", copy / "node_modules")
    there = copy / "node_modules"
    assert sorted(path.relative_to(there).as_posix() for path in there.rglob("*.js")) in (["@shop/tool/tool.js", "kit/kit.js"], ["@shop/tool/tool.js", "@shop/ui/button.js", "kit/kit.js"])
    assert (there / "@shop/ui/button.js").read_text(encoding="utf-8") == "ours before"
    (there / "kit/kit.js").write_text("patched", encoding="utf-8")
    assert (repo / "node_modules/kit/kit.js").read_text(encoding="utf-8") == "kit"


# Runs a server in a session of its own and stops it when it is asked to end, as the task runners of large projects do.
RUNNER = """import os, pathlib, signal, subprocess, sys
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'], start_new_session=True)
signal.signal(signal.SIGTERM, lambda *_: (child.terminate(), child.wait(), os._exit(0)))
pathlib.Path('{}', f'at-{{child.pid}}').write_text(os.getcwd())
child.wait()"""


def _runs(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")


@pytest.mark.skipif(os.name == "nt", reason="Windows has no signal that a program cannot see coming")
def test_no_server_and_no_copy_outlives_a_command_that_was_killed(shop, tmp_path):
    serves(shop, RUNNER.format(tmp_path))
    asked = subprocess.Popen([sys.executable, str(SCRIPT), "design", "compare", "--serve", f'exec "{sys.executable}" serve.py {{port}}'], cwd=shop, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 60
        while len(started := [path for path in tmp_path.glob("at-*") if path.read_text(encoding="utf-8")]) < 2 and time.monotonic() < deadline:
            time.sleep(0.05)
        assert len(started) == 2
        copies, servers = [Path(path.read_text(encoding="utf-8")) for path in started], [int(path.name.removeprefix("at-")) for path in started]
        assert all(copy.is_dir() for copy in copies) and all(map(_runs, servers))
    finally:
        asked.send_signal(signal.SIGKILL)
        asked.wait()
    deadline = time.monotonic() + 30
    while (any(copy.exists() for copy in copies) or any(map(_runs, servers))) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert [copy for copy in copies if copy.exists()] == [pid for pid in servers if _runs(pid)] == []
