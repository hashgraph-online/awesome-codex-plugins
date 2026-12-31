# Rolling Sprint Loop

Opt-in governor mode for continuous discovery, single-task verified merge,
dynamic refill from the newest published commit, and fail-closed auto-stop.
All 4 actions stay under `governor` (12/12 top-level CLI cap unchanged).

`G` = `PYTHONDONTWRITEBYTECODE=1 python3 -B <skill_dir>/scripts/swarm_it.py governor`

## Actions

| Action | Required flags | Behavior |
|---|---|---|
| `sprint-init` | `--run-dir D --repo-cwd R` | Reads strict JSON on stdin; pins `origin_oid`, unchecked-out `--target-ref`, enrolled windows, and deadline. |
| `sprint-tick` | `--run-dir D --fence F --expect-rev N` | Reconciles outbox/pending publish, runs `evaluate_stop`, verifies+publishes staged `candidate.json`, refills, authorizes next `spawn:true`. |
| `sprint-status` | `--run-dir D [--fence F] [--wait S]` | Read-only status (`0..3000s`, cache-safe). Exit `10` wakes on `candidate.json`, `stop:*`, or `steer`. |
| `sprint-stop` | `--run-dir D --fence F [--expect-rev N]` | Idempotent, irreversible `STOP_USER_REQUESTED` latch. |

Optional `sprint-init` flags: `--until <ISO8601+tz|UTC HH:MM|+Nm>`,
`--stop-on-reset` (default) / `--no-stop-on-reset`, `--stop-on-jump-immediate`,
`--stop-at-remaining-pct X` (clamped to `>=10.0`), `--max-spend-pct Y`,
`--max-tokens T` (rejects unmetered pools unless `--allow-estimated-tokens`),
`--target-ref refs/heads/sprint-target`.

## Lifecycle & Safety

1. **Verified completion only**: Workers write `candidate.json` (`<=1,536 B`,
   `swarm-it.sprint-candidate.v1`) in isolated worktrees. Only the controller
   submits governor `done` after single-parent check, binary/symlink/gitlink
   block, `verify-scope` (`base_ref=H`, default+custom forbidden union,
   exact `PASS`), approved `verify_cmds`, and `git update-ref` CAS publish.
2. **Concurrent HEAD advance**: If `expected_oid` moved (`H -> A`), replay
   onto a disposable integration worktree and re-verify before CAS publish.
   Conflicts discard the temp checkout and preserve the child branch.
3. **Bounded storage**: `state.json` keeps only the active working set plus a
   compact `sprint` outbox marker (`<=65,536 B`, auto-compact at 48 KiB,
   4 KiB dispatch reserve). `sprint_ledger.jsonl` is the hash-chained authority;
   `sprint.json` is a rebuildable cache.
4. **Stop latch (pure `evaluate_stop`, never `run_pace`)**:
   - **Reset**: pinned future `reset_at` boundary, epoch shift, or `+15pp` jump
     (`HOLD_RESET_CONFIRM` + 15s re-probe, or immediate with flag).
   - **Deadline**: offset-aware ISO8601, today UTC `HH:MM` (no rollover), or
     `+Nm`. Wall rollback never extends time.
   - **Quota/Tokens**: per-window floor `max(10.0, X, reserve, policy)`,
     cumulative spend + in-flight reservations, no cross-pool averaging.
   - **Stale telemetry**: `>120s`, missing pool, `NaN`/`Inf`, or regressed
     timestamp enters `HOLD_TELEMETRY_STALE` (`60s` grace -> `STOP_TELEMETRY_UNAVAILABLE`).
   - **No value tasks**: 2 eligible refill rounds (`>=60s` apart) with zero
     novel evidence-backed admissions triggers `STOP_NO_VALUE_TASKS`.
   - Latch persists across `governor handoff`; first-dispatch stop transitions
     `INIT -> PAUSED -> DRAINING -> CLOSED`.

## Exit Codes & Red Lines

`0` committed (incl. hold/stop), `2` invalid input/ref/clock/unmetered tokens,
`3` guard rejection, `4` fence/rev CAS conflict, `5` corrupt ledger/state,
`10` wake, `11` keepalive. `INV-1..6` stay enforced (`NO_RESET_FOREVER`,
strict bool `authorized_paid is True`, `>=10%` floor, zero leaks, `0.8x` backoff).
