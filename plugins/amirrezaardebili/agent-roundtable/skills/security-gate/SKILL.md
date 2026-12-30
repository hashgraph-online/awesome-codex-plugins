---
name: security-gate
description: Review defensive project risks, dependency advisories, secrets, and secure delivery.
---

# security-gate

Review scope, trust boundaries, least privilege, authentication, authorization, input validation, secret handling, dependency lockfiles, IaC and CI. Consult official advisories by exact installed version; record dates and affected/fixed ranges. If approved, run local scanners only on authorized paths with redacted output. No external uploads, exploitation, production access or automatic updates. Missing/failed or stale scanner data is INCOMPLETE, not PASS. Do not expose secret values. Report impact, evidence, mitigation, residual risk and safe validation plan.

For a separately supplied sanitized review, the offline evidence checker `python3 .agent-roundtable/checks/security_evidence.py < review.json` (or `checks/security_evidence.py` in the kit) checks completeness, scope and freshness only. Never run scanners or send evidence merely because a checker is available. Missing/stale evidence remains UNKNOWN; PASS is not independent security verification or permission.
