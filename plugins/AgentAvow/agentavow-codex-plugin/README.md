# AgentAvow Trust

AgentAvow checks MCP servers, packages and skills before your AI agent connects to them. You get a clear answer (Safe to connect, Review before you connect or Do not connect), the reason, and two scores: trust and adoption.

The plugin runs those checks automatically, for MCP servers and the skills they ship and
for your packages, before Claude uses them.

**What you'll see.** Install the plugin and start a session. Claude's first reply opens with
one line, for example: "AgentAvow pre-check: checked 8 MCP servers: 5 Safe to connect, 2
Review before you connect, 1 Do not connect (needs attention: 'example-server' Do not
connect · one critical finding: eval of input). Dependencies: checked 12 of 38 · 11 Safe to
connect, 1 Review before you connect (needs attention: 'left-pad' Review before you connect
· the maintainer has deprecated this package)." Every line leads with one of three
answers (**Safe to connect**, **Review before you connect** or **Do not connect**) and
the one reason behind it, then the 0–100 score; a Certified tool reads
"Safe to connect · Certified". Ask for the pre-check and you get one such line per server
and per dependency, with its report link. From then on, a server you add with `claude mcp
add` is checked before it is added. On Do not connect, Claude Code asks before you install
it, and stops calls to a server that's already connected, unless you allow that server.
"Review before you connect" just tells you. Dependencies are read from the session's folder (the `cwd` Claude Code hands the hook). In Claude Desktop's Code tab, which starts in a scratch workspace, move into the project and type `/clear`: the hook runs again for that folder.

The servers your other plugins bring are checked too. In a folder with nothing of its own
(no project, or your home folder), the hook says once a day what your own servers read,
for example "AgentAvow: your 3 tools are fine: all Safe to connect." If that line
changes during the day (say you add a server that reads Do not connect), it is shown
again. A connected server that reads Do not connect is never left out: when a session
start reports something else, its line ends "Still connected: '<name>' Do not connect ·
<reason>", and in a project folder where nothing is new that line is shown on its own,
once a day.

AgentAvow scans an MCP server, a package, or a GitHub repo and returns one of three
answers with its reason, then two scores underneath: a 0–100 trust score with the
findings behind it, and an adoption score built from real usage (downloads, stars,
installs). Every result is signed (Ed25519) and anyone can verify it offline, so you do
not have to take AgentAvow's word for it.

Scanning is free and needs no account.

