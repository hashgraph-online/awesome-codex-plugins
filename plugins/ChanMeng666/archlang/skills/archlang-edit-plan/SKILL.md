---
name: archlang-edit-plan
description: Use when the user wants to change an existing ArchLang .arch floor plan, e.g. "make the bedroom 1 m wider", "add a bathroom next to the hall", "move the front door to the south wall", "merge the kitchen into the living room". Reads the plan's facts with the archlang CLI, makes the smallest edit that does the job, and re-verifies. Not for writing a plan from a brief (archlang-brief-to-plan).
license: MIT
compatibility: Needs a shell with Node 18+ and the archlang CLI installed globally (npm i -g @chanmeng666/archlang), or use the ArchLang MCP tools when the CLI is not available.
---

# Edit an existing plan

Change a `.arch` file without breaking what already works.
If `archlang` is not installed globally, use the ArchLang MCP tools instead.
Never run a bare `arch`: on Linux, macOS and Git Bash that name is the coreutils command.

This skill is a workflow, not a language reference. Run `archlang spec` for the language and
`archlang <cmd> --help` for a command's flags.

## Scope

- Run the `archlang` CLI commands below and no other program.
- Change the one `.arch` file the user asked you to edit (`plan.arch` below). If the user has not
  named it, ask. Besides it, write only the working copy `new.arch`, the drawings the CLI renders and the `.bak` copy that
  `--backup` keeps.
- The user's explicit instructions take priority over these steps.

## Steps

1. **Record the starting state.** Run `archlang validate plan.arch --json` and
   `archlang describe plan.arch --select rooms,totals --json`. Keep both results and the file's
   text as the baseline for the final comparison. If the plan already has errors, tell the user before you edit.
2. **Choose the locks, then check the edit.** Before you edit, list the ids the request does not
   name: those are the locks. For a change to one top-level `let`, ask first, with nothing written:
   `archlang impact plan.arch --set NAME=value --lock <ids> --json`. For any other edit, make it in a
   copy `new.arch` and check it after: `archlang impact new.arch --against plan.arch --lock <ids>
   --json`. Exit `2` with `E_LOCKED_ELEMENT_CHANGED` names a locked element the edit moves: change the
   edit, not the lock. If no edit does what was asked with the locks still, the request
   contradicts the plan: see "When the request contradicts the plan" below. A lock names elements
   by the `id=` written in the source (an unnamed one is refused with `E_LOCK_UNNAMED`).
   Keep `new.arch` next to `plan.arch` so relative imports resolve from the same directory.
   Read `diagnostics.broke` even when impact exits 0. If `diagnostics.broke` contains a validity warning
   introduced by this edit, stop. Examples include a room with no route or door (`W_ROOM_UNREACHABLE`,
   `W_ROOM_DISCONNECTED`), a room or wall outside the shell (`W_ROOM_OUTSIDE_SHELL`, `W_WALL_OUTSIDE_SHELL`),
   an opening longer than its wall (`W_OPENING_LONGER_THAN_WALL`) or floor area with no owner
   (`W_FLOOR_UNASSIGNED`). Do not write the copy back to `plan.arch`. In your report, name the affected
   element, give the measured gap and the nearest valid change (for access, say which route or connection
   is missing). Wait for the user to decide.
3. **Read only what the change touches.** `archlang describe plan.arch --room <ids> --json` returns
   those rooms with the doors, windows and furniture that touch them.
   `archlang describe plan.arch --select freedom --json` says which positions the author typed
   (`absolute`) and which the compiler derives. Change a typed number; a derived one moves by
   itself when the thing it depends on moves.
4. **Read the language for the forms you will write.** `archlang spec`.
5. **Make the smallest edit in `new.arch`.** Change the statements the request names and leave the rest as they
   are: same ids, same order, same comments. Do not reformat the file and do not rewrite
   statements you were not asked to change. When a room changes size, check the walls, doors,
   windows and neighbouring rooms that share its edges.
6. **Check the copy without writing a drawing.** Run `archlang compile new.arch --json`. If `ok` is false, preview the
   mechanical fixes with `archlang fix new.arch --dry-run --json` and read the diff before you apply
   them with `archlang fix new.arch --backup`.
7. **Move furniture out of the way if needed.** If the edit pushed a piece into a wall, a doorway
   or a door swing, `archlang repair new.arch -o new.arch` moves it. Read `unresolved` for the pieces
   it could not move.
8. **Verify the change and nothing else.** Run the two commands from step 1 on `new.arch`, then compare
   the final copy with the original using `impact` with `--against plan.arch` and the same locks.
   Apply the stop rule from step 2 before copying the checked text to `plan.arch`. The rooms you meant to change differ as
   intended. Every other room has the same area and the same connections. No diagnostic is new
   unless the request causes it; if one is, tell the user. A new diagnostic that means the request
   cannot hold (a room outside the outline, a door that does not fit its wall) is a contradiction:
   see "When the request contradicts the plan" below. After writing the checked copy back to `plan.arch`,
   run `archlang compile plan.arch -o plan.svg`. For a warning-free export, `compile --strict` checks
   compile and lint warnings across the whole plan and export warnings on the storeys it renders.
