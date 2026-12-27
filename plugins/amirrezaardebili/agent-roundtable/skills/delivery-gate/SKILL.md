---
name: delivery-gate
description: Review QA, reliability, release and project coordination before completion.
---

# delivery-gate

Define owners, dependencies, test cases, rollback and acceptance criteria. Review exact diff, run approved test suite, record pass/fail/untested and reproducible steps. Avoid drive-by edits. Require explicit deployment permission and independently verify release from trusted evidence; no production writes or scope expansion.

For the trusted public kit checkout only, the release evidence harness `python3 checks/release_evidence.py` runs fixed local tests, docs and installer fixture and records source receipts. Use only with separate authorization for test execution. Check actual platform results; an unsigned checksum, missing run or advisory PASS does not prove release safety.
