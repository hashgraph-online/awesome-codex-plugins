---
name: manuscript-other-models
description: >-
  Run the simulated referees, readers, critics and skeptics of the other manuscript skills on more than one
  AI model, through command-line agents the authors already use and pay for (Codex CLI, Claude Code, Gemini
  CLI, Antigravity's agy) instead of API keys: from Claude Code a seat can run on Codex, from Codex on Claude Code. Each seat is
  a fresh session in a throwaway copy of its workspace, recorded with the model that read it. Use only when
  the authors ask for more than one model ("also run the referees on Codex", "a second opinion from GPT",
  "an ensemble review") or saved that choice for the project, to see which models are available here, or to
  check that a CLI is signed in. The panels themselves belong to manuscript-peer-review, manuscript-story,
  manuscript-deslop and manuscript-reference-check.
---

# Seats on other models

Seats on one model share its blind spots: three referees on the same model tend to miss the same things.
The same seats on a second model family catch some of what the first misses. That is all it buys. It does
not make the seats independent, and agreement between models is not confirmation: the defence pass and the
quote still decide every finding.

This skill runs only when the authors ask for it. Another skill uses it only when the authors ask, in the
conversation, for more than one model, or when `other_models` is saved for the project. Every seat on
another model sends the reading copy of the manuscript to that model's provider, under the authors' own
account. Naming the CLI is agreement to that provider; when the authors ask for "another model" without
naming one, show what Step 1 finds and ask which.

Before work, follow the shared [project setup and run-output contract](../manuscript-integrity-check/references/project-workflow.md): resolve saved manuscript-project choices, ask only missing first-use questions, and retain the evidence and failures in the linked run. A seat on another model belongs to the skill whose panel it sits on, so its evidence goes in that skill's subfolder; `detect` and `check` send no manuscript and need no run.

## Step 1: see what is available

Relative to this skill's directory:

```bash
uv run --script scripts/models.py detect
uv run --script scripts/models.py check codex
```

`detect` lists the CLIs installed here (Claude Code, Codex CLI, Gemini CLI, Antigravity's `agy`), which one this session runs in
(the host), which are another model family, and the models each offers; for Codex it also says how the CLI
is signed in (a ChatGPT work workspace, a personal ChatGPT plan or a stored API key). `check` makes one tiny
call in an empty folder, without the manuscript, and says whether the CLI is signed in and accepts the
model, in the CLI's own words. Without `--model`, Codex uses the default the authors configured, which is the
model to use unless they choose another. Run `check` once before the first seat on each model.

- **Not signed in**: the authors sign in themselves (`codex login`, `claude` then `/login`, `gemini`, `agy login`). Never
  type a credential or set an API key for them. A CLI that works in their terminal only through an API key
  reports "not signed in" here too: `check` and `run` leave provider keys out, so that the seats use the
  CLI's own sign-in and nobody's API account is billed unasked.
- **A model refused**: Codex answers "not supported when using Codex with a ChatGPT account" both for a CLI
  too old for the model and for a sign-in that is not offered it, so never fall back to an older model it
  lists. First update Codex CLI (`codex update`, or the package manager it came from; its list of models is
  rewritten by the new version) and run `check` again: an outdated CLI can be refused a model that the updated
  one accepts on the same workspace. If it is still refused, look at the
  sign-in `check` reports: Codex offers a personal ChatGPT plan fewer and older models than a work (business
  or enterprise) workspace, so where the authors have one they sign in to it themselves (`codex logout`, then
  `codex login`, choosing the work workspace). A weaker model is the authors' choice, made knowingly.
- **From inside Codex**, its sandbox has no network for commands: run `check` and `run` with escalated
  permissions (Codex asks the authors to approve), or the other CLI cannot reach its model. `detect` says
  so. A Claude Code session with its sandbox switched on needs the same.
- **What a host's sandbox must allow** for a seat to start inside it: network to the child CLI's provider,
  starting the CLI as a process, and writes to the system's temporary folder, where `run` puts the seat's copy
  and, for Codex, a state directory of its own (`CODEX_HOME` beside the copy, holding only a copy of the
  sign-in, `auth.json`; never in the workspace, never logged, deleted after; a sign-in Codex refreshed there is
  written back to the authors' Codex home). Codex's own workspace sandbox keeps `~/.codex` read-only, which is why a
  seat started from Codex failed with "Read-only file system (os error 30)" before; `check` and `run` now name such
  a cause and show the CLI's last error lines. `--shared-state` uses the authors' Codex home instead.

A second model of the host's own family (Claude Sonnet from a Claude Opus session) is another model, not
another family; say so when the authors choose it.

## Step 2: record the choice

A choice made in the conversation applies to this run. When the authors want it for every run of this
paper, save it in the project:

```bash
uv run --script ../manuscript-integrity-check/scripts/project.py configure ROOT --other-model codex/gpt-6.1-sol
```

Each `--other-model` is a CLI, or a CLI and model as `CLI/MODEL`; repeat it for several. `--one-model`
forgets them. Saved models are the authors' standing agreement to send the reading copy to those providers.

## Step 3: decide which seats run where

- **Panels: every seat also on each chosen model.** The referees of manuscript-peer-review, the quick-pass
  seats and the readers of manuscript-story run as their skill says, on the host, and once more on each
  chosen model, with the model in the seat name: `skeptic@codex`, `skimmer@claude`,
  `custom:clinician@gemini`. Three referees and one other model make six referee reports. The authors can
  name fewer ("only the skeptic on Codex"); say what each extra seat costs, since every one reads the whole
  paper.
- **Checkers that look for what the writer missed run on the other model instead.** The critic of the
  deslop and prose-edit reflection loops and the reference-check skeptic run on the chosen model rather
  than the host: the writer's own family is the one most likely to miss its own habits. With several
  models chosen, the critic takes them in turn, one per round.
- **The coordinator's work stays on the host**: the defender, merging, adjudication, the report and every
  edit to the manuscript.

## Step 4: run each seat

Prepare each seat's workspace and brief exactly as its skill says for a seat on the host, in a new folder:
the same reading copy, figures and files, never a folder another seat has worked in. For referee seats,
manuscript-peer-review's `scripts/workspaces.py seats` with `--suffix @codex` (the model's name) does it:
`seats/skeptic@codex/` and `briefs/skeptic@codex.md`. The script refuses a
workspace a seat already ran in (it holds `seat-run.json`, written as `running` when the seat starts: it says
whether that seat runs still or was stopped before its end), but it cannot tell a host seat's files from the
authors'. The brief is the skill's template, filled the same way, saved outside the workspace
(`briefs/skeptic@codex.md`). It names the seat without its model ("You are the skeptic"): the seat need
not know other models read the paper, and the coordinator adds `@codex` when merging (Step 6). It names
the workspace by its absolute path, as the template says ("Work only from the files in
/abs/path/to/WS"); the script replaces that path with the copy's and sends the brief otherwise as it is:

```bash
uv run --script scripts/models.py run codex --workspace WS --brief BRIEF --model gpt-6.1-sol --timeout 3600 \
    --expect criteria.md --expect findings.json
```

A session that writes no output and no file for `--idle` seconds (1800 by default; 0 turns it off) is stopped as
hung and started once more in a fresh copy (keep the limit above the longest single model call); what the first had
written is kept in the workspace's `seat-partial/`, and a second stall ends with status `stalled` (exit 5), the first
one's time and error kept under `restarted_after_stall`. A session that was waiting on the account's usage limit is no
hung one: Claude Code's events and the CLIs' error output say so, it ends `limited` and is not started again. `--timeout` still bounds the whole session.
`--expect` names the files the seat must write; a session that answers but returns none of them has failed,
and the record says why (a referee whose own sandbox could not start answers in words and writes nothing).
`--check COMMAND` (repeatable) checks what the seat wrote, run from the current folder with `{workspace}` standing
for the seat's copy; for a referee, `--check 'uv run --script ../manuscript-peer-review/scripts/check_findings.py
{workspace}/findings.json {workspace}/manuscript.md'`. When a check fails, the seat is asked once more in the same
copy, with its brief and the check's output, to fix its own files, so the merge never fills a field for it; both
rounds are kept under `check` in `seat-run.json`, and one still failing is said in the output. A
Codex session cannot build its own sandbox inside Codex's, so when `run` itself runs inside a Codex session it starts
a Codex seat without a sandbox of its own; the coordinating session's sandbox still confines what the seat writes,
and `seat-run.json` says so (`write_isolation`). When the seat's own sandbox fails for another reason, `run` names
the cause.

`run` copies the workspace to a new temporary folder outside every project, starts a new session of the
CLI there (never a resumed or forked one) with the brief as its whole prompt, and lets it write only in that
copy: Claude Code has its file tools and no shell, Codex its `workspace-write` sandbox without network,
Gemini its `auto_edit` mode, Antigravity its `accept-edits` mode with deny rules (below). Provider key variables (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`,
`GOOGLE_API_KEY` and the like) are left out of the environment the CLI starts with, so it uses its own
sign-in. When the session ends, the files it created are copied back into the workspace
(`criteria.md`, `findings.json`, a reader's report), and so is a worksheet it was given to fill and must write
(`--expect`); any other file it was given and changed is reported and left as it was, the seat's version kept in
`seat-changed/`. A worksheet it must write and left as it was counts as not written. Its last message is saved as `seat-answer.md`, which is the seat's answer when its brief asks for
an answer rather than a file. `seat-run.json` records the CLI and its version, the model, the exact
command, the exit status, the duration, the files returned, where the prompt as sent, the CLI's output
and its errors were saved, the shell commands a Codex seat ran and those that failed (`commands`), how far the seat was kept to its copy (`read_isolation`), and the sign-in
route: the names of the key variables left out and of any setting that sends the CLI's requests another
way (a gateway, a cloud account), never their values. Its printed output ends with one line, `Seat finished: STATUS (WORKSPACE)`, to wait on when it runs
in the background. STATUS is `answered` (exit 0), `failed` (1), `timeout` (3) or `limited` (4): the CLI
stopped on the account's usage or rate limit (an HTTP 429, `usage_limit_reached`, "You've hit your limit",
`RESOURCE_EXHAUSTED`); `seat-run.json`'s `limit` keeps the CLI's line and the reset time it gave, and the output
says to wait for that time and run the seat again in a fresh workspace.

Working in a copy keeps the project's own instructions (CLAUDE.md, AGENTS.md, GEMINI.md), its git history
and the agent's memory of the project away from the seat. The authors' own setup in their home folder stays
out too where the CLI allows it: a Claude Code seat reads no user settings (`--setting-sources project,local`:
not their CLAUDE.md, hooks or plugins; their sign-in is not a setting), and a Codex seat no user config
(`--ignore-user-config`: not its plugins, skills or MCP servers; the configured model and effort are passed on
the command line). Gemini CLI still loads the user's GEMINI.md, and Antigravity the user's
own settings and plugins; it also keeps each session, the seat's reading included, in its own history. `seat-run.json` records which
(`standing_instructions`). This is why every panel seat runs through `run`, on the host's own CLI as well, and
not as a host subagent, which starts with all of it. A sign-in that lives in the user's settings (an
`apiKeyHelper`, a gateway) is not read either: `check` then says the CLI is not signed in. The copy limits what
a seat can change, not always what it can read:

- **Writes** stay in the copy for Claude Code, Codex and Gemini, and only new files come back.
- **Antigravity** by itself reads and writes anywhere, so `run` gives its session deny rules: the shell, and every
  folder that stood beside the copy when the session started, your project and home folder among them
  (`read_isolation: deny-rules`). What is made later beside or above the copy, such as another seat's copy, is not covered. Its web search
  cannot be switched off: the prompt forbids it, and any search is counted in `seat-run.json` (`web_searches`) and
  said in the output. Read such a seat's findings as resting on more than the files, and in a blind review run the seat again.
  Antigravity also serves Anthropic's models (`--model claude-...`): such a seat is no other family for Claude Code.
- **Reads** are limited by the CLI only for Claude Code, which refuses a file outside the copy
  (`read_isolation: enforced`). Codex and Gemini limit writes, not reads: the brief's "work only from the
  files in <the copy>" is the only thing that keeps them there (`read_isolation: instruction-only`). A seat
  that reads further could see the project, the run and other seats' files, if it looked for them.
- The host's own subagent seats have no copy and no CLI limit at all; for them too the brief's absolute
  path is the boundary. In a test run, Claude Code subagent referees ran the panel's own checker from the
  plugin folder, which the brief now forbids.

Start the seats on other models together with the host's own seats (in Claude Code as background
commands; in Codex with a long command timeout), and receive every result before merging. Exit 0 means
the seat answered; 1 that it ran and failed, with the reason in `seat-run.json` (a rate limit, a refused
model, no answer); 2 a bad argument, a missing CLI or a used workspace; 3 a timeout. Retry a failed seat
once, in a fresh workspace. A seat that still fails is missing on that model: record it with `runs.py
issue` and name it under "What this review did not have". Never read it on the host instead and label it as
the other model. A seat on another model is never resumed, so asking it again for something its brief asked
(a missing report) means running it again in a fresh workspace, or recording that it gave none.

## Step 5: record it in the run

Register each seat's output as its skill says, with its model, and its `seat-run.json` beside it:

```bash
uv run --script ../manuscript-integrity-check/scripts/runs.py add RUN --skill manuscript-peer-review \
  --file WS/findings.json --role referee --seat skeptic@codex --isolation fresh-agent \
  --model codex/gpt-6.1-sol --name referees/skeptic@codex/findings.json
uv run --script ../manuscript-integrity-check/scripts/runs.py add RUN --skill manuscript-peer-review \
  --file WS/seat-run.json --role other --name referees/skeptic@codex/seat-run.json
```

A session started by `run` is a fresh agent whose only context is its brief: `--isolation fresh-agent`.
Give the host's seats `--model` too (the host's model id), so the run and the dashboard show which model
read every seat.

## Step 6: merge and report

- **Merge as the skill says** (`workspaces.py merge` does all of this from the workspace names). Set `seat` to `SEAT@CLI` on every finding, strength and report from a seat on
  another model, and add the CLI's letter to its ids' prefix (C Claude Code, X Codex, G Gemini, A Antigravity: the
  skeptic's `SK-3` on the host, `SKX-3` on Codex), so the copies of a seat cannot collide and the dashboard
  still links them (two or three capitals, a hyphen and a number); update the ids each recommendation rests
  on to match. Group findings by root cause; a group names every seat that raised it, with its model.
- **The defender sees no seat or model names**, as it sees no counts.
- **Count nothing as corroboration.** A concern three models raised is not confirmed by that; one only one
  model raised is not weaker for it. The verdict comes from the quote and the defence.
- **Say which models read the paper**, in words, in the report's opening or "What this review did not
  have": "Three referees on Claude Opus 5.5 and the same three on GPT-6.1-Sol through Codex CLI." Seat
  names stay in parentheses. For a seat whose reads only its brief kept in its copy (Codex, Gemini), say so
  in "What this review did not have": "the referees on Codex were told to read only their copy of the
  paper; Codex limits what they write, not what they read." Note a concern only another model raised when
  it changed what the authors should fix first.
- Never call the models independent reviewers, and never present one model as the more reliable one.

## What it does not do

It uses no API keys of its own and no hosted gateway, and passes none on: provider key variables are left
out of every CLI's environment, so each CLI uses its own sign-in, and the record names what was left out.
A setting that sends a CLI's requests another way (a base URL, a cloud account) is kept, because the
authors may rely on it, and named in the record. It never edits the manuscript or the project, and it
cannot stop a Codex or Gemini seat from reading outside its copy; it tells the seat not to, and the record
says so. Other CLIs (Cursor Agent, OpenCode, GitHub
Copilot) are not wired yet: each needs an adapter in `scripts/models.py` (its command line, how its answer
is read, the variable its sessions set) and a test with a fake CLI. The relays in
[amElnagdy/delegate-skills](https://github.com/amElnagdy/delegate-skills) show the flags for many of them.

## Files

- `scripts/models.py`: `detect`, `check` and `run` (Python standard library and Typer).
