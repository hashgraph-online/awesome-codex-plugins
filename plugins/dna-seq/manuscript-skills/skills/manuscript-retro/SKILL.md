---
name: manuscript-retro
description: >-
  Find where a run of this plugin made its agent struggle, from what the run left: commands that failed or were
  refused, checks written more than once, workspaces built again, scripts the agent had to write around ours, flags
  a stage dismissed as false alarms, slow stages, and, when the session's transcript or the agent's own log is
  given, its tool errors and the struggles it wrote down. Each defect gets its evidence, the skill or script that
  owns it and the fix, checked so none rests on a guess; the result is a to-do for the plugin's maintainers or one
  issue an outside user can send them. Use after a run that felt hard, failed or needed workarounds, or when asked
  what to fix in manuscript-skills. Use manuscript-coauthors' gap report for what a run missed in the paper, and
  manuscript-improve to run the paper's review itself.
---

# Where did the run struggle?

Every other skill reads a manuscript. This one reads a run of the plugin: what made its agent fail, wait, guess,
redo or write its own code. The fixes that shipped from such readings (a lock held through a nine-minute scan, a
correct DOI reported as broken, a defender with no brief, four scripts an agent wrote to finish one review) were all
found by hand, after someone wrote down what went wrong. This skill gathers the same signals every time, and checks
that each defect it names is shown by them.

It judges the plugin, never the paper, and writes no findings for the dashboard. It runs nothing again.

## What it reads

- **The run folder** (the one that holds `run.json`): the commands each stage recorded with their exit codes and
  output, the issues the run recorded, each stage's start and finish, checks written more than once
  (`check.2.json`), workspaces built again (`defender.2`), flags a stage dismissed with its reason, and any script
  inside the folder.
- **The session's transcript**, when the user gives it or the host shows where it is (Claude Code keeps one JSON
  lines file per session, and one per delegated agent; a Codex run gives the same from the events `codex exec
  --json` printed, saved to a file):
  tool calls that failed, commands refused because the run was
  busy, the same command run again and again, scripts the agent wrote. Ask for it once; the run folder alone still
  gives most signals.
- **The agent's own log**, when it kept one (`run-log.md` in a benchmark run): the lines where it names a struggle,
  a miss, a workaround or a false positive.

A transcript holds the whole session: the paper's text, the authors' words, file paths. Read it on the user's
machine only; what this skill writes quotes no more of it than each signal needs, with home folders and temporary
paths replaced.

## 1. Collect the signals

From this skill's folder:

```bash
uv run --script scripts/retro.py collect RUN --transcript SESSION.jsonl --log RUN_LOG.md \
    --out RUN/manuscript-retro/signals.json --md RUN/manuscript-retro/signals.md
```

Each signal has an id that stays the same when the run is collected again (its kind and a short hash,
`dismissed-3f2a1c`), a kind, where it was seen and its evidence; the examples below write G5 for short. The kinds are
listed in the script's help. Add your own list of points with `--items POINTS.md` (one a line, or a YAML list): each
becomes an `agent_point` signal, so a point that is no defect, or that you could not classify, has its place.
`stage_time` (each stage, and each coordinator step such as revise or recheck) and `attempts_by_design` (numbered
attempts with recorded work between them, counted once per stage) are context, never a defect by themselves. For a defect about time (rebuilds, repeated
checks), `uv run --script ../manuscript-integrity-check/scripts/runs.py times RUN` gives each stage's span and the
commands run through `exec` totalled by step, and each seat session's time from its `seat-run.json`, and an
improve run's `recheck.json` (`introduced_by_stage`) which
stage's edits brought in the problems its re-check found: quote them as evidence.

## 2. Write the defects

Read `signals.md`, and the files each signal points to where its one line is not enough. Write
`RUN/manuscript-retro/retro.yaml`:

