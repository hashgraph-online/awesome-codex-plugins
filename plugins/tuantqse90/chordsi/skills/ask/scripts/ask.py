#!/usr/bin/env python3
"""Ask Chord (ChordSI): put one market question to Chord's analyst and print its answer with sources and figures.

usage: ask.py "QUESTION" [--speed quick|auto|deep] [--wallet 0x...] [--timeout SECONDS]
       ask.py --status            is Ask switched on (no question asked, nothing spent)
       ask.py --report ID         read a saved research report as Markdown (its id from an answer's report link)

  --speed    quick = the shortest answer on the fast model; deep = a judgement written as a report; auto (default) = Chord picks
  --wallet   the person's own wallet, so "my PnL" or "my positions" resolve
  --timeout  seconds to wait for the answer (default 300)

Needs CHORD_API_KEY (chordsi.xyz/me). Each question is billed; a question is never sent twice by this script.
"""
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "ask"

USAGE = 'usage: ask.py "QUESTION" [--speed quick|auto|deep] [--wallet 0x...] [--timeout SECONDS] | ask.py --status | ask.py --report ID'
NEED_KEY = "Ask needs an API key. Set CHORD_API_KEY to your ChordSI key from https://chordsi.xyz/me (the other market skills work without one)."


def headers(accept):
    h = {"Accept": accept, "User-Agent": c.UA, "X-Chord-Skill": c.SKILL}
    if c.KEY:
        h["X-API-Key"] = c.KEY
    return h


def http_error(e, what):
    """A refused request: the API's own words, with the helper's exit codes (402 = payment needed, exit 4)."""
    text = e.read().decode(errors="replace")
    try:
        payload = json.loads(text)
    except ValueError:
        payload = {"error": f"HTTP_{e.code}", "message": text[:300]}
    if not isinstance(payload, dict):
        payload = {"body": payload}
    if e.code == 402:
        c._payment_needed(e.code, payload)
    msg = payload.get("message") or payload.get("error") or "refused"
    if e.code == 401:
        c.die(f"{what}: Chord did not accept this API key (401). Check that CHORD_API_KEY holds your key from https://chordsi.xyz/me.", 2,
              status=401, apiError=payload.get("error"))
    if e.code in (400, 404):
        c.die(f"{what}: {msg}", 2, status=e.code, apiError=payload.get("error"))
    c.die(f"{what}: {msg}", 1, status=e.code, apiError=payload.get("error"))


def status():
    d = c.ok(c.api("/v1/ask/status"), "Ask status")
    c.out({"enabled": d.get("enabled"), "keySet": bool(c.KEY),
           "note": "enabled false = Ask is switched off right now; a question would be refused." if not d.get("enabled") else "Ask is on."})


