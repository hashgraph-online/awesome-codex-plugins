---
name: loom-code
description: >
  Use before you grep or open Loom-indexed code: how it works,
  where it is, who calls it, what a change touches, a Mermaid
  diagram. NOT for LOCAL-FIRST sessions.
---

# loom-code — the indexed answer before the grep reflex

If the startup primer says LOCAL-FIRST, use local grep/Read; the code guard
stands down. Use Loom only when asked about upstream, naming the indexed commit.

Before grep or Read, choose the tool below. Follow this routing even without hooks.

If a hook or the current prompt answers the question, reuse it. Skip code retrieval for
chat, memory-only questions and self-contained tasks. Use memory tools for saved decisions.
Find deferred tools with the client's tool search. Get only missing evidence, then stop.
A definition alone cannot establish callers. A quoted identifier or error need not mean
literal search.

## The tools (MCP names)

| Question | Call |
|---|---|
| where is X defined / its signature and doc | `loom_code_symbol` (`name`) |
| what could changing X affect | `loom_code_impact` (`name`, or the current diff) |
| who calls X | `loom_code_symbol`: its `lead` counts the callers and lists the first three; `loom_code_callers` for all or more hops |
| a concept ("where do we retry uploads") | `loom_code_search` with `query`. Use only listed `bodies` values. For one namespace with no cursor, use `paths` for file names only or `preview` for up to three verified lines per file. Use `auto` for source or paging. |
| an exact literal or error string | `loom_code_grep` (each hit with its enclosing symbol) |
| what is in a file | `loom_code_outline` (`path`) — then read one span |
| the function around a `path:line` | `loom_code_symbol` with `name="src/F.cpp:123"`, or `loom_code_enclosing` |
| how does X work, in prose, with citations | `loom_code_ask` |
| a bundle for a task (symbols, callers, tests, history) | `loom_code_context_pack` |
| callers, a change or modules as a Mermaid diagram | `code.diagram` through `loom_op` (`kind`); paste `mermaid` unchanged |
| a document for a module, when the user asks | `code.draft_doc` through `loom_op` (`repo`, `path`, `tree`): a cited draft a person publishes; relay its `note` |
| rename a symbol | `loom_code_rename_plan` (`name`, `new_name`); apply it by running its `patch_command` |
| why this line or code exists | `code.why` through `loom_op` (`path`, `start_line`, `end_line`, `at_commit`: `git merge-base HEAD origin/HEAD`); `no_readable_run`: say no run you can read is linked, not that none exists |
| review PR N or its evidence | `code.review_brief` through `loom_op` (`pr_number`; `open: true` while open) |
| catch me up on an area | `code.catch_up` through `loom_op` (`prefix`, `path` or `symbol`); `remember: true` only if the person asks to mark it read |
| the person asks to see their runs or the questions waiting for them | no tool: point them to the Runs page of the Loom dashboard, or `loom runs` / `loom questions` in their own terminal |

Pass `namespace` when the session primer names it. `org` comes from the token.
Grep UNCOMMITTED or unindexed files.

## Reading a result

- Treat paths as candidates. Report `partial` results and high `retrieval_risk`.
- `abstain: true` is an answer ("nothing relevant"); do not retry with synonyms more than once —
  grep instead. On `abstain_code` `unknown_namespace`, send one of the names in `did_you_mean`.
- An answer that says the repository is not indexed (`repo_not_indexed`) holds for
  every Loom code tool: use grep and Read for the rest of the session.
- `as_of` names the indexed commit. Line numbers are that commit's; when the
  session primer says your checkout is behind, report them as the index's. A
  `Loom:` line after an answer names files you changed.
- Caller and impact counts are floors: static evidence may miss dynamic calls.
  `registrations` says where a function without callers is registered; it is not dead code.
  A structural claim ("nothing calls X") needs `loom_code_callers`
  evidence, not a hunch.

## Other runs on this code

- Before the first edit of a change that spans two or more files (a rename, a signature
  change), declare it once, with or without the code index:
  `loom_op {op: "run.intent", arguments: {source: "declared", paths: [...], symbols: [...], summary: "<one line>"}}`
  (Claude Code needs no `run_id`; under Codex pass the run id from the session's context).
- A Loom overlap warning is advisory. Keep going unless your edit changes the named symbol's
  signature or how this file calls it; then tell your person first, naming the other run only
  when the warning does. One marked "details hidden" names no run: never guess one.
- With no person attending (a headless or orchestrated run), make only the change that keeps that
  signature, and name the overlap in your final summary; ask with `question.ask` only if you cannot.
- A decision you cannot make alone: when your person is in this conversation, ask them here.
  Use `question.ask` only when no person is attending or when your person asks you to queue the
  question, and never answer a question meant for your person.

## Stop rules

- Read a returned span only to close a specific evidence gap; do not
  chain callers + impact + history as a ritual.
- If two loom calls in a row did not move you forward, grep.

Open `reference.md` beside this file only for its full substitution table (impact, test_gate,
pr_check, trace, verify, outline, grep neighbours, repository groups, directory reads, module
drafts, why, review briefs, catch-up), applying a rename plan or the verification gate.
