---
name: cassette-video-edit
license: MIT
description: Edit, trim, cut, caption, retime, combine, or export video, audio, and image files through Cassette. Use this skill whenever the user asks to change, preview, or render media in the project, even if they never say "Cassette" or name a tool, for example "trim the intro off demo.mp4", "add subtitles to this clip", "make a 30-second cut", "put a title on it", "export the video". Drives the tools of the `cassette` MCP server, which the Cassette desktop app serves on this computer.
---

# Oh My Cassette

The `cassette` MCP server is the Cassette desktop app's own: the app on this computer (a Mac or
Linux) serves the tools, as the Cassette account signed in to it, and its editing agent runs a
conversation per project. The tools
change as Cassette evolves, so this skill deliberately names none of them. **The server's
instructions and each tool's description are the source of truth**: read them, and when they
disagree with anything you remember, they win.

## Rules that hold for every version

1. **Follow the server.** Which tool to call, in what order, and how to route on a result are in the
   server instructions and the tool descriptions. Route on typed fields such as `status`, never on
   prose.
2. **Relay the user's words.** When a tool takes the user's editing request, pass it exactly as the
   user wrote it: no rewriting, summarizing, translating, or expanding. The Cassette agent reads the
   project media itself.
3. **Ground every claim in a tool result.** What is on the timeline, which version it is, and where
   a link points come from the latest result, not from memory.
4. **Render only when asked.** Export or render only when the user asks to export, render, download,
   or finish.
5. **Say where the media goes.** When the user has not asked for Cassette by name in this
   conversation, tell them before the first import that the files they named go into a Cassette
   project, and go on once they agree.

## Local files

- Imports take **absolute paths** of files on this computer. Resolve a path the user gave relative to the
  workspace before you pass it; never pass `~` or a relative path.
- Only files the user named or that sit in the workspace. Never search the filesystem for media.
- Cassette imports each file where it lies, into the project's own library on this computer; nothing is
  transcoded or uploaded on this side. Long footage can take a while to process: follow the result's
  status.
- Cassette saves an export into its export folder and the result names the file. Use the path the
  result gives you; never invent one, and do not move or copy the file unless the user asks.

## Links

- Results carry `cassette://app/editor/p/…` links: the project, a conversation, a plan to review, a
  before/after comparison, an analysis to confirm. They open in the Cassette app, not in a browser.
- To show the user something, call the server's tool for showing a link with the link from the
  result: Cassette comes forward with the project open at that place. Give the user the link as well,
  unchanged; never rewrite it into a web address or tell the user to open it in a browser.
- A link the user pastes, from Cassette or an older web link, can open its project: pass it as the
  server's tools describe.

## Long waits

Long work never fails just for taking long. A tool waits a bounded time and then returns a normal,
non-error result that says the work is still going (`running`, `processing` and similar). How to
continue, usually the same tool with the id the result returns, is in the server instructions and
the tool description. Never keep calling for longer than the user is willing to wait: ask before you
continue a long wait. Cancelling a call only stops waiting; the work goes on. Stop the work itself
only when the user asks, with the tool the server provides for that.

## Connecting

- **The first time this host uses the tools, Cassette asks the user** whether it may, naming this
  host (on a Mac, the developer that signed it). When the server does not answer, or the connection
  closes right after it starts, ask the user to look for Cassette's question and allow it, then
  reconnect the server (in Claude Code, `/mcp`).
- **Cassette remembers a refusal.** An error saying Cassette did not let this host use it means the
  user refused it: that is their choice, so do not retry. If they change their mind, they remove the
  host from the programs in Cassette's Settings › Advanced, then reconnect; Cassette asks again.
- **`unauthorized`, saying Cassette is signed out**: ask the user to sign in to the Cassette app,
  then call again. Cassette handles signing in, its email code and signing out in the app: never ask
  the user for a code or a password, and do not try to sign in for them.
- **`cloud_unreachable`**: this computer cannot reach Cassette's service right now. The projects
  kept on it still answer; call again once it is online.
- **No `cassette` server, or it failed to start**: the host did not find the `cassette-mcp`
  command. The Cassette desktop app 0.4.0 or later adds it to `~/.local/bin` each time it starts,
  wherever the app is installed. Tell the user to install or update Cassette from
  https://trycassette.online/download and open it once, and, if `~/.local/bin` is not on their
  `PATH`, to add it; then restart the MCP server. The command starts Cassette when it is not running;
  when the host gave up waiting, reconnect once Cassette is open.
- **Only `cassette_bridge_status` is listed**: this host still runs the retired `uvx oh-my-cassette`.
  Call it once and tell the user what it says: update the oh-my-cassette plugin, or point the host at
  the `cassette-mcp` command.

Any other error code is Cassette's own: follow its message and the tool description.
