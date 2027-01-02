# Loom for Codex — ambient capture, memory primer, code shunt

The Codex build of Loom's coding-agent plugin. It is the [Claude Code
plugin](https://github.com/ClickHouse/loom/tree/main/integrations/claude-code-plugin) with different wiring: the same
hook scripts and eleven skills, byte for byte (kept in sync by
`python scripts/codegen/agent_plugin_sync.py`, checked in CI), driven by Codex's
lifecycle hooks instead of Claude Code's.

What you get once it is installed:

- **A memory primer at session start** — `context.pack`, budgeted (~1,200
  tokens): your profile, the namespace's pinned and newest memories, the
  working-memory note of the last session (left out of a new session on
  another branch than the note names), and the code map when the repository
  is loom-indexed. A new session runs no memory search here: the prompt
  recall searches with its first qualifying prompt, and a row that is neither
  pinned nor among the newest reaches the session only when that recall finds
  it. A resumed or compacted session, and any session with
  `LOOM_PROMPT_RECALL=off` or `LOOM_PROMPT_CONTEXT=off`, gets the decisions
  and conventions a search for the repository finds instead. Every primer
  also carries the guide and pinned memories of the namespaces you took up (a
  team namespace you joined or opened, or one your token names), and a search,
  the prompt recall's included, also reads their matching rows. Off with
  `LOOM_INJECT_CONTEXT=false`.
- **Ambient capture** — every tool call, every edit, every failed command
  becomes an episodic observation; the session's turns go to the
  conversation plane and, in windows of up to 200, to
  `memory.set_from_messages` so the server extracts the durable facts: a
  window goes before a compaction, at a `Stop` once 40 turns follow the
  last window or once two do and it is 30 minutes old, and at the
  session's end (a window with under 40 bytes of user and assistant text
  is not sent). No model call in the hooks.
- **loom-code-shunt** — in a loom-indexed repository, by default, a `cat` of
  a whole file over 800 lines is refused with the file's declarations, and a
  `grep` or `rg` for a symbol in one file with its definition, once per symbol
  per session; a search over the tree, a targeted read, a file the checkout
  changed since the indexed commit (a commit, an edit, an untracked file), a
  command of several parts and anything the index does not answer in full
  run.
  With `LOOM_SHUNT_READ_CAP` set, a `sed -n`, `head`, `tail` or `awk` slice
  longer than the cap is refused with the declarations in its span, at most
  twice per file per session. Each read or search it checks is recorded as
  an event of the session and sent to `code.hook_events`, and so is a call of
  the `loom_code_symbol` or `loom_code_callers` tool a refusal named
  (`LOOM_SHUNT_REPORT=off` records none).
- **Blast radius, file context, test gate, working memory, run ledger** — as
  in the Claude Code plugin; the README there documents every knob. The run
  the ledger keeps is not graded and names no memory as used; a pipeline
  that starts a session can grade it
  ([grade runs from CI](../../docs/guides/grade-runs-from-ci.md)).

## Data handling

