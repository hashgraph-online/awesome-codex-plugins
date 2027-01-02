<div align="center">

<img src="assets/logo.svg" alt="Stick-it logo" width="96" />

# Stick-it

### Give your coding agent a director's chair.

**An open-source, scene-first animation engine for editable 2D and 3D films.**  
Describe a scene in plain language. Your agent scripts it, builds the world, animates it, and renders an MP4, GIF, or poster.

**Codex · Claude Code · Cursor · OpenCode · Gemini CLI · Antigravity**

[![Version 4.0.0](https://img.shields.io/badge/version-4.0.0-38f2ff?style=flat)](CHANGELOG.md) [![CI](https://img.shields.io/github/actions/workflow/status/byvasu/stick-it/ci.yml?branch=main&style=flat)](https://github.com/byvasu/stick-it/actions) [![MIT License](https://img.shields.io/badge/license-MIT-4ade80?style=flat)](LICENSE)

[![HOL Trust Score](https://hol.org/api/registry/badges/plugin?slug=byvasu%2Fstick-it&metric=trust&style=flat&format=svg)](https://hol.org/registry/plugins/byvasu%2Fstick-it) [![HOL Security Score](https://hol.org/api/registry/badges/plugin?slug=byvasu%2Fstick-it&metric=security&style=flat&format=svg)](https://hol.org/registry/plugins/byvasu%2Fstick-it) [![HOL Publisher Status](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dbyvasu%252Fstick-it%26metric%3Dpublisher%26style%3Dflat)](https://hol.org/registry/plugins/byvasu%2Fstick-it)

**[Watch the films](#showcase) · [Why Stick-it?](#why-stick-it) · [Install](#install) · [Read the skill](skills/stick-it/SKILL.md)**

</div>

## Showcase

### Made with Stick-it

| 2D & 3D in action | Lutt Le Gaya — Agra to Delhi |
| :---: | :---: |
| [![Watch the latest Stick-it 2D and 3D animation showcase](https://i.ytimg.com/vi/YNV6ABrbwJc/maxresdefault.jpg)](https://youtu.be/YNV6ABrbwJc?si=4Xr93rGi57cYiMQl) | [![Watch Bullet vs Police, a 3D Diwali chase film](https://i.ytimg.com/vi/wnL5Nyd6fDc/maxresdefault.jpg)](https://youtu.be/wnL5Nyd6fDc?si=Jk2OUIegoytAL1IT) |
| Text prompts become editable stick-figure animations. [▶ Watch on YouTube](https://youtu.be/YNV6ABrbwJc?si=4Xr93rGi57cYiMQl) | A cinematic 3D motorcycle chase, from Agra to Delhi. 10,507 frames · 1080p / 60 FPS. [▶ Watch on YouTube](https://youtu.be/wnL5Nyd6fDc?si=Jk2OUIegoytAL1IT) |

### A few scenes from the engine

| Keep the Door Open | Nightline |
| :---: | :---: |
| [![Keep the Door Open title over a fictional press conference with two podiums](examples/keep-the-door-open.jpg)](examples/keep-the-door-open.mp4) | [![Nightline rooftop swing against a full moon](examples/nightline.jpg)](examples/nightline.mp4) |
| A fictional 3D press conference with subtitles and multi-camera coverage. [Watch the 36-second demo](examples/keep-the-door-open.mp4) | A 3D rooftop chase across a moonlit city. [Watch the 60-second demo](examples/nightline.mp4) |

<div align="center">

[![A spinning penalty curls past a diving goalkeeper into the top-left corner](assets/upper-left.gif)](assets/upper-left-60fps.mp4)

**Upper Left** · Six camera angles · Slow-motion replay · [8-second MP4 at 60 FPS](assets/upper-left-60fps.mp4)

</div>

More examples: [ECLIPSE trailer](assets/eclipse-demo.mp4) · [3D cricket demo](assets/cricket-3d-demo.mp4) · [Editable scenes](examples/)

## Why Stick-it?

A video shouldn't become a black box the moment you render it. Stick-it gives your agent an actual animation engine rather than asking it to build a new HTML composition for every shot.

- **The scene is the source of truth.** Script characters, props, environments, motion, cameras, and lighting in editable scene files.
- **Build once, shoot from anywhere.** Reuse a 3D set across wide shots, close-ups, tracking shots, and alternate camera angles.
- **Fix the shot, not the whole film.** Render and inspect scenes separately, revise what needs work, then assemble them.
- **Keep creative control.** Local rendering, reusable assets, physics, and user-supplied audio. No opaque video-generation step.

### From prompt to final cut

```text
Prompt → Script → Editable scenes → Render → Inspect → Assemble
                      ↑                         │
                      └────── Revise a scene ────┘
```

| Engine | What you get |
| :--- | :--- |
| **2D · Canvas** | Deterministic scene graph, expressive stick figures, motion and contact checks. |
| **3D · Three.js + Rapier3D** | Physics-driven motion, reusable sets and props, and multi-camera cinematography. |
| **Lighting · v4.0** | ACES Filmic, SSAO, HDR bloom, environment lighting, procedural normal and roughness maps. |
| **Production** | Scene-by-scene renders, visual and audio checks, contact sheets, and independent re-rendering. |
| **Output** | MP4 video, looping GIF, still/poster, subtitles, and user-supplied audio mixing. |

## Install

**Codex**

```bash
codex plugin marketplace add byvasu/stick-it
codex plugin add stick-it@stick-it
```

**Claude Code**

```text
/plugin marketplace add byvasu/stick-it
/plugin install stick-it@stick-it
```

**Cursor, OpenCode, or Gemini CLI**

```bash
git clone --depth 1 https://github.com/byvasu/stick-it.git
cd stick-it
npx skills add . --skill stick-it
python scripts/hardware.py
```

Open the cloned repository as your agent's workspace. The skills installer copies only the skill definition; the full checkout supplies the rendering scripts, assets and packages. Install the local rendering dependencies described below before rendering.

[Antigravity setup and local rendering requirements](docs/other-agents.md)

## Try a prompt

> Create a 12-second 3D press conference. Open wide on the room, cut to the speaker taking a question, then show the audience reaction. Add subtitles and export an MP4.

Once your agent has built the scene, try asking it to **change only the camera angle**, use a different environment, or re-render a single shot. You keep the scene files and can keep experimenting.

## Explore the project

- [Agent skill and production workflow](skills/stick-it/SKILL.md)
- [v4.0 production guide](docs/unreal-grade-pipeline.md)
- [Editable example scenes](examples/)
- [Supported agents and local rendering requirements](docs/other-agents.md)
- [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

<div align="center">

**Made for people who like to build, tweak, and create.**  
If you make something with Stick-it, share it. And if the project helped, give it a star ⭐

[GitHub](https://github.com/byvasu/stick-it) · [HOL Registry](https://hol.org/registry/plugins/byvasu%2Fstick-it)

</div>

Copyright © 2026–2027 Vasu (byvasu). Licensed under the MIT License.
