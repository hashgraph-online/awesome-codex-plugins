#!/usr/bin/env python3
"""Fetch public App Store reviews and sort them into patient concerns.

usage: reviews.py [--country us] [--pages 10] [--out reviews.json] APPID=Name ...
"""
import argparse, collections, json, random, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

THEMES = {
    "Billing and refunds": r"charg|\bbill(s|ed|ing)?\b|refund|subscri|membership|money back|hidden (fee|cost)|\bfees?\b",
    "Appointments that fall through": r"no.?show|never (showed|called|came)|cancel(l?ed|s|l?ing)? (my|the|our|on|her|his|last|appoint)|resched|wait(ed|ing)|availab|didn.t (show|call)",
    "Insurance that matches": r"insurance|in.network|out of network|coverage|co-?pay|covered",
    "Logging in and app bugs": r"log.?in|log.?on|password|sign.?in|crash|freez|froze|glitch|\bbugs?\b|error|won.t (load|open|work)|doesn.t work|not work",
    "Prescriptions on time": r"prescri|medication|refill|pharmac|\bmeds?\b|antibiotic",
    "Reaching a real person": r"customer (service|support|care)|respon[ds]|no (one|body)|support|communicat|get back|phone number|chat ?bot|\bbot\b",
}


def page(job):
    app, name, country, n = job
    url = f"https://itunes.apple.com/{country}/rss/customerreviews/page={n}/id={app}/sortby=mostrecent/json"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                e = json.load(r)["feed"].get("entry", [])
            e = [e] if isinstance(e, dict) else e
            return True, [dict(id=x["id"]["label"], app=name, date=x["updated"]["label"][:10],
                               stars=int(x["im:rating"]["label"]), title=x["title"]["label"],
                               body=x["content"]["label"]) for x in e if "im:rating" in x]
        except Exception:
            time.sleep(1 + attempt)
    return False, []


def theme(r):
    if r["stars"] >= 4:
        return "Loved it"
    text = (r["title"] + " " + r["body"]).lower()
    hits = {k: len(re.findall(v, text)) for k, v in THEMES.items()}
    best = max(hits, key=hits.get)
    return best if hits[best] else "Other"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apps", nargs="+", metavar="APPID=Name")
    ap.add_argument("--country", default="us")
    ap.add_argument("--pages", type=int, default=10)
    ap.add_argument("--out", default="reviews.json")
    a = ap.parse_args()
    apps = [s.split("=", 1) if "=" in s else (s, s) for s in a.apps]
    jobs = [(i, n, a.country, p) for i, n in apps for p in range(1, min(a.pages, 10) + 1)]
    t = time.time()
    with ThreadPoolExecutor(4) as pool:
        res = list(pool.map(page, jobs))
    rows = list({r["id"]: r for ok, rs in res for r in rs}.values())
    for r in rows:
        r["theme"] = theme(r)
        del r["id"]
    json.dump(rows, open(a.out, "w"), ensure_ascii=False, indent=1)
    failed = sum(not ok for ok, _ in res)
    print(f"{len(rows)} reviews from {len(apps)} apps in {time.time() - t:.0f} s, {failed} of {len(jobs)} requests failed")
    if rows:
        print("dates", min(r["date"] for r in rows), "to", max(r["date"] for r in rows))
    for k, n in collections.Counter(r["theme"] for r in rows).most_common():
        print(f"{n:6}  {k}")
    low = [r for r in rows if r["stars"] <= 3]
    print("\nSpot check these labels:")
    for r in random.Random(1).sample(low, min(40, len(low))):
        print(f"  [{r['theme']}] {r['stars']} {r['date']} {(r['title'] + ' / ' + r['body'])[:160]!r}")


if __name__ == "__main__":
    main()
