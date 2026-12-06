# Bull Estate

Real-estate video inside Claude. Upload listing photos, a floor plan or architectural renders and get a cinematic property video with narration (a voiceover or an on-camera presenter), captions and branded motion graphics, in 16:9 for the listing and 9:16 for Reels, TikTok and Shorts.

## Install

```text
/plugin marketplace add bullestate/bull-estate
/plugin install bull-estate@bull-estate
```

Claude.ai, Claude Desktop, ChatGPT and Codex: see the [install guide](https://bullestate.co/how-to-connect/).

## Connect

The plugin talks to the Bull Estate MCP server.

The server is `https://app.bullestate.co/mcp` (the URL in `.mcp.json`).

In Claude Code run `/mcp`, choose `bull-estate` and sign in. In Claude desktop or web, open the plugin's Connectors tab, press Connect and sign in.

## Skills

| Skill | Use it for |
|---|---|
| `get-started` | A first conversation: what Bull Estate makes, a few questions about you and your property, then the right workflow through to a finished video (the first one free) |
| `bull-estate` | Account and credits, uploads, mixed requests |
| `listing-video` | Real listing photos into a cinematic tour, 16:9 and 9:16 |
| `virtual-staging` | Empty rooms staged as stills and video, with before/after |
| `continuous-tour` | Floor plan or PDF plan to a measured Blender model, a camera route and a continuous video tour |
| `floorplan-to-video` | Entry point for a plan: hands the job to `continuous-tour` |
| `render-to-film` | Architectural visualizations and pre-construction launch films |
| `property-film` | A researched, scripted film from any mix of renders, photos and documents, cut from multi-shot Seedance sequences |
| `3d-model` | A Blender 3D model built from plans, with a viewer, plan checks and GPU tour videos |
| `walkthrough` | Walk through the home in the browser, measure rooms, share a link |
| `presenter-video` | An on-camera presenter, stock or your own Character |
| `voiceover` | Narration in English (ElevenLabs), Hebrew (Deepdub) and directed delivery in many languages (Gemini) |
| `music` | Music beds and stings with ElevenLabs Music, timed to the video and ducked under narration |
| `characters` | Browse stock presenters and narrators, or create your own |
| `social-reel` | 9:16 reels of 15 to 30 seconds, hook first |
| `twilight-luxury` | Twilight and sky replacement, cloud motion, drone-feel exteriors |
| `captions` | Burned-in or sidecar subtitles, including Hebrew |
| `motion-graphics` | Branded titles, price tags, agent lower thirds, maps and end cards |
| `submit-feedback` | Send product feedback to the Bull Estate team |

## Honest listings

Real listings never change structure, windows, views or fixed fixtures. Staged, generated or enhanced media carries a "Virtually staged" or "AI-enhanced" label by default, and the original photos are kept, as California AB 723 and most MLS rules require.
