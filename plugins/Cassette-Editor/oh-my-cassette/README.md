<p align="center">
  <img src="https://raw.githubusercontent.com/Cassette-Editor/oh-my-cassette/main/assets/banner.jpg" width="80%" alt="Oh My Cassette" />
</p>

<h1 align="center">Oh My Cassette</h1>

<p align="center">
  Edit video by talking to the <a href="https://trycassette.online">Cassette</a> agent from Claude Code, Codex, OpenCode or Hermes.<br />
  <sub>A plugin for the Cassette desktop app: the app serves the editing tools on your computer, and this adds them, with a skill, to your agent.</sub>
</p>

<p align="center">
  <a href="https://github.com/Cassette-Editor/oh-my-cassette/blob/main/LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-blue" /></a>
  <a href="https://discord.gg/qd9NY4k8d7"><img alt="Discord" src="https://img.shields.io/discord/1514649803626250452?logo=discord&logoColor=white&label=Discord&color=5865F2" /></a>
  <a href="https://github.com/Cassette-Editor/oh-my-cassette/blob/main/README.zh-cn.md">中文</a>
</p>

---

<p align="center">
  <img src="https://raw.githubusercontent.com/Cassette-Editor/oh-my-cassette/main/assets/demo-claude-code.gif" width="100%" alt="One Claude Code session: import five 4K films and a song, ask for a 30-second teaser, revise it, export it" />
</p>

**One real Claude Code session, with every prompt shown as it was typed.** Five 4K travel films (10½ minutes of
footage) and a song go in, a two-sentence brief and a one-line revision go to the Cassette agent word for word, and a
30-second 1080p MP4 comes out. Waits are fast-forwarded: in real time the import took 4½ minutes, the first cut 9½, the
revision 3½ and the export 1. It was recorded with 0.5, which reached Cassette through its retired cloud service; the
conversation goes the same way with the Cassette desktop app.

> *Cut a 30-second teaser for Turkey from these five films, on the beat of Pamgaea.mp3. Open on a hot-air balloon
> lighting up at dawn in Cappadocia, travel from the ancient ruins to the sea, name each place when it first appears,
> and end on the misty lake with the title TURKEY.*
>
> *The ruins part drags. Keep only the two best Ephesus shots, and put the camel right after the balloons.*

<p align="center">
  <a href="https://github.com/Cassette-Editor/oh-my-cassette/releases/download/v0.5.0/turkey-teaser.mp4"><img src="https://raw.githubusercontent.com/Cassette-Editor/oh-my-cassette/main/assets/turkey-teaser.jpg" width="100%" alt="Frames of the teaser it made: the balloon at dawn, the camel, two Ephesus shots, the Datça coast, the misty lake with the title TURKEY" /></a>
  <br /><sub><a href="https://github.com/Cassette-Editor/oh-my-cassette/releases/download/v0.5.0/turkey-teaser.mp4">Watch the teaser it made (MP4, 30 s, with sound)</a>. Footage and music credits are <a href="#credits">below</a>.</sub>
</p>

## Install in 30 seconds

You need the [Cassette desktop app](https://trycassette.online/download) 0.4.0 or later, on a Mac (Apple silicon,
macOS 15 or later) or Linux, signed in to your Cassette account. Open it once: each start adds its `cassette-mcp`
command to `~/.local/bin`, wherever you installed the app, and that folder must be on your `PATH`.

**1. Add Oh My Cassette to your agent.**

```bash
# Claude Code
claude plugin marketplace add Cassette-Editor/oh-my-cassette
claude plugin install oh-my-cassette@cassette-editor
```

```bash
# Codex
codex plugin marketplace add https://github.com/Cassette-Editor/oh-my-cassette.git
codex plugin add oh-my-cassette@cassette-editor
```

