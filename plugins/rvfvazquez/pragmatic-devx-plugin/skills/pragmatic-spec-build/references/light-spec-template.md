# Light Spec Template

Used by the `pragmatic-spec-build` Light Path for a small change that adds no new contract. It keeps the section numbers of the full template (`pragmatic-spec-create/references/template.md`) so `pragmatic-spec-check`, `pragmatic-score` and `pragmatic-triage` read it the same way. Sections a light change does not need are left out, not filled with placeholders.

---

## 1. Overview

- **Title**: Short imperative title of the change
- **Status**: Approved
- **Mode**: Light
- **Approved**: (today's date), in session, by the user who confirmed the acceptance criteria
- **Created**: (today's date)
- **Language**: (detected language)

## 2. Problem Statement

What is wrong or missing today, with the evidence: the observed behavior, the expected behavior, and where it was seen (a failing command, an issue, or a `pragmatic-debug` report).

## 3. Scope Boundary

The facts that made this change eligible for the Light Path, each with its evidence:

- **Touches:** the module and files expected to change.
- **Public interface:** unchanged — (the signature, endpoint or event checked, and where).
- **Data:** no schema, migration or stored-format change — (what was checked).
- **Integrations and dependencies:** none added or changed.
- **Declared gates:** none in `docs/ai-sdlc-factory.yaml` apply — (or "no factory file").

## 7. Acceptance Criteria

One to three criteria, in the same **Given/When/Then … SHALL** form as the full template. For a bug, the first criterion is the regression: it fails before the fix and passes after.

- [ ] **AC-1** **Given** [context], **When** [action], **Then** the system **SHALL** [observable result]
- [ ] **AC-2** **Given** [context], **When** [action], **Then** the system **SHALL** [observable result]

## Build Log

Filled by `pragmatic-spec-build` Step 6, exactly as for a full spec.
