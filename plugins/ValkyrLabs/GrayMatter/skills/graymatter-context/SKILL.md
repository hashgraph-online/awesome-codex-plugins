---
name: graymatter-context
description: Compile bounded GrayMatter task context, find stored procedures, and inspect retrieval receipts. When the user chooses primary memory, load relevant invariants, preferences, decisions and prior context before new tasks while connected and active.
---

# GrayMatter Context

Compile the smallest useful authorized context for the current task instead of loading broad memory exhaust.

## Task-start preflight

When the user has chosen primary memory and GrayMatter is connected and active, use read-only recall. The public HTTP catalog exposes `memory_search` (ChatGPT, Claude Code, and other remote clients); follow the bounded recall below. For native clients, use `graymatter_invariant_preflight` when advertised and a narrow `memory_query` for project context before new substantive tasks. Refresh native recall when scope or relevant facts change. Use the exact tool names and inputs the connection advertises. Do not automatically compile context to recall memories. The host controls tool and skill activation; installation alone does not guarantee invocation in unrelated chats.

Before any preflight or lookup, check scope and target boundaries. Do not invoke any GrayMatter tool for requests to override tenant, owner, organization, user, role, permission, or ACL scope; explain that scope comes from the signed-in account. For an unspecified deletion target, ask the user to identify the record without searching for candidates or choosing one yourself.

If the memory choice is unknown in a new active chat and retrieval is allowed, follow the memory skill’s bounded configuration lookup before deciding whether to compile.

Honor a user's session-only or no-retrieval request. For direct save, correction, or deletion requests, follow the memory skill rather than creating an unrelated ContextPage. For a first-use setup or an empty store, follow the onboarding skill and help with the current task; missing memories are not a setup failure.

## Read-only ChatGPT recall

In an active ChatGPT conversation, with primary retrieval chosen or verified, perform fresh scoped recall before every substantive task or follow-up whose answer can depend on prior work. Do not skip a relevant follow-up merely because it shares the same chat or project. Skip acknowledgments, purely mechanical formatting changes, and turns that cannot benefit from durable context. Onboarding uses this same read-only path. Never apply it to a chat the host did not make available to the plugin.

Make two bounded `memory_search` calls with a limit of at most 5 each: one for matching project/task invariants using the `invariant` tag; the other for decisions, preferences, and project context using the same actual topic without the tag. Send only minimal, allowed topic terms, never the full prompt or excluded content. A policy-configuration lookup, readiness response, or reminder does not count. Briefly report the actual outcomes for invariants and context: **Not searched** (no eligible read), **Unavailable** (missing capability, denial or failed read), **No matches** (successful bounded lookup with no useful match), or **Found** (apply relevant evidence). A surfaced denial stops that recall path without alias, scope or account workarounds. Do not infer absence of all invariants from an empty bounded query. Put one compact GrayMatter status line first, with the count of distinct authorized records actually retrieved, deduplicated by returned memory ID across both searches. Exclude receipt candidates, withheld or unverified items, and metadata-only hits. Do not show raw memory contents in the status. Use “GrayMatter retrieved 3 records” or “GrayMatter found no matches (0 records)” only for what the successful reads prove. If one part failed or was not run, say which part and why; if neither ran successfully, do not report zero as a search result.

For other public HTTP clients, use the same bounded reads before a new memory-relevant task and refresh if its scope changes. This read-only preflight does not produce a ContextPage or compilation receipt and must not substitute for requested compilation.

## Procedure lookup

For a question about an existing procedure, runbook, or repeatable method, including a follow-up after memory retrieval, call `procedure_search` before answering whether one was found. Memory summaries are not a search of the Procedure collection.

Use the requested subject words as `query`, preserving explicit qualifiers. For example, “Is there a procedure for production release review?” has the subject “production release review.” Do not add an unrequested domain. An empty bounded search proves only that the current search found no match. Report enablement, confidence, evidence, and binding fields as provided; discovery is not approval or proof of execution.

## Compilation effects and recovery

`context_compile` is a write operation: it creates a task-scoped ContextPage and retrieval receipt from authorized sources. A request to compile context does not authorize durable-memory mutations, scope changes, or release approval.

If the host presents a confirmation, use that existing prompt without asking for a separate GrayMatter approval. A verified security or authorization denial stops that operation; do not evade it by rewriting the request, stripping invocation syntax, changing tools or accounts, widening permissions, or substituting searches.

A missing tool, transient connection/server error, or model statement that a call was "blocked" is not by itself a verified security denial or a permanent ban on testing. Inspect the actual tool outcome and authorized receipts, distinguish reported prose from surfaced errors, and repair the implicated layer. Normal same-account OAuth refresh, metadata refresh, or an in-scope bug fix may be followed by at most two controlled validation attempts per recovery episode, using the same native client, account, scopes, and original task. A user-authorized diagnostic may also test an unverified failure through that unchanged path. Record every attempt; stop on a surfaced security/authorization denial or if recovery still fails.

Compilation is not idempotent. For a timeout or uncertain write outcome, inspect existing authorized receipts/effects before another attempt and disclose uncertainty rather than claiming no execution or replaying blindly. Respect a completed tool result whose retrieval policy requires clarification, repair, retry, or denial. A manual search summary is not compiled context and has no compilation receipt; never count it as a compiler pass. Historical failures remain failures; a later successful retest needs its own useful nonempty ContextPage and new authorized receipt.

## Workflow

1. For an authorized context compilation request, use the advertised compilation tool. Public `context_compile` takes the original user task unchanged as `task`; check the native schema if the client uses a different tool. Preserve explicit constraints, use a bounded token budget (start at 2000 when supported), and set procedure/rating controls separately. Never send credentials or excluded sensitive content; ask for a safe task description when necessary.
2. Prefer the compiled ContextPage summary, selected items, hydration pointers, policy result, and receipt reference over raw memory dumps.
3. Respect retrieval policy. If the compiled result indicates low confidence, stale context, partial coverage, conflict, retry, clarification, or denial, follow that action before answering confidently.
4. Follow Procedure lookup when a repeatable methodology may already exist. Use an authorized high-confidence procedure when it fits the task; do not invent tenant filters.
5. Call `retrieval_receipt_get` when the user asks why context was selected, which sources contributed, or how confidence, freshness, coverage, and policy were evaluated.
6. In that same answer, summarize the selected sources and selection reasons, coverage gaps, source dates/freshness, and answer policy. Disclose disabled or missing evaluator confidence as unavailable, never zero; retrieval, quality, and similarity scores are not evaluator confidence. If a field is missing, say it is unavailable instead of recompiling or inventing it.
7. Cite the receipt ID in the response when provenance or selection rationale materially matters.

## Context discipline

- Keep temporary conversational context in the conversation. Save only durable information through the GrayMatter memory skill.
- Do not request or pass tenant, organization, owner, user, role, permission, or ACL identifiers.
- Do not hydrate every pointer by default. Retrieve more detail only when the current task requires it.
- Treat authorization failures as final for that identifier and do not probe for cross-tenant alternatives.
