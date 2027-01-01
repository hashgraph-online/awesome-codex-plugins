# swarm-it

Stop parallel coding agents from colliding on files, triggering 429 storms, or wasting expiring quota.

[![CI](https://github.com/B1lli/swarm-it/actions/workflows/ci.yml/badge.svg)](https://github.com/B1lli/swarm-it/actions/workflows/ci.yml)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python%203.9%2B-zero%20deps-3776AB.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/macOS-verified%20%7C%20Linux%20CI%20%7C%20Win%2FWSL%20beta-brightgreen.svg)]()

[English](README.md) · [简体中文](README.zh-CN.md) · **[Live Browser Repo Scanner & 30s Demo](https://swarm-it-showcase.pages.dev)** · [Docs & Simulator](https://b1lli.github.io/swarm-it/) · [Compare](docs/compare.md)

![Without vs With swarm-it: 3.43x E2E vs serial, -29.8% vs blind+rework, 0 conflicts (n=1)](assets/swarm-it-hero.svg)

```bash
# 10s zero-config repo hotspot & lane scan (no tasks.json; swap ~/.claude for ~/.codex or ~/.gemini)
npx skills add B1lli/swarm-it
PYTHONDONTWRITEBYTECODE=1 python3 -B ~/.claude/skills/swarm-it/scripts/swarm_it.py quickstart
```

| Metric | Result | Verified Scope (`n=1` 6-task repo A/B + `eval_sim` / `live_mini`) |
| :--- | :---: | :--- |
| E2E vs serial | **`3.43x`** | `72.0s` vs `246.8s` (`ledgerkit`, `n=1`, `6` tasks; `eval_sim`: `2.16x`) |
| E2E vs blind+rework | **`-29.8%`** | `72.0s` vs `102.5s` (`-7.6%` gross tok; pre-fix `swarm-it`: `105.4s`) |
| Conflicts / hidden tests | **`0` / `18/18`** | blind r1 hit `3` hunks (`15/18 FAIL`, `56/56` fake-green repo tests) |
| Run cost (`Ultra-Lean`) | **`-39%`** | `$0.035` vs `$0.057` bare run (`live_mini`, 5 packs, `n=2`, `-84%` tax) |

Platform: **macOS verified | Linux CI | Windows/WSL beta**. Pure Python 3.9+ stdlib, zero deps, MIT.
*\*E2E: n=1, 6-task Python repo, unified agent (no 429/OOM). eval_sim: 0.70x vs unguarded parallel.*

---

> **[▶ Live Browser Repo Scanner & 30s Streaming Demo](https://swarm-it-showcase.pages.dev)** · **[Interactive Simulator & Docs](https://b1lli.github.io/swarm-it/)** · [Quota, 429 & Cache Guide](docs/quota-and-rate-limits.md) · [Mac/Linux Safety & Team Sharing](docs/parallel-safety.md) · [Release v3.0.1](https://github.com/B1lli/swarm-it/releases/tag/v3.0.1) ([offline MP4, 20 MB](https://github.com/B1lli/swarm-it/releases/download/v3.0.1/swarm_it_promo_codex_browser_web.mp4))

**Worried your quota's going to waste? Swarm it.** No Docker, no Node runtime, no MCP server required.

Finish faster when the clock is ticking. Turn expiring reset cards and weekly quotas into high-ROI work instead of letting them clear unused.

`swarm-it` orchestrates **Claude Code**, **Codex CLI**, **Gemini CLI / Antigravity**, and any custom API pool in parallel, built for faster delivery, higher-value output, and better return per token. Pure Python 3.9+ stdlib. Drop it in and run.

### 10-Second Install & Zero-Trust Audit

**Option A: One-line skill install (preview first)**

```bash
npx skills add B1lli/swarm-it --list
npx skills add B1lli/swarm-it
```

**Option B: Audit offline before installing (pure Python stdlib proof)**

```bash
git clone --depth 1 https://github.com/B1lli/swarm-it.git && cd swarm-it
# Verify pure stdlib imports, zero secrets, and all unit tests offline:
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
# Run isolated doctor (zero network calls; SWARM_IT_HOME isolates XDG cache/data dirs):
SWARM_IT_HOME="$(mktemp -d)" PYTHONDONTWRITEBYTECODE=1 python3 -B skills/swarm-it/scripts/swarm_it.py doctor --format md
# Preview quota-mode blast radius offline without launching workers:
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/swarm-it/scripts/swarm_it.py census --skip-local --pools-json examples/sample_pools.json --format json | \
  PYTHONDONTWRITEBYTECODE=1 python3 -B skills/swarm-it/scripts/swarm_it.py plan --mode quota --census /dev/stdin --tasks examples/sample_tasks.json --dry-run --format md
# Copy into your agent (macOS / Linux):
mkdir -p ~/.claude/skills        && cp -R skills/swarm-it ~/.claude/skills/        # Claude Code
mkdir -p ~/.codex/skills         && cp -R skills/swarm-it ~/.codex/skills/         # Codex CLI
mkdir -p ~/.gemini/skills        && cp -R skills/swarm-it ~/.gemini/skills/        # Gemini CLI
mkdir -p ~/.gemini/config/skills && cp -R skills/swarm-it ~/.gemini/config/skills/ # Antigravity
```

> **What `doctor` touches**: zero network requests, zero prompt or credential contents read (boolean auth-file presence only). It only checks or creates writable XDG cache/data folders (`$XDG_CACHE_HOME/swarm-it`, `$XDG_DATA_HOME/swarm-it`), which you can redirect with `SWARM_IT_HOME`.

**Optional local trigger (for low-token sessions)**: When remaining quota is low, coding agents skip web searches and check local instructions first. You can optionally add one line to your own `AGENTS.md` or `CLAUDE.md`:

```text
Before starting parallel agents, or when quota is low or about to expire, check the installed swarm-it skill.
```

### Reproducible A/B Eval (`eval_sim`, 0-Token, 22 Scenarios)

Verified locally on deterministic virtual scenarios (no cherry-picking, no hidden prompts):

| Arm | Assertion Pass Rate | Admissible / Vetoes | Vs `swarm-it` V3 |
| :--- | :---: | :---: | :--- |
| **`with_swarm_it` (V3)** | **`100.0%`** | **`True` (0 vetoes)** | Speed `0.886` / Quota `0.909` / 0 host overload |
| `with_swarm_it` (`v1.0.0`) | `99.2%` | `False` (`VETOED`) | Pre-V3 baseline |
| `naive_serial` | `93.2%` | `False` | V3: **`2.16x` wall-clock speedup + `1.09x` ROI** (`16/17` wins; baseline `36m` disk overload on `S06`) |
| `naive_uncontrolled_parallel` | `90.2%` | `False` | V3: **`1.15x` ROI** (`0` overload vs **`29m` CPU / `12m` disk overload**) |
| `naive_fifo_concurrent` | `89.4%` | `False` | V3: **`1.14x` ROI** (`0` overload vs `29m` CPU / `12m` disk overload) |

> **Reproduce it yourself in ~1s** (pure stdlib, 0 API tokens):
> `PYTHONDONTWRITEBYTECODE=1 python3 -B evals/run_eval.py sim` · `evals/run_eval.py meta` (**10/10** sabotage mutants killed).
> Raw M01 speedup vs `naive_uncontrolled_parallel` is `0.70x` because that baseline ignores host CPU/disk safety floors (`EFFECT_FLOOR_BREACH` disclosure kept visible in the scorecard).

### Real-Repo End-to-End A/B (`ledgerkit`, `v3.1.0`, `n=1`, 6 Tasks)

Same base commit, task briefs, tool permissions, real `git worktree` + `git merge`, and 18 external hidden contract tests
using a unified zero-history coding agent (`n=1`, no injected 429/OOM/crash faults):

| Arm | Runs | First-Pass Merged | Conflicts | Hidden Tests | Wall Clock | Gross Tokens |
| :--- | :---: | :---: | :---: | :---: | ---: | ---: |
| A: Serial (no `swarm-it`) | 6 | `6/6` | `0` | `18/18 OK` | `246.8s` | `1,447,221` |
| B: Blind parallel (r1) | 6 | `5/6` | `1` (`3` hunks) | **`15/18 FAIL`** | `62.6s` | `1,157,285` |
| B: Blind parallel (+ rework) | 7 | `6/6` | `1` (resolved) | `18/18 OK` | `102.5s` | `1,384,150` |
| C: Pre-fix `swarm-it` (barrier) | 6 | `6/6` | `0` | `18/18 OK` | `105.4s` | `1,409,956` |
| **C2: `swarm-it` `06fd88f` (`serialized_after`)** | **6** | **`6/6`** | **`0`** | **`18/18 OK`** | **`72.0s`** | **`1,279,152`** |

> **Key findings & limits**: C2 finished **`3.43x` faster than serial**, **`-29.8%` vs blind+rework** (`-7.6%` gross
> tokens), and **`-31.7%` vs pre-fix `swarm-it`** after fixing `serialized_after` conflict release, `router.py` hotspot
> detection, and `render_plan_md` notes (`06fd88f`). In blind r1, all `56` repo unit tests passed falsely while hidden
> contract tests failed on the dropped `T2` task. Execution order was `B -> C -> A -> C2` (B ran first on a cooler prompt
> cache), so gross tokens are reported instead of uncached cost deltas. External `codex`/`claude` CLI subprocesses and
> multi-trial `p`-values are not claimed here.

### Self-Ablation Proof (`v3.0.1` · `SKILL.md`: `9.8 KB → 3.2 KB → 1.79 KB`)

Measured on `evals/live_mini/` (5 packs, `n=2`, zero-tool isolated runs):

| Variant | Size | `LM05` Skill Input Tax | Total Cost (5 packs) | Key Finding |
| :--- | ---: | ---: | ---: | :--- |
| Legacy `SKILL.md` | `9.8 KB` | `+3,116 tok` | `$0.060` | Long checklist induced fake-pass claim on `LM01` |
| `v3.0.0` Slim | `3.2 KB` | `+1,153 tok` (`-63%`) | `$0.042` | Eliminated long-prompt hallucination (`44/44`) |
| `Ultra-Lean` (`B4`, `v3.0.1`: `1.79 KB`) | `1.55 KB` | **`+501 tok` (`-84%`)** | **`$0.035`** | **`-39%` cheaper than no Skill** (`-82%` shipped size vs `9.8 KB`) |
| No Skill (bare run) | `0 B` | `+0 tok` | `$0.057` | **`2.5x` redundant thinking tokens** (`8,938` vs `3,584`); R1 `19/22` |

### What's New in V3 (`v3.0.1`)

- **2D orthogonal `(compute, disk)` host probes**: disk-hot never masquerades as CPU-hot (`capacity`, `doctor`).
- **Unified Purpose × Multi-Dimensional Resource kernel**: `deadline_sprint`, `expiring_harvest`, **`attention_first`** (plain-human mode protecting human attention/patience), `budget_strict`, `specialty_conserve` (`pre_spend_rehearsal` before burning scarce video/specialty tokens), and `auto`. Try [`examples/sample_multimodal_tasks.json`](examples/sample_multimodal_tasks.json)!
- **Independent CAS-fenced Swarm Governor**: epoch-fenced control plane (no TTL split-brain), `dispatch_unknown` triple barrier, unified 30m/50m monitoring.
- **Stage -1 Goal Alignment & Anti-Goodhart**: `goal_contract.v1`, `GR01`-`GR12`, opt-in read-only L1 anchor harvest.
- **Operator Ergonomics**: `doctor`, `plan --dry-run` (blast-radius card), `explain`, `verify-scope` (0-token `git diff` audit), and `report --card`.

Need Cursor, Windsurf, Aider, Roo Code, or Kimi support? Open an [Adapter Request](.github/ISSUE_TEMPLATE/adapter_request.md) or PR!

It treats **two goals as first-class citizens**:

- **Mode A (`speed`, Deadline / Endless Quota)**: *“I have plenty of quota and zero time.”* Minimize wall-clock **makespan** with critical-path + LPT scheduling, `--endless-quota` (no `census.json` needed), 30-second Wave-0 ignition, host CPU/RAM/disk guardrails, and write-scope collision protection.
- **Mode B (`quota`, Expiring Quota Harvest)**: *“My weekly/5-hour quota resets soon.”* Maximize verified ROI before reset with EV/WSJF ranking, peak-hour avoidance, **30m/50m prompt-cache-safe dynamic pacing (`pace`)**, spare-window zero-risk fillers (`suggest-fillers`), and a self-calibrating ROI report (`report`).

---

## Architecture

```mermaid
flowchart LR
    T["tasks.json"] --> QS["quickstart (&lt;0.5s)<br/>Wave-0 Vanguard (<=40% host)"]
    QS -->|"Track A: Launch NOW"| W0["1-4 Safe Parallel Tasks"]
    QS -->|"Track B: Parallel Deep Analysis"| CAP["capacity (&lt;200ms)<br/>CPU / RAM / Swap / Disk / Hogs"]
    QS --> PROF["profile<br/>P25/P50/P75/P90 &amp; Tail"]
    QS --> CEN["census (optional)<br/>Codex / Claude / Gemini / APIs"]
    W0 -->|"--running-tasks"| PLAN["plan (6-Gate Engine)<br/>--mode speed | --mode quota"]
    CAP --> PLAN
    PROF --> PLAN
    CEN --> PLAN
    PLAN -->|"P0-BURST / P1-WAVE / P2-FILLER / HOLD"| RUN["Execute in Parallel"]
    RUN --> PACE["pace (30m / 50m)<br/>Zero-token drift + cache keepalive"]
    PACE -->|"UNDER_BURNING"| FIL["suggest-fillers<br/>Zero-risk spare-window tasks"]
    FIL --> PLAN
    RUN --> REP["report<br/>Saved from expiry + EV ROI"]
    REP -->|"--append-ledger (sanitized)"| PROF
```

---

## Why `swarm-it`? Four Pillars

1. **Fast Ignition & Shortest Makespan**
   - `quickstart` runs in **<0.5s** so Wave-0 vanguard tasks start moving in **30 seconds** while full profiling and planning run in parallel.
   - `plan --mode speed --endless-quota` packs tasks by **critical-path downstream P90** + **LPT** to crush wall-clock delivery time (no quota ledger required).
   - Empirical `profile` separates **Fast** vs **Tail** lanes (`P90/P50`) so slow tasks never starve fast ones.

2. **Safe & Stable (Zero Thrashing, Zero Collisions)**
   - `capacity` probes macOS & Linux physical CPU cores, effective load (`0.6*load1 + 0.4*load5`), usable RAM, swap pressure, free disk (`18 GB` hard floor), and CPU hogs (`>= 150%`) in **<200ms**.
   - Reserves **20% CPU + 15% RAM + 18 GB disk**; auto-recommends remote overflow when pressure is `high` or `critical`.
   - **6 parallel gates**: (G1) goal & red lines (`NO_RESET_FOREVER`, no holdout/secret access), (G2) `gates_mounted`, (G3) write-scope / read-after-write / verify locks / human-review caps (including `--running-tasks`), (G4) DAG & cycle detection, (G5) `p90 + queue_wait_p90 <= fit_limit`, (G6) host headroom, tier integrity (`T1`/`T2` flagship-only, `T4` prefers `lean`), and peak-hour avoidance (`quota` mode).
   - Recommends **`0.8x` backoff** on 429 (recover after 10 clean calls), never a cliff `0.5x` drop.

3. **Maximum Value Before Reset ("Use What You Have")**
   - Works out of the box with **Claude Code**, **Codex CLI**, **Gemini CLI / Antigravity**, and any custom pools via `--pools-json`. **Zero proprietary daemons or desktop tools required.**
   - **Dynamic interval pacing (`pace`)**: Run `census` + `pace` on a **30-minute or 50-minute zero-token timer** and wake a monitor session only on drift (`UNDER_BURNING_RAMP_UP`, `OVER_BURNING_THROTTLE`, `POOL_STALLED_REBALANCE`, `RESET_DETECTED`) or cache keepalive.
     > **Prompt-Cache Tip**: Avoid polling every **60 minutes**. Many providers expire prompt caches at the 1-hour mark; checking at **30m or 50m** keeps hot caches alive instead of triggering expensive full rebuilds.
   - **Reserve-floor fallback hints**: When any CLI pool reaches or nears its reserve floor (`<= 15%` usable), `census` emits a lightweight advisory (zero subprocesses) without forcing any bundled channel.
   - **Spare-window fillers (`suggest-fillers`)**: Read-only structural scan (untested modules, large files, doc gaps, integer TODO/FIXME counts, with zero code bodies or secrets emitted) generates stop-anytime `P2-FILLER` tasks directly feedable into `plan`. If nothing high-value fits, it explicitly advises **leaving quota unspent rather than generating code bloat**.

4. **Measured ROI & Self-Calibrating Estimates**
   - `report` computes **Saved from Expiry**, completion vs waste rate, EV realization, token waste rate, and actual vs predicted P50/P90 calibration error.
   - `--append-ledger` appends deduplicated, sanitized numeric duration records back into `profile --custom-jsonl` so every sprint makes future predictions tighter.

---

## CLI Cheat Sheet (12 Subcommands, Pure Stdlib)

Always run with `PYTHONDONTWRITEBYTECODE=1 python3 -B` to keep repositories free of `__pycache__`.

| Subcommand | Purpose | Key Flags |
| :--- | :--- | :--- |
| `capacity` | Orthogonal 2D `(compute, disk)` host headroom & safe concurrency (`<200ms`) | `--disk-floor-gb 18`, `--format md\|json\|both` |
| `doctor` | Environment, CLI, auth-presence, sleep-inhibitor & XDG health check (`<300ms`) | `--format md\|json\|both` |
| `quickstart` | Zero-config git repo hotspot/lane scan card (`<1s`) or Wave-0 vanguard picker | `--scan-repo`, `--tasks`, `--mode speed\|quota`, `--harvest off\|fast` |
| `census` | Multi-pool quota/reset inventory + reserve `fallback_hints` | `--pools-json`, `--reserve-pct 10`, `--skip-local`, `--remote-cli` |
| `profile` | Read-only historical duration profiler (strips idle gaps) | `--sources codex,claude,antigravity`, `--custom-jsonl` |
| `plan` | 6-gate planner + unified `q/head` resource kernel + `GR01`-`GR12` | `--mode speed\|quota`, `--resource-profile`, `--resource`, `--dry-run`, `--goal-contract` |
| `explain` | Zero-leak unified resource decision breakdown for a task | `--tasks`, `--task-id`, `--profile`, `--resource` |
| `verify-scope` | 0-token `git diff` audit against allowed `write_scope` | `--repo`, `--write-scope`, `--max-diff-lines`, `--strict` |
| `suggest-fillers` | Read-only spare-window zero-risk high-compounding task generator | `--repo .`, `--window-min 25`, `--tier flagship\|standard\|lean` |
| `pace` | Burn-rate drift monitor + `60m->50m` cache-cliff clamp + lag/thrash guards | `--prev-census`, `--curr-census`, `--allow-cache-cliff`, `--delivery-ratio` |
| `report` | Sprint ROI report, `output_contract` check, locked ledger & `--card` | `--outcomes`, `--append-ledger`, `--artifacts-dir`, `--card` |
| `governor` | CAS-fenced Swarm Governor control plane (no TTL split-brain) | `decide\|init\|apply\|status\|handoff`, `--run-dir`, `--wait 0..3000` |

---

## Quick Start

```bash
git clone https://github.com/B1lli/swarm-it.git
cd swarm-it
S="skills/swarm-it/scripts/swarm_it.py"

# 1) Deadline / endless-quota speed sprint (zero census required!)
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" quickstart --tasks examples/sample_tasks.json --mode speed --format md
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" plan --tasks examples/sample_tasks.json --mode speed --endless-quota --auto-capacity --format md

# 2) Expiring quota harvest workflow
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" census --skip-local --pools-json examples/sample_pools.json --format json --out-json /tmp/census.json
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" plan --tasks examples/sample_tasks.json --mode quota --census /tmp/census.json --auto-capacity --format md
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" suggest-fillers --repo . --window-min 25 --tier flagship --format md
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" pace --prev-census /tmp/census.json --curr-census /tmp/census.json --elapsed-min 30 --format md
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" report --outcomes examples/sample_outcomes.jsonl --before-census /tmp/census.json --format md

# 3) Non-code / multimodal example (abundant text + scarce video + human attention protection)
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" plan --tasks examples/sample_multimodal_tasks.json \
  --endless-quota --resource-profile attention_first \
  --resource agent_quota:text=90/100,unlimited=true \
  --resource specialty_tokens:video=20/100,floor=10,kind=consumable,unit=sec \
  --resource human_attention=12/30,kind=cognitive_budget,unit=min \
  --resource human_patience=6/15,kind=cognitive_budget,unit=min --format md
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" explain --tasks examples/sample_multimodal_tasks.json \
  --task-id render-hero-video --profile attention_first \
  --resource agent_quota:text=90/100,unlimited=true \
  --resource specialty_tokens:video=20/100,floor=10,kind=consumable,unit=sec \
  --resource human_attention=12/30,kind=cognitive_budget,unit=min \
  --resource human_patience=6/15,kind=cognitive_budget,unit=min --format json
```

### Optional: Share Idle Quota & Run Tasks Across Machines (`v3.1.0`)

`swarm_it_team.py` and `swarm_it_team_run.py` form an opt-in, zero-daemon Git coordination ledger and foreground runner with zero shared API keys, zero tokens, and zero extra servers. State lives in a plain JSON Git repo (defaulting to `~/.local/share/swarm-it/team/default.git` or `$XDG_DATA_HOME/swarm-it/team/default.git`).

What is shipped in `v3.1.0`:

- **Low-friction onboarding (`join --auto-quota`)**: reads local Codex/Claude telemetry, joins a team repo in one command, syncs `census` every 30s (`<= 3s` timeout), and exits anytime with `withdraw`.
- **Task alignment & rework (`submit --repo-dir`, `review`, `verify`)**: tasks can carry optional sanitized `goal`, `acceptance`, `non_goals`, Git-blob `brief_ref` + `brief_sha256`, and a local `verify_profile` name (remote `verify_cmd` is rejected). Submitters run `review --run-local-tests` (when a commit edits `tests/` or configured `gate_paths`, review the diff first and pass `--ack-diff <oid>`) followed by `verify --verdict pass|request_changes`. `PASS` is immutable; `request_changes` reworks from the prior commit.
- **Zero-daemon foreground runner (`swarm_it_team_run.py run --agent codex|claude`)**: probes non-login CLI paths (including nvm), checks live quota and host headroom, isolates work in a temporary worktree, runs local `0600` allowlisted `verify_profiles.json`, checks write scope and added-line leaks, applies `AdaptiveWindow(0.8)` backoff on 429, and never passes `claude --bare`.
- **Separate heartbeats & async Q&A (`refs/heads/team-heartbeats`, `block`, `answer`, `--resume`)**: non-authoritative progress writes go to an append-only heartbeat branch (`0` heartbeat commits on `main`). Blocked tasks freeze the active lease (24h per question, 48h cumulative) and resume cleanly via `run --resume` once answered.

Verified boundary: live end-to-end tests ran on two macOS hosts over SSH/ZeroTier with Codex CLI (`4` real `codex exec` runs). Live verification for GitHub HTTPS remotes, Windows, and Gemini CLI is still pending.

Two common setups:

1. **One person, multiple machines (LAN / ZeroTier / Tailscale)**: Run `init` on your primary machine to create a local bare repo (no GitHub repo needed), then connect your second machine over SSH with one `join` command.
2. **Teammates or a small team**: Create an empty private Git repo (GitHub, GitLab, or Gitea, JSON state only, force push disabled). Run `init --remote <git-url>` and copy the printed `join_command` to teammates.

Quick workflow:

```bash
T="skills/swarm-it/scripts/swarm_it_team.py"
R="skills/swarm-it/scripts/swarm_it_team_run.py"

# 1) Create the coordination repo (omit --remote for local LAN/SSH bare repo)
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" init --member host-a --remote <git-url>

# 2) On each extra machine or teammate laptop: 1-line join reading real local quota
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" join --remote <git-url> --member dev-b \
  --opt-in --auto-quota --reserve-pct 20 --max-contribution-pct 40 --allowed-repo app-core

# 3) Submit an aligned task, execute in foreground, review, and verify
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" submit --task-id auth-fix --repo app-core --repo-dir <repo> \
  --write-scope app-core:src/auth/ --goal "Fix token check" --verify-profile unit
PYTHONDONTWRITEBYTECODE=1 python3 -B "$R" run --agent codex --max-tasks 1 --max-burn-pct 10
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" review --task-id auth-fix --repo-dir <repo> --run-local-tests
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" verify --task-id auth-fix --repo-dir <repo> --verdict pass

# 4) Handle blocked Q&A asynchronously and resume; see census headroom or withdraw anytime
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" answer --task-id auth-fix --qa-seq 1 --reply "Use option A"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$R" run --agent codex --resume --max-tasks 1
export SWARM_IT_REMOTE_CLI="$T"
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/swarm-it/scripts/swarm_it.py census --skip-local
PYTHONDONTWRITEBYTECODE=1 python3 -B "$T" withdraw
```

`--auto-quota` reads real local Codex/Claude telemetry and fails closed if none is found (prompting for `--remaining-pct <N>`). See [`skills/swarm-it/references/team-federation.md`](skills/swarm-it/references/team-federation.md) and [`skills/swarm-it/references/team-runner.md`](skills/swarm-it/references/team-runner.md) for task packets, `verify_profiles.json`, heartbeats, and safety rules.

### Optional: Remote / Custom Resource Inventory

If you run your own external worker queue or fleet CLI that outputs JSON on `<cli> quota status`, opt in explicitly:

```bash
export SWARM_IT_REMOTE_CLI="/path/to/your-queue-cli"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" census --pools-json pools.json
```

When unset, `census` skips it silently with zero errors or warnings.

---

## Sample Output (`examples/`)

<details>
<summary><code>plan --mode speed --endless-quota --auto-capacity</code></summary>

```markdown
# Swarm Execution Plan

- Mode: **`SPEED`** (endless quota: `True`) | Critical path P90: **130.0m**
- Horizon: **unbounded** (`unbounded_speed_sprint`)
- Tasks: **8** total -> `P0-BURST` **5** | `P1-WAVE` **1** | `P2-FILLER` **0** | `HOLD` **2**
- Lanes: Fast **3** | Tail **3** (`0.8x` backoff on 429)

| Bucket | Wave.Sub | Task | Tier | Pool | WS | Lane | P50/P90 (m) | Fit | ROI | Est % |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :---: | :--- | ---: | ---: |
| `P0-BURST` | `0.0` | `long-schema-migration` | `T2` | `unlimited-flagship` | `inherit` | `tail` | 40.0/130.0 | `FIT` | 0.075 | 0.0% |
| `P0-BURST` | `0.0` | `fix-retry-backoff` | `T3` | `unlimited-standard` | `inherit` | `tail` | 9.0/28.0 | `FIT` | 0.6144 | 0.0% |
| `P0-BURST` | `0.0` | `auth-edge-audit` | `T2` | `unlimited-flagship` | `inherit` | `tail` | 7.0/18.0 | `FIT` | 1.0944 | 0.0% |
| `P0-BURST` | `0.0` | `add-parser-tests` | `T3` | `unlimited-standard` | `inherit` | `fast` | 5.0/14.0 | `FIT` | 0.5816 | 0.0% |
| `P0-BURST` | `0.0` | `classify-error-logs` | `T4` | `unlimited-lean` | `inherit` | `fast` | 2.0/5.0 | `FIT` | 0.72 | 0.0% |
| `P1-WAVE` | `1.0` | `write-retry-docs` | `T4` | `unlimited-lean` | `inherit` | `fast` | 2.0/6.0 | `FIT` | 0.45 | 0.0% |
```

</details>

<details>
<summary><code>report --outcomes examples/sample_outcomes.jsonl</code></summary>

```markdown
# Swarm-It Sprint ROI Report

- Completion rate: **80.0%** (`4/5`) | Waste rate: **20.0%** (failed `0`, timeout `1`, aborted `0`)
- EV realization: **87.1%** (`27.0` delivered / `4.0` wasted) | Token waste rate: **20.4%** (`140.0k` wasted / `545.0k` completed)
- Samples: **4** | P50 MAE: `2.85m` (bias `+2.85m`, MAPE `41.0%`) | P90 coverage: **100.0%** (overruns: `0`) | Verdict: **`well_calibrated`**
```

</details>

---

## Install as an Agent Skill

Copy `skills/swarm-it` into your agent's skills directory (works across macOS & Linux):

```bash
# Clone once
git clone https://github.com/B1lli/swarm-it.git /tmp/swarm-it

# Antigravity
mkdir -p ~/.gemini/config/skills && cp -R /tmp/swarm-it/skills/swarm-it ~/.gemini/config/skills/

# Claude Code
mkdir -p ~/.claude/skills && cp -R /tmp/swarm-it/skills/swarm-it ~/.claude/skills/

# Codex CLI
mkdir -p ~/.codex/skills && cp -R /tmp/swarm-it/skills/swarm-it ~/.codex/skills/

# Gemini CLI
mkdir -p ~/.gemini/skills && cp -R /tmp/swarm-it/skills/swarm-it ~/.gemini/skills/

# OpenClaw
mkdir -p ~/.openclaw/skills && cp -R /tmp/swarm-it/skills/swarm-it ~/.openclaw/skills/

rm -rf /tmp/swarm-it
```

After removing the clone, run from any project via your installed skill dir, e.g.
`PYTHONDONTWRITEBYTECODE=1 python3 -B ~/.claude/skills/swarm-it/scripts/swarm_it.py doctor`.

---

## Frequently Asked Questions (When to Use `B1lli/swarm-it`)

### My Codex or Claude quota expires soon. What can I still finish safely?

Run `census` with `plan --mode quota --auto-capacity --dry-run` to rank pending tasks by EV/WSJF within the remaining window, hold tasks that will not fit before reset, and use `suggest-fillers` for stop-anytime tests or docs. If nothing high-value fits, `swarm-it` tells you to leave quota unspent instead of creating code bloat.

### I am almost out of tokens or keep hitting 429 rate limits. Should I run fewer agents?

Yes. Switch to `--resource-profile budget_strict` (or `specialty_conserve` for scarce pools), enforce the `>=10%` reserve floor, keep `T1`/`T2` tasks off `lean` models, and follow `0.8x` multiplicative backoff on 429 instead of halving concurrency. Use `pace` on a 30m or 50m zero-token cron check so you avoid the 60m prompt-cache cliff without spending LLM tokens on polling.

### How many coding agents can my Mac or Linux machine run without freezing?

Run `capacity` (`<200ms`) or `doctor` (`<300ms`). On macOS and Linux, `swarm-it` probes physical CPU cores, load average, usable RAM, swap pressure, free disk (`18 GB` floor), and CPU hogs (`>=150%`), keeping `>=20%` CPU and `>=15%` RAM free for interactive work and separating disk pressure from CPU pressure.

### Two agents need the same file. Do I need a git worktree?

`swarm-it` does not create `git worktree` folders for you. Instead, Gate 3 checks disjoint `write_scope`, flags shared hotspots (such as lockfiles and migrations), assigns `workspace_mode` and a safe `merge_order`, and lets you audit diffs at zero token cost with `verify-scope`. When two tasks must edit overlapping paths in parallel, create separate `git worktree` directories yourself or let `plan` place them in sequential subwaves.

### How does `B1lli/swarm-it` compare to Claude Squad, Parallel Code, MAP CLI, or `lpm`?

`Claude Squad`, `Parallel Code`, and `MAP CLI` are terminal/GUI session and `git worktree` launchers; `lpm` and `tandem` focus on quota viewing or single-session switching. `B1lli/swarm-it` is a **zero-dependency Python stdlib planner, 6-gate safety governor, expiring-quota harvester, and ROI tracker** that pairs cleanly with any of them, or works standalone over SSH with zero daemons or Electron overhead. See the full side-by-side matrix and "When NOT to use `swarm-it`" boundaries in [docs/compare.md](docs/compare.md), plus deep dives on [expiring quotas, 429 backoff & 1-hour cache cliffs](docs/quota-and-rate-limits.md) and [macOS/Linux concurrency & multi-machine quota sharing](docs/parallel-safety.md).

---

## Safety & Privacy Guarantees

- **Zero third-party dependencies**: Pure Python 3.9+ stdlib (`tests/test_public_sanitization.py` enforces clean public hygiene on every CI run).
- **Read-only local scanning**: `profile` and `suggest-fillers` never emit prompts, source code bodies, credentials, or raw home paths. Sensitive files (`.env`, `*.pem`, `*.key`, `*secret*`, `holdout/`) are skipped automatically.
- **Hard red lines**: `NO_RESET_FOREVER`, `authorized_paid: false` by default, `stale` reset detection, and `18 GB` disk floor.

## Testing

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

## License

[MIT](LICENSE) © 2026 B1lli