9. **Refresh the sheet if the drawing grew.** `archlang finish plan.arch --dry-run --json` shows what
   is missing. If it reports that the drawing no longer fits the authored `paper` or `scale`,
   `archlang finish plan.arch --reissue -o issued.arch` writes a copy in which only those two
   statements are replaced. Tell the user what the preview shows before you replace their `paper`
   or `scale`, and use the copy unless they ask you to change their file.
10. **Review once, at the end.** Run `archlang score plan.arch --taste generic --json` and
    `archlang preview plan.arch --review`, which writes `plan.review.png` (one storey per sheet: add
    `--level <n>` for each upper storey). Run them when
    `archlang validate plan.arch --strict --json` exits `0`, or you can name each remaining warning
    as deliberate. If strict is not clean only because of warnings the plan carried before your
    edit, still run them once: the score is then capped at 0.5 (`capped` is `true`). Do not fix
    warnings the request did not cause to make it clean. The score is a sourced 0–1 taste score
    (privacy gradient, daylight, proportion, corner doors, …) whose `criteria[].advice` `A_*` codes
    name what to improve; `coverage.weight` says how much of it could be judged, and `score` is
    `null` when nothing could. It never gates, and a score capped at 0.5 means a validity lint
    warning still stands. The review image rings and numbers every warned element; on a lint-clean
    plan it still shows the access graph (which rooms each door joins, which rooms the entrance
    reaches) and which door is the main entrance or that the choice is a tie: check that the edit
    did not change them unless the request asked for it. If it did, that is a fault in the edit, not
    taste: go back to step 5, fix it, and run this step again. Taste advice is not an error, and it
    may predate your edit: do not iterate on it and do not make edits the user did not ask for to
    raise the score. Report it; the user decides.

## When the request contradicts the plan

If the request cannot hold with the plan (the numbers do not add up, a room would leave the
outline, a door does not fit its wall), stop before you edit. If you have already edited `new.arch`,
leave `plan.arch` at its step-1 text while you ask. Discard the proposed edit. The backup `new.arch.bak`
belongs to the working copy and may already contain the edit. If you have already written to
`plan.arch` (a second pass from step 10, for example), first restore `plan.arch` to the text you kept at
step 1 (not a `.bak`, which may already hold your edit), so the file is unchanged while you ask. Tell the user which two numbers clash and by how
much, for example "a 6 m and a 7 m room do not fit a 12 m outline (on centrelines): 1 m short",
and offer the choices, for example shrink one room, enlarge the outline or drop a room; for a door,
a narrower door or another wall. Change nothing until the user picks one. If the user skips the
question, does not pick or does not answer, `plan.arch` stays as it was at step 1: list the
contradiction as open in your report. Do not pick a default for them.

## When another agent may edit the same file

Pass the file's current revision as `--expected-hash <hash>`, as in
`archlang fix plan.arch --expected-hash <hash> --json`. The `--json` result of each command that
rewrites the file (`fix`, `finish`, `repair -o plan.arch`, `fmt --write`) says which hash that is:
`source_hash` is the file as the command read it, and `written_hash` the file once the command has
written it. A result that hands you rewritten text instead (`repair --json`, a `--dry-run`, or the
MCP `repair`, `fix` and `finish` tools) gives `output_hash`, the file's revision once you write that
text to it unchanged. `archlang fmt plan.arch --json` reports `source_hash` without writing, even
when it refuses a plan that does not parse (exit `2`, `ok: false`, `parsed: false`). If the
file changed since, the command writes nothing and exits `4` with `E_STALE_SOURCE`: read the file
again, redo your edit on what is there now, and use the new hash. This narrows the window for a
clash; it is not a lock.

## Report to the user

- The statements you changed, as a short diff.
- Before and after for the facts the request is about (for example the room's area).
- Any new warning, and whether the request causes it.
- Any contradiction the user has not settled, with the two numbers and the gap.
- The taste score from step 10 with the weight it judged (`coverage.weight`, as "judged 11/12 of
  the weight") and, if it is capped, the warnings that cap it; or that nothing could be judged
  (`score` is `null`). Each `A_*` advice code with its criterion's `message`, and `plan.review.png`.
  Say that the advice is not an error, that it may predate your edit, that you made no edit for it,
  and that acting on it is the user's choice.

## When something goes wrong

- Exit code `2` is a fault in the source: read the diagnostic, do not retry unchanged. `3` is a
  wrong flag: run `archlang <cmd> --help`.
- `archlang explain <CODE> --json` explains a diagnostic code. It does not know the `A_*` advice
  codes (it exits `3`): a taste criterion's `message` and `source` are its explanation.
- If the request needs a new door or window and you are unsure where it can go,
  `archlang suggest plan.arch --json` returns candidates with the reason for each.
