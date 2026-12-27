# GameBrain 60 — Free 10-Trick Core Engineering Starter

> **Included Free (10 of 60 AAA Tricks):** `#09 Coyote Time`, `#10 Input Buffering`, `#29 Hitstop`, `#30 Screen Shake`, `#33 Variable Jump Height`, `#41 Telegraphing`, `#42 Invincibility Frames`, `#44 Hitbox`, `#45 Hurtbox`, `#55 Core Loop`.
> **Unlock All 60 Tricks (5 Full Engineering Bibles + CLI API Key):** https://gameskill.dev/game-brain#pricing

---

## 09｜Coyote Time — 土狼时间

- **Trigger & Scope:** Mandatory in EVERY 2D/3D platformer, action-adventure, or jump-enabled FPS.
- **Studio Numeric Constants:**
  - **Standard Window:** `100–120ms` (`6–7` frames at 60fps). Celeste uses ~`83–100ms`; Mario/Hollow Knight range `100–130ms`.
  - **Hard Cap:** Never exceed `160ms` (starts feeling visually broken like walking on air).
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI writes `if (player.isGrounded && jumpPressed) jump()` → 30%+ of ledge jumps feel eaten because humans press Jump 1–4 frames after leaving a ledge.
  - ✅ Explicit countdown timer that ONLY arms when walking/falling off a ledge (NOT after jumping!):
  ```ts
  // Update every fixed tick
  if (player.isGrounded) {
    player.coyoteTimer = 0.11; // 110ms
  } else {
    player.coyoteTimer = Math.max(0, player.coyoteTimer - dt);
  }

  // Consume BOTH coyoteTimer and jumpBufferTimer on execution to prevent double-jumps!
  if (player.jumpBufferTimer > 0 && player.coyoteTimer > 0) {
    executeJump(player);
    player.coyoteTimer = 0;      // CRITICAL: prevent double-jump during coyote window!
    player.jumpBufferTimer = 0;
  }
  ```
- **NEVER DO:**
  - **CRITICAL BUG:** Never forget `player.coyoteTimer = 0` inside `executeJump()` — otherwise tapping Jump twice in 90ms grants a free mid-air double jump!
  - Never arm `coyoteTimer` when the player leaves the ground via jump or knockback; arm it ONLY from `isGrounded` contact.
- **Synergy Map:** Always pair with `#10 Input Buffering`, `#33 Variable Jump Height`, `#34 Apex Hang`, `#35 Corner Correction`.
- **Verification Gate:** Walk off a ledge and press Jump `80ms` after losing ground contact → jump triggers cleanly; press Jump twice within `60ms` → only 1 jump executes.

---

## 10｜Input Buffering — 输入缓冲

- **Trigger & Scope:** Mandatory for jumping, attacking, dodging, parrying, and combo chains in EVERY real-time action or platforming game.
- **Studio Numeric Constants:**
  - **Jump Buffer (before landing):** `120–150ms` (`7–9` frames at 60fps).
  - **Combat Attack / Dodge Buffer (during recovery/hitstun):** `150–220ms` (Dark Souls / Elden Ring use up to `250ms` for deliberate weight; Hades uses `150ms` for snappy flow).
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI checks `if (justPressed('jump') && canJump)` — pressing Jump 2 frames before feet touch the floor drops the input completely.
  - ✅ Timestamped action buffer queue with single-slot overwrite (latest intent wins):
  ```ts
  class InputBuffer {
    private timers = new Map<string, number>();
    push(action: string, windowSec = 0.13) { this.timers.set(action, windowSec); }
    tick(dt: number) {
      for (const [k, v] of this.timers) {
        if (v - dt <= 0) this.timers.delete(k);
        else this.timers.set(k, v - dt);
      }
    }
    consume(action: string): boolean {
      if (!this.timers.has(action)) return false;
      this.timers.delete(action);
      return true;
    }
  }
  ```
- **NEVER DO:**
  - Never let an old buffered attack from `400ms` ago fire AFTER the player took hitstun and changed their mind (clear or shorten combat buffer on hitstun!).
  - Never buffer continuous hold actions—only buffer discrete edge-triggered presses (`justPressed`).
- **Synergy Map:** Pair with `#09 Coyote Time`, `#43 Animation Cancelling`, `#46 Hitstun`.
- **Verification Gate:** Press Jump `100ms` before touching the ground → character rebounds on frame 1 of landing with zero dead frames.

---

## 29｜Hitstop — 命中停顿

