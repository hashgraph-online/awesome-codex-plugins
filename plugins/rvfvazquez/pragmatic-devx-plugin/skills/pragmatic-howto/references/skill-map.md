# Pragmatic DevX — Skill Map

Complete reference for all skills in the pragmatic-devx plugin: purpose, outputs, pre-conditions, and guards.

---

## Pull Request Review and Debugging

These skills ship with Pragmatic DevX and use project specs and ADRs as evidence when available.

| Skill | Entry point | Output |
|---|---|---|
| `pragmatic-pr-review` | GitHub PR URL or number | Findings with evidence at the reviewed revision, engineering and security review, and CI and scan coverage |
| `pragmatic-debug` | Free-text symptom, issue, logs, or failing command | Reproduction attempt, diagnosis with confidence, and a way to verify a correction |

For checking implementation against a named spec, see `pragmatic-spec-check` or `pragmatic-arch-spec-check` below.

## Triage

### pragmatic-triage

**Purpose:** Route one work request through the project's process: pick its route, locate the current step from document state, and list the gates ahead.

**Output:** A routing report in chat (route, path with the current step marked, gates ahead, next skill). Writes no files; hands off to `pragmatic-factory-create` to set up or change routes or gates.

**Pre-conditions:** None. Without `docs/ai-sdlc-factory.yaml`, uses `references/ai-sdlc-factory-template.yaml` (default routes matching the built-in lifecycle).

**Behavior:**
- Validates `docs/ai-sdlc-factory.yaml` before use; an invalid file stops triage rather than silently falling back to defaults.
- Gathers facts from the request, constitution, existing specs/arch specs/initiatives, and the code before asking anything; routes are judged against those facts in file order, first match wins.
- Asks one `AskUserQuestion` only when two routes fit and the facts cannot separate them, with a sourced `➡️` recommendation.
- Hands off to the next skill with the Skill tool after the user confirms; with no human in the session, stops after the report.

**Guard (HARD):** Never bypasses a gate, never sets a spec `Status`, never edits the constitution, specs, or skills. Gates marked `editable: false` (such as `draft-block`, the `pragmatic-spec-build` HARD-GATE) cannot be removed from `docs/ai-sdlc-factory.yaml`; every project-added gate needs a `source`.

---

### pragmatic-factory-create

**Purpose:** Create or revise `docs/ai-sdlc-factory.yaml` — the project's routes and gates. The only skill that writes this file.

**Output:** `docs/ai-sdlc-factory.yaml`

**Pre-conditions:** `docs/constitution.md` loaded if present (gates derive from its section 5, AI Behavior Guardrails). Without it, offers `pragmatic-project-constitution` first, or continues with routes and built-in gates only.

**Behavior:**
- Creation starts from `../pragmatic-triage/references/ai-sdlc-factory-template.yaml`; revision starts from the current file and ends in a diff.
- Proposes a gate before `pragmatic-spec-build` for each guardrail a spec can show (schema, API contract, external integration, security control); guardrails visible only while coding stay in-session asks.
- One `AskUserQuestion` call: which gates, how a gate is resolved (➡️ spec `Status: Approved` in a reviewed PR), and whether to keep the default routes.
- Validates the draft (schema version, known skills in every path, unique names, a `source` on every added gate, any `source` document stating the rule, `editable: false` gates intact) and writes only after confirmation.

**Guard:** Never adds a gate without a `source`; a gate no document states is declared in the file itself, with the decision named in `source`. Never removes or weakens an `editable: false` gate. Never edits the constitution, specs, or skills.

---

## Governance

### pragmatic-project-constitution-update

**Purpose:** Apply targeted changes to an existing `docs/constitution.md` — new rules, corrected decisions, deprecated constraints — while preserving history and regenerating the auto-loaded rules file.

**Output:** Updated `docs/constitution.md` + regenerated `.claude/rules/00-project-constitution.md`

**Pre-conditions:** `docs/constitution.md` must exist. If not → use `pragmatic-project-constitution`.

**Behavior:**
- Preserves all existing rules; deprecated rules get `~~strikethrough~~` with reference to replacement
- Regenerates `.claude/rules/00-project-constitution.md` with only active (non-deprecated) rules
- Appends changelog entry with date, summary, and motivation
- Bumps version (patch for corrections, minor for new rules)

**Guard:** Confirms scope and motivation before writing — constitution changes are project-wide and affect every spec and session.

---

### pragmatic-project-constitution

**Purpose:** Create `docs/constitution.md` — the single source of truth for decisions that apply across all modules, features, and architecture specs.

