#!/usr/bin/env python3
"""List local practices from Overture Maps, then count homepage signals in aggregate.

practices.py list --bbox W,S,E,N --release 2026-12-16.0 --out listings.json
practices.py scan --in listings.json --out scan.json
"""
import argparse, asyncio, collections, ipaddress, json, re, sys, tempfile, time, urllib.request, urllib.robotparser
import aiohttp
from yarl import URL
from concurrent.futures import ProcessPoolExecutor
from urllib.parse import urlparse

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
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
        sys.exit("expected a valid west,south,east,north bounding box")
    if not re.fullmatch(r"[\d.-]+", a.release):
        sys.exit("release looks like 2026-12-16.0")
    xml = urllib.request.urlopen(f"{BUCKET}?list-type=2&prefix=release/{a.release}/theme=places/type=place/", timeout=60).read().decode()
    files = [BUCKET + k for k in re.findall("<Key>(.*?)</Key>", xml) if k.endswith("parquet")]
    if not files:
        sys.exit(f"no place files for release {a.release}. Current releases: https://docs.overturemaps.org/release/latest/")
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; set enable_progress_bar=false; set threads=16")
    rows = practice_rows(con, files, w, s, e, n)
    out = {}
    for tax, sites in rows:
        host = urlparse(sites[0]).netloc.lower()
        kind = next(k for k, v in TYPES.items() if re.search(v, tax))
        if host and not SHARED.search(host):
            out.setdefault(host.removeprefix("www."), {"site": sites[0], "type": kind})
    with open(a.out, "w") as output:
        json.dump(list(out.values()), output, indent=1)
    print(f"{len(rows)} listings with a website, {len(out)} separate sites:", dict(collections.Counter(v["type"] for v in out.values())))


def practice_rows(con, files, west, south, east, north):
    from duckdb import ColumnExpression as col, ConstantExpression as literal, FunctionExpression as fn
    from duckdb.sqltypes import VARCHAR

    places = con.read_parquet(files)
    lon = fn("struct_extract", col("bbox"), literal("xmin"))
    lat = fn("struct_extract", col("bbox"), literal("ymin"))
    area = (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)
    category = col("taxonomy").cast(VARCHAR)
    matches = fn("regexp_matches", category, literal("|".join(TYPES.values())))
    has_site = fn("len", col("websites")) > 0
    return places.filter(area & matches & has_site).select(category, col("websites")).fetchall()


def require_public(address):
    ip = ipaddress.ip_address(address)
    if (not ip.is_global or ip.is_multicast or ip.is_reserved
            or getattr(ip, "ipv4_mapped", None) or "%" in address):
        raise ValueError("expected a public web address")


class PublicResolver(aiohttp.ThreadedResolver):
    async def resolve(self, *args, **kwargs):
        # The connector consumes these exact records, without a second DNS lookup.
        answers = await super().resolve(*args, **kwargs)
        for answer in answers:
            require_public(answer["host"])
        return answers


def check_target(target):
    if target.scheme not in ("http", "https") or not target.host or target.user is not None:
        raise ValueError("expected an HTTP(S) website without credentials")
    # aiohttp can connect to IP literals without asking its resolver.
    if ":" in target.host or re.fullmatch(r"[0-9.]+", target.host):
        require_public(target.host)


async def download(session, url, path):
    try:
        target = URL(url)
        for _ in range(6):
            check_target(target)
            async with session.get(target, allow_redirects=False) as response:
                if response.status in (301, 302, 303, 307, 308) and response.headers.get("Location"):
                    target = target.join(URL(response.headers["Location"]))
                    continue
                if response.status == 200:
                    size = 0
                    with open(path, "wb") as output:
                        async for chunk in response.content.iter_chunked(65536):
                            size += len(chunk)
                            if size > 4_000_000:
                                return "oversize"
                            output.write(chunk)
                return str(response.status)
    except (aiohttp.ClientError, OSError, ValueError, asyncio.TimeoutError):
        return "unavailable"
    return "redirect-limit"


async def fetch(session, row, path):
    try:
        target = URL(row["site"])
        check_target(target)
    except (TypeError, ValueError):
        return row["type"], "blocked", path
    status = await download(session, target.origin() / "robots.txt", path + ".robots")
    if status == "200":
        robots = urllib.robotparser.RobotFileParser()
        with open(path + ".robots", errors="ignore") as source:
            robots.parse(source.read(500_000).splitlines())
        if not robots.can_fetch(AGENT, row["site"]):
            return row["type"], "robots", path
    elif status not in ("404", "410"):
        return row["type"], "robots", path
    return row["type"], await download(session, target, path), path


async def fetch_sites(rows, folder, workers):
    if workers < 1:
        raise ValueError("workers must be positive")
    connector = aiohttp.TCPConnector(resolver=PublicResolver(), limit=workers, limit_per_host=1)
    async with aiohttp.ClientSession(connector=connector, timeout=aiohttp.ClientTimeout(total=15),
                                     cookie_jar=aiohttp.DummyCookieJar(), trust_env=False,
                                     headers={"User-Agent": f"Mozilla/5.0 (compatible; {AGENT}/0.1)"}) as session:
        limit = asyncio.Semaphore(workers)

        async def one(i, row):
            async with limit:
                return await fetch(session, row, f"{folder}/{i}.html")

        return await asyncio.gather(*(one(i, row) for i, row in enumerate(rows)))


def read(job):
    kind, code, path = job
    out = {"type": kind, "code": code, "ok": False}
    if code != "200":
        return out
    try:
        with open(path, errors="ignore") as source:
            html = source.read(1_500_000).lower()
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
        got = asyncio.run(fetch_sites(rows, d, a.workers))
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
