---
name: checking-bgs-modpack-health
description: Read an installed MO2 modpack's health in one command and produce a Chinese report with a rendered diagnostic view, visible overlap map, plugin missing masters, xEdit breaking conflicts and confirmed missing assets. Triggers - "整合包健康体检", "检查我的整合包", "MO2 health check", "audit my modpack". Not an automatic repair tool.
---

# Check an installed MO2 profile

## Run the check

Use the exact existing MO2 root and profile. When the user asks for a check and doesn't choose a location, use the built-in Fallout 4 interior or Skyrim SE Riverwood view. This only exercises the managed preview, not the game or a player's save. No installation, load-order changes or automatic repairs.

```powershell
python -B tools/bgs-mod-compare/health.py --root "$instance" --profile "$profile" --out "$newReportDirectory" --top 5 --sample 24
```

Choose an unused output directory outside the game and MO2 instance. For a particular room or grid, supply `--view` with a camera JSON **file** as in `comparing-bgs-mod-visuals`. The same managed Windows prerequisites apply. A full check uses a new no-save clone, requires an already authorized T3 full-control MO2 server, and starts the organizer through the canonical supervisor; never raise permissions in the agent. Follow the host's resource queue (Data, then disk reservation, then CPU where available). Do not take a separate organizer slot. Never close a pre-existing session; the script can report limited live diagnostics instead.

## Interpret evidence

Read `REPORT.md` and `health.json` before advising. Inspect `scene.png` and `coverage.png` when produced. The highlighted pixels show surfaces bound to the listed conflicting assets, not damage. `--top` limits the number of displayed conflict rows, while `--sample` limits the xEdit REFR sample. This is not a whole-plugin scan. Do not infer missing masters from an unavailable broker, a missing file from a renderer limitation, or a broken installation from a normal asset override. A failed session or a profile whose selected value cannot be proven restored requires inspection of the run journal. Never delete a directory based only on its name.

For Skyrim SE, treat FE slot counts as the effective light-plugin count, not the number of `.esl` filenames. BSA members count as providers. A generated LOD tile lookup, a failed optional texture probe, or a renderer fallback is not proof of a broken installation. The report does not load native SKSE plugins or certify their compatibility. Separate the landscape probe counts from paths that actually caused a skipped model.
