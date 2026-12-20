#!/usr/bin/env python3
"""Standup Wrapped: a year of your prompts and your agents' replies, as posters.

    python3 standup_wrapped.py                      # 1 January to today
    python3 standup_wrapped.py --since 2026-03-01 --until 2026-11-30
    python3 standup_wrapped.py --unit work --no-open
    python3 standup_wrapped.py --json               # the posters' numbers, for the MCP view

Reads the same files as the week report (standup_week.py), for the whole window,
and writes one HTML page with everything inside it: the posters' template
(wrapped/template.html), its pictures and its fonts. It is written to
~/.claude/standup/wrapped/ (or the temp folder when that can't be written), opened
in the default browser, and its path printed. It opens no network connection and
calls no model: the pictures ship in wrapped/, made once, ahead of time.
"""

from __future__ import annotations

import base64
import collections
import datetime as dt
import json
import os
import pathlib
import sys
import tempfile
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import standup  # noqa: E402
import standup_week  # noqa: E402
import standup_labs  # noqa: E402
import standup_year  # noqa: E402

ASSETS = os.path.join(HERE, "wrapped")
APP_FONTS = os.path.join(HERE, "app", "fonts")
MIME = {".jpg": "image/jpeg", ".webp": "image/webp", ".png": "image/png"}


# ------------------------------ numbers ------------------------------------ #


def _human(n: int) -> str:
    n = int(n or 0)
    if n >= 1_000_000_000_000:
        return f"{n / 1e12:.2f}T"
    if n >= 1_000_000_000:
        return f"{n / 1e9:.2f}B"
    if n >= 1_000_000:
        return f"{n / 1e6:.2f}M"
    if n >= 1_000:
        return f"{n / 1e3:.1f}K"
    return str(n)


def _usd(amount: float) -> str:
    amount = float(amount or 0.0)
    if amount >= 100:
        return f"${amount:,.0f}"
    return f"${amount:,.2f}"


def _usd_short(amount: float) -> str:
    amount = float(amount or 0.0)
    if amount >= 1_000_000:
        return f"${amount / 1e6:.2f}M"
    if amount >= 100_000:
        return f"${amount / 1e3:.0f}K"
    if amount >= 10_000:
        return f"${amount / 1e3:.1f}K"
    if amount >= 1_000:
        return f"${amount / 1e3:.1f}K"
    return _usd(amount)


def _longest_streak(dates: list) -> int:
    days = sorted({dt.date.fromisoformat(d[:10]) for d in dates if len(d) >= 10})
    best = cur = 1 if days else 0
    for a, b in zip(days, days[1:]):
        cur = cur + 1 if (b - a).days == 1 else 1
        best = max(best, cur)
    return best


# ~1.08M words in the seven Harry Potter books, ~0.75 words a token.
_HP_SERIES_TOKENS = 1_400_000


def _quiz_option(tokens: int, correct: bool, cost_usd: float, grand: int) -> dict:
    share = cost_usd * tokens / grand if grand > 0 and cost_usd > 0 else 0.0
    n = tokens / _HP_SERIES_TOKENS
    hp = ("0× Harry Potter series" if n <= 0 else
          f"≈ {n:,.0f}× Harry Potter series" if n >= 100 else
          f"≈ {n:.0f}× Harry Potter series" if n >= 10 else
          f"≈ {n:.1f}× Harry Potter series" if n >= 1 else f"≈ {n:.2f}× Harry Potter series")
    return {"label": _human(tokens), "tokens": tokens, "correct": correct, "cost_usd": round(share, 2),
            "cost_label": "≈ " + _usd(share) if share else "unpriced", "hp_label": hp}


