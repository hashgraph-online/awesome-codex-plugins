<a href="https://wunderlust.xyz/connect">
  <picture>
    <source media="(max-width: 560px)" srcset="assets/readme/wunderlust-cover-mobile.jpg">
    <img src="assets/readme/wunderlust-cover.jpg" width="100%" alt="Wunderlust. Start with a real site. Connect your agent. Featured: Pear’s painting that dissolves on scroll.">
  </picture>
</a>

**Give your AI agent a real site to learn from.** Wunderlust is a hand-picked stash of sites, skills, UI components, motion libraries, 3D tools and AI tools for design. Every card points out one idea worth exploring, says what to watch out for, and links to the maker.

[Browse Wunderlust](https://wunderlust.xyz) · [Get connected](#install) · [See the Pear Build Kit](https://wunderlust.xyz/r/pear.kit.md)

## See it in action

> Find a site where scrolling changes animation frames and one element stays pinned. Give me one idea I can build.

**[Pear](https://wunderlust.xyz/r/pear), by [Pear](https://pear.no/).** A painting dissolves into pixels as you scroll. The idea worth exploring: pin the canvas and use scroll progress to choose the frame. The [Build Kit](https://wunderlust.xyz/r/pear.kit.md) breaks down the layout, motion, stack and what to install.

Search in plain English, compare the cards in a shared Board, then bring one idea back to your build. In compatible apps, the connector can show cards with covers and short videos right in the chat.

Already have a direction and need consistent visual tokens? Use the [Wunderlust DESIGN.md styles](https://github.com/wunderlustxyz/design-md) for ready-made palettes, typography and spacing. Use the connector when you need to discover and compare references.

## Install

| Where you build | What you get |
|---|---|
| [Claude Code](#claude-code) and [Codex](#codex) | **The `wunderlust` skill** tells your agent when to use the remote connector and how to present what it finds. The old skill name, `wunderlust-references`, still works. |
| [Claude](https://wunderlust.xyz/claude) and [ChatGPT](#chatgpt) | Install from the app. No terminal needed. |
| [Gemini CLI](#gemini-cli) | A Gemini extension with the remote connector and project context in `GEMINI.md`. |
| [Cursor, VS Code and other MCP clients](#other-mcp-clients) | The public connector over Streamable HTTP. No Wunderlust account or API key needed. |

### Claude Code

Run these in a terminal:

```sh
claude plugin marketplace add wunderlustxyz/wunderlust
claude plugin install wunderlust@wunderlust
```

Already in Claude Code? Run:

```text
/plugin marketplace add wunderlustxyz/wunderlust
/plugin install wunderlust@wunderlust
```

Start a new session or run `/reload-plugins`.

### Codex

```sh
codex plugin marketplace add wunderlustxyz/wunderlust
codex plugin add wunderlust@wunderlust
```

Start a new Codex session. You can also use Plugins in the Codex desktop app.

### ChatGPT

Open [Wunderlust in the ChatGPT plugin directory](https://chatgpt.com/plugins/plugin_asdk_app_6af5e06ca1508191bf6a285e7ffb92c4) and select **Install plugin**. The store listing is managed separately from the GitHub package.

### Gemini CLI

```sh
gemini extensions install https://github.com/wunderlustxyz/wunderlust
```

Restart Gemini CLI after installation.

### Other MCP clients

Add a remote MCP server named `wunderlust` using **Streamable HTTP**:

```text
https://wunderlust.xyz/api/mcp
```

[Setup guides and one-click options](https://wunderlust.xyz/connect)

## What the connector can do

| Task | Tools |
|---|---|
| Find things that fit | `search_references`, `similar_references`, `random_references`, `list_facets` |
| Read or compare cards | `get_references`, `get_examples`; request `detail: "kit"` on a site card for its Build Kit, when available |
| Show cards in chat | `show_references` in compatible apps |
| Use a shared Board or public profile | `get_collection`, `get_profile` |
| Find citations and fetch the write-up | `search`, `fetch` |

**Public connector:** reads only the public stash. In MCP 1.9, a shared Board can include its visible sections, headings, notes and palettes in reading order. An agent cannot rearrange a Board.

**Personal connection:** [make a personal link](https://wunderlust.xyz/#/connect/private) for a compatible client. It can read your collections and profile preferences (`list_my_collections`, `get_my_profile`). With saving enabled, `save_references` can add cards and notes, not overwrite notes or delete, rename or share collections. Treat your personal link like a password; never paste it into an issue or a shared chat.

The Claude Code and Codex packages and the Gemini extension in this repository are **v1.8.2**. The hosted MCP has its own version and exposes its current tools when the client connects. See [capabilities](https://wunderlust.xyz/capabilities) and [agent-readable docs](https://wunderlust.xyz/llms.txt) for the live service.

## Links and license

[Website](https://wunderlust.xyz) · [Setup](https://wunderlust.xyz/connect) · [Privacy](https://wunderlust.xyz/privacy) · [Terms](https://wunderlust.xyz/terms) · [Support](mailto:hello@wunderlust.xyz)

[MIT](LICENSE) for the files in this repository, except third-party material. The sites, skills, tools and imagery shown in cards belong to their makers. Cover image includes a screenshot of [Pear’s site](https://pear.no/).