def report(rid):
    rid = rid.strip().rsplit("/", 1)[-1]
    rid = rid[:-3] if rid.endswith(".md") else rid
    if not rid or not all(ch.isalnum() or ch in "-_" for ch in rid):
        c.die("--report takes the report's id (the last part of its /v1/ask/report/<id> link)")
    req = urllib.request.Request(f"{c.BASE}/v1/ask/report/{rid}.md", headers=headers("text/markdown"), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            sys.stdout.write(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        http_error(e, "report")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        c.die(f"report: the API could not be reached ({str(e)[:200]})", 1)


def sse_events(resp):
    """Server-sent events from a streamed HTTP response: yields (event, data) once each blank line closes an event."""
    event, data = None, []
    for raw in resp:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line == "":
            if data:
                yield event or "message", "\n".join(data)
            event, data = None, []
            continue
        if line.startswith(":"):
            continue  # a comment / keep-alive
        field, _, value = line.partition(":")
        if value.startswith(" "):
            value = value[1:]
        if field == "event":
            event = value
        elif field == "data":
            data.append(value)
    if data:
        yield event or "message", "\n".join(data)


def viz_of(v):
    """A table or chart the tools built, kept small: a table's first 10 rows, a chart's last points."""
    kind = v.get("kind")
    if kind == "table":
        rows = v.get("rows") or []
        return {"kind": "table", "title": v.get("title"), "columns": v.get("columns"), "rows": rows[:10],
                **({"rowsLeftOut": len(rows) - 10} if len(rows) > 10 else {})}
    if kind in ("line", "bar"):
        xs = v.get("x") or []
        return {"kind": kind, "title": v.get("title"), "unit": v.get("unit"),
                "series": [{"name": s.get("name"), "last": [[x, y] for x, y in list(zip(xs, s.get("values") or []))[-5:]]} for s in v.get("series") or []]}
    if kind == "donut":
        return {"kind": "donut", "title": v.get("title"), "unit": v.get("unit"), "slices": v.get("slices")}
    return {"kind": kind, "title": v.get("title")}


def asset_of(a):
    keep = ("symbol", "label", "kind", "price", "change24hPct", "chainName", "chain", "address", "marketCapUsd", "volume24hUsd", "liquidityUsd", "risk")
    return {k: a.get(k) for k in keep if a.get(k) is not None}


def answer_of(a):
    art = a.get("artifact") or {}
    rep = art.get("report") if isinstance(art, dict) else None
    out = {
        "text": a.get("text"),
        "details": (a.get("details") or {}).get("text") if isinstance(a.get("details"), dict) else None,
        "sources": [{"label": x.get("label"), "url": x.get("href")} for x in a.get("citations") or []],
        "assets": [asset_of(x) for x in a.get("assets") or []],
        "figures": [viz_of(v) for v in a.get("viz") or []],
        "quote": a.get("quote"),
        "report": {"url": rep.get("url"), "markdown": rep.get("mdUrl")} if isinstance(rep, dict) else None,
        "clarify": a.get("clarify"),
        "followUps": a.get("followUps") or [],
        "lookups": [{"tool": s.get("tool"), "label": s.get("label"), **({"chain": s["chain"]} if s.get("chain") else {})} for s in a.get("steps") or []],
        "elapsedSec": round((a.get("elapsedMs") or 0) / 1000, 1),
    }
    if a.get("dyor"):
        out["disclaimer"] = "Not financial advice. Do your own research."
    if out["clarify"]:
        out["clarifyHow"] = "Chord asked back instead of answering. Show the person the question and options, then ask again with their pick written into the question."
    return {k: v for k, v in out.items() if v not in (None, [], "")}


def ask(question, speed, wallet, timeout):
    if not c.KEY:
        c.die(NEED_KEY, 2)
    body = {"question": question}
    if speed in ("quick", "deep"):
        body["mode"] = speed
    if wallet:
        body["wallet"] = wallet
    h = headers("text/event-stream")
    h["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{c.BASE}/v1/ask", data=json.dumps(body).encode(), headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        http_error(e, "ask")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        c.die(f"ask: the API could not be reached ({str(e)[:200]}). The question may not have been asked; check before sending it again.", 1)
    answer, error = None, None
    try:
        with resp:
            if "text/event-stream" not in (resp.headers.get("Content-Type") or ""):
                # A JSON body instead of a stream (an older or a proxied deployment): read it as the answer.
                d = json.loads(resp.read().decode("utf-8", "replace") or "null")
                if isinstance(d, dict) and d.get("text") is not None:
                    answer = d
                else:
                    error = {"code": (d or {}).get("error") if isinstance(d, dict) else None, "message": (d or {}).get("message") if isinstance(d, dict) else str(d)[:300]}
            else:
                for event, data in sse_events(resp):
                    if event in ("answer", "error"):
                        try:
                            payload = json.loads(data)
                        except ValueError:
                            payload = {"message": data[:300]}
                        if event == "answer":
                            answer = payload
                        else:
                            error = payload
                    elif event == "done":
                        break
                    # status / step / note / thinking / draft are progress: not printed.
    except (TimeoutError, OSError) as e:
        c.die(f"ask: no answer within {timeout} s ({str(e)[:120]}). The question was sent and may have been billed; do not resend it at once.", 1)
    if answer is not None:
        c.out(answer_of(answer))
        return
    if error:
        code = str(error.get("code") or "").lower()
        msg = error.get("message") or "Ask did not answer."
        if code == "quota":
            print(json.dumps({"error": "ASK_QUOTA", "message": msg,
                              "what_to_do": "Show the person the message. Their Ask allowance on this key is used; chordsi.xyz/me shows the account."}, indent=1), file=sys.stderr)
            sys.exit(4)
        c.die(f"ask: {msg}", 1, apiError=code or None)
    c.die("ask: the stream ended without an answer. Try again later.", 1)


def main(argv):
    pos, opt = c.args_of(argv, flags=("status",))
    if opt.get("status"):
        return status()
    if opt.get("report"):
        return report(str(opt["report"]))
    if not pos:
        c.die(USAGE)
    question = " ".join(pos).strip()
    if not question:
        c.die("Type a question first.")
    if len(question) > 1000:
        c.die("Keep the question under 1,000 characters.")
    speed = str(opt.get("speed", "auto")).lower()
    if speed not in ("quick", "auto", "deep"):
        c.die("--speed must be quick, auto or deep")
    wallet = c.wallet(opt["wallet"]) if opt.get("wallet") else None
    try:
        timeout = max(30, min(900, int(opt.get("timeout", 300))))
    except ValueError:
        c.die("--timeout must be a whole number of seconds")
    ask(question, speed, wallet, timeout)


if __name__ == "__main__":
    main(sys.argv[1:])
