---
name: pragmatic-howto
description: This skill should be used when the user asks "what pragmatic skills are available", "how do I use this plugin", "what can pragmatic do", "show me the skill map", "which skill should I use", "how do I document a feature", "how do I create a spec or architecture doc", "what is the pragmatic workflow", or when starting a session with the pragmatic-devx plugin installed and there is no clear skill to invoke yet — establishes the document hierarchy and maps each skill to its purpose and trigger.
---

# Pragmatic DevX — How-To Guide

Pragmatic DevX supports AI-SDLC workflows for planning, documentation, implementation, review, and diagnosis. A single project constitution governs the feature and architecture spec lifecycles.

## Document Hierarchy

```
docs/constitution.md              ← Project Constitution (global rules, governs everything)
      │
      ├── docs/initiatives/       ← Initiatives (optional — a problem too big for one spec)
      │     └── <initiative-slug>.md
      │           fans out into ↓
      │
      ├── docs/arch/              ← Architecture Specs (system / module / layer / integration)
      │     └── <name>.arch.md
      │
      └── docs/specs/             ← Feature Specs (feature / story / module)
            └── <feature-slug>.md
```

Every spec reads the constitution. Every arch spec reads the constitution. The constitution has no parent — it is the root of all decisions.

## Feature Spec Lifecycle

```
pragmatic-spec-create  →  pragmatic-spec-validate  →  pragmatic-spec-update
                                                              ↓
                                               pragmatic-spec-build  →  pragmatic-spec-check
```

| Skill | When to invoke |
|---|---|
| `pragmatic-spec-create` | No spec exists yet — formalize from scratch |
| `pragmatic-spec-validate` | Spec exists — quality review before building |
| `pragmatic-spec-update` | Spec needs changes, corrections, or new decisions (not a `Delivered` spec: use a change spec) |
| `pragmatic-spec-build` | Spec is validated/approved — implement it. With no spec, a small change that adds no new contract (such as a bug fix) takes its Light Path: a short spec the user confirms, then the same build and check |
| `pragmatic-spec-check` | Implementation exists — verify it matches the spec |
| `pragmatic-score` | A build is done — grade it against a rubric from the recorded evidence and log the grade |

**Delivered specs are records.** When the check run by `pragmatic-spec-build` returns PASS, the spec becomes `Status: Delivered` and is never edited again. A later change to that feature is a new **change spec** created with `pragmatic-spec-create`, carrying `- **Changes**: <slug>`. To learn a feature's current behavior, read the code together with the chain of change specs. The rules are in `skills/pragmatic-spec-create/references/delivered-specs.md`.

## Architecture Spec Lifecycle

```
pragmatic-arch-spec-create  →  pragmatic-arch-spec-validate  →  pragmatic-arch-spec-update
                                                                         ↓
                                                          pragmatic-arch-spec-check (ongoing)
```

| Skill | When to invoke |
|---|---|
| `pragmatic-arch-spec-create` | No arch spec exists for this system/module yet |
| `pragmatic-arch-spec-validate` | Arch spec exists — quality/completeness review |
| `pragmatic-arch-spec-update` | Arch spec needs new ADRs, corrections, or boundary changes |
| `pragmatic-arch-spec-check` | Verify codebase matches documented architecture decisions |

## Initiatives — Multi-Feature Efforts

When a problem is too large for a single feature spec — several related but independently shippable capabilities — `pragmatic-initiative-create` charts the path first: it decomposes the problem into a dependency-ordered list of features, decides whether architecture work is needed before any of them, and records an autonomy setting for delivery. It creates no feature spec, arch spec, or code itself.

`pragmatic-initiative-deliver` then walks that breakdown end-to-end, dispatching `pragmatic-arch-spec-create` (if named) and, per feature in dependency order, `pragmatic-spec-create` (Lean mode) → `pragmatic-spec-validate` → `pragmatic-spec-build` → `pragmatic-spec-check` — using `pragmatic-initiative-status` (internal use only) to decide readiness at each step and updating the initiative document as the running record. Independent features can be delivered in parallel by running `pragmatic-initiative-deliver` in several sessions: each claims a feature whose dependencies are all checked, via the table's `Claimed by` column.

