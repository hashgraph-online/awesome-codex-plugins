# Bull Estate

Real-estate video inside Claude. Upload listing photos, a floor plan or architectural renders and get a cinematic property video with narration (a voiceover or an on-camera presenter), captions and branded motion graphics, in 16:9 for the listing and 9:16 for Reels, TikTok and Shorts.

## Install

```text
/plugin marketplace add bullestate/bull-estate
/plugin install bull-estate@bull-estate
```

ChatGPT and Codex: install it from [Bull Estate's plugin page](https://chatgpt.com/plugins/plugin_asdk_app_6b0edeb69b008191afe67ebc1ea4ab97). Claude.ai and Claude Desktop: see the [install guide](https://bullestate.co/how-to-connect/).

## Connect

The plugin talks to the Bull Estate MCP server.

The server is `https://app.bullestate.co/mcp` (the URL in `.mcp.json`).

In Claude Code run `/mcp`, choose `bull-estate` and sign in. In Claude desktop or web, open the plugin's Connectors tab, press Connect and sign in.

## Skills

| Skill | Use it for |
|---|---|
| `get-started` | A first conversation: what Bull Estate makes, a few questions about you and your property, then the skill that fits your material |
| `plan-to-film` | A cinematic film of a home from its floor plan alone: a measured 3D model, approved room designs, a professional video guided by the model |
| `property-ad` | A scripted ad from renders, photos, a brochure or a logo, with narration and music or music only, ending on a call to action |
| `virtual-tour` | Walk through the home in the browser like a game, measure rooms and walls, share a link |

## Honest listings

Real listings never change structure, windows, views or fixed fixtures. Staged, generated or enhanced media carries a "Virtually staged" or "AI-enhanced" label by default, and the original photos are kept, as California AB 723 and most MLS rules require.
