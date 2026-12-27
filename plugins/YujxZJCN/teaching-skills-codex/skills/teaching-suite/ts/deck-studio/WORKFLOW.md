---
name: deck-studio
description: "Slide deck production for university professors: renders Marp, Pandoc, Beamer (11pt canvas-aware), or python-pptx slide decks, builds WCAG-checked course visual themes, generates code-based colorblind-safe figures, produces student PPT handouts, audits/restyles existing .pptx/.md decks, and builds academic posters. Never fakes a render. Triggers on: make slides, PPT, PowerPoint, slide deck, beamer, presentation, lecture slides, poster, render my slides, slide theme, restyle deck, 做PPT, 幻灯片, 课件制作, PPT讲义, 幻灯片讲义, 幻灯片美化, 海报, 演示文稿."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 2
  related_skills:
    - lesson-builder
    - course-publisher
    - teaching-pipeline
---

# Deck Studio — Slide Production Team

Turns confirmed slide outlines and lecture notes into verified slide files (`Marp`,
`Pandoc`, `Beamer/tectonic`, `python-pptx`), course visual themes, code-generated figures,
handouts, posters, and deterministic restyle audits (`ts/scripts/ingest_materials.py --mode deck-audit`).

> **Prime rule:** never fake a render. Markdown source is always produced; binary output
> exists only when a real tool built it and the file was verified on disk.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Turn my Week 5 slide outline into a PowerPoint deck using our university template
帮我把这份大纲做成中文 PPT 幻灯片（每行不超过16汉字，配色符合无障碍标准）
Audit and restyle my old lecture5.pptx — check actual font sizes and contrast
Make a figure: cache hit rate vs cache size, three eviction policies (colorblind-safe)
I need an A0 poster for the teaching innovation showcase
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `deck` | "Make/render slides from…" | `ts/deck-studio/agents/renderer_agent.md` → `ts/deck-studio/agents/deck_designer_agent.md` (Part B) → `ts/deck-studio/agents/figure_maker_agent.md` → `ts/deck-studio/agents/renderer_agent.md` | Marp source + verified PDF/PPTX/HTML build |
| `theme` | "Build a course visual theme" | `ts/deck-studio/agents/deck_designer_agent.md` (Part A) | Theme spec (`ts/deck-studio/templates/theme_spec_template.md`) + `course.css` or PPTX map |
| `figure` | "Make a diagram/chart of…" | `ts/deck-studio/agents/figure_maker_agent.md` | Code-rendered graphic (`matplotlib`/`mermaid`/`TikZ`) + script + alt text |
| `handout` | "Student PPT handout version / PPT讲义" | `ts/deck-studio/agents/renderer_agent.md` | One-per-page + notes or condensed handout build |
| `restyle` | "Audit/rebuild my old deck / 幻灯片美化" | `ts/deck-studio/agents/deck_designer_agent.md` (Part C) → builders | `ingest_materials.py --mode deck-audit` R1–R11 report + rebuilt deck |
| `poster` | "Make an academic/teaching poster / 海报" | `ts/deck-studio/agents/deck_designer_agent.md` (Part B) + `ts/deck-studio/agents/figure_maker_agent.md` + `ts/deck-studio/agents/renderer_agent.md` | Single large-canvas poster source + verified build |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Writing lecture prose, course handouts (`课程讲义`), or slide outlines from scratch | `lesson-builder` |
| Publishing course site / LMS packages | `course-publisher` |
| Recording video scripts over slides | `media-scripter` |

## Agent Team (3)

| Agent | File | Role |
|-------|------|------|
| `deck_designer_agent` | `ts/deck-studio/agents/deck_designer_agent.md` | Course `theme` (WCAG 2.1 AA ≥18pt/14pt-bold large-text rule, Beamer 11pt floor), `deck` sequence (Part B), and deterministic `restyle` audit (Part C) |
| `figure_maker_agent` | `ts/deck-studio/agents/figure_maker_agent.md` | Code-rendered charts/diagrams (`matplotlib`/`mermaid`/`TikZ`), Okabe–Ito palette + R9 non-color encodings, alt text |
| `renderer_agent` | `ts/deck-studio/agents/renderer_agent.md` | Toolchain detection, real builds, cross-platform slide-count verification, `handout`/`poster` rendering — never fakes a render |

## Workflow (`deck` mode)

```
Phase 0  LOAD        — read lessons/W<N>_slides_outline.md (or notes), theme spec, region_preset
Phase 1  TOOLCHAIN   — READ ts/deck-studio/agents/renderer_agent.md; detect installed tools honestly
         🧑 Tier 1/2 checkpoint: toolchain + target format confirmed
Phase 2  DESIGN      — READ ts/deck-studio/agents/deck_designer_agent.md (Part B); map outline to valid Marp
                       source (ts/deck-studio/templates/deck_source_template.md, YAML # comments only)
Phase 3  FIGURES     — READ ts/deck-studio/agents/figure_maker_agent.md; render figure scripts + alt text
Phase 4  RENDER      — READ ts/deck-studio/agents/renderer_agent.md; build for real, verify file & slide count,
                       run accessibility pass + ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint: verified artifact path + R-check findings → update passport artifact_refs[]
```

## Iron rules

1. **Source is truth; never fake a render.** Missing tools degrade honestly with install commands.
2. **Enforced accessibility floor:** 24pt PPT/Marp body (11pt Beamer `128×96mm`), WCAG 2.1 AA
   contrast (`≥4.5:1` body, `≥3:1` for `≥18pt` regular / `≥14pt` bold), Okabe–Ito + R9
   non-color encoding, alt text on every figure.
3. **Figures are reproducible code** stored alongside images.
4. **Content fidelity:** zero added domain claims; inherited `[VERIFY]` markers survive untouched.

## Outputs

- `decks/W<N>_deck.md`, verified `.pdf`/`.pptx`/`.html`, `decks/figures/*` + `src/*`
- `decks/theme/theme_spec.md` + `course.css`, `decks/restyle_audit.md`, `decks/W<N>_handout.pdf`, `decks/poster_<name>.md`

## References

- `ts/deck-studio/references/slide_design_rules.md`, `ts/deck-studio/references/toolchain_guide.md`
- `ts/deck-studio/templates/theme_spec_template.md`, `ts/deck-studio/templates/deck_source_template.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/pedagogy_foundations.md` (§7, §9),
  `ts/shared/course_passport_schema.md`, `ts/shared/checkpoint_protocol.md`,
  `ts/shared/output_self_check.md`, `ts/shared/quality_gate_protocol.md`
