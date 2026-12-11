# Global Codex Instructions

- In Plan mode, always be meticulous and create a detailed comprehensive plan.
- In Plan mode, always ask me about all important design decisions.
- When using `request_user_input` or `request_user_input_async`: Never treat an unanswered, timed-out, skipped, dismissed, or automatically resolved question as my consent to any option. In particular, a recommended or preselected option is not my answer unless I explicitly choose it. Whenever you need my input for an architectural, design, implementation, or other consequential decision, stop all work that depends on that decision until I explicitly reply.
- If the `git word-diff` alias is defined, use it for requested Git word-level diffs (`--cached` for staged changes; `-- PATH` for file selection). The recommended alias uses `less -R`. Do not route native Git word-diff output through Delta, which can misread unchanged Markdown bullets as deletions.
