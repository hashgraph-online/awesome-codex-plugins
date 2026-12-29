---
name: deja-reflect
description: Read-only periodic retrospective and memory curation with deja-vu. Review what was decided, what commands broke and what repaired them, then propose durable rules, repo instructions and team cards, and apply only what the user confirms.
metadata:
  openclaw:
    homepage: https://vshulcz.github.io/deja-vu/
    requires:
      bins:
        - deja
    install:
      - kind: brew
        formula: deja-vu
        bins: [deja]
      - kind: node
        package: "@vshulcz/deja-vu"
        bins: [deja]
---

Run a periodic review of a project's memory, and propose what to keep, verify, update or retire. Every step before the user's confirmation only reads. If `deja` is not on PATH, tell the user it is not installed and point them to `brew install deja-vu` or `npm install -g @vshulcz/deja-vu` rather than downloading it automatically.

## Workflow

1. **Gather, changing nothing:**
   - `deja orient` — projects, recent sessions and settled notes for the current directory. Add `--project <name>` when the review is about another tree, `--scope personal|team|all` to widen it, `--limit n` to bound it.
   - `deja review [rev|range]` — prior sessions and settled notes that touched the changed files. With no revision it reads the uncommitted changes, or HEAD when the tree is clean.
   - `deja rules candidates --since 30d` — the turns where the user corrected an agent, which is the raw material for a rule. Widen to `--since 180d` when the window is quiet.
   - `deja fix "<error>"` — commands that repaired a recurring failure.
   - `deja team status --json` — per team: mode, and the counts of verified, unverified, expired cards and pending queue entries.
   - `deja team queue list` — the candidates staged in manual mode, waiting for a decision.
   - `deja team search <query> --include-unverified` — cards that already cover a finding, so you do not write a duplicate.

2. **Sort every finding into one of five piles:**
   - **Rules.** `deja rules` reports the rules file, `~/.config/deja/rules.md`, and which agents it reaches; `deja rules sync` copies it into each agent's global rules file as a marked block. Turn a repeated correction into one imperative line, and skip anything already obvious from the code.
   - **Repo instructions.** `CLAUDE.md` and `AGENTS.md`, in the repo and in the user's home. Name the file and the line; do not edit either before the user agrees.
   - **Cards to verify.** `deja team verify <id-prefix>` promotes a card that autopilot captured, or that another member's agent drafted. Do it only when the sessions actually confirm the card — two members' cards or an explicit confirmation, not a single session you wrote yourself. Verification is a claim about the team's shared truth, not a cleanup step. In manual mode your own `deja remember --scope team` lands in the queue instead, and `deja team queue approve <id>` is what publishes it.
   - **Cards to update or retire.** A card is `stale` when a file it cites has a different blob at HEAD; `deja team show <id>` lists the `stale_files`. Stale means the code moved, not that the card is wrong: read the file at HEAD, then either restate the card with `deja remember --scope team --kind topic --topic <key> "<replacement>"` (which queues it in manual mode), or retire it with `deja team retract <id-prefix> --reason "<what replaced it>"`. Never retract a card you have not re-checked.
   - **Queue triage,** in manual mode: `deja team queue approve <id>`, `deja team queue drop <id>`, or `deja team queue edit <id> --summary "<text>" [--body <text|->] [--topic <key>] [--kind <kind>]`. Approve only what you can restate in one sentence the team would recognise.

3. **Present one plan and stop.** Group the lines by destination, one line each, with the exact command you would run and which pile it came from. Ask about a pile as a whole rather than each line, except where a line changes shared team memory: that one is asked on its own.

4. **Apply only what was approved,** and say what changed.

## Keep

Architectural invariants, non-obvious required flags and commands, rejected approaches and why they failed, and project rules the user stated.

## Skip

Anything already visible from reading the code, temporary debugging steps, one-off typos, and anything the sessions do not support.

## Never

- Write to team memory, verify a card or retract one without the user's confirmation.
- Run `deja rules sync`, `deja team sync` or an install on your own initiative.
- Present a download URL, or a one-off package runner, in place of the documented install.
