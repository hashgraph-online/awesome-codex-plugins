#!/usr/bin/env python3
"""Pick the free directories that fit one business, best first. Standard library only.

Usage: select.py --country pl [--industry beauty] [--city "Kraków"] [--type local-service]
                 [--limit 20] [--data DIR]

Prints a JSON list of directory entries, each with `layer` (global, national, local, industry)
and `reason`.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

GENERAL = {"general", "business"}
GEO_RANK = {"high": 0, "medium": 1, "low": 2}
TYPES = ("local-service", "ecommerce", "b2b", "saas", "hospitality")


def slug_city(name):
    """Lowercase ASCII slug of a city name, spaces replaced with hyphens."""
    lowered = name.strip().lower().replace("ł", "l")
    decomposed = unicodedata.normalize("NFKD", lowered)
    ascii_only = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", "-", ascii_only)


def find_data(explicit):
    """The data directory: --data, RANKMAXXING_DATA, or `data/` above this file."""
    chosen = explicit or os.environ.get("RANKMAXXING_DATA")
    candidates = [Path(chosen)] if chosen else [p / "data" for p in Path(__file__).resolve().parents]
    for candidate in candidates:
        if (candidate / "citations" / "global.json").is_file():
            return candidate
    raise FileNotFoundError(
        "directory data not found: install the whole pack, or pass --data <pack>/data")


def load_entries(data, country):
    entries = json.loads((data / "citations" / "global.json").read_text(encoding="utf-8"))
    national = data / "citations" / f"{country.lower()}.json"
    if national.is_file():
        entries += json.loads(national.read_text(encoding="utf-8"))
    else:
        print(f"note: no directory list for country '{country}', global entries only",
              file=sys.stderr)
    return entries


def classify(entry, country, industry, city, business_type):
    """Return (layer, reason) when the entry fits the business, otherwise None."""
    scope = entry["scope"]
    wrong_type = business_type and business_type not in entry["business_types"]
    if scope == "global":
        reason = "global source that search engines and AI assistants read in every country"
        if wrong_type:
            reason += f"; not typical for {business_type}, check the notes"
        return "global", reason
    if wrong_type or entry["country"] not in (country, "global"):
        return None
    industries = set(entry["industries"])
    if scope == "industry":
        if industry in industries:
            return "industry", f"directory for the {industry} industry"
        return None
    if not industries & (GENERAL | {industry}):
        return None
    if scope == "national":
        return "national", f"nationwide directory in {country}"
    if city and scope == f"local:{city}":
        return "local", f"local directory for {city}"
    return None


def sort_key(entry):
    """Strongest first, then least manual work, then verified before unverified."""
    return (GEO_RANK[entry["geo_value"]], len(entry["human_steps"]),
            entry["last_verified"] is None, entry["name"].lower())


def select(entries, country, industry=None, city=None, business_type=None, limit=None):
    """Matching entries, best first. A limit never drops the global layer."""
    country = country.upper()
    city = slug_city(city) if city else None
    matches = []
    for entry in sorted(entries, key=sort_key):
        found = classify(entry, country, industry, city, business_type)
        if found:
            layer, reason = found
            reason += f"; {entry['geo_value']} value"
            if entry["last_verified"] is None:
                reason += "; not verified yet, confirm the add page first"
            matches.append({**entry, "layer": layer, "reason": reason})
    if limit is None:
        return matches
    room = limit - sum(m["layer"] == "global" for m in matches)
    kept = []
    for match in matches:
        if match["layer"] == "global":
            kept.append(match)
        elif room > 0:
            kept.append(match)
            room -= 1
    return kept


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pick directories that fit a business.")
    parser.add_argument("--country", required=True, help="ISO 3166 alpha-2 code, e.g. pl")
    parser.add_argument("--industry", help="industry tag, e.g. beauty")
    parser.add_argument("--city", help="city name, with or without diacritics")
    parser.add_argument("--type", dest="business_type", choices=TYPES)
    parser.add_argument("--limit", type=positive, help="at most this many; keeps all global ones")
    parser.add_argument("--data", help="path to the pack's data directory")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z]{2}", args.country):
        parser.error("--country must be a two letter code")
    try:
        data = find_data(args.data)
        entries = load_entries(data, args.country)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    industry = args.industry.strip().lower() if args.industry else None
    known = {tag for entry in entries for tag in entry["industries"]}
    if industry and industry not in known:
        parser.error(f"unknown industry '{industry}', use one of: {', '.join(sorted(known))}")
    result = select(entries, args.country, industry, args.city, args.business_type, args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
