---
name: delivery-gate
description: Review QA, reliability, release and project coordination before completion.
---

# delivery-gate

Define owners, dependencies, test cases, rollback and acceptance criteria. Review exact diff, run approved test suite, record pass/fail/untested and reproducible steps. Avoid drive-by edits. Require explicit deployment permission and independently verify release from trusted evidence; no production writes or scope expansion.

For the trusted public kit checkout only, the release evidence harness `python3 checks/release_evidence.py` runs fixed local tests, docs and installer fixture and records source receipts. Use only with separate authorization for test execution. Check actual platform results; an unsigned checksum, missing run or advisory PASS does not prove release safety.

## Required post-implementation review for authorized Roundtable changes

The council's plan is advisory until the owner approves implementation. Before coding, freeze the approved decision/acceptance ledger with unique stable requirement IDs and its SHA-256 plus the scope baseline digest. After coding, freeze the exact final artifact/diff SHA-256 (including relevant untracked files); keep the snapshot private. Map every requirement to concrete changed behavior/diff evidence. A narrow passing test or implementer's summary is not completion.

- Assign an actual independent Code Reviewer to compare the agreed decision, final code, scope, contracts, callers and maintainability; record open findings and exact reviewed artifact.
- Assign a different independent QA/Regression Tester to challenge acceptance criteria, negative cases, affected integration and regression coverage. Record actual isolated commands, exit status and receipt digests; a proposed or blocked test does not pass.
- For UI changes, assign an actual independent Visual Reviewer (Viewer) in addition to Code Review and QA; inspect real authorized rendering, responsive states, accessibility, localization and error/loading/empty states as applicable. Record visual test evidence; a screenshot alone is not proof of behavior.
- Keep reviewers and implementers distinct, permit no fictitious identities, and keep all disputed findings visible. Fixes require the same authorized scope; any changed artifact invalidates earlier receipts. Re-run affected checks on the final artifact. Missing independent roles, scope drift, incomplete requirement coverage, failed/unrun tests or open objections are HOLD. Do not expand permissions, call paid/external models, or publish/deploy.
- Optional offline structural check: python3 .agent-roundtable/checks/implementation_evidence.py < private-receipt.json (or checks/implementation_evidence.py in the kit). See docs/implementation-review.md in the public kit. PASS means supplied receipt structure only, not independent identity, execution, correctness, release or deployment authorization. UNKNOWN is not clearance. Never send real receipts to third parties.
