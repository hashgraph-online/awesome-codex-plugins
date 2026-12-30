---
name: combat-input-buffer
description: "Implement a crisp Action/Fighting Combat Input Buffer (120–180ms TTL, latest-wins 1-slot queue, Frame-1 recovery consumption) so early attack/dodge presses during swing recovery chain seamlessly without dropped inputs or mashed input lock-in."
license: "MIT"
---

# Combat Input Buffer & Action Recovery Queue (EP37)

## Why Naive Action Games Feel "Unresponsive" and "Eat Inputs"
Humans naturally press the next attack button `40ms–140ms` *before* the current sword recovery animation finishes. Naive combat scripts check `if (state === 'idle' && pressed('Attack')) startAttack()`, which silently discards every single press arriving even 1 frame (`16.7ms`) early. Players blame the keyboard or call the combat "clunky" and "input-eating."

Production action games (*Black Myth: Wukong*, *Elden Ring*, *Devil May Cry*, *Street Fighter 6*) capture early presses inside a short **Input Buffer Queue** and execute them automatically on **Frame 1** the recovery or cancel window opens.

## 4 Production Input Buffer Rules

1. **Rule 01 — Capture Early Presses With Strict TTL (`120–180ms`)**:
   - Store early inputs pressed during `startup`, `active`, or `recovery` with a countdown timer (`remainingTtlMs = bufferWindowMs`, typically `150ms = 9f @ 60fps` for Souls/action, `83ms = 5f` for fighting links).
   - Tick `remainingTtlMs -= dtMs` every fixed physics step and discard expired entries cleanly so a press from `0.5s` ago never fires unexpectedly after a stun or cutscene.
2. **Rule 02 — Single-Slot Latest-Wins Overwrite (Never Stack Mashed Queues)**:
   - Keep **at most 1** buffered combat action. If the player presses Attack, then panics and presses Dodge `40ms` later, **overwrite** the buffer slot with Dodge!
   - FIFO multi-slot queues trap players in 4 uncancelable swings after frantic mashing.
3. **Rule 03 — Frame-1 Auto-Consume on Recovery End (or Cancel Frame)**:
   - On the exact tick `moveElapsedMs >= totalMoveMs` (or when entering a cancelable window), immediately inspect the buffer slot; if `remainingTtlMs > 0`, consume it on **Frame 1** with zero dead idle frame in between.
4. **Rule 04 — Flush Buffer on Hit-Stun / State Interrupts (Optional Safety)**:
   - Clear offensive buffered inputs when the player is knocked down or enters dialogue, while optionally preserving defensive dodge buffers out of light hit-stun.

## Minimal 60Hz Reference (TypeScript / Godot 4 / Unity C#)

```ts
interface BufferedAction {
  kind: 'attack' | 'dodge';
  remainingTtlMs: number;
}

const BUFFER_WINDOW_MS = 150; // ~9 frames @ 60fps
let buffered: BufferedAction | null = null;

export function onCombatButtonPressed(kind: 'attack' | 'dodge', inLockState: boolean): void {
  if (!inLockState) {
    executeActionNow(kind);
    return;
  }
  // Latest-wins single-slot overwrite prevents mashed-queue lock-in
  buffered = { kind, remainingTtlMs: BUFFER_WINDOW_MS };
}

export function stepCombatBuffer(dtMs: number, recoveryJustEnded: boolean): void {
  if (buffered) {
    buffered.remainingTtlMs -= dtMs;
    if (buffered.remainingTtlMs <= 0) buffered = null;
  }

  if (recoveryJustEnded && buffered) {
    const next = buffered.kind;
    buffered = null;
    executeActionNow(next); // Frame-1 seamless combo chain!
  }
}
```

## Verification Checklist
- [ ] Pressing Attack `100ms` before recovery ends chains smoothly into Hit 2 on Frame 1 with `0ms` idle gap.
- [ ] Pressing Attack `400ms` early expires cleanly before recovery ends (zero stale ghost swings).
- [ ] Mashing Attack 4 times during a single swing buffers at most 1 follow-up swing, and pressing Dodge last overwrites the buffered Attack.
- [ ] Across a 200-trial human timing benchmark, `150ms` buffering raises combo chain success from `<35%` (naive `0ms`) to `>85%`.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/combat-input-buffer](https://gameskill.dev/labs/combat-input-buffer?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-feel-card-ux-kit](https://gameskill.dev/pro/combat-feel-card-ux-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
