# Debug a transition

Use an isolated fixture and the project's existing motion settings. Record the
trigger, intended end state and real-time behavior first. Test the first run,
repetition, interruption and reversal at halfway. A still frame cannot prove
that a transition works.

## Inspect at 0.1× speed

Replay the affected transition at 10% in the browser animation inspector.
Scrub the first frame, handoff and last frame. With browser animations, run
this immediately after triggering in a disposable preview. Scope it to the
affected subtree. Restore playback in the same inspector session.

```js
const effects = target.getAnimations({subtree:true});
const rates = effects.map(a => a.playbackRate);
effects.forEach((a,i) => a.updatePlaybackRate(rates[i] / 10));
// Inspect, then restore before repeating at normal speed.
effects.forEach((a,i) => a.updatePlaybackRate(rates[i]));
```

Newly mounted effects and JavaScript-driven springs may be absent. Use the
runtime's local playback controls or scrub a recording frame by frame. Never
change production durations to make the test pass.

| Symptom | Check and try in the authorized scope |
|---|---|
| First open jumps, later opens work | Measure content after mount and font load. Start from the current rendered height, then release to intrinsic sizing. |
| Closing text disappears too soon | Keep the exiting layer mounted until completion. Remove it from tab order, return focus and handle cancellation. |
| Rapid toggles snap or show stale icons | Retarget from the current position. Cancel obsolete completion handlers and keep a stable icon box during the swap. |
| Shared element doubles or flashes | Check identity and transform origin, competing fades and whether both endpoints exist during handoff. |
| Drag overshoots or traps scroll | Compare slow release, flick, reverse and pointer cancel. Check axis intent, velocity units, bounds after resize and snap destination. Clamp to reachable targets and offer keyboard controls. |

Repeat at 1× with normal and reduced motion. Verify focus, hit targets,
scroll, final state and cleanup when duration is zero. Record the failing
interaction and matched replay after an authorized fix. Label unobserved
frames and performance claims as unverified.