**Output:** `docs/constitution.md`

**Pre-conditions:**
- No `docs/constitution.md` exists yet.
- For updates to an existing constitution, a dedicated update skill is planned.

**Covers:**
- Project identity and global technology stack decisions
- Security Baseline (document section 3): authentication model, authorization model, secrets management, data classification, security baseline reference
- Cross-module constraints and naming conventions
- AI behavior guardrails: what Claude must always ask vs. can decide autonomously

**Guard:** If a constitution already exists, STOP and confirm before replacing it. Do not silently overwrite.

---

## Ideas

Assessments live in `docs/ideas/<idea-slug>.md`. Use this layer only when it is not yet established that the idea should be built.

---

### pragmatic-idea-assess

**Purpose:** Judge a raw idea against the repository's facts and the user's answers, and record a go / needs-clarification / kill recommendation before any spec exists.

**Output:** `docs/ideas/<idea-slug>.md` (with `Leads to:` naming the spec, initiative or arch spec a `go` points to)

**Pre-conditions:**
- If an assessment exists for this slug, STOP and confirm before replacing it.
- `docs/constitution.md` loaded if present (not required).

**Behavior:**
- Applies the premise-check signals as facts, without its reconsider question.
- One mandatory value round (who feels the pain, how it is handled today, what happens if nothing is done), answered by the user.
- Alternatives always include do nothing, reuse/buy, and a smaller version.
- `--product` (or an explicit product/market request) adds target users, success metrics and one `fact-finder` alternatives survey; off by default.
- The verdict is a `➡️` recommendation with sources; the user decides, and the next skill is invoked only on confirmation.

---

## Initiatives

All initiatives live in `docs/initiatives/<initiative-slug>.md`. Use this layer only when a problem is too large for a single feature spec — a single feature should go straight to `pragmatic-spec-create`.

---

### pragmatic-initiative-create

**Purpose:** Decompose a large, multi-feature problem into a dependency-ordered breakdown before creating any feature spec or arch spec.

**Output:** `docs/initiatives/<initiative-slug>.md` (Status: Charted)

**Pre-conditions:**
- No initiative file exists for this slug yet.
- `docs/constitution.md` checked first (load if present).

**Premise check:** go, clarify or reconsider.

**Behavior:**
- Reuses `pragmatic-spec-create` Step 2.5's over-broad-scope test — but where that step recommends splitting, here the same signal means architecture work is needed before any feature.
- Orders the Features table topologically; a dependency cycle stops the skill rather than picking an arbitrary order.
- Records a one-time `autonomous execution: yes/no` setting in `## Notes`, read by `pragmatic-initiative-deliver` and never re-asked per feature.

**Guard:** If an initiative already exists at the target path, STOP. Offer `pragmatic-initiative-deliver` instead. Only replace if the user explicitly confirms.

---

### pragmatic-initiative-deliver

**Purpose:** Walk an existing initiative's feature table end-to-end, creating, validating, and building each feature's spec in dependency order.

**Output:** Updated `docs/initiatives/<initiative-slug>.md` (running log) plus every feature spec and arch spec it dispatches `pragmatic-spec-create`/`pragmatic-arch-spec-create` to produce.

**Pre-conditions:** Initiative exists at `docs/initiatives/<initiative-slug>.md`.

**Behavior:**
- Dispatches `pragmatic-arch-spec-create` first if `## Architecture` names one that doesn't exist yet.
- Per feature, in table order: `pragmatic-spec-create` (Lean mode) → `pragmatic-spec-validate` → (`pragmatic-spec-update` once, only on FAIL) → `pragmatic-spec-build` → `pragmatic-spec-check`.
- Uses the internal `pragmatic-initiative-status` skill (`disable-model-invocation: true`, never user-invoked) to decide readiness at each step.
- `autonomous execution: yes` treats `Status: Review` + a clean validate as sufficient to proceed to build, without a human setting `Approved`; `autonomous execution: no` pauses for approval before every build.

**Guard:** Never bypasses `pragmatic-spec-build`'s own HARD-GATE or any other dispatched skill's gate — the autonomy setting only changes who is allowed to treat those conditions as met. A blocker that survives one `pragmatic-spec-update` retry stops the whole walk rather than skipping ahead.

---

## Feature Specs

All feature specs live in `docs/specs/<feature-slug>.md`.

---

### pragmatic-spec-create

**Purpose:** Formalize a feature, story, or module as a structured spec document from scratch.

