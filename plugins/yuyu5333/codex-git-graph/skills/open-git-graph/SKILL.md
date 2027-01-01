---
name: open-git-graph
description: Open the interactive Git Graph for the current local Codex conversation workspace, or an explicitly requested browser viewer.
---

# Open Git Graph

Use the actual working directory of this conversation. The native thread panel includes a containing Git root (including linked worktrees) and recursively discovers nested repositories up to five levels inside the workspace (workspace depth 0; inspect markers at depth 5, do not descend to depth 6). Nested repositories use relative-path labels; symlink directories and documented metadata/dependency/cache directories are skipped. Complete scans are cached and refreshed for directory changes. Scan budgets or inspection errors are explicit, never silently partial. It does not replace an empty workspace with a saved selection. It defaults to HEAD history, loads approximately one screen plus a small buffer, and fetches later pages near the loaded range end. All branches is an explicit selection. Search covers the complete selected branch snapshot on the server. The visible panel checks lightweight metadata every five seconds and on focus; while reading older pages or details it offers a visible refresh notice rather than replacing the frozen history snapshot.

## Native conversation panel

For “Open Git Graph” (also recognize “打开 Git Graph”), find and call the plugin's `open_graph` tool with `{}`. This is the same entrypoint as Git Graph in the conversation's right panel Open menu. It resolves the exact caller thread ID through the local Codex app-server `thread/read` metadata API with `includeTurns:false`, retains only cwd, displays that path, and reads local history and read-only uncommitted changes. It does not read conversation turns or raw session files. No directory is inferred from the plugin process working directory. The panel requires local Git, Python 3.9 or newer, and a working local Codex CLI. The caller must be a persisted local conversation; a temporary unsaved thread may have no readable metadata, in which case the panel reports the context error.

The panel also lists unstaged changes (including untracked files) and staged changes awaiting commit. A partially staged file appears in both groups with separate index-to-worktree and HEAD-to-index diffs. Open a file to read its patch; there are no stage, unstage or commit controls. Background checks include working tree and index changes even when refs stay fixed.

The separate global entrypoint is `open_configured_graph`, labeled “Git Graph · Saved repositories”. It shows the saved repository selection from `~/Library/Application Support/Codex Git Graph/repositories.json`. It does not follow the current project. Never silently edit that file to simulate conversation workspace selection.

If this conversation lacks the MCP server, or the host reports `unknown MCP server 'graph'`, state the actual connection error. Updating an installation may require the host to reload the conversation's plugin connection. Do not create another conversation or substitute a browser without the user's request.

## Explicit browser request

Only when the user requests a browser viewer, resolve `../../viewer/launch.py` relative to this skill, honor named repositories, and run `/usr/bin/python3 -B "<launcher>" open` in the requested working directory. Pass selected repository roots as separate absolute `--repo` arguments. Use only the Codex in-app browser (`iab`). An explicit stop request uses the same repository selection and the `stop` subcommand. The browser service has a separate lifetime from its tab.
