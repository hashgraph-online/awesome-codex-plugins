"""Read-only fetch of one OSF registration: title, registration date, schema name and each answer labelled with its
question text. Output JSON feeds prereg_diff.py.

Usage:
  python osf_fetch.py w7a45 [--out prereg.json]
  python osf_fetch.py --from-file saved_response.json      (offline, used by tests)

Only GET requests to https://api.osf.io/v2 are made. No token is sent or needed for public registrations;
private/embargoed registrations return 401/403 and the script exits 2 with that message.

Exit codes: 0 ok, 1 registration fetched but has no answers, 2 usage/network/HTTP error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request

API = "https://api.osf.io/v2"


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.api+json", "User-Agent": "research-agent-skills/osf_fetch"})
    with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310 - fixed https host
        return json.load(r)


def labels_from_blocks(blocks: list[dict]) -> dict[str, str]:
    """Map registration_response_key -> question text (the preceding question-label in the same group)."""
    out, label_for_group = {}, {}
    for b in sorted(blocks, key=lambda x: x.get("index", 0)):
        t, grp = b.get("block_type"), b.get("schema_block_group_key")
        if t == "question-label":
            label_for_group[grp] = b.get("display_text") or ""
        elif b.get("registration_response_key"):
            out[b["registration_response_key"]] = label_for_group.get(grp, "") or b["registration_response_key"]
    return out


def build(reg: dict, blocks: list[dict], schema_name: str) -> dict:
    a = reg["attributes"]
    labels = labels_from_blocks(blocks)
    responses = a.get("registration_responses") or {}
    fields = {}
    for key, val in responses.items():
        if isinstance(val, list):
            val = "; ".join(v if isinstance(v, str) else (v.get("file_name") or json.dumps(v)) for v in val)
        fields[labels.get(key, key)] = (val or "").strip() if isinstance(val, str) else str(val)
    return {"id": reg.get("id"), "title": a.get("title"), "date_registered": a.get("date_registered"),
            "date_created": a.get("date_created"), "withdrawn": a.get("withdrawn"), "schema": schema_name,
            "fields": fields, "source": f"https://osf.io/{reg.get('id')}/"}


def fetch(reg_id: str) -> dict:
    reg = get(f"{API}/registrations/{reg_id}/")["data"]
    sch_url = reg["relationships"]["registration_schema"]["links"]["related"]["href"]
    sch = get(sch_url)["data"]
    blocks, url = [], f"{API}/schemas/registrations/{sch['id']}/schema_blocks/?page%5Bsize%5D=100"
    while url:
        page = get(url)
        blocks += [d["attributes"] for d in page["data"]]
        url = page.get("links", {}).get("next")
    return build(reg, blocks, sch["attributes"]["name"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("registration_id", nargs="?", help="5-character OSF GUID, e.g. w7a45")
    ap.add_argument("--from-file", help="JSON with keys registration, blocks, schema_name (offline)")
    ap.add_argument("--out", help="write JSON here")
    a = ap.parse_args(argv)
    try:
        if a.from_file:
            raw = json.load(open(a.from_file, encoding="utf-8-sig"))
            res = build(raw["registration"], raw["blocks"], raw.get("schema_name", ""))
        elif a.registration_id and re.fullmatch(r"[a-z0-9]{5}", a.registration_id.lower()):
            res = fetch(a.registration_id.lower())
        else:
            print("error: give a 5-character OSF id or --from-file", file=sys.stderr)
            return 2
    except urllib.error.HTTPError as exc:
        print(f"error: HTTP {exc.code} from OSF (private, embargoed, withdrawn or wrong id?)", file=sys.stderr)
        return 2
    except (urllib.error.URLError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(res, indent=2, ensure_ascii=False)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    else:
        print(text)
    return 0 if res["fields"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
