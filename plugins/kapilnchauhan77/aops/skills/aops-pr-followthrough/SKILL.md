---
name: aops-pr-followthrough
description: Use when preparing, checking readiness of, or watching a pull request after an aops change.
---

# Follow a pull request through

**A green check is evidence for the commit it ran on, not a release.**
This is a caller-side workflow. Do not start a separate reviewer when aops
already has an independent review for the same scoped inputs.

1. **Prepare.** Find any existing PR for the branch. Compare its intended
   base, exact head and scoped diff with the original request. Prepare a short
   problem, change and verification summary. Label untested behavior; omit
   private notes, credentials and customer data. Open or update the PR only
   within the user's authorization; follow repository conventions.
2. **Check the right state.** Bind CI and review evidence to the current head.
   Check required verdicts, open change requests, base freshness and
   mergeability separately. Read the first actionable failing step instead of
   rerunning a whole pipeline or treating old bot comments as current. A
   review for an earlier head or changed inputs is stale until reverified.
3. **Watch only when asked.** Reuse one approved event or scheduled watcher
   for the repo and PR. If unavailable, do one read-only check and report the
   limit rather than starting a shell polling loop. Report material changes
   once: new actionable failure, required checks green, or verified terminal
   state. Stop at the agreed result, deadline, or cancellation. Do not
   keep an agent active while CI runs.
4. **Stop at the boundary.** Report the PR link and head, checks and review,
   blockers, and whether it is draft, ready for human review, merged, or
   deployed. Never infer deployment from a merge or build. A watch does not
   authorize posting comments, changing queue or auto-merge settings,
   force-pushing, merging, or deploying. Unchanged checks do not justify
   another model call or another status update.

Adapted from [Theo Browne’s tstack](https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills)
(`babysit-pr`, `file-pr`, and the readiness boundary of `full-stop`);
see `LICENSE.tstack`. No upstream watcher code is included.
