#!/usr/bin/env python3
"""List local practices from Overture Maps, then count homepage signals in aggregate.

practices.py list --bbox W,S,E,N --release 2026-12-16.0 --out listings.json
practices.py scan --in listings.json --out scan.json
"""
import argparse, collections, json, re, subprocess, sys, tempfile, time, urllib.request, urllib.robotparser
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

AGENT = "practice-scan"  # the name robots.txt rules are matched against
BUCKET = "https://overturemaps-us-west-2.s3.amazonaws.com/"
TYPES = {"dental": "dental|dentist|orthodon|endodont|periodont", "medspa": "medical_spa", "chiro": "chiropract",
         "pt": "physical_therapy", "derm": "dermatolog"}
SHARED = re.compile(r"(^|\.)(facebook|instagram|yelp|google|linktr|healthgrades|zocdoc|webmd|vitals|tiktok|wixsite)\.")
TOOLS = """zocdoc.com nexhealth localmed.com janeapp.com mindbodyonline healcode boulevard.io joinblvd blvd.co vagaro.com
calendly.com acuityscheduling flexbook.me opencare.com modento.io dental4.me tebra.com patientpop.com phreesia. clientsecure.me
glossgenius aestheticrecord zenoti fresha.com squareup.com/appointments book.squareup.com square.site book.getweave.com
scheduling.getweave leadconnectorhq.com/widget/booking msgsndr.com/widget/booking allinone.dental ema.md adit.com myoryx.com
myaestheticspro.com mangomint.com patientconnect365.com patientviewer.com chirotouch.com mypatientnow.com mypatientvisit.com
betterhealthcare.co optimantra.com carestack.com modmedapp.com promptemr.com doctible.com schedulewidget.com waveortho.com
nextpatient.co ikonemr.com joinmoxie.com healow.com portraitcare.com theschedulingapp.com chirohd.com direct-book.com
booker.com identalcloud.com""".split()
# patterns run on lower-cased html
SIGNALS = {k: re.compile(v) for k, v in {
    "asks to book": r"(book|schedule)( an?)?( appointment)? online|book now|online (booking|scheduling)|request an? appointment|(book|schedule) (an |your )?appointment",
    "map": r"google\.com/maps|maps\.google|goo\.gl/maps|maps\.app",
    "local schema": r'"@type"\s*:\s*\[?\s*"(dentist|localbusiness|medicalbusiness|medicalclinic|physician|chiropract\w*|dayspa|healthandbeautybusiness|physicaltherapy|dermatolog\w*|medicalorganization|beautysalon)',
    "faq schema": r"faqpage", "blog": r'href="[^"]*/(blog|articles|news|resources)',
    "facebook": r"facebook\.com/(?!tr)", "instagram": r"instagram\.com/", "youtube": r"youtube\.com/(@|c|user)", "tiktok": r"tiktok\.com/@",
    "google ads tag": r"\baw-\d{8,}|googleadservices|gtag_report_conversion", "meta pixel": r"connect\.facebook\.net|fbq\(",
    "reviews": r"testimonial|birdeye|trustindex|(patient|client|google|our|read|leave|see) reviews?|5.star|five.star|reviews</a>",
    "before and after": r"before (and|&amp;|&) after|smile gallery", "insurance": r"insurance",
    "chat": r"embed\.tawk\.to|livechatinc|widget\.intercom|js\.driftt|tidio\.co|connect\.podium|leadconnectorhq|msgsndr|smith\.ai|simplifeye|webchat",
    "call tracking": r"callrail|calltrk|ctm\.js|tctm\.co|calltrackingmetrics|whatconverts|marchex"}.items()}


