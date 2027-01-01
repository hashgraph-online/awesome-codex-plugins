# Commands, conditions and gaps

The detail behind the main path of [SKILL.md](../SKILL.md): what this module
reads and writes, the CLI, what must hold at export, Maps, the Map tool,
other ways in, confirmations, the base of work in progress, what the CLI
refuses, what an export does, and `workflow status`. Read the part you need.

## Inputs and outputs

Inputs can be any of these:

- the user's request and decisions;
- accepted Specs and requirements already in the project;
- for an existing codebase, optionally a Genesis `business-map.json`;
- an OpenSpec change that already exists;
- a handoff written somewhere else.

Outputs are in `openspec/changes/<change>/`, all committed:

| File | What it holds |
| --- | --- |
| `specs/<capability>/spec.md` | Requirements with provenance, and their scenarios ([spec-format.md](spec-format.md)) |
| `genesis.json` | What `spec new` recorded: project mode, the code (commit, changed files, content digest), the Map or why there is none, a baseline not run, the release that started the change (`edd_version`) and, on work in progress, its base (`adoption`). Only the CLI writes it. The code includes `.dockerignore`: when eval packages will build from the project root, its `.genesis` line belongs there before `spec new`, which warns when it is missing. |
| `confirmations.jsonl` | One line per requirement the user confirmed with `spec confirm`: their words, who, where, and the digest of the text they were shown. Only the CLI appends to it. |
| `business-map.json` | A byte copy of the Map, when one was given |
| `impact.md` | In an existing project: the entries the request changes or may affect |
| `handoffs/<hex>.json` | One export: the accepted requirements with their sources, states, statements and scenarios split into `given`, `when` and `then`; the excluded requirements; the checked impact; the context; the Spec files with their digests |
| `exports.jsonl` | One line per export or import; its last line is the current export |

Later commands read the current export by digest only. They never parse the
Markdown again. An edit to a Spec file after the export is drift (a
`handoff_missing` gap that names the changed files) until the change is
exported again.

## Running the CLI

Start the CLI through this skill's own launcher:
`node <absolute path of this skill>/scripts/run.mjs`. Every skill carries the
same launcher, and it runs every command. Below, `edd` stands for that
command. To keep it in a shell, define a function,
`edd() { node "<absolute path>/scripts/run.mjs" "$@"; }`: a variable that
holds the whole command is one word in zsh and does not run.
`edd --version` shows the version. The launcher finds the CLI in one of two
ways:

- through `scripts/runtime.json`, which `init` writes on every run;
- in a plugin install, from the package that holds the skill.

