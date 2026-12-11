# Teaching Skills for Codex

Codex-native packaging of the **Teaching Skills** suite — the full university
teaching lifecycle (design → build → assess → deliver → reflect → improve)
for OpenAI Codex CLI. This is the sibling Codex distribution of
[Teaching Skills for Claude Code](https://github.com/YujxZJCN/teaching-skills).

This repository vendors the suite as a **single Codex skill** that routes to
15 workflows by intent:

```text
skills/teaching-suite/
  SKILL.md            # router (<=1024-char description): intent -> workflow + ts-* aliases
  manifest.json       # adapter metadata + upstream commit pin
  VERSION
  agents/openai.yaml
  ts/                 # vendored content (each upstream SKILL.md -> WORKFLOW.md)
    <15 skills>/WORKFLOW.md + agents/ references/ templates/
    shared/ scripts/ commands/ MODE_REGISTRY.md
```

> Generated, not hand-edited. The canonical source is the Claude Code repo; this
> package is reproduced by `scripts/build_codex.py` there, with no drift. Do not
> edit files here directly — change the upstream suite and regenerate.

## Which repo do I want?

- **Claude Code** (CLI / VS Code / JetBrains): use
  [`YujxZJCN/teaching-skills`](https://github.com/YujxZJCN/teaching-skills) —
  native skills, `/plugin` install, `/ts-*` slash commands.
- **Codex CLI**: use this repo — the single-suite Codex skill with `ts-*` aliases.

## Install or update

Install the skill from this repo with the Codex skill installer:

```bash
python3 "$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo YujxZJCN/teaching-skills-codex \
  --ref main \
  --path skills/teaching-suite \
  --method git
```

To update an existing installation safely, move the old directory aside as a backup
(or delete it via your file manager) before rerunning the installer:

```bash
mv "$HOME/.codex/skills/teaching-suite" "$HOME/.codex/skills/teaching-suite.bak-$(date +%Y%m%d)"
python3 "$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo YujxZJCN/teaching-skills-codex \
  --ref main \
  --path skills/teaching-suite \
  --method git
```

On macOS / most Linux, Python 3 is `python3`. If your only `python` is Python 3,
substitute it.

## Use

Ask in natural language ("design a course on machine learning for 90 students",
"帮我设计一门中国高校 16 周的数据结构课程"), or use a Claude-style alias as a mode
shortcut: `ts-course`, `ts-exam`, `ts-rubric`, `ts-feedback`, `ts-case`,
`ts-grades`, `ts-cohort`, `ts-dashboard`, and more. The router
(`skills/teaching-suite/SKILL.md`) dispatches to the right workflow and enforces
the suite's non-negotiables.

The deterministic tooling travels too (runnable from any course directory after install):

```bash
python3 "$HOME/.codex/skills/teaching-suite/ts/scripts/check_passport.py" course_passport.yaml
python3 "$HOME/.codex/skills/teaching-suite/ts/scripts/check_alignment_gate.py" course_passport.yaml
python3 "$HOME/.codex/skills/teaching-suite/ts/scripts/check_quality_gate.py" course_passport.yaml
python3 "$HOME/.codex/skills/teaching-suite/ts/scripts/build_dashboard.py" course_passport.yaml
python3 "$HOME/.codex/skills/teaching-suite/ts/scripts/analyze_scores.py" --mode grades grades.csv
python3 "$HOME/.codex/skills/teaching-suite/ts/scripts/ingest_materials.py" --mode syllabus old_syllabus.docx
```

## Versioning

Codex package `0.3.0`. Vendored from
`YujxZJCN/teaching-skills@4aea4999c569` on 2026-12-01. The package version tracks
the adapter independently of the upstream suite version; see `manifest.json`.

## License

MIT — same as the upstream suite. Architecture inspired by
[academic-research-skills](https://github.com/Imbad0202/academic-research-skills)
and its Codex sibling.