```
pragmatic-initiative-create  →  pragmatic-initiative-deliver
                                        │
                       (dispatches, per feature, the existing
                        feature-spec and arch-spec lifecycles above)
```

| Skill | When to invoke |
|---|---|
| `pragmatic-idea-assess` | A raw idea whose problem or value is not yet established — judge it (go / needs-clarification / kill) before any spec; add `--product` for a market lens |
| `pragmatic-initiative-create` | A problem is too large for one spec — chart the feature breakdown before creating anything |
| `pragmatic-initiative-deliver` | An initiative already exists — build it out end-to-end |

Every gate that already exists in `pragmatic-spec-build` and the other lifecycle skills still applies during delivery — the initiative's autonomy setting only changes who is allowed to treat those gates as satisfied, never removes them.

## Triage — Routing a Work Request

When the user hands over a piece of work without knowing which lifecycle it belongs to, `pragmatic-triage` picks the path. It reads the project's `docs/ai-sdlc-factory.yaml` — declared **routes** (natural-language conditions mapped to a sequence of skills) and **gates** (where work stops for a human, each traced to its `source`) — or the default routes when that file is absent. It locates the current step from document state and hands off to the next skill after confirmation. Gates built into the lifecycle skills apply whether or not `docs/ai-sdlc-factory.yaml` lists them.

| Skill | When to invoke |
|---|---|
| `pragmatic-triage` | A work request with no obvious entry point, or "what's the next step for X" |
| `pragmatic-factory-create` | Set up or change `docs/ai-sdlc-factory.yaml` — routes, and gates derived from constitution guardrails |

## Reverse Engineering Entry Point

When code already exists with no spec or arch spec at all,
`pragmatic-reverse-engineer` is the entry point instead of starting a
lifecycle interview from scratch. It scans the code, tags findings by
confidence (confirmed vs. inferred), and hands off into
`pragmatic-spec-create` or `pragmatic-arch-spec-create` — those two skills
still produce and own the document; this is only a different way to arrive
at their first step.

| Skill | When to invoke |
|---|---|
| `pragmatic-reverse-engineer` | Code exists, no spec/arch spec exists yet, and the document should be produced by reading the code rather than describing what to build |

## Governance

```
pragmatic-project-constitution  →  pragmatic-project-constitution-update
```

| Skill | When to invoke |
|---|---|
| `pragmatic-project-constitution` | No `docs/constitution.md` exists — create global project rules |
| `pragmatic-project-constitution-update` | Constitution exists — add rules, update decisions, deprecate constraints |

The constitution is not a spec — it has no acceptance criteria and is not validated against the codebase.

## Security Across the Lifecycle

Within the Pragmatic DevX documentation lifecycle, security runs through the existing skills.

| Stage | Where security shows up |
|---|---|
| `pragmatic-project-constitution` | **Security Baseline** section (document section 3): authentication model, authorization model, secrets management, data classification, baseline reference. Every spec inherits it. |
| `pragmatic-spec-create` | Step 2 asks a **Security & Abuse** question (who must not do this; the worst a malicious authenticated user could try). Section 8 has a required **Security** item (untrusted input, authN, authZ, sensitive data, abuse case). Section 7 gets a **security acceptance criterion** — a negative assertion — when any of those apply. |
| `pragmatic-spec-validate` | Real FAIL/WARN/PASS on the section 8 Security item; a "Security criteria testable" check. |
| `pragmatic-arch-spec-create` | **Section 4.3 — Trust Boundaries & Attack Surface**, conditional: filled when the architecture spans more than one trust level, one sentence otherwise. |
| `pragmatic-arch-spec-validate` | "Trust boundaries addressed" and "No unguarded path to the trusted core". |
| `pragmatic-spec-build` | The section 8 Security item and the constitution Security Baseline are build constraints on every code path; security criteria are implemented test-first. |
| `pragmatic-spec-check` / `pragmatic-arch-spec-check` | Verify security controls exist in the code — ownership checks, input validation, no hardcoded secrets, guarded trust boundaries. |
| `pragmatic-reverse-engineer` | Flags **SECURITY-GAP** findings in legacy code (missing ownership check, hardcoded secret) for the user to confirm as intentional or record as a `[TODO]`. |

