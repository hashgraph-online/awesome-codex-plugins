---
name: roguelike-deck-trap-audit
description: "Battle-tested architecture & balance audit contracts extracted from 2 months (59,094 LOC, 736 tests) of a real Steam Godot 4 roguelike deckbuilder. Eliminates the 3 hidden traps LLMs always ship — deck dilution inversion where starter decks beat built decks (34/40 trap cards), tween-fighting sluggish hand cards (120Hz damped spring + <1ms drag cancel), and flat mono combat audio (4-bus stereo panning + dynamic impact ducking)."
license: "MIT"
---

# Roguelike Deckbuilder 2-Month Graduation Contract

Extracted directly from 2 months (`59,094` lines of Godot 4 GDScript, `736` automated tests) of building a commercial Steam martial-arts roguelike deckbuilder. Use this skill whenever auditing or upgrading an AI-coded roguelike deckbuilder before launch.

---

## 1. Deck-Dilution Inversion Audit (Kill "Skip Every Card" Trap Decks)

**The Silent Killer**: In an uncalibrated AI-generated roguelike, running a 120-seed headless simulation frequently reveals **build inversion** — e.g., a pure starter deck (`G0`, taking zero new cards) clears Act 3 at **50%**, while a "built" deck (`G3`) drops to **17%** because **34 of 40 pool cards are net-negative deck dilution traps**.

### Mandatory Simulation Gate
Run a deterministic same-seed matrix across `>= 100` runs comparing:
- `G0` (Starter Deck only — zero card picks)
- `G1` (Mid-build / Act 1 picks)
- `G3` (Target archetype deck)

**Pass Invariants**:
1. **Starter Ceiling**: `G0` Act-3 clear rate MUST be `<= 10%` (target `~3%`) — skipping every card must lose to scaling bosses.
2. **Build Payoff**: `G3` clear rate MUST exceed `G0` by at least `+35%` (target `>= 50%`).
3. **Zero Negative-EV Trap Cards**: Audit each card's marginal win-rate & damage-taken delta across Act 1–3; **0% of starter-pool cards** may strictly worsen win rate when added to their intended archetype (`34/40 -> 0/40`).
4. **First-Turn Brick Proof**: Across `300` opening hands, guarantee `0%` unplayable dead-hand draws.

---

## 2. Slay-the-Spire 120Hz Damped-Spring Hand Physics (< 1ms Cancel)

**The Silent Killer**: LLM card hands chain competing `Tween` animations on hover, drag, and re-layout. Rapidly sweeping the mouse across cards causes velocity snapping, sticky hover flicker, and `15–38 ms` frame spikes on drag cancel.

### Mandatory Physics & Interaction Contract
1. **Framerate-Independent Exponential Spring**: Replace competing position/rotation/scale tweens with a critically damped spring updated on `_process(dt)` that automatically calls `set_process(false)` once settled (`0` idle CPU overhead; `0` dropped frames at 1080p, `avg <= 7ms`).
2. **Multi-Modal Input Coexistence**: Support **press-drag-release**, **click-to-pick-then-click-target**, **double-click quick cast**, **single-click swap card**, and **right-click / ESC instant cancel** simultaneously without rebuilding the hand tree (`cancel latency <= 1.0 ms`, reduced from `15–38 ms` via in-place transform reset).
3. **17-Segment Bezier Aim Arrow & Clear Battlefield**: When dragging an attack card past play threshold (`drag_slop <= 7 px`), anchor the card cleanly at bottom-center so the enemy HP preview and battlefield stay 100% unobstructed, rendered with a 17-segment Bezier arc and magnetic corner brackets.
4. **4 Distinct Card-Type Exit VFX**:
   - Attack/Skill: `0.31s` arc into discard pile with pile spring bounce;
   - Power/Buff: dissolve into hero aura;
   - Exhaust/Temp: mid-air ember burst;
   - Signature/Ultimate: vertical ascent burst + commit shockwave ring.
5. **Contact-Frame Hit-Stop + Parabolic Damage Fountains**: Trigger slash VFX + white flash on the **pre-hitstop contact frame**, and launch multi-hit damage numbers on parabolic gravity arcs so rapid multi-hits never overlap into unreadable blobs.

---

## 3. Studio Audio Bus Topology & Zero-Text First-2-Minutes Onboarding

### Audio Bus Invariants
- **Master Bus** (brickwall safety limiter) <- `Music`, `Ambient` (`-24 dBFS` seamless loops), and `SFX` (glue compressor + limiter) <- 4 spatial panning sub-buses (`SFX_L`, `SFX_SL`, `SFX_SR`, `SFX_R`).
- **Combat Stereo Panning**: Hero hits/blocks/buffs pan slightly left (`-0.16` to `-0.26`); enemy impacts pan right (`+0.26`); card draw sweeps left-to-right; discard sweeps right.
- **Anti-Phasing & Multi-Variant Pools**: Enforce an `18 ms` same-sound guard and `3–4` recorded variants per high-frequency action (`hit`, `slash`, `whoosh`, `card`, `draw`) to kill machine-gun monotony.
- **Dynamic Impact Music Ducking**: Duck BGM cleanly on heavy hits (`-2.5 dB`), crits (`-3.8 dB`), shield breaks (`-3.2 dB`), ultimates (`-5.5 dB`), and KOs (`-8.5 dB`).

### First-2-Minutes Zero-Wall-of-Text Onboarding
- Replace multi-line formula walls with an always-visible **hover-preview resonance bar**: hovering ANY hand card immediately pulses the exact synergy gems/seals it will charge (teaching the core combo loop with zero tutorial walls).
- Keep tutorial dim scrims warm and light (`alpha <= 0.25`, never `0.50+` dark modal walls) and compress post-combat reward/map transitions (`<= 0.36s`) so players never wait on sluggish UI locks.
