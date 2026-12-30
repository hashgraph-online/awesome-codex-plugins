---
name: swarm-it
description: >-
  B1lli/swarm-it detects missed parallelism, schedules full-speed parallel
  Codex/Claude/Gemini tasks, pinpoints time-bottleneck hotspots, and harvests
  expiring quota with zero dependencies (找出未并行项/全速并行/时间瓶颈/额度清零/持续滚任务冲刺).
---

# Swarm-It (v3.1.0)

Run [scripts/swarm_it.py](./scripts/swarm_it.py) (`S="<skill_dir>/scripts/swarm_it.py"`)
via `PYTHONDONTWRITEBYTECODE=1 python3 -B` (Python 3.9+ stdlib; 12 commands).

## Modes & Profiles

- `speed` (`--endless-quota`): min makespan (CP+LPT); outputs
  `missed_parallelism`, `bottlenecks` (CP/hotspots/savings), `serialized_after`.
- `quota`: max EV/WSJF before reset (expiring-first, no peak).
- `--resource-profile`: `deadline_sprint`, `expiring_harvest`,
  `attention_first`, `budget_strict`, `specialty_conserve`, `auto`;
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
2. Audit/speed dry-run (no census): `plan --tasks T --mode speed --endless-quota --auto-capacity --dry-run`.
3. Full run: opt. `goal_contract` (`<=2` Qs); `quickstart` (`<=40%`; opt. `--harvest fast`)
   + `profile`, opt. `census`, `plan --auto-capacity --running-tasks <ids>`.
4. `governor decide`; `pace` every `30m/50m` (avoid `60m` cache cliff).
5. Close: `verify-scope` + `report --card --append-ledger`.

## References

- [framework.md](./references/framework.md)
- [governor.md](./references/governor.md)
- [goal-alignment.md](./references/goal-alignment.md)
- [sprint.md](./references/sprint.md) (rolling sprint loop: reset/until/quota stop)
