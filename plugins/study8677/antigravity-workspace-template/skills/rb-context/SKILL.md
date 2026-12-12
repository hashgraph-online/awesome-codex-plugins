---
name: rb-context
description: Use RepoBrain to locate unfamiliar code, trace an error or request across services, or check which callers a change could affect. Use before editing when the relevant files or repositories are unclear. Skip routine edits in known files.
---

# Retrieve code evidence

Use `rb-context` from the selected checkout or project directory. It returns
local JSON without another model, a refresh, or a required `rb init`. On a
host with only MCP, use the configured `get_context` tool instead. Reserve
`rb-ask` for an explicitly requested, separate model-generated answer.

## Locate the code

Start with the strongest clues already in the task, diff, editor, or stack
trace. Examples below are alternatives. Replace the identifiers and paths
with real ones from the project.

```bash
rb-context --anchor submitRefund
rb-context --workspace ./web --workspace ./api --workspace ./worker --anchor submitRefund
rb-context --anchor PoolTimeout --anchor APITimeoutError
rb-context --project ./shop.json --file web:src/orders.ts --anchor submitRefund --impact
```

- Batch literal symbols, paths, event names, or short error fragments with
  repeated `--anchor`. Quote each value as data and omit secrets. With no exact
  clue, try `--task` using likely code vocabulary in the repository's language.
- A local `.repobrain/project.json` can select checkouts under the workspace.
  Use `--project` only for a trusted manifest within the user's authorized scope.
  Never add neighboring repositories merely because they share a parent.
- `--file` limits starting locations. Related files can still surface.
  Repeated `--repo` IDs restrict the entire search, including related services.
  Use `--impact` when changing a contract or checking potential consumers.

## Decide what to inspect next

Read `repos`, `partial`, and the omitted counts alongside `evidence`.
Check out-of-date knowledge against current source. Resolve link indices
within this response. Matching routes, RPCs and topics are candidates.
Verify the service, version, broker or binding before asserting a connection.
Runtime outcomes require runtime evidence.

If a branch is missing, open the cited file or expand relevant `ref` values
together in the same scope. Substitute the references from the first result.

```bash
rb-context --project ./shop.json --expand "$ref1" --expand "$ref2"
```

Keep expansion separate from search terms, file filters and impact analysis.
If a ref is stale, repeat the original query. If evidence is omitted, narrow
the query or increase `--budget` within the available context.

Exit 3 means partial coverage. Parse stdout and identify unavailable checkouts.
On other errors, inspect stderr. If the tool is unavailable or a search misses,
use focused source reads or a different anchor within scope. Do not infer
absence from an incomplete search or automatically run setup or refresh.
