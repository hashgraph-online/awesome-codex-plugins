#!/usr/bin/env python3
"""List the JSON-LD blocks of a page (URL or HTML file) with their types and parse errors."""
import argparse
import json
import sys

from _common import USER_AGENTS, run_on_html
from _html import Page


def types_of(node):
    """Collect @type values of a top level node or of every node in its @graph."""
    if isinstance(node, list):
        return [found for item in node for found in types_of(item)]
    if not isinstance(node, dict):
        return []
    own = node.get("@type", [])
    return (own if isinstance(own, list) else [own]) + types_of(node.get("@graph", []))


def blocks(html, *_):
    result = []
    for index, raw in enumerate(Page(html).jsonld):
        block = {"index": index, "types": [], "errors": [], "data": None}
        try:
            data = json.loads(raw.strip(), strict=False)
        except ValueError as error:
            block["errors"].append(f"invalid JSON: {error}")
            block["raw"] = raw.strip()[:500]
        else:
            block["data"] = data
            block["types"] = types_of(data)
            nodes = data if isinstance(data, list) else [data]
            if not all(isinstance(node, dict) and "@context" in node for node in nodes):
                block["errors"].append("missing @context")
            if not block["types"]:
                block["errors"].append("missing @type")
        result.append(block)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="URL or local HTML file")
    parser.add_argument("--as", dest="agent", choices=sorted(USER_AGENTS), default="browser")
    args = parser.parse_args(argv)
    return run_on_html(args.target, args.agent, blocks)


if __name__ == "__main__":
    sys.exit(main())