def _quiz(grand: int, cost_usd: float) -> dict:
    """Three answers to "how many tokens?", one of them right."""
    if grand <= 0:
        opts = [_quiz_option(0, True, cost_usd, 1), _quiz_option(1_200_000, False, cost_usd, 1),
                _quiz_option(24_000_000, False, cost_usd, 1)]
    else:
        opts = [_quiz_option(max(1000, int(grand * 0.28)), False, cost_usd, grand),
                _quiz_option(grand, True, cost_usd, grand),
                _quiz_option(int(grand * 2.75), False, cost_usd, grand)]
        rot = (grand // 1000) % 3
        opts = opts[rot:] + opts[:rot]
    return {"prompt": "How many tokens?", "options": opts}


def price_unlogged(logs: dict, agent_cost: dict, year_rate: float) -> list:
    """Each agent's prompts whose log of tokens is gone, priced at that agent's own measured cost a
    prompt, or at the year's when it has fewer than 10 logged."""
    priced = []
    for agent, n in sorted(logs.items()):
        own = float(agent_cost.get(agent) or 0.0)
        rate = own / n["logged"] if n["logged"] >= 10 and own > 0 else year_rate
        if n.get("unlogged") and rate > 0:
            priced.append({"agent": agent, "logged": n["logged"], "unlogged": n["unlogged"],
                           "rate": round(rate, 2), "usd": round(rate * n["unlogged"], 2), "own_rate": rate != year_rate})
    return priced


def summarize(report: dict) -> dict:
    """What the posters draw, from a week report built with `wrapped=True`."""
    start = dt.date.fromisoformat(report["window"]["start"])
    end = dt.date.fromisoformat(report["window"]["end"])
    commits = report.get("commits") or []
    per_day = collections.Counter(c["date"][:10] for c in commits)
    per_repo = collections.Counter(c.get("repo") or "repo" for c in commits)
    hours = [0] * 24
    for c in commits:
        if len(c.get("date") or "") >= 13:
            hours[int(c["date"][11:13])] += 1
    active = list(per_day)
    for row in report.get("worked_on") or []:
        if not row.get("personal"):
            active += [str(d)[:10] for d in row.get("days") or []]
    busiest = max(per_day.items(), key=lambda kv: (kv[1], kv[0])) if per_day else None

    tk = report.get("tokens") or {}
    totals = tk.get("totals") or {}
    output, fresh, cache = (int(totals.get(k) or 0) for k in ("output", "fresh_input", "cache_read"))
    grand = int(totals.get("grand_total") or output + fresh + cache)
    cost = float(tk.get("cost_usd_estimate") or 0.0)
    by_model = tk.get("by_model") or {}
    models = []
    for name, b in sorted(by_model.items(), key=lambda kv: (-(kv[1].get("cost_usd") or 0.0), -(kv[1].get("output") or 0)))[:6]:
        if name == "synthetic":
            continue
        models.append({"model": name, "output": int(b.get("output") or 0), "output_human": _human(b.get("output") or 0),
                       "cost_usd": b.get("cost_usd"),
                       "cost_label": "unpriced" if b.get("cost_usd") is None else _usd(b["cost_usd"])})

    # The agents that put something in the report.
    contributed = set(report.get("contributed") or [])
    sessions = report.get("sessions") or {}
    worked = {str(w.get("agent") or "").lower() for w in report.get("worked_on") or []}
    calls = sum(m.get("calls", 0) for name, m in by_model.items() if name != "synthetic")
    agents = [
        ("Claude Code", "claude" in worked or any(m["model"].startswith(("claude", "opus", "sonnet", "haiku", "fable"))
                                                  for m in models) or (calls > 0 and not contributed)),
        ("Claude Cowork", "Cowork" in contributed),
        ("Codex CLI", "Codex" in contributed),
        ("opencode", "opencode" in contributed),
        ("Gemini CLI", "Gemini CLI" in contributed),
        ("Grok CLI", "Grok" in contributed),
        ("Cursor", bool((sessions.get("cursor") or {}).get("sessions"))),
        ("Antigravity", bool((sessions.get("antigravity") or {}).get("sessions"))),
    ]
    active_agents = [name for name, on in agents if on]

    days = [per_day.get((start + dt.timedelta(i)).isoformat(), 0) for i in range((end - start).days + 1)]
    months: dict = {}
    for i, n in enumerate(days):
        label = (start + dt.timedelta(i)).strftime("%b").upper()
        months[label] = months.get(label, 0) + n
    ghosts = [{"name": r["repo"], "turns": r.get("turns", 0)} for r in report.get("activity") or []
              if not r.get("commits") and not r.get("personal")]

    # The year at API list prices. An agent's prompts whose log of tokens is gone (Claude Code
    # deletes transcripts after a month, keeping the prompts in history.jsonl) are priced at that
    # agent's own measured cost a prompt, or at the year's when it has fewer than 10 logged.
    # With every log there, estimated_usd is measured_usd exactly.
    asks = dict(report["asks"])
    rows = asks.pop("rows", [])
    total_asks = max(1, int(asks.get("total") or 0))
    logged_asks = max(1, int(asks.get("logged") or total_asks))
    claude_logged = int(asks.get("claude_logged") or 0)
    claude_pruned = int(asks.get("claude_pruned") or 0)
    claude_cost = float((report.get("claude_tokens") or {}).get("cost_usd_estimate") or 0.0)
    agent_cost = report.get("agent_cost") or {"Claude Code": claude_cost}
    priced = price_unlogged(asks.get("logs") or {}, agent_cost, cost / logged_asks if cost > 0 else 0.0)
    est_cost = cost + sum(p["usd"] for p in priced)
    scaled = bool(priced)
    claude_rate = claude_cost / claude_logged if claude_logged > 0 and claude_cost > 0 else 0.0

    per_prompt = est_cost / total_asks if est_cost > 0 else 0.0
    ask_days_map = asks.get("days") or {}
    active_days = max(1, len(ask_days_map))
    per_day = est_cost / active_days if est_cost > 0 else 0.0
    per_commit = est_cost / max(1, len(commits)) if est_cost > 0 else 0.0

    # Monthly spend estimate from each month's share of prompts (sums to est_cost).
    ask_months: dict = {}
    for day_iso, cnt in sorted(ask_days_map.items()):
        ym = day_iso[:7]
        ask_months[ym] = ask_months.get(ym, 0) + int(cnt)
    cost_by_month = []
    for ym, cnt in sorted(ask_months.items()):
        mo_label = dt.date.fromisoformat(ym + "-01").strftime("%b").upper()
        cost_by_month.append({"month": ym, "label": mo_label, "asks": cnt,
                              "usd": round(est_cost * cnt / total_asks, 2)})
    peak_month = max(cost_by_month, key=lambda m: m["usd"]) if cost_by_month else None
    peak_day_pair = max(ask_days_map.items(), key=lambda kv: (kv[1], kv[0])) if ask_days_map else None
    peak_day = ({"iso": peak_day_pair[0],
                 "label": dt.date.fromisoformat(peak_day_pair[0]).strftime("%b %d").replace(" 0", " "),
                 "asks": int(peak_day_pair[1]),
                 "usd": round(per_prompt * int(peak_day_pair[1]), 2)}
                if peak_day_pair else None)

    cost_info = {
        "measured_usd": round(cost, 2),
        "estimated_usd": round(est_cost, 2),
        "estimated_label": f"≈ {_usd(est_cost)}" if est_cost > 0 else "$0",
        "estimated_short": _usd_short(est_cost) if est_cost > 0 else "$0",
        "measured_label": _usd(cost) if cost > 0 else "$0",
        "scaled": scaled,
        "logged_asks": logged_asks,
        "total_asks": total_asks,
        "claude_logged": claude_logged,
        "claude_pruned": claude_pruned,
        "claude_rate": round(claude_rate, 2),
        "unlogged_asks": sum(p["unlogged"] for p in priced),
        "priced": priced,
        "per_prompt": round(per_prompt, 2),
        "per_day": round(per_day, 2),
        "per_commit": round(per_commit, 2),
        "active_days": active_days,
        "calls_per_prompt": round(calls / logged_asks, 1),
        "tokens_per_prompt": int(round(grand / logged_asks)),
        "output_per_prompt": int(round(output / logged_asks)),
        "by_month": cost_by_month,
        "peak_month": peak_month,
        "peak_day": peak_day,
        "plan_200_x": round(est_cost / 2400.0, 1) if est_cost > 0 else 0.0,
        "plan_20_x": round(est_cost / 240.0, 1) if est_cost > 0 else 0.0,
    }
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "unread": report.get("unread"),
        "ledger": standup_year.ledger(commits, rows, report["unit"]),
        "asks": asks,
        "calls": calls,
        "commits_total": len(commits),
        "repos_total": len(per_repo),
        "repos": [{"name": k, "count": v} for k, v in per_repo.most_common()],
        "ghosts": sorted(ghosts, key=lambda g: -g["turns"]),
        "days": days,
        "months": [{"label": k, "count": v} for k, v in months.items()],
        "clock": {
            "hours": hours,
            "busiest_day": dt.date.fromisoformat(busiest[0]).strftime("%a, %b %d") if busiest else "—",
            "busiest_commits": busiest[1] if busiest else 0,
            "streak_days": _longest_streak(active),
        },
        "tokens": {"output": output, "fresh": fresh, "cache": cache, "total": grand,
                   "output_human": _human(output), "fresh_human": _human(fresh), "cache_human": _human(cache),
                   "total_human": _human(grand), "cache_pct": round(cache / grand * 100, 1) if grand else 0.0,
                   "calls": int(totals.get("calls") or 0)},
        "trivia": _quiz(grand, cost),
        "cost_usd": cost,
        "cost_label": f"≈ {_usd(cost)}" if cost > 0 else "$0",
        "cost": cost_info,
        "models": models,
        "active_agents": active_agents,
        "active_agent_count": len(active_agents),
        **standup_labs.of(by_model, {**asks, "rows": rows}),
    }


