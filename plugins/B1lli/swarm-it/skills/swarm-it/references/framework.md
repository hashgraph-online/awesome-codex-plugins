# Swarm-It Framework Reference

Scoring math, dual modes (`speed` vs `quota`), unified resource kernel, 2D host
model, duration priors, 6-gate rules, pacing, fillers, and CLI recipes for
[swarm_it.py](../scripts/swarm_it.py).

## 1. Use What You Have

Zero proprietary daemons or remote tools required: works with **Claude Code**,
**Codex CLI**, **Gemini CLI / Antigravity**, and custom `--pools-json` pools.
External fleet/queue CLIs are strictly opt-in via `SWARM_IT_REMOTE_CLI` (or
`--remote-cli`); when unset, `census` skips silently. Run `doctor` (`<300ms`) on
a new host to check CLIs, sleep inhibitor, XDG dirs (`~/.cache/swarm-it/runs/`,
`~/.local/share/swarm-it/ledger.jsonl`), and 2D `(compute, disk)` tiers.

## 2. Dual Modes & Unified Resource Kernel

- **`speed` (`--endless-quota`)**: Shortest wall-clock makespan. Ranks by
  critical-path downstream P90 -> `EV * goal_alignment * urgency * cp_boost * fit_score / eff_time` -> LPT.
  Skips quota % and peak penalties while keeping G1-G4, explicit deadlines, host
  floors, and `T1`/`T2` tier integrity.
- **`quota`**: Expiring harvest. Ranks by `(EV * goal_alignment * urgency * fit_score) / (eff_time * token_cost_norm)` -> LPT.
  Avoids `peak_hour_multiplier > 1.0`, drains soonest-expiring first, keeps `reserve_pct >= 10%`.
- **Unified flags**: `--resource-profile deadline_sprint|expiring_harvest|attention_first|budget_strict|specialty_conserve|auto`
  (`--mode speed|quota` alias) and `--resource ID=HAVE/CAP[,floor=N,reset=S,kind=K,unit=U]`.
  `attention_first` enables plain-human mode (concise, batched decisions, shadow
  self-repair when text quota is cheap); `specialty_conserve` enforces
  `pre_spend_rehearsal` before burning scarce video/specialty tokens.
  Inspect any task via `explain --tasks T --task-id ID --profile P --resource ...`.

## 3. Two-Stage Ignition & Key Recipes

1. **Stage 0 (`quickstart`, `<0.5s`)**: Picks 1-4 zero-dependency, zero-collision
   Wave-0 tasks (`<=40%` safe local headroom; critical-path roots first in `speed`).
2. **Track B (parallel)**: Run `profile` (`--idle-gap-sec 1800` strips idle gaps),
   optional `census`, and `plan --auto-capacity --running-tasks <wave0_ids>`.

```bash
# <skill_dir> = folder holding SKILL.md (e.g. ~/.claude/skills/swarm-it or skills/swarm-it)
S="<skill_dir>/scripts/swarm_it.py"
# Mode A (no census needed) + blast-radius preview
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" plan --tasks tasks.json --mode speed --endless-quota --auto-capacity --dry-run
# Mode B + post-run scope audit & shareable card
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" plan --tasks tasks.json --mode quota --census census.json --profile profile.json --auto-capacity
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" verify-scope --repo . --write-scope src/ --strict
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" report --outcomes outcomes.jsonl --plan plan.json --append-ledger ledger.jsonl --card
```

Ledger rows use locked sanitized records (`record_hash` deduplicated) fed back
to `profile --custom-jsonl ledger.jsonl`. `report` checks `output_contract` to
flag `invalid_output` waste and reports P50/P90 error.

## 4. Host Capacity Model (`capacity`)

Ceiling = `min(QuotaCap, MachineSafeCap, IndependentTaskCount)` (omit `QuotaCap`
for `--endless-quota`). Effective CPU load = `0.6*load1 + 0.4*load5`; reserves
`max(2.0, 20% cores)`, `max(3.0 GB, 15% RAM)`, and `18.0 GB` free disk (orthogonal
`(compute, disk)` tiers so disk-hot does not masquerade as CPU-hot). Flags CPU
hogs `>=150%`.

| Workload Class | CPU | RAM | Disk | Typical Tasks |
| :--- | ---: | ---: | ---: | :--- |
| `remote_offload` | `0.05c` | `0.05G` | `0.05G` | Remote API / worker offload |
| `llm_io` | `0.35c` | `0.45G` | `0.10G` | Audits, Q&A, planning |
| `code_edit` | `0.80c` | `1.00G` | `0.50G` | Coding, worktree, unit tests |
| `browser_ui` | `2.00c` | `2.50G` | `0.50G` | Browser automation / UI tests |
| `heavy_build` | `2.50c` | `3.00G` | `2.00G` | Docker, builds, E2E stacks |

## 5. Starter Duration Priors

Override with your history via `profile` + `report --append-ledger`.