- **Trigger & Scope:** Mandatory for melee combat, heavy projectiles, parries, critical hits, and boss phase breaks. Avoid heavy hitstop in competitive online PvP (use local attacker-only micro-hitstop `20–35ms` instead of freezing the whole server).
- **Studio Numeric Constants:**
  - **Light Jab / Fast Hit:** `30–45ms` (`2–3` frames at 60fps).
  - **Heavy Slash / Crit:** `65–95ms` (`4–6` frames).
  - **Parry / Boss Finisher / Shield Break:** `110–160ms` (`7–10` frames).
  - **Enemy Shake During Hitstop:** Vibrate struck enemy sprite `±2–3px` horizontally *during* freeze so the freeze reads as kinetic tension rather than FPS lag!
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI calls `timeScale = 0` globally for `0.2s` → freezes the camera, UI, and audio, making the game look like it crashed or lagged.
  - ✅ Selective simulation freeze (freeze actor physics & animation clock; keep camera trauma shake, hit-flash shader, and audio running):
  ```ts
  // Main loop separates simDt (frozen by hitstop) from fxDt (always live!)
  if (hitstopTimer > 0) {
    hitstopTimer = Math.max(0, hitstopTimer - rawDt);
    // Keep camera shake, particle glow, and victim micro-vibration alive!
    victim.renderOffsetX = Math.sin(clock * 95) * 3;
    updateCameraShake(rawDt);
    return; // Skip actor physics & animation advancement only
  }
  victim.renderOffsetX = 0;
  stepSimulation(rawDt);
  ```
- **NEVER DO:**
  - Never freeze input buffering (`#10`) during hitstop — players frequently input their dodge/combo cancel during hitstop!
  - Never stack hitstop additively on AoE multi-hits (`10 enemies × 70ms = 700ms freeze!`). Always use `hitstopTimer = Math.max(hitstopTimer, duration)`!
- **Synergy Map:** Pair with `#30 Screen Shake`, `#31 Juice`, `#32 Squash and Stretch`, `#03 Hit Confirmation`.
- **Verification Gate:** Hit 5 enemies simultaneously with a cleave → hitstop lasts `~70ms` (not `350ms`), struck enemies flash pure white + vibrate `±3px`, and buffered dodge input executes immediately on freeze end.

---

## 30｜Screen Shake — 屏幕震动

- **Trigger & Scope:** Combat impacts, explosions, heavy landings, boss roars, and shield breaks. Always include a user accessibility slider (`0% / 50% / 100%` Screen Shake Intensity).
- **Studio Numeric Constants (Squirrel Eiserloh Trauma² Model):**
  - Maintain scalar `trauma ∈ [0, 1]`.
  - Actual shake intensity = `trauma²` (quadratic falloff feels explosive at peak and settles cleanly without annoying jitter).
  - Decay rate: `trauma = Math.max(0, trauma - 1.6 * dt)` (full 1.0 trauma settles in `~0.6s`).
  - Max translation offset: `8–14px` (2D) / `0.25–0.45m` (3D); max roll rotation: `1.5°–3.0°`.
  - Add **Directional Punch** (`punchX/Y` along impact vector) for melee hits so shake points *away* from the blow, not just random noise.
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI writes `cam.x += (Math.random() - 0.5) * 20` for 10 frames → harsh high-frequency white noise that causes motion sickness and permanently drifts the camera off-center.
  - ✅ Trauma² + Perlin/Sinusoidal smooth noise + separate render-only camera offset:
  ```ts
  class TraumaCameraShake {
    trauma = 0;
    add(amount: number) { this.trauma = Math.min(1, this.trauma + amount); }
    sample(t: number, dt: number, maxOffset = 12, maxAngleRad = 0.035) {
      this.trauma = Math.max(0, this.trauma - 1.8 * dt);
      const power = this.trauma * this.trauma; // Quadratic curve!
      return {
        ox: Math.sin(t * 47.3) * maxOffset * power,
        oy: Math.cos(t * 53.7) * maxOffset * power,
        rot: Math.sin(t * 39.1) * maxAngleRad * power,
      };
    }
  }
  ```
- **NEVER DO:**
  - Never mutate the camera's true logical target position with shake—apply shake strictly as a temporary render-frame offset.
  - Never trigger screen shake on trivial repetitive actions (like footsteps or standard UI button clicks).
- **Synergy Map:** Pair with `#29 Hitstop`, `#31 Juice`, `#37 Camera Damping`.
- **Verification Gate:** Trigger `add(0.45)` on heavy strike → camera jolts smoothly, returns to exact `(0, 0)` offset within `0.35s`, and zero logical drift accumulates after 50 hits.