def view(data: dict) -> dict:
    """What the posters get: summarize()'s numbers with the folders' names replaced by their
    projects' (standup_year.names()), and without the ledger, which quotes prompts."""
    book = data["ledger"]
    saved = standup_year.load_names()
    names = {folder: p["name"] for folder, p in standup_year.names(book, saved).items()}
    name = lambda folder: names.get(folder, "No project")   # prompts in no folder, or in the code folder itself

    def merged(items: list, count: str) -> list:
        out: dict = {}
        for item in items:
            held = out.setdefault(name(item["name"]), {**item, "name": name(item["name"]), count: 0})
            held[count] += item[count]
        return sorted(out.values(), key=lambda x: -x[count])

    asks = dict(data["asks"])
    projects = merged(asks.get("by_repo") or [], "asks")
    asks["by_repo"] = projects[:12]
    if asks.get("longest"):
        asks["longest"] = {**asks["longest"], "repo": name(asks["longest"].get("repo") or "")}
    repos = merged(data["repos"], "count")
    active = {r["name"] for r in repos}
    work = standup_year.work(book, saved)
    asks["repos"] = max(len(projects), work["project_count"])   # the same count on every poster
    work["text"] = standup_year.as_text(work, data["start"], data["end"])
    named = {"asks": asks, "repos": repos, "ghosts": [g for g in merged(data["ghosts"], "turns") if g["name"] not in active], "work": work}
    return {**{k: v for k, v in data.items() if k != "ledger"}, "repos_total": len(repos), **standup_year.covered(named, saved)}


