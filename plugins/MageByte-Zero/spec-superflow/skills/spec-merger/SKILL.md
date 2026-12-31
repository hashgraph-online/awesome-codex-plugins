---
name: spec-merger
description: Use within an explicitly requested spec-superflow task when asked to synchronize structured capability Delta files into the project baseline.
---

# Spec Merger

If not already current, read `SSF runtime asset read templates/v3.md` for baseline capture. Confirm scope and separate write authorization. Only publish verified behavior. Consult `SSF runtime asset read templates/spec.md` only for missing Delta rules. Compare changes/<name>/specs/<capability>/spec.md with the approved behavior. Never infer removals from free text. Retain Delta files.

Use Delta Purpose only when creating a canonical main spec. The CLI supplies a deterministic default Purpose if omitted. Delta must not overwrite an existing main spec Purpose.

Run `SSF sync <dir> --preview`. If the starting baseline is unknown, stop at preview. Compare the original revision, current baseline and proposed content and affected capabilities. On a conflict preserve both sides and resolve the intended behavior first. Only after authorization apply the reviewed snapshot with `SSF sync <dir> --apply <digest>`. Re-preview on drift. Report actual writes, unchanged items and failures. Do not claim integration or release.

Use `node "<plugin-root>/scripts/spec-superflow.mjs"` for `SSF`. The plugin root is two levels above this file.