| Category | P50 (m) | P90 (m) | Lane |
| :--- | ---: | ---: | :--- |
| `lean_grade` | `0.4` | `0.8` | `fast` |
| `micro_qa` | `1.3` | `3.7` | `fast` |
| `cold_review` | `1.7` | `4.8` | `fast` |
| `fast_edit_or_check` | `2.7` | `8.4` | `fast` |
| `async_pack_review` | `6.6` | `11.3` | `fast` |
| `cloud_batch_pack` | `6.5` | `17.0` | `fast` |
| `research_or_audit` | `7.5` | `19.0` | `fast` |
| `code_fix_and_test` | `9.8` | `40.3` | `tail` |
| `deep_impl_or_debug` | `13.4` | `40.3` | `tail` |
| `doc_report_monitor` | `17.1` | `46.7` | `tail` |
| `blind_review_audit` | `19.3` | `90.3` | `tail` |
| `cluster_arch_design` | `26.2` | `75.8` | `tail` |
| `attribution_rca` | `46.9` | `116.3` | `tail` |
| `long_orchestration` | `40.5` | `219.2` | `tail` |

## 6. 6-Gate Parallelism Matrix

| Gate | Rule | On Failure |
| :--- | :--- | :--- |
| **G1. Goal & Red Lines** | `ev > 0`, `goal_alignment >= 0.25`, no `needs_human`, no reset/holdout/secret flags | `HOLD` |
| **G2. Gates Mounted** | `gates_mounted != false` | `HOLD (gates_not_mounted)` |
| **G3. Conflicts & Locks** | Disjoint `write_scope`, no RAW/lock clash, `human_review_group`, `--running-tasks` | `share` / next `subwave` |
| **G4. DAG & Cycles** | Topological order, no cycles, upstream active | `HOLD` |
| **G5. Window & Lanes** | `p90 + queue_wait_p90 <= horizon*(1-buffer)` (skip unbounded `speed`) | `SPLIT_REQUIRED` / `HOLD` |
| **G6. Host, Peak & Tier** | Headroom, `T1/T2` flagship-only, `T4` lean, peak avoidance (`quota`) | Overflow / defer / `HOLD` |

## 7. Pacing, Fillers & Fallback Hints

- **`pace` (30m/50m zero-token timer)**: Clamps `>=55m` to `50m` unless `--allow-cache-cliff`
  (avoids 60m prompt-cache expiry). Directives: `ON_TRACK`, `UNDER_BURNING_RAMP_UP`,
  `OVER_BURNING_THROTTLE` (`0.8x` backoff, never `0.5x`), `POOL_STALLED_REBALANCE`,
  `RESET_DETECTED`, `EXHAUSTED_OR_RESERVE`. Also flags `DELIVERY_LAG`, `THRASHING_BURN`, `CLOCK_GAP`.
- **`suggest-fillers`**: Read-only structural scan (skips `.env`, keys, secrets, `holdout/`,
  binaries, `>2 MB`; `--structure-only` skips integer TODO counts). Advises `leave_unspent` if nothing fits.
- **`census` `fallback_hints`**: Emits a zero-subprocess advisory when any CLI hits
  `at_or_below_reserve`, 429, or `usable_pct <= 15%`. Past `reset_at` is marked `stale` until remaining rebounds.

## 8. Missed Parallelism & Time-Bottleneck Audit

`plan` and `plan --dry-run` emit three additive JSON blocks plus concise Markdown
summaries (zero extra CLI flags or subcommands):

- **`schedule_metrics`**: compares `sequential_p90_min`, `wave_barrier_p90_min`,
  `dag_only_p90_min`, event-driven `makespan_p90_min`, `independent_floor_p90_min`,
  `speedup_vs_sequential`, `barrier_waste_min`, `conflict_overhead_min`, and
  `peak_parallelism`. Per-task rows gain `earliest_start_min`, `earliest_finish_min`,
  `slack_min`, `on_critical_path`, and `share_of_makespan_pct`.
- **`missed_parallelism`**: detects `conflict_serialized` (`write_collision`,
  `read_write_hazard`, `shared_verify_lock`, `shared_human_review`),
  `disjoint_dep_candidate`, `wave_barrier_delay`, `missing_write_scope`,
  `coarse_dir_scope`, `workload_misclass_risk`, and `host_capacity_deferred`.
  Reports `releasable_concurrency`, `estimated_savable_min`, per-item `wait_min`,
  counterfactual `makespan_saved_min`, and exact `unlock_action`.
- **`bottlenecks`**: emits plan `duration_distribution` (P50/P90/Max & tails),
  ordered `critical_path_tasks`, unified static (`manifest`, including `bun.lock`
  and `bun.lockb`) + dynamic `file_write`/`dir_write`/`verify_lock`/`review_group`
  `hotspots`, counterfactual `ranked_bottlenecks`, `top_bottleneck`, and
  `host_throttle_note` when host pressure gates local `P0-BURST` to 0.

## 9. On-Demand V3 Protocol Cards

- **Swarm Governor (Swarm 总管)**: [governor.md](./governor.md): pure CAS `epoch` fencing, `dispatch_unknown` triple barrier, unified 30m/50m monitoring.
- **Stage -1 Goal Alignment**: [goal-alignment.md](./goal-alignment.md): `goal_contract.v1`, `GR01`-`GR12`, read-only local harvest (plain text only), anti-Goodhart rules.