The hooks send prompts, tool inputs and outputs, file paths, repository identity,
the run's live state (branch, `HEAD` and merge base, the turn, a permission wait, the
last action in a few words and, where the namespace has conversation logging on, the
first sentence of the reply that ended the turn), the checks the session's shell calls
ran (name, result, summary line and the redacted command), the commits and pull request
numbers the session made, the paths of the files the run changes and the outlines of their
diffs (`run.intent`), at the run's end the keys of the memories the session likely used
(compared on this machine with the commands the agent ran and the files it opened;
`LOOM_LIKELY_USED=off` stops it), session summaries and outlines of
uncommitted diffs to the configured Loom server. With `LOOM_WORKING_TREE=send` in your
own environment, and only then, the text of the source files you changed goes with each
code question they affect ([code answers and your
edits](https://github.com/ClickHouse/loom/tree/main/integrations/claude-code-plugin#code-answers-and-your-edits)). Readers of the run's namespace see the
paths and outlines, and so do the people who see the run's presence (the repository's
maintainers by default). Once a session start told you who sees it, those people see
your active runs on a repository in the code index, without goals, summaries, replies or
commands; `LOOM_RUN_PRESENCE=off` turns that off for the runs you start from then on.
The server can keep conversation turns, extract memories from the session's turns,
which reach it in windows of up to 200, and pass text to the providers its operator
configures. Users whose grants allow them to read a stored row, and the server's
operator, can read it.
Client-side redaction of common credentials is best effort; MCP tool arguments
and manually saved session briefs bypass it.

The plugin runs Node.js, Git and grep locally, keeps credentials and state under
`~/.loom/`, and writes temporary state that can contain prompt and reply text. The test
gate chooses a Python interpreter without starting it. At session start the plugin tries
to remove most temporary state untouched for a day; it can remain longer, especially
when no new session starts. A queued write whose process stopped before sending it stays
until you replay or delete it, and the code hook's record of the reads and searches it
checked stays until the server has stored it, at most seven days. The `loom-status`
skill can install Node.js after you agree, and `improve-loom-for-my-repo` searches
public issues and asks before filing a report. The full [data-handling
disclosure](https://loom.clickhouse.com/docs/features/integrations/claude-code/#data-handling)
lists what each hook sends, local commands, retention, outside services and off
switches. Codex's capture differences are listed below; it does not run the
duplicate-entry check of `~/.claude.json`. Its fixed MCP entry also skips the native
client process queries and the `loom-mcp-project-<hash>.json` checkout file.

## Install

```bash
codex plugin marketplace add ClickHouse/loom        # or a path to a local clone
codex plugin add loom@loom
```

The plugin brings its own MCP entry (`.mcp.json`): the server URL with
`?toolset=coding&schema_profile=plugin`, authenticated by the header helper
`bin/loom-mcp-headers.mjs`. Do not run `codex mcp add loom` on top: an entry
with the same name replaces the plugin's, and one under another name lists
every tool twice. The helper also names the repository of Codex's working
directory (`X-Loom-Repo: repo:<id>`, `X-Loom-Client: codex`), as the hooks do
on the primer, the prompt recall and the file lookup: the server then leaves
out the memories that the repository's `AGENTS.md` already carries, reads the
repository for a code call that names none, and says so when it is not indexed.

The helper and the hooks read the token from `LOOM_API_KEY`; then, for an
agent (`LOOM_CLIENT_ID` with `LOOM_WORKLOAD_TOKEN` or
`LOOM_WORKLOAD_TOKEN_FILE`), the token its workload token is exchanged for,
and nothing else; otherwise `~/.loom/config.json`, then `~/.loom/token`. The
first source that holds a token decides, and a token goes on a header only when
every character of it is printable ASCII: for any other, nothing is sent with
it, no later source stands in, nobody is signed up, and one line on standard
error and at session start names the source that holds it. Org
and namespace come from `LOOM_ORG` and `LOOM_NAMESPACE`, then `~/.loom/config.json`
(never for an agent), then the token's own claims: captures go to the namespace the token saves to
(`saves_to`), else its first namespace other than `*`. Codex plugins have no install-time options, so the
server URL is fixed in `.mcp.json` and `plugin-defaults.json`
(`http://localhost:7777`); for another server, see
[Codex setup](https://loom.clickhouse.com/docs/features/integrations/codex/) (a `[mcp_servers.loom]` override in
`~/.codex/config.toml`, or `loom install --client codex`).
`plugin-defaults.json` also holds `code_primer_bundle`, the token budget of the
session primer's bundle of the repository's indexed files (`0`, off; at most
2,500), which `LOOM_CODE_PRIMER_BUNDLE` overrides.

The read tools are opt-in: the entry `?toolset=coding%2Bcontext` lists `loom_search`,
`loom_fetch`, `loom_query` and `loom_op` beside the coding tools, once each. Set it as
the `url` of a `[mcp_servers.loom]` override in `~/.codex/config.toml`, or run
`loom install --client codex --toolset coding+context`, and set
`LOOM_TOOLSET=coding+context` so the hooks' requests name that listing in the ledger too
([the read surface](https://loom.clickhouse.com/docs/features/integrations/claude-code/#the-read-surface-opt-in)).
`LOOM_TOOLSET` is a label only: the entry's URL decides what Codex lists.

Where the Loom the session talks to holds the checkout's own repository (the
one at its `origin` remote) in its code index, each qualifying prompt gets
up to three pointers. A bare “Please continue” skips the code lookup.
An explicit recheck still qualifies. Such a checkout needs no instruction
block once its index is ready: the pointer block of a search answer says what
to do with it. Anywhere else no prompt text is sent to the code index, and
`LOOM_PROMPT_PACK=off` stops the pointers. Where prompts get none, run the
`loom-setup` skill (`$loom-setup`) once in the repository: it prints a short
block for `AGENTS.md`, for you to paste, or writes it there with
`$loom-setup --write`. The block says `loom_code_search` is for code the
agent's own search misses and for a task that names no file or symbol, and
names `loom_code_edit_context` for reading two or more definitions the agent
can name in one call. Without that block the agent rarely searches the index.
The skill has no block under `LOOM_MODE=memory` or in a checkout no index
holds, and where prompts get pointers it says to remove the block it finds,
and removes it with `--write`: run it again after setting or unsetting the
variable. Codex has no install option, so the variable is the setting: unset
or `auto`, `on` (search whatever index Loom matched to the checkout, a fork's
parent's or the configured repository's too), or `off`. The `loom-status`
skill's `pointers` line says why a prompt does or does not get them.
`LOOM_PROMPT_CONTEXT=off` stops everything the hooks add to a prompt, the
pointers, the memory recall and the team vocabulary, for a session whose
prompt already carries Loom's answer; it does not change the block.
`LOOM_VOCABULARY=off`, or `"vocabulary": false` in `~/.loom/config.json`,
stops the team vocabulary alone.

With `LOOM_PROMPT_PLAN=compact`, `LOOM_PROMPT_FOCUS=on` lets up to eight
recently read or edited paths break search ties in the checkout's own index.
Set `LOOM_PROMPT_OVERLAP=on` to break close ties locally using verified
inline output from single-file `cat` or `sed` reads. Set `LOOM_PROMPT_REUSE=on`
to skip the automatic lookup for a bare edit at a line verified in a completed
turn. Explicit reads and requests to check again still run. For a disposable
session, `LOOM_PROMPT_RECEIPTS=on` records the route, outcome and pointer size
locally without prompt or source text. `LOOM_PROMPT_CONNECTIVITY=support`
requests graph ranking for structural searches.
[What a prompt gets](https://loom.clickhouse.com/docs/features/integrations/claude-code/#what-a-prompt-gets)
covers these independent options and the local state they use.

## What differs from the Claude Code build

| Codex                                                                                                          | Effect                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| No `Read` / `Grep` tools; files are read and searched through the shell tool, whose input may be an argv array | The shunt watches the shell tool only (`cat`, `rg`, `grep`); `commandText` reads a string or an argv array.                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Edits go through `apply_patch` (the input is the patch text)                                                   | File context reads every target path out of the patch (`*** Update File:` / `*** Add File:`), up to three; blast radius reads the first.                                                                                                                                                                                                                                                                                                                                                                                          |
| `transcript_path` may be null, or point at a file in Codex's own shape                                         | The hooks keep a **turn journal**: `loom-run` records each prompt, `loom-conversation` records each reply from `last_assistant_message` at `Stop`; the working-memory note, the run's final text, the conversation plane and the session memory read it.                                                                                                                                                                                                                                                                          |
| No per-turn token counters in a payload                                                                        | `loom-usage` is not wired; cost rows come from the server's own accounting.                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| No transcript in Claude Code's shape to read a subagent's task from                                            | `loom-subagent-recall` is not wired; a Codex subagent starts with no recall.                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| No hook event for a command that failed; a `PostToolUse` result carries the output text alone                  | `loom-error-recall` is not wired, so `LOOM_ERROR_RECALL` has no effect: a failed command brings no [note about its error](../../docs/features/integrations/claude-code.md#recall-after-a-failed-command).                                                                                                                                                                                                                                                                                                                         |
| `SessionEnd` hooks get one second                                                                              | Only fire-and-forget scripts run there; the conversation hook does its work at `Stop`.                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| No launcher                                                                                                    | `loom-run` reports the run's live state (`run.progress`) from its hook at each prompt and at `Stop`, waiting at most 1.5 s, and at `PermissionRequest` and `Interrupt` (from Codex 0.150), waiting at most 700 ms; `loom-capture` reports after a tool call.                                                                                                                                                                                                                                                                      |
| A shell call's result carries no exit status                                                                   | A check is reported only from a runner's summary line (pytest, unittest, vitest, ruff, mypy); a command known only by its exit status (`go test`, `cargo test`, `make lint`, a `LOOM_CHECK_COMMANDS` prefix) is not reported. `HEAD` is read back after every `git commit`, whether or not it made a commit, and sent only when it was made since the run began.                                                                                                                                                                  |
| No `AskUserQuestion` tool and no notification event                                                            | No wait on a question asked in the session and no idle prompt is reported, and no answer is recorded as a decision, so no session start tells of that capture. An older Codex ignores the events it does not know.                                                                                                                                                                                                                                                                                                                |
| MCP calls carry no session                                                                                     | The agent's own calls, its `loom_search` and `loom_fetch` reads among them, are not filed under the run its hooks open. SessionStart's primer tells the agent its run's id (`cx-<session_id>`) to pass to `run.complete`, `run.progress`, `run.intent` and `decision.record`, and to pass to `question.ask` only in a headless run, asking a person who attends the conversation there; where `CI` or agent mode says no person attends, it says to ask with `question.ask`. Claude Code's entry sends the id in `X-Loom-Run-Id`. |
| No option for per-item content in automatic reads                                                              | `LOOM_AUTOMATIC_PER_ITEM`, else `automatic_per_item` in `~/.loom/config.json`, sets what every content op the hooks post on their own, reads and writes, asks; name the same value as `include_per_item` in the MCP entry's URL, where a server that reads it takes the same words and the connection's startup instructions inline your profile as it says; a server that does not read `include_per_item` from the MCP URL ignores it there. A `codex exec` started from the session's shell does not share the session rule.   |
| A hook's `systemMessage` is not shown                                                                          | The session-start notice is the first line of the primer's needs-attention section, `Tell the user once: …`, for the agent to pass on; the notice of the questions agents asked the user names only the Loom dashboard, where the user answers them.                                                                                                                                                                                                                                                                              |
| Hooks run through `$SHELL -lc`, and through `cmd.exe` on Windows                                               | Each hook starts through `bin/loom-node`, which finds Node 18+ when PATH has none; on Windows `commandWindows` runs `node` from the system PATH; it needs Codex 0.131 or later, as an earlier build runs the `sh` command through `cmd.exe` and fails.                                                                                                                                                                                                                                                                            |
| No install-time option                                                                                         | `LOOM_MODE=memory` or `LOOM_MODE=code` runs one plane's hooks (the Claude Code README, Modes); the bundled MCP entry lists the same tools in every mode.                                                                                                                                                                                                                                                                                                                                                                          |
| No file for the session's shell environment                                                                    | No `LOOM_RUN_ID` in the session's shell, so a commit carries no [`Loom-Run:` trailer](../../docs/features/runs.md#the-loom-run-trailer) unless the shell sets it; the commits the plugin reports still resolve to the run by the pull request it named, the branch, the pull request's head or a push to the trunk.                                                                                                                                                                                                               |
| Hooks send no run                                                                                              | A hook write follows the token's rule by declaration; a namespace with `label_person_writes` on refuses a personal agent's hook write, and the next prompt's context carries `Tell the user once: …` naming the setting and Namespace settings → Governance, for the agent to pass on; the plugin sends that namespace no more writes of that kind for the session                                                                                                                                                                |
| Run ids                                                                                                        | `cx-<session_id>` (Claude Code: `cc-<session_id>`); session memories carry `source:codex`; hook-written rows default to agent `codex`.                                                                                                                                                                                                                                                                                                                                                                                            |

Everything else — the environment knobs, the safety model (fire-and-forget,
hard-bounded, fail-open), the project scoping, the skills — is documented
once, in the [Claude Code plugin README](https://github.com/ClickHouse/loom/tree/main/integrations/claude-code-plugin).

## Invocation attribution

As in the Claude Code build, MCP calls and hook requests say where they came
from: the MCP entry declares `tool` origin for the agent's calls, and hook
requests declare `hook` origin, the hook script and, when Codex supplies
them, the conversation, `turn_id` and hook event. The headers carry no prompt
text. See [Loom call
observations](../../docs/operations/monitoring.md#loom-call-observations).

## Skills

`skills/` carries the same twelve skills as the Claude Code plugin:
`loom-memory` (what to write and where, how to read what comes back, the
end-of-task review), `loom-code` (route-then-read on an indexed repository),
`loom-mentor` (which plane and op a hint points at), `loom-promote` (write the
rules a person decided into the instruction file, on request), `loom-optimize`
(rework a namespace from its audit with redirects), `loom-session` (save or
resume a session brief, on request only), `loom-setup` (print the instruction
block for the repository's `AGENTS.md`, or the one to remove where prompts get
pointers; `--write` makes the change), `loom-status` (why Loom is quiet),
`loom-switch` (relays a `loom:` switch, on request only), `loom-runs` (lists
your active runs and the questions waiting for you, read only, on request
only), `loom-source-spec` (drafts a read mapping from an API reference and checks
it offline, writing no credential) and `improve-loom-for-my-repo`. Codex loads them from the plugin; invoke
one by name (`$loom-memory`) or let the description trigger it.

A `loom:` switch typed as a prompt's first line steers one session:
`loom: off-record` keeps the rest of it out of Loom until `loom: on-record`
(only the run's mark is sent), `loom: no-recall` answers one prompt without
recall, `loom: save` hands this session's recent turns to Loom now (the next
prompt says what was kept), `loom: save "<sentence>"` keeps one sentence as
written, as a memory the person said, and answers with its key (the agent is
told not to carry out the lines after it), `loom: work <name>` binds the session
to a named workstream (`work new <name>` starts one, `work close` closes it,
`loom: work` alone lists the open ones), and `loom: help` says where the
session stands, its workstream included. Right after loom: save, a
compaction or another work switch, a work switch can answer that Loom is still
saving the brief; send it again in a minute.
Codex cannot block a
prompt, so `loom-session-switch` tells the agent to reply with the answer,
and `loom-tool-hold` denies the agent's Loom tool calls while the session is
off; each prompt of an off session also tells the agent not to call them.
Trust the plugin's hooks in `/hooks`. Until the prompt hook runs, no switch
gets an answer: `loom: off-record` takes effect only when the capture at the
end of the reply finds the line, `loom: on-record` does nothing, so the
session stays off until the hook is trusted and the switch typed again,
`loom: save` saves nothing and `loom: work` binds no workstream. Until
the tool hold runs, the agent is only told. Until the start hook runs, a fork
or a `/clear` of an off session starts on the record. The `hooks` row of
`loom-status` names a hook Codex has not run
([off the record](../../docs/features/integrations/claude-code.md#off-the-record)).

## Files

- `.codex-plugin/plugin.json` — the manifest (version stated once, equal to
  the Claude Code plugin's; a test checks).
- `hooks/hooks.json` — the Codex wiring. Each command names the client as
  the script's third argument (`… PostToolUse codex`).
- `.mcp.json`, `plugin-defaults.json` — the bundled MCP entry and the hooks'
  default server; host-specific, not generated.
- `hooks/*.mjs`, `bin/*.mjs`, `lib/*.mjs`, `lib/adapters/*.mjs`, `skills/**`, `assets/` — **generated copies**. Edit the
  originals under `integrations/claude-code-plugin/` and run
  `python scripts/codegen/agent_plugin_sync.py`.
