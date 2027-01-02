# The bug pass

On the first review of every PR, give the `bug-reviewer` agent the same inputs and absolute reviewer skill path as the first pass. Have it follow only "Bug pass" in `<plugin root>/skills/pendulum-review-pr/reference.md`. When `pendulum issue` confirms `pendulum:foundation`, ask it to include "Foundation review" in that pass. Never give it the first pass's answer. Claude uses `claude-opus-5-6` at `high`. Codex and Copilot use the reviewer's model and effort.

Put the answer under `bug` in the first pass's JSON.

```json
{"acceptance": [...], "comments": [...], "bug": {"comments": [...]}}
```

Allow a third of the remaining budget, including one retry for a crash or missing answer. Never wait on a limit or outage. Keep the first review. For no answer put `{"miss":"missed"}` under `bug`, using `cap`, `time`, `error`, `outage`, `limit` or `refused` when known. Omit `bug` on later reviews.

# Review policy

When the default branch's workflow sets `PENDULUM_REVIEW_POLICY: safety-only`, limit the first pass to security, data safety, state safety and unmet acceptance entries. The bug pass keeps its full scope. Every finding holds the merge until settled.

# Posting

`pendulum post-review <pr> <file>` fits each comment to the diff, adds one for each entry judged not met without one, neutralises mentions and markers in the text, and posts one comment-only review with the judgments in its body on the head with the `<!-- pendulum:<issue>:review -->` marker, so the Action's review job does not repeat the pass. It posts nothing from a file with no reviewer JSON or no judgment of the issue's entries; fix the file and run it again.
