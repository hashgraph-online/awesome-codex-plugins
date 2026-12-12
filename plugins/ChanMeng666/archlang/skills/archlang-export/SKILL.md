---
name: archlang-export
description: Use when the user wants an ArchLang .arch floor plan delivered as files, e.g. "export this plan as PDF", "give me a DXF for CAD", "a PNG I can paste into a document", "one sheet per floor", "print it at 1:50 on A3". Covers SVG, PNG, PDF and DXF output, paper size and scale, multi-storey plans and batches, through the archlang CLI, or through the ArchLang MCP tools and the Playground where the CLI cannot run. Not for writing or changing the plan itself.
license: MIT
compatibility: Needs a shell with Node 18+ and the archlang CLI installed globally (npm i -g @chanmeng666/archlang), or use the ArchLang MCP tools when the CLI is not available. PNG and PDF need optional packages that the CLI can install with --install.
---

# Export a plan

Produce drawing files from a `.arch` plan.
If `archlang` is not installed globally, use the ArchLang MCP tools instead.
Never run a bare `arch`: on Linux, macOS and Git Bash that name is the coreutils command.

This skill is a workflow, not a language reference. `archlang compile --help` lists every format and
flag; `archlang spec` describes the `paper` and `scale` statements.

## Steps

1. **Check the plan compiles.** `archlang compile plan.arch --json` writes nothing and reports `ok`
   and the diagnostics. Do not export a plan with errors; fix it first.
2. **Make sure it is a sheet.** A plan with no `paper` statement has no physical size.
   Preview first, writing nothing: `archlang finish plan.arch --only sheet --dry-run --json` shows the
   sheet statements the plan lacks (paper, scale, dimensions, title block, room schedule, legend) in
   `changes[]` and `diff`. Tell the user what it would add, and ask before adding it. If the user
   agrees, write the result to a copy and leave their file as it is:
   `archlang finish plan.arch --only sheet -o plan.sheet.arch`. Then export from `plan.sheet.arch`.
   If the user would rather not add them, export `plan.arch` as it is and say the sheet has no paper
   size of its own. A declared scale then prints as NOT TO SCALE.
3. **If the user names a paper size or a scale,** set the `paper` and `scale` statements in a
   copy of the plan, not in the user's file, and compile the copy again. If the drawing does not
   fit the sheet the plan declares,
   `archlang finish plan.arch --reissue -o issued.arch` writes a copy in which only `paper` and `scale`
   are replaced by ones that fit. Tell the user when the sheet they asked for cannot hold the
   drawing at that scale.
4. **Export.** Export the copy if step 2 or 3 wrote one, otherwise `plan.arch`. Pick the format by
   what the file is for:
   - SVG, for the web or further editing: `archlang compile plan.arch -o plan.svg --json`
   - PDF, for print at true size: `archlang compile plan.arch -f pdf -o plan.pdf --install --json`
   - PNG, for a document or a chat: `archlang compile plan.arch -f png -o plan.png --install --json`
     (`-s 2` doubles the raster scale)
   - DXF, for CAD: `archlang compile plan.arch -f dxf -o plan.dxf --json`
5. **Multi-storey plans.** A plan written with `level` blocks compiles to one file per storey,
   named `<stem>.L<level>.<ext>`, and the JSON result lists them in `outputs[]`. To write one
   storey to one named file, add `--level <n>`.
6. **Many plans at once.** Create the output directory first; `batch` does not create it. Then
   `archlang batch a.arch b.arch -f pdf -o out/ --json` renders each input into it and returns one
   result row per input.
7. **Confirm what was written.** Read `output` (or `outputs[]` for a multi-storey plan) and
   `bytes` in the JSON result and list the files for the user. For a PNG you can look at it; for the other formats report the
   path, the sheet size and the scale.

## Report to the user

- Each file written, with its format.
- The paper size and scale of the sheet, and whether you or `finish` chose them.
- Any storey or input that failed, with its diagnostic.
- A 3D preview, offered: the `link` tool's `playground` URL (or `archlang link plan.arch`) opens the
  plan, where the user switches the drawing to **3D** and Share → Download GLB writes a GLB. The 3D
  preview is not a design or construction file.

## When the CLI cannot run

Some hosts have no shell, or no npm installed. Stop after the first such failure and do not substitute
another PDF tool. With the ArchLang MCP tools:

1. Set the plan's `paper` and `scale`, then check it with the `validate` tool and render it with
   the `compile` tool. `W_SCALE_OVERFLOW` means the sheet cannot hold the drawing at that scale:
   choose a smaller scale or a larger sheet, and say which.
2. For SVG, `compile` returns the drawing.
3. For PDF, PNG or DXF, call the `link` tool and give the user its `playground` URL. In the
   Playground they open Share and press the format under Download.
4. Say plainly that the user downloads the file and that you wrote none. A Playground PDF is an
   image on a page of the sheet's paper size; a vector PDF needs the CLI.

## When something goes wrong

- A missing optional package for PNG or PDF: repeat the command with `--install`.
- Exit code `2` is a fault in the plan source, not in the export: read the diagnostic.
  `3` is a wrong flag: run `archlang compile --help`.
- Text or dimensions too small on the sheet: the scale is too small for the paper. Choose a
  larger sheet or a larger scale in a copy of the plan, or let
  `archlang finish plan.arch --reissue -o issued.arch` choose, in a copy.
