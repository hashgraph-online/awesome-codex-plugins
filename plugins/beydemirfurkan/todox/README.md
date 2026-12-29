# todox for Claude Code

The todox MCP server, the session protocol as a skill, and command hooks that
brief a session at start and ask for its handoff at the end — packaged so that
installing it is one command and nothing has
to be pasted into a config file by hand.

```bash
claude plugin marketplace add beydemirfurkan/todox
claude plugin install todox@todox
```

There is no token to paste. The first time the todox tools connect, run
`/mcp` → todox → Authenticate and approve it in the browser; Claude Code keeps
and renews that access itself. The hooks run outside the agent and cannot use
it, so sign this machine in once for them:

```bash
npx https://github.com/beydemirfurkan/todox/releases/latest/download/todox-mcp.tgz login
```

That saves a token to `~/.todox/config.json` (readable by you only), which the
hooks, the stdio server and the git hook all read. The plugin still accepts a
token in its settings, for a machine with no browser.

**Your own server.** The plugin points at todox.dev. For your own instance:

- **Claude Code:** set `TODOX_URL=https://your-instance` in your environment so
  the hooks reach it, and change `url` in the installed `.mcp.json` to
  `https://your-instance/api/mcp`. A plugin update overwrites that file, so
  check it after one. `pnpm install:mcp claude-code --url https://your-instance`
  from a clone writes the MCP entry outside the plugin and survives updates.
- **Codex:** set `TODOX_URL=https://your-instance`, or run the login above with
  `--url https://your-instance`; the stdio server and the hooks both read it.

**Codex** reads the same directory through its own manifest,
`.codex-plugin/plugin.json`. The skill and `hooks/todox-hook.mjs` are shared;
what differs is the hooks file and the MCP entry:

- **Install:** `codex plugin marketplace add beydemirfurkan/todox`, then
  `codex plugin add todox@todox`.
- **Token:** the `login` above, or `TODOX_TOKEN` in your environment; Codex
  plugins cannot prompt.
- **MCP:** the stdio server from the release tarball (`codex-mcp.json`), so
  files are hashed and git is observed locally.
- **Hooks:** `hooks/codex-hooks.json` -- SessionStart, PostToolUse
  (`apply_patch` and the todox task tools), UserPromptSubmit, Stop.
- **Not there:** PreCompact. Codex ignores a PreCompact hook's text.

Codex runs a plugin's hooks only after you review and trust them.

Checked on 2026-11-22 with Codex 0.171.0, live, in a throwaway `CODEX_HOME`:
the marketplace adds, the plugin installs, `codex mcp list` shows the stdio
entry with `TODOX_TOKEN`/`TODOX_URL` passed through, the skill reaches the
prompt, and SessionStart and UserPromptSubmit fire. In a registered checkout
the digest was injected; in an unregistered one, the checkout's `repo_url`.

What it adds:

- **MCP server** — `https://todox.dev/api/mcp`, signed in through the browser. Self-hosting?
  Edit `.mcp.json`'s `url`, or use `pnpm install:mcp claude-code --url …` from a
  clone instead of this plugin.
- **Skill `todox`** — the same text the server sends at `initialize`, loaded by
  Claude Code when a session starts, when something worth keeping comes up and
  when a session is ending. Generated from `mcp/tools.ts` by `pnpm plugin:sync`;
  `plugin.test.ts` fails when it drifts.
- **SessionStart hook** — the project's briefing as a digest (under Claude
  Code's 10,000-character limit for hook context), fetched with the saved token
  before the MCP connection is even up, and fetched again after `/compact`, which
  is where a long session forgets what it read at the start. It never registers
  a project: in a directory todox does not know yet, or with no token, todox
  unreachable or no `node` on the machine, it falls back to one sentence — read
  the log first, and before finishing call `session_status` and write up what
  it names. It also hashes the files linked to the project's open tasks, here
  where the code is, and reports them: the hosted server has no copy of the
  repository, so this is what lets todox say a note describes code that has
  since changed. Any that did are listed under the briefing.

The hooks are command hooks: one node script with no dependencies
(`hooks/todox-hook.mjs`, generated from `mcp/hook/` by `pnpm plugin:sync`), no
model call, nothing sent anywhere but todox's own `/api/rpc`, and every call
marked as a hook's so the server does not count it as the agent's. Every
failure exits 0 and leaves a line in `hook.log` under the plugin's data
directory, never in the session. `TODOX_HOOKS=off` turns them all off;
`TODOX_URL` points them at another server when `.mcp.json`'s `url` was
overwritten by an update.

- **Stop hook** — asks for the handoff, **once per session**, and only for
  tasks this session itself created or wrote on that are still `doing` or have
  changed since their last handoff — asked of the server with `session_status`,
  not guessed. The turn is stopped with the exact calls to make and "if the
  developer asked to stop now, say so and stop." A session that only read is
  never stopped. One that edited files without touching any todox task gets a
  single message to you, not a stop: a typo fix owes no task, and a hook that
  blocks every quick fix makes capture more expensive, which is the trade-off
  this project weighs hardest. `TODOX_STOP=strict` makes that a stop too;
  `TODOX_STOP=off` turns the Stop hook off; "no-handoff" or "todox off" in a
  prompt turns it off for that session.

- **PreCompact hook** — compaction is where a long session loses the detail
  its handoff would have been written from. Claude Code reads this hook's
  output as instructions for the compaction summary, so it names the tasks
  this session touched that still owe a write-up (the same `session_status`
  question the Stop hook asks), asks the summary to keep each one's status,
  decisions, failed approaches and next step, and to carry the instruction to
  write them up right after compaction. It never blocks a compaction, says
  nothing for a session that is written up or only read, and honours the same
  `TODOX_STOP=off` and "no-handoff".

- **SessionEnd hook** (Claude Code) and the Stop hook also record what git did
  during the session — branch, commit ids and counts, up to three commit
  subjects — as an *observation*: evidence the next briefing shows in its own
  section, never an entry, and gone after two weeks unless an agent writes it
  up. Only when git changed since the last one sent; `TODOX_OBSERVE=off` turns
  it off. `docs/mcp.md` lists exactly what is sent.

An earlier version of this README argued against a Stop hook: a prompt hook at
stop sees only the last message, so it blocks every chat or none, and an agent
hook that reads the transcript is a model call on every stop. Both are true and
neither is what this is. A command hook is a plain process: a `PostToolUse`
hook appends one line per edit or todox call to a file under the plugin's data
directory, and at stop the question "did this session leave its own tasks
unwritten?" is one RPC, with no transcript and no model.

From a clone, without installing: `claude --plugin-dir ./plugin`.