---

## 33｜Variable Jump Height — 可变跳跃高度

- **Trigger & Scope:** Mandatory in every 2D/3D platformer and action game with jumping.
- **Studio Numeric Constants:**
  - **Tap-Jump Height vs Full-Hold Height Ratio:** Short hop = `40%–50%` of full jump height.
  - **Cut Multiplier (Option A — Instant Velocity Cut, Hollow Knight / Celeste):** On jump release while rising (`vy < 0`), multiply `vy *= 0.45–0.52`.
  - **Extra Gravity (Option B — Smooth Cut Gravity, Mario):** While rising and jump button NOT held, apply `lowJumpGravityMult = 2.2–2.8×`.
  - **Fall Gravity Asymmetry:** Always make falling gravity **`1.35×–1.65×`** heavier than rising gravity (`fallGravityMult = 1.5`) so jumps feel snappy instead of moon-floaty, and clamp terminal fall speed (`maxFallSpeed = 1.6–2.0× jumpSpeed`).
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI applies one fixed `vy = -500` and symmetric gravity `g = 980` → tapping Jump vs holding Jump gives the exact same floaty arc.
  - ✅ Kinematic height-derived jump math + release cut + asymmetric fall gravity:
  ```ts
  // Derive exact physics from designer-friendly metrics (jumpHeight & timeToApex)!
  const riseGravity = (2 * jumpHeight) / (timeToApex * timeToApex);
  const jumpVelocity = -riseGravity * timeToApex;

  // On jump button released while ascending:
  if (jumpJustReleased && vy < 0) {
    vy *= 0.48; // Crisp variable hop cut
  }
  // Per-tick gravity selection:
  const gMult = vy > 0 ? 1.55 : (!jumpHeld && vy < 0 ? 2.2 : 1.0);
  vy = Math.min(maxFallSpeed, vy + riseGravity * gMult * dt);
  ```
