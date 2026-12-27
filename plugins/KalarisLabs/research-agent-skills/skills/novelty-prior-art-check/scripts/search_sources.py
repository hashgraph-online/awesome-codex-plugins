#!/usr/bin/env python3
"""Search papers, grants, trials and patents for prior work, and write a search log.

One call runs every query against every selected source, with per-source rate limits,
HTTP timeouts, retries on 429/5xx, and an on-disk cache. Every (source, query) pair gets a
log row with status ok | empty | error | skipped, so "nothing found" can be told apart from
"not searched". Results are normalised to one record shape with a resolvable identifier.

Sources (ids for --sources):
    openalex  OpenAlex works            (papers, all fields)
    s2        Semantic Scholar papers   (papers; S2_API_KEY optional)
    arxiv     arXiv Atom API            (preprints; 1 request / 3 s)
    reporter  NIH RePORTER v2           (funded NIH projects)
    nsf       NSF Award Search API      (funded NSF awards)
    cordis    CORDIS search (JSON)      (EU-funded projects)
    ctgov     ClinicalTrials.gov API v2 (registered trials)
    lens      Lens.org patent API       (patents; needs LENS_API_TOKEN, else skipped)

Usage:
    python search_sources.py --query "graph neural network protein stability" \\
        --query "GNN thermostability prediction" --sources openalex,s2,arxiv --limit 10 --json hits.json
    python search_sources.py --queries queries.txt --sources all --json hits.json
    python search_sources.py --parse-only openalex saved_response.json   # offline parser check

Environment: OPENALEX_API_KEY, S2_API_KEY, LENS_API_TOKEN (all optional; never printed).
Exit codes: 0 every requested (source, query) ran (ok or empty); 1 at least one errored or was
skipped, so the search is incomplete; 2 bad input. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET  # noqa: S405  (Atom from export.arxiv.org; no DTD/entity use)
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

UA = "research-agent-skills-novelty-prior-art-check/1.0 (https://github.com/KalarisLabs/research-agent-skills)"
TIMEOUT = 30
SNIPPET = 400
ALL_SOURCES = ["openalex", "s2", "arxiv", "reporter", "nsf", "cordis", "ctgov", "lens"]
# Minimum seconds between two requests to the same source (see references/facts.yaml).
MIN_INTERVAL = {"openalex": 0.2, "s2": 1.1, "arxiv": 3.1, "reporter": 1.1, "nsf": 1.0,
                "cordis": 1.0, "ctgov": 1.2, "lens": 1.0}
KIND = {"openalex": "paper", "s2": "paper", "arxiv": "preprint", "reporter": "grant", "nsf": "grant",
        "cordis": "grant", "ctgov": "trial", "lens": "patent"}
_last_call: dict[str, float] = {}


class SourceSkipped(Exception):
    """Raised when a source cannot run (missing credential); the log records why."""


# ----------------------------------------------------------------- HTTP + cache
def _cache_path(cache_dir: Path | None, key: str) -> Path | None:
    """Return the cache file for a request key, or None when caching is off."""
    if cache_dir is None:
        return None
    return cache_dir / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".json")


def fetch(source: str, url: str, *, body: dict | None = None, headers: dict | None = None,
          cache_dir: Path | None = None, ttl_hours: float = 168, retries: int = 3, raw: bool = False):
    """GET (or POST JSON when body is given) with rate limit, retries and cache; return parsed JSON or text."""
    key = json.dumps([url, body], sort_keys=True)
    cp = _cache_path(cache_dir, key)
    if cp and cp.exists() and (time.time() - cp.stat().st_mtime) < ttl_hours * 3600:
        cached = json.loads(cp.read_text(encoding="utf-8"))
        return cached["payload"]
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    hdrs.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    for attempt in range(retries):
        wait = MIN_INTERVAL.get(source, 1.0) - (time.time() - _last_call.get(source, 0.0))
        if wait > 0:
            time.sleep(wait)
        _last_call[source] = time.time()
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs, method="POST" if body is not None else "GET")
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310  (allow-listed hosts only)
                text = r.read().decode("utf-8", errors="replace")
            payload = text if raw else json.loads(text)
            if cp:
                cp.parent.mkdir(parents=True, exist_ok=True)
                cp.write_text(json.dumps({"url": _redact(url), "payload": payload}), encoding="utf-8")
            return payload
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                ra = exc.headers.get("Retry-After", "") if exc.headers else ""
                time.sleep(min(int(ra), 60) if ra.isdigit() else 2 ** attempt * 3)
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if attempt < retries - 1:
                time.sleep(2 ** attempt * 2)
                continue
            raise
    raise urllib.error.URLError("retries exhausted")


def _redact(url: str) -> str:
    """Remove credentials from a URL before it is logged or cached."""
    return re.sub(r"(api_key|token|key)=[^&]+", r"\1=REDACTED", url)


def _snip(text: str | None) -> str:
    """Collapse whitespace and truncate a text field for the report."""
    text = " ".join((text or "").split())
    return text[:SNIPPET] + ("..." if len(text) > SNIPPET else "")


def _rec(source: str, rid: str, id_type: str, title: str, year, url: str, snippet: str = "", **extra) -> dict:
    """Build one normalised result record."""
    return {"source": source, "kind": KIND[source], "id": rid, "id_type": id_type, "title": " ".join((title or "").split()),
            "year": int(year) if str(year or "").isdigit() else None, "url": url, "snippet": _snip(snippet),
            "extra": {k: v for k, v in extra.items() if v not in (None, "", [])}}


# ----------------------------------------------------------------- parsers (pure, tested offline)
def openalex_abstract(inv: dict | None) -> str:
    """Rebuild an abstract from OpenAlex's abstract_inverted_index."""
    if not inv:
        return ""
    pos = [(i, w) for w, idx in inv.items() for i in idx]
    return " ".join(w for _, w in sorted(pos))