**Output:** `docs/specs/<feature-slug>.md` (Status: Draft)

**Arguments:** `[--lean | --full]` sets the interview depth ahead of any wording; without it, the depth comes from the request or is asked.

**Pre-conditions:**
- No spec file exists for this feature slug yet.
- `docs/constitution.md` checked first (load if present).

**Premise check:** go, clarify or reconsider (skipped when called with `premise-check=skip`).

**Spec sections produced:**
1. Overview (title, status, author, created, version)
2. Problem Statement
3. Goals & Non-Goals
4. Proposed Solution
5. Technology Decisions
6. Detailed Design (API/Interface, Data Model, Behavior & Logic)
7. Acceptance Criteria — includes a security acceptance criterion (negative assertion) when section 8's Security item applies
8. Technical Considerations — includes a required **Security** item (untrusted input, authN, authZ, sensitive data, abuse case), inherited from the constitution Security Baseline where one exists
9. Open Questions

Changelog is not part of the initial document — it is appended later by `pragmatic-spec-update` on the first edit.

**Guard:** If a spec already exists at the target path, STOP. Offer `pragmatic-spec-update` or `pragmatic-spec-validate` instead; if that spec is `Delivered`, offer only a change spec (`- **Changes**: <slug>`). Only replace if the user explicitly confirms.

---

### pragmatic-spec-validate

**Purpose:** Structured quality review of an existing spec before it moves to Review or Approved status.

**Output:** PASS / FAIL report with specific failure items and remediation hints.

**Pre-conditions:** Spec exists at `docs/specs/<feature-slug>.md`.

**Checks:**
- Status field is present and valid
- No open `[TODO: ...]` placeholders in critical sections
- Technology decisions are explicit (no "TBD")
- Acceptance criteria are testable and unambiguous
- Section 8 Security item addressed (FAIL/WARN/PASS, not "mentioned"); security criteria are testable
- Internal consistency (no contradictions between sections)
- Changelog is present

---

### pragmatic-spec-update

**Purpose:** Apply targeted changes to an existing spec — new decisions, corrections, additional requirements.

**Output:** Updated `docs/specs/<feature-slug>.md` with incremented version and new changelog entry.

**Pre-conditions:** Spec exists.

**Behavior:**
- Preserves existing content and changelog history.
- Marks removed content as deprecated (strikethrough), not deleted.
- Bumps version (patch for corrections, minor for new requirements).
- Appends changelog entry with date, change description, and author.

**Guard:** If spec is in `Approved` status and the change affects acceptance criteria, confirm with the user before proceeding. A `Delivered` spec is never updated: the skill refuses and offers a change spec (`pragmatic-spec-create`, `- **Changes**: <slug>`).

---

### pragmatic-spec-build

**Purpose:** Translate an approved spec into a working implementation, guided by spec decisions, architecture constraints, and project rules.

**Pre-conditions:**
- Spec exists with `Status: Review` or `Status: Approved`. A `Delivered` spec has nothing left to build; the skill stops and offers a change spec.
- On the check's PASS, the skill sets the spec to `Status: Delivered`.
- No open `[TODO: ...]` items in technology decisions or acceptance criteria.
- Architecture specs loaded from `docs/arch/` if they exist.
- Constitution loaded from `docs/constitution.md` if it exists.

**Guard (HARD):** DO NOT write any implementation code if:
- Spec status is `Draft`
- Spec has unresolved TODO items in critical sections

Assert the block and instruct the user to run `pragmatic-spec-validate` + `pragmatic-spec-update` first.

**Light Path:** with no spec, a change that stays in one module, needs at most three acceptance criteria, changes no public interface, data schema, integration or dependency, and meets no declared factory gate gets a short spec (`references/light-spec-template.md`, `Mode: Light`: problem, scope boundary with evidence, criteria). It is written as `Approved` only after a person confirms the criteria in the session; the rest of the build, including the checkpoint and `pragmatic-spec-check`, is unchanged. An ineligible change, or one that turns out to need a contract change mid-build, stops and goes to `pragmatic-spec-create`. `pragmatic-spec-validate` and `pragmatic-spec-check` check a light spec against its own sections. Arguments `[--lean | --full]` only state a preference: `--lean` still needs the eligibility facts, `--full` sends a change with no spec to `pragmatic-spec-create`.

**Definition of done:** `pragmatic-spec-check` returns PASS for all acceptance criteria.

---

### pragmatic-score

**Purpose:** Grade a completed `pragmatic-spec-build` run against a rubric (LLM-as-a-judge), using only evidence recorded in the repository.

