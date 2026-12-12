---
name: hyper-git
description: "Use this skill when asked to use `/git-maker` or `/git-worktree`, commit and push, propagate changes across branches, manage worktrees or handle GitHub issues and pull requests. Do not use it for local-only commits with no push, history rewriting, release tagging, CI authoring, or container or VM isolation."
license: "MIT"
compatibility: "Requires Bash 3.2+ (macOS or Linux), git with `git worktree`, and standard POSIX utilities (find, sort, mktemp). Issue and workflow modes need an authenticated GitHub CLI (`gh`)."
---

# Hyper Git

- **Purpose**: Execute Git and GitHub operations to a verified remote or worktree state across four modes (`commit`, `worktree`, `issue`, `workflow`) using fast bundled helpers and strict publication gates.
- **Do not use when**: Making local-only commits without pushing, rewriting history (`rebase`/`reset`/`amend`), tagging releases, authoring CI files, or setting up container/VM isolation.
- **Input**: A Git/GitHub request or `hyper-git` invocation (`commit`, `worktree`, `issue`, `workflow`, `&& <branch>`) inside a Git checkout.
- **Output**: Verified Git/GitHub state changes (pushed SHAs, propagated branches, worktree path + context move, issue/PR URLs) summarized in a Korean report.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Carry one Git or GitHub request to a verified repository state in the right mode.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Carry one Git or GitHub request to a verified repository state in the right mode. |
| Trigger | Commit and push, propagate changes across branches, manage worktrees or handle GitHub issues and pull requests. |
| Scope | Mode routing; commit grouping, push, and `&&` propagation; worktree lifecycle and context move; `gh issue` operations; branch sync, PRs, merges, and post-merge cleanup. History rewrites, releases, CI, repo settings, and VM/container isolation stay out. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | `git rev-parse`, `git status`, `git worktree list --porcelain`, branch/upstream refs, `gh repo view`, `gh issue view`, `gh pr view`, and remote push readback. |
| Tools | Bash, git, `<skill-dir>/scripts/*` helpers, and `gh` for `issue`/`workflow`. Optional subagents stay read-only; the main agent owns every index and remote mutation. |
| Loop | Deterministic single pass: select mode, inspect state, check gate, mutate, verify from Git/GitHub readback, report. Retry only when a scoped check produces new actionable evidence. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Requested state is verified from Git/GitHub output, or a safety gate stops execution and names the exact blocker and one unblocking action. |
</instruction_contract>

<activation_examples>
Accept: commit and push, propagate changes across branches, manage worktrees or handle GitHub issues and pull requests.
Reject: Making local-only commits without pushing, rewriting history (`rebase`/`reset`/`amend`), tagging releases, authoring CI files, or setting up container/VM isolation.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Deterministic single pass: select mode, inspect state, check gate, mutate, verify from Git/GitHub readback, report. Retry only when a scoped check produces new actionable evidence.
</loop_policy>

<language_and_translation_default>
Write commit messages in English Conventional Commits; write issue/PR bodies in the user's language unless repository convention differs; write user reports and questions in Korean; keep paths, refs, SHAs, and CLI output verbatim.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/commit-and-push-policy.md](rules/commit-and-push-policy.md)
- [rules/worktree-lifecycle.md](rules/worktree-lifecycle.md)
- [rules/issue-workflow.md](rules/issue-workflow.md)
- [rules/branch-workflow.md](rules/branch-workflow.md)
- [rules/validation.md](rules/validation.md)

By task

- [speed-and-automation.md](rules/speed-and-automation.md)
- [agent-parallelism.md](rules/agent-parallelism.md)
- [worktree-source-survey.md](references/worktree-source-survey.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 1. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Print the `[현재 단계: …]` banner in the execution rules at every transition.
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 1 | Request + disk | Identify checkout and mode → `checkout` | Mode, checkout root, and live preflight output recorded | Mutating without preflight risks wrong repo root, detached HEAD, or duplicate work |
| 2 | `checkout` | Check targets and authority → `arguments` | Every mode gate passes (or run halts with exact blocker + unblocking step) | Skipping gates leaks secrets, overwrites unrelated edits, or publishes unrequested PRs/issues |
| 3 | `arguments` | Run the selected operation → `operation` | All intended mutations complete with zero index/hook bypass | Partial pushes or blanket `git add .` ship broken or unrequested changes |
| 4 | `operation` | Read the result from Git or GitHub → `readback` | Command readback confirms remote SHAs, clean status, context move, or published URL | Assuming push/merge succeeded without readback hides rejected refs or unpropagated commits |
| 5 | `readback` | Report verified identifiers → `report` | Concise Korean report delivered with verbatim SHAs, paths, and URLs | Missing SHAs or skipped-gate notes leave repository state ambiguous |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Were live repo root and mode preflight read from Git/`gh` before any staging, worktree, or remote command? (Yes/No) | Step 1 |
| 2 | Were secrets, unrelated user changes (in `current` mode), invalid `&&` targets, and unrequested publications excluded? (Yes/No) | Step 2 |
| 3 | Did every commit group succeed with English Conventional Commit messages before any push ran (without asking "want to push?")? (Yes/No) | Step 3 |
| 4 | Did live readback (`git status`, `git cherry` / `git branch -r --contains`, `git worktree list`, or `gh view`) confirm the final state? (Yes/No) | Step 4 |
| 5 | Were history rewrites, `--no-verify`, `--admin`, and protected-branch force pushes completely avoided? (Yes/No) | Step 2 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Run `git add . && git commit -m "업데이트"` and then ask "푸시할까요?" -> Good: Stage only scoped files in logical groups with English Conventional Commit subjects via `scripts/git-commit.sh`, then push automatically via `scripts/git-fast.sh push`.
- Bad: Delete a worktree with `rm -rf` or `git worktree remove --force` without checking status -> Good: Check `git -C <path> status --short` and remote merge state first, then run `git worktree remove <path>` and `git worktree prune --dry-run`.
- Bad: Propagate an entire feature branch history onto `dev` during `hyper-git current && dev` -> Good: Record the pre-run base SHA and propagate only commits created in this run left-to-right, verifying `git cherry origin/dev` has no `+` lines.
</forbidden>

<validation>
- [ ] Target and mode still match.
- [ ] Every applicable step has distinct proof.
- [ ] Required outputs exist and pass their own checks.
- [ ] State any unverified item and respect the mode terminal.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.md` (LOCAL)