def parse_openalex(payload: dict) -> tuple[list[dict], int | None]:
    """Parse an OpenAlex /works response."""
    out = []
    for w in payload.get("results") or []:
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        wid = (w.get("id") or "").rsplit("/", 1)[-1]
        rid, id_type = (doi, "doi") if doi else (wid, "openalex")
        out.append(_rec("openalex", rid, id_type, w.get("title"), w.get("publication_year"),
                        f"https://doi.org/{doi}" if doi else (w.get("id") or ""),
                        openalex_abstract(w.get("abstract_inverted_index")), openalex_id=wid, type=w.get("type")))
    return out, (payload.get("meta") or {}).get("count")


def parse_s2(payload: dict) -> tuple[list[dict], int | None]:
    """Parse a Semantic Scholar /graph/v1/paper/search response."""
    out = []
    for p in payload.get("data") or []:
        ext = p.get("externalIds") or {}
        if ext.get("DOI"):
            rid, id_type = ext["DOI"], "doi"
        elif ext.get("ArXiv"):
            rid, id_type = ext["ArXiv"], "arxiv"
        else:
            rid, id_type = p.get("paperId", ""), "s2"
        out.append(_rec("s2", rid, id_type, p.get("title"), p.get("year"),
                        p.get("url") or f"https://www.semanticscholar.org/paper/{p.get('paperId', '')}",
                        p.get("abstract"), s2_id=p.get("paperId"), pmid=ext.get("PubMed")))
    return out, payload.get("total")


ATOM = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}


def parse_arxiv(text: str) -> tuple[list[dict], int | None]:
    """Parse an arXiv Atom feed; an entry titled 'Error' means the query was malformed."""
    root = ET.fromstring(text.encode("utf-8"))  # noqa: S314
    entries = root.findall("a:entry", ATOM)
    if len(entries) == 1 and (entries[0].findtext("a:title", "", ATOM) or "").strip() == "Error":
        raise ValueError("arXiv returned an Error entry: " + _snip(entries[0].findtext("a:summary", "", ATOM)))
    out = []
    for e in entries:
        aid = re.sub(r"v\d+$", "", (e.findtext("a:id", "", ATOM) or "").rsplit("/abs/", 1)[-1])
        out.append(_rec("arxiv", aid, "arxiv", e.findtext("a:title", "", ATOM),
                        (e.findtext("a:published", "", ATOM) or "")[:4], f"https://arxiv.org/abs/{aid}",
                        e.findtext("a:summary", "", ATOM)))
    total = root.findtext("os:totalResults", None, ATOM)
    return out, int(total) if total and total.isdigit() else None


