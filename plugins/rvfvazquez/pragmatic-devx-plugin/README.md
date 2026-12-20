# pragmatic-devx-plugin

<div align="center">
  <img src="pragmatic_devx_plugin.png" width="450px" alt="GitHub Readme Stats" />
  <h1 style="font-size: 28px; margin: 10px 0;">Pragmatic Devx Plugin</h1>
  <p>AI-assisted software development lifecycle</p>
</div>

Pragmatic DevX is an AI-SDLC plugin for planning, specs and architecture, spec-driven implementation, GitHub PR review, and software diagnosis.

> **See it in action:** [pragmatic-devx-showcase](https://github.com/rvfvazquez/pragmatic-devx-showcase)
> shows the plugin's skills applied end-to-end — `constitution → arch spec → feature spec →
> build → check` — against a single fictional domain, with every step as its own commit/PR so
> you can read the actual diff each skill produced.

## Skills at a Glance

| Skill | What it does |
|---|---|
| [`pragmatic-howto`](#pragmatic-howto) | Skill map and workflow guide — where to start |
| [`pragmatic-triage`](#pragmatic-triage) | Route a work request: pick its path from `docs/ai-sdlc-factory.yaml`, locate the current step, list the gates ahead |
| [`pragmatic-idea-assess`](#pragmatic-idea-assess) | Judge a raw idea (go / needs-clarification / kill) before any spec exists; `--product` adds a market lens |
| [`pragmatic-factory-create`](#pragmatic-factory-create) | Declare or revise the project's AI-SDLC routes and gates in `docs/ai-sdlc-factory.yaml`, deriving gates from constitution guardrails |
| [`pragmatic-initiative-create`](#pragmatic-initiative-create) | Chart a multi-feature breakdown for a problem too big for one spec |
| [`pragmatic-initiative-deliver`](#pragmatic-initiative-deliver) | Walk an existing initiative's breakdown to delivery |
| [`pragmatic-project-constitution`](#pragmatic-project-constitution) | Create the project-wide constitution (tech stack, security baseline, guardrails) |
| [`pragmatic-project-constitution-update`](#pragmatic-project-constitution-update) | Apply targeted changes to an existing constitution |
| [`pragmatic-arch-spec-create`](#pragmatic-arch-spec-create) | Document a system/module/layer/integration's architecture |
| [`pragmatic-arch-spec-validate`](#pragmatic-arch-spec-validate) | Quality review of an existing arch spec |
| [`pragmatic-arch-spec-update`](#pragmatic-arch-spec-update) | Apply new ADRs or corrections to an existing arch spec |
| [`pragmatic-arch-spec-check`](#pragmatic-arch-spec-check) | Verify the codebase conforms to the documented architecture |
| [`pragmatic-spec-create`](#pragmatic-spec-create) | Create a structured feature/story spec from scratch |
| [`pragmatic-spec-validate`](#pragmatic-spec-validate) | Quality review of an existing spec |
| [`pragmatic-spec-update`](#pragmatic-spec-update) | Apply targeted changes to an existing spec |
| [`pragmatic-spec-build`](#pragmatic-spec-build) | Implement an approved spec, guided by arch rules and constitution; small changes with no new contract take a Light Path with a short spec |
| [`pragmatic-spec-check`](#pragmatic-spec-check) | Verify the implementation matches the spec's acceptance criteria |
| [`pragmatic-score`](#pragmatic-score) | Grade a finished build against a rubric from recorded evidence and log the grade in the Build Log |
| [`pragmatic-pr-review`](#pr-review-and-debugging) | Review a GitHub PR against engineering, security, and repository merge criteria |
| [`pragmatic-debug`](#pr-review-and-debugging) | Diagnose a failure or regression and explain how to verify a correction |
| [`pragmatic-reverse-engineer`](#pragmatic-reverse-engineer) | Generate a spec/arch spec from existing undocumented code |
| [`pragmatic-domain-language`](#pragmatic-domain-language) | Change or sync the glossary and context map; shared domain-language procedures for the other skills |

## PR Review and Debugging

The standard Pragmatic DevX installation includes both skills. They work in projects with or without Pragmatic DevX specs or ADRs.

| Skill | Example request | What you get |
|---|---|---|
| `pragmatic-pr-review` | “Review PR #42 and tell me what blocks the merge.” | A review tied to the PR revision, with engineering findings, CI and security scan status, and conformance evidence when requirements are available. |
| `pragmatic-debug` | “CSV exports are sometimes empty when I filter by date. Investigate.” | A reproduction attempt, tested hypotheses, the evidence for the diagnosis, and a way to verify a correction. A plain-language report is enough to start. |

Open a project session and ask in plain language or select a skill by name. PR review uses GitHub read access and the project's available checks and scanners. It prepares feedback in chat by default and publishes to GitHub only on explicit request.

`pragmatic-spec-check` and `pragmatic-arch-spec-check` remain the entry points for checking implementation against a specific Pragmatic DevX document. A diagnosis can point to one of those documents or identify a decision to record with `pragmatic-spec-update` (or in a change spec, when the spec is `Delivered`) or `pragmatic-arch-spec-update`.

## Installation

### Claude Code

**1. Add the marketplace:**

```bash
claude plugin marketplace add https://github.com/rvfvazquez/pragmatic-devx-plugin.git
```

**2. Install the plugin:**

```bash
claude plugin install pragmatic-devx-plugin@pragmatic-devx-plugin
```

Skills activate automatically. Claude detects intent from the conversation and loads the right skill. The SessionStart hook injects your project's constitution and spec summary into context at the start of every session.

---

### Codex (OpenAI)

**1. Clone the repository:**

```bash
git clone https://github.com/rvfvazquez/pragmatic-devx-plugin.git ~/pragmatic-devx-plugin
```

**2. Register the plugin:**

```bash
codex plugin add ~/pragmatic-devx-plugin
```

The `.codex-plugin/plugin.json` manifest is picked up automatically. Skills load when Codex detects matching intent.

---

### Gemini CLI

**1. Clone the repository:**

```bash
git clone https://github.com/rvfvazquez/pragmatic-devx-plugin.git ~/pragmatic-devx-plugin
```

**2. Install the extension:**

```bash
gemini extension install ~/pragmatic-devx-plugin
```

The extension is registered via `gemini-extension.json`. At session start, Gemini loads `GEMINI.md`, which references the included skills.

---

### Cursor

**1. Clone the repository:**

```bash
git clone https://github.com/rvfvazquez/pragmatic-devx-plugin.git ~/pragmatic-devx-plugin
```

**2. Register the plugin in Cursor settings:**

Open **Settings → Features → Custom plugins** and add the path to the cloned directory. The `.cursor-plugin/plugin.json` manifest is picked up automatically.

Skills load as conversation context when Cursor detects matching intent. The SessionStart hook injects project constitution and spec state into each new session.

---

### Antigravity (agy)

```bash
agy plugin install https://github.com/rvfvazquez/pragmatic-devx-plugin
```

Antigravity reads `package.json` → `"pi"` section, loads `.pi/extensions/pragmatic-devx.ts`, and registers the `skills/` directory for skill discovery. At session start, the extension injects `pragmatic-howto` as bootstrap context so the agent knows the full skill map without an explicit prompt.

---

### OpenCode

Add the plugin to your `opencode.json` (project or `~/.config/opencode/`):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": ["pragmatic-devx-plugin@git+https://github.com/rvfvazquez/pragmatic-devx-plugin.git"]
}
```

On OpenCode 1.x the key is `plugin` instead of `plugins`. For a local clone, point the entry at the repository directory (OpenCode 2.0.4+ rejects paths to a single `.js` file, which is why the repo root has an `index.js` shim). Restart OpenCode afterwards.

The plugin (`.opencode/plugins/pragmatic-devx.js`) works on both OpenCode generations: it registers the `skills/` directory with OpenCode's native `skill` tool, and injects `pragmatic-howto` plus an OpenCode tool mapping into the first message of each session. The three subagents under `agents/` are Claude Code definitions and are not installed in OpenCode, so `pragmatic-spec-build` and the discovery interviews take their no-subagent fallbacks and do that work in the main session.

## Skill Lifecycle

The plugin organizes its skills into three core layers, plus an optional initiative layer above them for problems too large for a single feature. Each layer builds on the one above it — but you can start at any layer that matches your current need.

```
LAYER -1 (optional) ── Initiative         (once per large, multi-feature effort)
LAYER 0 ── Project Constitution  (once per project)
LAYER 1 ── Arch Spec Track       (once per module)
LAYER 2 ── Feature Spec Track    (once per feature)
```

### Layer -1 — Initiative (Optional)

Only needed when a problem is too large for a single feature spec — several related but independently shippable capabilities at once.

```
pragmatic-initiative-create → pragmatic-initiative-deliver
                                        │
                     fans out into N runs of the Arch + Feature
                     Spec Track flow below, one per feature —
                     dependency-ordered, not parallel
```

> "We need multi-tenant support — billing, admin roles, and data isolation all at once. Break it down."

`pragmatic-initiative-create` charts the breakdown into `docs/initiatives/<slug>.md` — dependency-ordered features, whether architecture work is needed first, and a one-time autonomy setting. `pragmatic-initiative-deliver` then walks that chart, running the exact same Arch Spec Track and Feature Spec Track flows described below, once per feature, until every row is checked. See the dedicated sections further down for how each individual feature's spec is created, validated, built, and checked — the initiative layer doesn't change any of that, it only sequences it across more than one feature.

### Big Picture

Both tracks below can also be entered via `pragmatic-reverse-engineer` when code already exists with no spec or arch spec at all — see [Reverse Engineering — an Alternate Entry Point](#reverse-engineering--an-alternate-entry-point) further down. The diagram starts from a description of something not yet built; reverse engineering starts from the code instead and hands off into the same `arch-spec-create` / `spec-create` boxes shown here.

```
╔══════════════════════════════════════════════════════════════════╗
║              pragmatic-project-constitution                      ║
║  Project identity · global tech stack · cross-module rules       ║
║  AI guardrails                  (auto-loaded every session)      ║
╚══════════════════════════╤═══════════════════════════════════════╝
                           │ consulted by every skill below
          ┌────────────────┴─────────────────────────┐
          │                                           │
          ▼                                           │
┌─────────────────────┐                              │
│   ARCH SPEC TRACK   │                              │
│                     │                              │
│  arch-spec-create   │                              │
│         │           │                              │
│  arch-spec-validate │                              │
│       │    ▲        │                              │
│       │    └─ arch-spec-update (revise)            │
│       │             │                              │
│  arch-spec-check    │                              │
│    │        │       │                              │
│ CONFORM  NON-CONFORM│                              │
│    │        │       │                              │
│    │   Option A: fix code → re-check               │
│    │   Option B: arch-spec-update → re-check       │
└────┼────────────────┘                              │
     │                                               │
     │  arch rules flow into feature spec track      │
     │  at three points (see below)                  │
     │                                               ▼
     │                              ┌────────────────────────────┐
     │                              │   FEATURE SPEC TRACK       │
     │                              │                            │
     │   ┌── reads docs/arch/ ──────►  spec-create              │
     │   │                          │       │                    │
     │   │                          │  spec-validate             │
     │   │                          │     │    ▲                 │
     │   │                          │     │    └─ spec-update    │
     │   │                          │     │       (revise)       │
     │   │                          │     │                      │
     │   ├── loads arch rules ───────►  spec-build              │
     │   │   (constraint brief)     │       │                    │
     │   │                          │  spec-check               │
     │   └── enforces arch rules ───►    │       │              │
     │                              │  PASS    FAIL             │
     │                              │  (done)    │              │
     │                              │         spec-update       │
     │                              │         (and re-run)      │
     └──────────────────────────────┴────────────────────────────┘
```

---

### Reverse Engineering — an Alternate Entry Point

When code already exists with no spec or arch spec at all, `pragmatic-reverse-engineer` is the entry point instead of starting a lifecycle interview from scratch. It scans the code, tags findings CONFIRMED (observable) or INFERRED (a guess), then hands off to `pragmatic-arch-spec-create` and/or `pragmatic-spec-create` — those two skills still author and own the documents; this is only a different way to arrive at their first step. See the dedicated section below.

---

### Layer 0 — Project Constitution

Defined **once per project**, before any spec or arch work begins. The constitution is loaded automatically at every session and constrains all skills below it.

> "Create a project constitution — we use TypeScript and PostgreSQL everywhere, AuthModule owns all user identity, and the AI must never add a new dependency without asking first."

`pragmatic-project-constitution` runs a discovery interview (scanning existing `docs/arch/`, `.claude/rules/`, and `CLAUDE.md` first to avoid re-asking what's already decided), then writes two files:

- `docs/constitution.md` — human-readable governance document with project identity, global tech stack decisions, cross-module rules, and AI guardrails
- `.claude/rules/00-project-constitution.md` — directive form, prefixed `00-` so it loads before any module-specific rules in every session

If a future spec, implementation, or arch decision conflicts with the constitution, the skill stops and flags the conflict explicitly — it never silently picks a side.

---

### Layer 1 — Arch Spec Track

Defined **once per module**, before feature specs for that module are written. Arch specs act as rules files that the feature spec track reads automatically.

```
arch-spec-create → arch-spec-validate ──► arch-spec-check
                          ▲                      │
                   arch-spec-update ◄── NON-CONFORMANT (Option B)
                                                 │
                                        arch-spec-check (re-run)
```

**Step 1 — Document the architecture**

> "Create an architecture spec for the payments module."

`pragmatic-arch-spec-create` scans the codebase and generates `docs/arch/payments.arch.md` — component boundaries, ADRs, dependency direction, data flow, and NFRs.

**Step 2 — Validate the spec document**

> "Is the payments arch spec ready to use as reference?"

`pragmatic-arch-spec-validate` reviews the document in isolation (not the code). Checks completeness, soundness (no circular coupling), clarity, and design quality. Outputs a grouped PASS / WARN / FAIL report.

**Step 3 — Check code conformance**

> "Does the payments code follow the arch spec?"

`pragmatic-arch-spec-check` compares the live codebase against the declared rules via static analysis (file structure, imports, naming, dependency direction). Every violation includes a mandatory **How to Fix** block.

**Step 4a — Fix the code (Option A)**

The code is wrong. Fix it to match the spec, then re-run `pragmatic-arch-spec-check`.

**Step 4b — Update the spec (Option B)**

> "We adopted an anti-corruption layer — the spec hasn't caught up yet."

`pragmatic-arch-spec-update` captures the decision as a new ADR (options, rationale, consequences), deprecates the superseded ADR, bumps the version, and appends a changelog entry. Re-run `pragmatic-arch-spec-check` to confirm the spec now describes reality.

---

### Layer 2 — Feature Spec Track

Run **once per feature or story**, after the module's arch spec is in place (if one exists). The feature spec track reads arch rules at three points automatically — no extra configuration needed.

```
spec-create → spec-validate ──► spec-build → spec-check
                   ▲                               │
             spec-update ◄────────── FAIL ─────────┘
```

| Step | Skill reads arch spec | What it does with it |
|---|---|---|
| `spec-create` | yes | Respects module boundaries and technology decisions when drafting the spec |
| `spec-build` | yes | Builds a constraint brief (dependency direction, naming, forbidden imports) before writing any code |
| `spec-check` | yes | Enforces arch rules as additional conformance criteria alongside spec acceptance criteria |

**Step 1 — Write the spec**

> "Create a spec for the notifications module — it should support email and in-app channels."

`pragmatic-spec-create` scans the codebase, reads the constitution and any arch specs in `docs/arch/`, then generates `docs/specs/notifications.md` with all sections filled in and `[TODO: ...]` markers for open decisions.

**Step 2 — Validate it**

> "Is the notifications spec ready for review?"

`pragmatic-spec-validate` runs 20+ checks (completeness, clarity, consistency, unresolved TODOs) and outputs a PASS / WARN / FAIL report — without touching the file.

**Step 3 — Resolve open items (if needed)**

> "Fill in the TODO for delivery ordering and bump the version."

`pragmatic-spec-update` preserves history, increments the version, and appends a changelog entry. Re-run `pragmatic-spec-validate` until the spec passes.

**Step 4 — Implement**

> "Implement the notifications spec — it's approved."

`pragmatic-spec-build` reads the spec and arch rules, builds a constraint brief, then implements each acceptance criterion as a tracked task with test stubs in Given/When/Then format.

**Step 5 — Verify**

> "Check if the notifications implementation matches the spec."

`pragmatic-spec-check` compares the live code against every acceptance criterion and applicable arch rules. Returns PASS (done) or FAIL with a diff-style report linking each gap to the criterion it violates.

---

## Skills

These are **context-triggered skills**, not slash commands. Just describe what you want in natural language and Claude will apply the right skill automatically.

---

### `pragmatic-howto`

The skill map and workflow guide — no output document of its own, just orientation. Establishes the document hierarchy (`constitution → arch spec → feature spec`, plus the optional initiative layer above them) and routes to the right skill for what you're trying to do.

**Triggers when you say things like:**
- "What pragmatic skills are available?"
- "How do I use this plugin?"
- "Show me the skill map"
- "Which skill should I use to document a feature?"
- Starting a session with no clear skill to invoke yet

**Example:**

> You: "I'm new to this plugin — what's the workflow for documenting a new module?"

Claude explains the document hierarchy, points to `pragmatic-project-constitution` if none exists yet, then walks through the arch-spec and feature-spec tracks — without writing anything itself.

---

### `pragmatic-triage`

Routes one work request through the project's process. Reads `docs/ai-sdlc-factory.yaml` — the project's declared **routes** (which path each kind of request takes) and **gates** (where work stops for a human) — or, without that file, the default routes in `skills/pragmatic-triage/references/ai-sdlc-factory-template.yaml`, which match the plugin's built-in lifecycle. It gathers facts from the code, the constitution, and existing specs, picks the first route whose condition holds, locates the current step from document state (`Status`, `## Build Log`, the initiative's `Build:` column), and lists the gates ahead before handing off to the next skill.

**Triggers when you say things like:**
- "Triage this request — where should it go?"
- "Does this need a spec, or can we just fix it?"
- "What's the next step for the billing export work?"
- "Add a gate to our factory: stop before build when the schema changes"

**Example:**

> You: "Enterprise customers want to sign in with their company's identity provider. Which path should this take?"

Claude finds no spec for SSO, sees the change adds a new authentication contract, picks the `feature` route, reports `pragmatic-spec-create` as the next step, and lists the gates ahead (the built-in `draft-block`, plus any project gate such as a contract sign-off). It starts `pragmatic-spec-create` only after you confirm.

Triage never bypasses a gate, never sets a spec `Status`, and writes no files. To set up or change routes or gates, it hands off to `pragmatic-factory-create`.

---

### `pragmatic-idea-assess`

Judges a raw idea before anything is specified. It applies the premise-check signals to the repository and constitution, asks one mandatory value round (who feels the pain, how it is handled today, what happens if nothing is done), proposes alternatives (always do nothing, reuse or buy, and a smaller version), gathers feasibility facts, writes a short premortem, and recommends a verdict: `go`, `needs-clarification` or `kill`. The verdict is a recommendation with sources; you decide, and the next skill runs only after you confirm.

**Use it when** the question is whether to build something at all, not how. Pass `--product` (or ask for a product or market evaluation) to add target users, success metrics and one `fact-finder` alternatives survey; the lens is off by default.

**Output:** `docs/ideas/<slug>.md`, including `Leads to:` with the slug(s) of the spec, initiative or arch spec a `go` points to.

If your project has its own `docs/ai-sdlc-factory.yaml`, it does not get the new `idea` route automatically: add it by hand (copy it from `skills/pragmatic-triage/references/ai-sdlc-factory-template.yaml`) or re-run `pragmatic-factory-create`.

---

### `pragmatic-factory-create`

Creates or revises `docs/ai-sdlc-factory.yaml`, the file `pragmatic-triage` reads. It starts from the default routes, reads the constitution's AI Behavior Guardrails, and proposes a gate for each guardrail a spec can show (schema, API contract, external integration, security control), each with a `source` pointing to the rule. You can also declare a gate of your own that no document states yet; its `source` names the decision, and the lifecycle skills read it from the file. Guardrails that only surface while coding, such as adding a library, stay in-session asks.

**Triggers when you say things like:**
- "Set up our AI-SDLC factory"
- "Turn our constitution guardrails into gates"
- "Add a gate before build when the schema changes"
- "Add a route for hotfixes"

**Example:**

> You: "Set up the factory for this project."

Claude finds two guardrails in the constitution that a spec can show (schema changes, public API changes) and one that cannot (new dependencies). It proposes `schema-signoff` and `api-contract-signoff` gates before `pragmatic-spec-build`, resolved when a human sets the spec to `Approved` in a reviewed pull request, keeps the default routes, validates the file, and writes it after you confirm.

It never edits the constitution or specs, never removes the built-in `draft-block` gate, and never adds a gate without a written rule behind it.

---

### `pragmatic-spec-create`

Creates a structured technical specification document for a feature, story, or module.

Generates a full spec at `docs/specs/<feature-slug>.md` covering problem statement, goals, proposed solution, detailed design, and acceptance criteria.

The interview runs in Lean mode (fewer questions) or Full mode, chosen from your wording or asked. Called directly, `--lean` or `--full` sets it (`/pragmatic-spec-create --lean add a health endpoint`). Both modes fill every section of the spec.

**Triggers when you say things like:**
- "Create a spec for the notifications module"
- "Write a technical specification for this feature"
- "Document this story as a spec"
- "I need a spec for the payment flow"

**Example:**

> You: "Create a spec for the user authentication feature — it should support email/password and OAuth via Google."

Claude will scan the codebase for existing patterns, then generate `docs/specs/user-authentication.md` with all sections filled in and `[TODO: ...]` markers for decisions that still need human input.

---

### `pragmatic-spec-update`

Updates an existing specification with new requirements, corrections, or decisions.

Preserves existing content, increments the version, marks removed content as deprecated, and appends a changelog entry.

It does not edit a `Delivered` spec. Once a spec's build passes `pragmatic-spec-check`, the spec is a record of that change. A later change to the feature is a new **change spec** from `pragmatic-spec-create`, with `- **Changes**: <slug>` in its Overview. If the delivering branch is not merged yet, a person may set `Status` back to `Approved` by hand. See [`delivered-specs.md`](skills/pragmatic-spec-create/references/delivered-specs.md).

**Triggers when you say things like:**
- "Update the auth spec — token expiry is now 24h instead of 1h"
- "Add the rate limiting requirement to docs/specs/api-gateway.md"
- "Fill in the TODO items in the payment spec"
- "The acceptance criteria changed, revise the spec"

**Example:**

> You: "Update docs/specs/user-authentication.md — we decided to drop OAuth for now and support only email/password in v1."

Claude will update the relevant sections, bump the version to `1.1.0`, mark the OAuth content with `~~strikethrough~~`, and append a changelog entry with today's date.

---

### `pragmatic-spec-validate`

Validates a specification for completeness, clarity, and consistency.

Runs structured checks across completeness, clarity, consistency, and technical requirements. Outputs a detailed PASS/WARN/FAIL report without modifying the spec.

**Triggers when you say things like:**
- "Validate docs/specs/user-authentication.md"
- "Is this spec ready for review?"
- "Check the payment spec for completeness"
- "Run a quality check on this specification"

**Example:**

> You: "Validate the auth spec before we hand it off to the team."

Claude will check for missing acceptance criteria, vague language, unresolved TODOs, and inconsistencies between the proposed solution and the API design, then print a full report:

```
## Spec Validation Report
Overall Status: WARN

✓ Title & Status
✓ Problem Statement
⚠ Acceptance Criteria — only 1 defined, minimum is 2
✗ Security Considerations — section is empty
```

---

### `pragmatic-project-constitution`

Creates a project-wide governance document that defines what every agent, developer, and spec in the project must respect — regardless of module or feature.

Generates two artifacts: `docs/constitution.md` (human-readable governance document) and `.claude/rules/00-project-constitution.md` (auto-loaded by Claude Code every session). Covers project identity, non-negotiable tech stack decisions, cross-module constraints, and AI behavior guardrails.

**Triggers when you say things like:**
- "Create a project constitution"
- "Define the global rules for this project"
- "Set up project governance"
- "Define what the AI can decide alone"
- "Document global architecture decisions"

**Example:**

> You: "Create a project constitution — we use TypeScript and PostgreSQL everywhere, AuthModule owns all user identity, and the AI must never add a new dependency without asking first."

Claude will scan existing `docs/arch/`, `.claude/rules/`, and `CLAUDE.md` for decisions already in force, run a discovery interview for anything not yet documented, then generate `docs/constitution.md` with all four sections (project identity, global tech stack, cross-module rules, AI guardrails) and extract concrete directives into `.claude/rules/00-project-constitution.md` — loaded automatically in every future session.

---

### `pragmatic-project-constitution-update`

Applies targeted changes to an existing constitution — new rules, corrected decisions, deprecated constraints — without replacing the whole document.

Preserves every existing rule; a deprecated one gets struck through with a reference to its replacement rather than being deleted. Regenerates `.claude/rules/00-project-constitution.md` from only the active rules, and appends a changelog entry with the date, summary, and motivation.

**Triggers when you say things like:**
- "Update the constitution — we're adding a new compliance requirement"
- "Add a global rule about API versioning"
- "Change the tech stack decision in the constitution"
- "Deprecate the old naming convention rule"

**Example:**

> You: "Update the constitution — we now require SOC2-compliant logging for every service that touches customer data."

Claude confirms the scope (this is project-wide, affecting every existing and future spec), adds the new rule to `docs/constitution.md` with a changelog entry, and regenerates `.claude/rules/00-project-constitution.md` so the directive is active in every session from then on.

---

### `pragmatic-arch-spec-create`

Creates a software architecture technical specification document for a system, module, layer, or integration.

Generates a full architecture tech spec at `docs/arch/<name>.arch.md` covering context, design decisions (ADRs), component boundaries, architecture patterns, communication style, data flow, and non-functional requirements.

**Scope options:** `system` | `module` | `layer` | `integration` (default: `module`)

**Triggers when you say things like:**
- "Create an architecture spec for the payments module"
- "Document the architecture of the notification service"
- "Write an arch spec for the auth layer — scope is module"
- "I need an architecture document for the Stripe integration"

**Example:**

> You: "Create an architecture spec for the notification service — it needs to support email, push, and in-app channels."

Claude will scan the codebase for existing patterns, then generate `docs/arch/notification-service.arch.md` with a component diagram, ADRs for key decisions (e.g., sync vs async delivery), dependency direction, data flow for each channel, and a table of NFRs.

---

### `pragmatic-arch-spec-check`

Verifies whether the actual project code and structure conform to the rules declared in one or more architecture tech spec documents.

Language-agnostic — works with any codebase. Uses static analysis (file structure, imports, naming, dependency direction) to check conformance against the spec. Outputs a CONFORMANT/PARTIAL/NON-CONFORMANT report. Each violation includes a mandatory **How to Fix** block with the action, location, and expected outcome.

**Triggers when you say things like:**
- "Check if the code conforms to the architecture spec"
- "Does our project follow the arch spec?"
- "Run an architecture conformance check"
- "Are there any architecture violations in the codebase?"

**Example:**

> You: "Check if the payments module conforms to its architecture spec."

Claude will ask which spec(s) to check and which part of the project to scan, then compare the codebase against the declared components, boundaries, dependency direction, integrations, and patterns — and produce a full conformance report:

```
## Architecture Conformance Report
Overall Status: PARTIAL

### Violations (NON-CONFORMANT)
[Dependency Direction — Section 6] domain/OrderService imports infra/Database directly
  - How to fix:
    - Action: Introduce a repository interface in domain/ and move DB access to infra/
    - Where: src/domain/order_service.go, src/infra/order_repository.go
    - Outcome: domain/ depends only on the interface; infra/ implements it

### Conformant Checks
- All documented components present ✓
- Naming conventions followed ✓
```

---

### `pragmatic-arch-spec-validate`

Validates an architecture tech spec for completeness, consistency, and architectural soundness.

Checks completeness (goals, ADRs, component boundaries, data flow), architectural soundness (single responsibility, dependency direction, no circular coupling), clarity (diagrams, unambiguous language), and design quality. Outputs a structured PASS/WARN/FAIL report grouped by severity.

**Triggers when you say things like:**
- "Validate docs/arch/notification-service.arch.md"
- "Is the auth architecture spec ready for approval?"
- "Check the payments module arch spec for soundness"
- "Review this architecture document before we start building"

**Example:**

> You: "Validate the notification service arch spec — we're about to start implementation."

Claude will run 20 checks across completeness, soundness, clarity, and design quality, then print a grouped report:

```
## Architecture Tech Spec Validation Report
Overall Status: WARN

### Failed Checks (FAIL)
None.

### Warnings (WARN)
[Unresolved TODO] Section 9 — Performance strategy is [TODO: define strategy]

### Checks Passed (18/20)
✓ Context & Motivation
✓ At least one ADR
✓ Component boundaries defined
...
```

---

### `pragmatic-arch-spec-update`

Updates an existing architecture tech spec with new architectural decisions, corrections, or intentional deviations.

Preserves existing ADRs, increments the version semantically (patch/minor/major), deprecates superseded decisions without deleting history, and appends a changelog entry. This is the natural next step when `pragmatic-arch-spec-check` identifies a violation resolved via **Option B** — the code reflects an intentional evolution the spec has not yet captured.

**Triggers when you say things like:**
- "Update the payments arch spec — we adopted the anti-corruption layer"
- "Add an ADR for the caching decision we made"
- "The auth module no longer depends on the user service directly, update the spec"
- "Fill in the TODOs in the notification arch spec"

**Example:**

> You: "Update the notification service arch spec — we decided to use EventBridge instead of direct SQS calls."

Claude will confirm the scope of the change, capture the decision as a new ADR (with options considered, rationale, and consequences), deprecate any superseded ADR, bump the version, and append a changelog entry.

---

### `pragmatic-spec-build`

Translates an approved technical specification into a working implementation — guided by the spec, architecture documents in `docs/arch/`, and project rules in `.claude/rules/`.

Before writing a single line of code, synthesizes all constraints: technology decisions from the spec, component boundaries and dependency rules from architecture docs, and naming conventions from project rules. Then implements each acceptance criterion as a tracked task, generating test stubs in Given/When/Then format alongside the implementation.

The definition of done is explicit: `pragmatic-spec-check` returning PASS. On that PASS the skill sets the spec to `Status: Delivered`, in the same commit as the final Build Log, so the code and the status merge together. A `Delivered` spec is not built again.

**Triggers when you say things like:**
- "Implement the spec for the notifications module"
- "Build this feature from docs/specs/user-authentication.md"
- "Start implementing the payment flow spec"
- "Code this feature following the spec"
- "Build based on the approved spec"
- "Fix this small bug with a light build, no full spec"

**Example:**

> You: "Implement docs/specs/user-authentication.md — the spec is approved."

Claude will read the spec, scan `docs/arch/` for applicable architecture rules (dependency direction, naming conventions, forbidden imports), read `.claude/rules/` for project-level constraints, then build a constraint brief before writing any code. Implementation proceeds criterion by criterion, each tracked as a todo task, with test stubs generated in Given/When/Then format. Ends with an explicit prompt to run `pragmatic-spec-check` as the conformance gate.

**Light Path.** A small change with no spec, such as a bug fix, can skip the full spec when it adds no new contract. Claude first checks the facts: one module, at most three acceptance criteria, no public interface, data schema, integration or dependency change, and no declared factory gate. It then drafts a short spec (`Mode: Light`: problem, scope boundary with evidence, acceptance criteria) and writes it as `Approved` only after you confirm the criteria. The rest of the build is unchanged, including the task checkpoint, review and `pragmatic-spec-check`. If a fact fails, or the work later turns out to need a contract change, Claude stops and hands off to `pragmatic-spec-create`. The `bugfix` route in `docs/ai-sdlc-factory.yaml` uses this path after `pragmatic-debug`. Called directly, `--lean` asks for this path (the eligibility facts still decide) and `--full` skips it, sending a change with no spec to `pragmatic-spec-create`.

> You: "slugify returns a trailing hyphen for 'Hello, World!'. Fix it with a light build."

---

### `pragmatic-spec-check`

Verifies that an existing implementation actually matches its spec's acceptance criteria — the conformance gate `pragmatic-spec-build` ends by pointing to.

Reads the spec's acceptance criteria, interfaces, and section 8 Security item, then compares each against the real implementation with file/line evidence — never a summary judgment without a pointer to back it up. Reports across three independent dimensions (Acceptance Criteria Coverage, Structural Adherence, Open Items Resolved), each PASS/WARN/FAIL/N/A, rolled up into one Overall Status.

**Triggers when you say things like:**
- "Does the code match the notifications spec?"
- "Check conformance with docs/specs/user-authentication.md"
- "Verify the acceptance criteria were implemented"
- "Is the payment flow implementation done?"

**Example:**

> You: "Check if the user-authentication implementation matches the spec."

Claude reads every acceptance criterion, locates the corresponding code, and reports each as PASS (with the file/line that satisfies it) or FAIL (with what's missing and which skill fixes it — `[code]` for an implementation gap, `[pragmatic-spec-update]` if the spec itself needs to change), then rolls it up into one Overall Status.

---

### `pragmatic-score`

Grades a finished `pragmatic-spec-build` run with an LLM-as-a-judge rubric, using only what the repository records: the spec, its `## Build Log` (tasks, rulings, parked findings, deferred minors), the build commits, and a `pragmatic-spec-check` report for the current revision. The built-in rubric checks traceability, completion, verification, decisions on record, and scope, and returns `approve` (1.0), `insufficient_evidence` (0.5), or `block` (0.0) against a passing score of 0.8. A project can supply its own rubric through a `scorers` entry in `docs/ai-sdlc-factory.yaml`.

The grade is appended to a `### Scores` table under the Build Log, so later grades show the trend. Below the passing score, each gap becomes a proposal tagged with where the fix belongs (code, spec, constitution, rubric, or a plugin skill). None is applied.

**Triggers when you say things like:**
- "Score the build of docs/specs/billing-export.md"
- "Did this build meet our bar?"

---

### `pragmatic-domain-language`

Owns the project's domain language in `docs/glossary/`: `context-map.md` (contexts, who owns which concept, how contexts relate, translations) plus one glossary file per context (term, definition, words to avoid, identifier in code). It is also the single source of the procedures the other skills apply — locate the context (§1), challenge words during an interview (§2), write the glossary (§3), validate against it (§4), and name things in code (§5) — so `spec-create`, `arch-spec-create`, the update, validate, check, and build skills, the initiative skills, and the constitution skills all follow one set of rules.

**Triggers when you say things like:**
- "Rename Account to Customer in the glossary"
- "Add a term to the glossary"
- "Record that Billing owns Invoice"
- "Update the context map"
- "Sync the glossary with the code" (or the flags `--sync`, `--sync --context payments`)
- "Create the glossary and context map from the code" (also what `--sync` does when the project has no glossary yet)

**Example:**

> You: "We call it Account in the glossary but the business says Customer — and 'account' also means the login. Fix that."

Claude locates the context, proposes splitting the word into **Customer** (who buys) and **User** (who logs in) with a boundary case for each, lists the specs and arch specs that still say "Account", and — once you confirm — renames the term (moving "account" under Avoid), adds User, and records the resolved ambiguity. It never rewrites the specs themselves: each one is listed with the update skill it needs.

**Creating it from the code.** In a project with no `docs/glossary/`, a request to create the glossary from the code — or `--sync`, which has nothing to reconcile — runs **Bootstrap from Code**: it proposes one context per source directory (you confirm, merge, or rename them), scans each one, and presents a draft of contexts and terms with definitions marked as inferred, plus a boundary case per term. It shows relationships only when the code does, and says what the code cannot tell (the business word, the real definition, who owns what). Only after you confirm does it create `context-map.md` and one file per context together, with the `Code` and `Synced` columns filled in.

**Syncing with the code.** `--sync` (or a plain request, or the bare word `sync`) reconciles the glossary with what the code now says. It runs `scripts/glossary-drift.sh` (read-only, `grep`-based, usable on its own in CI or a pre-commit hook) to find `_In code_` identifiers that no longer exist and avoided words used as identifiers, scans only the files changed since each context's own `Synced` commit (a column in the map) for new candidate terms, and groups what it found for you to confirm. Each item goes either way — the code is right and the glossary changes, or the glossary is right and a rename is recorded as pending — and nothing is written, and no code is touched, before you confirm. It does not check ownership or relationships yet.

> You: "sync the glossary with the code"
>
> Claude reports, per group: *gone* (`Charge` no longer exists; `PaymentCharge` looks like its rename — update `_In code_`?), *avoided word in code* (`Customer`, 9 uses in `src/payments/service.go` — record a pending rename?), and *new* (`Settlement` — drafted with a definition and a boundary case). After you answer, it writes the accepted changes and sets that context's `Synced` to the current commit.

---

### `pragmatic-reverse-engineer`

Generates a feature spec or architecture spec by scanning existing, undocumented code — instead of interviewing a human about something not yet built.

Never creates or owns files in `docs/specs/` or `docs/arch/` itself: it discovers, tags findings by confidence, and hands off to `pragmatic-spec-create` / `pragmatic-arch-spec-create`, which run their normal steps (constitution check, existing-file guard) unmodified. Its only edit to the resulting document is a `## Provenance` append. It owns one file of its own: the session report at `docs/reverse-engineering/<session-slug>-<date>.report.md`.

**Triggers when you say things like:**
- "Reverse engineer a spec from this code"
- "Generate a spec from the existing code"
- "Document what this legacy module already does"
- "This code has no spec — can you write one from what's actually there?"

**Example:**

> You: "This payments module has no docs at all. Reverse engineer a spec from the code."

Claude asks whether this pass is about **Architecture**, **Feature**, or **Both** — never inferred from wording, since it decides which template and which downstream skill to use. For a Feature pass, it scans the module (problem/goal inferred, scope and tech stack confirmed, acceptance criteria drafted from existing tests), then hands the brief to `pragmatic-spec-create`, which confirms it with you and writes `docs/specs/payments.md` as usual. Claude then appends a `## Provenance` section to that file and writes a session report at `docs/reverse-engineering/payments-2026-08-15.report.md` summarizing confirmed vs. inferred findings. If no target is named, candidate module boundaries are discovered repo-wide and presented for you to pick one or several — each is then handed off and confirmed one at a time, never batched.

---

### `pragmatic-initiative-create`

Charts the path for a problem too large for a single feature spec — decomposes it into a dependency-ordered list of features, decides whether architecture work is needed first, and records a one-time autonomy setting for delivery. Creates no feature spec, arch spec, or code itself.

**Triggers when you say things like:**
- "This is too big for one spec, help me break it down"
- "Plan this initiative"
- "Figure out what specs we need for the billing overhaul"
- "Chart the path for this large effort"

**Example:**

> You: "We need to add multi-tenant support — billing, admin roles, and data isolation all at once. Break it down."

Claude confirms the destination, detects that this spans multiple trust boundaries and needs `docs/arch/multi-tenant.arch.md` first, decomposes the rest into dependency-ordered features (e.g. `tenant-data-isolation` before `tenant-billing`), asks whether delivery should be autonomous or supervised, and writes `docs/initiatives/multi-tenant-support.md` with the full breakdown. Nothing is built yet — that's `pragmatic-initiative-deliver`'s job.

---

### `pragmatic-initiative-deliver`

Walks an existing initiative's feature table end-to-end — creating, validating, and building each feature's spec in dependency order via the existing lifecycle skills — until every feature is checked or a real blocker is hit.

**Triggers when you say things like:**
- "Deliver this initiative"
- "Build out all the features in the multi-tenant initiative"
- "Run the initiative"
- "Go execute the plan for X"

**Example:**

> You: "Deliver docs/initiatives/multi-tenant-support.md."

Claude dispatches `pragmatic-arch-spec-create` for the named arch spec first, then walks the feature table: `pragmatic-spec-create` (Lean mode) → `pragmatic-spec-validate` → `pragmatic-spec-build` → `pragmatic-spec-check` per feature, updating the initiative document's Status/Build columns after every step. If the initiative was charted as autonomous, it proceeds through validated specs without waiting for a human to set `Approved`; every `HARD-GATE` in the dispatched skills still applies exactly as it would if you ran them one by one. To deliver independent features in parallel, run `pragmatic-initiative-deliver` in several sessions: each claims a feature whose dependencies are all `Checked` through the table's `Claimed by` column, so no two sessions pick the same one.

---

## Project Structure

```
pragmatic-devx-plugin/
├── .claude-plugin/
│   ├── plugin.json                # Claude Code manifest
│   ├── marketplace.json           # Marketplace registry
│   └── hooks/
│       └── hooks.json             # SessionStart hook (Claude Code)
├── .codex-plugin/
│   └── plugin.json                # Codex adapter manifest
├── .cursor-plugin/
│   └── plugin.json                # Cursor adapter manifest
├── .pi/
│   └── extensions/
│       └── pragmatic-devx.ts      # Antigravity (agy) Pi extension
├── GEMINI.md                      # Gemini skill index
├── gemini-extension.json          # Gemini extension manifest
├── hooks/
│   ├── hooks.json                 # SessionStart hook definition
│   ├── hooks-cursor.json          # Cursor-specific hook definition
│   ├── run-hook.cmd               # Cross-platform hook runner (Windows/Unix)
│   └── session-start              # Hook script — injects project context
├── skills/
│   ├── pragmatic-pr-review/       # GitHub PR review and specialist guidance
│   ├── pragmatic-debug/           # Failure reproduction and diagnosis
│   ├── pragmatic-score/
│   │   ├── SKILL.md               # Grades a finished build from recorded evidence
│   │   └── references/
│   │       └── build-quality-rubric.md  # Default rubric, labels, passing score
│   ├── pragmatic-factory-create/
│   │   └── SKILL.md               # Writes docs/ai-sdlc-factory.yaml (routes and gates)
│   ├── pragmatic-triage/
│   │   ├── SKILL.md               # Routes a request through docs/ai-sdlc-factory.yaml
│   │   └── references/
│   │       └── ai-sdlc-factory-template.yaml  # Default routes and gates
│   ├── pragmatic-idea-assess/
│   │   ├── SKILL.md               # Judges a raw idea: go / needs-clarification / kill
│   │   └── references/
│   │       └── template.md        # Idea document template (docs/ideas/<slug>.md)
│   ├── pragmatic-howto/
│   │   ├── SKILL.md               # Bootstrap skill — maps all skills and lifecycle
│   │   └── references/
│   │       └── skill-map.md       # Full per-skill reference
│   ├── pragmatic-project-constitution/
│   │   └── SKILL.md
│   ├── pragmatic-project-constitution-update/
│   │   └── SKILL.md
│   ├── pragmatic-spec-create/
│   │   ├── SKILL.md
│   │   └── references/
│   │       └── template.md        # Feature spec template
│   ├── pragmatic-spec-update/
│   │   └── SKILL.md
│   ├── pragmatic-spec-validate/
│   │   └── SKILL.md
│   ├── pragmatic-spec-build/
│   │   └── SKILL.md               # Includes HARD-GATE: blocks execution on Draft specs
│   ├── pragmatic-spec-check/
│   │   └── SKILL.md
│   ├── pragmatic-arch-spec-create/
│   │   ├── SKILL.md
│   │   └── references/
│   │       └── template.md        # Architecture spec template
│   ├── pragmatic-arch-spec-validate/
│   │   └── SKILL.md
│   ├── pragmatic-arch-spec-check/
│   │   └── SKILL.md
│   ├── pragmatic-arch-spec-update/
│   │   └── SKILL.md
│   ├── pragmatic-domain-language/
│   │   ├── SKILL.md               # §1–§5 shared domain-language procedures + direct edits
│   │   ├── references/
│   │   │   ├── glossary-template.md     # docs/glossary/<context>.md format
│   │   │   └── context-map-template.md  # docs/glossary/context-map.md format
│   │   ├── scripts/
│   │   │   └── glossary-drift.sh        # read-only drift report (STALE / AVOIDED)
│   │   └── examples/                    # context map + one glossary per context
│   ├── pragmatic-reverse-engineer/
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   ├── discovery-heuristics.md  # Component/feature boundary detection, confidence tagging
│   │   │   └── report-template.md       # Session report template
│   │   └── examples/
│   │       └── example-session-report.md
│   ├── pragmatic-initiative-create/
│   │   ├── SKILL.md
│   │   └── references/
│   │       └── template.md        # Initiative document template
│   ├── pragmatic-initiative-deliver/
│   │   └── SKILL.md
│   └── pragmatic-initiative-status/
│       └── SKILL.md               # disable-model-invocation: true — internal use only
├── agents/
│   ├── tdd-implementer.md         # Dispatched by pragmatic-spec-build (Interleaved strategy)
│   ├── task-reviewer.md           # Dispatched by pragmatic-spec-build after each task, on fix rounds, and once for the whole build (read-only review)
│   ├── fact-finder.md             # Dispatched by *-create skills for external fact lookups
│   └── scorer.md                  # Dispatched by pragmatic-score to grade a build (read-only)
├── assets/
│   ├── logo.svg                   # 100×100 plugin logo
│   └── icon-small.svg             # 32×32 compact icon
├── scripts/
│   ├── bump-version.sh            # Updates version in all 5 manifests atomically
│   ├── release.sh                 # Tags origin/main and publishes the GitHub release from RELEASE-NOTES.md
│   └── sync-agents.sh             # Syncs CLAUDE.md → AGENTS.md
├── tests/
│   ├── glossary-drift/
│   │   └── run.sh                 # Fixture-repo test for glossary-drift.sh
│   └── skill-triggering/
│       ├── run-test.sh            # Single-skill trigger test
│       ├── run-all.sh             # Runs all prompts, reports PASS/FAIL
│       └── prompts/               # Natural-language trigger prompts (<skill>.txt, optionally <skill>.<variant>.txt)
├── package.json                   # Pi/Antigravity manifest (pi.extensions + pi.skills)
├── AGENTS.md                      # Mirror of CLAUDE.md for Codex/OpenAI agents
├── CLAUDE.md                      # AI agent contributor guidelines
├── RELEASE-NOTES.md               # Version history
├── LICENSE
└── README.md
```

## License

MIT
