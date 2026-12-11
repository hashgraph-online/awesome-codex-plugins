---
description: "Render real slide deck (Marp/Pandoc/Beamer/python-pptx) / 制作并渲染幻灯片"
argument-hint: "[slide outline or lecture notes, format (marp/beamer/pptx)]"
---

Trigger the `deck-studio` skill in `deck` mode. Turns a slide outline or lecture notes into a rendered slide deck via Marp, Pandoc, Beamer (11pt canvas-aware), or python-pptx with WCAG minimums enforced; degrades honestly to source + install commands if tools are absent.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/deck-studio/WORKFLOW.md`.
