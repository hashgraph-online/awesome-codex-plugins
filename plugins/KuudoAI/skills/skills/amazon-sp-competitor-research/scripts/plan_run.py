#!/usr/bin/env python3
"""Optional offline call estimate for one marketplace and one product condition.

Examples:
  python3 plan_run.py --asins 40 --summary --block-limit 50 --setup-calls 2
  python3 plan_run.py --keywords 3 --leaders 12 --reviews 5 --nodes 1
  python3 plan_run.py --asins 5 --estimates 10 --restrictions 5 --inbound 5 --prep 5
"""

import argparse
import json
from math import ceil

# Default requests/second and burst per operation. See references/amazon-sources.md.
RATES = {
    "searchCatalogItems": (2, 2),
    "getItemOffersBatch": (0.1, 1),
    "getCompetitiveSummary": (0.033, 1),
    "getItemReviewTopics": (1, 10),
    "getItemReviewTrends": (1, 10),
    "getBrowseNodeReviewTopics": (1, 10),
    "getBrowseNodeReturnTopics": (1, 10),
    "getBrowseNodeReviewTrends": (1, 10),
    "getBrowseNodeReturnTrends": (1, 10),
    "getMyFeesEstimates": (0.5, 1),
    "getListingsRestrictions": (5, 10),
    "getItemEligibilityPreview": (1, 1),
    "getPrepInstructions": (2, 30),
}


def plan(
    *,
    asins=0,
    keywords=0,
    pages=1,
    leaders=None,
    offers_only=False,
    business=False,
    summary=False,
    reviews=0,
    nodes=0,
    trends=False,
    estimates=0,
    restrictions=0,
    inbound=0,
    prep=0,
    block_limit=None,
    setup_calls=None,
):
    counts = (asins, keywords, reviews, nodes, estimates, restrictions, inbound, prep)
    if min(counts) < 0 or not any(counts):
        raise ValueError("Supply at least one positive count and no negative counts.")
    if not 1 <= pages <= 50:
        raise ValueError("Use 1 to 50 keyword pages.")
    if (block_limit is None) != (setup_calls is None):
        raise ValueError("Supply both the block limit and the setup calls per block.")
    if block_limit is not None and not 0 <= setup_calls < block_limit:
        raise ValueError("Reserve at least one data call after block setup.")

    # Direct ASINs are already deduplicated. Search pages include catalog summaries.
    search_pages = keywords * pages
    candidate_limit = search_pages * 20
    if leaders is not None and not 0 <= leaders <= candidate_limit:
        raise ValueError("Additional leaders must fit within the requested search pages.")
    extra = candidate_limit if leaders is None else leaders
    products = asins + extra
    batches = ceil(products / 20)
    calls = {
        "searchCatalogItems": search_pages + (0 if offers_only else ceil(asins / 20)),
        "getItemOffersBatch": batches * (2 if business else 1),
        "getCompetitiveSummary": batches if summary else 0,
        "getItemReviewTopics": reviews,
        "getItemReviewTrends": reviews if trends else 0,
        "getBrowseNodeReviewTopics": nodes,
        "getBrowseNodeReturnTopics": nodes,
        "getBrowseNodeReviewTrends": nodes if trends else 0,
        "getBrowseNodeReturnTrends": nodes if trends else 0,
        "getMyFeesEstimates": ceil(estimates / 20),
        "getListingsRestrictions": restrictions,
        "getItemEligibilityPreview": inbound,
        "getPrepInstructions": ceil(prep / 50),
    }
    calls = {op: count for op, count in calls.items() if count}
    waits = {}
    for op, count in calls.items():
        rate, burst = RATES[op]
        waits[op] = round(max(0, count - burst) / rate, 1)
    total = sum(calls.values())
    result = {
        "additional_leaders": extra,
        "leaders_are_upper_bound": bool(keywords and leaders is None),
        "calls_by_operation": calls,
        "data_calls": total,
        "default_rate_wait_seconds_by_operation": waits,
    }
    if block_limit is not None:
        capacity = block_limit - setup_calls
        blocks = ceil(total / capacity)
        result.update(
            data_calls_per_block=capacity,
            minimum_blocks=blocks,
            calls_including_setup=total + blocks * setup_calls,
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, help_text in {
        "asins": "distinct direct ASINs for product snapshots",
        "keywords": "search phrases",
        "reviews": "child ASINs for review topics",
        "nodes": "distinct feedback nodes for review and return topics",
        "estimates": "fee scenarios across ASINs, prices and channels",
        "restrictions": "ASINs for listing checks",
        "inbound": "ASINs for FBA inbound checks",
        "prep": "ASINs for prep in one destination",
    }.items():
        parser.add_argument("--" + name, type=int, default=0, help=help_text)
    parser.add_argument("--pages", type=int, default=1, help="pages per keyword")
    parser.add_argument(
        "--leaders", type=int, help="additional distinct hits to price, default all possible"
    )
    parser.add_argument("--offers-only", action="store_true", help="skip direct catalog lookups")
    parser.add_argument("--business", action="store_true", help="add business offer batches")
    parser.add_argument("--summary", action="store_true", help="add competitive summaries")
    parser.add_argument(
        "--trends", action="store_true", help="include trends for selected feedback"
    )
    parser.add_argument("--block-limit", type=int, help="provider tool calls per block")
    parser.add_argument("--setup-calls", type=int, help="scope and other overhead in each block")
    try:
        print(json.dumps(plan(**vars(parser.parse_args())), indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