**If you used 0.1.0 to 0.1.90 and an MCP server in your config was started from a package
address with a token or login in it, change that token:
[the notice](https://github.com/AgentAvow/AgentAvow/security/advisories/GHSA-gcph-vg44-fwf8)
says what happened and what to do.**

**Cost to Claude:** zero tokens per check (the hooks run as scripts on your machine, and Safe to connect says nothing), and under 1,000 tokens a session for the connector's tool names and instructions, the command and the skill. Run `/context` with the plugin on and off to see it.

## What the plugin adds

| Component | What it does | Where it runs |
| --- | --- | --- |
| MCP connector | The AgentAvow tools: `scan_mcp_server`, `scan_package`, `scan_repo`, and identity lookups. All read-only, no sign-in. | Chat, Cowork, Claude Code |
| Scan command | Ask in plain words ("scan npm chalk", "is this MCP server safe?"), or use the command: `/agentavow-trust:scan npm chalk`, `/agentavow-trust:scan owner/repo`, `/agentavow-trust:scan https://mcp.example.com/mcp`. Claude Code puts the plugin's name in front of plugin commands, so a plain `/scan` is not found. | Chat, Cowork, Claude Code |
| `scan-before-connect` skill | When you ask Claude to add an MCP server or install a package you name, Claude scans it first and tells you the answer before it goes ahead. | Chat, Cowork, Claude Code |
| Install-time hook | When a server is about to be added (`claude mcp add …`, or a write to `.mcp.json`), checks it first. "Do not connect": Claude Code asks you, with the answer as the reason. Anything else (Safe to connect; Review before you connect; not scannable): a one-line answer and the add proceeds. When AgentAvow is busy or still checking, one line says "not checked yet", the add proceeds, and the answer shows at the next session start (since 0.1.94). Never denies. | Claude Code, Cowork |
| Package installs | When Claude runs `npm`/`pnpm`/`yarn`/`bun` add or install, `pip`/`python -m pip` install, `uv add`, `uv pip install`, `pipx install` or `poetry add` with named packages (up to 5 per command; with more, it asks first and names the ones it did not check; an install command over 100 KB asks too), each is checked against its stored answer. Safe to connect: silent, unless part of the package could not be read (a file past the read cap or past the unpack budget), which gets one quiet note. Deprecated by its maintainer: a one-line note that it is deprecated (not a security finding). Review before you connect: a one-line note and the install proceeds; when the only reason is too little code to check (fewer than 8 files read), or code that ships as a few large bundled files not read in full, the note is a quiet ℹ️ line that says so. Do not connect: Claude Code asks you first. Lockfile installs (`npm install`, `npm ci`, `uv sync`), requirements files, local paths and repository or URL installs are left alone, and so is text that only names an install, such as a README being written or a quoted commit message (since 0.1.89; a script that is written and run directly in the same command is still checked; one that another program starts, or that runs later, such as a git hook, is not); a package AgentAvow could not check (not found, not scannable, or the service is busy) gets a one-line "not checked" note. A package nobody has checked before is checked while the command waits, up to about 14 seconds; if there is no answer by then, Claude Code asks you, and the same command a minute or two later usually has one. If AgentAvow can't be reached, the install goes ahead, often without a note. The next session start mentions once how many installs were checked. Turn it off with `AGENTAVOW_INSTALL_CHECKS=off`. | Claude Code, Cowork |
| Packages run without installing | When Claude runs `npx`, `npm exec`, `pnpm dlx`, `yarn dlx`, `bunx`, `uvx`, `uv tool run` or `pipx run`, the package is checked before it is downloaded and started (up to 5 lookups per command; if there are more, a line names the rest). Do not connect: Claude Code asks first, and once it has run and finished, your yes holds for the rest of the session: for that version if the command names one, else for the package. Review before you connect: one line, once a session, and the command runs. Safe to connect: silent. For `npx`, `npm exec` and `bunx`, a package your project has installed or depends on is not looked up, unless the command asks for a version the installed one doesn't match, or for a tag like `@latest`. For `uvx`, that goes for a tool you installed with uv. `pnpm dlx`, `yarn dlx` and `pipx run` always download, so those are always looked up. Not looked up either is a folder, a file, a repository or URL, or a package your settings take from another registry. If there is no answer within about 1.5 seconds, the command runs, one line a session says so, and the check goes on in the background. When AgentAvow is busy, the plugin waits until it may ask again. `npm create` and `npm init` are not checked yet. Turn it off, together with the install checks, with `AGENTAVOW_INSTALL_CHECKS=off`. Since 0.1.94. | Claude Code, Cowork |
| Exposed Vite dev server | When Claude is about to start Vite's dev or preview server open to the network (`vite --host`, a `dev`/`start`/`serve`/`preview` script that runs it that way, or `server.host` set to every interface in `vite.config.*`; loopback hosts are left alone, and `cd` within the command is followed), the installed vite's stored answer is read (the same package request as install checks, without the adoption lookup). If that version has an advisory CISA lists as actively exploited, a one-line warning says so. Warn-only: the command goes ahead. Off with `AGENTAVOW_INSTALL_CHECKS=off`. Since 0.1.72. | Claude Code, Cowork |
| SessionStart hook | At the start of a session, checks each MCP server this session can use (user scope, this project, and the servers your installed plugins bring) that it has not seen before, and the project's direct dependencies: package.json `dependencies` (or `devDependencies` when there are none), requirements.txt, pyproject `[project].dependencies`, and Cargo.toml `[dependencies]` (Rust crates). In a workspace root with no manifest of its own, it reads the manifests one folder down (up to 5 sub-projects; never in your home folder). Up to 8 dependencies per start, re-checked only when the declared version changes; `AGENTAVOW_PRECHECK_DEPS=off` turns the dependency pass off. A server whose check has no answer within the start's time limit (a first scan can take a minute or more) is named as still being checked and asked about again at the next start until its answer shows (at most 5 starts or 24 hours; then it is reported once as "not checked: check timed out" and checked again in a week). When AgentAvow is busy, the check stops, says so in one sentence, and goes on at a later start; that never counts against a server. A server that a version before 0.1.93 left as timed out is asked about once more. Servers for other projects are counted and checked when you open them. Claude opens its first reply with a one-line summary (how many read Safe to connect, Review before you connect and Do not connect, and the one needing attention), and keeps one line per server and dependency for when you ask. Dependencies are already installed: their answer is advice, never a stop. | Claude Code, Cowork |
| PreToolUse gate | Before each MCP tool call, checks the answer on file for that server. Stops a call to a server whose answer is "Do not connect" (and, as before, one in the blocked tier), unless you allowed that one server; asks before a tool whose definition changed since it was scanned. "Review before you connect" never prompts. | Claude Code, Cowork |
| Skills an MCP server ships | MCP servers can ship skills (Skills over MCP, named `<server>:<skill>`). The session-start line for a server that is not Safe to connect, or whose skills have a finding, says how many skills it ships and the top finding in them. Before Claude loads one of those skills, the gate checks the server's signed answer on file, exactly as it does for the server's tools (no verified answer on file asks): a server that reads Do not connect is already connected, so its skills are stopped too (unless you allowed that server), and Safe to connect and Review before you connect load as usual. If the server's skills changed since AgentAvow checked them ("this server's skills changed since it was checked"), it asks before the skill loads: when the signed answer saw no skills and one is now called, or when AgentAvow's current signed scan of the server shows a different skill manifest than the one on file. The gate never connects to the server for this; it asks AgentAvow's scan API, and if that can't be reached the skill loads as usual. Your own skills, project skills and plugin skills are never gated. A skill you type yourself as `/<server>:<skill>` loads without a tool call, so the gate does not see it. | Claude Code |

When a server, package or dependency is pinned to an exact version (`npx -y <name>@1.2.3`,
`npm install <name>@1.2.3`, `pip install <name>==1.2.3`, `uvx <name>@1.2.3`, `uvx --from
<name>==1.2.3 …`, or an exact version in package.json or requirements.txt), the hooks check
that version. A range or a tag (`^1.2`, `>=1`, `latest`, `next`) is checked at the
latest version.

The session-start hook and the skill warn; a low score adds context and you decide.
The gate is the one part that can stop a call, and by default only for a server whose
answer is "Do not connect" (a critical finding, a planted credential leaving the sandbox,
a known-malicious package) or whose score is in the blocked tier (0 to 10 out of 100). A
changed definition asks; it never denies.

### Python for the hooks

The hooks start through a small `sh` launcher (`scripts/run_hook.sh`) that uses the first
working Python 3.9 or newer it finds: first in fixed system places (such as
`/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin`), then `python3`, `python` and
`py -3` (Windows) on your `PATH`, always run by full path. Since 0.1.73 a Python found on
`PATH` is used only when its real path is under your home folder, `/opt/homebrew`,
`/usr/local`, `/usr`, `/nix/store` or `/home/linuxbrew/.linuxbrew` (on Windows also the
Windows and Program Files folders); pyenv shims are skipped and pyenv's own installs in
`~/.pyenv/versions` are tried instead. Python runs with `-E -s`, so `PYTHON*` variables
and your user site-packages are not loaded into the hooks. If none works, the hook prints
one line to its error output ("AgentAvow couldn't find Python 3.9+, so its checks are
off.", shown where the app shows hook errors) and the session carries on. Install Python
3.9 or newer (for example from python.org or your package manager) to turn the checks on.

## Per-call gate

`scripts/agentavow_pretool_gate.py` runs before each MCP tool call (tool names look
like `mcp__<server>__<tool>`). It reads the answer the session-start hook stored for
that server and:

- **denies** the call when the server's answer is "Do not connect", or its score is in
  the `blocked` tier, unless you allowed that server (below). The reason leads with the
  answer, gives the score and the report link, and says how to allow that one server.
- **asks** before a tool on a remote server whose definition no longer matches the one
  AgentAvow checked, or that the check never saw. The gate fetches `tools/list` from the
  server itself, at most once per server per 15 minutes, and works out each tool's digest
  again and compares it with the one the signed attestation carries. That is done offline, with no call to
  AgentAvow. A server whose definitions changed is checked again at your next session
  start. Since 0.1.91, in Claude Code, it asks once per session for each changed or new
  definition: say yes and that tool runs until its definition changes again. Changed
  skills are asked about in the same way. Say no and nothing runs without another yes.
- **asks** before a tool on a server the session-start hook checks when no verified
  answer is on file for it, unless that is only because AgentAvow is busy (next point): it
  is treated as not yet checked. Since 0.1.90,
  in Claude Code, one yes holds for the rest of the session: once the session's log shows
  that a call you were asked about has run, that server's later calls run, with one quiet
  note. Calls Claude makes at the same moment are one question: the others are stopped
  with a note to make them again once you have answered. Say no and the next call asks
  again; so does a call made more than 10 seconds into a question that is still open, and
  a server whose address changed. Meanwhile AgentAvow checks the server in
  the background, without holding the call up, and one line tells you the answer when it
  is in. A lost, empty or unreadable answers file doesn't bring the question back. Where
  the gate can't tell what you said, it asks before each call until the answer is in: in
  Grok Build and Gemini CLI, without a session ID or a readable log, or when it can't
  save that it asked. In Codex, which can't ask, each call is stopped until then. Since
  0.1.91 this covers the servers your other plugins bring too, in Claude Code: one that is
  not checked yet is asked about once per session. A plugin's server that is never checked
  (local, a script, AgentAvow's own) is never asked about, unless it read Do not connect
  before its config changed to that. And before it asks about a server, the gate looks for
  an answer: one on file for the same address under another name, then the one AgentAvow has
  stored, waited for up to 2 seconds. A server with an answer needs no question. Some
  addresses are never sent to AgentAvow (see "It does not send"), so no answer will come.
  For those, in Claude Code, the gate says why and asks once: your yes holds for good, for
  that server at that exact address. AgentAvow keeps only a fingerprint of the address. A
  no is never kept as a yes, a changed address asks again, and a "Do not connect" for that
  address always wins.
- **runs, with one quiet line per session,** a tool on a server with no answer when
  AgentAvow itself is the reason: it failed, it was connected to in good time and then
  didn't answer within the two seconds, or it is still checking and has no earlier "Do not
  connect" for that server. The line says the server isn't checked yet, or was last checked
  over 30 days ago. The check goes on in the background, and once "Do not connect" is in,
  calls are stopped. Since 0.1.95, in every app the plugin runs in: in Codex the call runs
  instead of being stopped. It still asks
  (in Codex, stops) when something on this machine speaks against the server: an answer
  that doesn't verify, a "Do not connect" of any age for anything on that server's host or
  for another release of that package, a changed definition or address, or an answers file
  or record of refusals that is missing. It also asks without a session ID, when you were
  already asked about that server this session, and when AgentAvow can't check it or can't
  say what it answered before (so for a package pinned to one release, while that is still
  being checked). And it asks when AgentAvow says there were too many requests, or
  can't be reached in good time: then the cause may be on this side. For the same reason a
  slow answer through a proxy asks, and so does every missing answer while `SSL_CERT_FILE` or `SSL_CERT_DIR` is set.
- **allows** everything else: a server AgentAvow could not check at this session start
  (the service was unreachable or still scanning, or the server could not be read; a
  one-line note says so), a stdio server (there is no served definition to re-fetch, so only its
  answer applies), any network error or timeout, any definition the gate cannot
  canonicalize.

Since 0.1.71 the gate never asks about the plugin's own AgentAvow tools
(`mcp__plugin_agentavow-trust_agentavow__...`) because of another server's answer, such
as a server you named `agentavow` whose answer could not be verified. Any server you
configured yourself, whatever its name or host, is gated as before.

Since 0.1.49 each stored answer keeps the scan service's signed attestation (EdDSA,
the key published at `https://agentgraph.co/.well-known/jwks.json`), and the hooks
verify it offline, against a public key that ships with the plugin, before they use
the answer. The answer, score, tier, tool digests and skill manifest digest are read from the
signed payload, which also names the server or package it checked. The skill gate
reads the same signed answer as the tool gate, so a server's skills never load while
its tools are stopped. An answer that cannot be verified
(none stored, no signature, or signed for something else) is treated as not yet checked:
the session start and the install check both look at it again, and the gate asks. Answers stored
by earlier versions carry no signature, so each is checked once more at the first session
start after the update.

Answers older than 30 days are re-checked: the gate does not rely on them and asks, as
for a server that is not yet checked, until it has a new answer. That holds offline too.

When the session start cannot check a server, it leaves a placeholder in
place of an answer. The gate allows the server's tools and skills (with the one-line note) only while
that placeholder looks like one the session start has just written: recent, not dated
in the future, for the URL the config names, carrying a valid local MAC (below), and
never in place of a "Do not connect" answer. Any other placeholder is treated as not
yet checked: the gate asks and the next session start checks the server.

A verified "Do not connect" is remembered across sessions, in
`~/.cache/agentavow/gate-denied.json` beside the stored answers. A server on that
list keeps being refused, whatever later replaces its answer (a placeholder, or nothing),
until a newer verified answer for the same server says otherwise; the session start
checks it again rather than trusting a placeholder. Since 0.1.91 that holds for servers run
from a package too, which asked on every call before. Your own allow line still allows it.
Entries fall away after 30 days with no verified "Do not connect" seen. Deleting both
that file and the stored answer makes the gate ask, never allow silently: a "Do not
connect" also cancels any earlier yes to that server, in every session. A server
the session start checks with no answer or placeholder on file at all asks too, for
its tools and its skills alike.

Since 0.1.50 the placeholders and that file are checked too. Each placeholder, each
entry in `gate-denied.json` and the file as a whole carry a MAC (HMAC-SHA256) made with
the local allow key. A placeholder whose MAC does not verify is not yet checked. An
entry whose MAC does not verify keeps refusing its server until AgentAvow checks it
again. While a placeholder is on file and `gate-denied.json` is missing, unreadable or
fails its MAC, or holds an entry for that server dated more than 30 days back or in
the future, the gate asks, and the next session start checks the server again rather
than trusting the placeholder; it then rewrites the file. After updating from 0.1.49,
placeholders written before the update are checked once more, and remembered servers
keep being refused until their next verified answer, which rewrites them with a MAC.

What the check protects against: edits to the stored answers, the placeholders and the
remembered refusals by the agent, and corruption. It raises the bar for the agent's
own tool calls; it does not protect against other software running on this machine as
you, which can also read the allow key.

It fails open when AgentAvow cannot be reached. It stops within 8 seconds, and if
anything goes wrong it allows the call and says nothing.

### Allow a server you have reviewed

If you have looked at a server that reads "Do not connect" and want to use it anyway,
add one line for it to `~/.cache/agentavow/allowed-servers.txt` (create the file if it
is not there). When the gate stops the server, it shows you (not Claude) the exact line:
the server's name, the URL or package its answer is for, and a confirmation code. For
example:

```
example-server https://mcp.example.com/mcp K7Q2M-9XA3B
```

- The code is what makes the line yours. It is shown only to you, in the gate's notice;
  Claude's copy of the refusal never carries it, and a line without your code allows
  nothing. Don't paste the code into the chat. Since 0.1.91 each refusal shows a new
  random code, those of the last 7 days keep working, and AgentAvow keeps only a slow
  one-way fingerprint of each in `~/.cache/agentavow/allow-codes`, so its files hold no
  usable code. Lines from before 0.1.91 stop working once: the next refusal says so and
  shows the line to replace yours with. Deleting `~/.cache/agentavow/allow.key` turns
  every allow line off.
- It allows that one server only. There are no patterns and no "allow everything": a
  line that is not exactly `<name> <checked URL or package> <code>` allows nothing. A
  line written for 0.1.37 (without a code) no longer counts; the next refusal shows the
  new line.
- It is tied to what was checked. If the server's config later points at a different URL
  or package, the old line no longer matches and the gate stops calls again.
- Since 0.1.91, the first time a new line lets a call through, Claude Code asks you once
  whether you added it. Say yes and that line is never asked about again; say no and it
  stops working.
- A changed tool definition still asks (once per session in Claude Code), allowed or not.
- Each session shows one note when an allowed server's tools run.
- Lines starting with `#` are comments. Delete a line to stop allowing that server.
- If you can't see the gate's notice (the VS Code extension may not show it), print the
  line yourself in your own terminal. The refusal gives the exact command for your
  install; it looks like this:

  ```
  python3 ~/.claude/plugins/.../scripts/agentavow_pretool_gate.py --allow-line example-server
  ```

  It prints the line only when it runs in a real terminal (its input and its output
  both a terminal). Run from Claude's Bash tool, a pipe or a file, it refuses and
  prints no code. A name with no answer
  on file is an error; use the name from the refusal.
- As a second check, AgentAvow asks you before Claude reads that key or changes a file in
  `~/.cache/agentavow` or `~/.config/agentavow` in one of the common ways: an edit, or a
  shell command that writes, moves or deletes there. Reading the answers or your settings
  doesn't ask, and neither does text that only mentions them or a listing (`ls`, `stat`).
- Since 0.1.88 a command that is hard to read never asks. Earlier versions asked about
  commands they could not follow, which interrupted ordinary work.
- This catches the plain case. It is not a lock against software running as you. For a
  hard limit, use your app's sandbox or a separate account.
- The gate applies the same rule to MCP tool calls. Since 0.1.90 a message, an issue or a
  search that only mentions the folders doesn't ask.

Settings, all optional, read from the environment and never sent anywhere.

**Since 0.1.73, set these in your own settings file.** Put the setting in one of:

- the `"env"` block of `~/.claude/settings.json` (your user settings, not a project's), or
- the file `~/.config/agentavow/config`, one `NAME=value` per line (`#` starts a
  comment). This file works on its own, with nothing in the environment, and is the place
  to use for Codex, Grok Build or Gemini CLI.

A value that turns protection off or weakens it counts only from there. Set anywhere else
(a project's `.claude/settings.json` or `.claude/settings.local.json`, or a variable only
exported in a shell), it is ignored and protection stays on. These are
`AGENTAVOW_GATE=off`, `AGENTAVOW_GATE_DENY_BELOW` set to `off` or a number below 11,
`AGENTAVOW_GATE_RECHECK_SECONDS` above 900, `AGENTAVOW_GATE_SIGNIN=on`,
`AGENTAVOW_INSTALL_CHECKS=off`, `AGENTAVOW_PRECHECK_DEPS=off` and `AGENTAVOW_HOST` (any
value). A value that keeps or raises protection (a higher `AGENTAVOW_GATE_DENY_BELOW`, a
shorter recheck) counts from anywhere. When your own settings and the environment both
set one, the stricter of the two is used. `~` here is your account's home folder as the
system records it, not `$HOME`; if the system can't say (no user entry), nothing in these
files can turn protection off. Each session start says in one line when such a setting
is in use ("AgentAvow: Do not connect blocking is off or lowered (...), from your own
settings.") or was ignored ("AgentAvow ignored a setting that would turn off or weaken
protection ..."). `AGENTAVOW_ANON_ID=off` only turns the install ID off and counts from
anywhere. A `CODEX_HOME` in that config file is also trusted when the hooks work out
whether they run in Codex.

- `AGENTAVOW_GATE_DENY_BELOW` (default: deny on "Do not connect" and the `blocked`
  tier). A number such as `51` also denies any server scored below it. A tier name
  (`restricted`, `minimal`, `standard`, `trusted`, `verified`) also denies anything
  below that tier's floor. `off` never denies, not even on "Do not connect"; a changed
  definition still asks.
- `AGENTAVOW_GATE_RECHECK_SECONDS` (default `900`). How often a remote server's
  `tools/list` is re-fetched to check for a changed definition, and how often
  AgentAvow's current scan is asked about a server's skills.
- `AGENTAVOW_GATE_SIGNIN` (default `off`). `on` also re-checks the definitions of
  servers that need sign-in, sending the `Authorization` header from your MCP config to
  that server only. Off, no header is read or sent (since 0.1.73).
- `AGENTAVOW_GATE=off` turns the gate off. Uninstalling the plugin removes it.

## Install and keep it updated

In Claude Code:

```
/plugin marketplace add AgentAvow/AgentAvow
/plugin install agentavow-trust@agentavow
```

Then turn on auto-update, so fixes reach you: run `/plugin`, open the **Marketplaces**
tab, select `agentavow` and turn auto-update on. Claude Code auto-updates only Anthropic's
own marketplaces by default; a marketplace like this one stays off until you turn it on.
To update by hand, run `claude plugin update agentavow-trust@agentavow` in a terminal (or
pick the plugin on the **Installed** tab in `/plugin` and choose **Update now**), then
start a new session or run `/reload-plugins`. Restart open sessions after updating. Steps from
[Claude Code's docs](https://code.claude.com/docs/en/discover-plugins#keep-plugins-updated).

Since 0.1.64, an install that is behind says so once a day at session start, for
example: "AgentAvow 0.1.45 is out of date (latest 0.1.95). Run claude plugin update
agentavow-trust@agentavow in a terminal, or turn on auto-update in /plugin →
Marketplaces → agentavow." It learns the latest version from the answer to the
once-a-day active request (see below), so `AGENTAVOW_ANON_ID=off` turns it off too.

To uninstall, run `claude plugin uninstall agentavow-trust@agentavow` in a terminal. The
hooks and the connector go with it. The folder `~/.cache/agentavow` stays: it holds the
stored answers, your install ID and the servers you allowed. Delete it if you don't plan to
install the plugin again.

## Try it

Ask Claude to "scan npm chalk", or run:

```
/agentavow-trust:scan npm chalk
```

Then add an MCP server and start a new session. The hook reports a line such as:

```
⚠️ MCP 'example' (https://mcp.example.com/mcp): Review before you connect · one high finding: shell command built from user input · AgentAvow 66/100 · adoption n/a (hosted server).
```

Every line that shows the trust score shows the adoption score beside it (real use:
downloads, dependents or stars; since 0.1.69 with the count behind it, such as
"adoption 44/100 (609.8k downloads/wk)"; "new" only when there is no public count yet,
"n/a" for a remote server). Since 0.1.66, a Review before you connect or Do not connect answer for
a tool you can watch (a remote MCP server, an npm, PyPI or Docker package) adds one
line, at most once per tool per day on your machine:

```
Get an email if this tool changes or its answer moves: Watch it → https://agentavow.com/check/mcp?endpoint=…&watch=1&utm_source=claude-code&utm_medium=watch_line
```

The days are kept in `~/.cache/agentavow/watch-shown.json`. In Codex the link says
`utm_source=codex`, in Grok Build `utm_source=grok`.

## Works in Codex too

The same plugin runs in OpenAI's Codex (CLI and desktop app):

```
codex plugin marketplace add AgentAvow/AgentAvow
codex plugin add agentavow-trust@agentavow
```

Codex asks you to review the plugin's hooks before they run: at the next start it
shows "Hooks need review"; pick "Trust all and continue" (or use `/hooks`). It asks
again after each plugin update. Until you trust them, only the connector and the
skill work, and `codex exec` skips untrusted hooks without a word.

In Codex the session-start check reads the servers in `~/.codex/config.toml` (and a
trusted project's `.codex/config.toml`), and the install check watches
`codex mcp add <name> --url <url>`, `codex mcp add <name> -- <command>` and the package
installs listed above. Codex hooks cannot ask, so where Claude Code asks, Codex stops
the step and says why, with the report and how to go ahead anyway (run it yourself in
your own terminal outside Codex, or switch AgentAvow's hooks off in `/hooks`). Review
before you connect is still a one-line note. The same goes for a package that `npx`, `uvx`
and the like start: one that reads Do not connect is stopped, with the reason, and every
other command runs.

## Works in Grok Build too

Grok Build (xAI) loads this plugin's hooks as they are:

```
grok plugin marketplace add AgentAvow/AgentAvow
grok plugin install agentavow-trust --trust
```

There the session-start check reads the servers in `~/.grok/config.toml` (`$GROK_HOME`)
and each project `.grok/config.toml`, then the Claude Code config Grok Build also loads.
The install check watches `grok mcp add` (and `claude mcp add`), writes to
`.grok/config.toml` or `.mcp.json`, and the package installs listed above. Grok Build
can ask, so the answers are the ones Claude Code gives: Do not connect stops the call,
with the report and the per-server allow line (shown only to you), and a changed tool
definition asks first. To switch the hooks off for a session, open `/hooks`, select
them and press Space. Grok Build has no Skill tool, so the skill gate does not run there.
For a package that `npx`, `uvx` and the like start, Grok Build asks on Do not connect as
Claude Code does. It doesn't tell the plugin what you answered, so it asks again the next
time the same command runs.

## Gemini CLI

Gemini CLI does not load this plugin, but the AgentAvow extension for it carries copies
of these same three hook scripts (since 0.1.68):

```
gemini extensions install https://github.com/AgentAvow/agentavow-gemini
```

There the session-start check reads the `mcpServers` in `~/.gemini/settings.json`, the
project's `.gemini/settings.json`, Gemini's system settings and the extensions enabled
for the folder (Gemini CLI does not load Claude Code's config). The install check
watches `gemini mcp add` (and `claude mcp add`), writes to `.gemini/settings.json` or
`.mcp.json`, and the package installs listed above. A `gemini mcp add` it can't read as
one server asks first. `gemini extensions install` is not checked when it runs: the new
extension's servers are checked at the next session start. The gate runs before every
MCP tool call. Gemini CLI can ask, so the answers are the ones Claude
Code gives: Do not connect stops the call, with the report and the per-server allow line
(shown only to you), and a changed tool definition asks first. To switch the gate off,
run `/hooks disable agentavow-gate`. In Gemini CLI the watch link says
`utm_source=gemini`. For a package that `npx`, `uvx` and the like start, Gemini CLI asks on
Do not connect each time the command runs, as Grok Build does.

## The sandbox result in the line

AgentAvow runs every npm and PyPI package it checks in an isolated gVisor sandbox on its own
servers (automatically, on the first scan; results are kept for a day). The hook's line
includes that result in one clause when it exists:

- `sandbox: called 9 tools, network only api.example.com`: the server started, its tools
  were called with synthetic inputs, and these are the hosts it reached (package
  registries left out).
- `sandbox: CAUGHT a read-only tool writing files (high)`: the run observed a behavior
  worth reviewing; a planted credential leaving the sandbox is always listed first.
- `sandbox: not started (needs a database URL)`: the server needs a credential or a
  startup argument the sandbox does not have, so its tools were not called. This is not
  a finding.
- `sandbox: running now, results in about a minute`: the first run is still in progress.
  The answer is provisional until it lands ("…; sandbox still running") and may move to
  "Review before you connect".

The hook makes no extra request for it and nothing from your machine is run in the
sandbox. The `/agentavow-trust:scan` command and the scan-before-connect skill report the full sandbox
observation (tools called, network, file writes, credentials) as its own section.

## What the hook reads and what leaves your machine

What leaves your machine: the server URL or package name being checked. The
session-start and install checks also include a random install ID (made on this machine,
not tied to you, your account or your files) with their requests to AgentAvow, plus one
daily ping with the plugin version and app type (desktop, CLI, SDK or cloud) and nothing
about your tools or code. It is used only to count active installs and how often checks
fail per install. The per-call gate never sends it. To turn both off, set `AGENTAVOW_ANON_ID=off` in the environment Claude Code runs in (for
example `export AGENTAVOW_ANON_ID=off` in your shell profile): the ID file is not made,
the header is not sent and the daily request is skipped. The checks work the same
without it. The first session start after you install the plugin shows one line saying
this, once, whatever else it reports (not shown when the install ID is off).

The gate never reads or sends any header from your MCP config unless you turn on
`AGENTAVOW_GATE_SIGNIN=on` (see "The gate reads" below).

The hooks are three Python scripts, `scripts/agentavow_precheck.py` (session start),
`scripts/agentavow_pre_install.py` (install time) and `scripts/agentavow_pretool_gate.py`
(per call), started by the `scripts/run_hook.sh` launcher. They use only the standard
library and you can read all of them.

**The session-start hook reads**, looking only for `mcpServers` entries:
`~/.claude.json`, `.mcp.json` and `.claude/settings.json` in the current folder (since
0.1.73 not `.claude/settings.local.json`), and the plugins Claude Code has
installed for you: `~/.claude/plugins/installed_plugins.json`, the `enabledPlugins` list
in `~/.claude/settings.json` (a plugin you switched off is skipped), and each installed or
account-synced plugin's `.claude-plugin/plugin.json` and `.mcp.json`. From each server
entry it takes the server URL, or the launcher command and package name. It does not use
headers, environment values, tokens, or any other part of those files. For dependencies
it reads `package.json`, `requirements.txt`, `pyproject.toml` and `Cargo.toml` in the
current folder, or one folder down in a workspace root with none of its own.

**It sends** one HTTPS request per new server or dependency to
`https://agentavow.com/api/v1/public/scan`, containing either:

- the server URL reduced to scheme, host, and path (any `user:password@` part, query
  string, and fragment are removed first), or
- a package name and its registry (npm, PyPI or crates.io).

For a package that a command runs without installing it (since 0.1.94), the request holds
the package name, the registry and the version if the command names an exact one. The
command itself, its options, its addresses and your file and folder names stay on your
computer. To see whether the package is installed already or comes from another registry,
the plugin reads, in the folder of the command and the folders above it: `node_modules`,
`package.json`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `bun.lock`,
`pyproject.toml`, `uv.toml`, `.npmrc`, `.yarnrc`, `.yarnrc.yml` and `bunfig.toml`. It also
reads your own npm, uv and pip settings, including those in the environment, and looks at
which tools npm and uv have installed on your computer. Nothing from these files or settings
is sent. When an option can't be read for certain, nothing is looked up. When the command
goes to a folder the plugin can't tell (`cd "$DIR"`), it can't see whether the package is
installed there or comes from another registry. It then looks up only names without a scope
(`@scope/`), and speaks only if the answer is Do not connect. If there is no stored
answer in time, a second request for the same package runs in the background, with the
adoption request beside it, so the answer is there the next time.

For a package it also asks `https://agentavow.com/api/v1/public/scan/adoption` for the
adoption score, with the same package name and registry and nothing else (since 0.1.66;
it waits at most 3 seconds and is skipped for the rest of the run if AgentAvow doesn't
answer; since 0.1.67 it counts against the hook's time limit and is skipped when less
than 4 seconds of it are left).

Each of those requests also carries the install ID, as the `X-AgentAvow-Install`
header: a random UUID made once, with Python's `uuid.uuid4()`, and kept in
`~/.cache/agentavow/install_id` (readable only by you). Nothing about you, your
machine or your files goes into it. AgentAvow keeps only a one-way hash of it, for each
day it was seen, for 40 days, and never with your IP address. With
`AGENTAVOW_ANON_ID=off` the file is not made and the header is not sent. The
install-time hook sends the same header on its requests; the gate never sends it.

**Once a day** (the first session start of each UTC day, even when there is nothing new
to check) the session-start hook sends one more small request, a POST to
`https://agentavow.com/api/v1/public/plugin/active` with the same install ID header and
a body of `{"version": "0.1.95", "app": "desktop"}`: the plugin version and the app
type, one of `desktop`, `cli`, `sdk`, `cloud` or `other`, read from Claude Code's
`CLAUDE_CODE_ENTRYPOINT`. No tool, server, path or repo name goes in it. It lets
AgentAvow count the machines the plugin protects, including the many days the hook
answers from its cache and sends nothing else. The day it was sent is kept in the
hook's cache file so it never goes twice in a day; it waits at most 2 seconds, runs
beside the check, prints nothing, and a failure is simply skipped. `AGENTAVOW_ANON_ID=off`
turns it off too. Its answer is the same for everyone, `{"latest": "0.1.95"}`: the newest
plugin version, kept in the cache file so the hook can say when your copy is behind.

**It does not send:**

- servers at a private address, which AgentAvow doesn't look up, so they have no answer.
  On localhost, a private IP or a name used only inside a network (`.local`, `.internal`,
  `.corp`, `.home` and the like), their calls run without a question. A name that can lead
  into a network or out of it (`*.ts.net`, `*.nip.io` and the like) is asked about once: your
  yes holds for good, for that one server at that address;
- any URL whose host or path looks like it contains a secret (a UUID, a long token, a
  `name=value`). These are reported as "not scanned". A short key in a path that reads
  like an ordinary word can't be recognized, so keep keys out of server addresses;
- any URL that still holds a `${...}` placeholder (the hook never reads the environment
  to fill it in);
- servers that run a local script (`node server.js`, `python server.py`), which have
  no published package to check;
- AgentAvow's own connector;
- anything else from your machine. No file contents, environment values, or credentials.

**It writes** `~/.cache/agentavow/install_id` once (see above) and `~/.cache/agentavow/scanned.json`, so each server is scanned
once: per server, the answer, score and tier, the signed per-tool digests, the report
link, and when it was scanned. A server AgentAvow cannot read (one that needs sign-in,
for example) is reported once and retried after a week. A server still being checked
is kept as its id, since when it waits, when it was last asked about and how many times,
never as an answer. When AgentAvow is busy, the time until which the plugin waits before
it asks again (15 minutes at most) is kept there too.
Delete the file to scan
everything again. What you were asked about a package that a command runs is kept in
`~/.cache/agentavow/asked` for 7 days, like the questions about servers. To know what you
answered, the plugin reads the end of this session's log on your computer. Nothing from the
log is sent.

**The gate reads** the same config files, for the URL (or launcher command) of the one
server being called, your allow list `~/.cache/agentavow/allowed-servers.txt` and its key
if they exist, plus its own `AGENTAVOW_GATE*` settings from the
environment. **It sends** one short `initialize` + `tools/list` exchange to that
server, over the URL in your config (`user:password@` and `#fragment` removed). Since
0.1.73 it sends no header from your config by default, so a server that needs sign-in
doesn't answer and its definition is not re-checked between session starts (its answer,
and a Do not connect stop, still apply). To re-check those servers too, set
`AGENTAVOW_GATE_SIGNIN=on`: the gate then also reads that server's configured
`Authorization` header and sends it to that server only, as Claude Code itself does when
it connects. A header that still holds a `${...}` placeholder is not expanded and not
sent. The header is never written to the cache or printed, and never goes to
AgentAvow. Before a skill from a checked server loads, at most once per recheck window,
the gate sends AgentAvow one GET to its public scan API with that server's URL (the URL
the session-start check already sends) and no install ID, to read AgentAvow's current
signed scan of the server's skills. For a server with no answer on file, it asks AgentAvow
for the stored one before it asks you (since 0.1.91), and has it checked in the background,
once per session, together with this session's other servers that have no answer: the same
URLs and package names the session-start check sends, with the same exclusions and no
install ID. That it asked is kept for 7 days in `~/.cache/agentavow/asked`, and to know
whether you said yes it reads the end of Claude Code's log of the session on your machine
(a helper agent's own log for its calls). Nothing from the log is kept or sent. The gate writes the digests it last saw to the same cache file; the signed
digests are never overwritten by it. It never writes the allow list. The first time it
stops a server it creates `~/.cache/agentavow/allow.key`, a random key readable only by
you that seals the gate's own files; the key never leaves your machine. Run by
you with `--allow-line <name>`, it reads the cache file and that key (creating the key
if needed), prints one line to your terminal, and sends nothing.

The first time the hook finds nothing to scan (no MCP servers it can check and no
manifest), it shows one line saying so and how to scan a tool on demand. That line is
shown once per machine, is recorded in the same file, and makes no request. The "your N
tools are fine" line is built from the same file, once a day (again the same day only
when what it says has changed), and makes no request either.

If the network is down or anything unexpected happens, every hook prints nothing and
exits cleanly. The session-start hook cannot stop a session from starting. The gate
refuses a call only when the server's answer on file is Do not connect (or its score is
below `AGENTAVOW_GATE_DENY_BELOW`, the Blocked tier by default) and you have not allowed
that server, and asks before a tool whose definition changed since it was checked.

The MCP connector sends AgentAvow only the target you ask it to scan. Its URL carries
`?via=plugin`, which tells AgentAvow the connection came through this plugin (so we can
count plugin installs apart from connectors added by hand); it carries nothing about you
or your machine. Scan results for public tools are public.

## Privacy and support

- Privacy policy: https://agentavow.com/legal/privacy
- Install ID: the session-start and install checks include a random install ID (made on
  your machine, not tied to you), plus one daily ping with the plugin version and app
  type. It is used only to count active installs and how often checks fail per install;
  the per-call gate never sends it. Off with `AGENTAVOW_ANON_ID=off` (details in "What
  the hook reads and what leaves your machine").
- The gate sends no sign-in header from your MCP config unless you set
  `AGENTAVOW_GATE_SIGNIN=on`.
- How checking and scoring work: https://agentavow.com/docs/how-grading-works
- Verify a result yourself: https://agentavow.com/docs/verify-attestations
- Questions or problems: support@agentavow.com
- Security issues: security@agentavow.com, see `SECURITY.md`

## License

MIT. See `LICENSE.md`.