def parse_reporter(payload: dict) -> tuple[list[dict], int | None]:
    """Parse an NIH RePORTER v2 projects/search response."""
    out = []
    for p in payload.get("results") or []:
        appl = str(p.get("appl_id") or "")
        out.append(_rec("reporter", p.get("project_num") or appl, "nih_project_num", p.get("project_title"),
                        p.get("fiscal_year"), f"https://reporter.nih.gov/project-details/{appl}",
                        p.get("abstract_text"), appl_id=appl, pi=p.get("contact_pi_name"),
                        org=(p.get("organization") or {}).get("org_name")))
    return out, (payload.get("meta") or {}).get("total")


def parse_nsf(payload: dict) -> tuple[list[dict], int | None]:
    """Parse an NSF Award Search API awards.json response."""
    resp = payload.get("response") or {}
    out = []
    for a in resp.get("award") or []:
        start = a.get("startDate") or ""
        year = start[-4:] if re.match(r"\d\d/\d\d/\d{4}$", start) else None
        out.append(_rec("nsf", str(a.get("id", "")), "nsf_award", a.get("title"), year,
                        f"https://www.nsf.gov/awardsearch/showAward?AWD_ID={a.get('id', '')}", a.get("abstractText"),
                        pi=" ".join(x for x in (a.get("piFirstName"), a.get("piLastName")) if x),
                        awardee=a.get("awardeeName")))
    return out, (resp.get("metadata") or {}).get("totalCount")


def parse_cordis(payload: dict) -> tuple[list[dict], int | None]:
    """Parse a CORDIS search?format=json response (projects only)."""
    content = payload.get("content") or {}
    out = []
    for h in content.get("hits") or []:
        s = h.get("source") or {}
        if s.get("contenttype") not in (None, "project"):
            continue
        out.append(_rec("cordis", str(s.get("id", "")), "cordis_project", s.get("title"),
                        (s.get("startDate") or "")[:4], f"https://cordis.europa.eu/project/id/{s.get('id', '')}",
                        s.get("objective") or s.get("teaser"), acronym=s.get("acronym"), status=s.get("status")))
    return out, (content.get("header") or {}).get("total")


def parse_ctgov(payload: dict) -> tuple[list[dict], int | None]:
    """Parse a ClinicalTrials.gov API v2 /studies response."""
    out = []
    for st in payload.get("studies") or []:
        ps = st.get("protocolSection") or {}
        ident, status = ps.get("identificationModule") or {}, ps.get("statusModule") or {}
        nct = ident.get("nctId", "")
        out.append(_rec("ctgov", nct, "nct", ident.get("briefTitle"),
                        ((status.get("startDateStruct") or {}).get("date") or "")[:4],
                        f"https://clinicaltrials.gov/study/{nct}",
                        (ps.get("descriptionModule") or {}).get("briefSummary"), status=status.get("overallStatus")))
    return out, payload.get("totalCount")


def _first_text(v) -> str:
    """Return the first text value from a Lens field that may be a list of {text: ...} objects."""
    if isinstance(v, list):
        v = v[0] if v else ""
    if isinstance(v, dict):
        return v.get("text", "")
    return v or ""


def parse_lens(payload: dict) -> tuple[list[dict], int | None]:
    """Parse a Lens.org /patent/search response."""
    out = []
    for p in payload.get("data") or []:
        biblio = p.get("biblio") or {}
        ref = biblio.get("publication_reference") or {}
        pub_no = "".join(str(ref.get(k, "")) for k in ("jurisdiction", "doc_number", "kind"))
        lens_id = p.get("lens_id", "")
        out.append(_rec("lens", pub_no or lens_id, "patent_pub_no" if pub_no else "lens_id",
                        _first_text(biblio.get("invention_title")), (p.get("date_published") or ref.get("date") or "")[:4],
                        f"https://www.lens.org/lens/patent/{lens_id}", _first_text(p.get("abstract")), lens_id=lens_id))
    return out, payload.get("total")


PARSERS = {"openalex": parse_openalex, "s2": parse_s2, "arxiv": parse_arxiv, "reporter": parse_reporter,
           "nsf": parse_nsf, "cordis": parse_cordis, "ctgov": parse_ctgov, "lens": parse_lens}


# ----------------------------------------------------------------- request builders
def arxiv_query(q: str) -> str:
    """Turn a keyword query into an arXiv search_query: quoted phrases kept, other words ANDed over all fields."""
    phrases = re.findall(r'"([^"]+)"', q)
    words = re.sub(r'"[^"]+"', " ", q).split()
    terms = [f'all:"{p}"' for p in phrases] + [f"all:{w}" for w in words if re.match(r"^[\w-]+$", w)]
    return " AND ".join(terms)