## Pull Request Review and Debugging

The standard Pragmatic DevX installation includes both workflows. Start from an existing PR or an observed symptom. Use project specs and ADRs as evidence when available.

| User goal | Skill | Input and result |
|---|---|---|
| Review or re-review a GitHub pull request | `pragmatic-pr-review` | A PR URL or number. Returns a review linked to the revision, including engineering findings, CI checks, and security scan evidence when available. |
| Investigate a bug, failing test, or regression | `pragmatic-debug` | A plain-language symptom, issue, log, or failing command. Returns reproduction evidence, cause or open hypotheses, and how to verify a correction. |

For a request explicitly about whether code satisfies a feature spec or architecture spec, use `pragmatic-spec-check` or `pragmatic-arch-spec-check`. If a diagnosis reveals an undefined behavior or architectural decision, route the documentation change to `pragmatic-spec-update` or `pragmatic-arch-spec-update` (a change spec via `pragmatic-spec-create` when the feature spec is `Delivered`). PR review and debug also work in projects with no Pragmatic DevX documents.

## Rule: Check Constitution Before Any Spec Work

Before creating or updating any spec or arch spec, check whether `docs/constitution.md` exists.

- **If it exists:** load it in full before proceeding — it defines the tech stack decisions, the Security Baseline, cross-module constraints, and AI behavior guardrails that apply to every document in this project.
- **If it does not exist:** offer to create it with `pragmatic-project-constitution` before continuing, or proceed with a disclaimer that global constraints will not be enforced.

## Quick-Decision Table

| User says… | Invoke |
|---|---|
| "triage this request" / "does this need a spec or just a fix?" / "what's the next step for X?" | `pragmatic-triage` |
| "set up our AI-SDLC factory" / "add a gate before build" / "turn guardrails into gates" | `pragmatic-factory-create` |
| "is this idea worth building?" / "go or no-go on X" | `pragmatic-idea-assess` |
| "create a spec for X" | `pragmatic-spec-create` |
| "is this spec ready?" / "validate the spec" | `pragmatic-spec-validate` |
| "update the spec" / "add a requirement" | `pragmatic-spec-update` |
| "implement from spec" / "build from spec" | `pragmatic-spec-build` |
| "fix this small bug with a light build" / "quick fix, no full spec" | `pragmatic-spec-build` (Light Path) |
| "does the code match the spec?" | `pragmatic-spec-check` |
| "score this build" / "did this build meet our bar?" | `pragmatic-score` |
| "document the architecture" / "create arch spec" | `pragmatic-arch-spec-create` |
| "is the arch spec complete?" | `pragmatic-arch-spec-validate` |
| "update the arch spec" / "add an ADR" | `pragmatic-arch-spec-update` |
| "does the code follow the architecture?" | `pragmatic-arch-spec-check` |
| "create a project constitution" / "set global rules" | `pragmatic-project-constitution` |
| "update the constitution" / "add a global rule" | `pragmatic-project-constitution-update` |
| "reverse engineer a spec from this code" / "generate a spec from existing code" / "document what this legacy code does" | `pragmatic-reverse-engineer` |
| "this is too big for one spec, break it down" / "plan this initiative" | `pragmatic-initiative-create` |
| "deliver this initiative" / "build out all the features in X" | `pragmatic-initiative-deliver` |
| "rename a term in the glossary" / "add a term" / "update the context map" / "who owns X" / "sync the glossary with the code" | `pragmatic-domain-language` |
| "review this GitHub PR" / "is PR #42 ready to merge?" | `pragmatic-pr-review` |
| "reports sometimes come back empty, investigate" / "diagnose this failing test" | `pragmatic-debug` |

## Skill Invocation Rule

Invoke the relevant skill BEFORE responding or writing any document. Even when the user's need seems small — "just update one field in the spec" — the skill enforces changelog tracking, status transitions, and spec integrity.

**Never read skill files directly with the Read tool.** Use the Skill tool to invoke them. Skill content evolves; the Skill tool always loads the current version.

## Additional Resources

- **`references/skill-map.md`** — Full per-skill reference: purpose, output files, pre-conditions, and guards for every skill in this plugin.
