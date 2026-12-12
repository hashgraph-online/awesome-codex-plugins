---
name: gpt-6-3-astra-game-feel
description: Production game-dev workflow and 60fps Game-Feel guardrails for OpenAI GPT-6.3 Astra (gpt-6.3-astra) and Codex Persistent Reasoning Mode. Prevents the 5 classic one-shot Astra traps (750K-triangle draw-call collapse, zero hit-stop floaty combat, 20-enemy same-frame dogpiles, rigid isGrounded platforming, and clipping procedural WebAudio) while keeping multi-hour critique loops under the 272K input-token pricing cliff.
license: MIT
---

# GPT-6.3 Astra (`gpt-6.3-astra`) 60fps Game-Dev & Persistent Mode Contract

`gpt-6.3-astra` (especially in **Codex Persistent Reasoning Mode** with native video/audio critique) can write Python scripts to generate 35–80 custom Blender meshes, synthesize real-time WebAudio thunder/gunfire, and assemble playable Three.js / WebGPU / Godot / Unreal prototypes in under an hour.

However, **raw one-shot and unguarded Persistent Mode runs consistently fail 5 gameplay-feel invariants** that separate an impressive 15-second X video from a game players actually enjoy for 30 minutes. Enforce every rule below whenever building or retrofitting a game with `gpt-6.3-astra`.

---

## 1. The 3-Pass Persistent Mode Architecture (Never Mesh-First!)

When running `gpt-6.3-astra` in Persistent Mode (30m–4h autonomous runs), **forbid generating high-poly Blender assets in Pass 1**. Always execute in three locked gates:

1. **Pass 1 — Greybox 60fps Feel Loop (`<= 10 mins`)**:
   - Use primitive capsules/boxes first.
   - Lock the fixed-timestep simulation (`dt = 1 / 60`, clamped `maxSubSteps = 3`), camera spring damping, Coyote Time / Dodge I-Frames, Hit-Stop, and Attack Token Queue **before** generating a single custom mesh.
   - Expose a live debug HUD (`FPS`, `drawCalls`, `activeAttackTokens`, `hurtboxActive`, `audioPeakDb`).
2. **Pass 2 — Budgeted Blender-Python Asset Generation**:
   - When scripting `blender --background --python` to generate procedural `.glb` assets:
     - **Triangle & Draw-Call Budget**: Cap hero/enemy rigs at `<= 8,000` tris, props at `<= 1,500` tris, and total browser scene payload at `<= 12 MB` (use `THREE.InstancedMesh` for repeated props, debris, foliage, and horde enemies so total `renderer.info.render.calls <= 120`).
     - **Pivot & Scale Invariant**: Lock character/vehicle root pivot strictly at **ground-contact center `(0, 0, 0)`**, forward axis `-Z` (or explicit engine convention), `1 unit = 1 meter`, and apply all transforms (`Ctrl+A`) prior to GLTF export so characters never float 15cm above terrain.
3. **Pass 3 — Native Video / Screenshot Critique Loop**:
   - Feed short 60fps capture clips or multi-angle keyframes back to `gpt-6.3-astra`'s native video/vision input to check silhouette contrast, foot-sliding, camera occlusion, and UI readability.

---

## 2. The 5 Non-Negotiable 60fps Game-Feel Invariants

Never ship raw textbook game logic. Every interactive build must satisfy the applicable invariants below (interactive 60fps reference benchmarks at `https://gameskill.dev/labs`):

### Invariant A — Platforming & Traversal (`110ms` Coyote Time + `100ms` Jump Buffer)
- **Ban**: `if (player.isGrounded && input.jumpPressed) jump()`
- **Require**:
  - `coyoteTimerMs = 110`: player can still jump for `110ms` after walking off a ledge (reset immediately to `0` upon jumping so double-jumps cannot leak).
  - `jumpBufferMs = 100`: pressing Jump up to `100ms` before touchdown fires frame-1 on landing.
  - Variable jump cut: releasing Jump while ascending multiplies upward velocity by `0.45`.

### Invariant B — Combat Impact (`5-Layer Hit Feel` + Hit-Stop)
- **Ban**: Instant `enemy.hp -= dmg` with a muddy alpha blink while attacker swings at air.
- **Require**:
  1. **Distance Bridge**: Lunge or projectile physically closes gap to `0px` / contact radius before damage fires.
  2. **Hit-Stop (Impact Freeze)**: Freeze attacker + target animation/velocity on contact (`83ms` light, `100ms` medium, `133ms` heavy) while keeping camera micro-shake alive; always restore `timeScale = 1.0` on interrupt/abort.
  3. **2f Pure-White Silhouette + 4f Accent Flash**: `33ms` pure unlit white emission followed by `67ms` hot accent tint.
  4. **Knockback Spring + Front Impact Core**: Spawn spark core on the target's front plane with critically damped spring recovery (`<= 1ms` settle jitter).
  5. **Staggered Popups**: Offset multi-hit damage numbers by `±18px` so simultaneous hits never overlap cleanly unreadable text.

