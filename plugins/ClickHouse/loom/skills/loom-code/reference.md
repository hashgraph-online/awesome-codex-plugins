# loom-code — full reference

The complete substitution table, result-reading rules and the verification gate. `SKILL.md` carries the short form; open this file only when a row below is what you need.


> When this plugin is installed, the `loom-code-shunt` PreToolUse hook answers
> two kinds of call from the index inside an indexed repo by default: a whole-file read
> of a file over 800 lines (`Read`, or `cat`, `bat`, `less`, `more`, `nl` or `tac` in
> the shell) is refused with the file's declarations, and a one-file grep for a symbol
> (`Grep`, or `grep` in the shell) with its definition, once per symbol per session.
> It answers only for files unchanged since the indexed commit: files your checkout
> changed, targeted reads (`head`, `tail`, `sed -n` slices), tree-wide greps, shell
> commands of several parts and anything the index does not answer in full run. The
> refusal is the result, not an error; the identical call again runs. With
> `LOOM_SHUNT_READ_CAP` set, a ranged read longer than the cap is refused with the
> declarations in its span, at most twice per file per session. A
> `loom_code_rename_plan` call runs with the files your checkout changed since the
> indexed commit added to its `changed_paths`, so the plan leaves them alone.
> `LOOM_CODE_SHUNT=off` or `git config loom.codeShunt off` turns it off.

Ops below are named by their dotted name. A listed one is the MCP tool
`loom_<op>` with dots as underscores (`code.symbol` → `loom_code_symbol`);
one your tool list does not show (`code.test_gate`, `code.trace`,
`code.verify`, `code.history`, `code.why`, `code.review_brief`,
`code.catch_up`) runs through `loom_op {op, arguments}`.

The index answers for the indexed commit (`as_of`): merged code. Your own
edits and commits since then are not in it — read or grep those files, and
hand the diff to `code.impact` / `code.test_gate`, which compute its reach
against the indexed graph.

## About to reach for a default? Substitute.

The expensive case is not a hard question — it is the reflexive Grep/Read
that needs no thought. Catch these:

