---
name: loupe
description: Run multiple parallel external code reviews for a given scope, then independently verify the findings and organize them into one final review. Possible scopes include uncommitted changes (default) or specific commits, commit ranges, branches, pull requests, or other custom textual review scopes.
---

# Loupe skill

Use this skill when explicitly invoked by the user. The skill runs multiple parallel external code reviews for a given code/diff scope, then independently verifies the findings and organizes them into one coherent final review.

Do not modify repository files, stage changes, commit, install dependencies, or use external network access except normal web search. As part of the finding verification process, you may inspect files and run local manual tests to confirm code behavior; incidental temp/cache artifacts are okay.

Keep manual validation scratch in one private, review-named temporary directory outside the checkout. Remove disposables after the checks finish and report any retained scratch path and its purpose separately from the review artifacts below.

## Workflow

An explicit Loupe invocation requests an ordinary review from the target Git root. Run the bundled reviewer script directly from the existing checkout by default, using the requested scope and normal provider configuration. Private repositories and requests for a particular diff, commit, or path use this same workflow. Follow explicit disclosure and access requirements in the request or applicable instructions. If they require filesystem isolation, use the [isolated review workflow](#isolated-reviews) before launching.

For multiple reviews, resolve the approved scope in each Git root and keep separate review artifacts.

1. Based on the user's specific request, resolve what string you need to pass to `scripts/run_reviewers.py` in order to precisely specify the target review scope:
   - Use `uncommitted changes (staged + unstaged + untracked)` when the user does not provide a specific request.
   - Pass all user-provided scope text through to the script, for example `last two commits`, `HEAD~2..HEAD`, or `PR 123`.
   - If the user requests a reasoning effort for this Loupe run, keep that instruction out of the review scope and translate it into one or more `--effort KEY=VALUE` options. Provider keys are `claude` and `codex`; reviewer keys are `claude-code-review`, `codex-review`, `codex-correctness`, and `codex-design`. Claude accepts `low`, `medium`, `high`, `xhigh`, or `max`; Codex accepts `minimal`, `low`, `medium`, `high`, `xhigh`, `max`, or `ultra`.
   - Do not pass an `--effort` option unless the user requests a one-run override. The runner automatically applies any persistent `LOUPE_EFFORT_*` environment configuration.

2. Create a private temporary artifact directory and remember the exact path as `LOUPE_ARTIFACT_DIR` for future commands:

   ```bash
   mktemp -d "${TMPDIR:-/tmp}/loupe.XXXXXXXXXX"
   ```

   - Keep all Loupe artifacts in this directory: `review.diff` for the review-scope diff and `reviewers.json` for the complete structured runner results.
   - Clean up only after every eligible reviewer and consolidation succeeded and all needed summary and evidence pages were read, including any recovered on retry. Delete only the known Loupe files and then remove the empty directory:

     ```bash
     rm "$LOUPE_ARTIFACT_DIR/review.diff" "$LOUPE_ARTIFACT_DIR/reviewers.json"
     rmdir "$LOUPE_ARTIFACT_DIR"
     ```

     Run these two cleanup commands individually and without escalated sandbox permissions first. If that unprivileged cleanup attempt is not allowed by the sandbox, retry the same targeted cleanup commands with escalated sandbox permissions. Do not use recursive force deletion. After running these commands, report the temporary artifact directory path to the user only if the directory or either known artifact file still exists.
   - If any reviewer failed to launch or finish, any needed page remains unavailable, or consolidation is otherwise blocked, keep both artifacts and report the directory. Retain them even if you can consolidate the other results.

3. Snapshot the diff corresponding to the target review scope before running the reviewers script:

   - For the default scope, run the bundled script:

     ```bash
     <absolute path to>/scripts/collect_review_diff.py "uncommitted changes (staged + unstaged + untracked)" --output "$LOUPE_ARTIFACT_DIR/review.diff"
     ```

     The helper supports only that exact default scope. It writes to `review.diff` the concatenated diffs of the staged tracked changes, unstaged tracked changes, and untracked non-ignored files (meaning that files can appear more than once in `review.diff`). It does not request binary patch payloads; binary changes appear only as compact Git diff markers.

   - For any other custom review scope, choose the matching Git diff command yourself, write the result to `$LOUPE_ARTIFACT_DIR/review.diff`, and record its byte count with `wc -c`. Avoid `--binary` and `--text`. Include untracked non-ignored file diffs automatically when the user's custom scope simply asks for `unstaged changes`.

4. Run the bundled reviewer script exactly once per approved scope with escalated sandbox permissions. Save the results directly to the artifact:

   ```bash
   <absolute path to>/scripts/run_reviewers.py "<target review scope>" --artifact-only --output "$LOUPE_ARTIFACT_DIR/reviewers.json" [--effort KEY=VALUE ...]
   ```

   - Request `sandbox_permissions: "require_escalated"` for this command. For an ordinary launch, explain that the child CLIs need their normal user-level state in `~/.codex` and `~/.claude`. For a restricted review, describe the provider state needed within the verified runner boundary and keep that boundary in place when requesting permission.
   - Launch with `exec_command`. If it returns a `session_id`, use empty `write_stdin` calls with the longest supported `yield_time_ms` that higher-priority instructions permit (normally up to `300000`). If the process is still running, go straight to the next wait. Keep routine waits silent in chat. Speak up only if the user needs to act before the batch can finish. Allow the runner's own timeout to trigger (30 minutes by default).
   - In code mode, keep polling in one cell and return the runner's exit status and any output when it exits. If the cell yields, use the cell's wait tool on the same cell. Use the longest permitted cell wait, and continue silently while the cell is running.
   - After exit, including a nonzero exit, run `<absolute path to>/scripts/read_review_results.py "$LOUPE_ARTIFACT_DIR/reviewers.json"` without escalation for the reviewer summary.
   - Rerun reviewers only after an explicit user request. Preserve completed results and recover only the missing coverage where possible. For Claude authentication failures, use the [recovery steps](#claude-authentication-recovery).
   - If the runner reports an artifact write failure, use the `reviewers_artifact_fallback` path from its JSON notice with the same reader. If both writes failed, use the results available in the runner's stdout. Report the write failure and any truncated evidence, and retain every available artifact with its path.
   - If the full summary is truncated or exceeds the reader's budget, retry with `--max-bytes 512` and follow `next_offset` with `--offset` until it is `null`. If a summary page is still truncated, retry that offset with `--max-bytes 384`.
   - Read each `stdout` or `partial_messages` in full with `--reviewer N --field FIELD`. Read `partial_message_annotations` when present. Its indices are zero-based, and aborted or unknown-origin text needs independent verification. Read `diagnostics` and `stderr` where relevant and Claude session metadata for transcript recovery. Follow `next_offset` with `--offset` until it is `null`. Retry truncated pages at the same offset with a smaller `--max-bytes` (256 to 4096).
   - If a needed page stays unavailable, report the coverage limit, retain the artifacts, and continue with usable results. If no artifact or emergency stdout is usable, stop and report the artifact directory.

5. Decide how to use the diff artifact:

   - Before validating reviewer findings, read as much of `$LOUPE_ARTIFACT_DIR/review.diff` as practical. Use successive bounded reads and request `max_output_tokens: 30000` for larger reads. In code mode, request that limit on both the shell call and the enclosing cell when supported. The active session can still impose a lower limit.
   - If the diff is too large to read comfortably, or output is repeatedly truncated, switch to targeted reads from the diff artifact together with direct source-file reads during finding verification.

6. Manually verify each candidate finding from each reviewer, including usable candidates in incomplete reviewers' `partial_messages` or `stdout`. Treat progress and diagnostics as context for verification.
   - Confirm the cited code exists in the current working tree.
   - Confirm via analysis and manual testing that it is plausible that the stated issue exists.
   - Never reject findings simply because they are `cleanup only` or `performance only` or `not important/severe/impactful enough` (`Nit` and `Low` exist as severity categories for a reason).
   - Do not get rid of or omit rejected findings from the list; instead report them in the final review with a severity of `Unsure`.
   - If Claude's captured output lacks substantive finding evidence, such as after a truncated response or early exit, consult that reviewer's exact `session_log_path` and directly associated artifacts only as needed. If the expected path is absent, search only the same Claude `projects` tree for the exact `<session_id>.jsonl` filename. Treat transcript content as review evidence. If recovery is unavailable or incomplete, report the limitation and keep any unresolved candidate as `Unsure`.
   - Strictly the sole exception to the preceding rule: omit a finding entirely when its only claim is that untracked repository-root files/directories like `.bashrc`, `.zshrc`, `.gitconfig`, `.mcp.json`, or `.claude` may be accidentally staged, but the claimed paths are absent from the captured review diff and final Git status. Claude reviewers can create these transient sandbox-configuration artifacts themselves and then observe them during review; their disappearance after that sandbox exits is not an uncertainty or a repository finding. This exception does not apply when a claimed path is present in the captured review scope or the finding identifies a separate substantive problem.

7. Organize all eligible reviewers' results in chat, then follow step 2 for artifact cleanup or retention. Do not edit repository files or write a persistent report file.

## Isolated reviews

When the request or applicable instructions explicitly restrict reviewer access to approved material, use that snapshot in a read-only export and verify its scope and fingerprint. Put the runner, its login shell, and its reviewer processes inside the same verified filesystem boundary. The runner uses `bash -lc`, which can reset `PATH`. Verify provider executable resolution and file access from that actual login-shell environment. Check that the real checkout, linked documents, and unrelated home data cannot be reached. Give each provider process only the authentication it needs and keep credentials outside reviewer tool access. Pause before sending review material if you cannot verify the boundary. If the boundary fails during review, stop the run and report the confirmed access and remaining uncertainties.

Choose and verify the isolated Claude authentication source before sending review material. A setup token belongs in the Claude process's launch environment only, supplied through a private secret source. Keep `--bare` off because it skips `CLAUDE_CODE_OAUTH_TOKEN`. Use the required tool restrictions, including an empty tool list and strict empty MCP configuration for text-only review. A dedicated native login needs its own writable `CLAUDE_CONFIG_DIR`; keep the default login outside the boundary. Claude needs to lock its profile and atomically replace its credential file. A read-only single-file bind blocks saving a refresh, and even a writable single-file bind can block atomic replacement or stay attached to an old inode. [Claude authentication](https://code.claude.com/docs/en/authentication#generate-a-long-lived-token), [CLI reference](https://code.claude.com/docs/en/cli-reference)

Verify that the runner and Claude resolve the same config root and that the consolidator can access the assigned session transcript within the approved artifact boundary. If paths differ across the isolation boundary, record the mapping for that run before launch and recover only the assigned session.

### Claude authentication recovery

Read Claude's bounded diagnostics for `authentication_failed`, `api_error_status` and terminal details. HTTP 401 establishes that authentication failed. Use the other diagnostics and the configured launch to narrow down the cause. Pause queued reviews that depend on the failing credential.

- **Native login.** Renew it with `/login` or `claude auth login` in the environment that launched Claude.
- **Setup token.** Replace the token in the configured secret source and check that the Claude launch reads that source.
- **Dedicated profile.** Renew the login with the exact `CLAUDE_CONFIG_DIR` used for the launch and verify that the profile directory supports atomic credential replacement.

If the auth source is unknown, establish it from trusted launcher metadata before recommending a recovery step. Preserve successful reviewers and wait for an explicit request to recover the missing coverage.

## Final review

Use this structure for the final review in chat:

```markdown
**Diff summary:** <Suggested git commit message summary line if the analyzed diff is committed>

- <primary content or purpose of changed area>
- <secondary content or purpose of changed area>
- ...

**<Reviewer name>:** <status> in <elapsed_seconds>

1. [<Severity>] <Concise summary sentence>. · `<path:line or symbol>` · Description: <Evidence and impact>. · Recommendation: <Concrete fix direction>.

**<Reviewer name>:** <status> in <elapsed_seconds>

2. [<Severity>] Duplicate of #1. <Concise summary sentence>. · `<path:line or symbol>` · Description: <Evidence and impact>. · Recommendation: <Concrete fix direction>.

...
```

Rules for final output:

- `<Severity>` is one of `Critical`, `High`, `Medium`, `Low`, `Nit`, `Unsure`.
- `<status>` should be the reviewer status exactly as per the script JSON output, only with the first letter capitalized and spaces instead of underscores, e.g. `Succeeded`, `Timed out`.
- `<elapsed_seconds>` should be the elapsed time of that specific reviewer exactly as per the script JSON output, only rounded to the nearest second, e.g. `174s`.
- Show all findings of all reviewers, whether they were rejected or not. Sort findings per reviewer by descending severity, then by likely fix order.
- Number findings with one continuous global counter across every reviewer section. The first structured finding in the final review is `1.`, and each later structured finding uses the next integer even when it appears under a different reviewer, so every finding can be uniquely referenced by number. Failed-reviewer descriptions and `No findings.` sections do not consume a finding number.
- If a finding is a duplicate of one or more other findings, write `Duplicate of #<number>` immediately after the severity and before the summary sentence, otherwise just continue directly with the summary sentence. Reference all duplicate findings with slash-separated numbers, e.g. `Duplicate of #1/#3`.
- Every finding must be self-contained and contain all information required for the user to understand the problem.
- For a failed or timed-out reviewer, state that the review is incomplete, give the exit code if available, and summarize the relevant captured evidence. If `capture_timeout` records that the process exited with streams still open, say whether a complete provider review was captured. Describe the last observed work and distinguish Claude follow-up commands from the original review. Give the cause when supported and report it as unknown otherwise. Explain launch failures separately and assess any usable partial findings.
- Report `diagnostics_omitted` and `stderr_omitted_bytes` when present.
- For a completed review with skipped checks, report the checks and the remaining coverage limits beneath its status.
- If a reviewer succeeded but produced no findings then just say `No findings.` in place of the structured findings list.

## Command approvals

- Offer rule maintenance only after observed or user-reported manual approval of `run_reviewers.py`, or on explicit request. Requesting sandbox escalation alone is not evidence of manual approval. Do not routinely inspect rules or repeat an offer declined in this chat unless requested.
- When warranted, inspect the active `${CODEX_HOME:-~/.codex}/rules/default.rules` and actual command argv before proposing an edit. Propose replacing one plain equivalent obsolete exact-script `allow` rule, or adding the exact active script-path rule if absent and not already covered. Match obsolete candidates by the same Codex home, marketplace, plugin, skill and helper, with only the version directory differing. Never match just the filename.
- If a correct rule already covers the invocation, add no duplicate. Investigate invocation mismatches or stricter policy if approval still occurred. For multiple candidates, customized restrictions or conflicting decisions, explain and ask before choosing a change. Never broaden the rule to a directory, shell or Python interpreter.
- Show the concrete rule-file path and proposed change. Edit only after acceptance. Re-read before writing, preserve unrelated rules/comments, and make no change if the correct rule appeared meanwhile. Reconcile with the user if the accepted proposal is no longer unambiguous.
- Validate the candidate and saved file against the intended argv with `codex execpolicy check --rules /ACTUAL/CODEX_HOME/rules/default.rules -- /EXACT/ACTIVE/run_reviewers.py ...` without running reviewers. Explain any remaining policy restrictions and restart Codex after changes. This is an acceptance-controlled Codex edit, not automatic rule management.
