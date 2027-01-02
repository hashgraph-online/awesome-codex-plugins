# Agentiqa agent skill

A user-facing [agent skill](https://docs.agentiqa.com/docs/agent-skill) that teaches
an AI coding agent (Claude Code and compatible agents) how to drive
[Agentiqa](https://agentiqa.com?utm_source=github&utm_medium=readme&utm_campaign=plugin&utm_content=home) — the AI QA agent for web apps — across all four
surfaces: the CLI, the web app, the desktop app, and the GitHub Action. That
includes choosing the project the work lands in — create, switch, inspect, retarget —
the interactive plan-authoring loop: explore, review the draft in chat, save on
approval, run, and revise a saved plan by id; and AI Quality Manager's review suggestions
(Update test? / Possible bug / Add test?), approved only on the user's explicit yes.

Progressive disclosure: a compact `SKILL.md` with the essentials, bundled
`references/` files (CLI, projects, QA review, service keys, JSON envelope, exit
codes, quickstarts, GitHub Action), and a delegation to
`https://docs.agentiqa.com/llms-full.txt` for anything unbundled.

## Install (Claude Code)

Ships with the Agentiqa plugin:

```
/plugin marketplace add Agentiqa/agentiqa-plugin
/plugin install agentiqa@agentiqa
```

The agent loads it on demand when you ask to test an app with Agentiqa, run
saved plans unattended, or parse an Agentiqa result.

## Contents

```
agentiqa/
├── SKILL.md                 # entry point (progressive disclosure)
└── references/
    ├── quickstarts.md       # first-run for all four surfaces
    ├── cli.md               # explore / run / project / plan / runs / auth, flags, engine modes
    ├── cli-projects.md      # project list/use/current/get/create/update — envelope, ladder, codes
    ├── review.md            # QA review suggestions: cards, list/show/approve/reject, evidence, GitHub Action
    ├── service-keys.md      # minting + using sk_ keys
    ├── github-action.md     # agentiqa/qa-action@v1
    ├── json-envelope.md     # schemaVersion:1 result shape
    └── exit-codes.md        # the 4-code contract + retry-on-3
```

The stable essentials are bundled here; the live docs
(`https://docs.agentiqa.com`) are the source of truth for anything newer.
