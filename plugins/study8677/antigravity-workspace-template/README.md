# RepoBrain

**English** · [中文](README_CN.md) · [Español](README_ES.md) · [Architecture](ARCHITECTURE.md)

Cross-IDE repository knowledge engine for grounded codebase Q&A.

When you're vibe coding, give your agent a way to check where a feature lives,
what calls it and what went wrong last time. RepoBrain returns file paths,
line numbers and relevant lessons from the same project across editors.

**No hard blocking.** In this workflow, pitfalls are reminders. You decide
whether a tip applies. No hook, approval or CI gate is required.

## Quick start

With Python 3.10+ and Git, run these commands from a RepoBrain checkout in
an active virtual environment. You can also [ask an agent to install it](AI_INSTALL.md).

```bash
python -m pip install ./cli ./engine
rb context --anchor ensure_clean_worktree
```

Look in the JSON `evidence` for the definition in `generation_snapshot.py` and
calls from the refresh code. This local lookup needs no API key, initialization
or prior index. In your own Git repo, use a function name or route from your code.

## Six core commands

| Command | Use it to |
| --- | --- |
| `rb init` | Add optional editor instructions. Preview with `rb init . --dry-run`. |
| `rb refresh` | Index a clean Git commit in `.repobrain/`. Use `--scan-only` for a first index without a model. |
| `rb context` | Find local source references and related tests. Add `--impact` to explore callers. |
| `rb ask` | Get a model-generated explanation with source references. |
| `rb pitfall` | Record a symptom, a prevention tip and the affected code for next time. |
| `rb doctor` | Check the installation, model configuration and knowledge health locally. |

Use `rb pitfall add` to record a lesson, `rb pitfall list` to review saved
lessons and `rb pitfall extract` to preview suggestions from Git history.
See the [pitfall example](docs/en/USAGE.md#pitfall-example).
Upgrading an older CLI install? See
[the 3.0 command migration and MCP compatibility notes](cli/README.md#upgrading-from-cli-2x).

## From a question to a reusable tip

For model-backed Q&A, [configure a backend](INSTALL.md) and start from a clean
checkout with at least one commit. Try this in the RepoBrain checkout.

```bash
rb refresh
rb ask "Why does refresh require a clean working tree?"
```

Refresh builds knowledge from committed code. Save this tip with a reference
to the function that checks the working tree so the next agent can verify it.

> Use `rb context` to inspect work in progress. Refresh after committing.

## Support Matrix

| Host | How to connect |
| --- | --- |
| Claude Code, Codex CLI | [Native plugins and slash commands](INSTALL.md) |
| Cursor, Windsurf, Gemini CLI, VS Code + Copilot, Cline, Aider, DeepSeek Harness | Shared instructions, CLI or [MCP](INSTALL.md#optional-mcp-tools) |
| Scripts and other agents | [Local JSON evidence](docs/en/AGENT_CONTEXT.md) or `rb-mcp` |

[Usage](docs/en/USAGE.md) · [Benchmarks](benchmarks/agent-context/README.md) · [Contributing](CONTRIBUTING.md) · [Contributors](docs/CONTRIBUTORS.md) · [MIT license](LICENSE)
