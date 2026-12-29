# User-level Codex instructions template

Use the Markdown inside the selected blocks to assemble `AGENTS.md` in your Codex home. If the file already exists, merge the selected instructions and preserve your established preferences. If it is new, start with the base block.

## Base instructions

```markdown
# Global Codex Instructions

- In Plan mode, always be meticulous and create a detailed comprehensive plan.
- In Plan mode, ask me about all important design decisions. Use the blocking `message_user.request_user_input` for questions. Look it up if needed. If unavailable, ask in chat and end the turn with the decision pending.
- Use async question tools only for optional questions in Default mode.
- In any mode, wait for my explicit answer before continuing work that depends on a decision. Unanswered, timed-out, skipped, dismissed, or automatically resolved questions never count as consent. A recommended or preselected option counts only if I explicitly choose it.

## Temporary task files

- Put all disposable scratch you create for a task in a private task directory. Use an explicit workspace scratch root when one is set. Otherwise use the user's default. If neither is set, use `codex-scratch-<uid>` under `$TMPDIR` when nonempty or the platform's default temp directory otherwise. Use your numeric user ID for `<uid>` in scratch paths. Create the root with mode `0700` if needed. Set `SCRATCH_ROOT` to it after verifying with `lstat` that the entry is a directory you own with that mode.
- Create a fresh directory per task or independent test run with `mktemp -d "$SCRATCH_ROOT/$(LC_ALL=C date -u '+%Y-%m-%dT%H%M%SZ')-PURPOSE-XXXXXX"`. Replace `PURPOSE` with a short lowercase label. Give pytest a fresh child for `--basetemp`.
- Track the paths you create and their purpose. Once dependent processes finish, remove your disposable scratch within the approved cleanup scope. Report retained paths and reasons, and offer cleanup when safe.
- Track the absolute path and purpose of every Git worktree or clone you create for a task, including outside the scratch directory. Remove temporary ones when safe and within the approved cleanup scope. At closeout, report what you created, what you removed, and what remains and why. Offer cleanup when it's safe and still needs approval.
```

## Optional fixed scratch root

For a fixed user-wide scratch root, add this bullet at the end of **Temporary task files**. Replace `{{SCRATCH_ROOT}}` with your chosen path. We recommend `/tmp/codex-scratch-<uid>/` where `/tmp` is suitable. In that path, keep `<uid>` so Codex can resolve the account's numeric user ID.

```markdown
- On this machine, the user-wide `SCRATCH_ROOT` default is `{{SCRATCH_ROOT}}`.
```
