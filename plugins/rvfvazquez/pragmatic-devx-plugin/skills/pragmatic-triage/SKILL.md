---
name: pragmatic-triage
description: This skill should be used when the user hands over a piece of work and asks where to start or which path it should take — "triage this request", "where should this work go", "what's the right process for this", "does this need a spec or can we just fix it?", "route this through our process", "what is the next step for X", "pick the path for this ticket". Classifies the request from discovered facts, picks a route from docs/ai-sdlc-factory.yaml (or the built-in defaults), locates the current step from document state, and lists the gates ahead before handing off to the first skill.
---

# Triage a work request

Decide which path a request takes through this project, where on that path it already is, and which human gates lie ahead. Then hand off to the next skill. Triage writes no files: no code, no spec, and not `docs/ai-sdlc-factory.yaml`, which `pragmatic-factory-create` owns.

<HARD-GATE>
Triage never bypasses a gate. It does not set a spec `Status`, approve anything on a human's behalf, or skip a step because a route makes it look unnecessary. Gates built into dispatched skills (such as the `pragmatic-spec-build` HARD-GATE) apply whether or not `docs/ai-sdlc-factory.yaml` lists them.
</HARD-GATE>

## Step 1 — Load the factory definition

1. Read `docs/ai-sdlc-factory.yaml` if it exists.
2. If it does not exist, use the defaults in `references/ai-sdlc-factory-template.yaml` and say so in one line: "No docs/ai-sdlc-factory.yaml — using the default routes." Do not create the file; if the user wants one, hand off to `pragmatic-factory-create`.
3. Validate what you loaded before using it:
   - `schemaVersion` is `"0.1"`.
   - Every route has `name`, `when`, and a non-empty `path`.
   - Every `path` entry is `respond` or the name of a skill in this plugin.
   - Every gate has `name` and `resolves`; a gate's `before`, if present, names a step on at least one route.
   - Every gate the project added (anything not `editable: false`) has `source`.
   - The `editable: false` gates from the template are present and unchanged.

   On any failure, report each problem with its location and stop. Do not fall back to the defaults silently: an invalid factory definition is a decision for the user (fix it with `pragmatic-factory-create`, or run with defaults this once).

## Step 2 — Gather facts before asking anything

Collect what tools and documents can answer, so that Step 3 judges `when` conditions against facts, not guesses:

- The request itself: the symptom, the desired outcome, any ticket, PR, or file it names.
- `docs/constitution.md`, if present: guardrails, cross-module rules, the Security Baseline.
- Existing documents for this work: search `docs/specs/`, `docs/arch/`, `docs/initiatives/`, and `docs/ideas/` by feature name and glossary terms. Record each match's `Status`, open `[TODO: ...]` items, whether a `## Build Log` exists, and for initiatives the `Build:` column.
- The code the request touches: modules, public APIs, schemas or migrations. This decides gate conditions such as "touches a database schema".
- For a bug report: whether a documented or clearly intended behavior exists to compare against.

Ask nothing in this step.

## Step 3 — Pick the route

Evaluate routes in file order. The first route whose `when` holds against the Step 2 facts is the route. For each route you skip on the way, keep one short reason; you will show the decisive ones.

- When two routes fit and the facts cannot separate them (for example, a "bug" whose fix needs a new API contract), ask one `AskUserQuestion` with the candidates. Mark the recommended answer `➡️` and ground it in a fact from Step 2, a rule in the constitution, or the route order — never in an unsourced preference.
- When no route fits, say so, name the closest route and why it does not fit, and suggest adding a route with `pragmatic-factory-create`. Do not force a match.
- A request that names a specific skill or document action ("validate docs/specs/x.md") is already routed: confirm the step and continue at Step 4.

## Step 4 — Locate the current step from document state

The documents record where the work is. Walk the route's `path` and find the first step whose outcome is not yet in the repository:

| Evidence in the repository | Step already done |
|---|---|
| Spec exists for this work | `pragmatic-spec-create` |
| Spec `Status` is `Review` or `Approved` | `pragmatic-spec-validate` |
| `## Build Log` with every task `done` | `pragmatic-spec-build` |
| Spec `Status` is `Delivered` | `pragmatic-spec-check`, and every spec step before it (`pragmatic-spec-build` writes `Delivered` only on its check's PASS; see `../pragmatic-spec-create/references/delivered-specs.md`) |
| Initiative row for this feature shows `Build: Checked` | `pragmatic-spec-check` |
| Arch spec exists for the named system or module | `pragmatic-arch-spec-create` |
| Initiative file exists for this problem | `pragmatic-initiative-create` |
| `docs/ideas/<slug>.md` exists with a verdict in `**Status:**` | `pragmatic-idea-assess` |

For an idea document, the verdict's `Next Step` is the continuation: triage reports it and does not chain it.

`pragmatic-spec-validate` and `pragmatic-spec-check` report in chat. A passed check leaves a trace only as `Status: Delivered`, which `pragmatic-spec-build` writes on that PASS. Outside an initiative, a completed build on a spec that is not `Delivered` therefore leaves `pragmatic-spec-check` as the current step: re-running it is the evidence. A `Delivered` spec is a record: the route's spec steps are done, and a further change to that feature is a new change spec (`pragmatic-spec-create`, `- **Changes**: <slug>`). When the evidence is partial (a spec in `Draft` with open TODOs), the current step is the one that resolves it — `pragmatic-spec-validate`, then `pragmatic-spec-update`. Never mark a step done from conversation memory alone.

## Step 5 — Report and hand off

Present the result in this shape, starting the report's first line with the literal text `Route: ` followed by the route name (no bold or backticks around the label):

```
Route: <name> — <one-line reason, citing the decisive fact>
Path:  <step> ✓ → <step> ✓ → **<current step>** → <step> → …
Gates ahead:
  - <gate name> before <step>: <applies | does not apply | cannot tell yet> — <fact or missing fact>
    Resolves when: <resolves>
Next: <skill> on <document or input>
```

- List every gate whose `before` is a remaining step. For each, say whether its `when` holds, does not hold, or cannot be judged yet, and why. "Cannot tell yet" is valid: for instance, whether a feature touches the schema may only be known after its spec exists.
- When a gate applies and is unresolved, the next action is what resolves it, not the guarded step.
- Ask the user to confirm the route and the next step. On confirmation, invoke that skill with the Skill tool and let it run with its own guards. If the user corrects the route, use theirs and mention which `when` might need rewording with `pragmatic-factory-create`.
- In a harness with no `AskUserQuestion` or no human in the session, stop after the report: triage does not start the next skill on its own.

## Changing routes or gates

When the user asks to set up, inspect, or change routes or gates, hand off to `pragmatic-factory-create`. Triage never edits the factory file, the constitution, specs, or skills.
