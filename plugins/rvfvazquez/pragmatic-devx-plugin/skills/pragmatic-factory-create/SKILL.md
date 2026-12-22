---
name: pragmatic-factory-create
description: This skill should be used when the user asks to "set up our AI-SDLC factory", "create docs/ai-sdlc-factory.yaml", "define the routes and gates for this project", "add a gate before build", "add a route for hotfixes", "change our factory routes", "turn our constitution guardrails into gates", or wants to declare or revise how work moves through the project — which path each kind of request takes and where work must stop for a human. Writes docs/ai-sdlc-factory.yaml, the file pragmatic-triage reads.
---

# pragmatic-factory-create

Create or revise `docs/ai-sdlc-factory.yaml`: the project's declared **routes** (which sequence of skills each kind of request follows) and **gates** (where work stops until a human acts). `pragmatic-triage` reads this file; this skill is the only one that writes it.

## Lifecycle Position

```
pragmatic-project-constitution → [pragmatic-factory-create] → pragmatic-triage (every new request)
```

Gates come from the constitution's guardrails or are declared in the file itself, so the constitution is read first. Triage works without this file, using the default routes, so creating it is optional.

## When This Skill Applies

Use when the user wants to declare, inspect, or change routes or gates.

**Do not use when:**
- The user wants a request routed → use `pragmatic-triage`.
- The user wants a project-wide rule that binds all work, not a stop before one step → use `pragmatic-project-constitution-update` (or `pragmatic-project-constitution` if there is none). A gate can then point to it.

---

## How to Create or Revise the Factory

### Pre-condition — Constitution

Check `docs/constitution.md`.

- **Exists:** load it in full. Section 5 (AI Behavior Guardrails) is the main source of gates; sections 3 (Security Baseline) and 4 (Cross-Module Rules) may hold more.
- **Missing:** there are no guardrails to propose gates from. Offer `pragmatic-project-constitution` first. If the user declines, continue with routes, the built-in gates, and any gate the user declares in the file.

### Pre-condition — Existing File

If `docs/ai-sdlc-factory.yaml` exists, this run is a **revision**: load it, validate it (Step 3 rules), and report any problems before asking anything. Every later step works from its current content and ends in a diff, not a rewrite. Never drop the user's existing routes or gates without asking.

If it does not exist, this run is a **creation**: start from the default routes and gates in `../pragmatic-triage/references/ai-sdlc-factory-template.yaml`.

### Step 1 — Gather Facts

Collect, without asking:

1. **Guardrail candidates.** Each bullet in constitution section 5, plus any rule in sections 3 or 4 phrased as "must not … without approval". For each, note its wording and its anchor (for section 5: `docs/constitution.md#5-ai-behavior-guardrails`).
2. **Where each rule becomes visible.** A rule about something a spec decides (database schema, public API contract, a new integration, an authorization model) can be judged before `pragmatic-spec-build`, from the spec. A rule about something that only appears while coding (adding a library, a one-off command) cannot. It stays an in-session "stop and ask", which the constitution already enforces.
3. **Lifecycles in use.** Which of `docs/specs/`, `docs/arch/`, `docs/initiatives/`, and `docs/reverse-engineering/` exist. These suggest which default routes the project actually takes.
4. **Repository signals.** A migrations directory, an API definition (OpenAPI, protobuf, GraphQL schema), and a pull request template. These ground the gate conditions in what the code has.

### Step 1.5 — Discovery Interview

Ask only what Step 1 left open, in one `AskUserQuestion` call of up to three questions. Each carries a `➡️` recommendation sourced, in order, from the constitution, existing documents, a codebase signal, or a stated pragmatic default.

1. **Gates** (`multiSelect: true`). One option per guardrail candidate that is visible in a spec (Step 1.2), plus "Add a gate of our own (describe it)". Each option shows the proposed gate: `name`, `when` (paraphrasing the rule), `before: pragmatic-spec-build`, and `source` (the anchor).
   ➡️ Select every candidate whose rule names a schema, API contract, external integration, or security control. These are decided in the spec, so a sign-off there is cheaper than stopping mid-build.
   Candidates visible only while coding are listed in the question text as "stays an in-session ask" and are not options.
2. **How a gate is resolved.** Options: "A human sets the spec Status to Approved in a reviewed pull request" / "A named approver adds a line to the spec's changelog" / "Other".
   ➡️ The first: it reuses the spec `Status` lifecycle and leaves a reviewed record in git.
3. **Routes.** Options: "Keep the default routes" / "Drop routes for lifecycles this project does not use (list them)" / "Add a route (describe it)".
   ➡️ Keep the defaults, unless Step 1.3 found a lifecycle with no documents and the user confirms it is not planned.

On a revision, ask only about the change the user requested, plus any problem the validation found.

**Rule for added gates.** Every gate the project adds needs a `source` naming where it comes from. A gate taken from a constitution guardrail points at that section. A gate the user describes that no document states is declared in this file: its `source` names the decision (who decided, or "declared in this file"), and the lifecycle skills honor it from here. The behavior tests showed `pragmatic-spec-build` stopping on a gate written only in this file. If the rule should bind work beyond these gates (any change, not only the step the gate guards), mention `pragmatic-project-constitution-update` as an option; do not require it.

### Step 2 — Draft the File

Build the YAML from the template (creation) or the current file (revision), applying the Step 1.5 answers:

- Keep every `editable: false` gate exactly as the template has it.
- For each selected gate, write `name` (kebab-case, from the rule), `when` (natural language a reader can judge against a spec), `before`, `resolves` (the chosen action), and `source`.
- Keep route order meaningful: more specific routes before general ones, because triage takes the first match.
- Keep the template's header comments so the file explains itself to the next reader.

### Step 3 — Validate

Check the draft before showing it:

- `schemaVersion` is `"0.1"`.
- Every route has `name`, `when`, and a non-empty `path`. Every `path` entry is `respond` or the name of a skill in this plugin.
- Route and gate names are unique.
- Every gate has `name` and `resolves`. A gate's `before`, if present, names a step on at least one route.
- Every gate not marked `editable: false` has a `source`. When the `source` names a document, that document exists and contains the rule.
- Every `scorers` entry, if any, has a unique `name`, a `stage` that names a skill, a `rubric` file that exists, at least two `labels` with unique values, and a `passingScore` with at least one label at or above it and one below it.
- The template's `editable: false` gates are present and unchanged.

Fix what you can. Report anything that needs a user decision.

### Step 4 — Confirm and Write

Show the full file on creation, or the diff on a revision. List each added gate with the rule text it points to, or "declared in this file". Write `docs/ai-sdlc-factory.yaml` only after explicit confirmation.

### Step 5 — Output Summary

1. The file path, the number of routes, and the gates by name.
2. Each guardrail that stayed an in-session ask, and why.
3. Next step: `pragmatic-triage` routes the next work request using this file.

## Guard

Never write the constitution, specs, or other skills. Never remove or weaken an `editable: false` gate. Never add a gate without a `source`, or with a `source` document that does not state its rule.