| About to… | Use instead | Why |
|---|---|---|
| Grep a **symbol name** across the tree | `code.symbol` | definition + signature + doc in one call; grep hands you N call sites to eyeball |
| Grep a **concept** ("where do we retry s3 uploads") | `code.search` | ranked semantic+lexical; grep only matches the words you guessed |
| Answer "**who calls X**" by grepping the name | `code.callers` | compiler-exact (scip tier); grep cannot tell a call from a comment, string, or same-named overload |
| Judge "**is it safe to change X**" | `code.impact` | transitive radius + tests that reach it + files that usually co-change |
| Review your **own uncommitted diff** before finishing | `code.impact` with `files=[...]` and/or `diff=<your diff>` | the index can't see your working tree, but it computes what the diff touches against the base graph — blast radius, tests to run, and co-change partners your change did NOT touch |
| Say **"done"** on a change without naming its tests | `code.test_gate` with `files=[...]` and/or `diff=<your diff>` | the tests to run in evidence order — a test you edited, a test a coverage run measured executing a touched definition, the test file named after a Python module you changed, a test a call chain links to one, the stem partner of a file you changed, the mined test map, and with fewer than four of those the tests that call other definitions of the edited files — each with a `run` command when derivable (never guessed); at most four leads (a chain through other definitions, a test-map row, a neighbour) are named beside the other rows, with a lower bound on the rest in `tests_unnamed`; plus `untested`: touched definitions a coverage run measured unexecuted, and `unlinked`: ones the index links no test to (not proof that none runs them). Run the tests (a `coverage` test was measured executing the changed code, a `static_call` test is linked to it by a call chain and usually, not always, runs it, the other kinds are about the file); write a test for the untested rows or say why not |
| Run **`gh pr create`** on a change | `code.pr_check` with the title, body, changed paths, symbols and the issues it closes | a verdict over loom's PR ledgers — `duplicate_of` when an open PR is already doing this or a merged one already did (check main before you push), `related` to read first, `none` to open it — each item with state and evidence lines (files shared, same issue closed, a backport of yours); a title alone never reads as a duplicate |
| Push a change to **Markdown that names code** | `loom docs check --changed` in the shell | parses each Markdown file the branch adds or changes as Loom would store it and checks its anchors and links against the indexed trunk, storing nothing; fix every finding it counts (exit 1) before pushing |
| Paste-and-eyeball a **stack trace** | `code.trace` | every frame resolved to its definition in one call, trace order preserved |
| Convince yourself a **claim about the code is true** ("nothing calls X", "A reaches B", "this file defines Y") before acting on it | `code.verify` | a three-valued verdict with evidence — and it will NOT say "refuted" from an absence (the graph is a floor); it says "not_established" and names what it couldn't see, so you don't act on a false negative |
| Read whole files to understand one function | `code.symbol`, then read only the returned span | the file is not the unit of an answer |
| Read a whole file to see **what is in it** | `code.outline` with `path="src/F.cpp"` | every declaration with its line span in source order, ~1.5K tokens for a 9,000-line file; then Read the one span (offset/limit) or `code.symbol` the name. A 200+ line class from `code.symbol` arrives the same way: skeleton + member outline, not a 12K-char join |
| Open a file to see the **function around a grep hit** (`path:line`) | `code.symbol` with `name="src/F.cpp:123"`, or `code.enclosing` with `include_body=true` for many hits | the innermost function containing that line, body included, in one call — no file read |
| Grep an **exact literal/error string** | `code.grep` | same exactness, but each hit arrives with its enclosing symbol, and unindexed fixture files don't pollute the list; `neighbours=true` on the same `code.grep` call adds callers / callees / tests / citing docs per enclosing function |
| Rename a symbol by **editing each reference** | `code.rename_plan` with `name` and `new_name` (the code hook adds the files your checkout changed as `changed_paths`) | a git-apply diff of every reference the index binds, plus the sites it could not bind; files in `changed_paths` are never edited |
| Draw **callers, a change or modules** for the user | `code.diagram` with `kind` (`calls`, `change`, `module`, or `service` for a `repo_group`) | a Mermaid diagram whose edges come only from index rows; paste `mermaid` unchanged in a mermaid code block |
| Read **every file in a directory** | `code.read` with `prefix` and `token_budget`; `count_only=true` sizes it first | one bundle within the budget: whole files when they fit, else every file's outline plus the most-called bodies |
| Search or find callers **across several repositories** | `code.search` with `repo_group` (in place of `namespaces`); `code.callers` or `code.impact` with `repo_group` and `namespace` set to a member | one call over the group's member repositories; `code.repos` lists the groups each repository is in |
| Answer "**why is this line here**" or "**why does this code exist**" from `git blame` and a guess | `code.why` with `path`, `start_line` and `end_line`; the repository is the `namespace` you pass, or `repo` (the checkout's `owner/name`). For lines of your checkout, pass `at_commit`: the newest commit of HEAD that the default branch holds (`git merge-base HEAD origin/HEAD`), as `loom why` does, and the server places the lines at `as_of`. On `outside_indexed_head` call again without it: the line numbers are then read at `as_of` and may name other lines, as they may in a file your checkout changed since that commit; say so | the merged PRs that last changed the lines, the runs linked to them that you can read, with their goal, summary, checks and decisions, and the decisions linked to the file. `no_readable_run` means no run you can read is linked: none exists, or none is shared with you, and the answer does not say which; say that, never that no run made the change |
| **Review PR N**, or gather evidence for it, from its diff alone | `code.review_brief` with `pr_number`, and `open: true` while it is open | for an open PR, the brief of its head against its merge base; for a merged one, the brief built at its merge; and `runs`: the runs linked to the PR with their checks and requirement coverage, so a failing check or an uncovered requirement is named in the review |
| **Catch the person up** on an area by reading the log | `code.catch_up` with one of `prefix`, `path` or `symbol` | the PRs merged there since their last catch-up, oldest first and grouped by module, each with its headline, the runs linked to it and their checks. A read moves nothing; `remember: true` keeps the newest PR it lists as the person's position. Only when they ask to mark the area as read, repeat the read's call (same scope and `since`) with `until: <the read's until_at>` and `remember: true`, so a PR merged after the read stays unread |
| Work in an **unindexed repo or branch** | plain grep/rg — loom cedes this | no index, no answer; the abstentions will tell you |

## Reading a result

- A `code.search` result is a place: path, span, definition, `reason` (the
  rank each retrieval leg gave it) and up to two matching `lines`. Pass
  `bodies: "auto"` for source with `callees` (its immediate calls) and the
  risk annotations: `churn` (merged PRs touching the path — a FLOOR bounded
  by PR-history coverage), `amp` (1-hop caller count) and `tested` (a mapped
  test reaches it). A place without them says nothing about tests or callers.
- `abstain: true` is an answer — the index says "nothing relevant", and its
  precision on that call is measured. Do not retry with synonyms more than
  once; fall back to grep instead.
- The index holds merged commits, never uncommitted or unpushed work; `as_of`
  on every response names the branch/commit it reflects. The code hook answers
  only for files unchanged since `as_of`. A "not found" for a
  symbol you *just wrote* is expected, not a tool failure: read your own
  changes locally.
- Apply a rename plan by running its `patch_command`, which pipes the whole
  plan from the loom CLI to git apply; do not retype `diff` (a typed patch
  loses CRLF line endings and drifts over long diffs) unless the CLI is
  missing. A `mentions_count` above 0 means comments or strings still name
  the symbol.
- Caller/impact counts are floors, not totals: dynamic dispatch through
  function pointers is invisible to any static tier.
- An empty `code.impact` / `code.outline` names why in `verdict` (`code.verify`
  in `index_verdict`): `no_static_callers`, `no_indexed_paths` and
  `no_seeds_in_hunks` are **answers** (no static call reaches it; the change
  touches no indexed function) — do not grep to double-check them. Before you
  delete or rename a function without callers, read `registrations` and grep the
  name: a table, an event or a list can still call it. `code.impact` and
  `code.verify` (`unused`), for the first five functions, and `code.edit_context`
  list them when no direct call is recorded; `code.callers` (first five) and
  `code.symbol` (its first definition) list them with callers too. Only
  `not_covered` and `no_match` mean the index could not tell (`abstain: true`);
  grep then.

## Drafting a module's document

`code.draft_doc` (through `loom_op`) drafts a document for a directory or file from the
index: its entry points, public symbols, callers, callees and tests, each line cited, and
the decided team decisions on its files; in a shell, run
`loom docs from-code <path> --repo <owner/name>`. Every write is a draft: a person
publishes or rejects it on the Documents page; you cannot publish it, so tell the user where to
review it (`review_url`) and relay the row's `note`.

- `unchanged`: nothing changed since the last draft or the published text.
- `skipped` (`rejected`): a person rejected it at these inputs; send `again: true` for
  that one `path`, never with `tree`, and only when the user asks.
- `edited_since_draft`: people edited the published document; send `replace_edits: true`
  for that one `path`, never with `tree`, and only when the user asks: their edits are
  replaced.
- `tree: true` considers up to 10 modules a call (`max_documents`); pass `next_cursor` back
  as `cursor` until it is null. A `stopped` answer means the drafts cap: ask the user to
  review the waiting drafts.
- Refused on the trunk ("needs maintainer"): pass `namespace` with one the user writes.
- A note on a drafted document that names `loom docs from-code …` is its fix: run it,
  then a person publishes the new draft.

## The gate: a claim about the code needs a verdict, not a hunch

Before you state a structural fact — "nothing calls X", "A reaches B", "this
file defines Y", "removing this is safe" — run `code.verify` for it and act on
the verdict: `confirmed` / `refuted` carry evidence you can cite; `not_established`
means the graph could not see it (a floor, not a negative) and your sentence
must say so. `abstain: true` on a search is an answer, not a failure to retry.

When loom is unreachable, `as_of` is stale past a few minutes, or the path is
`not_covered`, do **not** present the claim as checked. Say it was **not
verified against the index**, fall back to grep for what grep can see, and
name what it cannot (dynamic dispatch, overloads). A degraded path is stated
out loud, never absorbed into a confident sentence.

## Stop rules

- One clear `code.search` hit plus one focused read of the returned span is
  enough — do not chain `code.callers` + `code.impact` + `code.history` as
  a ritual.
- If two loom calls in a row didn't move you forward, grep. Honestly ceding
  the queries loom loses keeps the wins trustworthy.
