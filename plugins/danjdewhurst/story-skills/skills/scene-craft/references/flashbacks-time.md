# Flashbacks and time skips

## Enter and return

Use a present sensory trigger the POV actually perceives. Break with `---` or a sharp paragraph transition. Enter mid-action without “she remembered” (see `deep-pov.md`). Echo the trigger on return with new meaning. Resume motion at a cost — lost time, exposed reaction or changed decision.

Record freeform `flashback-to` and the real earlier date. In the flashback scene put everyone shown in the memory under `mentions`, even if present elsewhere. Put the framing action and its present `characters` in a separate scene dated to the frame. This avoids `appears-before-birth` for narrators born after the memory. Check the chapter separately. Distance checks skip flashbacks (`travel-too-far`). Route errors (`route-too-fast`, `route-same-time`) and `clock-backward` still apply. For deliberate reversals add a scoped entry in `continuity/exemptions.md` and rerun `story continuity .` to verify dismissal. Require file or chapter with code.

```yaml
---
type: exemption-log
exemptions:
  - code: clock-backward
    file: scenes/chapter-04-scene-02.md
    reason: "Deliberate flashback to the 1921 wreck."
---
```

## Placement

Never open a chapter with a flashback (`openings.md`). Justify more than one. Deepen current stakes during relative calm. Move interruptions away from cliffhangers. If the memory outweighs the present scene in length or stakes, reconsider the timeline and promote it to a scene. Keep idle history in profiles. Use needed memories in decisions (`scene-sequel.md`).

## Time skips

Bridge with one decisive detail (“By spring, the orchard was a field of stumps.”). Set chapter `time-skip: {from} → {to}`. Mark the interval and events in `plot/timeline.md`. Update character state, custody and knowledge in `continuity/state.md` for each gap.