# ------------------------------- the page ---------------------------------- #


def _data_url(path: str, mime: str) -> str:
    with open(path, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode("ascii")


FOLDERS = ("plates", "textures", "scenes", "cutouts")


def picture_files() -> dict:
    """Every picture in wrapped/, as {"folder/name": path}."""
    out = {}
    for folder in FOLDERS:
        path = os.path.join(ASSETS, folder)
        for n in sorted(os.listdir(path)):
            stem, ext = os.path.splitext(n)
            if ext in MIME:
                out[f"{folder}/{stem}"] = os.path.join(path, n)
    return out


def picture_url(key: str) -> str | None:
    """One picture as a data URL, by its "folder/name" key; None for any other key."""
    path = picture_files().get(key)
    return _data_url(path, MIME[os.path.splitext(path)[1]]) if path else None


def cutout_sizes() -> dict:
    with open(os.path.join(ASSETS, "cutouts", "sizes.json"), encoding="utf-8") as fh:
        return json.load(fh)


def pictures() -> dict:
    """Every picture by folder, as the template's wrapped() takes them: {folder: {name: data URL}},
    the cutouts with their sizes. They go inside the page, so the PNG export can draw them."""
    out: dict = {folder: {} for folder in FOLDERS}
    sizes = cutout_sizes()
    for key in picture_files():
        folder, name = key.split("/", 1)
        url = picture_url(key)
        out[folder][name] = {"src": url, **sizes.get(name, {})} if folder == "cutouts" else url
    return out


# Each row: family, weight range, style, file, and the unicode-range for a latin-ext half.
# Allo and the latin JetBrains Mono are the app's own files (app/fonts/);
# every other face is in wrapped/fonts/. All are under the SIL Open Font License.
LATIN_EXT = ("U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,"
             "U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF")
FACES = [
    ("Allo", "300 800", "normal", APP_FONTS, "allo"),
    ("JetBrains Mono", "400", "normal", APP_FONTS, "jetbrains-mono-latin-400-normal"),
    ("JetBrains Mono", "700", "normal", APP_FONTS, "jetbrains-mono-latin-700-normal"),
    ("JetBrains Mono", "400", "normal", ASSETS, "jetbrains-mono-latin-ext-400-normal"),
    ("JetBrains Mono", "700", "normal", ASSETS, "jetbrains-mono-latin-ext-700-normal"),
    ("Instrument Serif", "400", "italic", ASSETS, "instrument-serif-latin-400-italic"),
    ("Instrument Serif", "400", "italic", ASSETS, "instrument-serif-latin-ext-400-italic"),
    ("Abril Fatface", "400", "normal", ASSETS, "abril-fatface-latin-400-normal"),
    ("Abril Fatface", "400", "normal", ASSETS, "abril-fatface-latin-ext-400-normal"),
    ("Courier Prime", "400", "normal", ASSETS, "courier-prime-latin-400-normal"),
    ("Courier Prime", "700", "normal", ASSETS, "courier-prime-latin-700-normal"),
    ("Unbounded", "200 900", "normal", ASSETS, "unbounded-latin-wght-normal"),
    ("Inter Tight", "100 900", "normal", ASSETS, "inter-tight-latin-wght-normal"),
    ("Outfit", "100 900", "normal", ASSETS, "outfit-latin-wght-normal"),
    ("Caveat", "400 700", "normal", ASSETS, "caveat-latin-wght-normal"),
    ("Space Mono", "400", "normal", ASSETS, "space-mono-latin-400-normal"),
    ("Space Mono", "700", "normal", ASSETS, "space-mono-latin-700-normal"),
]


def font_css() -> str:
    out = []
    for family, weight, style, folder, name in FACES:
        sub = os.path.join("fonts", name + ".woff2") if folder == ASSETS else name + ".woff2"
        url = _data_url(os.path.join(folder, sub), "font/woff2")
        limit = f"unicode-range:{LATIN_EXT};" if "-latin-ext-" in name else ""
        out.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};{limit}"
                   f"src:url('{url}') format('woff2');}}")
    # The band over a hidden name (standup_year.covered()) is one character, drawn alike in every face.
    band = _data_url(os.path.join(ASSETS, "fonts", "band.woff2"), "font/woff2")
    out += [f"@font-face{{font-family:'{f}';font-weight:{w};font-style:{s};unicode-range:U+2588;src:url('{band}') format('woff2');}}"
            for f, w, s in dict.fromkeys(face[:3] for face in FACES)]
    return "\n".join(out)


