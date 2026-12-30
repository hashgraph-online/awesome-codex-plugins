# /run-plan-all without a Task tool

Read this page only when the harness has no Task tool or other subagent dispatch (for example pi). With one, follow the [Per-plan flow](./run-plan-all-queue.md#per-plan-flow) as written.

Contract: ADRs `2026-12-19_headless-worker-backend-inheritance.md` (point 3) and `2026-12-24_run-plan-all-contract.md` (section 2, point 9).

**Unit.** The orchestrator runs `agent-kit run-plan` once per plan, one plan at a time. That runner starts one fresh agent session per to-do, so the rule of one clean worker per to-do holds. The orchestrator still implements nothing, and the rest of the queue page applies: confirm, activation, outcome rows, deferral, ship lane, checkpoints.

## Steps

These replace steps 2, 3, 4 and 6 of the Per-plan flow. Activate the plan first (step 1): the runner works the queue cursor plan.

1. **Check.** `agent-kit run-plan --dry-run` starts no agent. It prints `Active plan:` and `Backend: <id> (<source>)`. Wrong plan: correct the HANDOFF queue fields before the run.
2. **Snapshot.** `agent-kit queue next-todo --plan <plan>`; keep its `Before:` line.
3. **Run.** `agent-kit run-plan --no-hitl --plain` in the foreground of one shell call, with the longest timeout the shell tool allows. Wait for it to exit. No `&`, `nohup`, `setsid` or `disown`: the queue lease refuses a detached child. Tick logs are in `.cursor/loop-logs/`; do not redirect them to `/tmp/`.
4. **Read the outcome** from the exit code, the last `LOOP_TICK_RESULT` line and the plan frontmatter (next section).
5. **Record** it as step 5 of the Per-plan flow does for a Task summary, then ship lane or next plan (step 7).

## What the nested run inherits

- **Backend and model:** source `driver` appears only when the operator passed `--backend` to `agent-kit run-plan-all`. Otherwise the plan `worker_backend`, then config `roles.worker`, then `cursor-agent` decides. Do not add `--backend`, `--model` or `--on-limit` on your own, and never switch backend after a limit.
- **CLI:** under that driver, `agent-kit` on `PATH` is the driver's own version (not on Windows, where `PATH` is unchanged).
- **Lease:** under that driver, the run joins the driver's queue lease. In an interactive session it takes its own lease and shows Queue status `held` until it ends.

## Outcome

**Exit 0 is not success.** The runner also exits 0 on a usage limit, a failed tick, an agent stop and a spent tick budget. The plan file decides `completed`; the exit code and the last lines say why a run ended early.

| Signal | Outcome |
| --- | --- |
| No open or blocked to-do left in the frontmatter | `completed` |
| `Budget of <n> ticks reached` (default 10), to-dos open | `partial`, no failure: run the same plan again. A second run that closes no to-do is the `novel-failure` Ask |
| Exit 4: a HITL gate got no answer (`--no-hitl` never answers one) | `blocked` on that gate. Operator-only gate: `deferred-operator` |
| `Agent requested stop: LOOP_TICK_RESULT: stop - <reason>`, to-dos open | `blocked` with that reason. Operator-only gate: `deferred-operator` |
| `stopped on a usage limit` or `backend-unavailable` | Hard stop, as in [Stop conditions](./run-plan-all-queue.md#stop-conditions) |
| Exit 1, or any other stop with to-dos open | `blocked` with the printed line. `Queue lease held:` means another session owns the plans: stop and report it |
| The shell timeout ended the run | `blocked`, naming the cap (`shell timeout <n> min`). Never a background retry. A to-do may be left `in_progress` |

`LOOP_TICK_RESULT: continue` is only in the tick log; the terminal prints the line when an agent asked to stop.

**Compare the to-dos.** Run `next-todo` again and compare its `Before:` line with the snapshot. `queue check-return` does not fit here: it accepts one closed to-do, and a run may close several. To-dos that went from open to `completed` are fine. One that was cancelled, blocked, removed or reopened is handled as in step 4 of the Per-plan flow.

**Staging ready.** The run prints no worker summary, so read it from git: `yes` when the plan's product diff is on `origin/staging`, `no` when part of it is not, `no-diff` when there is none. Cannot tell: Ask, as for a missing summary.

**Audit.** After `Plan exhausted: arming optional external plan review` the runner has already armed this plan's audit. Do not arm it again.