**Output:** One row appended to `### Scores` under the spec's `## Build Log` (date, rubric, label, score, passing score, revision, judge, evidence), plus improvement proposals in chat when below passing.

**Pre-conditions:** Spec has a `## Build Log`. Rubric from a `scorers` entry in `docs/ai-sdlc-factory.yaml` for `pragmatic-spec-build`, else `references/build-quality-rubric.md` (labels `approve` 1.0 / `insufficient_evidence` 0.5 / `block` 0.0, passing 0.8).

**Behavior:**
- Reuses a `pragmatic-spec-check` report only if it names the current revision; otherwise dispatches `pragmatic-spec-check`.
- Grades through the internal `scorer` agent when the `Agent` tool is available; otherwise grades in-session and records the judge as `same session`.
- Each criterion is holds / fails / cannot verify with a citation; an unverifiable claim never counts as holding.
- Below passing, proposes fixes tagged `[code]`, `[pragmatic-spec-update]`, `[pragmatic-project-constitution-update]`, `[rubric]`, or `[plugin skill]` — never applies them.

**Guard:** Appends only to `### Scores`; never edits code, tests, spec content, or other Build Log rows.

---

### pragmatic-spec-check

**Purpose:** Verify that the existing implementation matches the spec's acceptance criteria.

**Output:** Conformance report across three independent dimensions — Acceptance Criteria Coverage, Structural Adherence, and Open Items Resolved — each rated PASS / WARN / FAIL / N/A, with an aggregated Overall Status of PASS / WARN / FAIL.

**Pre-conditions:** Spec exists + some implementation exists to check.

**Behavior:**
- Reads the spec's acceptance criteria (section 7), interfaces/types (6.1, 6.2), the section 8 Security item, and open `[TODO: ...]` items.
- Reads the relevant implementation files.
- Dimension 2 (Structural & Security-Control Adherence) verifies section 8 security controls exist in the code (ownership check, input validation, no hardcoded secret). A security-criterion FAIL is always `[code]` and blocks "done".
- Reports each item individually with evidence (file path, line reference, or explanation of gap).
- Recommended Actions are tagged `[code]` or `[pragmatic-spec-update]` depending on whether the fix belongs in the implementation or the spec; on a `Delivered` spec, a spec-side fix is `[pragmatic-spec-create]` (a change spec).

---

## Architecture Specs

All architecture specs live in `docs/arch/<name>.arch.md`.

---

### pragmatic-arch-spec-create

**Purpose:** Formally document the architecture of a system, module, layer, or integration.

**Scope types:**
- `system` — full application or bounded context
- `module` — a single feature module or domain
- `layer` — a horizontal layer (data access, presentation, etc.)
- `integration` — an external integration or adapter

Default scope when not specified: `module`.

**Output:** `docs/arch/<name>.arch.md`

**Pre-conditions:** No arch spec exists for this name yet. `docs/constitution.md` checked first.

**Covers:**
- Component boundaries and responsibilities
- Architecture patterns (layered, hexagonal, CQRS, event-driven, etc.)
- Data flows and key sequence diagrams
- Trust boundaries & attack surface (section 4.3) — conditional on the architecture having more than one trust level
- Non-functional requirements (latency, throughput, availability targets), including a Security row
- Architecture Decision Records (ADRs): options considered, rationale, consequences (with the STRIDE category a decision opens or closes)

**Guard:** If an arch spec already exists at the target path, STOP. Offer `pragmatic-arch-spec-update` or `pragmatic-arch-spec-validate` instead.

---

### pragmatic-arch-spec-validate

**Purpose:** Structured quality review of an existing arch spec — completeness, decision coverage, and ADR quality.

**Output:** PASS / FAIL report with specific failure items.

**Pre-conditions:** Arch spec exists at `docs/arch/<name>.arch.md`.

**Checks:**
- All components defined have documented responsibilities
- At least one ADR present per major technology or pattern decision
- Non-functional requirements are measurable (not "fast" — "< 200ms p99")
- Data flows cover the primary paths
- No open `[TODO: ...]` in ADRs or component definitions

---

### pragmatic-arch-spec-update

**Purpose:** Apply changes to an existing arch spec — new ADRs, corrected decisions, updated component boundaries.

**Output:** Updated arch spec with new/amended ADR, incremented version, changelog entry. Superseded ADRs marked deprecated.

**Pre-conditions:** Arch spec exists.

