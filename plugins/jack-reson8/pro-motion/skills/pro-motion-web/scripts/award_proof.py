"""Check W1c winner eligibility. Read only the requested Awwwards listings.
Usage: python3 scripts/award_proof.py docs/site/award-mechanisms.md --minimum 6
Use --archive DIRECTORY for offline HTML snapshots named by slug (no extension).
"""
import argparse
import hashlib
import json
from datetime import date
import html
from pathlib import Path
import re
import subprocess

URL = "https://www.awwwards.com/sites/"
LINK = re.compile(r"https?://(?:www\.)?awwwards\.com/sites/([a-z0-9-]+)(?=[/?#\s)|>]|$)")
AWARD = re.compile(r"(Site of the Day|Site of the Month|Site of the Year|Developer Award|Honorable Mention)\s*[-–]\s*([^<]{1,40})")


def classify(body):
    title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    if not title or "Awwwards" not in title[1]:
        return False, "unrecognized page"
    if re.search(r"Awwwards Nominee\b", title[1], re.I):
        return False, "Nominee"
    headings = re.findall(r"<h[1-4]\b[^>]*>(.*?)</h[1-4]>", body, re.I | re.S)
    labels = [AWARD.search(html.unescape(re.sub(r"<[^>]+>", "", h)).strip()) for h in headings]
    found = [m[0].strip() for m in labels if m]
    return any(not a.startswith("Honorable") for a in found), ", ".join(found) or "check manually"


def fetch(slug):
    result = subprocess.run(["curl", "-fsS", "--max-time", "20", URL + slug],
                            check=True, capture_output=True, text=True)
    return result.stdout


def source_digest(text):
    return hashlib.sha256(text.split("## Verified by award_verify.py")[0].strip().encode()).hexdigest()


def proof_errors(document, minimum=6):
    source = document.read_text(encoding="utf8") if document.exists() else ""
    try:
        proof = json.loads(document.with_suffix(".proof.json").read_text(encoding="utf8"))
        if not isinstance(proof, dict) or proof.get("sha256") != source_digest(source):
            return ["award evidence changed. Refresh award_proof.py --save"]
        winners = {slug for slug, entry in proof["listings"].items() if entry["qualified"] is True}
    except (KeyError, TypeError, ValueError, AttributeError, OSError):
        return ["run award_proof.py on award-mechanisms.md with --minimum 6 --save"]
    rows = [row for row in source.split("## Verified by award_verify.py")[0].splitlines()
            if row.lstrip().startswith("|") and LINK.search(row)]
    timed = {slug for row in rows if re.search(r"\d\s*(?:ms|s\b|°|deg|px)", row)
             for slug in LINK.findall(row)}
    count = len(winners & timed)
    return [] if count >= minimum else [f"only {count} qualifying award records with timings, need {minimum}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--minimum", type=int, default=1)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--save", action="store_true", help="write companion .proof.json")
    args = parser.parse_args()
    results = {}
    source = args.document.read_text(encoding="utf8").split("## Verified by award_verify.py")[0]
    rows = [s for s in source.splitlines() if s.lstrip().startswith("|")]
    slugs = sorted(set(LINK.findall("\n".join(rows))))
    count = 0
    print("Archive" if args.archive else "Live", date.today(), "| W1c")
    for slug in slugs:
        try:
            body = (args.archive / slug).read_text(encoding="utf8") if args.archive else fetch(slug)
            ok, label = classify(body)
        except (OSError, UnicodeError, subprocess.SubprocessError) as exc:
            ok, label = False, str(exc)
        results[slug] = {"qualified": ok, "award": label if ok else "not counted"}
        count += ok
        print("+" if ok else "-", slug, label)
    print(f"{count}/{len(slugs)} qualifying listings. Check site identities and versions separately.")
    if args.save:
        record = {"date": date.today().isoformat(), "mode": "archive" if args.archive else "live",
                  "sha256": source_digest(source), "listings": results}
        args.document.with_suffix(".proof.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")
    return int(count < max(args.minimum, 1))


if __name__ == "__main__":
    raise SystemExit(main())
