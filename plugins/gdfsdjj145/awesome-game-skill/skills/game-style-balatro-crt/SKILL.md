---
name: game-style-balatro-crt
description: "Studio-grade Balatro-inspired CRT Neon Deck & Arcade art-direction skill for Web/WebGL2, Godot 4, and Unity URP. Ships real domain-warped casino plasma + CRT scanline + chromatic aberration shaders (.glsl, .gdshader, .hlsl), 3D tilted embossed card CSS tokens, cascading Chips x Mult scoring choreography, and anti-AI-slop guardrails."
license: MIT (GameSkill Free Studio Masterpiece)
metadata:
  author: GameSkill (gameskill.dev)
  version: "2.0.0"
  tier: free
  engines: "WebGL2 / Canvas, Godot 4, Unity URP"
  preview: "https://gameskill.dev/styles/balatro-crt-arcade"
---

# Balatro CRT Neon Deck & Arcade — Studio Art-Direction Skill

> **Aesthetic North Star:** Tactile late-night arcade casino cabinet meets hypnotic swirling felt, chunky 3D-tilted embossed cards with real edge thickness, razor-sharp semantic color math (`Chips = Electric Cyan`, `Mult = Hot Crimson`, `Gold = Warm Amber`), and restrained CRT scanlines with chromatic aberration jolts ONLY on score peaks.

---

## 1. Bundled Production Assets (Use Directly — Do Not Rewrite From Scratch)

| File | Target | Purpose |
|---|---|---|
| `shaders/casino-swirl-crt.glsl` | WebGL2 / Three.js | Fullscreen domain-warped emerald/crimson plasma + subtle CRT barrel curvature + scanlines + `u_chromaPulse` impact split |
| `shaders/casino-swirl-crt.gdshader` | Godot 4 (`canvas_item`) | Drop onto a fullscreen `ColorRect` behind gameplay & a subtle post-pass overlay |
| `shaders/CasinoSwirlCRT.hlsl` | Unity URP 2D | Ready-to-drop fragment function for URP 2D Sprite/Fullscreen Pass |
| `tokens/balatro-arcade.css` | Web / React / HTML5 | Drop-in CSS custom properties, 3D perspective card tilt, thick bottom card lips, and chunky chip/mult score badges |

---

## 2. Non-Negotiable Semantic Color & Contrast Ladder

Every single pixel on screen MUST obey this strict semantic mapping (players read scoring math in `< 120ms` purely by color):

| Semantic Role | Hex | Rule |
|---|---|---|
| `felt.deep` | `#091a17` | Outer vignette & deep emerald plasma trough |
| `felt.mid` | `#123930` | Mid swirling casino felt wave |
| `felt.crimson` | `#5a1628` | Secondary warm swirl crest (keep `<= 28%` screen energy so cards pop) |
| `card.paper` | `#fff9eb` | Warm ivory cardstock face (NEVER sterile `#ffffff`!) |
| `card.edge` | `#d8ccb4` | 4px–5px physical cardstock bottom thickness lip |
| `card.ink` | `#161826` | Deep indigo-black card text/spades/clubs |
| `math.chips` | `#00b4d8` / `#00f5d4` | Base Chips / Score pill + cyan popups |
| `math.mult` | `#ff3b6b` | Multipliers (`x2`, `+8 Mult`) + hearts/diamonds |
| `math.gold` | `#ffb703` | Triggers, re-triggers, cash, rare foil border |
| `hud.panel` | `#131624` | Dark matte arcade console sidebar (`2px solid #2b314d`, hard `0 5px 0 #07080f` shadow) |

---

## 3. Card Geometry, 3D Perspective Tilt & Spring Physics

Flat rectangles kill the Balatro illusion immediately. Every card/tile MUST implement all 4 tactile layers:

1. **Physical Thickness Lip:** Render a `5px` solid darker bottom lip (`box-shadow: 0 5px 0 #c9baa0, 0 12px 24px rgba(0,0,0,0.48)`) so cards feel like thick laminated arcade plaques.
2. **Idle Sinusoidal Float:** Give every card in hand a unique phase offset (`phase = index * 0.9`) gently rotating `±1.8°` and bobbing `±3px` at `1.8 rad/s` — **zero frames should ever look frozen**.
3. **Interactive Pointer 3D Tilt + Holographic Foil Sheen:**
   ```ts
   // Normalize pointer inside card rect to [-1, 1]
   const nx = ((clientX - rect.left) / rect.width) * 2 - 1;
   const ny = ((clientY - rect.top) / rect.height) * 2 - 1;
   card.style.transform =
     `perspective(700px) rotateX(${(-ny * 12).toFixed(2)}deg) rotateY(${(nx * 14).toFixed(2)}deg) translateY(-10px) scale(1.05)`;
   // Drive specular foil gradient angle directly from nx/ny
   card.style.setProperty('--foil-x', `${50 + nx * 35}%`);
   card.style.setProperty('--foil-y', `${50 + ny * 35}%`);
   ```
4. **Scoring Trigger Punch:** When a card scores, punch `scale = 1.18` + `rotate = (index % 2 === 0 ? -9 : 9)deg` for `110ms`, then spring back smoothly while firing a `0.35` chroma pulse into `u_chromaPulse`!

---

## 4. Cascading Score Choreography (The Secret Sauce)

NEVER calculate and display the final hand total in a single frame! Always step-score sequentially:

1. Walk scored cards left-to-right every **`210ms`**.
2. On each card trigger:
   - Punch card scale & rotation (`+18%`, `±9°`).
   - Spawn a chunky pill popup (`+10` in `#00f5d4` for Chips, `+4 MULT` in `#ff3b6b` for Mult, `x1.5` in `#ffb703` for X-Mult).
   - Escalate synthesized WebAudio harmonic chime pitch by **`+1 semitone`** (`freq = 330 * Math.pow(2, step / 12)`)!
   - Pulse shader `u_chromaPulse = Math.min(1, u_chromaPulse + 0.25 + step * 0.08)`!
3. After the final card scores, hold `140ms`, then slam `Chips × Mult -> Round Score` with a `65ms` hitstop, `trauma = 0.55` screen shake, and a deep resonant bass thump!

---

## 5. Anti-AI-Slop Guardrails (NEVER DO)

- **NEVER** turn CRT scanlines above `18%` alpha or barrel curvature above `0.045` — readability of card suits and numbers always wins over heavy retro distortion.
- **NEVER** draw flat un-shadowed Bootstrap/Tailwind cards on a plain `#111827` solid background.
- **NEVER** use thin 1px muted gray borders on arcade score pills — score badges need bold `2–3px` rims + hard offset drop shadows (`0 4px 0 rgba(0,0,0,0.45)`).
- **NEVER** reuse the exact same audio pitch on sequential card triggers (always escalate `+1 semitone` per trigger).
- **NEVER** leave all cards completely motionless in hand — subtle continuous breathing + tilted hover is mandatory.

---

## 6. Visual Self-Audit Checklist (Before Shipping)

1. Does the background animate smoothly via the domain-warped plasma shader (`casino-swirl-crt`) at 60fps without competing against the ivory card faces?
2. Are Chips (`#00f5d4`), Mult (`#ff3b6b`), and Gold (`#ffb703`) strictly color-separated in the HUD?
3. Does hovering a card produce real 3D perspective tilt + specular sheen + elevated shadow?
4. Does playing a hand step-score card-by-card with rising pitch and shader chroma pulse instead of popping an instant static total?