def listing(a):
    try:
        import duckdb
    except ImportError:
        sys.exit("list needs duckdb: pip install duckdb")
    w, s, e, n = map(float, a.bbox.split(","))
    if not re.fullmatch(r"[\d.-]+", a.release):
        sys.exit("release looks like 2026-12-16.0")
    xml = urllib.request.urlopen(f"{BUCKET}?list-type=2&prefix=release/{a.release}/theme=places/type=place/", timeout=60).read().decode()
    files = [BUCKET + k for k in re.findall("<Key>(.*?)</Key>", xml) if k.endswith("parquet")]
    if not files:
        sys.exit(f"no place files for release {a.release}. Current releases: https://docs.overturemaps.org/release/latest/")
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; set enable_progress_bar=false; set threads=16")
    rows = con.execute(f"""select cast(taxonomy as varchar), websites from read_parquet({files!r})
        where bbox.xmin between {w} and {e} and bbox.ymin between {s} and {n} and len(websites) > 0
        and regexp_matches(cast(taxonomy as varchar), '{"|".join(TYPES.values())}')""").fetchall()
    out = {}
    for tax, sites in rows:
        host = urlparse(sites[0]).netloc.lower()
        kind = next(k for k, v in TYPES.items() if re.search(v, tax))
        if host and not SHARED.search(host):
            out.setdefault(host.removeprefix("www."), {"site": sites[0], "type": kind})
    json.dump(list(out.values()), open(a.out, "w"), indent=1)
    print(f"{len(rows)} listings with a website, {len(out)} separate sites:", dict(collections.Counter(v["type"] for v in out.values())))


def curl(url, path):
    # listing urls are untrusted: http(s) only, on redirects too
    r = subprocess.run(["curl", "-sSL", "--proto", "=http,https", "--proto-redir", "=http,https", "--compressed", "-m", "15",
                        "--max-filesize", "4000000", "-A", f"Mozilla/5.0 (compatible; {AGENT}/0.1)",
                        "-o", path, "-w", "%{http_code}", "--", url], capture_output=True, text=True)
    return r.stdout[-3:]


def fetch(job):
    row, path = job
    if curl(urljoin(row["site"], "/robots.txt"), path + ".robots") == "200":
        robots = urllib.robotparser.RobotFileParser()
        robots.parse(open(path + ".robots", errors="ignore").read(500_000).splitlines())
        if not robots.can_fetch(AGENT, row["site"]):
            return row["type"], "robots", path
    return row["type"], curl(row["site"], path), path


def read(job):
    kind, code, path = job
    out = {"type": kind, "code": code, "ok": False}
    if code != "200":
        return out
    try:
        html = open(path, errors="ignore").read(1_500_000).lower()
    except OSError:
        return out
    if len(html) < 4000 or re.search(r"domain (is )?for sale|parked free|just a moment", html[:5000]):
        return out
    tool = any(t in html for t in TOOLS)
    sig = {k: bool(v.search(html)) for k, v in SIGNALS.items()}
    sig["asks to book"] |= tool
    return {**out, "ok": True, "links a booking tool": tool, **sig}


def scan(a):
    rows = json.load(open(a.infile))
    t = time.time()
    with tempfile.TemporaryDirectory() as d:
        with ThreadPoolExecutor(a.workers) as p:  # one request per site, so each site sees one visitor
            got = list(p.map(fetch, [(r, f"{d}/{i}.html") for i, r in enumerate(rows)]))
        with ProcessPoolExecutor() as p:
            res = list(p.map(read, got, chunksize=20))
    json.dump(res, open(a.out, "w"), indent=1)
    ok = [r for r in res if r["ok"]]
    print(f"{len(ok)} of {len(rows)} homepages read in {time.time() - t:.0f} s. Status codes:", dict(collections.Counter(r["code"] for r in res).most_common(6)))
    if not ok:
        return
    kinds = [k for k in TYPES if any(r["type"] == k for r in ok)]
    print(f"{'signal':24}{'all':>7}" + "".join(f"{k:>9}" for k in kinds))
    for s in sorted(["links a booking tool", *SIGNALS], key=lambda s: -sum(r[s] for r in ok)):
        pct = lambda g: f"{100 * sum(r[s] for r in g) / len(g):.0f}%"
        print(f"{s:24}{pct(ok):>7}" + "".join(f"{pct([r for r in ok if r['type'] == k]):>9}" for k in kinds))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("list"); l.add_argument("--bbox", required=True); l.add_argument("--release", required=True); l.add_argument("--out", default="listings.json"); l.set_defaults(fn=listing)
    s = sub.add_parser("scan"); s.add_argument("--in", dest="infile", default="listings.json"); s.add_argument("--out", default="scan.json"); s.add_argument("--workers", type=int, default=60); s.set_defaults(fn=scan)
    # allow "--bbox -80.4,..." despite the leading minus sign
    argv = sys.argv[1:]
    if "--bbox" in argv and argv.index("--bbox") + 1 < len(argv):
        i = argv.index("--bbox"); argv[i:i + 2] = ["--bbox=" + argv[i + 1]]
    a = ap.parse_args(argv); a.fn(a)


if __name__ == "__main__":
    main()
