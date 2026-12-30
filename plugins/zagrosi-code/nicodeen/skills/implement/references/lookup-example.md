# Performance and dependency versions

## Performance where it matters

When cost could affect a caller, name the workload and the limiting resource. Follow the data through loops and
across file, database and network boundaries, looking for repeated reads, round trips, copies and unbounded
state. Choose a data structure for the expected size, ordering and memory. Bound a cache's life by the validity
of its inputs, and consider cancellation, duplicate work and stale results.

Compare the same representative input before and after: count operations for a claim of fewer reads, and measure
elapsed time for latency or peak memory for memory. Keep the caller-level check beside it:
[`workflow checks`](../../../docs/workflow.md#run-checks-side-by-side) runs the check, the measurement and then the full
suite. If you can't run it, state the expected complexity and the measurement still needed.

### Reusing catalog lookups within one order stream

An export attaches a label to each product ID as the consumer asks for the next line. IDs repeat, an empty label
is valid, and an unknown ID raises `KeyError` when the consumer reaches it. If catalog reads dominate, reuse
lookups for the life of one stream. A global cache could outlive the catalog snapshot, and fetching every ID up
front would consume the stream early and raise too soon.

```pycon
>>> def labeled_lines(product_ids, load_label):
...     labels = {}
...     for product_id in product_ids:
...         if product_id not in labels:
...             labels[product_id] = load_label(product_id)
...         yield product_id, labels[product_id]

```

Compare reads on the same input. The empty label catches a cache that tests truthiness.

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

A second export sees the changed catalog, reads only what is asked for, and raises after the first valid line.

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

Reads fell from three to two, for one entry per distinct product until the stream closes. If those could exhaust
memory, bound the cache or keep the original. From the nicodeen repository root, run the example with
`python -m doctest skills/implement/references/lookup-example.md`.

## Dependency versions

Start from the latest stable release of each direct dependency the change adds, updates or builds on,
development tools included. For npm and Python, `packages check NAME` looks at the version an install would take: its age,
known vulnerabilities, runtime and peer ranges. For others, use the project's registry. Record the source, version and
date in the plan or review. To move a package that is there, follow [Packages](../../packages/SKILL.md).
Keep a documented minimum if the API still supports it, and test that floor when affected.

If a runtime, peer, reproducible bug or pin rules out a newer release, name the constraint, the chosen version and
what would allow the upgrade. Use a prerelease only by explicit opt-in. Without upstream access, name the cached
evidence and mark freshness unverified.

Use the repository's package manager and lockfile policy. Review the lockfile diff, keep unrelated updates out,
and verify the installed version with the affected build or tests: a floating tag or a successful install
doesn't show which API ran.

For example, the registry lists `example-linter` 3.2.0 as stable, needing Node 22, and 4.0.0-rc.1 as a preview.
A project that supports Node 20 gets 2.9.1, its newest compatible stable release, until its minimum rises. For
an npm v3 lockfile, this read-only probe compares the declared range, locked selection and installed copy:

```javascript
const name = 'example-linter';
const declared = require('./package.json').devDependencies[name];
const locked = require('./package-lock.json').packages[`node_modules/${name}`].version;
const installed = require(`./node_modules/${name}/package.json`).version;
console.log(JSON.stringify({declared, locked, installed}));
```

`^2.3.0`, `2.9.1` and `2.5.0` mean a passing local run used 2.5.0: restore the locked install and run the build
again.
