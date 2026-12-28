---
name: bump-guitar-hardware-rig
description: >-
  Look up 41 instrument tunings & synthesize drones (Tuner), validate pedalboard power across 238 pedals & 25 PSUs + solve multi-scale string tension & drill SVG/DXF templates (RigPhysics), decode 18-brand instrument serial numbers & repair margins (SerialBench) and audit DAW plugin dependencies (PluginCapsule) via Bump.fm MCP.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump Guitar Rig, Tuner, Serials & DAW Plugins (4 Tools)

Remote Streamable HTTP MCP skill powered by **[tools.bump.fm](https://tools.bump.fm)** — free with a **Bump.fm Artist Account**.

- **Remote MCP Endpoint:** `https://tools.bump.fm/api/mcp`
- **Connect Portal & Bearer Key:** `https://tools.bump.fm/mcp`
- **Free Bump.fm Artist Account:** `https://bumpstart.bump.fm/submit`
- **OAuth 2.1 Discovery:** `https://tools.bump.fm/.well-known/oauth-protected-resource`
- **Server Card:** `https://tools.bump.fm/.well-known/mcp/server-card.json`

## Authentication Workflow

1. Create a free Bump.fm Artist Account at https://bumpstart.bump.fm/submit.
2. Connect via OAuth 2.1 (automatic in Claude, ChatGPT, Cursor, VS Code) OR mint a `bump_mcp_v1...` Bearer token at https://tools.bump.fm/mcp.
3. Pass `Authorization: Bearer <token>` on `tools/call`. `initialize` and `tools/list` are open without auth.

## Included Tools (4)

| Tool Name | Title | Purpose |
| :--- | :--- | :--- |
| `bump_tuner` | Tuner & Drone | 41 tunings across 9 instruments at any A4 (415–466 Hz), single-note WAV pitch/cents detection and pure/equal-temperament practice drone synthesis. |
| `bump_rig_physics` | RigPhysics Workbench | Validate pedalboard power (238 pedals, 25 PSUs), solve multi-scale string tension, sum DIY BOMs and generate true-size enclosure drill SVG/DXF templates. |
| `bump_serial_bench` | SerialBench Lookup | Decode serial numbers across 18 guitar/bass/pedal/amp/drum/brass brands with source rules, hands-on counterfeit checklists and post-repair valuation. |
| `bump_plugin_capsule` | PluginCapsule | Extract plugin lists from Ableton `.als`, Reaper `.rpp`, DAWproject, Studio One/FL/Cubase & Pro Tools exports and diff against installed plugins. |

## Recommended Agent Workflows

- Get exact Hz string frequencies for guitar DADGAD at A4=432 Hz or detect pitch from a string WAV with `bump_tuner`.
- Check if a Truetone CS12 safely powers my pedals and solve 10-52 string tension in Drop C with `bump_rig_physics`.
- Decode a Fender or Gibson serial number and estimate repair margins with `bump_serial_bench`.
