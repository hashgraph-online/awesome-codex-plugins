# ⚡ kicad-happy

[![CI](https://github.com/aklofas/kicad-happy/actions/workflows/ci.yml/badge.svg)](https://github.com/aklofas/kicad-happy/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Mentioned in Awesome KiCad](https://awesome.re/mentioned-badge.svg)](https://github.com/joanbono/awesome-kicad)

AI-powered design review for KiCad. Analyzes schematics, PCB layouts, and Gerbers. Catches real bugs before you order boards.

Works with **[Claude Code](https://docs.anthropic.com/en/docs/claude-code)**, **[OpenAI Codex](https://github.com/openai/codex)**, **[GitHub Copilot CLI](https://docs.github.com/en/copilot)**, **[Google Antigravity](https://antigravity.google)**, and **[opencode](https://github.com/sst/opencode)**, as a **GitHub Action** for automated PR reviews, or as standalone Python scripts you can run anywhere.

The skills parse your schematic and PCB into structured data, check component values against datasheets, flag common design errors, and carry the design through sourcing and fab ordering.

## 🔬 What it looks like in practice

Point your agent at a KiCad project and it does the rest — parses your schematic and PCB files, traces the nets, computes rail voltages from the feedback dividers it finds, and tells you what's wrong before you spend money on boards.

> "Review my board before I order it"

Here's a condensed **Example** of one review: an 8-layer mixed-signal board from the open-source test corpus.

**The power tree.** Each output comes from its feedback divider and the regulator's reference voltage. Junction temperatures are estimates from the package, the PCB copper and an assumed load.

```
VIN_PROTECTED ── U801  MIC28517 buck   R809 4.99k / R810 681    → 5V    4.996 V   Tj ≈ 27 °C
5V ──┬────────── U1101 TLV62569 buck   R1101 45.3k / R1102 10k  → 3V3   3.318 V   Tj ≈ 68 °C
     └────────── U1301 LM27313 boost   R1303 62k / R1302 13.3k  → 7V    6.964 V   Tj ≈ 56 °C
```

**Analog circuits, checked in SPICE.** It finds each filter, gain stage and current shunt, works out what it should do, and simulates it in ngspice:

```
R104 / C104   RC low-pass      159.2 Hz calculated            158.8 Hz simulated
R110 / C111   RC high-pass      3.39 Hz calculated             3.39 Hz simulated
U404          inverting amp    gain −2 (R414 2k / R411 1k)    6.02 dB simulated
R1015         10 mΩ shunt      5 A full scale at 50 mV
```

**The crystal.** X301 is a 25 MHz crystal specified for an 8 pF load. Its two 6 pF caps give about 6 pF (3 pF in series plus an assumed 3 pF of stray), 25 % low, so it's flagged as marginal: the oscillator runs slightly fast.

**The EMC test plan.** It lists the frequency bands to scan and what lands in each: harmonics of the switching regulators from 30 MHz up, and the 25 MHz crystal's harmonics at 50, 75, 100 and 125 MHz. Near-field probe points come with board coordinates: the five switching inductors and the crystal.

**On other boards in the corpus**, each checked by hand against KiCad's own netlist:

- **A rail at the wrong voltage.** A TPS560430 buck feeds the rail named `+5V` through a 10k / 3.16k feedback divider. With the part's 1.0 V reference, the power tree shows 4.17 V; that divider gives 5 V only with a 1.2 V reference.
- **The wrong crystal load caps.** A 12 MHz crystal specified for a 20 pF load has two 15 pF caps, which give about 10.5 pF, 47.5 % low: the oscillator runs fast and may start poorly.
- **A core rail wired to ground.** On an RP2040 board, all four capacitors on the 1.1 V core rail are flagged as shorted out, with both pins on one net. The cause: the `+1V1` rail and ground are the same net, so the chip's core supply pins are tied to GND.

For complete examples with all sections, see:

- [Example 1: Robot controller](example-report-1.md) — schematic + PCB + EMC + SPICE, 184 components
- [Example 2: GNSS disciplined oscillator](example-report-2.md) — full workflow including datasheet sync, 296 components, 10 power rails, Ethernet + USB + SMA

For the end-to-end walkthrough from S-expression parsing through signal detection and datasheet cross-referencing, see [How It Works](how-it-works.md).

## 🚀 Install

**Claude Code:**

```
/plugin marketplace add aklofas/kicad-happy
/plugin install kicad-happy@kicad-happy
```

**OpenAI Codex:** use Codex's built-in skill installer.

> "Use $skill-installer to install the kicad-happy skills from https://github.com/aklofas/kicad-happy"

**GitHub Copilot CLI** (GitHub CLI 2.90.0 or newer):

```bash
for skill in kicad spice emc datasheets bom digikey mouser lcsc element14 jlcpcb pcbway; do
  gh skill install aklofas/kicad-happy $skill
done
```

**Google Antigravity CLI (`agy`) / Gemini:**

```bash
agy plugin install https://github.com/aklofas/kicad-happy.git
```

**opencode:** clone the repo and run `opencode` in it. The repo's `.opencode/opencode.json` loads all 11 skills from `./skills/`.

```bash
git clone https://github.com/aklofas/kicad-happy.git
cd kicad-happy
opencode
```

> [!TIP]
> [`install-guidance.md`](install-guidance.md) covers manual symlink installs, Windows, upgrades (including when Claude Code's `/plugin update` misses a new version), release candidates, global opencode installs and troubleshooting. An agent can read it and do the install for you.

The analysis scripts are **pure Python 3.10+** with zero required dependencies. No pip install, no Docker, no KiCad installation needed.

## ⚙️ GitHub Action

Also available as a **GitHub Action** for automated PR reviews. Every push and PR that touches KiCad files gets a commit status check and a structured review comment — power tree, SPICE results, EMC risk, thermal analysis, and more. Optionally chain with Claude for AI-powered natural-language reviews.

See the **[GitHub Action setup guide](github-action.md)** for workflow examples, diff-based PR reviews, and AI-powered review configuration.

## 📦 Skills

| Skill          | What it does                                                                                                                                                                                                                                         |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **kicad**      | ⚡ Parse and analyze KiCad schematics, PCB layouts, Gerbers, and PDF reference designs. Automated subcircuit detection, design review, DFM.                                                                                                           |
| **spice**      | 🔬 SPICE simulation — generates testbenches for detected subcircuits, validates filter frequencies, opamp gains, divider ratios. Monte Carlo tolerance analysis. ngspice; explicit-only LTspice, Xyce and PSpice runner for complete external decks. |
| **emc**        | 📡 EMC pre-compliance — 44 rule checks for radiated emission risks, PDN impedance, diff pair skew, ESD paths. FCC/CISPR/automotive/military.                                                                                                         |
| **datasheets** | 📄 Extract structured specs from datasheet PDFs — pinouts, electrical characteristics, peripherals, topology. Per-MPN caching with quality scoring. Consumed by kicad/emc/spice/thermal.                                                             |
| **bom**        | 📋 Full BOM lifecycle — analyze, source, price, export tracking CSVs, generate per-supplier order files.                                                                                                                                             |
| **digikey**    | 🔎 Search DigiKey for components and download datasheets via API.                                                                                                                                                                                    |
| **mouser**     | 🔎 Search Mouser for components and download datasheets.                                                                                                                                                                                             |
| **lcsc**       | 🔎 Search LCSC for components (production sourcing, JLCPCB parts library).                                                                                                                                                                           |
| **element14**  | 🔎 Search Newark/Farnell/element14 (one API, three storefronts).                                                                                                                                                                                     |
| **jlcpcb**     | 🏭 JLCPCB fabrication and assembly — design rules, BOM/CPL format, ordering workflow.                                                                                                                                                                |
| **pcbway**     | 🏭 PCBWay fabrication and assembly — turnkey with MPN-based sourcing.                                                                                                                                                                                |

## 🖐️ Ask about specific circuits

You don't have to ask for a full design review — just point the agent at whatever you're working on:

> "Check the two capacitive touch buttons on my PCB for routing or placement issues"

> "Is my boost converter loop area going to cause EMI problems?"

> "Trace the enable chain for my power sequencing — is the order correct?"

> "Are the differential pairs on my USB routed correctly?"

The agent runs the analysis scripts, then autonomously digs deeper — tracing nets, analyzing zone fills, calculating clearances, reading datasheets.

## What the analysis covers

| Domain            | What it checks                                                                                                                                                                                                 |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Power**         | Regulator Vout from feedback dividers (Vref table of 157 regulator families), power sequencing, enable chains, inrush, sleep current                                                                           |
| **Analog**        | Opamp gain/bandwidth (per-part behavioral models), voltage dividers, RC/LC filters, crystal load caps                                                                                                          |
| **Protection**    | TVS/ESD mapping, reverse polarity FETs, fuse sizing, clamping voltage                                                                                                                                          |
| **Digital**       | I2C pull-up validation with rise time calculation, SPI CS counts, UART voltage domains, CAN termination                                                                                                        |
| **Domain**        | RF chains, Ethernet, HDMI, memory, BMS, motor drivers, sensors, display/touch, audio, LED drivers, debug interfaces, and more (72 schematic detectors in all, listed in [VALIDATION.md](VALIDATION.md))        |
| **Derating**      | Capacitor voltage (ceramic 50%/electrolytic 80%), IC abs max, resistor power. Commercial/military/automotive profiles. Over-designed component detection.                                                      |
| **PCB**           | Thermal via adequacy, zone stitching, trace width vs current, DFM scoring, impedance, proximity/crosstalk                                                                                                      |
| **Manufacturing** | MPN coverage audit, JLCPCB/PCBWay format export, assembly complexity scoring                                                                                                                                   |
| **Lifecycle**     | Component EOL/NRND/obsolescence alerts, temperature grade audit, alternative part suggestions                                                                                                                  |
| **Thermal**       | Junction temperature estimation for LDOs, switching regulators, shunt resistors. Package Rθ_JA lookup, PCB thermal via correction, proximity warnings for caps near hotspots.                                  |
| **EMC**           | Ground plane voids, decoupling, I/O filtering, switching harmonics, clock routing, diff pair skew, board edge radiation, PDN impedance, ESD paths, crosstalk, thermal derating. FCC/CISPR/automotive/military. |

## 🔬 SPICE simulation

> "Sweep my LC matching network and show me where it actually resonates vs where I designed it"

> "What's the actual phase margin on my opamp filter stage with this TL072?"

> "Run SPICE on everything the analyzer detected and tell me what doesn't look right"

The **spice** skill goes beyond static analysis. It automatically generates SPICE testbenches for detected subcircuits — RC/LC filters, voltage dividers, opamp stages, feedback networks, transistor switches, crystal oscillators — runs them, and reports whether simulated behavior matches calculated values.

For op-amps it can resolve (49 in the built-in table, more through distributor APIs), it uses **per-part behavioral models** with the real GBW, slew rate, and output swing from distributor APIs or a built-in lookup table. When both schematic and PCB exist, it inserts **PCB trace parasitics** into low-pass RC-filter simulations.

```
Simulation: 14 pass, 1 warn, 0 fail
  RC filter R5/C3 (fc=15.9kHz): within tolerance, <0.3% error
  Opamp U4A (inverting, gain=-10): 20.0dB, within tolerance
    Bandwidth 98.8kHz (LM324 behavioral, GBW=1.0MHz)
    Note: signal frequency should stay below 85kHz for <1dB gain error
```

**Monte Carlo tolerance analysis** runs each subcircuit N times with component values drawn inside their tolerance bands and reports the spread and which part dominates it. **What-if sweeps** show what a value change does to every detected subcircuit before you edit the schematic ("what happens if I change R5 from 10k to 4.7k?").

Requires ngspice (auto-detected; LTspice, Xyce and PSpice run only complete external decks, through the explicit `run_external_deck.py` runner). Without it, simulation is skipped — the rest of the analysis still works. For the full methodology — see **[SPICE Integration Guide](spice-integration.md)**.

## 📡 EMC pre-compliance

> "Will my board pass FCC Class B? Check for EMC issues."

> "Analyze my switching regulator layout for EMI problems"

> "Check my differential pairs for skew-induced common-mode radiation"

The **emc** skill predicts the most common causes of EMC test failures — ground plane voids, insufficient decoupling, unfiltered I/O cables, switching regulator harmonics, differential pair skew, and more. Its 44 rule checks run on the schematic and PCB analyzer output, using geometric checks and analytical emission formulas (Ott, Paul, Bogatin). With `--spice-enhanced` and a simulator, the PDN impedance check runs an AC sweep of the same network (PDN findings stay heuristic) — otherwise analytical models are used.

```
EMC risk score: 68.5/100
  error:    3 — SPI_CLK crosses ground plane void on In1.Cu,
                USB diff pair 5.2mm skew (exceeds 25ps limit),
                no ground via near TVS U5
  warning:  3 — decoupling cap 7mm from U3, clock on outer layer,
                via stitching gap near J2
  info:     4 — cavity resonance at 715 MHz, switching harmonics
                in 30-88 MHz band

Pre-compliance test plan:
  Focus band: 30-88 MHz (12 switching harmonics from U1, U4)
  Highest risk interface: J1 (USB-C, unfiltered, 480 Mbps)
  Probe points: L1 (45.2, 32.1)mm, Y1 (62.0, 18.5)mm
```

It also traces PDN impedance from each regulator through the board to its loads, flags a downstream switching regulator that injects transients onto its upstream rail, and writes a pre-compliance test plan: frequency bands to focus on, interfaces ranked by risk, and near-field probe points. FCC, CISPR, automotive (CISPR 25) and military (MIL-STD-461G) limits are supported. For the full methodology — see **[EMC Pre-Compliance Guide](emc-precompliance.md)**.

## 📄 Datasheets — sync and extract

> "Sync datasheets for my board at `hardware/rev2/`"

> "What's the EN-pin threshold on the LDO I'm using?"

Datasheets flow through kicad-happy in two stages:

**Sync (download).** Pulls PDFs for every component with an MPN from DigiKey, LCSC, element14, or Mouser into a local `datasheets/` directory, and checks each PDF against the expected part number. In a test on 240 components from 8 open-source KiCad projects, 96% of the datasheets downloaded.

**Extract (parse).** The **datasheets** skill turns those PDFs into structured JSON — pinouts, voltage ratings, electrical characteristics, peripherals, topology, SPICE model coefficients. Extractions are cached per-MPN under `<project>/datasheets/extracted/` and scored (typed extractions on a 0–100 pinout/base/category rubric; legacy caches on the older five-dimension rubric). Analyzer skills (`kicad`, `emc`, `spice`, `thermal`) consume the cache through a shared helper API with trust gates — so a schematic finding tagged `confidence: datasheet-backed` means a scored extraction produced the underlying fact, not a keyword match on the part number.

For the full pipeline — page selection, the quality rubric, the consumer API, and what it deliberately doesn't do — see **[Datasheet Extraction Guide](datasheet-extraction.md)**.

## 📋 BOM management — from schematic to order

> "Source all the parts for my board, I'm building 5 prototypes"

The BOM skill manages the full lifecycle of your bill of materials — using your KiCad schematic as the single source of truth. No separate spreadsheets to keep in sync, no copy-pasting between tabs.

The agent analyzes your schematic to detect which distributor fields are populated (and which naming convention you're using — it handles dozens of variants like `Digi-Key_PN`, `DigiKey Part Number`, `DK`, etc.), identifies gaps, searches distributors to fill them, validates every match, and exports per-supplier order files in the exact upload format each distributor expects.

> "I need a 3.3V LDO that can do 500mA in SOT-223, under $1"

The distributor skills answer part searches like this one with live price and stock from DigiKey, Mouser, LCSC and element14.

## 🏭 Manufacturing

> "Is this board ready to order?"

> "Generate the BOM for JLCPCB assembly"

**Fab release gate** — an automated pre-order checklist that cross-references your schematic, PCB, and Gerber data:

```
Fabrication Release Gate — 8 check categories

  Routing completeness     ✓ PASS  All 240 nets routed
  BOM readiness            ⚠ WARN  3 components missing MPN
  DFM compliance           ✓ PASS  No spacing violations, standard tier compatible
  Documentation            ✓ PASS  Title block, revision, fab notes present
  Schematic ↔ PCB match    ✓ PASS  296 components matched, 0 orphans
  Gerber verification      ✓ PASS  All layers present, drill file valid
  Thermal analysis         ⚠ WARN  U3 junction temp 92°C (margin: 18°C)
  EMC pre-compliance       ⚠ WARN  Score 68.5/100 — 3 error findings

  Result: CONDITIONAL PASS (3 warnings to review before ordering)
```

**BOM export** — cross-references LCSC part numbers, formats to JLCPCB's exact spec, flags basic vs extended parts. Per-supplier upload files — DigiKey bulk-add CSV, Mouser cart format, LCSC BOM — with quantities already computed for your board count + spares.

## 🗺️ Workflow

1. **Design** your schematic and lay out the PCB in KiCad
2. **Sync datasheets** — the agent downloads PDFs and extracts structured specs for every MPN
3. **Design review** — the agent runs schematic, PCB, cross-analysis, EMC, SPICE, and thermal analyzers, cross-references against datasheets, and writes a structured report with findings ranked by severity
4. **Iterate** — fix issues, re-run the review, compare against the previous run with built-in diff analysis
5. **Source** components from DigiKey/Mouser (prototype) or LCSC (production)
6. **Export** BOM + per-supplier order files for your assembler
7. **Order** from JLCPCB or PCBWay with generated BOM/CPL files

Or set up the [GitHub Action](github-action.md) and get automated analysis on every PR.

## Optional setup

**SPICE simulator** (for the spice skill): `apt install ngspice`. Auto-detected.

**API keys** (for distributor skills — falls back to web search without them):

| Service   | Env variable                                 | Notes                                                   |
| --------- | -------------------------------------------- | ------------------------------------------------------- |
| DigiKey   | `DIGIKEY_CLIENT_ID`, `DIGIKEY_CLIENT_SECRET` | [developer.digikey.com](https://developer.digikey.com/) |
| Mouser    | `MOUSER_SEARCH_API_KEY`                      | My Mouser → APIs                                        |
| element14 | `ELEMENT14_API_KEY`                          | [partner.element14.com](https://partner.element14.com/) |
| LCSC      | *none*                                       | Free community API                                      |

**Optional Python packages and tools:**

- `requests` 2.32.2 or newer: some manufacturer sites, such as analog.com, time out over urllib but answer `requests`. An older `requests` is used only with `datasheets.allow_private_hosts`.
- `playwright`: for datasheet sites that need JavaScript. It is used only with `datasheets.allow_private_hosts` in `~/.kicad-happy.json`, because the browser resolves each host itself.
- `pdftotext` (poppler-utils): PDF text extraction.

## ✅ KiCad version support

| Version      | Schematic                     | PCB               | Gerber |
| ------------ | ----------------------------- | ----------------- | ------ |
| KiCad 11 RC1 | Early (see below)             | Early (see below) | Full   |
| KiCad 10     | Full                          | Full              | Full   |
| KiCad 9      | Full                          | Full              | Full   |
| KiCad 8      | Full                          | Full              | Full   |
| KiCad 7      | Full                          | Full              | Full   |
| KiCad 6      | Full                          | Full              | Full   |
| KiCad 5      | Full (legacy `.sch` + `.lib`) | Full              | Full   |

KiCad 11 is not released yet. Support is early: tested against its first release candidate (RC1), and may change before KiCad 11 ships. Known gaps: KiCad 11 changes a few connectivity rules (a wire end touching the middle of another wire now connects, for example), which changes the nets on 44 of 3,221 corpus designs; this release still reads them the KiCad 10 way. Rule areas that set DNP per variant are not read yet.

## 🎯 Release notes

**Current release: v3.0.3 — close reading.** Fixes only. The analyzers read design files closer to the way KiCad does, with early KiCad 11 reading (tested against KiCad 11 RC1), and read a circuit more carefully before reporting a problem: VM-001 takes a part's logic level from its I/O supply and a net's level from the pins that drive it, so most false 5 V / 3.3 V crossings on FPGAs, SoCs, translators and modules go away (VM-001 errors on the regression corpus fall from 14,294 to 3,335); an LC filter needs a capacitor to ground, RF matching networks start from an antenna connector, and a part valued `DNP`, `DNF` or `NC` is left out of the schematic checks like a DNP part. Datasheet-backed checks skip stale or low-scoring extractions. Upgrading: findings move on most designs (far fewer VM-001, LC and RF matching findings; new USB VBUS capacitance and 3.3 V-into-5 V CMOS warnings); every RF matching `finding_id` changes; `inputs.config_hash` covers every config file that applied; `simulate_subcircuits.py` runs on ngspice only.

Earlier releases and the full story of each are in [release-notes.md](release-notes.md); line-level detail is in the [CHANGELOG](CHANGELOG.md).

## 🧪 Test harness

Everything above was run against a [corpus of 6,100+ open-source KiCad projects](https://github.com/aklofas/kicad-happy-testharness) — the kind of designs real engineers actually build. The corpus spans hobby boards, production hardware, motor controllers, RF frontends, battery management systems, IoT devices, audio amplifiers, and everything in between. KiCad 5 through 10, plus files saved by KiCad 11 development builds. Single-sheet and multi-sheet hierarchical. 2-layer through 6-layer. The corpus checks stability: a change in analyzer output is caught and has to be declared. It does not prove the output is correct. For full methodology and reproducibility instructions, see [VALIDATION.md](VALIDATION.md).

**The numbers:**

| Metric                      | Value                                         |
| --------------------------- | --------------------------------------------- |
| Repos in corpus             | 6,130                                         |
| Schematic files analyzed    | 42,100                                        |
| PCB files analyzed          | 21,224                                        |
| Gerber directories analyzed | 6,067                                         |
| EMC pre-compliance analyses | 42,100                                        |
| SPICE simulation runs       | 42,100                                        |
| Components parsed           | 1,554,985                                     |
| Nets traced                 | 2,186,450                                     |
| Regression assertions       | 3,380,568 at 100.0% pass rate                 |
| Bugfix regression guards    | 176 (100% pass — no fixed bugs have returned) |
| Closed analyzer issues      | 1,060                                         |

Three-layer regression testing catches drift at every level:

| Layer          | What it catches                                                                                   |
| -------------- | ------------------------------------------------------------------------------------------------- |
| **Baselines**  | Output drift between analyzer versions                                                            |
| **Assertions** | Hard regressions on known-good results (component counts, detected subcircuits, signal paths)     |
| **LLM review** | Semantic issues deterministic checks miss — findings get promoted to machine-checkable assertions |

## 🎨 Why KiCad?

This project exists because **KiCad is absolutely incredible**. Fully open-source, cross-platform, backed by CERN, with a community that ships features faster than most commercial tools. It's used everywhere from weekend hobby projects to production hardware at real companies.

What makes this project possible is KiCad's **open file format**. Every schematic, PCB layout, symbol, and footprint is stored as human-readable S-expressions, so your AI agent can read your KiCad files directly, understand every component, trace every net, and reason about your design the way a human engineer would. No export plugins, no export steps, no intermediary formats. Just your KiCad project and a terminal.

## 📜 License

MIT — see [LICENSE](LICENSE). Release history is in the [CHANGELOG](CHANGELOG.md); development guidelines are in [CONTRIBUTING.md](CONTRIBUTING.md).

---

*Built with [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and [OpenAI Codex](https://github.com/openai/codex).* 🤖