def nsf_keyword(q: str) -> str:
    """NSF ORs bare words (observed 2026-12-18), so AND them unless the user already wrote a boolean query."""
    if re.search(r"\b(AND|OR|NOT)\b", q):
        return q
    phrases = [f'"{p}"' for p in re.findall(r'"([^"]+)"', q)]
    words = re.sub(r'"[^"]+"', " ", q).split()
    return " AND ".join(phrases + words)


def build_request(source: str, q: str, limit: int) -> tuple[str, dict | None, dict]:
    """Return (url, json_body_or_None, headers) for one source and query."""
    enc = urllib.parse.urlencode
    if source == "openalex":
        params = {"search": q, "per-page": limit,
                  "select": "id,doi,title,publication_year,type,abstract_inverted_index"}
        if os.environ.get("OPENALEX_API_KEY"):
            params["api_key"] = os.environ["OPENALEX_API_KEY"]
        return "https://api.openalex.org/works?" + enc(params), None, {}
    if source == "s2":
        hdr = {"x-api-key": os.environ["S2_API_KEY"]} if os.environ.get("S2_API_KEY") else {}
        return ("https://api.semanticscholar.org/graph/v1/paper/search?"
                + enc({"query": q, "limit": limit, "fields": "title,year,externalIds,abstract,url"}), None, hdr)
    if source == "arxiv":
        return ("https://export.arxiv.org/api/query?"
                + enc({"search_query": arxiv_query(q), "start": 0, "max_results": limit}), None, {})
    if source == "reporter":
        body = {"criteria": {"advanced_text_search": {"operator": "and", "search_field": "projecttitle,terms,abstracttext",
                                                      "search_text": q}},
                "include_fields": ["ApplId", "ProjectNum", "ProjectTitle", "FiscalYear", "AbstractText",
                                   "ContactPiName", "Organization"],
                "offset": 0, "limit": limit}
        return "https://api.reporter.nih.gov/v2/projects/search", body, {}
    if source == "nsf":
        fields = "id,title,startDate,abstractText,piFirstName,piLastName,awardeeName"
        return ("https://api.nsf.gov/services/v1/awards.json?"
                + enc({"keyword": nsf_keyword(q), "printFields": fields, "rpp": min(limit, 25), "offset": 1}), None, {})
    if source == "cordis":
        terms = " AND ".join(f"'{w}'" for w in re.findall(r"[\w-]+", q))
        return ("https://cordis.europa.eu/search?"
                + enc({"q": f"contenttype='project' AND {terms}", "format": "json", "p": 1, "num": limit}), None, {})
    if source == "ctgov":
        return ("https://clinicaltrials.gov/api/v2/studies?"
                + enc({"query.term": q, "pageSize": limit, "countTotal": "true",
                       "fields": "NCTId,BriefTitle,OverallStatus,StartDate,BriefSummary"}), None, {})
    if source == "lens":
        token = os.environ.get("LENS_API_TOKEN")
        if not token:
            raise SourceSkipped("LENS_API_TOKEN not set; request access at lens.org (see references/sources.md), "
                                "or run the manual patent searches listed in manual_searches")
        should = [{"match": {f: q}} for f in ("title", "abstract", "claim")]
        body = {"query": {"bool": {"should": should}}, "size": limit,
                "include": ["lens_id", "biblio.publication_reference", "biblio.invention_title", "abstract",
                            "date_published"]}
        return "https://api.lens.org/patent/search", body, {"Authorization": f"Bearer {token}"}
    raise ValueError(f"unknown source {source}")


def manual_searches(q: str) -> list[dict]:
    """Links for sources without an open API; the agent must run these by hand and log the outcome."""
    qq = urllib.parse.quote(q)
    return [{"source": "google_patents", "query": q, "url": f"https://patents.google.com/?q={qq}"},
            {"source": "lens_web", "query": q, "url": f"https://www.lens.org/lens/search/patent/list?q={qq}"}]


