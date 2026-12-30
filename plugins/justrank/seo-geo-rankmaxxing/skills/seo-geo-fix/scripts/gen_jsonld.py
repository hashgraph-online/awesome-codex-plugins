#!/usr/bin/env python3
"""Build one JSON-LD block from facts supplied as JSON.

Usage: gen_jsonld.py --type TYPE --input data.json [--script]

The script only reshapes what the input says. It never fills in a missing fact: a missing
required field is an error (exit 2), so ask the site owner for it.
"""
import argparse
import json
import sys

REQUIRED = {
    "Organization": ("name", "url"),
    "LocalBusiness": ("name", "address", "telephone", "url"),
    "WebSite": ("name", "url"),
    "BreadcrumbList": ("items",),
    "Article": ("headline", "author", "datePublished"),
    "FAQPage": ("questions",),
    "Product": ("name", "offers"),
}
# A more specific schema.org type may be given as "@type" in the input.
SUBTYPES_ALLOWED = ("Organization", "LocalBusiness", "Article")


def typed(value, kind):
    """Give a plain object its schema.org type; leave strings and typed objects alone."""
    if isinstance(value, dict):
        return {"@type": kind, **value}
    if isinstance(value, list):
        return [typed(item, kind) for item in value]
    return value


def need(data, keys, where):
    missing = [key for key in keys if not (isinstance(data, dict) and data.get(key) not in (None, "", [], {}))]
    if missing:
        raise ValueError(f"{where}: missing {', '.join(missing)}")


def build(kind, data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    need(data, REQUIRED[kind], kind)
    subtype = data.get("@type") if kind in SUBTYPES_ALLOWED else None
    body = {key: value for key, value in data.items()
            if key not in ("@context", "@type") and value not in (None, "", [], {})}

    if "address" in body:
        body["address"] = typed(body["address"], "PostalAddress")
    if "geo" in body:
        body["geo"] = typed(body["geo"], "GeoCoordinates")
    if "aggregateRating" in body:
        need(body["aggregateRating"], ("ratingValue",), "aggregateRating")
        if not (body["aggregateRating"].get("reviewCount") or body["aggregateRating"].get("ratingCount")):
            raise ValueError("aggregateRating: missing reviewCount or ratingCount")
        body["aggregateRating"] = typed(body["aggregateRating"], "AggregateRating")

    if kind == "BreadcrumbList":
        items = body.pop("items")
        for number, item in enumerate(items, 1):
            need(item, ("name", "url"), f"items[{number}]")
        body["itemListElement"] = [
            {"@type": "ListItem", "position": number, "name": item["name"], "item": item["url"]}
            for number, item in enumerate(items, 1)
        ]
    elif kind == "FAQPage":
        questions = body.pop("questions")
        for number, item in enumerate(questions, 1):
            need(item, ("question", "answer"), f"questions[{number}]")
        body["mainEntity"] = [
            {"@type": "Question", "name": item["question"],
             "acceptedAnswer": {"@type": "Answer", "text": item["answer"]}}
            for item in questions
        ]
    elif kind == "Article":
        author = body["author"]
        body["author"] = {"@type": "Person", "name": author} if isinstance(author, str) else typed(author, "Person")
        if "publisher" in body:
            body["publisher"] = typed(body["publisher"], "Organization")
    elif kind == "Product":
        offers = body["offers"] if isinstance(body["offers"], list) else [body["offers"]]
        for offer in offers:
            need(offer, ("price", "priceCurrency"), "offers")
        body["offers"] = typed(body["offers"], "Offer")
        if "brand" in body:
            brand = body["brand"]
            body["brand"] = {"@type": "Brand", "name": brand} if isinstance(brand, str) else typed(brand, "Brand")

    return {"@context": "https://schema.org", "@type": subtype or kind, **body}


def render(block, wrap):
    text = json.dumps(block, ensure_ascii=False, indent=2)
    if not wrap:
        return text
    # "<" never needs to be literal inside JSON strings; escaping it keeps "</script>" harmless.
    return '<script type="application/ld+json">\n' + text.replace("<", "\\u003c") + "\n</script>"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a JSON-LD block.")
    parser.add_argument("--type", required=True, choices=sorted(REQUIRED), dest="kind")
    parser.add_argument("--input", required=True, help="JSON file, or - for stdin")
    parser.add_argument("--script", action="store_true", help="wrap in a script tag for pasting into HTML")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            data = json.load(sys.stdin)
        else:
            with open(args.input, encoding="utf-8") as handle:
                data = json.load(handle)
        print(render(build(args.kind, data), args.script))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
