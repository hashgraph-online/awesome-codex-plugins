#!/usr/bin/env python3
# run-checks: check
"""Apple's Human Interface Guidelines for Mini App work: route to the few sections a screen needs, read
them, verify citations. Offline (data/mini-apps/apple-hig/), standard library only.

  py -3 scripts/miniapp_hig.py topics                         # every topic and what it covers
  py -3 scripts/miniapp_hig.py route forms sheets             # sections to read, kit rules, what Telegram owns
  py -3 scripts/miniapp_hig.py show sheets                    # the page's headings and sizes (cheap)
  py -3 scripts/miniapp_hig.py show sheets -s "Best practices"  # one section, verbatim
  py -3 scripts/miniapp_hig.py search "empty state"           # page > heading: matching line
  py -3 scripts/miniapp_hig.py verify review.md               # every `page.md > Heading`: "quote" exists
  py -3 scripts/miniapp_hig.py check                          # bundle consistency (run_checks)
  py -3 scripts/miniapp_hig.py sync --from <apple-design-skill checkout> [--write]

How to apply the pages: references/mini-apps/apple-design.md. Telegram's rules come first.
Exit codes: 0 ok, 1 findings, 2 usage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "data", "mini-apps", "apple-hig")
INDEX = os.path.join(BASE, "index.json")
PAGES = os.path.join(BASE, "pages")
HIG_URL = "https://developer.apple.com/design/human-interface-guidelines/"
HEADING = re.compile(r"^(#{1,6}) +(.+?) *$")
LINK = re.compile(r"\]\(([a-z0-9-]+)\.md(#[^)]*)?\)")
# `sheets.md > Best practices`: "quote"   (also with the single-guillemet separator Apple's skill uses)
CITE = re.compile(r"`([a-z0-9-]+)\.md\s*(?:\u203a|>)\s*([^`]+)`(?:\s*:?\s*[\"\u201c]([^\"\u201d]+)[\"\u201d])?")
ELLIPSIS = re.compile(r"\u2026|\.\.\.")


def load() -> dict:
    with open(INDEX, encoding="utf-8") as fh:
        return json.load(fh)


def page_text(name: str) -> str:
    with open(os.path.join(PAGES, f"{name}.md"), encoding="utf-8") as fh:
        return fh.read()


def digest(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def headings(text: str) -> list[tuple[int, int, str]]:
    """(line, level, title), fenced code skipped."""
    out, fence = [], False
    for i, line in enumerate(text.split("\n")):
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else HEADING.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def sections(text: str, title: str) -> list[str]:
    """Every section with this heading (a page may repeat one), subsections included."""
    lines, heads, found = text.split("\n"), headings(text), []
    for n, (start, level, name) in enumerate(heads):
        if name.casefold() != title.strip().casefold():
            continue
        end = next((h[0] for h in heads[n + 1:] if h[1] <= level), len(lines))
        found.append("\n".join(lines[start:end]).strip())
    return found


def plain(text: str) -> str:
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("**", "").replace("*", "").replace("`", "")
    text = re.sub("[\u2018\u2019\u02bc]", "'", re.sub("[\u201c\u201d]", '"', text))
    return re.sub(r"\s+", " ", text).strip().casefold()


def find_topics(index: dict, words: list[str]) -> tuple[list[dict], list[str]]:
    by_id = {t["id"]: t for t in index["topics"]}
    picked, unknown = [], []
    for word in words:
        key = word.casefold()
        hits = [by_id[key]] if key in by_id else [
            t for t in index["topics"] if any(key == w.casefold() for w in t["words"])]
        if not hits:
            unknown.append(word)
        picked += [t for t in hits if t not in picked]
    return picked, unknown


# ---------------------------------------------------------------- commands

def cmd_topics(index, args) -> int:
    if args.json:
        print(json.dumps(index["topics"], ensure_ascii=False, indent=1))
        return 0
    for t in index["topics"]:
        print(f"{t['id']:<15} {t['covers']}")
    return 0


def cmd_route(index, args) -> int:
    picked, unknown = find_topics(index, args.topic)
    if unknown:
        print(f"unknown topic: {', '.join(unknown)}. Topics: {', '.join(t['id'] for t in index['topics'])}",
              file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(picked, ensure_ascii=False, indent=1))
        return 0
    for t in picked:
        print(f"## {t['id']}: {t['covers']}")
        print(f"First (wins): {', '.join(t['skill'])}")
        print(f"Telegram: {t['telegram']}")
        for r in t["read"]:
            page = page_text(r["page"])
            if r["sections"] == ["*"]:
                print(f"Read: {r['page']}.md (whole page, {len(page) // 1000 + 1} KB)")
            for s in r["sections"]:
                if s != "*":
                    size = sum(map(len, sections(page, s)))
                    print(f"Read: {r['page']}.md > {s}  ({size / 1000:.1f} KB)  "
                          f"miniapp hig show {r['page']} -s \"{s}\"")
        print()
    return 0


def cmd_show(index, args) -> int:
    name = args.page.removesuffix(".md")
    if name not in index["pages"]:
        why = index["omitted"].get(name)
        print(f"{name}: not bundled: {why}" if why else f"{name}: no such page; try `search`", file=sys.stderr)
        return 2
    text, meta = page_text(name), index["pages"][name]
    if args.all:
        print(text)
        return 0
    if not args.section:
        print(f"{meta['title']}  <{meta['url']}>  Apple's last change: {meta['changed'] or 'not stated'}")
        for n, (_, level, title) in enumerate(headings(text)):
            if n:
                print(f"{'  ' * (level - 1)}{title}  ({max(map(len, sections(text, title))) / 1000:.1f} KB)")
        return 0
    code = 0
    for want in args.section:
        found = sections(text, want)
        if not found:
            print(f"{name}.md has no heading {want!r}; headings: "
                  f"{', '.join(h[2] for h in headings(text)[1:])}", file=sys.stderr)
            code = 2
        for body in found:
            print(f"[{name}.md > {want}]\n{body}\n")
    return code


def cmd_search(index, args) -> int:
    needle, hits = plain(" ".join(args.text)), 0
    for name in sorted(index["pages"]):
        current = ""
        for line in page_text(name).split("\n"):
            m = HEADING.match(line)
            if m:
                current = m.group(2)
            flat = plain(line)
            at = flat.find(needle)
            if at >= 0 and current not in ("Change log", "Related guidelines"):
                hits += 1
                if hits <= args.limit:
                    print(f"{name}.md > {current}: {flat[max(0, at - 60):at + 140]}")
    if hits > args.limit:
        print(f"... {hits - args.limit} more; --limit {hits}")
    if not hits:
        print("no match in the bundled pages")
    return 0 if hits else 1


def verify_text(index: dict, text: str) -> tuple[int, list[str]]:
    problems, count = [], 0
    for m in CITE.finditer(text):
        name, title, quote = m.group(1), m.group(2).strip(), m.group(3)
        if name not in index["pages"]:
            if name in index["omitted"]:
                problems.append(f"{name}.md is not bundled ({index['omitted'][name]}): nothing to cite")
            continue  # some other document's `x.md > y`
        count += 1
        found = sections(page_text(name), title)
        if not found:
            problems.append(f"{name}.md has no heading {title!r}")
        elif quote:
            body = plain("\n".join(found))
            pos = 0
            for part in ELLIPSIS.split(quote):
                part = plain(part).strip(" .")
                pos = body.find(part, pos)
                if pos < 0:
                    problems.append(f"{name}.md > {title}: not Apple's words: \"{quote}\"")
                    break
                pos += len(part)
    return count, problems


def cmd_verify(index, args) -> int:
    with open(args.file, encoding="utf-8") as fh:
        count, problems = verify_text(index, fh.read())
    for p in problems:
        print(f"FAIL: {p}")
    print(f"{count} citation(s), {len(problems)} problem(s)")
    return 1 if problems else 0


def bundle_problems(index: dict) -> list[str]:
    out = []
    have = {f[:-3] for f in os.listdir(PAGES) if f.endswith(".md")}
    out += [f"{n}: in pages/ but not in index.json" for n in sorted(have - set(index["pages"]))]
    out += [f"{n}: in index.json but not in pages/" for n in sorted(set(index["pages"]) - have)]
    out += [f"{n}: both bundled and omitted" for n in sorted(have & set(index["omitted"]))]
    for name in sorted(have & set(index["pages"])):
        text = page_text(name)
        if digest(text) != index["pages"][name]["sha256"]:
            out.append(f"{name}.md was edited by hand: the pages are verbatim, refresh them with sync")
        for m in LINK.finditer(text):
            if m.group(1) not in have:
                out.append(f"{name}.md links to {m.group(1)}.md, not bundled")
    used, words = set(), {}
    for t in index["topics"]:
        for w in [t["id"], *t["words"]]:
            if w in words:
                out.append(f"word {w!r} belongs to both {words[w]} and {t['id']}")
            words[w] = t["id"]
        for ref in t["skill"]:
            if not os.path.isfile(os.path.join(ROOT, "references", "mini-apps", ref.split(" ")[0])):
                out.append(f"topic {t['id']}: no references/mini-apps/{ref}")
        for r in t["read"]:
            used.add(r["page"])
            if r["page"] not in have:
                out.append(f"topic {t['id']}: page {r['page']} not bundled")
                continue
            out += [f"topic {t['id']}: {r['page']}.md has no heading {s!r}" for s in r["sections"]
                    if s != "*" and not sections(page_text(r["page"]), s)]
    out += [f"{n}.md: no topic routes to it" for n in sorted(have - used)]
    return out


def cmd_check(index, args) -> int:
    problems = bundle_problems(index)
    for p in problems:
        print(f"FAIL: {p}")
    if not problems:
        print(f"OK: {len(index['pages'])} HIG pages, {len(index['topics'])} topics consistent.")
    return 1 if problems else 0


def cmd_sync(index, args) -> int:
    src = os.path.join(args.source, "references", "hig")
    if not os.path.isdir(src):
        print(f"no references/hig in {args.source}", file=sys.stderr)
        return 2
    wanted, pages, changed = set(index["pages"]), {}, []
    for name in sorted(wanted):
        path = os.path.join(src, f"{name}.md")
        if not os.path.isfile(path):
            print(f"FAIL: upstream has no {name}.md; move it to `omitted` and fix its topics", file=sys.stderr)
            return 1
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        text = LINK.sub(lambda m: m.group(0) if m.group(1) in wanted else f"]({HIG_URL}{m.group(1)})", raw)
        top = re.search(r"^> Last change on Apple's site: (\S+)", text, re.M)
        url = re.search(r"^> Source: <(\S+)>", text, re.M)
        pages[name] = {"title": headings(text)[0][2], "url": url.group(1) if url else f"{HIG_URL}{name}",
                       "changed": top.group(1) if top else "", "sha256": digest(text)}
        if pages[name]["sha256"] != index["pages"][name].get("sha256"):
            changed.append(name)
        if args.write:
            os.makedirs(PAGES, exist_ok=True)
            with open(os.path.join(PAGES, f"{name}.md"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
    upstream = {f[:-3] for f in os.listdir(src) if f.endswith(".md")}
    for name in sorted(upstream - wanted - set(index["omitted"])):
        print(f"NEW upstream: {name}.md: add it to `pages` with a topic, or to `omitted` with a reason")
    print(f"{len(changed)} changed: {', '.join(changed) or '-'}")
    if args.write:
        rev = subprocess.run(["git", "-C", args.source, "rev-parse", "HEAD"], capture_output=True, text=True)
        index["pages"] = pages
        if rev.returncode == 0:
            index["meta"]["commit"] = rev.stdout.strip()
        with open(INDEX, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(index, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print("written; re-check the quotes in references/mini-apps/apple-design.md with `verify`")
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("topics", help="list the topics")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("route", help="what to read for these topics")
    p.add_argument("topic", nargs="+")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("show", help="a page's headings, or sections of it")
    p.add_argument("page")
    p.add_argument("-s", "--section", action="append")
    p.add_argument("--all", action="store_true", help="the whole page (up to 31 KB)")
    p = sub.add_parser("search", help="find a phrase")
    p.add_argument("text", nargs="+")
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("verify", help="check the HIG citations of a file")
    p.add_argument("file")
    sub.add_parser("check", help="bundle consistency")
    p = sub.add_parser("sync", help="refresh from a local apple-design-skill checkout")
    p.add_argument("--from", dest="source", required=True)
    p.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    try:
        return globals()[f"cmd_{args.cmd}"](load(), args)
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