def run_one(source: str, q: str, limit: int, cache_dir: Path | None, ttl: float) -> tuple[dict, list[dict]]:
    """Run one (source, query) pair and return (log_row, results)."""
    at = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    row = {"source": source, "query": q, "at": at, "status": "", "n": 0, "total": None, "url": "", "error": ""}
    try:
        url, body, hdrs = build_request(source, q, limit)
        row["url"] = _redact(url)
        payload = fetch(source, url, body=body, headers=hdrs, cache_dir=cache_dir, ttl_hours=ttl, raw=source == "arxiv")
        results, total = PARSERS[source](payload)
    except SourceSkipped as exc:
        row.update(status="skipped", error=str(exc))
        return row, []
    except (urllib.error.URLError, TimeoutError, ValueError, ET.ParseError, json.JSONDecodeError) as exc:
        row.update(status="error", error=f"{type(exc).__name__}: {exc}"[:300])
        return row, []
    for r in results:
        r["query"] = q
    row.update(status="ok" if results else "empty", n=len(results), total=total)
    return row, results


def dedupe(results: list[dict]) -> list[dict]:
    """Merge records with the same (id_type, lower-cased id); keep every query and source that found them."""
    seen: dict[tuple[str, str], dict] = {}
    for r in results:
        k = (r["id_type"], r["id"].lower())
        if k in seen:
            hit = seen[k]
            hit.setdefault("found_by", [])
            hit["found_by"].append({"source": r["source"], "query": r["query"]})
            continue
        r["found_by"] = [{"source": r["source"], "query": r["query"]}]
        seen[k] = r
    return list(seen.values())


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", action="append", default=[], help="a query string (repeatable)")
    ap.add_argument("--queries", type=Path, help="file with one query per line (# comments allowed)")
    ap.add_argument("--sources", default="openalex,s2,arxiv,reporter,nsf,cordis,ctgov,lens",
                    help="comma list from: " + ",".join(ALL_SOURCES) + " (or 'all')")
    ap.add_argument("--limit", type=int, default=10, help="results per (source, query), 1-50 (default 10)")
    ap.add_argument("--json", type=Path, help="write the full report (log + results) here")
    ap.add_argument("--cache-dir", type=Path, default=Path(".cache/novelty-search"))
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--ttl-hours", type=float, default=168)
    ap.add_argument("--parse-only", nargs=2, metavar=("SOURCE", "FILE"), help="parse a saved response and exit")
    args = ap.parse_args(argv)

    if args.parse_only:
        src, path = args.parse_only
        if src not in PARSERS:
            print(f"error: unknown source {src}", file=sys.stderr)
            return 2
        text = Path(path).read_text(encoding="utf-8")
        results, total = PARSERS[src](text if src == "arxiv" else json.loads(text))
        print(json.dumps({"total": total, "results": results}, indent=2, ensure_ascii=False))
        return 0

    queries = list(args.query)
    if args.queries:
        try:
            queries += [ln.strip() for ln in args.queries.read_text(encoding="utf-8").splitlines()
                        if ln.strip() and not ln.lstrip().startswith("#")]
        except OSError as exc:
            print(f"error: cannot read {args.queries}: {exc}", file=sys.stderr)
            return 2
    sources = ALL_SOURCES if args.sources == "all" else [s.strip() for s in args.sources.split(",") if s.strip()]
    bad = [s for s in sources if s not in ALL_SOURCES]
    if not queries or bad or not 1 <= args.limit <= 50:
        print(f"error: need >=1 query, known sources (unknown: {bad}), and 1 <= --limit <= 50", file=sys.stderr)
        return 2

    cache = None if args.no_cache else args.cache_dir
    log, results = [], []
    for q in queries:
        for s in sources:
            row, res = run_one(s, q, args.limit, cache, args.ttl_hours)
            log.append(row)
            results += res
            print(f"{row['status']:<8} {s:<9} n={row['n']:<3} total={row['total']}  {q[:60]}"
                  + (f"  [{row['error'][:90]}]" if row["error"] else ""))
    merged = dedupe(results)
    report = {"generated": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
              "queries": queries, "sources": sources, "log": log, "results": merged,
              "manual_searches": [m for q in queries for m in manual_searches(q)],
              "summary": {"rows": len(log), "ok": sum(r["status"] == "ok" for r in log),
                          "empty": sum(r["status"] == "empty" for r in log),
                          "error": sum(r["status"] == "error" for r in log),
                          "skipped": sum(r["status"] == "skipped" for r in log), "unique_results": len(merged)}}
    if args.json:
        args.json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    s = report["summary"]
    print(f"\n{s['rows']} searches: {s['ok']} ok, {s['empty']} empty, {s['error']} error, {s['skipped']} skipped; "
          f"{s['unique_results']} unique records")
    return 1 if s["error"] or s["skipped"] else 0


if __name__ == "__main__":
    sys.exit(main())
