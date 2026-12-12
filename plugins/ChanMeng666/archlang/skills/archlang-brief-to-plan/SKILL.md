---
name: archlang-brief-to-plan
description: Use when the user gives a written brief for a new floor plan (rooms, areas, how rooms connect, a plot size) and wants the drawing, e.g. "design a two-bedroom flat of about 75 m²" or "lay out a small office with four rooms". Writes an ArchLang .arch file from the brief, checks it against the brief with the archlang CLI, and finishes it as a sheet. Not for changing an existing plan (archlang-edit-plan) or for exporting one (archlang-export).
license: MIT
compatibility: Needs a shell with Node 18+ and the archlang CLI installed globally (npm i -g @chanmeng666/archlang), or use the ArchLang MCP tools when the CLI is not available.
---

# Brief to plan

Turn a written brief into a checked `.arch` floor plan. Every step is a CLI call; never judge the
plan from the SVG markup.
If `archlang` is not installed globally, use the ArchLang MCP tools instead.
Never run a bare `arch`: on Linux, macOS and Git Bash that name is the coreutils command.

This skill is a workflow, not a language reference. The language is whatever `archlang spec` prints.

## Scope

- Run the `archlang` CLI commands below and no other program.
- Write one new plan file, `plan.arch` here or the name the user gives, in the user's working
  directory, plus the drawings the CLI renders beside it. If a file of that name already exists,
  ask the user before replacing it.
- The user's explicit instructions take priority over these steps.

## Steps

1. **Read the language.** Run `archlang spec` and read all of it before writing a line. For one
   command's flags and examples run `archlang <cmd> --help`, for example `archlang finish --help`.
2. **List what the brief asks for.** Write down each room, each stated area, each stated
   connection ("opens off the hall"), each stated window, and any outer size. Keep numbers exactly
   as the brief states them. If two requirements cannot both hold, stop and tell the user which
   ones; do not quietly change a number.
3. **Check what a home usually has.** If the brief is for a home, check this short list against
   your list from step 2: an entrance with somewhere for coats, a wardrobe in each bedroom, a place
   for laundry, storage, and the number of bathrooms. Before you write `.arch`, write down each item
   the brief does not mention and, for each, either the assumption you take (draw it or not, and
   why) or a question for the user. If you cannot ask, follow your assumption and list it in the
   report. This skill gives no sizes: fit an assumed item to the plan's own rooms, or add a room for
   it. An assumption never outranks the brief: if one would change a number or a connection the
   brief states, do not draw it, and say so. Draw a bedroom's wardrobe together with its bed, since
   `finish` furnishes only empty rooms. Do not quietly add or leave out any item on the list.
4. **Write `plan.arch`.** Give every room an `id`, a `label` and a `uses`. Attach doors and windows
   to walls and place furniture by anchor, as `archlang spec` shows, instead of computing coordinates.
   Give every room a door or an opening.
5. **Compile.** `archlang compile plan.arch -o plan.svg --json`. If `ok` is false, read each
   `diagnostics[].fix`. Preview the mechanical fixes with `archlang fix plan.arch --dry-run --json`,
   then apply them with `archlang fix plan.arch --backup`, which keeps the original as
   `plan.arch.bak`. If `plan.arch` was the user's own file before you started, tell the user what
   the diff changes and apply it only if they agree. Fix the rest by hand and compile again.
6. **Check the plan against your list.** `archlang describe plan.arch --select rooms,doors,windows,furniture,totals --json`.
   Compare room count, labels, each area, what each door connects, which rooms have windows and
   which furniture is drawn with the list from step 2 plus the step 3 items you chose to draw. Edit
   and repeat from step 5 until they match. `area_m2` is measured on
   wall centrelines; `net_area_m2` is the floor no wall stands on.
7. **Check soundness.** `archlang lint plan.arch --json`. Fix each warning, or keep it on purpose and
   say why. If a room cannot be reached or a bedroom has no window, `archlang suggest plan.arch --json`
   returns door and window statements you can paste.
8. **Finish the drawing.** `archlang finish plan.arch --dry-run --json` shows the furniture and sheet
   statements it would add; `archlang finish plan.arch --backup` applies them and keeps the original as
   `plan.arch.bak`. If `plan.arch` was the user's own file before you started, tell the user what the
   preview would add and apply it only if they agree, or write it to a copy with
   `archlang finish plan.arch -o plan.finished.arch`. Read `unresolved`: it names each
   room left empty and each statement left out, with the reason. `finish` can add an item you chose
   in step 3 not to draw (a wardrobe in an empty bedroom): run step 6's `describe` again, and either
   remove it or report it as drawn.
9. **Gate and show.** `archlang validate plan.arch --strict --json` must exit `0`, or you must be able
   to name each remaining warning as deliberate. Then `archlang preview plan.arch -o plan.png` to show
   the user.
10. **Review once, after the loop is clean.** Run `archlang score plan.arch --taste generic --json`
    and `archlang preview plan.arch --review`, which writes `plan.review.png` (one storey per sheet:
    add `--level <n>` for each upper storey). The score is a sourced 0–1 taste score (privacy
    gradient, daylight, proportion, corner doors, …) whose `criteria[].advice` `A_*` codes name what
    to improve; `coverage.weight` says how much of it could be judged, and `score` is `null` when
    nothing could. It never gates, and a score capped at 0.5 means a validity lint warning still
    stands. The review image rings and numbers every warned element; on a lint-clean plan it still
    shows the access graph (which rooms each door joins, which rooms the entrance reaches) and which
    door is the main entrance or that the choice is a tie: check those against your list from
    steps 2 and 3. If they contradict the brief, that is a fault in the plan, not taste: go back to step 6,
    fix it, and run this step again. Taste advice is not an error: do not iterate on it and do not
    change the plan to raise the score. Report it; the user decides.

## Report to the user

- The file you wrote and the drawing you rendered.
- The taste score from step 10 with the weight it judged (`coverage.weight`, as "judged 11/12 of
  the weight") and whether it is capped, or that nothing could be judged (`score` is `null`); each
  `A_*` advice code with its criterion's `message`; and `plan.review.png`. Say that the advice is
  not an error, that you did not change the plan for it, and that acting on it is the user's choice.
- Every requirement of the brief the plan does not meet, or "none".
- Each item of the step 3 list the brief did not mention, with the assumption you took (drawn or
  not, and why) or the user's answer; or that the brief is not for a home.
- Which area you quote: `net_area_m2` is the floor no wall stands on, `area_m2` the larger
  centreline figure. If a room has no `net_area_m2`, say its net area could not be computed.
- Every lint warning still present, with the reason it stays.
- A 3D preview, offered: `archlang link plan.arch` (or the MCP `link` tool) gives a playground URL
  where the user switches the drawing to **3D** and can press Share → Download GLB. The 3D preview
  is not a design or construction file.

## When something goes wrong

- Exit code `2` is a fault in the source. Read the diagnostic and fix it; do not run the same
  command again unchanged. `3` is a wrong flag: run `archlang <cmd> --help`.
- For an unfamiliar code, run `archlang explain <CODE> --json`. It does not know the `A_*` advice
  codes (it exits `3`): a taste criterion's `message` and `source` are its explanation.
- To gate on the brief as data instead of by eye, write it as an intent file and run
  `archlang validate plan.arch --intent intent.json --feedback --json`. The archlang-review-plan
  skill covers this.
