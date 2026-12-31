#!/usr/bin/env python3
"""Sum token usage from local Claude Code and Codex session logs.

Reads only local files, sends nothing anywhere, prices nothing. Standard library only.

  python3 session_tokens.py                  # sessions of the current directory, newest first
  python3 session_tokens.py --cwd DIR --last 5
  python3 session_tokens.py --session ID     # one session, with what drove it
  python3 session_tokens.py --json

Claude Code: ~/.claude/projects/<cwd, every non-alphanumeric character as ->/<session>.jsonl, subagents in
<session>/subagents/*.jsonl. Each API response is counted once (by message id).
Codex: ~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl, the last token_count event per file.
Codex input_tokens include cached_input_tokens; Claude input_tokens exclude cache reads/writes.
"""
import argparse
import collections
import glob
import json
import os
import sys


def jsonl(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


def claude_file(path):
    """Usage of one Claude Code transcript, each response once."""
    seen = set()
    t = collections.Counter()
    models = collections.Counter()
    tools = collections.Counter()
    calls = []
    start = end = None
    for d in jsonl(path):
        ts = d.get("timestamp")
        if ts:
            start = start or ts
            end = ts
        m = d.get("message")
        if not isinstance(m, dict):
            continue
        for block in m.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                tools[block.get("name", "?")] += 1
        u = m.get("usage")
        mid = m.get("id") or d.get("requestId") or d.get("uuid")
        if not u or mid in seen:
            continue
        seen.add(mid)
        row = {
            "input": u.get("input_tokens", 0) or 0,
            "cache_write": u.get("cache_creation_input_tokens", 0) or 0,
            "cache_read": u.get("cache_read_input_tokens", 0) or 0,
            "output": u.get("output_tokens", 0) or 0,
        }
        t.update(row)
        if m.get("model") != "<synthetic>":
            models[m.get("model", "?")] += 1
        calls.append((sum(row.values()), ts, row))
    return {"tokens": dict(t), "models": dict(models), "tools": dict(tools),
            "calls": calls, "start": start, "end": end}


def claude_sessions(cwd):
    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in cwd)
    base = os.path.join(os.path.expanduser("~/.claude/projects"), slug)
    out = []
    for path in glob.glob(os.path.join(base, "*.jsonl")):
        sid = os.path.basename(path)[:-6]
        main = claude_file(path)
        subs = [claude_file(p) for p in
                glob.glob(os.path.join(base, sid, "subagents", "*.jsonl"))]
        sub_t = collections.Counter()
        for s in subs:
            sub_t.update(s["tokens"])
        out.append({"agent": "claude-code", "session": sid, "start": main["start"],
                    "end": main["end"], "tokens": main["tokens"],
                    "subagents": {"count": len(subs), "tokens": dict(sub_t)},
                    "models": main["models"], "tools": main["tools"], "_calls": main["calls"]})
    return out


def codex_sessions(cwd):
    out = []
    root = os.path.expanduser("~/.codex/sessions")
    for path in glob.glob(os.path.join(root, "**", "rollout-*.jsonl"), recursive=True):
        meta, last, start, end = {}, None, None, None
        models = collections.Counter()
        tools = collections.Counter()
        calls = []
        for d in jsonl(path):
            ts = d.get("timestamp")
            if ts:
                start = start or ts
                end = ts
            p = d.get("payload") or {}
            kind = d.get("type")
            if kind == "session_meta":
                meta = p
            elif kind == "turn_context" and p.get("model"):
                models[p["model"]] += 1
            elif kind == "response_item" and p.get("type") in (
                    "function_call", "custom_tool_call", "local_shell_call"):
                tools[p.get("name") or p.get("type")] += 1
            elif kind == "event_msg" and p.get("type") == "token_count" and p.get("info"):
                info = p["info"]
                last = info.get("total_token_usage") or last
                lt = info.get("last_token_usage")
                if lt:
                    calls.append((lt.get("total_tokens", 0), ts, lt))
        if not meta.get("cwd") or not last or os.path.realpath(meta["cwd"]) != os.path.realpath(cwd):
            continue
        cached = last.get("cached_input_tokens", 0) or 0
        tokens = {
            "input": (last.get("input_tokens", 0) or 0) - cached,
            "cache_write": last.get("cache_write_input_tokens", 0) or 0,
            "cache_read": cached,
            "output": last.get("output_tokens", 0) or 0,
        }
        out.append({"agent": "codex", "session": meta.get("id") or os.path.basename(path),
                    "start": start, "end": end, "tokens": tokens,
                    "reasoning_output": last.get("reasoning_output_tokens", 0),
                    "subagents": {"count": 0, "tokens": {}}, "models": dict(models),
                    "tools": dict(tools), "_calls": calls})
    return out


def total(tok):
    return sum(tok.get(k, 0) for k in ("input", "cache_write", "cache_read", "output"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cwd", default=os.getcwd(), help="project directory (default: here)")
    ap.add_argument("--agent", choices=["claude-code", "codex", "all"], default="all")
    ap.add_argument("--last", type=int, default=5, help="newest N sessions (default 5)")
    ap.add_argument("--session", help="one session id (prefix is enough), with drivers")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cwd = os.path.abspath(a.cwd)
    rows = []
    if a.agent in ("claude-code", "all"):
        rows += claude_sessions(cwd)
    if a.agent in ("codex", "all"):
        rows += codex_sessions(cwd)
    rows.sort(key=lambda r: r["end"] or "", reverse=True)
    if a.session:
        rows = [r for r in rows if r["session"].startswith(a.session)][:1]
    else:
        rows = rows[:a.last]
    for r in rows:
        calls = r.pop("_calls")
        r["api_calls"] = len(calls)
        r["total"] = total(r["tokens"]) + total(r["subagents"]["tokens"])
        if a.session:
            calls.sort(key=lambda c: c[0], reverse=True)
            r["largest_calls"] = [{"time": c[1], "tokens": c[0]} for c in calls[:5]]
    if a.json:
        json.dump({"cwd": cwd, "sessions": rows}, sys.stdout, indent=1)
        print()
        return
    if not rows:
        print("No local sessions found for", cwd)
        return
    print("cwd:", cwd)
    for r in rows:
        t, s = r["tokens"], r["subagents"]
        print(f"\n{r['agent']} {r['session']}  {r['start']} .. {r['end']}")
        print(f"  models: {', '.join(r['models']) or '?'}   api calls: {r['api_calls']}")
        print(f"  input {t.get('input', 0):,}  cache write {t.get('cache_write', 0):,}  "
              f"cache read {t.get('cache_read', 0):,}  output {t.get('output', 0):,}")
        if s["count"]:
            print(f"  subagents: {s['count']}, {total(s['tokens']):,} tokens")
        print(f"  total tokens: {r['total']:,}")
        top = sorted(r["tools"].items(), key=lambda x: -x[1])[:6]
        if top:
            print("  tool calls: " + ", ".join(f"{k} {v}" for k, v in top))
        for c in r.get("largest_calls", []):
            print(f"  large call: {c['time']}  {c['tokens']:,} tokens")


if __name__ == "__main__":
    main()
