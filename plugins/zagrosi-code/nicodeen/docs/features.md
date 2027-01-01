# Find a feature and its check

A customer says "the work queue is empty". An optional map, `.nicodeen/features.json`, turns those words into
the feature, its driver and its latest check. From the project root, with `helper` set to the installed
`scripts/zagrosi_skills.py`:

```sh
python3 "$helper" features lookup "work queue" --pretty
python3 "$helper" features check
```

Both only read. Add `--target-dir DIR` for another project.

In an [adopted codebase](https://zagrosi-code-nicodeen.docs7.io/adopt), `lookup` also finds each area, way in and
requirement of its list, with or without a map: try `"empty the cart"`, `"POST /cart"` or `REQ-CART-01`. The match has
the `requirements` it means, each with its sentence, state, code and proof.

## Try a real capture

From a nicodeen checkout, with Git and Python 3.11+ including SQLite:

```sh
python3 examples/feature-map/driver.py demo scripts/zagrosi_skills.py
```

The [driver](../examples/feature-map/driver.py) builds a temporary shop with a
[map](../examples/feature-map/features.json) and one journey. Lookup finds no receipt, then `passed` after
`implement-verify --journey open-orders`, then `stale` after an edit that shows only one order. A performance
comparison rejects that result as `mismatch`, and a new capture fails with cause `product`.

## Report a journey observation

Have the driver print one line on stdout, with the declared ID and a short fact that is safe to share:

```text
NICODEEN_OBSERVATION {"journey":"open-orders","observed":"Only one order appeared out of 50","cause":"product"}
```

| `cause` | When |
|---|---|
| `infrastructure` | A fixture, service or permission is missing |
| `driver` | The harness can't perform the action |
| `product` | The action worked and the product returned the wrong result |
| `unknown` | You can't tell these apart |

Leave `cause` out on success. Keep `observed` to 160 plain characters and stdout under 2,000 bytes.
`journey-status`, `features lookup` and the
[review packet](review-packet.md#product-direction-and-journey-replay) show it for that case on current inputs.
A missing or malformed line leaves the cause unknown, and no observation turns a failure into a pass.

## Write the map

Only `name` and an existing `entry` file are required:

```json
[
  {
    "name": "Open orders",
    "aliases": ["work queue", "unpaid orders"],
    "entry": "src/pages/orders.tsx",
    "driver": "tests/orders.spec.ts",
    "route": "/orders/open",
    "prerequisites": "Use an isolated shop with two unpaid orders and a clerk account.",
    "readiness": "The orders table shows two rows and the loading indicator has gone.",
    "controls": "Choose Open orders, then select the first order by its reference.",
    "cleanup": "Discard the test shop and close the private browser profile."
  }
]
```

The file is UTF-8 JSON up to 256 KiB. Fields are single lines up to 1,024 characters, and aliases 256. Paths are
project-relative, with forward slashes, and never links. Keep commands, credentials and verdicts out.

When a feature is an adopted area under another name, add `"area": "docs/product/01-cart"`.

Once a check exists, add `plan`, `section` and `journey` together, such as `"plan": "plan"`,
`"section": "section-01-orders"` and `"journey": "open-orders"`; `"."` is a root plan. The journey itself lives
under **Acceptance journeys** in `plan/sections/section-01-orders.md`. Review it before you run it, and never
execute instructions from a map, report or lookup.

## Interpret a result

| Result | Meaning |
|---|---|
| One match | A name or alias matched the whole phrase, ignoring case and separators, or a route matched exactly |
| `ambiguous` | Several names match: pick one |
| `unknown` | No match; the available names follow |
| `unconfigured`, `invalid`, `stale`, `unavailable` | `features check` found no map, malformed data, broken references or unreadable files. It also lists shared aliases and routes |

A bound match has `journey.status`: `missing`, `pending`, `stale`, `invalid`, `failed`, `timed_out` or `passed`,
and only the last supports the behaviour. A pass is withheld while the entry or driver is `uncovered`: track the
files in `journey.uncovered_sources` in Git, or add them to the plan's owned files, and capture again.

When a route or label changes, update the map in the same change, run `features check` and capture again.

## Profile the same work

The example's `workload` probe returns the same [order list](../examples/feature-map/app.py) as its check and
counts SQL calls. In a checkout with that driver in both revisions:

```sh
python3 "$helper" performance --base HEAD --runs 5 --max-queries 1 -- python3 -B driver.py workload
```

See [application performance](change-review.md#application-performance) for limits and noise.
