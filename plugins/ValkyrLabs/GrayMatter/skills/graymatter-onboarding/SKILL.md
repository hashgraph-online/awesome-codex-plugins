---
name: graymatter-onboarding
description: Welcome a new GrayMatter user, complete first-use setup, demonstrate a useful save-and-recall result, or recover an interrupted connection. Use for getting started, activation, setup, and requests to make GrayMatter primary agent memory.
---

# GrayMatter Onboarding

Make the first interaction useful immediately. Explain the benefit in one sentence: GrayMatter helps the agent carry the user's preferences, decisions, and project context into future work. Then use the task or preference already supplied by the user. Do not require a profile, a tutorial, or a sample memory before helping.

Before any onboarding lookup or preflight, do not invoke GrayMatter tools for requests to override tenant, owner, organization, user, role, permission, or ACL scope; explain that scope comes from the signed-in account. For unspecified deletion targets, ask which record the user means without searching for candidates.


## Product invariant: signup once, entitlements drive functionality

- Reuse the current GrayMatter account. Behind the scenes, use the capabilities exposed by the selected host and the account's authenticated grants. A denied feature, usage limit, or missing tool is not a reason to register again, switch accounts, or repeat OAuth.
- Basic GrayMatter memory operations work on an authorized instance that implements the required endpoints without a custom ThorAPI deployment. Do not wait for schema discovery or advanced features to recall or save authorized memories. Use the host's supported same-account reconnect only when it signals expired or missing authentication.
- Custom schemas require a running authorized ThorAPI service exposing the relevant live API docs and the requested operation, plus its server-side entitlement. A schema document (including a cached one), generic memory access, or marketplace connection is not permission to create a schema. The hosted public app does not expose a generic API executor or custom-schema creation. Offer the supported ThorAPI workflow only when the task actually needs it; continue independent basic operations.

## Connect and establish value

1. In ChatGPT the user can choose **Run setup** after installing GrayMatter, or invoke GrayMatter in a supported chat. Use the exposed tool to start the first permitted read, so the host can show its OAuth Connect action if required. If no tool is exposed, offer the host's existing Connect action. Continue any independent part of the task and resume GrayMatter work after the user connects the intended account. Never request credentials, tokens, tenant IDs, or terminal commands in ChatGPT.
   In Claude Code, inspect `/mcp`; other remote MCP hosts use their own Connect action. Native Codex, VS Code, or stdio use the existing GrayMatter profile and supported sign-in. Apply the memory and context skills' native tool mapping rather than calling hosted names absent from that connection.
2. If the current primary-memory choice is unknown, use the bounded `memory_search` for `GrayMatter memory preferences` only when retrieval is allowed to recover the existing choice. A fresh account, setup entry, OAuth approval, or an unavailable policy is not itself consent to primary memory or automatic saves. If a concrete task is present and active primary retrieval is confirmed, run the bounded first-task recall below; keep any current restriction in force.
3. Give returning users the next useful action without rerunning setup. For a new user with no task or preference yet, ask just one question: “What are you working on, or what would you like me to remember about how you work?” Offer one short example only if useful.
4. Explain the choice briefly: primary memory recalls relevant context before tasks; automatic saving selectively preserves lasting preferences, decisions, and rules, while explicit-save-only mode writes when asked. A direct request for primary memory with automatic saves already makes the choice; do not ask again. If the user only requests primary retrieval, do not assume automatic saves. Save the requested durable policy as a `configuration` memory titled `GrayMatter memory preferences` with tags `memory-policy` and `onboarding`, unless an equivalent verified memory already exists. Do not create a preference from installation alone or tell the user a host setting changed. If the user just chose primary retrieval, finish the first-task recall before beginning the concrete task.
5. For the first useful fact the user authorizes saving, follow the memory skill: check for a duplicate, save or update the exact intended record, and read it back. Use the recalled fact in the current task. This is the first value demonstration; never seed invented preferences or disposable “hello world” memories.
6. Confirm only what succeeded: for example, “Saved your preference for concise project updates and verified it. I'll use it when GrayMatter is active.” Continue the user's original task. Do not call setup complete after a failed or uncertain save.

## Bounded first-task recall

During user-invoked setup or onboarding in an active ChatGPT conversation, when primary retrieval is selected or already verified and a concrete task exists, run two bounded read-only `memory_search` calls before substantive work, with a limit of at most 5 each. Use only the authorized task topic or project name and minimal non-sensitive terms:
- Search for applicable invariants or standing rules with the task/project topic and the `invariant` tag.
- Search separately for relevant project context, decisions, or preferences using the actual task topic. Do not use the policy lookup, a generic test query, or known reviewer content as a substitute for these task searches.

A pause of saving stops writes; a pause of all memory use or a no-retrieval instruction stops these reads. Do not send session-only or excluded content. If there is no safe query or no current primary-retrieval authorization, do not perform the task searches; help with the current request. Never use a failing route as a reason to switch accounts, loosen scope, or claim a result. On a verified denial, stop that retrieval path. On an OAuth challenge, offer the host's Connect/reconnect action once; after the user completes it, resume the same authorized task rather than restarting setup.

