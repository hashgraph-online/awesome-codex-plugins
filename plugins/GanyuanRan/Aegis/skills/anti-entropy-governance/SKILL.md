---
name: anti-entropy-governance
description: "Use when touching retiring old logic, collapsing duplicate owners, removing fallbacks, or schema/persistence/source-of-truth boundaries; identify opportunities automatically; destructive execution requires explicit confirmation."
---

# Anti-Entropy

Remove old paths safely without growing entropy. Default to reducing internal
entropy, not preserving internal history.

## Auto-Compose Boundary

Load automatically when the task touches owner collapse, fallback removal, or
schema/persistence/source-of-truth boundaries; other owner workflows compose
this skill and keep their own task, plan and closeout. Loading identifies and
advises only. It is not for additive work, wording edits, read-only Q&A, or bug
fixes without a deletion choice.

## Choose One Path

Classify the target, then take its path:

| Deletion class | Examples | Path |
|---|---|---|
| `code-retirement` | internal code, triggers, duplicate owners, stale fallbacks, dead tests/config | `delete-first` |
| `contract-carrying code` | schema, migrations, public API, install/discovery, persistence read/write | internal only: `delete-first` with high-risk verification; otherwise the external rules below |
| `derived-state` | rebuildable caches, indexes, exports | verify rebuildability, then decide |
| `live-state mutation surface` | code or commands that mutate live stores | inspect; `confirmation-first` when it reaches persistent state |
| `persistent-state` | live tables/rows, source-of-truth files, user, permission, audit or billing records, non-rebuildable queues | `confirmation-first` |

Retirement is responsibility-scoped before it is carrier-scoped. Name the
obsolete authority first. If the carrier has a separately evidenced legitimate
role, remove only the invalid responsibility; this is not a compatibility exception.
Apply `delete-first` to the carrier once no legitimate responsibility remains.

External boundary: before choosing a path, look for publication evidence
(README, package metadata, exports, docs, API schema). Published or exported
surface is contract-carrying, not `code-retirement`, even when the user calls it
obsolete.

- Unknown consumers alone neither prove an external dependency nor justify
  keeping an internal carrier.
- Proven active external dependency: `compat-exception`, only through the gate
  in `retirement-detail.md`.
- Proven distribution with consumers you cannot observe: `confirmation-first`.

## Confirmation First

For `persistent-state`, any other irreversible source-of-truth object, or
published surface with unobservable consumers: inspect read-only, disclose the
concrete loss or breakage and the exact scope, request a backup, rollback or
migration note when relevant, ask the user directly to confirm, and end the
turn. Stating that confirmation is required is not asking.

Until the user confirms, make no edit or deletion within that scope, including
references to the target, call no destructive tool, and offer no runnable
destructive command (`DROP`, `TRUNCATE`, bulk delete, file purge). Parts of the
request outside that scope can still be done.

Confirmation is a user message that accepts that concrete risk for that exact
scope. The original instruction counts only if it already does so itself. These
are not confirmation:

- the request to delete, however specific, or calling the target obsolete;
- generic agreement ("OK", "continue"), or awareness of external use;
- your own question or its options, or a question tool that failed or returned
  no answer: if no user reply is in the conversation, nothing is authorized;
- a confirmation given for a different scope, or recoverability from Git history.

For persistent or irreversible targets, ask with the `Data Destruction Guard`
from `retirement-detail.md`. Loading or discussing these rules never authorizes
destruction.

## Retire And Verify

1. Before editing, search callers and consumers of the old path, then state the
   `Anti-Entropy Declaration` and `Retirement Decision` in one or two sentences:
   class, what retires, what is preserved and who owns it, path and why. Use the
   full cards in `retirement-detail.md` only for contract-carrying code, an
   external boundary, or persistent-state risk.
2. Make the smallest change that removes the invalid responsibility. Do not keep
   both owners "for safety" or add a new fallback.
3. `Verification Plan`: the new owner still works, no active reference to the
   old path remains, the old trigger really stopped, and no host/API/schema/
   persistence boundary broke. Green tests alone are not enough. One combined
   check is fine for a local change.
4. If something breaks after the removal, read `retirement-detail.md` and
   classify the gap (`Gap Closure`) before repairing it.

Call the result clean retirement only when the old responsibility is gone;
internal compat kept behind is bounded mitigation or deferred debt.

`Aegis Visibility`: pass preserved and retired behavior, class, retained
boundary, checks and residual risk to `verification-before-completion`. This
skill adds no separate completion report.