### Invariant C — Evasion Fairness (`Frame-1` Hurtbox I-Frames)
- **Ban**: Keeping the player's collision hurtbox active during a dodge roll, dash, or naval broadside evade maneuver.
- **Require**:
  - Disable the hurtbox on **Frame 1** (`0ms` startup delay) for `300ms` (`18f @ 60fps` standard roll) or `133ms` (`8f` precision sidestep), followed by an explicit vulnerable recovery tail (`180–220ms`) so panic-spamming can be roll-caught fairly.

### Invariant D — Horde & Multi-Enemy Fairness (`Sifu 2-Token Attack Director`)
- **Ban**: Independent `if (dist < attackRange) enemy.attack()` across 15+ procedural zombies/ships/guards (causes `1.45s` unfair stunlock wipes).
- **Require**:
  - Maintain a global `AttackTokenPool` (`maxMeleeTokens = 2`, `maxRangedTokens = 1`).
  - Non-token holders circle, flank, taunt, or strafe at perimeter radius; tokens release immediately on stagger, death, or attack completion with a `350ms` cooldown before re-acquiring.

### Invariant E — Boss Encounters (`Phase-Transition Hard HP Clamp`)
- **Ban**: Checking `if (boss.hp <= 0.5 * maxHp)` after uncapped burst damage (lets high-DPS builds skip Phase 2 or trigger heal bugs).
- **Require**: Hard-clamp HP at the phase threshold (`hp = Math.max(phaseThresholdHp, hp - dmg)`), clear lingering status/DoT ticks, grant brief invulnerability shield during phase telegraph, then unlock Phase 2.

---

## 3. Procedural WebAudio Synthesis Guard (`-8.5dB` 4-Bus Ducking)

`gpt-6.3-astra` excels at synthesizing zero-asset procedural WebAudio (thunder, engines, cannons, footsteps, dark ambient drones). Without bus routing, 10 overlapping procedural oscillators clip past `0 dBFS` into harsh digital distortion.

- Route every procedural sound into **4 master buses**: `Impact/Combat` (`0 dB` priority), `UI/Feedback` (`-2 dB`), `Ambience/Weather` (`-9 dB`), and `BGM` (`-11 dB`).
- Attach a `DynamicsCompressorNode` (`threshold: -10`, `knee: 12`, `ratio: 6`, `attack: 0.003`, `release: 0.15`) before `audioCtx.destination`.
- Enforce **sidechain ducking**: whenever `Impact/Combat` fires a heavy hit or explosion, duck `Ambience` and `BGM` by **`-8.5 dB`** (`15ms` attack, `220ms` exponential recovery).
- Cap identical SFX tags at `maxPolyphony = 4` with `±6%` random pitch detune (`playbackRate` `0.94–1.06`) to eliminate machine-gun ear fatigue.

---

## 4. `272K` Input-Token Cost Cliff Guard (`$8/$40` vs `$16/$60`)

`gpt-6.3-astra` uses full-request tiered pricing: requests exceeding **`272K` input tokens** double input cost (`$8 -> $16/M`) and raise output cost `1.5x` (`$40 -> $60/M`) across the *entire* request.

- **Never inline raw `.gltf` JSON, base64 textures, or 5,000-line minified bundles into conversation context.**
- Keep a compact `SCENE_MANIFEST.json` (`<= 4 KB`: asset IDs, bounding boxes, triangle counts, socket pivots, shader uniforms) as the source of truth between Blender-Python scripts and Three.js/engine code.
- Compact or checkpoint subagent logs before cumulative thread history crosses `220K` tokens.

---

## 5. Verification Checklist Before Declaring Done

- [ ] **60fps Frame Budget**: `drawCalls <= 120`, zero per-frame `new THREE.Vector3()` / GC allocations inside `requestAnimationFrame`.
- [ ] **Ground Contact**: Zero floating meshes (`pivot y === 0.0` at ground plane) and zero NaN velocities on tab-blur (`dt` clamped to `<= 0.05s`).
- [ ] **Feel Check**: Hit-stop (`83–133ms`), Coyote Time (`110ms`) or I-Frames (`300ms`), and `2-Token` enemy attack cap verified via debug overlay.
- [ ] **Audio Headroom**: Simultaneous combat + weather + BGM burst never clips `0 dBFS`, with `-8.5 dB` ducking active.
