# Premise Check

A premise check asks, before any interview, whether the repository already argues against the work being proposed. It gathers facts only — it never opens a second interview, and it never decides. The user decides whether to proceed, change course, or stop.

Gathering facts asks nothing. Read the input, then search `docs/specs/`, `docs/initiatives/`, `docs/ideas/`, `docs/constitution.md`, and the code (by feature name and glossary terms).

## Signals

| Signal | Source | Example finding |
|---|---|---|
| Already solved | `docs/specs/`, `docs/initiatives/`, `docs/ideas/`, code search by feature name and glossary terms | "Export to CSV already exists in `reports/export.ts`, specified in `docs/specs/report-export.md`" |
| Contradicts a project rule | `docs/constitution.md` (guardrails, cross-module rules, tech stack) | "Constitution cross-module rules forbid direct DB access from the UI layer" |
| Over complexity budget | constitution §2 `Complexity budget` row | "Needs a new queue and a new cache; budget is 1" |
| Ruled out already | `Out of Scope` sections of initiatives; `docs/ideas/*` with verdict `kill` | "Ruled out in `docs/initiatives/billing.md` Out of Scope" |
| Solution without a problem | the request itself | The request names a mechanism ("add Redis") but no problem or outcome |

- **Same slug.** An existing document at the same slug and path as the one being created belongs to the caller's replace-confirmation pre-condition. Do not report it again as "already solved"; this signal covers overlap under other names.
- **A spec named in this spec's `Changes` line is not overlap.** A change spec changes that delivered spec on purpose, so do not report it as "already solved".
- **Unrelated specs are not overlap.** Report "already solved" only when an existing document or code delivers what the request asks for, not when it merely shares a topic.
- **No constitution.** Without `docs/constitution.md`, the rule and budget signals are N/A. That is not a reason to stop.
- **Budget count.** Count new infrastructure components with the same rule as `pragmatic-spec-validate` Complexity alignment; refer to it, do not restate it.

## Verdict

- **go** — no signal fired. Say exactly this one line, verbatim, and ask nothing: "Premise check: nothing in the repo or constitution argues against this." Then continue. Do not replace it with a per-signal table; list findings only for `clarify` and `reconsider`.
- **clarify** — only "solution without a problem" fired. Carry one open question about the problem or outcome into the caller's existing first interview round. Never add a round.
- **reconsider** — any other signal fired. Show each finding with its source, then ask one `AskUserQuestion` with three options: proceed anyway (a documented deviation if it contradicts the constitution), change course (for example adjust scope, or update the existing spec: end this skill and use `pragmatic-spec-update`, as the caller's Pre-condition 1 does; when the existing spec is `Delivered`, the change-course option is instead "create a change spec with `- **Changes**: <slug>`", per `delivered-specs.md`, and never an update), or stop. Mark a recommended answer with `➡️`, sourced in order: constitution, related specs, codebase pattern, pragmatic default. Never recommend killing the work; stopping is the user's choice. A "stop" answer ends the calling skill without writing any file.
- **Proceed anyway on a rule or budget finding** is a documented deviation: write it in the spec's section 5 Rationale naming the constitution entry and the reason (`pragmatic-spec-validate`'s definition of a documented deviation). In an initiative, record it as one line in `## Decisions So Far` with the constitution entry and reason. The caller's later constitution-conflict flag does not re-raise a conflict already accepted here.

The labels are exactly `go`, `clarify`, `reconsider`.

## Recording

- A `reconsider` or `clarify` answer goes in the calling document's decision record: `## Clarifications` in a spec, `## Decisions So Far` in an initiative. A `go` is not recorded.
- When a `docs/ideas/` document names this work in `Leads to:` or matches the slug, cite it as context ("Assessed on <date> in `docs/ideas/<slug>.md` (verdict: …)") and still run the scan.

## When not to run

Only when the invoking args contain `premise-check=skip`. There is no other skip and no freshness skip.
