---
name: swarm-it
description: >-
  B1lli/swarm-it schedules parallel Codex CLI, Claude Code, and Gemini CLI
  tasks when quota is expiring or low. Checks write scope, CPU/RAM/disk, 429
  backoff, and 30m/50m prompt cache with zero dependencies (额度清零/并行调度).
---

# Swarm-It (v3.0.1)

Run [scripts/swarm_it.py](./scripts/swarm_it.py) (`S="<skill_dir>/scripts/swarm_it.py"`)
via `PYTHONDONTWRITEBYTECODE=1 python3 -B` (Python 3.9+ stdlib; 12 commands).

## Modes & Profiles

- `speed` (`--endless-quota`): min makespan (CP + LPT).
- `quota`: max EV/WSJF before reset (expiring-first, no peak).
- `--resource-profile`: `deadline_sprint`, `expiring_harvest`,
  `attention_first` (batched), `budget_strict`, `specialty_conserve`, `auto`;
  add `--resource ID=HAVE/CAP`.

## Red Lines

- `NO_RESET_FOREVER`: no quota resets without consent.
- Skip metered pools unless `authorized_paid: true`.
- Floors: `>=20%` CPU, `>=15%` RAM, `>=18 GB` disk, `>=10%` reserve.
- Zero leakage: no prompts, code, secrets, or home paths.
- Block `gates_mounted: false`; `T1`/`T2` off `lean`; spare `flagship`.
- `0.8x` 429 backoff (recover after 10 clean calls; never `0.5x`).

## Workflow

1. `doctor` (`<300ms`) on a new host.
2. Opt. `goal_contract` (`upper_goal`, `primary_metric`,
   `non_regression_guardrails`); ask `<=2` Qs w/ defaults.
3. `quickstart` (1-4, `<=40%`; opt. `--harvest fast`: local metadata as plain
   text) + `profile`, opt. `census`, `plan --auto-capacity --running-tasks <ids>`.
4. `governor decide`; `pace` every `30m/50m` (avoid `60m` cache cliff).
5. Close: `verify-scope` + `report --card --append-ledger`.

## References

- [framework.md](./references/framework.md)
- [governor.md](./references/governor.md)
- [goal-alignment.md](./references/goal-alignment.md)
