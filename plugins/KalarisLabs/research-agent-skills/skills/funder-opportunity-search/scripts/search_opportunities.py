#!/usr/bin/env python3
"""Search public funding-opportunity and awarded-project sources and write a logged, normalised result.

Sources (all read-only, no API key; verified 2026-12-22):
  grants      Grants.gov  POST https://api.grants.gov/v1/api/search2 and /fetchOpportunity
  reporter    NIH RePORTER POST https://api.reporter.nih.gov/v2/projects/search (past awarded projects)
  nsf-awards  NSF Awards GET https://api.nsf.gov/services/v1/awards.json (past awarded projects)

A search hit is only a pointer. A hit never proves an opportunity is open: `closeDate` may be empty
(rolling), `oppStatus` can lag, and the call page must be fetched before anything is stated.
Every result row therefore carries "deadline_verified": false until `--fetch-detail` reads the
opportunity synopsis; even then the user must confirm on the call page.

Usage:
    python search_opportunities.py grants "urban ecology" --status posted,forecasted --rows 10 --out result.json
    python search_opportunities.py grants --detail 364351
    python search_opportunities.py reporter "gut microbiome" --limit 10
    python search_opportunities.py nsf-awards "gut microbiome" --limit 10
    python search_opportunities.py grants "ecology" --dry-run        # print the request, no network

Exit codes: 0 = results written (an empty result is still 0 but says so), 1 = source error,
2 = usage error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

GRANTS_SEARCH = "https://api.grants.gov/v1/api/search2"
GRANTS_FETCH = "https://api.grants.gov/v1/api/fetchOpportunity"
REPORTER = "https://api.reporter.nih.gov/v2/projects/search"
NSF_AWARDS = "https://api.nsf.gov/services/v1/awards.json"
TIMEOUT = 30
UA = "research-agent-skills/funder-opportunity-search"


def _setup_console() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _http(url: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 (fixed https hosts above)
        return json.loads(resp.read().decode("utf-8"))


def build_grants_request(keyword: str, statuses: str, rows: int) -> dict:
    return {"keyword": keyword, "oppStatuses": "|".join(s.strip() for s in statuses.split(",") if s.strip()),
            "rows": rows}


def normalise_grants(resp: dict) -> list[dict]:
    """Map a search2 response to rows; keeps only fields seen in the live response."""
    out = []
    for h in (resp.get("data") or {}).get("oppHits", []) or []:
        out.append({
            "source": "grants.gov", "id": h.get("id"), "number": h.get("number"), "title": h.get("title"),
            "agency": h.get("agencyCode"), "open_date": h.get("openDate"), "close_date": h.get("closeDate") or None,
            "status": h.get("oppStatus"), "url": f"https://www.grants.gov/search-results-detail/{h.get('id')}",
            "deadline_verified": False,
            "note": "close_date empty means rolling or not stated: read the call" if not h.get("closeDate") else "",
        })
    return out


def normalise_detail(resp: dict) -> dict:
    d = resp.get("data") or {}
    s = d.get("synopsis") or {}
    return {"source": "grants.gov", "id": d.get("id"), "number": d.get("opportunityNumber"),
            "title": d.get("opportunityTitle"), "agency": s.get("agencyName"), "posting_date": s.get("postingDate"),
            "close_date": s.get("responseDate"), "award_ceiling": s.get("awardCeiling"),
            "award_floor": s.get("awardFloor"), "cost_sharing": s.get("costSharing"),
            "applicant_types": [a.get("description") for a in s.get("applicantTypes", []) or []],
            "url": f"https://www.grants.gov/search-results-detail/{d.get('id')}",
            "deadline_verified": False, "note": "synopsis fields; confirm on the full announcement document"}


def build_reporter_request(text: str, limit: int) -> dict:
    return {"criteria": {"advanced_text_search": {"operator": "and", "search_field": "projecttitle,terms,abstracttext",
                                                  "search_text": text}},
            "limit": limit, "offset": 0,
            "include_fields": ["ProjectNum", "ProjectTitle", "OpportunityNumber", "FiscalYear", "AwardAmount",
                               "AgencyIcFundings", "ProjectDetailUrl"]}


def normalise_reporter(resp: dict) -> list[dict]:
    return [{"source": "nih-reporter", "project_num": r.get("project_num"), "title": r.get("project_title"),
             "opportunity_number": r.get("opportunity_number"), "fiscal_year": r.get("fiscal_year"),
             "award_amount": r.get("award_amount"), "url": r.get("project_detail_url"),
             "note": "awarded project: evidence of what the funder pays for, not an open call"}
            for r in resp.get("results", []) or []]


def build_nsf_url(keyword: str, limit: int) -> str:
    q = urllib.parse.urlencode({"keyword": keyword, "rpp": min(limit, 25),
                                "printFields": "id,title,fundProgramName,startDate,estimatedTotalAmt"})
    return f"{NSF_AWARDS}?{q}"


def normalise_nsf(resp: dict) -> list[dict]:
    return [{"source": "nsf-awards", "id": a.get("id"), "title": a.get("title"), "program": a.get("fundProgramName"),
             "start_date": a.get("startDate"), "amount": a.get("estimatedTotalAmt"),
             "url": f"https://www.nsf.gov/awardsearch/show-award?AWD_ID={a.get('id')}",
             "note": "awarded project: evidence of what the funder pays for, not an open call"}
            for a in (resp.get("response") or {}).get("award", []) or []]


def main(argv: list[str] | None = None) -> int:
    _setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", choices=["grants", "reporter", "nsf-awards"])
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--status", default="posted,forecasted", help="grants: comma list of posted,forecasted,closed,archived")
    ap.add_argument("--rows", "--limit", dest="rows", type=int, default=10)
    ap.add_argument("--detail", help="grants: fetch one opportunity id (synopsis)")
    ap.add_argument("--out", help="write the JSON result here")
    ap.add_argument("--dry-run", action="store_true", help="print the request and exit")
    a = ap.parse_args(argv)
    if not a.query and not a.detail:
        print("error: give a query (or --detail ID)", file=sys.stderr)
        return 2
    if a.rows < 1 or a.rows > 100:
        print("error: --rows must be 1..100", file=sys.stderr)
        return 2
    if a.detail and a.source != "grants":
        print("error: --detail only works with source 'grants'", file=sys.stderr)
        return 2
    if a.detail and not a.detail.isdigit():
        print("error: --detail takes the numeric opportunity id", file=sys.stderr)
        return 2

    if a.source == "grants" and a.detail:
        url, body = GRANTS_FETCH, {"opportunityId": int(a.detail)}
    elif a.source == "grants":
        url, body = GRANTS_SEARCH, build_grants_request(a.query, a.status, a.rows)
    elif a.source == "reporter":
        url, body = REPORTER, build_reporter_request(a.query, a.rows)
    else:
        url, body = build_nsf_url(a.query, a.rows), None
    if a.dry_run:
        print(json.dumps({"url": url, "body": body}, indent=2))
        return 0
    try:
        resp = _http(url, body)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"error: {a.source} request failed: {exc}", file=sys.stderr)
        return 1
    if a.source == "grants" and a.detail:
        rows = [normalise_detail(resp)]
    elif a.source == "grants":
        rows = normalise_grants(resp)
    elif a.source == "reporter":
        rows = normalise_reporter(resp)
    else:
        rows = normalise_nsf(resp)
    result = {"source": a.source, "query": a.query or a.detail, "retrieved": dt.date.today().isoformat(),
              "request": {"url": url, "body": body}, "count": len(rows), "results": rows,
              "empty": not rows, "reminder": "A hit is not an open call. Fetch the call page and quote its limits."}
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
