<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/banner.webp" />
    <img src="assets/banner.webp" alt="MoveKit agent plugin, skills, and MCP server" width="100%" />
  </picture>
</p>

# MoveKit for Coding Agents & MCP

Give Claude Code, Cursor, Codex, Copilot, ChatGPT, and Gemini CLI direct access to [MoveKit](https://movekit.com/?utm_source=github&utm_medium=readme&utm_campaign=agent-skills)'s <!-- movekit:count -->697<!-- /movekit:count --> looping 3D exercise animations (<!-- movekit:muscles -->16<!-- /movekit:muscles --> primary muscles, <!-- movekit:equipment -->29<!-- /movekit:equipment --> equipment types). Works with no API key to start.

<p align="center">
  <img src="assets/workout-player.png" alt="Interactive MoveKit 3D workout player card in chat" width="100%" />
</p>

<p align="center">
  <em>Interactive 3D workout card and visual picker via MoveKit MCP Apps, plus looping MP4 clips for web and mobile apps.</em>
</p>

<p align="center">
  <a href="https://movekit.com/library?utm_source=github&utm_medium=readme&utm_campaign=agent-skills">
    <img src="https://raw.githubusercontent.com/movekit-dev/movekit/main/assets/movekit-preview.gif?v=2" alt="MoveKit 3D exercise animation loops" width="100%" />
  </a>
</p>

[Docs](https://movekit.com/docs/agents?utm_source=github&utm_medium=readme&utm_campaign=agent-skills) | [TypeScript SDK & CLI (`movekit`)](https://github.com/movekit-dev/movekit) | [Static JSON/CSV DB](https://github.com/movekit-dev/exercise-database) | [OpenAPI spec](https://api.movekit.com/v1/openapi.json)

---

## Install in one command

**Standalone agent skill** (Claude Code, Cursor, Codex, Copilot, Gemini CLI):

```bash
npx skills add https://movekit.com
```

Or install directly from GitHub: `npx skills add movekit-dev/agent-skills`.

**All-in-one plugin** (skill + remote MCP server):

```bash
# Claude Code
claude plugin marketplace add movekit-dev/agent-skills
claude plugin install movekit@movekit

# Codex CLI / ChatGPT Desktop
codex plugin marketplace add movekit-dev/agent-skills
```

Then ask your agent:

> Add MoveKit exercise animations to this app.

Without an API key, the importer pulls the 12 sample exercises (MP4 videos, first-frame posters, and `movekit/catalog.json`) into your project and wires up a 16:9 looping player for your stack.

## Connect the remote MCP server (keyless)

- **Claude (web, desktop, mobile):** One-click install from the [Claude Connectors Directory](https://claude.ai/directory/connectors/movekit).

Two remote Streamable HTTP MCP endpoints work out of the box with no local install:

- `https://movekit.com/mcp` searches all <!-- movekit:count -->697<!-- /movekit:count --> exercises and checks ownership when you pass a Bearer key.
- `https://movekit.com/mcp/catalog` is read-only public catalogue search, audited form cues, and interactive workout cards with no account.

```bash
# Claude Code
claude mcp add --transport http movekit https://movekit.com/mcp

# Codex CLI
codex mcp add movekit --url https://movekit.com/mcp
```

<details>
<summary>Cursor and VS Code MCP config</summary>

Cursor (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "movekit": {
      "url": "https://movekit.com/mcp"
    }
  }
}
```

VS Code (`.vscode/mcp.json`):

```json
{
  "servers": {
    "movekit": {
      "type": "http",
      "url": "https://movekit.com/mcp"
    }
  }
}
```

</details>

<p align="center">
  <img src="assets/exercise-browser.png" alt="MoveKit visual exercise picker in MCP Apps" width="100%" />
</p>

## Platform player guides

The skill ships ready-to-use 16:9 muted looping player patterns (poster-first loading, reduced motion, error fallbacks) for:

- [Web / React / Next.js](skills/movekit/references/web-react.md)
- [React Native / Expo (`expo-video`)](skills/movekit/references/react-native-expo.md)
- [Flutter (`video_player`)](skills/movekit/references/flutter.md)
- [SwiftUI (`AVKit`)](skills/movekit/references/swiftui.md)
- [Jetpack Compose (`Media3 ExoPlayer`)](skills/movekit/references/jetpack-compose.md)

## Bring in everything you own

When you own a pack or individual clips, create a key on your [purchases page](https://movekit.com/account/purchases?utm_source=github&utm_medium=readme&utm_campaign=agent-skills), set it in your environment, and re-run the import:

```bash
export MOVEKIT_API_KEY=mk_live_...
```

Your shipped app never carries the API key. It plays imported local files offline or from your own storage or CDN.

<details>
<summary>All 11 MCP tools and sample exercise JSON</summary>

| Tool | Endpoints | What it does |
| --- | --- | --- |
| `search_exercises` | `/mcp`, `/mcp/catalog` | Find exercises across all <!-- movekit:count -->697<!-- /movekit:count --> clips by query, muscle, or equipment |
| `get_exercise` | `/mcp`, `/mcp/catalog` | Read public metadata for one exercise |
| `get_exercise_cues` | `/mcp`, `/mcp/catalog` | Read audited step-by-step coaching cues and common mistakes |
| `find_alternatives` | `/mcp`, `/mcp/catalog` | Find swap alternatives matching the same primary muscles with optional equipment filter |
| `render_workout_plan` | `/mcp`, `/mcp/catalog` | Show an interactive 3D looping workout card with cues and swaps |
| `show_exercise` | `/mcp`, `/mcp/catalog` | Show a single-exercise 3D looping demo card |
| `browse_exercises` | `/mcp`, `/mcp/catalog` | Open a visual exercise picker inside chat |
| `check_coverage` | `/mcp`, `/mcp/catalog` | Match up to 200 exercise names against MoveKit (plus ownership on `/mcp`) |
| `list_filters` | `/mcp`, `/mcp/catalog` | List all <!-- movekit:muscles -->16<!-- /movekit:muscles --> muscles and <!-- movekit:equipment -->29<!-- /movekit:equipment --> equipment types with counts |
| `list_owned` | `/mcp` | List exercises licensed on your account (or the 12-exercise sample) |
| `get_buying_facts` | `/mcp` | Read current formats, license terms, and list prices |

Sample exercise record in `movekit/catalog.json`:

```json
{
  "id": "75",
  "slug": "cable-row-bar-standing-row",
  "name": "Cable Row Bar Standing Row",
  "aliases": ["Standing Cable Row", "Standing Neutral-Grip Cable Row"],
  "primaryMuscles": ["Back"],
  "secondaryMuscles": ["Biceps"],
  "equipment": ["Cable Machine"],
  "implementsNeeded": null,
  "movementPattern": ["Pull"],
  "difficulty": "beginner",
  "durationSeconds": 5.8,
  "description": "A standing cable row using a paired neutral-grip handle to pull toward the torso while the feet stay planted.",
  "instructions": [
    "Attach a paired neutral-grip row handle and set the pulley so the cable runs toward your mid-torso.",
    "Hold the upright grips with your palms facing each other and step back until the cable is taut."
  ],
  "commonMistakes": [
    "Leaning far backward to move the handle.",
    "Shrugging the shoulders throughout the pull."
  ]
}
```

</details>

## More from MoveKit

- [TypeScript SDK & CLI (`npm install movekit`)](https://github.com/movekit-dev/movekit)
- [Static JSON & CSV Exercise Database (CC BY 4.0 data)](https://github.com/movekit-dev/exercise-database)
- [AI workout chatbot guide](https://movekit.com/docs/guides/ai-workout-chatbot?utm_source=github&utm_medium=readme&utm_campaign=agent-skills)
- [Public catalogue JSON](https://movekit.com/catalog.json)

## License

- **Plugin manifests, skills, guides, and importer scripts:** [MIT License](LICENSE).
- **Promotional preview screenshots (`assets/`):** Copyright MoveKit, excluded from MIT.
- **MoveKit 3D exercise videos, posters, and licensed copy:** Covered by the [MoveKit License Agreement](https://movekit.com/license), not MIT.
