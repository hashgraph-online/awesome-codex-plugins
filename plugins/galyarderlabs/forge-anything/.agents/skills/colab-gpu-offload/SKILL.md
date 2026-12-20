---
name: colab-gpu-offload
description: "Use when a heavy render or GPU job (Blender Cycles, video, ML) exceeds the local GPU. Route it to Google Colab free GPU through the official colab-mcp bridge, with honest limits: T4 typical but never guaranteed, session and idle caps, checkpointing, and the prohibited-use rules."
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Colab GPU Offload

The routing rule: heavy GPU work (Blender Cycles, long video renders, ML training) goes to Colab free GPU when the local GPU is absent or weak; interactive and light work stays local. Colab is an opportunistic offload, never a deadline promise.

## Route

1. `colab` op `status`: uvx present? op `config`: the official googlecolab/colab-mcp client config. There is no official Colab CLI; the bridge opens a Colab session in the operator's browser and their Google account provides the runtime. The client must run locally and support `notifications/tools/list_changed`.
2. Prepare the job locally first: script + inputs packaged, one small test run (single frame / few steps) before the full job.
3. Checkpoint outputs to Google Drive as they land. The VM and its disk are deleted with the session; anything only on the VM is already lost.
4. Verify the returned artifact locally (open the frame, check the file) before calling the job done.

## Honest limits (never promise past these)

- Free GPU is typically an NVIDIA T4 when available; quota and availability vary and Google publishes no fixed limits. A GPU may simply not be there.
- Sessions run at most 12 hours; idle runtimes time out and are reclaimed; closing the browser stops free execution (no background runs).
- Prohibited on managed runtimes: crypto mining, torrents, multiple accounts to dodge limits, deepfakes. On free runtimes also SSH/remote control and bypassing the notebook UI. No keep-alive scripts to dodge idle timeouts.
- Account auth is the operator's: never ask for or store their Google credentials.

## The Forge Mark

This skill carries the Forge value in its substance: no AI slop, work flows intention > goal > shipped > earned > hopeback, everything evidence-based, output as changes. The rendered artifact back on the local machine is the evidence. Report by work: jobs offloaded, artifacts verified, sessions that died and what was recovered. Use the related skills (`blender-3d` for Cycles scenes, `video-render` work via `code-video`, `verification-before-completion` before it counts as done).

## Related Skills

- `blender-3d` - the Cycles scenes this offloads
- `code-video` - programmatic video that may need the GPU