def _read(*parts: str) -> str:
    with open(os.path.join(HERE, *parts), encoding="utf-8") as fh:
        return fh.read()


def _fill(start: str) -> str:
    """The template with its fonts, the posters drawn in files of their own, GSAP and the script
    that starts it put in."""
    html = _read("wrapped", "template.html")
    for slot, text in (("/*__FONTS__*/", font_css()),
                       ("/*__LABS__*/", _read("wrapped", "labs.js")), ("/*__MONTHS__*/", _read("wrapped", "months.js")), ("/*__GSAP__*/", _read("app", "gsap.min.js")),
                       ("/*__START__*/", start)):
        html = html.replace(slot, text.replace("</script", "<\\/script"), 1)
    return html


def _script_json(value) -> str:
    # It goes inside a <script>: no character in it may close the tag.
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def page(data: dict) -> str:
    """The posters as one file: the template with summarize()'s data and every picture inside it."""
    return _fill(f"wrapped({_script_json(view(data))}, {_script_json(pictures())});")


def app_page() -> str:
    """The posters as an MCP App (ui://standup/wrapped.html): the template without data or
    pictures. wrapped/bridge.js asks the app for them, then starts the player."""
    return _fill(_read("wrapped", "bridge.js"))


def write(html: str, name: str) -> str:
    """Writes the page under ~/.claude/standup/wrapped/, or the temp folder when
    that can't be written. Returns its path."""
    for folder in (os.path.join(standup.CONFIG_DIR, "wrapped"), tempfile.gettempdir()):
        dest = os.path.join(folder, name)
        try:
            os.makedirs(folder, exist_ok=True)
            with open(dest, "w", encoding="utf-8") as fh:
                fh.write(html)
            return dest
        except OSError:
            continue
    sys.exit("standup wrapped: could not write the posters to ~/.claude/standup/wrapped/ or the temp folder.")


# --------------------------------- main ------------------------------------ #


def main() -> None:
    p = standup_week.parser()
    p.description = ("Standup Wrapped: your year with coding agents, as posters in one HTML file. "
                     "Default window: 1 January of this year to today.")
    p.add_argument("--no-open", action="store_true", help="write the page and print its path, but don't open it")
    args = p.parse_args()
    json_out, args.json = args.json, False
    report = standup_year.scan(args)
    data = summarize(report)
    if json_out:
        print(json.dumps(data, ensure_ascii=False))
        return
    if not data["asks"]["total"]:
        sys.exit(f"standup wrapped: no prompts to your agents from {data['start']} to {data['end']} in "
                 f"{report['unit']['path']}, so there is nothing to print. Try a longer window (--since).")
    dest = write(page(data), f"standup-wrapped-{data['start']}-to-{data['end']}.html")
    if not args.no_open:
        webbrowser.open(pathlib.Path(dest).as_uri())
    asks = data["asks"]
    print(f"{dest}\n{asks['total']:,} prompts in {asks['conversations']:,} conversations, {data['commits_total']:,} commits, "
          f"{data['start']} to {data['end']}." + ("" if args.no_open else " Opened in the browser."))
    if data.get("unread"):
        print(f"Left out: {data['unread']['left_out']} To read them: {data['unread']['install']}")


if __name__ == "__main__":
    main()
