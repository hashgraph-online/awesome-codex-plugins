---
name: shared-steps
description: "Steps that /quiver:ship and /quiver:flow both follow: researching open facts, measuring how full the session is, finding a finished review, and writing the plan that fixes a review's confirmed findings."
user-invocable: false
---

# Shared Steps

Reference skill read by `/quiver:ship` and `/quiver:flow` at the step that names it. It is never invoked. "The work" is what the calling skill is working on: a phase in ship, one piece of work in flow. Each step ends by going back to the caller, which decides what is asked, where a result is recorded, and what comes next.

## Step 1 -- Research open facts

**What to look up.** List every fact the work's spec or plan depends on that the answers, the decisions, and the seed do not state: a library or tool choice left open, a default or limit an output depends on, what a platform command returns, version compatibility. Write each as `<question> -- settled by: <what answer would settle it>`. With no such fact, print `> Nothing to look up -- every technical choice is already set.`, dispatch nothing, and go back to the caller.

**Dispatch, in one response.** Read `agents/research/stack-researcher.md` and dispatch `quiver:stack-researcher` with the input block its `## Input` section defines: the objective from the work's goal; the stack and versions from the project decisions; the environment from the platform and deployment decision, including whether the target device, service or runtime is attached to this machine; the project root and whether it holds source; the constraints from the work's scope and the project decisions; the numbered questions; and a `search_language:` line only when the user named a search language. With more than six questions, split them into at most three non-overlapping groups and dispatch one agent per group. Wait for the completion notifications; never schedule a wakeup as a fallback.

**Use the answers.** Each question comes back under a `### Q<n> -- <status>` heading, as the agent's `## Output Format` defines. The follow-up batch is the caller's next set of questions to the user. Route on the status:

- `answered` -- the question is not asked. The fact goes into the spec and plan with its evidence line.
- `narrowed` -- ask it in the follow-up batch, with the recommended option first and the fact that decides between the options in each option's description.
- `open` -- ask it in the follow-up batch the way the caller asks any choice the user has not made.
- `needs-measurement` -- put "measure <what> on the target first" at the start of the plan task that depends on it.
- `premise-false` -- say what was wrong in the follow-up batch.

Print one status line: `> Looked up <N> questions -- <a> answered from sources, <b> need your pick, <c> still open, <d> need a measurement on the target, <e> rested on a wrong assumption.` Leave out any part whose count is zero.

## Step 2 -- Measure the context in use

The caller gives this session's id. With the Bash tool, find this session's transcript: `find ~/.claude/projects -maxdepth 2 -name "<session id>.jsonl"`. Print its last usage entry: `grep '"usage"' <transcript path> | tail -1`. From that line's `usage` object, add `input_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens` yourself: the sum is the context in use. The window is 1M tokens for Opus 4.7 and later, Sonnet 5 and later, Haiku 5.5, and Fable, and 200K for any other model. The transcript format is undocumented and written asynchronously: when the file is not found or the line carries no `usage` object, the context in use is unknown.
<!-- shortcut: the window sizes are the 2026-10-16 defaults; revisit when a model family changes its default window. -->

## Step 3 -- Find a finished review

The review of this branch is done when a `review-*.md` in `.claude/reports/` has a `## Review Context` that carries `- **Branch**:` equal to the current branch and `- **HEAD at review**:` equal to `git rev-parse --short HEAD`.

## Step 4 -- Write the fix plan

Write it at the path the caller names (the first free `-2`, `-3` name when taken), in the format `skills/plan/SKILL.md` Step 5 defines with its review-fix frontmatter: `review_source: <report path>` and `review_iteration: 1`, plus `status: active` and the `test_command`, `build_command`, and `run_command` of the plan that was built. It holds only the confirmed findings to fix, one task per finding, each task naming the finding's report ID and title so `/work` matches it to the finding, and one acceptance criterion per finding as that step requires. Read it back.