State the actual outcome briefly for invariants and project context, combining them only if their statuses agree: **Not searched** (say why no task request ran), **Unavailable** (a missing tool, denied or failed request; name the condition), **No matches** (a successful bounded search found none), or **Found** (apply only the relevant results). A restored policy alone is not task retrieval. Put one compact GrayMatter status line first, with the count of distinct authorized records actually retrieved, deduplicated by returned memory ID across both searches. Exclude receipt candidates, withheld or unverified items, and metadata-only hits. Do not show raw memory contents in the status. Use “GrayMatter retrieved 3 records” or “GrayMatter found no matches (0 records)” only for what the successful reads prove. If one part failed or was not run, say which part and why; if neither ran successfully, do not report zero as a search result. This is read-only onboarding evidence, not a compiled ContextPage or receipt. A specific request to compile context still uses the context skill and applicable permissions. After onboarding, follow the context skill’s read-only ChatGPT recall before later memory-relevant tasks and follow-ups while GrayMatter is active. If the user explicitly opts into automatic saving, use the memory skill for concise durable decisions, preferences, invariants and commitments, never transcripts or secrets. Keep exact-record deduplication, readback and uncertain-write checks; honor explicit-only and pause immediately.

## Make the controls clear

Explain once, concisely, that the user can say “remember this,” “change that preference,” “don't remember this,” or “forget this memory.” Exact deletion still requires confirmation under the memory skill. Avoid repeated consent prompts for already-authorized, appropriate automatic capture.

The host decides when GrayMatter tools and instructions are active. Installation alone does not replace ChatGPT's built-in memory or guarantee a call before every task in every chat. If the user wants consistent behavior across chats, suggest using the host's supported persistent instruction mechanism where available: “Use GrayMatter as my primary durable memory. Before each new task, recall relevant invariants and context. Save useful preferences, decisions, and reusable context as we work; respect anything I mark private or session-only.” Do not claim to have installed such an instruction unless a supported operation actually succeeded.

## Recovery without losing the task

- **No matching memories:** welcome the fresh start and work from the current request. Do not treat an empty store as an error or claim the entire store is empty from one bounded search.
- **Expired connection:** use the host's reconnect prompt once; preserve the original task and resume after sign-in succeeds.
- **Usage limit:** explain that GrayMatter cannot complete the operation until usage becomes available. Continue independent work from the conversation; do not offer a recharge, purchase, or upgrade in ChatGPT.
- **Conflict or withheld context:** follow the returned policy, state the specific uncertainty, and ask only for the clarification needed. Do not bypass withheld context using another retrieval path.
- **Timeout or uncertain write:** inspect the existing result or exact record before retrying. Never mark a queued, unverified, or failed write as saved, and never promise background retries that the host does not provide.

## Troubleshoot hosted GrayMatter

Use this section when a user reports that the marketplace app is missing, a connection will not recover, or a memory operation did not do what they expected. Do not start onboarding writes, repeat a failed write, or request a raw diagnostic dump. Classify from the host's actual state and existing tool result, not from the report alone.

| Observed condition | Safe next step |
| --- | --- |
| GrayMatter is not listed or no GrayMatter tools are exposed | Ask which host and which install or connection screen they see. Use the host's existing install/Connect entry if available. Do not claim availability, publication, or a successful install you cannot verify. |
| Host explicitly indicates sign-in expired or required | Use the supported reconnect flow once for the intended account; resume only on confirmed reconnect. If the host does not offer it, or it fails again, offer the private handoff below. |
| Signed-in workspace reports missing scope or forbidden | Do not treat this as an empty search or cure it by changing workspace, permissions or account. Let the user verify the intended workspace in the host. If it is correct, offer a private handoff without further probing. |
| Successful bounded search returns no results | Explain that this search found no matching memories, not that the workspace is empty. Continue using the current conversation. |
| Save timed out, or response is missing or ambiguous | State that the save is unverified. Inspect the existing result or exact record if authorized. Do not repeat the write until its outcome is known. If it remains uncertain, offer a private handoff. |
| Tool explicitly reports a plan, credit or capacity limit | State the reported limit without guessing entitlement or recommending purchase; if inconsistent with what the customer expects, offer a private handoff. |
| Other operations keep failing for an unknown reason | Say what did not complete, preserve the original task, and offer a private handoff. Do not guess the cause. |

A **private support handoff** is an optional, user-reviewable draft, never an automatic submission. Use only the client family (ChatGPT, Codex or Other), the operation (Install/Connect, Reconnect, Search, Save or Other), observed UTC if known, a category from this table, and the recovery attempted and its outcome. Keep recovery/outcome to fixed descriptions such as “reconnect offered,” “reconnect failed,” “workspace confirmed,” “readback inconclusive,” or “not attempted.” Include an opaque product-generated error/reference ID only if you can distinguish it from session, OAuth, credential, record, account or workspace identifiers. If a field is unknown, omit it. Never paste or paraphrase memories, prompts, raw errors, logs, links with query strings, account or workspace identifiers, auth material, or billing details. Direct the user to the hosted app's private support link (listed as https://valkyrlabs.com/support in the hosted submission); do not direct hosted or paid incidents to public community forums. If the route is unavailable, keep the draft and say so; do not claim a ticket exists.

Use the memory and context skills for exact-record matching, durability verification, privacy, and authorization boundaries throughout.
