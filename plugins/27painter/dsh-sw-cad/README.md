# dsh-sw-cad

[![cross-agent: dsh · Codex · Antigravity](https://img.shields.io/static/v1?label=cross-agent&message=dsh%20%C2%B7%20Codex%20%C2%B7%20Antigravity&color=e05a3a&labelColor=1f2937&style=flat-square)](#install)
[![npm version](https://img.shields.io/npm/v/dsh-sw-cad?style=flat-square&logo=npm&logoColor=white&label=npm&labelColor=1f2937&color=cb3837)](https://www.npmjs.com/package/dsh-sw-cad)
[![npm downloads](https://img.shields.io/npm/dt/dsh-sw-cad?style=flat-square&logo=npm&logoColor=white&label=downloads&labelColor=1f2937&color=2ea043)](https://www.npmjs.com/package/dsh-sw-cad)
[![license](https://img.shields.io/static/v1?label=license&message=MIT&color=3b82f6&labelColor=1f2937&style=flat-square)](LICENSE)
[![awesome-dsh-plugin](https://img.shields.io/static/v1?label=awesome-dsh-plugin&message=listed&color=3b82f6&labelColor=1f2937&style=flat-square)](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin)

English | [中文](README.zh.md)

> Other CAD MCP servers hand the agent tools. **This one hands it a delivery it can prove.**

A dsh / Codex / Antigravity plugin that lets an agent drive **AutoCAD and SolidWorks** for real: draw on an ISO sheet,
model a part, export STEP, and then **read the result back** and say whether it holds up. Two MCP servers,
two skills, and one command — `dsh-sw-cad deliver` — that turns "the agent says it finished" into a
verdict you can check. When the drawing has to be checked by someone else, a second profile also holds the
fits, material and surface finish to a table instead of trusting them.

```powershell
dsh-sw-cad deliver D:\work\part-001 --require drawing,pdf
# verdict: pass  (0 failure(s), 0 warning(s))  -> D:\work\part-001\delivery.json
```

## What is in here

| Part | What it is | Where it comes from |
|---|---|---|
| `autocad` MCP server | 260 tools (255 enabled in `full`) behind a search entry, COM or headless ezdxf | upstream [U-C4N/Autocad-MCP](https://github.com/U-C4N/Autocad-MCP), from PyPI, pinned |
| `solidworks` MCP server | 72 tools behind a search entry, COM | upstream [wzyn20051216/solidworks-automation-skill](https://github.com/wzyn20051216/solidworks-automation-skill), cloned at install, pinned |
| `solidworks-automation` skill | 72 MCP tools / 97 Python scripts: `sw_*.py` COM wrappers, OCCT/FEA/DFM, GB/T drawing sub-skill | same upstream |
| `autocad-mcp-pro` skill | How to drive the AutoCAD MCP: layer discipline, ISO 7200 title block, real dimension entities, the delivery gate | **authored here** — upstream ships no AutoCAD skill |
| `dsh-sw-cad` CLI | install (`--side`/`--dry-run`/`--json`), use, rollback, doctor, where, serve, **deliver**, **mode** | **authored here** |
| Codex plugin shell | `.codex-plugin/plugin.json`, `.mcp.json`, two lazy skills, and a read-only `SessionStart` preflight | **authored here** |
| Antigravity plugin shell | `.antigravity-plugin/plugin.json`, `mcp_config.json`, root `hooks.json`, and `scripts/antigravity-preflight.mjs` (reuses `skills/` and `assets/icon.png`) | **authored here** |
| `deliver` checker & value table | Offline verification for DXF/DWG/PDF/STEP/review reports and the half-delivery value table (fits, material grades, heat and surface treatment, Ra series, general tolerance); no copy is kept in this repository | upstream [27painter/cad-deliver-mcp](https://github.com/27painter/cad-deliver-mcp), from PyPI, pinned to `1.7.1` |
| `patches/` | One upstream AutoCAD defect fixed across two targeted patches, offered upstream as PR #16 | **authored here** |

Nothing upstream is vendored. The installer fetches the PyPI packages and clones the skill at a pinned
commit, so upstream keeps ownership of its code and you get its current release.

## Install

Five routes. Pick one.

**1. As a Codex plugin** — install it from the repository's marketplace:

```powershell
codex plugin marketplace add 27painter/dsh-sw-cad --ref main
codex plugin add dsh-sw-cad@dsh-sw-cad
```

Start a new Codex task and approve the `SessionStart` hook when Codex asks. The hook runs the read-only,
non-blocking `doctor --plugin --soft`; it does not install anything. The MCP entry starts on demand, and its packaged `serve` command
installs the pinned upstream the first time a CAD side is used. The 300-second startup timeout leaves room
for that first install.

The plugin ships its own manifest, MCP declaration, skills, hook, and icon. It runs
`node ./bin/dsh-sw-cad.mjs` from the installed plugin cache, so a global `dsh-sw-cad` command is not needed.

Codex cannot probe which CAD exists before registering plugin MCP rows. Both are declared. On a machine with
only one CAD, disable the other side in `~/.codex/config.toml`:

```toml
[plugins."dsh-sw-cad@dsh-sw-cad".mcp_servers.autocad]
enabled = false
```

Use the same block with `solidworks` when only AutoCAD is installed. The manual
`codex-config.snippet.toml` is for a non-plugin, npm-global setup; do not add it beside the plugin.

**2. As a Google Antigravity plugin** — install from a local clone or GitHub repository with `agy`:

```powershell
agy plugin validate ./
agy plugin install ./        # or: agy plugin install 27painter/dsh-sw-cad
agy plugin list
```

Antigravity uses its own files beside the Codex/dsh configuration (`skills/` and `assets/icon.png` are reused):

- **Manifest**: `.antigravity-plugin/plugin.json` (closed schema — Codex's `interface` block is rejected).
- **MCP config**: `mcp_config.json` (Antigravity **ignores `.mcp.json`**). It expands `${PLUGIN_ROOT}` and sets
  `timeoutSeconds: 600` for the first-use upstream install (do not add `type`, `startup_timeout_sec`, or
  `tool_timeout_sec`).
- **Hook**: root `hooks.json` (flat `SessionStart` array) runs `node ./scripts/antigravity-preflight.mjs`
  (`timeout: 60`), stays silent (`{"injectSteps":[]}`) when everything is in place, reports missing or
  mismatched pieces via `{"injectSteps":[{"systemMessage":{"systemMessage":"…"}}]}`, and always exits `0`
  because Antigravity treats non-zero hook exits as fail-open.
- **Discovery**: `.agents/plugins/marketplace.json` is Codex-only and is not read by Antigravity; use
  `agy plugin install` or `.agents/plugins/<folder>/` with `plugins.json`. Use non-strict `agy plugin validate ./`
  since this multi-host repository also ships Codex and dsh manifests. On Windows, if `agy plugin install ./` hits
  `rename ... Access is denied` (file handles held by a running Antigravity instance or `.git`/`node_modules`),
  extract `npm pack` into a clean directory and install from that `package` folder (or close Antigravity briefly
  while installing).

**3. As a dsh plugin** — the whole install is one line; `package.json` declares `dsh.bundle.patch`, so dsh
loads `cordis.patch.yml`, which inserts one row: this package. On load the plugin resolves its paths,
probes which CAD COM servers are registered, and checks each side's pinned upstream read-only — it
**never installs anything synchronously on dsh's startup path** (Codex and Antigravity `serve` routes
keep on-demand install) and never throws when an upstream is missing. Missing sides are skipped with
one actionable log line and recorded in `~/.dsh/sw-cad.json` (`missing[]`). Install upstream explicitly
(and inspect the plan first with `--dry-run`):

```bash
dsh plugin --profile web add dsh-sw-cad
dsh-sw-cad install --side auto --dry-run --json   # preview plan (no installer spawned, zero writes; auto runs read-only probe)
dsh-sw-cad install --side auto                    # install only detected side(s)
```

Upgrades archive the previous copy under `<base>/.versions/<name>/<ver|commit>` instead of deleting
it, so switching or rolling back is an offline directory swap:

```powershell
dsh-sw-cad use                                     # list active, previous, and archived versions
dsh-sw-cad use autocad-mcp-pro <version>           # swap to an archived version (offline)
dsh-sw-cad rollback                                # swap back to the previous recorded version
```

`install` also guards against duplicate dsh registrations: if `~/.dsh/cordis.patch.yml` already
contains `dsh-sw-cad` or `serverName: autocad/solidworks`, it refuses to proceed and prints the
cleanup steps.

**4. npm, global** — same result, plus the CLI on PATH:

```bash
npm install -g dsh-sw-cad
dsh-sw-cad install
dsh-sw-cad doctor
```

**5. From a checkout** — no npm needed, and the only route that gives you `bootstrap.ps1 -Check`, which
inspects ten things and repairs only what is missing:

```powershell
git clone https://github.com/27painter/dsh-sw-cad.git
cd dsh-sw-cad
.\bootstrap.ps1 -Check     # report only, changes nothing, exits 1 if something is missing
.\bootstrap.ps1            # install whatever is missing
```

> [!WARNING]
> Route 5 also writes `~/.dsh/cordis.patch.yml`. With the dsh plugin installed that is a second registration
> of the same two servers under the same `serverName`, and dsh refuses the duplicate — the session fails to
> start. Use one route or the other; with the plugin, keep that file at `[]`.

**Prerequisites:** Windows 10/11 with AutoCAD and/or SolidWorks, Python ≥ 3.11, and dsh, Codex, or Antigravity.
Node ≥ 20 for the Codex plugin, Antigravity plugin, dsh plugin, and npm routes. Git optional — the installer falls
back to a codeload zip when git is blocked.

The `deliver` command is powered by upstream [`cad-deliver-mcp`](https://github.com/27painter/cad-deliver-mcp)
(PyPI, pinned to `1.7.1` in [`lib/upstream.json`](lib/upstream.json)). `bootstrap.ps1` and `dsh-sw-cad install`
install it automatically; for standalone `deliver` use on a machine without CAD, run `pip install cad-deliver-mcp==1.7.1`
(which pulls `ezdxf` and `PyMuPDF`).

The two upstream projects' own install instructions, kept verbatim for debugging a hand install, are in
[`docs/upstream-install.md`](docs/upstream-install.md).

**A machine with only one CAD** works in every route, with one difference. The dsh plugin checks the COM
registry before registering anything (`lib/probe.py`; it does not launch either application), so it registers
only the sides that can work. `SW_CAD_DISABLE=autocad` turns that decision into a setting. In the Codex
plugin both rows are static, so disable the unused server with the `config.toml` block above.

**A machine with neither CAD** does not fail the plugin load either: one log line says there is nothing to
drive, and no MCP row is registered. `deliver` only reads files and never starts a CAD application, so that
half still works. The probe runs before any upstream check, so `install --side auto` on an empty machine
installs nothing unless you explicitly pass `--side autocad|solidworks|all`.

### Use the servers from any MCP client

dsh, Codex, and Antigravity are not required. Both are ordinary stdio MCP servers, so any client that takes an
`mcpServers` map can start them. With `npm install -g dsh-sw-cad`:

```json
{
  "mcpServers": {
    "autocad": { "command": "dsh-sw-cad", "args": ["serve", "autocad"] },
    "solidworks": { "command": "dsh-sw-cad", "args": ["serve", "solidworks"] }
  }
}
```

Not installed globally? Replace `"dsh-sw-cad"` with `"node"` and put the absolute path to
`bin/dsh-sw-cad.mjs` first in `args`. `serve` resolves every other path itself and installs the pinned
upstream on first use, so that one path is the only machine-specific detail in the block.

Keep only the server whose CAD application is installed. `dsh-sw-cad deliver` needs no client at all — it is
a command you run on a folder afterwards.

> [!IMPORTANT]
> **Start AutoCAD / SolidWorks first, as the same user.** COM crosses a process boundary that Windows
> guards by user and integrity level. An agent started elevated while the CAD app runs normally (or the
> reverse) connects to nothing, and it looks like "the tool did nothing".
>
> This rule is specific to COM. [`dsh-nx`](https://github.com/27painter/dsh-nx) drives NX through NXOpen
> inside the NX process, so an open NX window cannot be attached to and that plugin starts its own batch
> session instead. Do not carry the habit across.

## Using it

Describe the drawing; the skill loads itself.

```text
Open AutoCAD, draw a bearing housing: base 120×80×10, upright 60 high × 12 thick,
φ40 through hole on top. ISO A3 sheet with title block and dimensions, save to
D:\AutoCad and export PDF.
```

```text
In SolidWorks, build a flange: OD 100, 20 thick, 30 bore, four M10 bolt holes on a
bolt circle. Save as SLDPRT and export STEP.
```

Four things learned the hard way:

- **SolidWorks tools nest their arguments.** The payload goes under `params`:
  `call_tool(name="solidworks_sketch_and_extrude", arguments={"params": {"shape": "rectangle", ...}})`
  AutoCAD tools take theirs flat. The pydantic complaint about a missing `params` field is the hint.
- **Say one CAD at a time.** Naming both loads both skills and mixes the task.
- **Ask for a plan first on anything complex.** Both skills have a planning step, and approving a plan is
  cheaper than undoing a bad drawing.
- **Ask for the preview.** The AutoCAD path ends in an 8-step validator plus a screenshot; the SolidWorks
  path exports four orthographic views. A blank preview (for example from a hidden/minimised AutoCAD window)
  is now caught by `deliver` pixel checks as `unknown` (`review.preview_blank`, exit 2) — see
  [`docs/delivery.md`](docs/delivery.md#报告检查逐项).

## Working with third-party standard-part plugins

`dsh-sw-cad` does **not** drive closed-source third-party standard-part plugins such as Daguo Gongjiang. Standard and common parts should come from external sources on disk; the agent handles custom parts, assembly mates, and delivery verification:

| Stage | Who handles it |
|---|---|
| Standard / common parts (bolts, nuts, washers, bearings, profiles, flanges, etc.) | User generates them on disk (`.sldprt` / `.sldasm`) with Daguo Gongjiang, SolidWorks Toolbox, or a local library |
| Custom parts | Agent models them with `dsh-sw-cad`'s SolidWorks tools |
| Assembly | Agent inserts the external standard parts with `solidworks_add_component` and adds mates |
| Hand-off | Export STEP / drawings / BOM → `dsh-sw-cad deliver` judges the delivery |

**Usage rule**: prefer external sources for standard parts. When only a specification is given (for example, "M16 bolt") and no local part exists on disk, **ask the user first whether a ready-made part exists or should be generated externally instead of modelling it from scratch**. Although upstream ships three narrow parametric scripts (standard spur gear, compression spring, and approximate sprocket), they cannot replace a standard-part library.

**Why not drive the plugin**:

- Inspection of Daguo Gongjiang's bundled `DggjMcp.exe` (20 tools) shows it only covers BOM, custom properties, batch utilities, and pulley/spring design calculations — it does **not** expose library standard-part insertion or gear/worm solid generation (the remaining 22 plugins only open GUI dialogs via `open_plugin`);
- The plugin requires client sign-in and internet access, making it unusable offline, unattended, or in CI;
- Offline `deliver` cannot verify its generated geometry, which conflicts with this project's stance that abstaining is not a pass;
- Closed-source commercial plugins are coupled to specific SolidWorks major releases and cannot be bundled in an MIT repository.

**Delivery boundary**: `dsh-sw-cad deliver` checks `.sldprt` / `.sldasm` files (including externally generated standard parts) only for presence, size, and file signature (`model.header`). Geometry is always flagged as `model.unchecked` (a warning, not a verified pass — it does not prove standard-part geometry or standard identity).

**Optional `DggjMcp.exe --mcp` note**: users who already installed and signed into Daguo Gongjiang may register `DggjMcp.exe --mcp` separately as a third-party MCP server (20 tools: BOM, properties, batch, pulley and spring calculation) alongside `dsh-sw-cad`. It does **not** insert standard parts or generate gear/worm solids, and `dsh-sw-cad` does **not** register, bundle, or depend on it.

## Delivery check

This is the part that is not in the upstream projects.

The two skills end differently. The AutoCAD side calls `drawing_finalize` — an eight-step validator that
raises instead of returning, so a model cannot claim success over a broken drawing. The SolidWorks side
asks for four previews and a review report; `deliver` no longer takes that report's `status` field at its
word — it wants the `checks` block behind the verdict, and an image actually on disk whenever previews are
claimed. A verdict without its evidence is a sentence, not a result. `deliver` is the shared ending: it
starts no CAD, reads what landed on disk, and exits non-zero when it does not hold up.

```powershell
dsh-sw-cad deliver D:\work\part-001 --require drawing,pdf
dsh-sw-cad deliver D:\work\part-001 --mutations strict --out D:\work\delivery.json --json
```

| kind | what is actually read |
|---|---|
| `.dxf` | ezdxf: `DIMENSION` entities, layer table, `$INSUNITS`, whether a paper-space layout has anything on it, the plot sheet against ISO 216, whether 比例/SCALE is stated, line-weight levels, the font behind Chinese text, dimension texts that sit on top of each other, a title-block hint, and **whether an overridden dimension text matches the geometry it annotates** (text says 120, line measures 118: fail) |
| `.dwg` | the header names the version; when a converter is found (`DSH_SW_CAD_DWG_CONVERTER`, `dwg2dxf`, or ODA) it is converted to DXF and **checked in full** as a DXF, with a `dwg.converted` note. No converter means `unknown`, not pass |
| `.pdf` | PyMuPDF: page size against ISO 216, and whether the text layer is real |
| `.step` | `FILE_SCHEMA` resolved to AP203/214/242, entity and `CARTESIAN_POINT` counts, bounding box from the raw points — which catches a scaled part or an export with no geometry. AP203 warns: it drops colour and assembly structure |
| `.sldprt` / `.sldasm` | presence, size, file signature. Geometry is not checked — that needs the application |
| `*_review_report.json` | `evaluation.status == pass` with no issues, **plus**: a non-empty `checks` block, `previews_created` / `previews_not_blank` / `expected_outputs_exist` true where present, and an actual image on disk whenever previews are claimed. A verdict without its evidence does not pass |

A failed run reads like this, which is the point:

```
drawing  empty.dxf  18470 B
  FAIL drawing.dimensions     0 DIMENSION entities in modelspace
  FAIL drawing.units          $INSUNITS=0 (unitless)
  FAIL drawing.sheets         no sheet has anything on it; nothing frames the drawing
step     old.step  1779 B
  warn step.pmi               AP203 drops colour and assembly structure; use AP214 or AP242
  FAIL step.entities          40 entities, 40 CARTESIAN_POINTs
report   part_review_report.json  101 B
  FAIL review.status          evaluation.status='fail'
verdict: fail  (5 failure(s), 1 warning(s))
```

**Three exit codes, not two:** `0` the delivery holds up, `1` it does not, `2` it could not be judged. `2`
means the checker or a reader was missing — no `cad-deliver-mcp` package, no ezdxf so a DXF cannot be read,
no PyMuPDF so a PDF cannot, or no converter so a DWG cannot. The verdict is `unknown` there, **never `pass`**
(even when `cad-deliver-mcp` itself is missing, `lib/deliver.py` still writes `delivery.json` with
`verdict: "unknown"`, `counts.blocked: 1`, and `blocked[0].id: "cad_deliver.imported"`): a check that was
skipped must not be reported as one that succeeded, because the caller reads `pass` and stops looking.
`counts.blocked` and `blocked[]` in `delivery.json` name each check that could not run and why.

**An empty folder is a failure** — a job that produced nothing must never report success. Every file gets a
SHA-256 in `delivery.json`, so "this is the version that was checked" is a fact rather than a filename.
`delivery.json` also records `mutations` (diff against the latest `.dsh-sw-cad-checkpoints/<UTC ts>/`
snapshot, controlled via `--mutations warn|strict|off`, default `warn`), pixel-level blank preview detection
(`review.preview_blank` → `unknown` / exit `2`, tagged `confidence: "inferred"`), and a rolling `history[]`
(latest 20 runs) while preserving all upstream `1.7.1` keys verbatim.

Warnings never change the exit code and always carry their reason: AP203, a native part that was not opened, a
drawing with only one line weight. **A missing Python dependency is not in that list** — it is the `unknown`
case above, and it exits 2.

**What it does not check, and will not pretend to:** except for the values verified against the standards table in `half` mode, it does not check whether fits, material, heat treatment, or surface finish are the right engineering choices, and never checks dimension-chain closure or machinability. `pass` means the files hold up as files — not that the drawing is ready for the shop.

Rules per check, and the JSON shape: [`docs/delivery.md`](docs/delivery.md). Both the AutoCAD and SolidWorks plugin wrapper skills carry the same delivery-mode trigger rule and `.dsh-sw-cad-mode` convention; the upstream SolidWorks skill text itself is left untouched.

### Two profiles

There are only two profiles — `normal` and `half` — with **no `full` profile**. `normal` (default) checks the files. `half` also requires values to come from the standards table shipped with `cad-deliver-mcp` (PyPI, pinned to `1.7.1`; this repository no longer holds a copy): material grade (field-extracted from `材料` / `MATERIAL`, preventing incidental body-text hits) and at least one `Ra` are **mandatory** (missing fails), while fits (including `H7/g6` and `φ40H7`), heat treatment, surface treatment, and general tolerance are **optional declarations** (missing warns without failing; present must be in the table). Both `normal` and `half` are historical spellings mapped upstream to rule profile `LEGACY_COMPAT` + `delivery_mode` (`normal` / `half`).

```powershell
# Recommended: per-task binding inside the delivery folder (does not leak to other jobs)
Set-Content -Path D:\work\part-001\.dsh-sw-cad-mode -Value half

dsh-sw-cad mode half        # set global default in ~/.dsh/sw-cad.json
dsh-sw-cad mode             # show active value, source, and timestamp
dsh-sw-cad deliver D:\work\part-001 --profile half   # one-off override
```

Precedence: `--profile` > `.dsh-sw-cad-mode` inside the target directory (single line `normal` or `half`; invalid values fail immediately) > `~/.dsh/sw-cad.json` > `normal`.

The choice is made once per job, not per part. When a request already specifies material, fit/tolerance, or surface-finish requirements, both skills recommend `half`; stay on `normal` only when explicitly doing internal drafts/prototyping; ask once at the start when neither is clear.

`delivery.json` records `"profile"`, `"profile_source"` (`"flag"` / `"dir"` / `"config"` / `"default"`), and what is still unchecked. By default `dsh-sw-cad deliver` passes `--isolated` to upstream `cad-deliver-mcp`, so stray `cad-deliver.toml` or `.cad-deliver-waivers.toml` files do not silently alter verdicts or `profile_source`; pass `--config` or `--waivers` explicitly to opt in (`profile_source` records the wrapper-side source only). **A half-delivery pass is not full compliance** (it never judges whether the chosen value is right), and the report says so instead of letting the two be confused.

## What it costs in context

Tool schemas are paid for before the first request. Both servers hide their catalogs behind their own
discovery mode, so the client carries a small set of entry tools instead of the whole catalog:

| Server | Entry tools | Idle cost | Catalog behind it |
|---|---:|---:|---|
| `autocad` | 6 (`search_tools`, `describe_tool`, `call_tool` + `cad_batch`, `drawing_info`, `entity_list`) | 1,267 tokens | 260 tools (255 enabled), searched by keyword |
| `solidworks` | 3 (`sw_search_tools`, `sw_describe_tool`, `sw_call_tool`) | 474 tokens | 72 tools (54 `solidworks_*`, 16 `cadstudio_*`, 2 `design_*`) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/token-cost-dark.svg">
  <img alt="Idle context cost: AutoCAD direct 79,553 tokens, SolidWorks direct 26,062, both together 105,615, this kit 1,741" src="docs/token-cost-light.svg">
</picture>

Connected directly the two servers cost 105,615 tokens before the first request; through this kit, 1,741 —
a 98.4% cut. Both sides measured the same way: `tools/list` bytes on the wire, counted with `cl100k_base`.

```
you speak natural language
   │
   ├─ dsh / Codex / Antigravity loads a skill by its SKILL.md description
   │      ├─ solidworks-automation → sw_*.py → COM → SolidWorks
   │      └─ autocad-mcp-pro       → search_tools / describe_tool / call_tool → MCP → AutoCAD
   │
   └─ MCP servers (cordis.patch.yml / Codex .mcp.json / Antigravity mcp_config.json)
          ├─ autocad    upstream discovery, 6 entry tools
          └─ solidworks upstream discovery, 3 entry tools
```

## What has been verified, and what has not

| CAD | Verified | Expected | Why |
|---|---|---|---|
| AutoCAD | **2026** — every COM path, live run; 2027 API-compatible | 2025 / 2024 / 2023 | COM goes through the long-stable ActiveX API. Upstream ships `scripts\smoke_*_com.py` to confirm a build, and the ezdxf backend needs no AutoCAD at all. |
| SolidWorks | **2026 SP4.1** (upstream's acceptance target), **2025 SP05** live run: part → sketch → rectangle → extrude → one body → save → STEP | 2024 / 2023 | The code carries explicit SW2024 fixes (Chinese edition: selecting a sketch by name, `AddComponent4` returning `None`). The 2025 run produced a Chinese sketch name (`草图1`), so that path was exercised. 2023 has not been. |

Nothing refuses an older release — nothing checks a version number. They are simply outside what has been
run, so start with one small job and look at the result.

What this package itself has run, live: `system_status` returns `connected: true`, `backend: com`, the
running version and active document; `drawing_info` returns entity count, extents and units; `layer_list`
returns the live layer table; the SolidWorks side reports `status: ok` with the instance detected. Both
`serve` targets answer a JSON-RPC handshake through this package's own entry point — AutoCAD reports
`AutoCAD MCP Pro 3.4.11` with 2 entry tools, SolidWorks reports `solidworks_mcp` 1.30.0 with 3 — and
`sw_call_tool` with the Chinese query "健康检查" reaches `solidworks_health_check` against a live
SolidWorks 2026. `dsh --dump-config` loads both rows from this package.

The Codex plugin shell was installed from this repository's local marketplace into an isolated
`CODEX_HOME`. `codex plugin list` and `codex mcp list` resolved both rows to the plugin cache,
`SessionStart` completed with `doctor --plugin`, and `npm run test:serve` opened both packaged entries:
AutoCAD reported 2 tools, SolidWorks 3.

In 3.3.0 / 3.3.1:
- **Delivery decoupling (`cad-deliver-mcp==1.0.1`)**: verified on Windows in a clean PyPI venv (non-editable) —
  `deliver` returns `pass`, all 12 cases in `test/deliver.test.mjs` pass, uninstalling `cad-deliver-mcp` fails
  the test suite as expected (rather than skipping), `doctor` checks the pinned version, and `npm run test:serve`
  passes.
- **Antigravity plugin shell**: validated on Windows with `agy plugin validate ./` (0 errors, 2 expected
  multi-host warnings for `.mcp.json` and `hooks/hooks.json`; discovered 2 skills, 1 hook, and 2 MCP servers) and
  installed locally into `~/.gemini/config/plugins/dsh-sw-cad`; `scripts/antigravity-preflight.mjs` stays silent
  (`{ injectSteps: [] }`) when healthy (`3.3.1`) and emits a `systemMessage` only on `WARN` / `MISSING` / failure,
  always exiting `0`, with `node test/antigravity-plugin.test.mjs` passing.

In 3.3.3:
- **Pin bump (`cad-deliver-mcp==1.1.1`)**: the checker and the value table move together, since the table ships
  inside the same wheel. `lib/upstream.json` carries `"version": "1.1.1"`, `"validated": "2026-12-13"`, and
  `bootstrap.ps1` / `install.ps1` default to it, so a machine that skips the pin lookup still installs `1.1.1`.
- **What the bump changes in the verdict** (upstream behaviour, verified here against the installed `1.1.1`):
  unsupported kinds now record a blocked `file.kind` and exit `2` (a folder holding only `notes.txt` reports
  `verdict: unknown`, `unknown is not a pass`); an unreadable PDF records a blocked `pdf.parsed`; `drawing.layers`
  now requires an occupied layer (`4 layers (2 occupied)` in the check line, not just a non-empty layer table);
  `fail` still outranks `unknown`, so a 16-byte `corrupt.pdf` exits `1` (size floor) while `counts.blocked` is `1`.
- **Regression coverage**: `test/pins-and-paths.test.mjs` now derives the expected `doctor` pin line and the two
  pin-mutation cases from `lib/upstream.json`, so the assertion cannot go stale on the next bump.

In 3.4.0:
- **Upstream pin bumps**: `autocad-mcp-pro` `1.6.0` → **`1.9.0`**, `solidworks-automation-skill`
  `2750ac0892fa` → **`07704974cbff`** (v2.2.0; full-commit zip SHA-256 `46ab69cf62fd…`), `cad-deliver-mcp`
  unchanged at `1.1.1`. Verified on both an isolated `BaseDir` install (`test_sw_edge_select.py` 52 passed)
  and the real `D:\cad-agents` install (`doctor --plugin` clean, `apply_patches.py --check` 2 `[OK]` with 0
  drift, `npm run test:serve` `6 + 3` entry tools, and `npm test` green across all 5 suites).
- **Patch & env updates**: retired `sw-edge-length-diameter` (fixed upstream in PR #69), updated
  `acad-dimension-rotation` anchor to `class ComBackend(ComCheckpoints, AutoCADBackend):`, and added
  `SW_AUTO_INSTALL_DEPENDENCIES: "off"` in both `lib/index.js` and `bin/dsh-sw-cad.mjs`.
- **Re-measured context cost (`cl100k_base`, raw `tools/list` line)**: AutoCAD 6 entry tools = **1,267**
  tokens (full 256 listed / 260 total = **79,553**); SolidWorks 3 entry tools = **474** (full 72 = **26,062**);
  combined **1,741** vs **105,615** (**98.4%** cut).
- **Note**: live GUI COM regressions for AutoCAD 2027 and SolidWorks 2026 were not run in this automated pass.

## Environment variables

| Variable | Effect | Default |
|---|---|---|
| `SW_CAD_BASE` | Root directory for `venv-autocad`, `venv-solidworks`, `dsh-skills`, and `pip_cache` | First existing `D:\`, `E:\`, `F:\` + `\cad-agents`, else `~\cad-agents` |
| `SW_CAD_NO_AUTO_INSTALL` | Set to `1` to prevent `serve` from installing missing upstream components automatically (`dsh` plugin load never installs on startup) | Unset |
| `SW_CAD_ASSUME` | Comma-separated CAD sides (`autocad,solidworks`) to force on when the Windows COM registry probe (`lib/probe.py`) fails or is blocked — the escape hatch for registering MCP rows on restricted machines | Unset |
| `SW_CAD_DISABLE` | Comma-separated CAD sides (`autocad`, `solidworks`) to skip registering in the `dsh` plugin | Unset |
| `DSH_SW_CAD_PYTHON` | Override the Python 3 interpreter used by `test/deliver.test.mjs` and `test/pins-and-paths.test.mjs` | Auto-detected |
| `DSH_SW_CAD_DWG_CONVERTER` | External DWG-to-DXF command template using `{in}` and `{out}` placeholders, read directly by `cad-deliver-mcp` | Unset (falls back to `dwg2dxf` / ODA) |
| `DSH_HOME` | Directory containing `sw-cad.json` (`install` state and `mode` profile) and dsh profiles/skills | `~/.dsh` |
| `DSH_SW_CAD_HOST` | Host label override for `dsh-sw-cad doctor` (`codex`, `antigravity`, or `dsh`); `DSH_SW_CAD_CODEX_PLUGIN=1` is also honoured for plugin mode | Inferred from flags / `DSH_SW_CAD_CODEX_PLUGIN` |

## When something goes wrong

| Symptom | What it usually is |
|---|---|
| `agy plugin install ./` fails with `rename ... Access is denied` on Windows | A running Antigravity instance or `.git`/`node_modules` directory handles blocked renaming the staging folder; install from an extracted `npm pack` folder or close Antigravity briefly during install |
| Tools do nothing, no error | CAD not running, or running as a different user / integrity level than the agent |
| AutoCAD tools hang, then mention a modal dialog | A dialog is open in AutoCAD — a licence prompt, a save prompt, a recovery pane |
| `dsh` fails to start after installing two ways | Both a plugin row and a `~/.dsh/cordis.patch.yml` entry. Keep one |
| `dsh --dump-config` shows no rows | The bundle patch was not picked up: check `package.json` declares `dsh.bundle.patch` |
| Codex lists no skills | Run `codex plugin list`, confirm `dsh-sw-cad` is installed and enabled, then start a new task. Manual non-plugin installs use junctions under `~/.codex/skills\` |
| A Codex MCP row fails on a one-CAD machine | Disable the missing side under `[plugins."dsh-sw-cad@dsh-sw-cad".mcp_servers.<side>]` in `~/.codex/config.toml` |
| The first CAD request times out | The upstream install may still be running. Run `doctor`, then retry; MCP startup is allowed 300 seconds |
| The Codex `SessionStart` hook does not run | Plugin hooks require explicit trust. Review and trust it in Codex, then start a new task |
| AutoCAD screenshot is blank | The window is hidden or minimised. Geometry is still verifiable through the API |
| `sw_call_tool` rejects a name | It only accepts names from the catalog; run `sw_search_tools` first |
| `sw_search_tools` returns nothing useful | The server is in `full` mode, so there is no search entry — check `SW_MCP_DISCOVERY` |
| A dimension measures 0.0 | The upstream AutoCAD patches are not applied: `python patches\apply_patches.py --check` |
| `deliver` fails on a drawing you believe is fine | Read the failing check id — each one names what it looked for and what it found |

## Verify an install

```powershell
dsh-sw-cad doctor                              # read-only, exit 1 when something is missing
dsh-sw-cad where                               # every path the servers will use
dsh --profile headless --dump-config           # dsh sees both rows
python patches\apply_patches.py --check        # read-only, exit 1 when a patch drifted
npm run test:serve                             # JSON-RPC handshake, expects 6 + 3 entry tools
npm test                                       # dsh wiring, Codex + Antigravity manifests, and delivery cases
node ./scripts/antigravity-preflight.mjs       # JSON injectSteps output for Antigravity SessionStart
agy plugin validate ./                         # non-strict Antigravity manifest check (when agy is installed)
agy plugin list                                # Antigravity sees dsh-sw-cad
codex plugin list                              # Codex sees dsh-sw-cad@dsh-sw-cad
codex mcp list                                 # autocad and solidworks rows
codex mcp get autocad                          # resolved command, cwd, and timeouts
codex mcp get solidworks
```

## Provenance

| Part | Origin | License |
|---|---|---|
| AutoCAD MCP server | [U-C4N/Autocad-MCP](https://github.com/U-C4N/Autocad-MCP), from PyPI, pinned to 1.9.0 | MIT |
| SolidWorks skill + MCP server | [wzyn20051216/solidworks-automation-skill](https://github.com/wzyn20051216/solidworks-automation-skill), cloned at a pinned commit | MIT |
| Delivery checker & standards table | [27painter/cad-deliver-mcp](https://github.com/27painter/cad-deliver-mcp), from PyPI, pinned to 1.7.1 | MIT |
| AutoCAD skill, CLI, installer, `deliver` wrapper, `patches/`, this README | this repository | MIT |

**One deliberate exception to "we do not touch upstream":** `patches/` carries two targeted patches for
one upstream AutoCAD defect that fails silently — a vertical linear dimension measures 0.0 (offered upstream
as PR #16). Until it lands, `install.ps1` applies them to the installed copies and `apply_patches.py --check`
reports drift. The earlier SolidWorks edge-length/diameter patch was fixed upstream in PR #69 (v2.2.0,
`07704974cbff`) and retired here. See [`patches/README.md`](patches/README.md) and
[`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md).

## Versions

### 3.8.2

Fixes the CJK output crash on non-UTF-8 consoles: `dsh-sw-cad deliver` (and its tests) now run the
checker with `PYTHONUTF8=1` / `PYTHONIOENCODING=utf-8`, so printing check details such as `材料 45`
no longer raises `UnicodeEncodeError` on en-US Windows consoles or the GitHub `windows-latest`
runner — a passing `half` delivery used to exit `1` there. The `check` workflow, red since v3.3.3,
is green again (`deliver: 37 cases`).

<details>
<summary>Earlier releases</summary>

- **3.8.1** — Addresses Batch B review items (D1, D2, N1–N3) and Batch A §5.3 notes: skips post-processing and stale `--json` output when upstream exits `2` without updating `--out` (e.g. `--new-from-rev` outside git), fixes stderr wording when `fail` outranks `unknown`, recognizes `.prt`/`.ipt`/`.iam` as `model`, scans review reports recursively for blank previews, sorts non-timestamp checkpoints by mtime, and tightens repeat same-version `--force` archive filtering (`deliver: 36 cases`).

- **3.8.0** — Adds the delivery evidence chain on top of unchanged upstream `cad-deliver-mcp 1.7.1`: checkpoints & `mutations[]` (`--mutations warn|strict|off`, default `warn`, `--new-from-rev` reports `source: "git-diff"`), pixel-level blank preview detection (`review.preview_blank` → `unknown` / exit `2`, `confidence: "inferred"`), rolling `history[]` (latest 20 runs), and post-write readback / pre-edit checkpoint rules in both `SKILL.md` files (`deliver: 33 cases`).

- **3.7.1** — Fixes post-upgrade `dsh-sw-cad rollback` (Batch A review blocker F1): extracts archive-state helpers into `lib/versions.mjs`, snapshots `<base>/.versions/` before and after `install` so newly archived previous versions are written to `previous` / `versions` in `~/.dsh/sw-cad.json` (ignoring same-version `--force` reinstalls), and falls back to the newest non-active archive under `.versions/` when `cfg.previous` is missing. Clarifies `--dry-run` wording (`--side auto` still runs a read-only registry probe, without spawning the installer or writing files) and notes that non-blocking startup applies to the dsh plugin route while Codex/Antigravity `serve` keeps on-demand install. Adds upgrade-then-rollback and archive-diff regression tests.

- **3.7.0** — Makes plugin startup non-blocking and adds side-scoped, previewable, rollback-friendly installs: `lib/index.js` `apply()` no longer invokes `bootstrap.ps1` or throws on missing upstream — it checks each detected side read-only, skips missing sides, logs one actionable line, and records `missing[]` in `~/.dsh/sw-cad.json` (self-clearing on recovery). Adds `--side auto|autocad|solidworks|all`, `--dry-run`, and `--json` to `dsh-sw-cad install` (and `-Side` to `bootstrap.ps1` / `install.ps1`), plus a duplicate-registration guard for `~/.dsh/cordis.patch.yml`. Archives replaced upstream copies under `<base>/.versions/<name>/<ver|commit>` and adds offline directory-swap commands `dsh-sw-cad use` and `dsh-sw-cad rollback`. `serve` now installs only the requested target side when invoked on demand.

- **3.6.3** — Isolates upstream `cad-deliver-mcp` config and auto-waiver discovery by default: `dsh-sw-cad deliver` now appends `--isolated` whenever none of `--config`, `--waivers`, or `--isolated` is passed explicitly, so stray project `cad-deliver.toml`, `pyproject.toml [tool.cad-deliver]`, user configs, or `.cad-deliver-waivers.toml` files cannot silently alter the verdict or `profile_source`. Pass `--config` or `--waivers` explicitly to opt in; `profile_source` continues to record the wrapper-side source only. Adds 2 regression cases (`deliver: 26 cases`).

- **3.6.2** — Bumps the pinned `cad-deliver-mcp` from `1.2.0` to `1.7.1` (validated 2027-01-02) and passes the upstream options that come with it through `dsh-sw-cad deliver`: `--format tty|json|sarif|junit|github`, `--redact`, `--waivers` / `--baseline`, `--spec`, `--attestation`, `--fix-dry-run` / `--apply-fixes`, `--new-from-rev`, `--cache-dir`, and `--config` / `--isolated`; argument scanning now skips the values of these flags so they are never mistaken for delivery targets. `delivery.json` gains `confidence` (`measured` / `inferred`), `waived`, `waiver_issues`, `baselined`, `baseline_issues`, and `spec_issues`, while existing keys and the `0` / `1` / `2` exit codes are unchanged. Updates `lib/upstream.json`, both PowerShell installers, `THIRD-PARTY-NOTICES.md`, `docs/delivery.md`, both READMEs, both wrapper skills, CI, and the delivery tests (`deliver: 24 cases`).

- **3.6.1** — Adds DeepSeek Harness 0.4.0-rc.1 compatibility: widens `engines.dsh` and
  `peerDependencies["@deepseek-ai/dsh-mcp-client"]` to `>=0.2.0-rc.1 <0.5.0-0`, bumps
  `devDependencies["@deepseek-ai/dsh-mcp-client"]` to `^0.4.0-rc.1` with a refreshed
  `package-lock.json`, and keeps `MIN_HOST` at `0.3.0-rc.1` so both 0.3 and 0.4 hosts resolve their
  own copy cleanly. No runtime code or upstream pin changes.
- **3.6.0** — Clarifies the `normal` / `half` delivery-mode boundary, adds per-directory scoping, and bumps pinned `cad-deliver-mcp` from `1.1.1` to `1.2.0`: adds `.dsh-sw-cad-mode` binding (`--profile` > `.dsh-sw-cad-mode` > `~/.dsh/sw-cad.json` > `normal`, failing loudly on invalid values), source and `profileSetAt` output in `dsh-sw-cad mode`, and `profile_source` (`flag` / `dir` / `config` / `default`) in `delivery.json`. Upstream `1.2.0` switches material matching to field extraction (preventing false hits like `比例 1:45` and always flagging `材料：Q345` alongside `数量 20 件`), adds optional-declaration checks for heat treatment, surface treatment, general tolerance, and `φ40H7` single tolerances, and populates `not_checked` in both modes. Updates `docs/delivery.md`, both READMEs, both wrapper skills, static assertions, and CLI/standards tests (`deliver: 21 cases`).
- **3.5.0** — Adds coexistence and division-of-work guidance for third-party standard-part plugins such as Daguo Gongjiang, plus the optional standalone `DggjMcp.exe --mcp` boundary (addressing issue #1): prefer external sources for standard parts, ask the user first instead of modelling from scratch when only a specification is given, and assemble external files via `solidworks_add_component`. Updates `skills/solidworks-automation/SKILL.md` (working-discipline rule 5), `docs/delivery.md` (clarifying that `model.unchecked` applies equally to externally generated standard parts), and `test/pins-and-paths.test.mjs` with static consistency assertions. Upstream pins are unchanged (`cad-deliver-mcp` remains `1.1.1`).
- **3.4.0** — Bumps pinned upstream dependencies: `autocad-mcp-pro` `1.6.0` → `1.9.0` (260 catalog tools / 6 discovery entry tools, 1,267 idle tokens) and `solidworks-automation-skill` `2750ac0892fa` (v2.0.0) → `07704974cbff` (v2.2.0, 72 tools / 3 entry tools, 474 idle tokens; combined 1,741 vs. 105,615 direct, 98.4% cut), with `cad-deliver-mcp` unchanged at `1.1.1`. Retires the `sw-edge-length-diameter` patch (fixed upstream in PR #69), updates the `acad-dimension-rotation` patch anchor for `1.9.0`, and sets `SW_AUTO_INSTALL_DEPENDENCIES: "off"` for SolidWorks MCP sessions.
- **3.3.4** — dsh 0.3 compatibility: widened `@deepseek-ai/dsh-mcp-client` peer range to `>=0.2.0-rc.1 <0.4.0-0` with matching `engines.dsh`, and rewrote `lib/mcp-client.mjs` to resolve the running host's copy (including inside `app.asar`) instead of a bare import.
- **3.3.3** — Bumped pinned `cad-deliver-mcp` from `1.0.1` to `1.1.1` (blocking unsupported file kinds and unreadable PDFs as `unknown`, requiring an occupied layer in `drawing.layers`, warning on GBK/UTF-8 mojibake, and inspecting all PDF pages) and derived pin assertions from `lib/upstream.json`.
- **3.3.2** — Audit hardening: fixed `THIRD-PARTY-NOTICES.md`, unified `pythonForDeliver` interpreter selection on AutoCAD-only hosts, added `cad-deliver-mcp` install and `.pin.json` / `zipSha256` verification to `install.ps1` and `bootstrap.ps1`, added `workDir` drive fallback, isolated non-Codex hosts from `~/.codex`, and added `DSH_SW_CAD_HOST` labels.
- **3.3.1** — Kept Antigravity `SessionStart` preflight (`scripts/antigravity-preflight.mjs`) silent (`{ injectSteps: [] }`) when healthy, emitting a `systemMessage` only on `WARN` / `MISSING` / failure.
- **3.3.0** — Pinned `cad-deliver-mcp==1.0.1` from PyPI (removing the frozen repository standards copy) and added the Antigravity plugin shell (`.antigravity-plugin/plugin.json`, `mcp_config.json`, root `hooks.json`, `scripts/antigravity-preflight.mjs`).
- **2.3.0** — Delegated `lib/deliver.py` checks to the upstream `cad-deliver-mcp` PyPI package while preserving the `unknown` (`exit 2`) `delivery.json` contract when missing.
- **2.2.0** — Hardened delivery checks (dimension-text vs. geometry mismatch, external DWG conversion, review-report evidence verification, `exit 2` for `unknown`) and switched SolidWorks directly to upstream `SW_MCP_DISCOVERY=search`.
- **2.1.1** — Consolidated AutoCAD skill to a single source, made `doctor` Codex-plugin-aware, allowed no-CAD hosts to keep `deliver` without throwing, and added `SECURITY.md`, 512px icon, and SHA-pinned GitHub Actions.
- **2.1.0** — Packaged `dsh-sw-cad` as a Codex plugin (`.codex-plugin/plugin.json`, `.mcp.json`, `hooks/hooks.json`, `.agents/plugins/marketplace.json`) with lazy skills and `SessionStart` preflight.

</details>

## License

MIT, Copyright (c) 2026 27painter — see [LICENSE](LICENSE). Upstream components keep their own MIT licences;
this repository redistributes neither.

Listed on the [M8ven Trust Index](https://m8ven.ai/mcp/27painter-dsh-sw-cad-72nbze) and on
[awesome-dsh-plugin](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin).

[![M8ven Score](https://m8ven.ai/badge/mcp/27painter-dsh-sw-cad-72nbze?v=cf1d61753707805eaa75dbd27f05c229)](https://m8ven.ai/mcp/27painter-dsh-sw-cad-72nbze?s=readme)
