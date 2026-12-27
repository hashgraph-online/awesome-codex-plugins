---
name: blender-3d
description: "Use when a 3D scene, model, product shot, or Cycles/Eevee render is needed in Blender. Drive the installed Blender through the Forge blender tool (headless Python or the live MCP-for-Blender addon socket), verify with a rendered frame, and offload heavy Cycles renders to Colab free GPU when the local GPU is absent or weak."
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Blender 3D

Blender is a bridge, not a bundle: Forge detects the installed Blender and drives it. Never download Blender silently, never claim a render happened without the output file.

## Route

1. `blender` op `status` first: binary present? addon socket answering?
2. Live session (operator watching, iterative scene work): op `socket`, `get_scene_info` before touching anything, then `execute_code` in small steps. The addon socket (community MCP-for-Blender, ahujasid/mcp-for-blender) has no authentication — localhost only, never expose the port.
3. Batch/headless (render, export, scripted build): op `run` with a `.py` script file under the workdir `projects/` layout, output inside the project. Prefer a script file over inline code for anything longer than a few lines: it is reviewable and rerunnable.
4. Neither path available: report the plain-words install guidance the tool returns. Do not improvise another 3D engine.

## Render discipline

- Save the .blend before `execute_code` mutations; arbitrary Python in a live session can destroy unsaved work.
- Prove with pixels: render one frame, open it, check framing/lighting/materials before a full sequence. A script exit code is not a good render.
- Cycles on a weak or absent local GPU: route to `colab-gpu-offload`. Eevee and viewport work stay local.
- Name outputs with scene + frame + engine so renders are comparable across iterations.

## The Forge Mark

This skill carries the Forge value in its substance: no AI slop, work flows intention > goal > shipped > earned > hopeback, everything evidence-based, output as changes. The render is the change, and the opened frame is the evidence. Report by work: scenes built, frames rendered and checked, exports shipped. Use the related skills (`colab-gpu-offload` for heavy Cycles, `video-styles` when the render becomes a short, `verification-before-completion` before it counts as done).

## Related Skills

- `colab-gpu-offload` - free-GPU offload for heavy Cycles renders
- `design-tools` - Figma and Mobbin references the 3D work sits beside