It never looks the CLI up on PATH or in the project. It refuses to run a CLI
that sits inside the project it would judge (`runtime_inside_project`, layer
machine, owner user). The fix is an install outside the project. In a plugin
install, the first run may install the pinned npm dependencies
and then Genesis Map
([Genesis Map, the tool](#genesis-map-the-tool)). That needs network access,
and outside a sandbox it may need the user's approval. Packaged Codex
installs use `~/.cache/genesis-edd/installs/` for dependencies and Map state
to preserve the plugin fingerprint. Keep both outside the application.

For a new project, `init` and `spec new` report `direct_setup` when a local
run needs Git setup. A valid `spec validate` result carries it in `must_show`.
Include it with the Direct plan. Only `initialize_git` offers an
`after_approval` command. `git_unavailable` means the tool or work tree
needs attention. These commands never initialize Git themselves.

Every command prints JSON and takes `--repo <app>`. A refusal prints
`{ error, code, gaps[, must_show] }` and exits 1. Each gap has these fields:
`code`, `owner` (`agent` or `user`), `layer`, `message`, and the `path` or
`digest` involved. A gap the user owns is cleared by the user's decision,
recorded where the Spec records decisions. Editing files does not clear it.

A `LOCAL.md` beside the skill's SKILL.md, when present, holds the project's
own additions to this skill. Read it too. `init` never writes or changes it.

`edd init --repo <app> --mode new|existing [--agent codex|claude|both|none]
[--no-map]` sets up a project: the OpenSpec config, the Spec schema and the
skills. `--agent none` installs no skills. Unless `--no-map` is given it also
installs Genesis Map for the same agents, once; its result says what was done
under `map_tool`.

## What must exist and hold at export

- The project is initialized, and the change has its `genesis.json`. These
  come from `spec new`, `spec new --adopt` or an import. `spec new` records
  the code as it is at that moment, `.dockerignore` included, so when the
  eval packages will build from the project root, the `.genesis` line goes
  into `.dockerignore` before `spec new`: see "New project" in the
  write-eval skill
  ([write-eval/references/readiness.md](../../write-eval/references/readiness.md#new-project)).
- Every spec file has Genesis frontmatter: sources, a provenance entry for
  each requirement, and `open_questions`.
- Every requirement has a stable `REQ-` ID in its heading and at least one
  scenario. Each scenario has a GIVEN or WHEN step and a THEN step, and every
  step is written `- **KEYWORD** text`.
- Each THEN or AND line states one observable result.
- Every `explicit` or `confirmed` requirement, and every scenario line under
  it, is covered by the words quoted or the confirmation recorded. In a
  change whose `genesis.json` records `edd_version` (started by 0.8.0 or
  later), every confirmed requirement the export holds has a line in
  `confirmations.jsonl` for its text as it reads now.
- A requirement with no accepted source is `proposed`. A business question
  still open is in `open_questions`, attached to the requirements it holds
  back.
- In an existing project, `impact.md` names what the request touches. When
  it is missing, the CLI warns.
- A recorded Map's copy is in the change folder with the recorded digest and
  is committed with the Spec.
- No open question is left that names no requirement, and at least one
  requirement is accepted.

## Existing projects and Maps

`edd spec new <change> --repo <app> --mode existing --map <business-map.json>`
does three things:

- it copies the Map byte for byte into the change folder;
- it records the copy in `genesis.json`;
- it warns about what limits the Map.

Genesis Map is a separate tool, installed beside Genesis EDD
([below](#genesis-map-the-tool)). A Map is still optional: use one when the
project has it or the user wants it, and do not make mapping a step of every
change. A Map whose analysis is partial, stale or unavailable is a limit to
record, not a blocker. Never fabricate one.

- The CLI works out the Map's facts from the copy itself at `spec new`,
  `spec remap`, `spec validate` and `spec export`, and an export records what
  the Map gives. Those facts are its snapshot, analysis status, mode,
  freshness, coverage and coverage scope. Values in `genesis.json` that
  differ only cause a warning.
- `freshness` is `verified`, `stale` or `unverified` against the commit
  checked out at that moment. A stale Map may describe code that is gone, so
  tell the user when a question rests on one.
- A Map from a Genesis change review is accepted and recorded with
  `coverage_scope: partial`. `analysis_status: complete` means the flows
  Genesis planned are finished, not that the whole project is mapped. Later
  stages carry that limit: `loop status` gives `map_scope`, and a Genesis
  review from such a Map, the acceptance and `accepted.json` say that it
  covers only the flows the change review analyzed.
- Steps of flows a partial Map has not described are named from source code,
  and that code goes into Git with the copy. The user must hear this before
  the change is committed.
- `edd spec remap <change> --map <file>` replaces the Map until the change is
  first exported. After that it refuses (`spec_exported`).

In `impact.md`, list the entries the request changes or may affect. Give
each one the flow ID when a Map is recorded, and a `path:line` you actually
read as evidence. It describes expected impact, not current behavior. Flow
IDs and evidence that do not check out are warnings, and the export records
them. In a new project, describe observable behavior without inventing code
paths, entry points or a runnable baseline.

## Genesis Map, the tool

Installing Genesis EDD also installs Genesis Map, once: at a plugin's first
use, right after its npm dependencies, and at `init`. Two commands run, with
the commit this release pins:

```sh
uv tool install --python 3.12 "git+https://github.com/GenesisAgentInfra/genesis@<commit>#subdirectory=packages/genesis_ci"
"$(uv tool dir --bin)/genesis" agent install --agent <claude|codex|both>
```

- They need uv, Git and network access, and the Map skill starts its CLI
  with `python3`, so some Python 3 has to be on `PATH`. They write to uv's
  tool, Python and cache folders and to `~/.claude/skills/genesis` or
  `~/.agents/skills/genesis`. The EDD CLI starts them itself, so a sandbox
  that blocks the network or those folders asks nothing: the install fails,
  and the user is told once, with the two commands. `edd map install`, run
  where the user allows both, tries again.
- A Genesis Map that is there stays as it is. A `genesis` command uv
  already has is neither reinstalled nor upgraded, whatever its version,
  which the outcome gives; a program of that name that is not Genesis Map
  is left alone. The skill is installed only where the Map CLI reports
  none; one that differs from what that CLI installs, or that was edited,
  is left as it is and reported. One thing can be removed: the Map CLI,
  when it installs its skill, removes an unedited skill folder of the
  skill's earlier name, `genesis-review`, beside it, and the outcome lists
  it under `removed`.
- Nothing depends on it. A failed or skipped install fails no command, and
  no gap is ever raised for a missing Map.
- `GENESIS_EDD_SKIP_MAP=1` in the environment, or `init --no-map`, skips it.
  The skip is then the attempt on record: taking the variable away does not
  install Genesis Map later, `edd map install` does.

The attempt is recorded in `.genesis-map.json` beside the dependency tree
before anything is started, and is not made again by itself: one
that was killed half way stays on record as `interrupted`. It gets 75
seconds in all, so the command it runs in front of is not kept waiting; a
slower install is stopped and reported as failed. After an attempt that
installed something, failed, was skipped or left a differing skill as it
is, the next result that is a JSON object carries it once under
`must_show.map_tool` (`init` carries its own): tell the user its `message`.
The rest of it is there when they ask. Where the package's folder cannot be
written, the attempt is not made (`no_record`), and a notice that cannot be
marked as told comes again with the next result.

| Field | Meaning |
| --- | --- |
| `state` | `installed` (EDD installed the CLI, a skill, or both), `present` (already there, nothing done, and no notice unless a differing skill was left as it is), `skipped`, `failed` |
| `reason`, `detail` | `uv_missing`; `install_failed` and `skill_install_failed` with the end of what the installer printed; `interrupted` (started, and not ended); `skipped_by_env`; `skipped_by_flag`; `no_record` |
| `cli`, `skill` | The Map CLI's path, its `version` when it was there already, each skill folder with its state (`installed`, `present`, `different`, `failed`), and whether EDD installed each |
| `pinned`, `commands` | The repository and commit, and the two commands to run by hand |
| `wrote`, `removed`, `uninstall` | What this attempt wrote, what the Map CLI removed, and the commands that remove what EDD installed |

`edd map install [--agent claude|codex|both|none]` is the user's own retry:
it always runs, prints the same outcome and exits 1 when it failed. It gives
uv up to five minutes, so give the command that long.
`edd map status` is read-only: uv, the Map CLI and its version
(`recognized: false` for a `genesis` command that is not Genesis Map's),
each skill folder as the Map CLI reports it, what EDD did, and the pinned
commit. Neither takes a change name. To update Genesis Map or remove it, follow its
own instructions; EDD does neither.

## Other ways in

- `edd spec new <change> --adopt [--map <file>]` adds the Genesis record to
  an OpenSpec change that already exists and rewrites none of its files. A
  spec file without Genesis frontmatter is read as your proposal: source kind
  `agent`, state `proposed`. No export holds those requirements until their
  sources and states are written.
- `edd spec import <change> --handoff <file>` takes a `genesis.spec-handoff`
  of version 2 written elsewhere, such as from an issue or a PRD. The CLI
  checks it with the same rules for IDs, sources, states, scenarios and steps
  and makes it the current export, with source `import`. Its own `context` is
  ignored: the import records the one the CLI reads from the project. In a
  change that records `edd_version`, a warning names each confirmed
  requirement of the file that `confirmations.jsonl` has no line for: the
  import takes the file's word for it, so show the user those requirements.

## Confirmations

`edd spec confirm <change> --rules REQ-a,REQ-b --by <name> --ref <where>
--quote "<the user's words>" [--delegated]` records the user's answer. For
each requirement named, in a spec file with Genesis frontmatter and in state
`proposed` or `confirmed`, it:

- appends to `confirmations.jsonl` a line `{ id, requirement, text_digest,
  quote, by, ref, delegated, at }`, where `text_digest` is the digest of the
  requirement as the CLI shows it (its name, statement, and each scenario's
  name and GIVEN, WHEN and THEN lines) and `id` the digest of the other
  fields;
- writes `state: confirmed` and `confirmation: { by, ref, quote }` into the
  frontmatter, with `delegated: true` under `--delegated`;
- raises the file's `revision` when the current export holds the file.

An `explicit` requirement is left as it is and listed under
`already_explicit`. Nothing is written unless every requirement named can be
confirmed. It refuses with `SPEC_CONFIRM_BLOCKED`:

| Gap | Owner | Meaning |
| --- | --- | --- |
| `confirmation_incomplete` | agent | `--by`, `--ref` or `--quote` is missing: ask the user and record what they said |
| `quote_not_a_confirmation` | agent | The quote answers nothing: every clause of it is "I don't know", "not sure", "no idea", "随便", "不知道", "不确定" and the like, or a filler, with sentence particles left out ("不知道啊", "idk lol"); or it is only punctuation, or a question back in one clause. Ask again |
| `quote_delegates` | agent | A clause of the quote leaves the choice to the agent ("you decide", "up to you", "你决定吧", "I don't know, you decide" and the like): record it with `--delegated`, or ask what the rule should be |
| `rules_missing`, `requirement_unknown` | agent | No `--rules`, or a requirement the change's specs do not have |
| `spec_without_frontmatter` | agent | The requirement is in a file without Genesis frontmatter, which has nowhere to record its state |
| `state_invalid`, `source_invalid`, `spec_invalid` | agent | The requirement's state is not proposed or confirmed, its source is unknown, or the frontmatter does not parse |

`--delegated` means the user let you choose. The export's `must_show` then
gives the requirement `shown_as: "agent's choice, authorised by the user"`,
never plainly confirmed, and the handoff's `confirmation` carries
`delegated: true`.

`spec validate` and `spec export` compare each confirmed requirement with
`confirmations.jsonl`:

| Gap | Meaning |
| --- | --- |
| `confirmation_unrecorded` | The requirement is confirmed and no line records the user's words for it |
| `confirmation_stale` | Its name, statement or scenarios changed after the user confirmed it |
| `confirmation_mismatch` | The frontmatter's `by`, `ref` or `quote`, which the export shows, is not what the line for its text records |
| `confirmation_delegated_hidden` | The user delegated it, and the frontmatter does not say so |

In a change that records `edd_version` they are errors (owner agent) and
block the export, as they do when `edd_version` was taken out of a
`genesis.json` whose export or committed version records it; for a requirement no export holds, and in a change started
before 0.8.0, they are warnings. A line of the file that does not read, or
whose `id` does not match its content, confirms nothing and gives a warning.

## Work already in progress

`spec new` (and `spec new --adopt`) looks for work already done: HEAD off the
default branch's tip with commits of its own, commits not on the default
branch, or uncommitted changes to the application. The default branch is
`origin/HEAD` when it is set, else a local `main`, else `master`.

- With work found, it records in `genesis.json` the base the change counts
  from, `adoption`: by default the merge-base of HEAD and the default branch,
  or HEAD itself when only the working tree differs (`base_by: "default"`).
- `--base <commit> --base-by <name> --base-ref <where>` records the commit
  the user chose (`base_by: "flag"`). It must be HEAD or an ancestor of it.
  It combines with `--adopt`.
- On a clean default branch's tip, outside Git, on a repository with no
  commit, or with HEAD behind the default branch and nothing of its own,
  nothing is recorded, as before 0.8.0. With a clean working tree and no
  default branch to tell, nothing is recorded either, and a warning says so:
  if commits already belong to the change, ask the user and use `spec base`.
- Leftovers such as `.DS_Store`, `Thumbs.db` or an editor's swap file do not
  count as uncommitted changes.

The result's `base`, and the export's `must_show.base`, is one line: the
base's short commit, how it was chosen, and how many commits, and whether
the uncommitted changes, count as this change. `context.code` keeps its
meaning: the code as it was at `spec new`.

`edd spec base <change> --commit <commit> --by <name> --ref <where>`
corrects the base with the user's word. The earlier base stays under
`adoption.earlier`. The current export keeps the base it was exported with
until the next `spec export`, and the result warns of that.

Both refuse with `SPEC_BASE_BLOCKED`:

| Gap | Owner | Meaning |
| --- | --- | --- |
| `base_unknown` | user | Uncommitted changes and no default branch to tell, or HEAD shares no commit with the default branch: ask the user for the base and pass `--base` |
| `base_consent_missing` | user | `--base` without `--base-by` and `--base-ref`, or `spec base` without `--by` and `--ref` |
| `base_invalid` | agent | The commit does not exist, or is not HEAD or an ancestor of it |
| `base_missing`, `base_unavailable` | agent | `--base-by` or `--base-ref` without `--base`, `spec base` without `--commit`, or no Git commit to count from |
| `loop_live` | user | `spec base` while an eval loop or a direct loop of the change is live |

## What the CLI checks and refuses

`edd spec validate <change>` checks the draft and exits 1 when it is invalid.
`edd spec export <change>` repeats the same checks before it writes.
`edd spec instructions <change>` gives OpenSpec's template and the project's
rules. `edd spec status <change>` gives the change and its current export.
All of these gaps are in layer `spec`, except `validator_unavailable`, which
is in layer `machine`.

| Gap | Owner | Meaning |
| --- | --- | --- |
| `step_malformed` | agent | A line reads as a GIVEN, WHEN, THEN or AND step but is not written `- **KEYWORD** text`, or it belongs to no scenario. It would be left out of the export unnoticed. |
| `marker_malformed` | agent | A PATH or EVIDENCE marker has another form, value or place than [spec-format.md](spec-format.md#eval-markers) allows, or an import's `path` or `evidence` does. A missing marker is a warning. |
| `scenario_incomplete`, `scenario_missing` | agent | A scenario has no GIVEN or WHEN step, or no THEN step; or a requirement has no scenario |
| `explicit_exceeds_quote` | agent | One quote backs more `explicit` requirements than it has sentence-level statements (counted by sentence, a heuristic) |
| `spec_invalid` | agent | Frontmatter, sources, states, confirmations, duplicate IDs, an open question naming an unknown requirement, or a REMOVED or RENAMED delta |
| `spec_format_invalid` | agent | An OpenSpec strict finding that changes what is read as requirements, scenarios or steps, or text between a file's frontmatter and its first `## ` section other than one `# ` title. Other OpenSpec findings are warnings. |
| `map_unavailable`, `map_changed`, `map_invalid` | agent | The Map copy is missing, has another digest than the recorded one, or is unreadable |
| `context_unavailable`, `context_invalid` | agent | `genesis.json` is missing or broken. Only `spec new` and `spec new --adopt` record it. An unfinished `spec new` is named as such (`change_unfinished` at `spec new`). |
| `requirements_missing` | agent | The spec files hold no requirement |
| `business_question` | user | An open question that names no requirement holds back the whole export |
| `requirements_all_excluded` | user | Every requirement is proposed or held back by an open question |
| `handoff_missing` | agent | No current export, or the Spec files differ from it (`changed`, `added`, `removed`). Later stages refuse until the change is exported. |
| `handoff_invalid` | agent | A handoff no longer matches its content address. A handoff is never rewritten. |
| `validator_unavailable` | agent | OpenSpec could not run |

`spec new` refuses an existing folder (`SPEC_CHANGE_EXISTS`). `--adopt`
refuses with `SPEC_ADOPT_BLOCKED`, `spec import` with `SPEC_IMPORT_BLOCKED`,
and `spec remap` with `SPEC_REMAP_BLOCKED`. Each refusal lists its gaps. A
check that passes is a snapshot, not a permit: `spec export` validates again
and refuses inputs that changed meanwhile. None of these commands intercepts
direct edits to code.

## Exporting

`edd spec export <change>` writes the handoff and appends to `exports.jsonl`.
When the draft is already the current export, it writes nothing
(`unchanged: true`).

- Proposed requirements, and requirements an open question names, are left
  out of the handoff. They are listed under `excluded` with the reason and
  never become checks.
- The result carries `review`, which lists each requirement beside the words
  it rests on, its outcomes and its scenarios. It also carries `impact`,
  `warnings` and the Map record.
- `must_show` is what the user must see. It lists each requirement with its
  state, kind, quote or confirmation, statement and outcomes. Each
  requirement is shown with its scenarios: the name and the GIVEN, WHEN and
  THEN lines, so a boundary set in a GIVEN or WHEN line is shown too. It also
  lists the excluded requirements, the warnings, the Map's limits when they
  apply, and `loop_ended` when this export ends a loop. Show it when you
  export, in the message that says what you do next. The wording is yours.
  It needs no answer and is not a request for approval: it lets the user
  catch a rule attributed to them by mistake before work is built on it.
- `ends_loop` says whether this export ends a loop. `spec export` and
  `spec import` decide it from the loop's status: a loop that is live or
  closing on another export is ended by the export; one that already ended
  or that the user accepted is not. `loop` gives the loop's start, its
  export, its phase, whether it was accepted and, once ended, why. A live
  direct loop on another export ends too (`export_changed`): the result
  gives it under `direct_loop_ended`, and `must_show.loop_ended` lists it
  with `kind: "direct"`.
- `must_show.base` states the base on work in progress, and a delegated
  requirement carries `shown_as`. A requirement's `confirmation` carries
  the user's `quote`, and `delegated` when they delegated it.

What a new export does to the stages after it:

- A loop that runs on the previous export ends (`spec_exported`) without
  acceptance. That locks the change (`change_locked`, owner user): head runs
  and trials of the application code are refused until the user agrees to a
  new loop or abandons the change. Another re-export does not release the
  lock. Whether to go on is the user's decision, so they hear this before you
  export. The export records nobody's decision: when it follows the user's
  refusal of a passing run, `loop decline` records that refusal, before the
  export or after it. A direct loop on the previous export ends too, without
  a lock; a new one starts with the user's consent.
- Packages written for the previous export become stale. `eval rebind`
  re-binds those whose scenario reads the same.
- The checks confirmation covers one export, so the new export needs a new
  one.

An export records the provenance you supplied. It is not proof of consent,
and it does not mean an eval has run.

## Where a change stands

`edd workflow status <change> --repo <app>` is read-only, optional and always
exits 0. Its `spec` layer gives these facts:

- the change folder, the OpenSpec change and the Genesis record;
- the current export and whether it still holds the draft (drift);
- the requirements and the excluded ones;
- the Map's facts;
- the draft's validation, when the draft is not the current export.

Its `direct` layer gives the change's direct loop: its state, export,
consent, runners, budget, the count of each class of line and the
acceptance.

Its `machine` layer gives, under `map`, what files show of Genesis Map
without starting it: the Map CLI's path or `false`, each agent's skill
folder or `false`, and the state of EDD's own attempt. It is a fact and
never a gap.

Its `actions` list every command allowed now. Each action says who takes it,
the gaps that block it (`blocked_by`) and its effect: `ends_loop` when it
would end a running loop. At most one `suggestion` comes with them. The
order is yours. On an export with no eval package, no checks confirmation
and no loop, the suggestion is the user's choice of path: `{ decision:
"path", by: "user", why, options }`, with the command each path starts with.
While a direct loop is live, its commands are listed, the eval path's are
not needed, `eval confirm` and the eval `loop start` are blocked
(`direct_loop_live`), and Docker and Harbor are not reported missing.
