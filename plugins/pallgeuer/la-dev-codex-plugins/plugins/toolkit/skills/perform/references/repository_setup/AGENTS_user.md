# Global Codex Instructions

- In Plan mode, always be meticulous and create a detailed comprehensive plan.
- In Plan mode, ask me about all important design decisions. Use the blocking `message_user.request_user_input` for questions. Look it up if needed. If unavailable, ask in chat and end the turn with the decision pending.
- Use async question tools only for optional questions in Default mode.
- In any mode, wait for my explicit answer before continuing work that depends on a decision. Unanswered, timed-out, skipped, dismissed, or automatically resolved questions never count as consent. A recommended or preselected option counts only if I explicitly choose it.
- If the `git word-diff` alias is defined, use it for requested Git word-level diffs (`--cached` for staged changes; `-- PATH` for file selection). The recommended alias uses `less -R`. Do not route native Git word-diff output through Delta, which can misread unchanged Markdown bullets as deletions.
