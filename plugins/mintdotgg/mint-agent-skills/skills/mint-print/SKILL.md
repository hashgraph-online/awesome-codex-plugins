---
name: mint-print
description: Use when the user wants a 3D-printable part (STL or 3MF) made to exact millimeter dimensions without an account or Credits through Mint 3D Print Maker MCP (https://mcp.mint.gg/mcp/print), using make_3d_print and list_3d_prints.
---

# Mint 3D Print Maker

Use `https://mcp.mint.gg/mcp/print` over Streamable HTTP (`POST`) to build ready-to-slice 3D-printable parts from plain words at exact millimeter sizes. No Mint account, OAuth sign-in, or Credits are required.

## Tools

- `list_3d_prints`: list all 222 printable object kinds grouped by category (optional `group` filter). Call this when unsure whether a requested part is supported.
- `make_3d_print`: build one supported part from plain English (`request`, e.g., `"box 80 x 60 x 40 mm"`, `"gear with 24 teeth"`, `"keychain with the name Emma"`). Returns millimeter STL (`stlUrl`), colored 3MF when under 60,000 triangles (`threeMfUrl`), `glbUrl`, `sizeMm`, `plaGramsAtMost`, editable `settings`, `notUsed`, `notes`, a two-view preview PNG, and an interactive 3D viewer.

## Workflow

1. If a part must fit an existing object, ask for the critical dimensions in millimeters first. Leave 0.2 to 0.3 mm clearance per side for sliding fits and keep walls at 1.2 mm or thicker.
2. Call `make_3d_print` with one clear object and its measurements, count, color, or label.
3. Inspect the returned preview image, `sizeMm`, `settings`, `notUsed`, and `notes` before handing off links.
4. To adjust a wall, hole, clearance, or option, call `make_3d_print` again with the same `request` plus `settings` (`[{ name, value }]`) listing every change to keep.
5. Share the returned `stlUrl` (and `threeMfUrl` when included) directly so the user can open the exact generated file in Bambu Studio, PrusaSlicer, OrcaSlicer, or Cura.

## Limits

- Parts are generated from deterministic parametric geometry, not AI.
- If no supported kind fits (for example sculpted figures, people, animals, or bespoke organic meshes), say so plainly instead of substituting a different object.
