# Security Policy

## Supported Versions

Bifrost is in active development against `main`. Only `main` is supported
at this time — there are no LTS branches. If you're running a fork or a
historical commit, please rebase onto current `main` before reporting.

| Version | Supported          |
| ------- | ------------------ |
| `main`  | :white_check_mark: |
| Older   | :x:                |

## Reporting a Vulnerability

**Do not open a public issue for security reports.**

Two ways to report privately:

### 1. GitHub private vulnerability reporting (preferred)

Submit a draft advisory through [GitHub's private vulnerability reporting](https://github.com/gobifrost/bifrost/security/advisories/new).
This keeps the report confidential and lets us discuss + patch + coordinate
disclosure inside GitHub's tooling.

### 2. Email

If you can't use GitHub's flow, email **jackmmusick@gmail.com** with:

- A description of the issue and its impact
- Reproduction steps
- The affected commit / branch
- Your contact info for follow-up

### Response SLA

- **Acknowledgment:** within 48 hours of report
- **Triage + severity assessment:** within 7 days
- **Patch + advisory disclosure:** depends on severity; we'll communicate
  expected timelines after triage

We don't currently run a paid bug bounty. If your report leads to a fix,
we'll credit you in the advisory and the release notes (unless you'd
rather stay anonymous).

## Delivering a verified patch

Develop and review the fix privately. GitHub's [temporary advisory forks](https://docs.github.com/en/code-security/tutorials/fix-reported-vulnerabilities/collaborate-in-a-fork) skip normal checks and branch protections when merged from the advisory. Keep the protections on `main` intact and use the usual merge queue for delivery.

1. Verify the issue against a supported configuration. Test a compatible repair against current `main`, including regression coverage and representative performance checks where relevant. Have an independent reviewer check the exact patch and disclosure risk. Record the reviewed revision and evidence privately.
2. Treat the first public push as disclosure of the code. Apply the timing decision below to each stage. Verify mixed versions, rollback and residual exposure. A later deployment prerequisite blocks only the steps that depend on it. Never present partial mitigation as complete remediation.
3. Once cleared for public delivery, a designated maintainer agent may open and queue the reviewed fix without another approval request. Start from clean `main`. Transfer only the reviewed changes and safe tests. Check the complete diff, commit history, branch name, PR text and CI output for private material. Keep advisory identifiers, reporter information, sensitive examples and reproduction details private.
4. Revalidate changes to the reviewed head. Require the normal checks, reviews and merge queue. Verify the merged result and record the commit and build evidence privately. Coordinate release and advisory publication separately. Confirm the shipped version before describing it as fixed.

### When to disclose

The assigned maintainer and independent reviewer decide timing at every severity. Record their reasoning privately. Severity sets urgency. A draft advisory or missing calendar date alone does not require approval.

The project accepts the normal interval between the first public push and
availability of signed releases through the protected queue. A recognizable
fix, ordinary build time, lack of prebuilt private images and unverified
operator uptake do not constitute material additional risk, alone or together.
Reviewers must apply this rule when reconsidering earlier timing holds.
Prepare the release and operator guidance privately before pushing. Do not
require proof that operators have applied a workaround.

- **Proceed immediately** when commitments allow it, the reviewed diff adds no material risk before users can upgrade, and the protected queue and [image publication path](docs/runbooks/ci-deployment-cadence.md) are operational. Verify any required operator steps. Routine rollout by individual operators need not finish before queueing.
- **Coordinate delivery** when there is concrete exceptional exposure or a binding obligation. Record the specific harm and clearance condition privately. Examples include leaked credentials, directly reusable attack instructions, a broken publication path or an embargo. Minimize revealing changes, prepare mitigations and arrange the earliest safe release window with the required parties. Honor embargoes and explicit holds. Until cleared, reconcile privately with current main, retest and renew review. Escalate only an unresolved conflict, missing authority or material risk without a safe path.
- **After merge**, verify the exact available artifacts and applicable operator instructions. Prepare an advisory with affected and fixed versions, impact, mitigations and agreed credit. Default to coordinated publication as soon as users can obtain the verified fix and commitments permit it. Follow the designated publisher's release process. Merging code alone does not publish the advisory or establish deployment.

### Coordinating security patches

Start delivery immediately. Before tagging, one release owner may combine
compatible fixes on the same supported line if another independently reviewed
fix is already in final testing. Continue checks and protected merges in
parallel. Keep a verified fallback for the first fix.

Allow at most two hours from the first fix being ready for release. Record
one UTC cutoff privately and arrange a one-time wake if waiting. Never reset
it on retries, rebases or handoffs. Ship as soon as both fixes are ready.
If there is evidence of active exploitation, a substantive blocker or the
cutoff is reached, immediately proceed with the ready scope. Deliver any
remaining fix in the next patch. Preserve required checks and never move a tag.

## Security Hardening Baseline

Use **OWASP ASVS 5.0.0, applicable Level 1 and Level 2 requirements**, as Bifrost's application-security hardening review baseline. This is a verification target, not a statement that Bifrost has been assessed or certified compliant. Record applicability decisions and intentional exceptions in the security policy; a contributor's claim does not establish applicability.

