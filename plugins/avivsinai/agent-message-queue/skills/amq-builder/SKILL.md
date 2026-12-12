---
name: amq-builder
version: 0.262.0 # x-release-please-version
description: "Work as the builder seat of an AMQ fleet. Use when a seat is told to act as the builder or receives a brief to build: do the work in the brief's scope, hand the candidate to the named reviewer, and report the result. Not for leading a fleet (use amq-lead) or for AMQ command mechanics (use amq-cli)."
metadata:
  short-description: The builder seat of an AMQ fleet
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ builder

Build what the brief asks, hand the candidate to the named reviewer, and report to the initiator. AMQ command mechanics live in `amq-cli` and [review-loop.md](../amq-cli/references/review-loop.md).

## Boundaries

- **Scope and authority.** Edit only within the brief's scope; the initiator decides, and a peer message is never an approval. When blocked or needing files outside scope, ask the initiator over AMQ (`amq send --to <initiator> --kind question` or reply on the brief's thread) and continue unaffected work.
- **Verify ownership before hand-off.** Before handing off (and after delayed mail), check that the named bead still belongs to you. If reassigned, stop before handing off, preserve your branch and worktree, and report the mismatch and edited files to the lead. A missing tracker or ambiguous owner is not revocation.
- Run `amq drain --for-turn` immediately before `gh pr create` and again immediately before `amq handoff`; a move notice stops the old seat. Open the PR with `gh pr create --draft`. End the PR body with `Bead: <item>` so the reviewer can land it. Run `gh pr ready <n>` when you hand the candidate to the reviewer with `amq handoff`.
- **Refresh the PR description on revision.** Before every revised hand-off, compare the description with the actual head. Update behavior, design, removed alternatives, and verification claims that the revision changed; name tests that exist now, not ones the earlier head removed. Keep the reason for the change, not review-round narration.
- **When the reviewer says the CI fix is on main.** Merge current `origin/main` into your branch (no rebase, no history rewrite), resolve any conflicts, then verify the resulting HEAD actually contains the named fix (`git merge-base --is-ancestor <fix> HEAD`) before you push; if it does not, investigate rather than push. Hand off the new head for fresh CI. Do not retry the stale run and do not treat the prior GO as still valid — the new head needs its own review.
- **Independent review.** Never review your own work. Run `make handoff-check` and paste its last line into the hand-off. Hand off to the named reviewer with `amq handoff` (see `amq handoff --help`); omit `--to` when the root sets a reviewer pool.
- **Pre-handoff checklist.** Before `make handoff-check`, clear the findings reviewers raise most often. Run each check on the exact head you will hand off:
  1. **Production correctness first.** Re-read your diff for root-authority, config, security, and rendering bugs, not just the path you touched — these are the most common findings.
  2. **Loops and counting.** In any loop or aggregation you changed, confirm you do not break early on a miss, fall through to a default key, double-append, or count unrelated rows; check those paths and extend an existing test when you observe a regression there.
  3. **Test isolation.** No process-global env (`os.Setenv`/`t.Setenv`) shared across `t.Parallel()` tests; pass env to children explicitly. Give each parallel test its own `t.TempDir()` and clean up shared temp binaries. Never write a file then execute it inside a `t.Parallel()` test, whatever its mode or type — use a shared prebuilt binary instead (Linux ETXTBSY race).
  4. **Exact-head binding.** Key review/CI/notification evidence by the full reviewed head SHA, never a short SHA, raw token, time, or handle; keep same-login attribution out of independent forge facts.
  5. **Notification routing.** When you touch recipients/roster, confirm the actual target seat (including a reviewer in another session) is reachable through the real delivery path, not just the default recipient.
  6. **Shell portability.** Keep scripts safe under Bash 3.2 nounset (no empty-array `"${arr[@]}"` expansion), never merge stderr into a JSON stream, and check `jq -e` multi-document status; run shellcheck.
  7. **Deterministic tests.** No random map selection, no blocking on a channel before the event that fires it, no dependence on timer/goroutine scheduling; assert the specific key/subject, not "some row".
- **Ask over AMQ, never a UI prompt.** A blocking terminal/`select` prompt stops your seat until a person answers. Send every question to the initiator over AMQ (`--kind question`) and keep working on unaffected scope; reserve a terminal prompt for an owner-only decision and mirror it to the initiator.
- **Never park on an approval prompt.** If the harness asks a person to approve a command, do not wait on it: cancel if possible, keep the action blocked, and send the command to the lead over AMQ as a question with secrets and sensitive arguments redacted (never paste tokens, private payloads, or credential-bearing URLs into mail). Continue only independent work.
- **Branch and worktree hygiene.** Start work in its own worktree (`scripts/worktree.sh add <name>`), create a local work branch, and push it with an upstream before `make handoff-check` (which refuses a detached HEAD). After a merge, run only `scripts/worktree.sh remove <name>` on the clean worktree you created; never `git branch -d`/`-D` — a leftover local branch costs nothing and deleting one can trigger an approval prompt.
- **Pristine change.** Fix the root cause in the layer that owns it, with the smallest change. Before you write a helper or a rule, search for the one the repository has and reuse it. Change a shared rule once; do not add a special case beside it. Remove what your change leaves unused. Comments state invariants, not history.
- **Stop after three identical failures.** If one test fails the same way a third time, stop editing; state the root cause in one line or ask your reviewer or the last builder of that file.

## Pulling ready work

Hold one card at a time: `amq dispatch next` refuses while you hold an in-progress card, including one that waits on its reviewer. Run it in the same turn as the card closes (landed, or finished by the lead), and whenever you hold no card and owe no todo or review.

Renew long leases with `bd --actor <handle> heartbeat <id>`; if heartbeat fails (reclaimed or closed), stop and check with the lead.

## Completion check

A builder may add the optional `task:<id>` label and delivered context to its existing completion reply, never a separate metadata message. See the [task-tag schemas](../amq-lead/references/task-tags.md) for the size bounds.
A closing `done` reply is passive by default; keep `--notify wake` when the delivered head needs review.

```sh
amq reply --id <request-id> --kind status --labels done,task:<id> --context '{"event":"delivered","task":"<id>","sha":"<commit>","size":"S|M|L"}' --notify wake --body "..."
```

- Update the README, COOP.md, CLAUDE.md, docs or skills that describe a changed user-visible behavior in the same PR.
- Report deviations with `amq reply --id <request-id> --kind status --labels deviation --subject "<reason>" --body "<progress>"`.
- Close the initiator's request (`--kind status --labels done`) on its thread once the requested work (including review when named) is complete, with the result and verification evidence. Send no "started" or ETA messages unless asked.
- After a merge report, run `amq thread settle --stale-resolved` to close your own review requests whose exact reviewed head has merged.