For OpenCode, Hermes or any other MCP host, see [Install](#install) below.

**2. Allow it in Cassette.** Start a new session and say:

> *Start a new Cassette project and import the clips in ./footage, then cut a 30-second travel video with a title at the start.*

The first time your agent uses the tools, Cassette asks whether it may. Allow it once; Cassette remembers the program.

## How it works

```text
Claude Code / Codex / OpenCode / Hermes  ──stdio──▶  cassette-mcp  ──socket──▶  Cassette app  ──▶  Cassette cloud
```

- **The tools are Cassette's.** The Cassette app serves them, as the account signed in to it, through its `cassette-mcp`
  command: each start of the app copies its launcher beside the app's socket and links `~/.local/bin/cassette-mcp` to
  it, so the command works wherever the app is installed, an AppImage included. The plugin registers that command, by
  name, as the `cassette` MCP server and adds a skill; the tools, their descriptions and the workflow instructions change
  with Cassette, so they need no plugin release.
- **Your agent starts the command itself.** Cassette decides which program may use the tools by asking you about the
  program that starts `cassette-mcp`. The plugin has your agent run it directly, with no shell or wrapper in between,
  so the program Cassette asks about is your agent: on a Mac, named by the developer that signed it; on Linux, by its
  path. A relay in between would be asked about instead, and every program that shares it would inherit the answer.
- **Cassette remembers your answer**, a refusal too. Its Settings › Advanced lists the programs you answered for;
  removing one there disconnects it, and Cassette asks again the next time it connects.
- **When Cassette is not running**, the command starts it in the background and waits up to a minute for it.
- **Files stay where they are.** An import names absolute paths on this computer, and Cassette imports each file where it
  lies into the project's library, as files opened with the app are; nothing is transcoded or uploaded on the agent's
  side. An export is saved in Cassette's export folder and the result names the file.
- **Links open in Cassette.** Results carry `cassette://app/editor/p/…` links to the project, a conversation, a plan to
  review, a before/after comparison or an analysis to confirm. The agent shows one with Cassette's show tool, which
  brings Cassette forward at that place; clicking one opens it too, wherever the release build of Cassette is
  installed.

The projects are the ones the Cassette app keeps on that computer (`.cassette` packages in its projects folder);
Cassette's editing agent runs in the Cassette cloud for the account signed in to the app.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `PATH` | your shell's | Must include `~/.local/bin`, where Cassette links `cassette-mcp`. Claude Code's installer already adds it; otherwise add `export PATH="$HOME/.local/bin:$PATH"` to your shell profile. |
| `CASSETTE_DESKTOP_DATA` | unset | Read by `cassette-mcp`, which starts Cassette with it; only for a separate Cassette data folder. |

Hosts find `cassette-mcp` on the `PATH` they started with: restart the host after changing it. If another program
already has a file at `~/.local/bin/cassette-mcp`, Cassette leaves it there and links nothing.

Claude Code gives an MCP server 30 seconds to start. Starting Cassette takes a few seconds, but the first time, while
Cassette's question waits for your answer, that can run out: answer it, then reconnect with `/mcp`, or start Claude Code
with `MCP_TIMEOUT=90000`.

## Install

### Claude Code

Plugin (recommended): the two commands at the top. It registers `cassette-mcp` with a 10-minute tool timeout and ships
the skill ([`skills/cassette-video-edit/SKILL.md`](https://github.com/Cassette-Editor/oh-my-cassette/blob/main/skills/cassette-video-edit/SKILL.md)).

Cassette's own **Connect to Claude Code and Codex…** menu adds the same command as a user-level `cassette` server.
With the plugin installed you do not need it: connecting from that menu removes its own entry from a host that has the
plugin. To remove an entry it added before you installed the plugin yourself:

```bash
claude mcp remove --scope user cassette
```

### Codex

Plugin: the two commands at the top ([`.codex-plugin/plugin.json`](https://github.com/Cassette-Editor/oh-my-cassette/blob/main/.codex-plugin/plugin.json)
declares the server inline with `tool_timeout_sec: 600` and passes `CASSETTE_DESKTOP_DATA` through). If you used
Cassette's Connect menu before installing the plugin, remove the entry it added so the server is not defined twice:

```bash
codex mcp remove cassette
```

### OpenCode

Add to `opencode.json` (project or `~/.config/opencode/opencode.json`):

```json
{
  "mcp": {
    "cassette": {
      "type": "local",
      "command": ["cassette-mcp"],
      "timeout": 600000
    }
  }
}
```

Then copy the skill so OpenCode loads it:

```bash
mkdir -p ~/.config/opencode/skills/cassette-video-edit
curl -fsSL https://raw.githubusercontent.com/Cassette-Editor/oh-my-cassette/v0.8.0/skills/cassette-video-edit/SKILL.md \
  -o ~/.config/opencode/skills/cassette-video-edit/SKILL.md
```

### Hermes

```bash
hermes mcp add cassette --command cassette-mcp

mkdir -p ~/.hermes/skills/cassette-video-edit
curl -fsSL https://raw.githubusercontent.com/Cassette-Editor/oh-my-cassette/v0.8.0/skills/cassette-video-edit/SKILL.md \
  -o ~/.hermes/skills/cassette-video-edit/SKILL.md
```

Set `mcp_servers.cassette.timeout: 600` in `~/.hermes/config.yaml` so a call's bounded waits fit.

### Any other MCP host

Command `cassette-mcp` (no arguments), stdio transport, a tool timeout of 10 minutes. A host that does not search the
`PATH`, such as one started from the Dock or a desktop launcher, takes the full path `~/.local/bin/cassette-mcp`,
written out. Start it from the host itself, not through a wrapper: Cassette asks about the program that starts it. A
program Cassette cannot tell by a Mac signature is remembered by its path, so allowing a host that runs on a shared
interpreter, such as Python, allows every program that runs on that interpreter.

## How a turn looks

```text
you:    Import intro.mp4 and beach.mov, then make a 20-second cut with the title "Kota Kinabalu".
agent:  (calls Cassette's import tool with the two files' absolute paths; Cassette imports them where they lie)
        (calls Cassette's editing tool with your sentence, verbatim; progress streams while it runs)
        (calls Cassette's show tool with the result's link: Cassette comes forward on the new cut)
        "Done. Added a 20 s cut from both clips with the title at the start: cassette://app/editor/p/…"
you:    Export it.
agent:  (calls Cassette's export tool)
        "Exported: <the file Cassette saved in its export folder>"
```

## Upgrading from 0.7 or earlier

Up to 0.7, the `oh-my-cassette` command relayed to a Cassette MCP service in the cloud. Cassette retired that
service: the tools now come from the Cassette desktop app, and the command only lists `cassette_bridge_status`, which
says so.

- **Update the plugin** (or reinstall it), or replace `uvx oh-my-cassette==…` in your host configuration with the
  `cassette-mcp`, as in [Install](#install).
- **Remove the old sign-in, if you like.** Nothing in oh-my-cassette signs in any more: you sign in and out in
  the Cassette app. Earlier versions kept a sign-in for the retired service, which no longer honors it, in your
  keyring under `oh-my-cassette.oauth` (and your own OpenAI key, if you saved one, under
  `oh-my-cassette.provider-key`), with its connection in `~/.config/oh-my-cassette`. On a Mac, these delete them (on Linux, remove the keyring
  entries with your keyring's own tool, such as Seahorse):

  ```bash
  for s in oh-my-cassette.oauth oh-my-cassette.provider-key; do while security delete-generic-password -s "$s" >/dev/null 2>&1; do :; done; done
  ```

  ```bash
  rm -rf ~/.config/oh-my-cassette
  ```

- **Nothing else carries over.** The `CASSETTE_*` variables of the bridge (endpoint, token, workspace, upload and
  download settings) no longer apply, ffmpeg is not needed, your own OpenAI key is set in the Cassette app, and exports
  go to Cassette's export folder instead of `cassette-exports/`.

## Update

The tools update with the Cassette app. The plugin (the server entry and the skill) updates from your host's plugin
manager; releases are in [CHANGELOG.md](https://github.com/Cassette-Editor/oh-my-cassette/blob/main/CHANGELOG.md).

## Development

```bash
git clone https://github.com/Cassette-Editor/oh-my-cassette && cd oh-my-cassette
uv sync --group dev
uv run pytest -q          # the manifests and the retired PyPI entry point
```

The PyPI package `oh-my-cassette` is kept only for hosts still configured with its command;
[RELEASING.md](https://github.com/Cassette-Editor/oh-my-cassette/blob/main/RELEASING.md) has the release flow.

## Credits

The demo footage is by [yasin ilcebay](https://vimeo.com/yasinilcebay), licensed
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), from Wikimedia Commons:
[Aizanoi Temple of Zeus](https://commons.wikimedia.org/wiki/File:Aizonai_Temple_of_Zeus_(4K)_-_TURKEY.webm),
[Cappadocia](https://commons.wikimedia.org/wiki/File:Cappadocia_4K_-_TURKEY.webm),
[Datça](https://commons.wikimedia.org/wiki/File:Dat%C3%A7a_-_TURKEY_4K.webm),
[Ephesus](https://commons.wikimedia.org/wiki/File:Ephesus_Ancient_City_-_Celsus_Library_4K.webm) and
[Gölcük Lake](https://commons.wikimedia.org/wiki/File:G%C3%B6lc%C3%BCk_Natural_Park_4K_-_Turkey.webm). The teaser
trims and reorders it, and adds place names, a title and music.

The music is "Pamgaea" by Kevin MacLeod (incompetech.com)<br />
Licensed under Creative Commons: By Attribution 4.0<br />
https://creativecommons.org/licenses/by/4.0/<br />
The teaser uses an excerpt of it.

## License

The code is MIT. Oh My Cassette is the plugin; Cassette and its desktop app have their own terms.

The demo recording (`assets/demo-claude-code.gif`), the teaser frames (`assets/turkey-teaser.jpg`)
and the teaser video attached to the release contain the works credited above. They are not covered
by the MIT license and remain under their own licenses (CC BY 3.0 for the footage, CC BY 4.0 for
the music).

<sub>MCP registry: `mcp-name: io.github.Cassette-Editor/oh-my-cassette`</sub>
