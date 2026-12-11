# Performance and dependency versions

## Performance where it matters

When cost could affect a caller, identify the workload and limiting resource.
Follow the data through loops and across file, database and network boundaries.
Check for repeated reads, round trips, unnecessary copies and unbounded retained
state. Choose an algorithm and data structure that suit expected input size,
ordering and memory use. Bound the lifetime of a cache by the validity of its
inputs. Consider cancellation, duplicate work and stale results where callers
can overlap or retry.

For an optimization, compare the same representative input and conditions before
and after. Count operations when the claim is fewer reads or calls. Measure
elapsed time for a latency claim and peak memory for a memory claim. Keep the
caller-level check alongside that measurement. If execution is unavailable,
describe the expected complexity and the measurement still needed. Routine
changes can use their existing correctness checks.

The worked example below pairs a read count with checks for output order, empty
values, the first failure and cache lifetime.

### Reusing catalog lookups within one order stream

An order export attaches a label to each product ID as the consumer requests
the next line. Duplicate IDs appear on separate lines. An empty label is valid.
An unknown ID raises `KeyError` when the consumer reaches it. Each export sees
one immutable catalog snapshot, and a lookup has no caller-visible side effect.

The existing loop loads a label for every line. If catalog reads dominate the
cost, reuse successful lookups for the lifetime of one stream. A global cache
could outlive the snapshot. Fetching every distinct ID up front would consume
the stream early and could raise before returning earlier valid lines.

```pycon
>>> def labeled_lines(product_ids, load_label):
...     labels = {}
...     for product_id in product_ids:
...         if product_id not in labels:
...             labels[product_id] = load_label(product_id)
...         yield product_id, labels[product_id]

```

Compare reads on the same input. The empty label catches implementations that
use truthiness to decide whether a label was cached.

```pycon
>>> catalog = {"A": "", "B": "Blue"}
>>> reads = []
>>> def load_label(product_id):
...     reads.append(product_id)
...     return catalog[product_id]
>>> order = ["A", "B", "A"]
>>> original = [(product_id, load_label(product_id)) for product_id in order]
>>> original, reads
([('A', ''), ('B', 'Blue'), ('A', '')], ['A', 'B', 'A'])
>>> reads.clear()
>>> list(labeled_lines(iter(order), load_label)) == original
True
>>> reads
['A', 'B']

```

Check a second export after the catalog changes. Only the requested prefix is
read. The missing ID raises after the first valid result.

```pycon
>>> catalog["A"] = "Amber"
>>> reads.clear()
>>> rows = labeled_lines(iter(["A", "missing", "B"]), load_label)
>>> next(rows)
('A', 'Amber')
>>> next(rows)
Traceback (most recent call last):
...
KeyError: 'missing'
>>> reads
['A', 'missing']

```

This change reduced catalog reads from three to two for the measured input.
It retains one entry per distinct product until the stream closes. If distinct
IDs can exhaust memory, establish a working-set bound or keep the original
streaming lookup. End-to-end latency depends on the real catalog and workload.

Run the example from the Forge repository root with
`python -m doctest skills/zagrosi-implement/references/lookup-example.md`.

## Dependency versions

Start with the latest stable release of each direct dependency the change adds,
updates or builds on, including development tools and compilers. Check the
project's configured package registry or upstream release metadata when making
the choice. Record the source, version and date checked in the existing plan or
review. Read the upstream migration notes for breaking changes between the
installed and proposed versions. A documented minimum is a compatibility floor.
Keep it if the public API still supports it, and test that floor when affected.

Check runtime support, peer ranges and the APIs used by callers. Prefer the
newest compatible stable version. If a supported runtime, peer, reproducible bug
or explicit pin excludes a newer release, name the constraint, the chosen
version and what would allow the upgrade. Use a prerelease only by explicit
opt-in. When upstream is unavailable, identify the cached evidence and mark
current freshness unverified.

Use the repository's package manager, manifest conventions and lockfile policy.
Resolve the scoped change, review the lockfile diff, and verify the actual
installed version with the affected build or tests. Keep unrelated updates out
of the diff. A floating tag or a successful install alone cannot establish which
API the code exercised.

For example, suppose a build uses `example-linter`. In this fixture, the
registry lists 3.2.0 as stable, requiring Node 22, and 4.0.0-rc.1 as a preview.
The project's supported Node 20 runtime makes 2.9.1 its newest compatible stable
release. If the project's minimum rises to Node 22, evaluate the 3.x migration
and run the lint fixtures with 3.2.0. For an npm v3 lockfile, run this read-only
Node probe at the project root to compare the declared range, locked selection
and installed copy.

```javascript
const name = 'example-linter';
const declared = require('./package.json').devDependencies[name];
const locked = require('./package-lock.json').packages[`node_modules/${name}`].version;
const installed = require(`./node_modules/${name}/package.json`).version;
console.log(JSON.stringify({declared, locked, installed}));
```

Seeing `^2.3.0`, `2.9.1` and `2.5.0` means a passing local lint run exercised
2.5.0. Restore the locked install and rerun the build before reporting 2.9.1.