```yaml
summary: One or two sentences on the run and what hurt most.
defects:
  - id: R1
    kind: blocked            # blocked, failed, false-alarm, missed, manual-work, unclear-instruction,
                             # misleading-instruction, slow, other
    cost: blocks the run     # blocks the run, wrong result, time, confusion
    owner: manuscript-integrity-check   # a skill, or any plugin file: skills/.../runs.py, hooks/progress/model.ts
    what: runs.py exec held the run's lock for the whole of a nine-minute online scan; three other commands gave up.
    evidence: [G18, G19, G30, {quote: "Run is busy", file: RUN/manuscript-integrity-check/run-log.md}]
    fix: Hold the lock only while the attempt is numbered and while its result is recorded.
not_defects:
  - {signal: G5, why: "Crossref does not index these conference papers; the dismissal is right and the scan says so."}
  - {signals: [G7, G8, G9], why: "Numbered attempts the skill asks for: a check run again after each round of edits."}
not_classified:
  - {signal: G12, reason: "The agent's note names no step or file to look at."}
```

- **The issue never prints a signal's own text.** A cited signal shows only what raised it (its kind, where, and for a command its scripts), since a flag's reason, a command's output or a log line can hold the paper's sentences. To say more about one, give it a line of your own, `{signal: G7, say: "..."}`, or quote a file with `{quote, file}` (whitespace is folded when it is matched).
- **One defect per cause**, not per signal: three refusals from one lock are one defect citing three signals.
- **The owner is where the fix goes**: the script whose code is wrong, or the skill whose instructions misled the
  agent. A fault in the host (a tool the host refused, a network that hung) is `not_defects`, said so.
- **Ask of every defect which written instruction the agent was following.** Instructions that read as logical
  mislead too: a rule to leave nothing out fills a map with procedure; a rule to state one action per merged item
  drops each member's own ask. When the agent did what a skill's text says and the result was worse, the kind is
  `misleading-instruction`, the owner is that skill, `instruction: {file, quote}` quotes the text (the check finds
  it in the file), and the fix changes the text so that following it gives the right result. Then read the
  instructions the run leaned on most (the steps of each stage it ran) and ask the same of each, defect or not.
- **What the agent did wrong is not the plugin's defect** unless the plugin's text led it there or a check could
  have stopped it; then the owner is that text or that check.
- **A dismissed flag is a false alarm** of the script that raised it, unless the dismissal itself was wrong; read
  the reason before deciding.
- **A script the agent wrote** is manual work our scripts left to it: name what it did, and the plugin script that
  should have done it.
- **A fix covers the class, not the case**: it names the kind of mistake the run shows and catches it in other
  papers too (any repeated declaration section, not the two Funding headings of this paper; any setting of a
  compared method, not this tool's 3D mode). A fix that only makes this run's missed point pass is too narrow; its
  examples come from more than one field.
- Never write a fix the evidence does not support, and never guess a cause: when the signals show what happened but
  not why, say so in `what` and make the fix the question to answer.

## 3. Check

```bash
uv run --script scripts/retro.py check RUN/manuscript-retro/retro.yaml --signals RUN/manuscript-retro/signals.json --root .
```

It refuses a defect with no evidence, an owner that is neither one of the plugin's skills nor a script under
`skills/`, a quote its file does not hold, an unknown kind or cost, and a signal (other than a stage's time) that no
defect cites and `not_defects` does not list. Fix and run again.

## 4. Hand over

In the plugin's own repository, the defects are the maintainers' to-do: report them in a few lines, worst first
(what blocks a run, then what gives a wrong result), each with its owner, and build the fixes there as any change
is built.

Anywhere else, write the issue the user can send:

```bash
uv run --script scripts/retro.py issue RUN/manuscript-retro/retro.yaml --signals RUN/manuscript-retro/signals.json \
    --out RUN/manuscript-retro/issue.md
```

It groups the defects by owner, quotes each one's evidence, and carries no machine paths. It refuses any of your own words (the summary, a `what`, a `fix`, a `say`, a quote) that repeat eight words in a row of the manuscript the run read (`--run`, by default the folder above the signals'; `--paper` for another file): describe the passage instead. Show it to the user before
anything is sent: it quotes their run, and sending it is theirs to decide (the plugin's issues are at its
repository's GitHub page, named in `.claude-plugin/plugin.json`).

## Never

- A defect without a signal or a quote that shows it.
- A cause the evidence does not show, written as found.
- The paper's text, the authors' words or a machine path in `issue.md` beyond what a signal needs.
- An issue sent, or a run repeated, without the user's word.
