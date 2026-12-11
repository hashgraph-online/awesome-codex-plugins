---
description: "Audit & rebuild existing slide deck (.pptx/.md) / 审查并重构现有PPT课件"
argument-hint: "[path/to/slides.pptx or slides.md]"
---

Trigger the `deck-studio` skill in `restyle` mode. Runs `ts/scripts/ingest_materials.py --mode deck-audit` for deterministic R1/R4/R7/R10 findings on `.pptx`/`.md` decks, then rebuilds the deck to assertion-evidence and WCAG standards.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/deck-studio/WORKFLOW.md`.
