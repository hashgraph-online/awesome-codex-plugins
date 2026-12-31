"""Reproduce the BYD/Tesla preview. No keys, brand terms or paid searches sent."""
import json
from decimal import Decimal
from urllib.request import Request, urlopen

OPERATIONS = ("douyin.videos.search", "xiaohongshu.notes.search")


def metadata(tool, operation):
    field = {"find": "query", "describe": "capability"}[tool]
    request = Request("https://onefeedapi.com/mcp", data=json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": tool, "arguments": {field: operation}},
    }).encode(), headers={"Content-Type": "application/json",
                          "Accept": "application/json, text/event-stream"})
    with urlopen(request, timeout=15) as response:
        result = json.load(response)["result"]
    if result.get("isError"):
        raise ValueError("metadata unavailable")
    return json.loads(result["content"][0]["text"])


def preview(read=metadata):
    rows = ["operation | query | pages | max_price USD"]
    total = Decimal(0)
    for op in OPERATIONS:
        found = next(c for c in read("find", op)["capabilities"] if c["id"] == op)
        spec = read("describe", op)["get"]
        cap = spec["x-capability"]
        prices = cap["pricing"]
        if (cap["id"] != op or not any(p.get("name") == "query" for p in spec["parameters"])
                or prices["per"] != "call" or found["pricing"] != prices):
            raise ValueError("inconsistent metadata")
        ceiling = Decimal(str(prices["available_cap"]))
        if not ceiling.is_finite() or not ceiling >= Decimal(str(prices["max_charge"])) > 0:
            raise ValueError("invalid price")
        for brand in ("BYD", "Tesla"):
            rows.append(f"{op} | {brand} | 1 | {ceiling}")
            total += ceiling
    rows.append(f"Planned ceiling USD {total} | approved USD 0 | searches 0 | spent USD 0")
    return "\n".join(rows)


if __name__ == "__main__":
    try:
        print(preview())
    except (ArithmeticError, LookupError, OSError, StopIteration, TypeError, ValueError):
        raise SystemExit("Preview unavailable. No searches sent. Do not proceed.")
