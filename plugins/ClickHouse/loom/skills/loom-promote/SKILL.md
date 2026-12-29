---
name: loom-promote
description: >
  Use when asked to put Loom's rules for this repo into AGENTS.md or
  CLAUDE.md, or after a plan: "decline N", "keep N", "add N anyway", or a
  closed rules PR.
---

# loom-promote — Loom's decided rules into the repository's instruction file

Run every command through this line, which finds the plugin in Claude Code and in Codex:

```bash
LR="${CLAUDE_PLUGIN_ROOT:-$(ls -d ~/.codex/plugins/cache/loom/loom/*/ 2>/dev/null | sort -V | tail -1)}"; LI="${LR%/}/bin/loom-instructions.mjs"; LN="${LR%/}/bin/loom-node"
```

1. Run `sh "$LN" "$LI" plan`. Print its output. Pass `--memory <id>` only for an id the user gave you. Never pass ids you found by searching: naming a memory adopts it for the user. To promote a topic ("our testing rules"), run `plan` and let Loom choose.
2. Show `git diff <file>` for the file it names. Nothing is committed. An `x Left out` line names a memory the plan did not add: never write that rule into the file yourself.
3. Never commit on the default branch. Branch, commit and open a PR only when the user asks.
4. "decline N" → `sh "$LN" "$LI" decline N`. "keep N" → `sh "$LN" "$LI" keep N`. "undecline N" (or a `loom:` marker the user pasted) → `sh "$LN" "$LI" undecline N`. "add N anyway" → `sh "$LN" "$LI" plan --memory N`; "add <id>" with an id the user pasted → `plan --memory <id>`. If the output asks for `--namespace`, ask the user which namespace the rule came from and run the command again with `--namespace <ns>`.
5. "stop suggesting this" → `sh "$LN" "$LI" offer off`.
6. Exit 3: run the plan once more. If it fails again, show the message to the user and stop.
7. The user says they closed their rules PR without merging it: run
   `sh "$LN" "$LI" decline --branch <that PR's branch>` (`git branch` lists it). Do this even when
   the repository has the Loom workflow.