- **NEVER DO:**
  - Never cut velocity when `vy > 0` (already falling) or when launched by a spring pad (track `isJumpAscent` flag so spring pads aren't accidentally cut!).
  - Never use symmetric rising and falling gravity in an action platformer.
- **Synergy Map:** Pair with `#09 Coyote Time`, `#10 Input Buffering`, `#34 Apex Hang`.
- **Verification Gate:** Quick `40ms` tap reaches `~45%` of full jump height; holding jump reaches exact `jumpHeight` in `timeToApex`; descent takes `< 80%` of ascent duration.

---

## 41｜Telegraphing — 攻击预兆

- **Trigger & Scope:** Mandatory for EVERY enemy attack, boss phase transition, environmental hazard, and AoE zone. No unavoidable frame-1 attacks—ever.
- **Studio Numeric Constants (Human Reaction Baseline = ~220–260ms):**
  - **Fast Light Attack Windup:** `300–420ms` (`18–25` frames at 60fps).
  - **Heavy / Unblockable / Boss Cleave Windup:** `550–850ms` (`33–51` frames).
  - **Flash & Audio Sync Cue:** Fire a crisp high-contrast glint/spark + distinct audio "shing!" **`150–180ms` BEFORE active hitbox frame 1** — this single audio-visual cue trains players to parry/dodge by rhythm!
  - **Ground AoE Fill:** Show outer danger ring immediately and fill an inner expanding disc from `0% -> 100%` so players can read the EXACT detonation frame without guessing.
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI deals damage on the very first frame an enemy enters `ATTACK` state (`if (dist < range) player.takeDamage(20)`), making combat an unfair stat-check with zero skill expression.
  - ✅ Strict 3-phase combat state machine (`WINDUP -> ACTIVE -> RECOVERY`) with explicit telegraph glint event:
  ```ts
  type AttackPhase = 'WINDUP' | 'ACTIVE' | 'RECOVERY';
  interface AttackSpec { windupMs: number; glintLeadMs: number; activeMs: number; recoveryMs: number; }
  // Example Boss Heavy Cleave: windup 650ms, glint cue at 480ms (170ms before strike), active 90ms, recovery 520ms
  ```
- **NEVER DO:**
  - Never activate the enemy hitbox (`#44`) during `WINDUP` or `RECOVERY` frames!
  - Never rely purely on a subtle pose change in chaotic multi-enemy fights—combine **silhouette pullback + bright glint spark + distinct audio cue**.
- **Synergy Map:** Pair with `#42 Invincibility Frames`, `#44 Hitbox`, `#48 Counterplay`, `#06 Silhouette Readability`.
- **Verification Gate:** Fight an enemy with eyes mostly watching the player → every incoming strike gives at least `320ms` warning and an unmistakable glint + sound `150ms` before impact.

---

## 42｜Invincibility Frames — 无敌帧

- **Trigger & Scope:** Dodge rolls, dashes, parry windows, wake-up getups, and post-damage mercy periods.
- **Studio Numeric Constants:**
  - **Dodge Roll / Dash I-Frames:** Start on **Frame 1** (`0ms` startup delay — NEVER delay dodge i-frames by 100ms, it feels horribly unresponsive!) and last **`250–380ms`** (`15–23` frames at 60fps; Elden Ring medium roll ≈ `433ms`, Hades dash ≈ `220–260ms`), followed by `120–180ms` vulnerable recovery so spamming dodge blindly gets punished (`#48`).
  - **Post-Hit Mercy I-Frames (2D Action):** `650–1000ms` with `60ms` sprite blink cadence so contact-damage enemies cannot delete 100% HP in 4 frames.
  - **Hurtbox Toggle:** Disable the actor's **Hurtbox (`#45`)** during i-frames while keeping **World Physics Collision** active (so players pass through enemy attacks without clipping through solid arena walls!).
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI moves the player fast during a dodge without disabling the hurtbox → rolling straight through a boss sword sweep still hits the player ("phantom hit" rage!).
  - ✅ Explicit `hurtboxActive` gate decoupled from wall physics + ghost-afterimage visual cue:
  ```ts
  function isHurtboxActive(player: Player): boolean {
    return player.iframeTimer <= 0 && player.mercyTimer <= 0;
  }
  function startDodge(player: Player, dir: Vec2) {
    player.state = 'DODGE';
    player.iframeTimer = 0.30; // Immediate frame-1 i-frames (300ms)
    player.dodgeRecoveryTimer = 0.16; // Vulnerable tail prevents brainless spam
    player.ghostTrailActive = true;
  }
  ```
- **NEVER DO:**
  - Never disable wall/floor colliders during dodge i-frames (player rolls straight out of the level!).
  - Never let dodge i-frames cover 100% of total dodge duration including cooldown (creates infinite invulnerability spam).
- **Synergy Map:** Pair with `#41 Telegraphing`, `#43 Animation Cancelling`, `#45 Hurtbox`, `#26 Oneshot Protection`.
- **Verification Gate:** Roll directly into an active boss sweep during the first `250ms` of dodge → `0` damage taken, ghost silhouette renders clearly, and player cannot clip through arena walls.

---

## 44｜Hitbox — 攻击判定框

- **Trigger & Scope:** Every melee weapon swing, projectile, shockwave, and hazard.
- **Studio Numeric Constants:**
  - **Player Generosity Law:** Make **player** attack hitboxes **`10%–20%` LARGER** than the visible weapon blade/arc so close-call strikes feel satisfying.
  - **Enemy Fairness Law:** Make **enemy** attack hitboxes **`10%–15%` SMALLER** than the visible blade/fireball so near-misses feel heroic rather than "bullshit phantom range!"
  - **Multi-Hit Deduplication:** Every attack instance MUST hold a `hitEntityIds = new Set<string>()` so a `90ms` (5-frame) active sword arc hits each enemy **EXACTLY ONCE**, not 5 times!
  - **Swept / Continuous Collision:** For fast swings or thin projectiles moving `> radius` per tick, use swept segment/capsule checks so projectiles never tunnel straight through thin targets.
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI checks overlap every frame with no `hitSet` → a single sword swing deals `20 × 6 frames = 120` damage instantly, or uses the full sprite bounding box as the hitbox (huge invisible empty corners hit the player!).
  - ✅ Dedicated tight hitbox shape + per-swing `hitSet` deduplication + debug overlay toggle (`F3`):
  ```ts
  interface ActiveHitbox { id: string; shape: Rect | Circle; damage: number; hitTargets: Set<string>; }
  function evaluateHitbox(hb: ActiveHitbox, targets: Actor[]) {
    for (const t of targets) {
      if (!isHurtboxActive(t) || hb.hitTargets.has(t.id)) continue;
      if (intersects(hb.shape, t.hurtbox)) {
        hb.hitTargets.add(t.id); // Guaranteed 1 hit per swing!
        resolveCombatHit(hb, t);
      }
    }
  }
  ```
- **NEVER DO:**
  - Never reuse the character's movement/wall physics collider as their attack hitbox.
  - Never leave a hitbox active on frame 0 of windup or after an attack is interrupted by hitstun (`#46`) or cancel (`#43`).
- **Synergy Map:** Pair with `#45 Hurtbox`, `#41 Telegraphing`, `#43 Animation Cancelling`.
- **Verification Gate:** Toggle hitbox debug view → player swing visibly extends slightly past blade tip, enemy swing sits tightly inside visible danger glow, and 1 full swing hits a stationary dummy exactly `1` time.

---

## 45｜Hurtbox — 受击判定框

- **Trigger & Scope:** Every damageable character, boss part, destructible prop, and weakpoint.
- **Studio Numeric Constants:**
  - **Player Hurtbox Shrink:** Shrink player hurtbox to **`65%–80%`** of visual sprite width/height (in bullet-hell / shmups, shrink to a tiny visible `4–6px` center core!).
  - **Enemy Hurtbox Generosity:** Keep enemy hurtboxes **`100%–112%`** of visual silhouette so shots grazing shoulders/horns register cleanly.
  - **3-Layer Separation (Mandatory):** Every actor has 3 independent shapes:
    1. `EnvironmentCollider` (walls, floors, slopes)
    2. `Hurtbox` (vulnerable regions — toggled off by `#42 I-Frames`)
    3. `Hitbox` (outgoing active damage shapes)
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI uses 1 single `BoxCollider` for walls AND taking damage → players get hit by bullets grazing their flowing cape and can't roll through attacks without falling through the floor.
  - ✅ Explicit multi-layer collision masks (`LAYER_WORLD`, `LAYER_PLAYER_HURTBOX`, `LAYER_ENEMY_HITBOX`) with optional localized weakpoint hurtboxes (`damageMult: 2.0`).
- **NEVER DO:**
  - Never put decorative capes, floating hair, weapon trails, or idle bobbing hats inside the player's hurtbox!
  - Never let friendly projectiles collide with the player's own hurtbox.
- **Synergy Map:** Pair with `#44 Hitbox`, `#42 Invincibility Frames`, `#02 Bullet Magnetism`.
- **Verification Gate:** Graze the outer edge of the player's cape/hat with an enemy projectile → `0` damage; graze the outer shoulder of an enemy → clean hit registered.

---

## 55｜Core Loop — 核心循环

- **Trigger & Scope:** THE architectural foundation of EVERY game. Must be crisp, self-reinforcing, and playable in **15–60 seconds** per cycle!
- **Studio Numeric Constants (3-Step Micro-Loop Standard):**
  Every game MUST articulate and code a crystal-clear **3-Beat Micro-Loop** (`Action -> Feedback/Reward -> Decision/Upgrade -> Stronger Action`) where 1 full cycle takes **`15–60s`**:
  - *Action Roguelike (Hades):* Fight Room (`30s`) → Pick 1-of-3 Synergistic Boon (`10s`) → Enter Chosen Next Room (`#54`).
  - *Survival / Crafting:* Gather/Explore (`45s`) → Craft New Tool/Defense (`15s`) → Survive Harder Night / Reach Deeper Biome (`#52`).
  - *Puzzle / Arcade:* Read Board → Execute Chain/Combo (`#31`) → Score Multiplier & Next Escalating Board.
  - **Time-to-First-Fun:** Player MUST execute their primary Core Loop verb within **`< 10 seconds`** of clicking Play!
- **❌ Default AI Mistake vs ✅ Production Implementation:**
  - ❌ Default AI builds disconnected features (a walking controller, a random menu, an endless enemy spawner with no upgrade/decision beat) so there is zero pull to keep playing after 30 seconds.
  - ✅ Model the Core Loop explicitly as a finite state machine (`PLAY_ENCOUNTER -> REWARD_CHOICE -> PREP_NEXT -> PLAY_ENCOUNTER`) with telemetry tracking average cycle duration and player choice rate!
- **NEVER DO:**
  - Never let downtime (menus, loading, unskippable animations, walking empty halls `#11`) exceed `30%` of total Core Loop time!
  - Never ship a loop whose reward doesn't tangibly change how the NEXT iteration plays.
- **Synergy Map:** Anchors `#56 Meta Loop`, `#57 Flow Channel`, `#58 Horizontal Progression`, `#60 Economy Faucet`.
- **Verification Gate:** Time a fresh player from launch to completing 2 full Core Loop cycles → first verb occurs in `< 10s`, cycle 1 completes in `< 60s`, and cycle 2 visibly incorporates the reward/upgrade from cycle 1.