**Behavior:**
- Adds new ADR entries without removing superseded ones (marks them as deprecated with reference to superseding ADR).
- Bumps version (patch for corrections, minor for new components or ADRs).
- Appends changelog entry.

---

### pragmatic-arch-spec-check

**Purpose:** Verify that the codebase conforms to the documented architecture decisions.

**Output:** Conformance report grouped by severity, with an Overall Status of CONFORMANT / PARTIAL / NON-CONFORMANT.

**Pre-conditions:** Arch spec exists + codebase to check.

**Checks:**
- Component boundaries respected (no cross-boundary direct calls that bypass defined interfaces)
- Dependency direction matches documented flow
- Naming conventions from the spec appear in the code
- Banned patterns (documented in ADRs as rejected) are not present
- Layer isolation rules enforced
- Trust Boundary Conformance (check H, conditional on section 4.3): boundary controls applied before the trusted core, no unguarded path to it, no hardcoded secrets, no undocumented network entry points

**Behavior on VIOLATION:** Reports the specific file/location, the rule violated, and the ADR that defines the rule.

---

## Domain Language

### pragmatic-domain-language

**Purpose:** Keep the project's domain language — `docs/glossary/context-map.md` and one `docs/glossary/<context>.md` per context — and be the single source of the procedures every other skill applies to it.

**Output:** `docs/glossary/context-map.md` and `docs/glossary/<context-slug>.md` only. Never edits a spec or arch spec — it lists the ones still using an old name, with the update skill each needs.

**Behavior:**
- **Direct use:** add, rename, or redefine a term; add a context; change Owns, Relationships, or Translations — with a boundary scenario per term and explicit confirmation before writing.
- **Loaded by other skills:** they apply one named section — §1 Locate the Context, §2 Interview Checks, §3 Write the Glossary, §4 Validation Checks (WARN at most), §5 Names in Code — and continue with their own steps and gates.
- **Bootstrap from Code** (a request to create the glossary from the code, or `--sync` when no glossary exists): proposes contexts from the source layout, scans them, drafts contexts and terms (definitions marked inferred, relationships only if the code shows them), and after confirmation creates `context-map.md` and one file per context together, with `Code` and `Synced` filled in. Never edits code or specs.
- **Sync from Code** (`--sync`, optionally `--context <name>`; the bare word `sync` and plain-language requests also work): reconciles the glossary with the code. Runs `scripts/glossary-drift.sh` (read-only; STALE `_In code_` identifiers and AVOIDED words used as identifiers), scans only files changed since each context's own `Synced` commit for new terms, groups the findings, and writes only what you confirm — either direction per item (update the glossary, or record a pending rename). Never edits code or specs. Ownership and relationships are not checked yet.
- Model-invoked (no `disable-model-invocation`), so other skills can load it through the Skill tool.

**Templates:** `references/glossary-template.md`, `references/context-map-template.md` (the map has optional `Code` and per-context `Synced` columns used by the sync).

---

## Reverse Engineering

### pragmatic-reverse-engineer

**Purpose:** Generate a feature spec or architecture spec by scanning
existing, undocumented code, then handing off to `pragmatic-spec-create` /
`pragmatic-arch-spec-create` to write it.

**Output:** Does not create documents in `docs/specs/` or `docs/arch/`
itself — see those two skills for authorship. Its only edit to an existing
document there is the Provenance append (Step 4). Owns only
`docs/reverse-engineering/<session-slug>-<date>.report.md`.

**Pre-conditions:** None of its own — the downstream create skill's
pre-conditions (constitution check, existing-file guard) run unmodified
when invoked.

**Behavior:**
- Always asks Architecture / Feature / Both before scanning anything.
- Tags every finding CONFIRMED (observable in code) or INFERRED (a guess
  about intent) — CONFIRMED items are stated to the downstream skill
  outright, INFERRED items are surfaced for the user to confirm or correct.
- Runs a security pass and tags **SECURITY-GAP** findings (missing ownership
  check, hardcoded secret, unauthenticated entry point, unparameterized
  input, sensitive data in logs) — never fixed here, surfaced for the user
  to confirm as intentional or record as a `[TODO]`.
- Processes multiple discovery targets one at a time, never batched, so
  each downstream interview stays scoped to one target.
- Appends a `## Provenance` section to each document the downstream skill
  writes, and a session report tying all of them together.

**Guard:** Never creates or owns documents in `docs/specs/` or `docs/arch/`
— those remain owned exclusively by `pragmatic-spec-create` /
`pragmatic-arch-spec-create`. Its only edit to those files is the
Provenance append (Step 4).
