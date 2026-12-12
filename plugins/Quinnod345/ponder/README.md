<div align="center">

<img src="docs/assets/hero-banner.png" alt="Ponder - AI that knows when to speak - and when to shut up." width="100%" />

<br />

### *AI that knows when to speak - and when to shut up.*

`MIT LICENSE` · `0 NPM DEPENDENCIES` · `101/101 CONFORMANCE` · `NODE >= 18` · `CLAUDE CODE / CODEX / OPENCLAW`

**Ponder is a coverage-gated, multi-pass deliberation loop for coding agents.** Four voices argue over a disk-backed finding set until it stops moving - then they shut up.

```sh
curl -fsSL https://raw.githubusercontent.com/Quinnod345/ponder/main/install.sh | sh
```

**60-second try-it** (full walkthrough below):

```sh
ponder start "the UI" --lens ui --max-passes 6 --min-passes 2
ponder predict --churn 0.9 --claim "Pass 1 builds the finding set from nothing."
ponder units --scan src/ --strict-scope   # or: --file units.json
# grade → deliberate → delta → judge → decide … then:
ponder report && ponder apply --dry-run
```

⭐ **If Ponder earns a quiet Pass 4 for you, [star the repo](https://github.com/Quinnod345/ponder)** - it is how the next person finds it.

[**Why**](#why-ponder) · [**How It Works**](#four-perspectives-four-delta-operations) · [**Install**](#install) · [**60s Quickstart**](#60-second-quickstart) · [**Full Spec**](SPEC.md)

</div>

<div align="center">
<img src="docs/assets/terminal-demo.svg" alt="Illustration of a Ponder session: the coverage gate blocks an incomplete stop (exit 2), then Pass 4 converges with 0 deltas" width="100%" />
</div>

> **Bug fixes reported while building Ponder and merged upstream:** [`addyosmani/agent-skills#766`](https://github.com/addyosmani/agent-skills/pull/766) · [`EveryInc/compound-engineering-plugin#1919`](https://github.com/EveryInc/compound-engineering-plugin/pull/1919) · [`steipete/CodexBar#4830`](https://github.com/steipete/CodexBar/pull/4830) · [`affaan-m/ECC#3822`](https://github.com/affaan-m/ECC/pull/3822)

---

## Why Ponder

Ask a model to review again and it may feel obliged to produce something. Three risks follow when an agent audits a codebase or plans a complex change, and Ponder is built around them:

### 1. Asked to review a second time, an agent can manufacture noise
A later pass can add speculative nitpicks (`React.memo` everywhere, class renaming) to justify its turn, or leave an earlier false positive standing because nothing asks it to retract one.
- **Why Ponder knows when to shut up (`Epistemic Silence`):** Ponder separates **having a perspective** from **mutating state**. Every pass records `voices` (how many perspectives inspected the evidence and argued in `deliberation.json`) separately from `deltaVoices` (how many emitted a revision in `deltas.jsonl`). When a finding already holds, **silence is the desired output**. Two consecutive passes where at least three voices weigh in, no `must` finding is below 0.5 confidence, and almost nothing moves (`novelty < 0.05`, `churn < 0.10`) earn **`stop (converged)`**.

| What a forced fourth pass can sound like (illustration) | Pass 4 in Ponder (`Epistemic Silence`) |
|---|---|
| *"You asked me to refine the review again, so here are 5 new items: wrap `DashboardScreen` in `React.memo`, adopt BEM class names, extract `$29` into a constants file, add OpenTelemetry spans..."*<br/><br/>**Risk:** real bugs get buried under churn. | **`skeptic`:** *"VOTE: DONE. Re-verified all open findings and file:line anchors on disk. Emitting 0 deltas."*<br/>**`builder` · `dreamer` · `empath`:** *"VOTE: DONE. Emitting 0 deltas."*<br/><br/>**Outcome:** `voices: 4` · `deltaVoices: 0` · `churn: 0.00` · `surprise: 0.00` → **`stop (converged)`**. |

### 2. Agents deliver half a goal and silently forget the rest
A long sweep decays. The first ten screens get real attention, the last thirty get a sentence each, and after a context compaction the agent no longer remembers there were forty.
- **Why Ponder knows when to keep speaking (`The Coverage Gate`):** Ponder puts the inventory on disk (`units.json`) and gates the exit. While `coverage < 1.0`, `ponder judge` returns **`blocked`** and `ponder decide stop` exits `2`, naming every unit that was never graded. There is no `--force` flag. Deleting a unit you never graded does not raise coverage. The one way to shorten the list without grading is to declare a unit nonexistent ([the phantom rule](#the-phantom-rule)): the engine refuses that for a path that exists, and records a claim it cannot check, such as one about a unit with no path, as **unverified** in the report. The gate checks the record, not the reading: a grade is the agent's own statement, and Ponder cannot tell whether it opened the file first.

### 3. Code-only review is blind to the human - and the emotion - on the other side of the screen
Standard static review reads code from the compiler's point of view. It checks whether types match and handlers compile, but it never steps into the shoes and emotional state of the human using the software:
- *How does a team member feel when the survey page promises their answers are only shown in aggregate after 3 responses, but the admin table prints their individual score next to their name at `N = 1`?*
- *How does a first-time user feel when an onboarding wizard demands an "Internal schema version" and "Priority tier" before they have even seen the workspace?*
- **What Ponder does about it:** Ponder's lenses ([`ui`](lenses/ui.md), [`product`](lenses/product.md), [`copy`](lenses/copy.md)) and the **Empath** voice ask the agent to step outside the codebase, take each person's point of view, and re-rank findings by trust and task survival rather than code proximity.

> [!IMPORTANT]
> **Ponder never edits your source code.** It deliberates until the finding set converges, verifies the append-only ledger against disk, and hands back an ordered, evidence-anchored plan (`ponder apply`).

---

## Install

One-line install (clones to `~/code/ponder` or `$PONDER_CHECKOUT` and symlinks into your agent harnesses and `PATH`):

```sh
curl -fsSL https://raw.githubusercontent.com/Quinnod345/ponder/main/install.sh | sh
```

Or install from a registry or package manager. Registry copies are published by hand and can lag `main`. The skill-only routes (`npx skills`, ClawHub, Tessl, LobeHub) copy the instructions but not the `ponder` command, so install the CLI with npm, Homebrew or the script above as well.

```sh
# npm / npx (Node >= 18, zero runtime dependencies)
npm install -g @quinnod345/ponder
npx @quinnod345/ponder version      # or: npx ponder-cli version

# Homebrew (macOS / Linux)
brew install quinnod345/tap/ponder

# Claude Code plugin marketplace (Claude Code 2.1.275+)
/plugin marketplace add Quinnod345/ponder
/plugin install ponder --marketplace Quinnod345/ponder

# Vercel Agent Skills CLI (Claude Code, Codex, Cursor, OpenClaw)
npx skills add Quinnod345/ponder

# ClawHub (OpenClaw official registry)
clawhub install ponder

# Tessl Registry
tessl install quinnod345/ponder

# LobeHub Skills Marketplace (register this machine once first)
npx @lobehub/market-cli register --name "my-agent"
npx @lobehub/market-cli skills install quinnod345-ponder

# Gemini CLI Extension
gemini extensions install https://github.com/Quinnod345/ponder
```

**Known issue:** in headless testing, Claude Opus 5.5 refused to run the Ponder loop (provider safeguard `reasoning_extraction`). The other Claude models tested ran it.

In CI, the GitHub Action checks a Ponder session committed under `.ponder/` against its ledger and writes a SARIF 2.1.0 file and a PR comment file from it. It does not run a model or post anything: upload or post those files in your own workflow steps.

```yaml
- uses: actions/checkout@v4
- uses: Quinnod345/ponder@main
```

Or from a local checkout:

```sh
git clone https://github.com/Quinnod345/ponder.git ~/code/ponder
~/code/ponder/install.sh
```

That symlinks:

| From | To | What it is |
|---|---|---|
| [`skill/ponder`](skill/ponder/SKILL.md) | `~/.claude/skills/ponder` | Claude Code skill (`/ponder`) |
| [`skill/ponder`](skill/ponder/SKILL.md) | `~/.agents/skills/ponder` | OpenClaw / shared agents skill |
| [`skill/ponder`](skill/ponder/SKILL.md) | `~/.codex/skills/ponder` | Codex skill (when `~/.codex` exists) |
| [`bin/ponder`](bin/ponder) | `~/.local/bin/ponder` | CLI engine on `PATH` |

Re-running is safe: it replaces its own symlinks and refuses to clobber a real directory. Verify your environment anytime with `ponder doctor`.

**Requirements:** Node (`>= 18`) and, optionally, `psql`. **There are zero npm dependencies** - not a short list, zero. No `node_modules`, no lockfile, nothing to install. The conformance suite enforces it ([`SPEC 8.5`](SPEC.md)).

---

## 60-Second Quickstart

Drive it by hand once and the shape sticks. Every command ends with a `NEXT:` line naming the phase you now owe and the literal command that satisfies it - that line is the engine driving the agent, and it is what survives a context compaction.

```sh
mkdir -p .ponder/tmp

# 1. open a session
ponder start "the UI" --lens ui --max-passes 6 --min-passes 2

# 2. say what this pass will find, before doing the work
ponder predict --churn 0.9 --claim "Pass 1 builds the finding set from nothing."

# 3. enumerate every unit - coverage is measured against this list
#    (or let the CLI walk git/disk directly: ponder units --scan src/routes)
cat > .ponder/tmp/units.json <<'JSON'
{"version":1,"units":[
  {"id":"screen.settings.billing","label":"Settings → Billing","path":"src/routes/settings/billing.tsx"}
]}
JSON
ponder units --file .ponder/tmp/units.json --scan src/routes --strict-scope

# 4. grade every unit against the lens rubric
cat > .ponder/tmp/findings.json <<'JSON'
{"version":1,"findings":[
  {"unit":"screen.settings.billing","title":"Empty state is a bare 'No invoices' string",
   "detail":"No illustration, no explanation of when invoices appear, no primary action.",
   "dimension":"empty-states","score":2,"severity":"must","confidence":0.8,"effort":"s",
   "evidence":["src/routes/settings/billing.tsx:88-94"],
   "recommendation":"Add an empty state with cause, expectation and a primary action."}
]}
JSON
ponder grade --file .ponder/tmp/findings.json

# 5. let the four voices argue (or skip it, on the record)
ponder deliberate --skip --why "Solo pass to demonstrate the loop."

# 6. apply the revisions those arguments imply
printf '%s\n' '{"op":"change","target":"f-0001","perspective":"empath","why":"Blocks first-run; outranks polish.","set":{"severity":"must","score":1}}' \
  > .ponder/tmp/deltas.jsonl
ponder delta --file .ponder/tmp/deltas.jsonl

# 7. the engine advises; you commit
ponder judge
ponder decide continue --why "One pass is an opinion, not a pondering."

# ...run more passes, then:
ponder report
ponder apply --dry-run
```

> [!TIP]
> **Lost the thread mid-session?** Run `ponder status`. It names the pass, the phase you owe, and the literal next command. State lives in files, so nothing depends on context window memory.
>
> **Want to read a complete session?** These are worked examples: the inputs were written to show the loop, and the engine computed everything else.
> - [`docs/example-session/`](docs/example-session/) - 4 passes over a mail client's screens, with 3 phantom units: 2 checked missing on disk, 1 recorded as unverified.
> - [`docs/example-session-ponder-docs/`](docs/example-session-ponder-docs/) - 4 passes over Ponder's own documentation, demonstrating thrash detection and retraction.

---

## The Loop

Each phase borrows a layer from the [Oneiro Cognitive Architecture (`oneiro-oca`)](https://github.com/Quinnod345/oneiro-oca). Ponder is OCA's loop pointed at a software subject instead of at a machine's own existence.

```
                      ┌──────────────────────────────────────────────┐
                      │                                              │
                      ▼                                              │
   ┌─────────┐   ┌─────────┐   ┌──────────┐   ┌────────────┐        │
   │ predict │──▶│ survey  │──▶│ appraise │──▶│ deliberate │        │
   │   L5    │   │   L1    │   │    L5    │   │     L8     │        │
   └─────────┘   └─────────┘   └──────────┘   └────────────┘        │
   what will      enumerate      grade each     four voices          │
   this pass      the units      unit against   argue over the       │
   find?          (pass 1)       the rubric     finding set          │
                                                      │              │
                      ┌───────────────────────────────┘              │
                      ▼                                              │
   ┌─────────┐   ┌──────────────┐   ┌───────┐   ┌────────┐          │
   │ revise  │──▶│ metacognize  │──▶│ judge │──▶│ decide │──────────┘
   │  L10    │   │      L7      │   │  L7   │   │  L10   │   next pass
   └─────────┘   └──────────────┘   └───────┘   └────────┘
   apply the      measure this       engine      agent commits,
   deltas, each   pass against       advises     with a written
   onto the       history                        reason
   ledger
                                                      │
                                                      ▼
                                              coverage == 1.0
                                              and it stopped
                                              changing? ──▶ stop
```

### Four perspectives, four delta operations

This is the load-bearing idea, and it is not a CRUD list bolted onto a review tool. OCA runs four voices with different loss functions over every decision. Pointed at a set of findings, each one leans toward **one kind of revision**:

| Perspective | Loss function | Asks | Typically emits |
|---|---|---|---|
| **Skeptic** | minimise false positives | *"What here is unsupported, duplicated, or just wrong?"* | `delete` |
| **Builder** | maximise shipped output | *"Is this actionable? What is the concrete next step?"* | `edit` |
| **Dreamer** | maximise novelty | *"What did everyone miss? What if the frame is wrong?"* | `add` |
| **Empath** | maximise social & emotional accuracy | *"Does this serve the human using it? Is it ranked right?"* | `change` |

That mapping is guidance, not a rule: the engine records which perspective emitted each delta and accepts any operation from any of them. A pass that produces only `add` is a pass that never argued with itself. The engine counts both halves of that per pass and prints them side by side: `voices`, the perspectives that argued, and `delta voices`, the ones that emitted anything.

`delete` sets `status: "retracted"`. Nothing is ever removed from `findings.json` or `ledger.jsonl` - a later pass must be able to see, and reverse, what an earlier pass killed.

Three more ops amend the inventory rather than the finding set, and any voice may emit them: `unit-add` for a unit the survey missed, `unit-edit` to correct a live unit's `label`, `path`, `kind` or `meta` in place, and `unit-delete` for a unit that is out of scope or was never real. `unit-add` drops coverage until the new unit is graded, `unit-edit` never moves coverage at all, and what a `unit-delete` costs is the subject of [the phantom rule](#the-phantom-rule).

---

## Convergence Signals & Verdict Rules

Computed at `ponder judge` and written to `passes/NN/metrics.json`.

| Signal | Formula | Reads as |
|---|---|---|
| `coverage` | graded units ÷ counted units | Does every unit have a grade? |
| `novelty` | revising `add` deltas ÷ live findings - null on pass 1 | Still finding new ground? |
| `churn` | revising deltas ÷ live findings - null on pass 1 | How much moved this pass? |
| `thrash` | revising deltas that reverse an earlier delta on the same target ÷ revising deltas - null on pass 1 | Oscillating instead of converging? |
| `surprise` | \|predicted churn − actual churn\| - null on pass 1 | How well the loop models itself. |
| `stall` | consecutive passes with `churn < 0.02` | Perseveration guard. |
| `confidenceFloor` | fraction of open `must` findings with `confidence < 0.5` | Are the important calls still guesses? |
| `voices` | distinct perspectives that spoke in this pass's deliberation | Did the pass argue with itself? |

**Pass 1 shows novelty, churn, thrash and surprise as a blank dash, and that dash is not a zero.** All four measure change against a previous pass, and pass 1 has none - everything is new because nothing was there, and there is no actual churn to score the prediction against. They start reading at pass 2. Coverage, `confidenceFloor`, `stall` and `voices` describe a state rather than a change, so they read from pass 1 onward.

The numerator for novelty and churn counts *revising* deltas only. The seed `add`s that `ponder grade` writes are excluded, so both numbers describe what a pass changed rather than what it created.

**Counted units** are every live unit plus every unit removed without ever being graded. A unit leaves the denominator only by being appraised and then dropped, or by being an accepted phantom. Correcting a unit with a `unit-edit` does not move coverage at all - it is neither an addition nor a removal - though it does count as churn, because something moved.

`surprise` is the one to watch from pass 2. Each pass forecasts its own churn before doing any work; falling surprise means the loop has begun to model itself rather than just grinding.

`voices` counts who *argued*, read out of the pass's deliberation file - a perspective that checked the evidence, found the finding sound and said so has voted. Whether the pass argued with itself is a second question, and `judge` prints its answer on the next row: **`delta voices`**, the perspectives that actually emitted something. Four arguing and one acting is a quiet pass or three voices going through the motions, and only you can tell which.

### Verdict rules, in order - first match wins

| # | Condition | Verdict |
|---:|---|---|
| 1 | `coverage < 1.0` | **`blocked`** - stopping is not permitted. The verdict names every ungraded unit, and names apart the ones deleted without ever being graded, saying why they still count. No override. |
| 2 | `pass < minPasses` | `continue` - a single pass is an opinion, not a pondering. |
| 3 | `thrash > 0.25` | `escalate` - the loop is reversing itself. Rotate perspectives, widen evidence, or split the subject. Skipped when `thrash` is null. |
| 4 | Any open `must` below 0.5 confidence (`confidenceFloor > 0`), or fewer than 3 perspectives (`voices < 3`) | `continue` (or `escalate` if `stall >= 2`; at max passes, `stop` with reason `budget`). Stillness with unresolved uncertainty cannot converge. |
| 5 | `novelty < 0.05` and `churn < 0.10`, two passes running; both with at least 3 voices and no low-confidence `must` | **`stop` (`converged`, engine rule id `6`)** - checked before the fallback perseveration stop so two fully reviewed, confident quiet passes earn `converged`. |
| 6 | `stall >= 2` and `coverage == 1.0` | `stop` (`perseveration`, engine rule id `4`) - nothing is moving and the two-pass convergence check did not match. A pass with no churn cannot contribute to `stall`. |
| 7 | `pass >= maxPasses` | `stop` (`budget`) - reported as a budget stop, never as convergence. |
| 8 | otherwise | `continue` (unless high-severity OCA metacognitive observations tip it into `escalate`) |

The engine **advises**. `ponder decide` commits, and may override - except `blocked`, which a `stop` may never override. That is the whole point: the harness cannot silently quit, and the agent is never railroaded into a loop it can justify leaving.

---

## Guards Against Agent Shortcuts

### Deterministic scope verification (`--scan`, `--diff`, & `--strict-scope`)

Before the coverage gate even opens, there is an earlier shortcut: what if the agent lazily omits files on Pass 1 when writing `units.json` so it has less work to grade?

`ponder units` closes that blind spot directly in the CLI:
- **`ponder units --scan <dir>`**: Instead of trusting the agent to author `units.json` by hand, the CLI itself walks `git ls-files` (or the directory tree when not in git) and seeds every in-scope file into `units.json` and `ledger.jsonl`.
- **`ponder units --diff [<ref>]`**: Automatically enumerates every modified, added, or untracked file from `git diff` (for example `ponder units --diff` for working tree + staged changes against `HEAD`, or `ponder units --diff origin/main` for a PR branch) and seeds `units.json` and `ledger.jsonl` in one command.
- **`ponder units --file units.json --scan <dir> --strict-scope` (or `--diff [<ref>] --strict-scope`)**: When the agent supplies custom semantic units (for example, multiple UI states per route), `--scan <dir> --strict-scope` or `--diff [<ref>] --strict-scope` cross-checks every `unit.path` against the actual files on disk or in the git diff. If any file is missing from `units.json`, `ponder units` refuses the seed (`exit 2`) and names the omitted files.

### The phantom rule

A gate is only as good as its cheapest bypass, and the cheapest bypass here is obvious: enumerate twelve screens, grade eleven, delete the twelfth. So `unit-delete` - the one op that can shorten the ungraded list - is priced by whether the unit was ever looked at.

| The unit | The delta | What it costs coverage |
|---|---|---|
| carries at least one finding (a retracted one counts) | plain `unit-delete` | An honest scope change. It leaves the inventory **and** the denominator. |
| was never graded | plain `unit-delete` | It leaves the inventory and **stays in the denominator**, still counted, still ungraded. Coverage does not move. |
| was never graded | `"phantom": true` | The denominator drops - after the engine has checked the claim. |

`"phantom": true` asserts the unit does not exist: pass 1's survey enumerated something the software does not have. That is a claim about the world, so the engine checks it rather than trusting it - and it checks it against **every path the unit has ever carried**, resolved from the project root: the original from its `unit-seed` or `unit-add` record, every value any `unit-edit` has set since, the one `units.json` holds now, and any set earlier in the same delta batch.

| The unit's paths | Result |
|---|---|
| **any** of them exists | **the whole batch is rejected**, naming the path found and the pass that set it |
| exactly one, never edited, and it does not exist | accepted, recorded for ever as `verified-missing` |
| the path was ever edited and no version exists | accepted, recorded for ever as `unverified` - **never** `verified-missing` |
| the unit never had a path | accepted, recorded for ever as `unverified` - nothing could be checked |

The path history is load-bearing, not paranoia. `unit-edit` can move a `path`, so a claim checked only against the current value would be a two-delta route through the coverage gate: point a real unit at a filename that does not exist, then claim the unit never existed and let the engine certify the absence. And a moved target can never be certified `verified-missing`, because "missing" and "never existed" are only the same claim when the target stayed still. Editing a path therefore never *strengthens* a phantom claim: at best it leaves it where no path at all would have left it, at worst it is refused outright.

All of that assumes the paths were resolved against a project root the engine is sure of - one you gave with `--project`, or one a project marker established. Under a **guessed** root (see [The project root](#the-project-root)) a phantom claim whose paths all fail to resolve is **refused**, naming the root and `--project`. Nothing was really checked: a file missing from the wrong directory is not evidence about a screen, and certifying it as one is how a wrong root turns the coverage gate into a rubber stamp. A unit that never had a path is unaffected - there was nothing for a root to resolve.

Every accepted phantom is named permanently in `report.md` under **Phantom units**, with its verification state - the two unverified cases written differently, because they are different claims - and the delta's `why`. A unit deleted while ungraded is named too, in the **Ungraded** list it never left.

That is the deal. You may narrow the subject; you may not narrow it quietly, and you may not narrow it by looking away. Phantom is for a route that genuinely does not exist - not for one you ran out of patience for.

### Reconciliation - the ledger is the authority

All of that governs what the engine will do. None of it governs a text editor. `units.json` and `findings.json` are ordinary files, and the cheapest bypass of all is to edit them: forge `removalKind: "phantom"` onto a unit nobody graded, delete a unit's entry outright, invent a finding, flip a status from `open` to `resolved`.

`ledger.jsonl` is append-only and records every operation the session ever applied - including `unit-seed`, the pass-1 inventory. So the honest state is not trusted, it is **recomputed**. `ponder verify` replays the ledger from line 1, derives what the two state files must contain, and names every id and field where they disagree:

```
$ ponder verify
error session ui-2026-08-24 does not reconcile with its ledger - 2 divergences.
  unit screen.settings.profile.removalKind - the ledger says (unset), units.json says "phantom".
  finding f-9001 - findings.json has it, no ledger record ever created it.
```

It then checks the ledger against itself. `ledger.jsonl` is the ordered union of the per-pass `deltas.jsonl` files - the engine writes both copies in the same call - so those files are an independent second copy of every record. Comparing them catches the forgeries a replay alone cannot: a plausible line appended to `ledger.jsonl` so it agrees with an edited state file, a reordered ledger (which changes what a replay derives without adding a record), a truncated one, or a pass directory deleted out from under it.

```
$ ponder verify
error session ui-2026-08-24 does not reconcile with its ledger - 1 divergence.
  ledger.jsonl line 18 is a pass-1 record that passes/01/deltas.jsonl does not have
  (the ledger has 18 for this pass, the file has 17).
```

`judge`, `decide`, `report` and `apply` run that check before they act, and a divergence is exit `2`. Those four are the commands that turn state into a claim; the rest of the loop does not pay the cost. `ponder doctor` reconciles every session it can see, which is how a session you inherited tells you about itself.

Every unit field a `unit-edit` can move - `label`, `path`, `kind`, `meta` - is replayed from the ledger, key-by-key `meta` merge included. So correcting a caption on the record costs one delta, and correcting one off the record is not possible: a hand-edited label with no ledger line behind it is a divergence like any other.

### Write ordering, and `verify --repair`

Every command that changes state appends to `ledger.jsonl` **first** and writes `units.json`, `findings.json` and `passes/NN/deltas.jsonl` **after**. The asymmetry is the point:

- **Ledger ahead** - fully recoverable. Every record determines what the state files must contain, so replaying derives what they never caught up to. Deterministic; nothing is guessed.
- **State ahead** - unrecoverable. The extra data exists in exactly one place, and there is nothing to rebuild it from.

So the only crash state reachable is the recoverable one, and a torn write never costs a pass's work. `ponder verify --repair` is the other half: it replays the ledger, rewrites the state files to what those records must have produced, appends the missing tail to any pass file holding a strict prefix, then re-reconciles and reports line by line what it rebuilt.

```
$ ponder verify --repair
Repaired from the ledger
  - units.json - 12 units rebuilt from the ledger (screen.auth.sso, screen.billing were behind it)
  - passes/03/deltas.jsonl - 2 records appended to catch it up to the ledger
```

It refuses, exit `2`, whenever the ledger is not something to rebuild *from*: a unit or finding no ledger record ever created, a duplicated or unidentified entry, a pass file that disagrees with the ledger rather than lagging it, a self-contradicting ledger, or a ledger line that will not parse. Repair never invents state. Without `--repair`, `verify` writes nothing at all.

What this buys: a forged state file is detected rather than believed, and forging the ledger to match is no longer enough on its own. What it does not: it is not a signature. Someone who edits all three copies consistently - the state file, the ledger, and the matching `passes/NN/deltas.jsonl` - defeats it, and that is outside the model, said plainly rather than implied away. `session.json` is not reconciled either, and `--repair` does not rebuild it: the ledger records operations on units and findings, not the phase machine.

---

## Commands

Every command takes `--session <slug>` (defaults to the most recently touched *open* session in the current project) and `--json` (machine-readable output on stdout). Every command prints a `NEXT:` line, errors included.

| Command | What it does |
|---|---|
| `ponder start "<subject>" --lens <lens>` | Open a session. `[--rubric <file>] [--project <path>] [--slug <slug>] [--max-passes N] [--min-passes N]` |
| `ponder predict --churn <0-1> --claim "<line>"` | State what this pass will find, before the work. Scored against reality as `surprise`. |
| `ponder units [--file <units.json>] [--files <paths>] [--scan <dir>] [--diff [<ref>]] [--strict-scope]` | Seed the inventory on Pass 1. `--scan <dir>` walks `git ls-files` (or disk) and `--diff [<ref>]` walks `git diff` to auto-seed or verify scope; `--strict-scope` exits `2` if any file in scope is omitted from `units.json`. Also takes `--stdin`. |
| `ponder grade --file <findings.json>` | Seed the finding set. Pass 1 only - later passes appraise *by* revising. Also takes `--stdin`. |
| `ponder deliberate --file <deliberation.json>` | Record the four perspectives' arguments. Or `--stdin`. Or `--skip --why "<reason>"`, which records a metacognitive observation when the OCA is reachable and says so plainly when it is not. |
| `ponder delta --file <deltas.jsonl>` | Apply revisions. One JSON object per line, every one carrying a `why`. A single bad line rejects the whole batch. Also takes `--stdin`. `--none` records a pass that changes nothing. |
| `ponder judge` | Compute the convergence signals and print the advice. |
| `ponder decide <continue\|stop\|escalate> --why "<reason>"` | Commit. May override the advice - except `blocked`. An override needs a `--why` of 12+ characters and is surfaced permanently in `report.md`. |
| `ponder status` | Where am I, what do I owe, what is still ungraded. |
| `ponder verify [--repair]` | Replay `ledger.jsonl`, check `units.json` and `findings.json` against it, and check the ledger against the per-pass `deltas.jsonl` files. Exit `0` when the session reconciles, `2` with a full diagnosis when it does not. Run it first on a session you inherited. `--repair` rebuilds a ledger-ahead session - the one shape an interrupted command can leave - and refuses anything it cannot derive from the ledger. |
| `ponder report [--out <path>] [--format markdown\|pr-comment\|sarif]` | Write `report.md` (`markdown`), `pr-comment.md` (`pr-comment`, concise GitHub PR review comment with collapsible convergence and retracted false positives), or `report.sarif.json` (`sarif`, SARIF 2.1.0 for GitHub Code Scanning). |
| `ponder apply [--dry-run] [--severity must,should]` | Emit the ordered work plan. Never edits source. Without `--dry-run` it writes `apply-plan.md` and marks the session `applied`. Refused on an aborted session - an abandoned pondering is not a plan. |
| `ponder list` | Sessions in this project's `.ponder/` and in `~/.ponder/`. |
| `ponder abort --why "<reason>"` | Close a session unfinished. The honest exit from a blocked session - `report.md` still names what was never graded. |
| `ponder doctor` | Environment, OCA reachability, and whether each of those sessions reconciles with its ledger. |
| `ponder install [--all\|--claude\|--codex\|--openclaw] [--copy] [--force]` | Install the skill into your agent harnesses. |
| `ponder version` | Print the engine version. |
| `ponder help [<command>]` | Every command with its usage line, or one of them. `--help` works as a flag on any command. |

**Exit codes:** `0` success · `1` user error · `2` state-machine violation - a command out of order, `stop` while the coverage gate is shut, or state that does not reconcile with the ledger.

### Phase enforcement

`session.phase` names what you owe next. Commands arriving out of order exit `2` and name the expected phase. Per pass:

```
predict → survey → appraise → deliberate → revise → judge → decide → (next pass) predict
```

`survey` is satisfied by `ponder units` on pass 1 and skipped automatically afterwards - later passes amend the inventory with `unit-add`, `unit-edit` and `unit-delete` deltas. `appraise` is satisfied by `ponder grade` on pass 1, and by `ponder delta` on later passes - which satisfies `revise` too, because a later pass appraises *by* revising.

---

## Lenses

A lens is the rubric pack that defines how to enumerate and how to grade. They live in [`lenses/`](lenses/) as markdown with YAML front matter, and their dimensions reach you at `start`, at `units` and in `status`.

| Lens | Unit | Dimensions | |
|---|---|---:|---|
| [`ui`](lenses/ui.md) | screen | 12 | information-hierarchy, empty-states, loading-states, error-states… |
| [`architecture`](lenses/architecture.md) | module | 11 | coupling, cohesion, boundary-integrity, dependency-direction… |
| [`product`](lenses/product.md) | journey | 11 | job-served, first-run, time-to-value, path-clarity… |
| [`tests`](lenses/tests.md) | behaviour | 7 | behaviour-coverage, failure-mode-coverage, honesty, speed… |
| [`copy`](lenses/copy.md) | string | 7 | clarity, voice-consistency, next-action, state-honesty… |
| [`docs`](lenses/docs.md) | document | 6 | accuracy, completeness, audience-fit, discoverability… |
| [`code`](lenses/code.md) | file | 6 | correctness, error-handling, boundary-conditions, state-and-concurrency… |
| [`security`](lenses/security.md) | boundary | 6 | trust-boundaries, input-validation, auth-and-authz, path-and-command-safety, secret-hygiene, fail-closed-defaults |

Every pack scores 1-5 and defines each rung - for `ui`, *1 broken · 2 bad · 3 acceptable · 4 good · 5 exemplary*. The body covers what a unit is, how to enumerate exhaustively, what each dimension means with concrete 1 / 3 / 5 examples, what evidence looks like, and what each of the four perspectives should be hunting for.

**Writing your own:** copy [`lenses/_custom-template.md`](lenses/_custom-template.md), keep the front-matter shape, and load it with `--lens custom --rubric <file>`. Files starting with `_` are templates, not installed lenses. `PONDER_LENS_DIR` overrides the directory.

---

## OCA Integration

Optional. Ponder writes each pass into the Oneiro Cognitive Architecture's Postgres, so the loop remembers having thought about a subject before.

| When | Table | What lands |
|---|---|---|
| `start` | `episodic_memory` | `ponder_start` - subject, lens, budget |
| each pass at `judge` | `episodic_memory` | `ponder_pass` - predicted vs actual churn, and the surprise |
| each pass at `judge` | `hypotheses` | the pass's forecast about the *next* pass; the next pass closes it with the actual outcome, a surprise magnitude and a model update |
| `deliberate` → `judge` | `deliberations` | the four arguments and confidences, opened at `deliberate` and resolved with the pass's delta summary at `judge` |
| when triggered | `metacognitive_observations` | `stuck_state`, `perseveration`, `thrash`, `low_confidence`, `deliberation_skipped` |
| `deliberate`, `judge` | `cognitive_events` | the OCA event stream |
| `decide stop` | `episodic_memory` | `ponder_converged` only for convergence; `ponder_stopped` for budget/perseveration/override stops - the final counts |

It also reads backwards. `ponder start` queries prior episodes for a similar subject and prints them as **Prior pondering**, so a session begins where the last one left off rather than from zero. At `judge` it folds open metacognitive observations into the advice as a tie-breaker toward `escalate`.

### Turning it off

```sh
PONDER_OCA=off ponder judge          # one command
export PONDER_OCA=off                # this shell
```

| Value | Behaviour |
|---|---|
| `auto` (default) | One 2-second reachability probe per process. Failure disables the bridge for that process and is **never** fatal. |
| `off` | The bridge never runs. `psql` is never invoked. |
| `on` | An unreachable OCA is a hard error - for CI and for deliberate coupling. |

Under `on`, every command that would write an OCA row exits non-zero rather than dropping it silently: `start`, `deliberate`, `judge`, `decide stop`, and a committed `apply`. Commands that write no row keep working against a dead database - `status`, `report`, `list`, `predict`, `units`, `grade`, `delta`, `abort` and `apply --dry-run`.

`PONDER_OCA_DSN` defaults to `postgres://localhost/oneiro`.

### Every environment variable

Every variable the engine, the OCA bridge and `install.sh` read.

| Variable | What it does |
|---|---|
| `PONDER_OCA` | `auto` (default) · `on` · `off` - see the table above |
| `PONDER_OCA_DSN` | the OCA connection string, default `postgres://localhost/oneiro` |
| `PONDER_LENS_DIR` | override the directory lens packs are loaded from |
| `NO_COLOR` | any non-empty value disables colour; it is off anyway when stdout is not a TTY |
| `COLUMNS` | the width human output is laid out at, clamped to 40-120. Off a terminal, and with `COLUMNS` unset, the width is 88 (SPEC 7) |
| `PONDER_NO_WRAP` | `=1` never wraps human output - for a caller piping it somewhere that re-flows it. `--json` never wraps either way |
| `FORCE_COLOR` | turns colour on even when stdout is not a TTY |
| `PONDER_HOME` | replaces `~/.ponder` as the fallback session store |
| `PONDER_PSQL` | path to the `psql` binary the OCA bridge runs |
| `PONDER_DEBUG` | print stack traces for unexpected errors |
| `PONDER_CHECKOUT` | `install.sh`: where to clone, default `~/code/ponder` |
| `PONDER_REPO` | `install.sh`: repository to clone |
| `PONDER_REF` | `install.sh`: branch, tag or commit to check out |

**With OCA down, nothing in the engine changes.** Every command runs, every file is written, every convergence signal is computed from the local ledger, every verdict rule still fires, and `coverage < 1.0` still blocks `stop`. What you lose is cross-session memory: prior pondering, the forecast chain, and the queryable record. Failures append one line to `.ponder/<slug>/oca.log` and the bridge returns `null` - **it may never throw into the engine.** The bridge shells out to `psql`; it adds no dependency.

See [`oca/README.md`](oca/README.md) for the full schema, SQL recipes for reading a session back out, and what exactly degrades.

---

## State Layout & Project Root

Sessions live in `<project>/.ponder/<slug>/`, falling back to `~/.ponder/<slug>/` when the project path is not writable. Plain JSON and JSONL - readable, diffable, and committable when the ledger is worth keeping.

```
.ponder/<slug>/
  session.json        identity, config, status, pass history
  units.json          the inventory
  findings.json       the live finding set - current truth
  ledger.jsonl        append-only; the inventory seed and every delta ever applied, forever
  passes/NN/
    predict.json      this pass's prediction, written before the work
    deliberation.json the four perspectives' arguments
    deltas.jsonl      the deltas this pass applied
    metrics.json      the eight convergence signals
    verdict.json      engine advice + agent decision + reason
  report.md           written by ponder report
  oca.log             bridge failures, for debugging only
```

`ledger.jsonl` is written before any of the files that view it, every time, so an interrupted command can only leave the ledger ahead - the one shape `ponder verify --repair` can rebuild.

### The project root

`session.project` is the directory every relative path in the session resolves against: every unit `path`, every finding's `evidence` anchor, and every phantom claim checked against one. A wrong root does not raise an error - it makes every path check quietly answer "not found", which is the wrong answer in the direction that lets a session stop early.

`--project <path>` on `ponder start` settles it. Otherwise the engine works it out from the working directory, in this order:

1. **Up the tree for a project marker** - `.git`, `.hg`, `.svn`, `package.json`, `go.mod`, `Cargo.toml`, `pyproject.toml`, `deno.json(c)`, `Gemfile`, `pom.xml`, `build.gradle(.kts)`, `composer.json`, `mix.exs`, or a `*.xcodeproj` / `*.xcworkspace`. The nearest hit wins.
2. **Only if there is no marker anywhere above you, up the tree for an existing `.ponder`** - with no project to anchor to, adopting a session store that is already there is the most useful thing available.
3. **Otherwise the working directory.**

`.ponder` never competes in step 1, and that ordering is the whole point: `.git` defines what the project **is**, while `.ponder` is only where its sessions are kept. Ranking them together lets an unrelated ancestor `.ponder` - one left in `/tmp` by earlier work, say - capture any directory that has no markers of its own, which is exactly where scratch work happens.

A root from `--project` or a marker is **established**. One adopted from a `.ponder`, or fallen back to, is **guessed** - and a guessed root cannot certify an absence, so [the phantom rule](#the-phantom-rule) refuses a claim it would otherwise have recorded.

Nothing about this is silent. `ponder start` prints the root, the store and what decided it, and warns when it was a guess; `session.json` records the decision in `projectFrom` so whoever inherits the session can see it; `ponder status` repeats both; and `ponder doctor` reports an adopted ancestor `.ponder` as a problem.

```
  project   /Users/x/app  (cwd is /Users/x/app/src; matched .git)
  store     /Users/x/app/.ponder/ui-2026-08-24
```

---

## Non-Negotiables

1. `coverage < 1.0` blocks `stop`. No override. This is the reason ponder exists. Deleting a unit you never graded does not raise coverage; only a recorded phantom claim removes one.
2. Nothing is ever deleted from `findings.json` or `ledger.jsonl`.
3. Every delta carries a `why`.
4. The OCA bridge can never break the engine.
5. Zero npm dependencies. Node's standard library and `psql` only.
6. Every command ends with a `NEXT:` line.
7. `ponder apply` never edits source. It produces a plan, and never out of an aborted session.
8. There is one mode. Ponder deliberates and plans; `apply` is the separate explicit step.
9. The ledger is written first. Every state change appends to `ledger.jsonl` before it touches `units.json`, `findings.json` or a pass's `deltas.jsonl`, so the only crash state reachable is a ledger ahead of its own view - which `ponder verify --repair` rebuilds deterministically. State ahead of the ledger is unrecoverable and stays a hard error.
10. The ledger is the authority. Nothing enters a session's state without a ledger line, the ledger is checked against the per-pass delta files that are its second copy, and `judge`, `decide`, `report` and `apply` refuse - exit `2` - to draw a conclusion from state that disagrees with it.
11. A unit id never changes. `unit-edit` corrects a unit's label, path, kind and meta; an attempt to set `id` is rejected. The id is the join key between units and findings, and moving it would orphan every finding hanging off that unit.
12. A phantom claim is checked against every path the unit has ever carried, not just the current one, so editing a path is never a route past the coverage gate.
13. A project is defined by project markers, never by where sessions happen to be kept. `.git` and its peers decide the root; an existing `.ponder` is adopted only when no marker exists anywhere above you. Every command that resolves a root says which one it resolved and why.
14. A guessed root cannot certify an absence. Where no marker or `--project` established the root, a phantom claim whose paths all fail to resolve is refused rather than recorded.

---

## Documentation Index

| Document | What it covers |
|---|---|
| [`CITATION.cff`](CITATION.cff) | Citation metadata for Ponder. |
| [`SPEC.md`](SPEC.md) | The normative contract. Where an implementation and that document disagree, `SPEC.md` wins. |
| [`studies/README.md`](studies/README.md) | Benchmarks of Ponder against plain review: method, results and how to rerun them. |
| [`docs/example-session/`](docs/example-session/) | A worked four-pass example: blocked on pass 1, three phantom units (two checked against disk, one recorded as unverified), ending converged. Read `report.md` first. |
| [`docs/example-session-ponder-docs/`](docs/example-session-ponder-docs/) | A second worked example, over ponder's own docs. Full coverage throughout, so it shows thrash and a retraction instead of the gate. |
| [`skill/ponder/SKILL.md`](skill/ponder/SKILL.md) | What an agent reads. Loop protocol, fan-out, resumption, a worked example. |
| [`skill/ponder/references/protocol.md`](skill/ponder/references/protocol.md) | The working reference: every command, every flag, every JSON shape, the verdict rules, reconciliation, exit codes. |
| [`skill/ponder/references/perspectives.md`](skill/ponder/references/perspectives.md) | The four voices, with the OCA system prompts they are adapted from. |
| [`oca/README.md`](oca/README.md) | The bridge: schema, safety, and reading a session back out of Postgres. |
| [`test/README.md`](test/README.md) | The conformance suite - written against `SPEC.md`, not against the engine. |
| [`LICENSE`](LICENSE) | MIT License. |

---

## Tests

```sh
./test/conformance.sh              # all 101 conformance tests
./test/conformance.sh -f coverage  # only tests whose name contains "coverage"
./test/conformance.sh -v -k        # echo every invocation; keep the work directories
node --test test/*.test.mjs        # unit tests for evidence-loop verdict rules & OCA bridge
```

Written against [`SPEC.md`](SPEC.md) rather than against the engine, which is the only way a suite catches a bug instead of documenting one. It is hermetic: `PONDER_OCA=off` for the whole run, `HOME` pointed at a scratch directory, every session in a throwaway project under `$TMPDIR`.