A hardening report must cite the versioned requirement, explain its applicability to a supported Bifrost deployment, show the current control gap, account for existing safeguards, and explain the practical risk. Include a focused test or reproducible check where feasible. Recommend a proportionate correction that preserves supported behavior. Missing a preferred library, pattern, or extra check is not by itself a finding. Raw scanner output and unverified checklists are insufficient.

Bifrost intentionally executes authorized workflow code. A finding must identify a protection Bifrost is intended to provide, rather than treating the authorized ability to execute code or perform privileged actions as a vulnerability. Deployment assumptions and attacker permissions must be explicit.

Credible vulnerabilities are eligible even when they do not map neatly to ASVS. Supply-chain alerts continue through the existing Dependabot, CodeQL, secret-scanning, and dependency-review processes. Refer environment hardening to the applicable deployment guidance; a CIS benchmark for another component does not automatically impose a new Bifrost product requirement.

Send suspected vulnerabilities and hardening findings that may reveal an exploitable weakness through [GitHub private vulnerability reporting](https://github.com/gobifrost/bifrost/security/advisories/new). Clearly non-sensitive hardening proposals may be public; when uncertain, start privately. The email fallback above remains available. Do not include live secrets, customer data, or exploit details in public issues.

Standard: https://asvs.owasp.org/ — requirements should use versioned identifiers such as v5.0.0-<requirement>.


## Supply-Chain Practices

The repo runs:

- **Dependabot alerts + security updates** for `pip`, `npm`, `docker`,
  `github-actions` (see `.github/dependabot.yml`)
- **CodeQL** SAST on push, PR, and weekly schedule
  (see `.github/workflows/codeql.yml`)
- **Secret scanning + push protection** at the repo level
- **OpenSSF Scorecard** weekly, results published to
  https://api.securityscorecards.dev/projects/github.com/gobifrost/bifrost

### Auto-Merge Policy for Dependency Updates

To keep patch SLAs short, Dependabot PRs auto-merge under these conditions:

| Update type | Auto-merge |
|---|---|
| Security advisory bumps | Yes if CI green |
| Patch (`x.y.Z`) | Yes if CI green |
| Minor (`x.Y.z`) | Yes if CI green |
| Major (`X.y.z`) | No — human review |
| Docker base image | No — independent review |
| GitHub Actions (pinned to SHA) | Yes if CI green |

A maintainer may delegate independent review and queueing of a routine,
digest-pinned Docker patch update within the same image family and distribution. Verify the
signed Dependabot commit, the complete diff and current head, the registry
digest for each supported architecture, compatibility with the consumer,
and the applicable CI checks. For a production image, require an independent
maintainer review of that revision and a successful clean production build
from trusted CI on the same commit. A designated maintainer agent independent
of the author may perform this review. Record the evidence before queueing.
A separate workflow must be verified by run ID and commit. A green PR alone
does not establish its result. Queue
the reviewed head so the merge group exercises the image. A bot-applied
`needs-review` label routes the PR out of unattended auto-merge and into this
review path. Explicit maintainer holds, GitHub-required approvals, major
updates, and changes outside the reviewed patch scope retain their review requirements.

Auto-merged PRs still go through the full CI suite (lint, typecheck,
unit, e2e). If a green-CI auto-merge later breaks something, the
behavior is by definition uncovered by tests — the response is to add
the test and fix forward, not to gate the auto-merge harder.

### Dependabot maintenance workflow

The maintenance workflow runs from protected `main` after PR CI completes and
also reconciles open Dependabot PRs on a schedule. It verifies the signed bot
commit and dependency-only diff through GitHub's API. Python locks compile in a
separate job with read-only repository access, using the dependency inputs from
the verified commit. A separate runner uses the existing repository Actions
secrets `DEPENDABOT_LOCKFILE_APP_ID` and `DEPENDABOT_LOCKFILE_APP_PRIVATE_KEY` to
mint scoped App tokens. The App updates the verified PR head, then queues the
prepared head after its checks pass. Leave GitHub's default
`pull_request_target` policy enabled. Run **Dependabot maintenance** on
`main` with **Verify the App installation and advisory access** selected to
check the credential without changing any pull requests.

### GitHub App advisory lookup permission

The `bifrost-lockfile-bot` GitHub App reads open Dependabot alerts before
auto-merging security advisory updates. An App owner must set its repository
**Dependabot alerts** permission to **Read-only** at
https://github.com/organizations/gobifrost/settings/apps/bifrost-lockfile-bot/permissions.
GitHub then requires a `gobifrost` organization owner to approve that additional
permission for the existing installation. The workflow treats an open alert on
the same Dependabot package and changed manifest as an advisory association; CI
and closure of the alert after merge remain the evidence that the bump is safe
and effective. Until approval is complete, the workflow fails before it makes
an eligibility decision.

## What's Out of Scope

- Issues in dependencies — report those upstream.
- Issues in self-hosted deployments where the operator misconfigured
  the deployment (open ports, weak passwords, etc.) — these are
  operator concerns, not Bifrost vulnerabilities.
- DoS via deliberate resource exhaustion of a single-tenant deploy.
