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

The thought "let me grep for that" or "let me read a few files" is the cue:
pick a row below; `loom_code_grep` covers exact literals too. A `loom_code_search`
that abstains on everything means the repository is not indexed: work locally.

Loom indexes this codebase (symbols, call graph,
tests, PR history), served as MCP tools. Choose the operation that answers the question; do not call tools just to
show use. Static callers and impact can be lower bounds. Follow this routing even
without hooks. A hook may supply evidence or redirect a local lookup; reuse that
evidence when it answers the question.

If a hook or the current prompt already supplied sufficient evidence, use it
without repeating the lookup. Skip code retrieval for memory-only questions,
ordinary chat and self-contained tasks. Use memory tools for saved decisions.
If the needed code tool is deferred, use client tool discovery (ToolSearch in
Claude Code). A definition does not supply its callers. Retrieve the missing
evidence, then stop. Quoting an identifier or error in a code question does not
make it a literal-search request.

## The tools (MCP names)

| Question | Call |
|---|---|
| where is X defined / its signature and doc | `loom_code_symbol` (`name`) |
| what could changing X affect | `loom_code_impact` (`name`, or the current diff) |
| who calls X | `loom_code_symbol`: its `lead` counts the callers and lists the first three; `loom_code_callers` for all or more hops |
| a concept with no greppable keyword ("where do we retry s3 uploads") | `loom_code_search` |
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

Pass `namespace` when the session primer names it. The MCP code tools infer
`org` from the token. Grep UNCOMMITTED or unindexed files; abstention permits local fallback.

## Reading a result

- `abstain: true` is an answer ("nothing relevant"); do not retry with
  synonyms more than once — grep instead.
- `as_of` names the indexed commit. Line numbers are that commit's; when the
  session primer says your checkout is behind, report them as the index's.
- Caller and impact counts are floors: static evidence may miss dynamic calls.
  A structural claim ("nothing calls X") needs `loom_code_callers`
  evidence, not a hunch.

## Other runs on this code

- Before the first edit of a change that spans two or more files (a rename, a signature
  change), declare it once, with or without the code index:
  `loom_op {op: "run.intent", arguments: {source: "declared", paths: [...], symbols: [...], summary: "<one line>"}}`
  (Claude Code needs no `run_id`; under Codex pass the run id from the session's context).
- A Loom overlap warning is advisory. Keep going unless your edit changes the named symbol's
  signature or how this file calls it; then tell your person first, naming the other run only
  when the warning names it. A warning marked "details hidden" names no run: never guess one.
- With no person attending (a headless run), make only the change that keeps that signature,
  and name the overlap in your final summary; ask with `question.ask` only if you cannot.
- A decision you cannot make alone: when your person is in this conversation, ask them here.
  Use `question.ask` only when no person is attending (a headless or orchestrated run) or when
  your person asks you to queue the question, and never answer a question meant for your person.

## Stop rules

- Read a returned span only to close a specific evidence gap; do not
  chain callers + impact + history as a ritual.
- If two loom calls in a row did not move you forward, grep.

Open `reference.md` beside this file only for its full substitution table (impact, test_gate,
pr_check, trace, verify, outline, grep neighbours, repository groups, directory reads, module
drafts, why, review briefs, catch-up), applying a rename plan or the verification gate.
