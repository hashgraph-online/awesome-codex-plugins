---
name: mac-tune
description: Check a MacBook for low storage, Claude Code, Codex or Cursor caches, slowdowns and overnight battery drain. Give the user a local report and a storage card with measured before and after results.
---

# mac-tune

1. Work locally on the user's Mac. Prefer an installed `mac-tune` 2.1 or later or use `./bin/mac-tune` from the official repository. Installing this skill alone does not install the CLI. If needed, offer `brew install rodrigomcps/tap/mac-tune`. Never use the demo as a live result.
2. Run `mac-tune check` once. Keep its snapshot path for this session. Read the local JSON, summarize the biggest storage findings, swap and available sleep data in the user's language. For causes, use `mac-tune battery` and `mac-tune audit --fast`. Mention skipped checks. Keep raw logs, paths and snapshots private.
3. For a check alone, stop after presenting results. Before cleanup, read the repository's [AGENTS.md](https://github.com/rodrigomcps/mac-tune/blob/main/AGENTS.md), explain the proposed items and ask permission. If the playbook is unavailable, stay read-only. Never remove agent sessions, projects, credentials, active versions or whole agent directories. Review AI logs and caches individually with the app closed. Never silently change power settings, install a guard or restart.
4. After approved changes, run `mac-tune check --since "/actual/path/to/snapshot.json"` with the first snapshot from this Mac. Report the measured change, what was moved or deleted, what remains and any restart. Folder sizes are estimates. Avoid speed claims without repeatable benchmarks. Recheck sleep after a separate day with enough unplugged sleep.
5. Give a short chat summary, attach the latest `share.svg` if supported, and link the private `report.html` locally. Otherwise tell the user where to open them. The report can save a PNG. Never publish or upload files on the user's behalf without their permission.
