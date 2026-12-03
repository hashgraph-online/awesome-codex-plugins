### Phase 5: User Acceptance Testing *(End-User)*

1. Load `.claude/tracking/acceptance_criteria.md` and
   `.claude/tracking/limitations.md`. Reconcile: a criterion conflicts
   with a limitation when the literal SQL it requires — a specific
   operator, cast syntax, function signature, or data format — is
   explicitly listed as unsupported in `limitations.md`. Ambiguous
   cases (e.g., a limit of N=10 and a criterion that uses 11 rows)
   count as conflicts; resolve conservatively. Any conflicting criterion
   must be amended in writing before execution — rewrite the SQL to
   use the supported alternative, and append a one-line note stating
   what changed and which limitation it reflects. Do not silently
   adjust SQL during execution — the criteria file is the contract.
2. Execute each (possibly amended) criterion as a live SQL query.
3. Present results:

   | # | Criterion | SQL Executed | Expected | Actual | Status |

If any fail, return to Team Lead with exact SQL and expected vs. actual
output. Re-run only failed criteria after fixes. Re-escalate to CTO if
any `.cc` or `.h` file was modified. After 3 failed fix cycles, escalate
to the user.

**Gate:** All criteria pass.

**MANDATORY:** Do not present a summary or declare the extension complete.
Announce "Phase 5 complete — entering Phase 6" and immediately begin
Phase 6. The extension is not done until the Phase 6 gate passes.
