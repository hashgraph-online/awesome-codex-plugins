---
name: game-character
description: Turn one transparent 2D portrait into a playable Web or Godot 4 character. Use for charged spellcasting, reference-guided generation of missing poses, identity review and selective retakes, single-image animation, combat presentation or retuning an existing character.json.
license: MIT
metadata:
  author: GameSkill
  version: '1.3.0'
---

# Game Character

Keep the user's original drawing and any supplied action frames. The output is a visual layer with an optional contact signal. Preserve the host's movement, hitboxes, damage and collision rules.

## Choose the art workflow

- **Single-image preview (Free / MIT).** Animate one transparent PNG locally for Web and Godot 4 with `--preset paper` or `--preset slime`. A single drawing can deform cleanly with zero foot drift, but cannot reveal unseen limbs.
- **One portrait to six poses & spring-mesh combat (GameSkill Pro).** Multi-pose export, 6×14 spring-mesh rigs, charged spellcasting (`--preset mage`), and the full 1→6 pose completion + limb/digit anatomy enforcement workflow live in the licensed **Sprite Asset Pipeline 1.2.0+** Pro extension (`character/pose-completion.md`, `character/scripts/poses.mjs`, and optional BYOK `character/scripts/generate-poses.mjs`). Check for the extension before starting a Pro multi-pose job.
- **Existing assets.** Reuse the user's supplied files. Use direct build for supplied-only assets or `--from` to retune a previous export. Only use `--example` for an explicitly labeled demo.

## Charged spells (Pro)

Requires the licensed Sprite Asset Pipeline 1.2.0+ extension. For a caster use `--motion cast` when preparing poses with `$PRO/character/scripts/poses.mjs` and `--preset mage` when exporting. Use the built-in hold and release controls in both runtimes. Check the two cyan palm markers on the review board, then inspect the actual effects on screen. Calibrate the points in the job if needed. See [integration.md](integration.md) for the controls and tuning flags. Test a tap just out of reach, a charged cast from the same position, interruption, defeat and reset. Keep the generated runtime intact when the built-in behavior meets the request.

## Choose the smallest deliverable

Look for the requested PNG and the project's runtime. For a preview create a fresh output directory. For integration also identify the actor, sprite parent, facing, animation and damage hooks. If an engine or actor is ambiguous, make a reversible preview and ask only for the unresolved choice. For a first trial with no art use the included knight, warrior or slime, clearly labeled as a sample.

Use Node 20+ from the user's working directory. Set SKILL to this SKILL.md's directory. Paths below are shell examples, not additional installation steps.

```sh
node "$SKILL/scripts/build.mjs" --input "$SKILL/examples/knight.png" --name Knight --engine both --preset paper --out character-demo
node "$SKILL/scripts/verify.mjs" --out character-demo --engine both
```

- Substitute the actual PNG path. Use 8-bit non-interlaced transparent RGBA, at most 4096 px per side and 16 MiB. Keep source files intact. If needed, normalize to a new file. For a clip or sheet, use video-to-sprite-sheet or nano-banana-3-sprite-sheet for frame extraction first.
- Engines are web, godot or both. Free presets are paper and slime. Set --height in px (60–1024), --facing left|right (right = original), --impact-ms before recovery. Test the support point visually for capes, weapons and detached shadows. Each exported character.json includes timing, motion, dimensions, anchors and texture hashes.
- For a later adjustment, use --from character-demo/web/character.json instead of --input with a fresh --out. Keep the assets/ folder beside the JSON. For unusual art edit the pose anchor [x, y] in cropped PNG pixels (top-left origin) before rebuilding. A new preset resets motion and timing. Review changes before replacing any existing outputs.

## Optional GameSkill Pro extension (1→6 Pose Completion & Spring Mesh)

Use the licensed Sprite Asset Pipeline 1.2.0+ extension for an explicit Pro request, 1→6 pose completion, charged spellcasting, or multi-pose spring-mesh fighters. Check a sibling `sprite-asset-pipeline` folder or `~/.gameskill/pro/sprite-asset-pipeline` first. When the user authorizes a paid download, follow https://gameskill.dev/skills-pro/sprite-asset-pipeline/install.md using their locally configured `GAMESKILL_API_KEY`. Never print a key or redistribute private templates. An ordinary single-image preview does not require a paid download. A 402 means the extension needs an entitlement, a 429 means respect Retry-After. Explain the limitation, offer the standalone Free result and never call it Pro.

Once installed at `$PRO`, read `$PRO/character/pose-completion.md` for the 1→6 pose generation, anatomy counting, automatic retake loop, and optional BYOK image-gen helper (`$PRO/character/scripts/generate-poses.mjs`) for agents without built-in image editing (such as Claude Code or Cursor).

```sh
node "$SKILL/scripts/build.mjs" --example knight --preset knight --engine both --out character-pro --pro-dir "$PRO"
```

Choose `wuxia`, `knight` or `mage`. With Pro installed, `--example` supports all 10 showcase fighters (`knight`, `warrior`, `slime`, `spark`, `tidekeeper`, `solara`, `ember`, `ronin`, `cyber`, `golem`) with six sparring poses each; on Free, `--example` uses only the single idle portrait. In a real project, pass `--poses "$JOB"` (after completing the Pro pose review) or `--input hero.png` with optional `--windup`, `--attack`, `--recover`, `--hurt` or `--death`. Private runtimes carry `LICENSE-PRO.txt`. Keep them out of public source repositories.

## Integrate and verify

See [integration.md](integration.md) for the module API and existing-project checklist. The demo is disposable. Integrate the visual layer into the actual scene if requested, keeping existing simulation authority. Verify with the real controller as well as the demo. Walk out of reach and swing, step back in and connect. Only the latter should move the target and play impact audio. Look at the actual rendered poses at normal speed and 0.35× for ghosting, false contact, sliding and cropping.

Run verify.mjs only on trusted output. Web checks require Playwright and Chromium available from the working directory. Godot checks require godot in PATH or --godot /path/to/Godot. The verifier writes validation-report.json. Report failed or unverified engines honestly and distinguish a working standalone scene from integration into a host game. Give the user the launch paths, actual changes, tested behaviors and rollback instructions.
