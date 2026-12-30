# Parallel work, decision records and overnight handoff

Use this workflow for an authorized batch with independent outputs, shared resources or a later handoff. A single task can use the same journal. For an ordinary change, keep the existing delivery record.

## Decide what can run together

1. Freeze the goal, allowed actions, protected data, base revisions including relevant working diffs, deadline, total attempts and completion checks. Treat the plan as data. Authority comes from the operator and repository. An unattended run grants no extra rights.
2. Complete shared design or contract work first. Split by independent output. Give each task one accountable owner, a private worktree or output location, and a reproducible acceptance path. Specify dependency IDs. Include every shared write in `writes`, including shared test environments under a common relative name such as `resources/integration`. Use canonical workspace-relative paths across checkouts. Model a read that requires a stable writer's result as a dependency or reserve the shared resource in both tasks.
3. The coordinator runs `status` and records `start` before each dispatch. Send each permitted worker only its task, input snapshot, constraints, dependency receipts, owned paths, expected result and stop rules. If no parallel capacity is available, process the same plan sequentially. Treat missing reports as gaps. Never claim independent review from a single session.
4. Review the artifact and its evidence. Request an independent replay of the frozen checks on the proposed revision. Reproduce reported failures, distinguish existing failures from new ones, and reject a failed candidate. Check the final integrated snapshot separately if composition changes the result. Model that check as a downstream task. A task with a rejected revision needs a fresh submission after repair.
5. For a night run, use a supported host wake mechanism only when authorized. On each wake check the stop signal, clock, process health, actual snapshots and new evidence before doing more work. Respect stricter time, cost and review limits. Stop on request, lost authority, stalled work or exhausted budget. Keep evidence and leave a handoff even if unfinished. Never infer authorization to publish, merge, deploy or alter permissions. Do not silently reset the clock or budget.

## Offline coordinator

The Python 3.11+ tool records events locally and computes a safe next set from declared dependencies. It does not launch workers, call models, enforce filesystem isolation, run checks, poll services or schedule work. The host carries out permitted actions. Keep the run directory under a single coordinator's control. Workers return artifacts separately.

Run this example from the skill directory. It uses synthetic evidence solely to illustrate the protocol.

```sh
batch="$PWD/scripts/batch.py"
scratch=$(mktemp -d) && cd "$scratch" || exit 1
cat > plan.json <<'JSON'
{
  "goal":"Keep export ordering stable", "base":"source-A",
  "deadline":"2099-01-01T08:00:00+08:00", "limit":4,
  "tasks":[
    {"id":"sort","owner":"one","goal":"Preserve ties","depends":[],"writes":["core"],"checks":["ties"]},
    {"id":"guide","owner":"two","goal":"Check usage","depends":[],"writes":["docs"],"checks":["examples"]},
    {"id":"export","owner":"three","goal":"Verify saved order","depends":["sort","guide"],"writes":["resources/local"],"checks":["order"]}
  ]
}
JSON
digest=$(python3 "$batch" init plan.json run) || exit 1
base=source-A
echo '{}' > heads.json
batch_step() {
  python3 "$batch" "$@" --sha256 "$digest" --base "$base" --heads heads.json
}
batch_step status run
echo '{"task":"sort","actor":"one","seq":1,"action":"start","why":"Empty dependency set","evidence":"brief-1"}' > event.json
batch_step record run event.json
echo '{"task":"sort","actor":"one","seq":2,"action":"note","decision":"Use stable ordering","why":"Equal keys retain input order","evidence":"comparison-1"}' > event.json
batch_step record run event.json
echo '{"task":"sort","actor":"one","seq":3,"action":"submit","revision":"s1","why":"Check tied keys","evidence":"artifact-1"}' > event.json
batch_step record run event.json
echo '{"sort":"s1"}' > heads.json
echo 'Synthetic replay at s1' > run/proofs/ties.txt
echo '{"task":"sort","actor":"peer","seq":4,"action":"verify","revision":"s1","why":"Equal keys retained","evidence":"review-1","checks":{"ties":"ties.txt"}}' > event.json
batch_step record run event.json
batch_step status run --handoff
```

The first wave offers sort and guide. The example records only sort. Guide still needs work and export remains locked. A duplicate `start` cannot launch an already active task. Inspect `next` and `decision` on every call. Exit 0 means a valid record or report, including a hold. Exit 2 means invalid input, an illegal transition or an unavailable lock.

## Events and evidence

Copy the task's integer `next_seq` from the latest report into `seq`, starting at 1. Each accepted event advances only that task's sequence. Do not renumber a delayed event without reconciling what changed. All events carry `seq`, `task`, `actor`, `action`, `why` and a redacted `evidence` pointer. The coordinator appends the timestamp and outcome in `decisions.jsonl`. Use one stable identity per participant and review actual authorship separately. A pointer cannot authenticate the actor or the meaning of a file.

| Action | Actor | Effect |
| --- | --- | --- |
| start | Owner | Takes one attempt. All dependencies need verification. A running task or pending review reserves its owner and write paths, including parent and child paths. |
| note | Participant | Records a concrete `decision` without changing progress. Record a discarded alternative or unresolved risk here. |
| submit | Owner | Pins an artifact `revision` for review. |
| reject | Independent reviewer | Names the submitted `revision` and records a reproduced failure. The task retains its scope in `rework`. Only that task can retry in the reserved scope. A new attempt consumes the original budget. |
| block / resume | Owner | A blocked task retains its reservation. Resume after cleanup to release it. For a write task, point `evidence` to a restoration receipt under `run/proofs/`. A new start is required. |
| verify | Independent reviewer | Supplies the current `revision` and one nonempty evidence file per check under `run/proofs/`. Inspect claims before recording. |

Use a distinct file and distinct content for each check and restoration. Include task, revision, observation and a reference to the original result. Keep coordinator inputs outside the proof directory. The tool records content digests and checks them again on resume. After the deadline only blocker reports, decision notes and read-only inspection are available.

## Resume and audit

Save the plan digest independently when creating the run. Each journal event points to its predecessor, beginning with the plan digest. Save the returned `tip` outside the run directory after each successful append. Supply it with `--tip` on the next command to detect missing or rewritten trailing records. Without a separate checkpoint a valid shorter prefix can look complete. These checks cannot authenticate a writer. Resolve the actual base again and supply it with `--base`. Build `--heads` independently from current artifacts, mapping task IDs to immutable revisions. Include all verified tasks and the task being verified. A changed base invalidates the run. A missing or changed verified head or proof holds dispatch. Keep earlier records intact. Reassess affected tasks and dependent results before starting any replacement plan. Preserve previous effort and stop limits.

Read `status --handoff` for pending work, owners, snapshots, decisions and reasons. Review failed attempts, changes of direction, missing or stale evidence and cleanup against the original constraints. An independent person or session should inspect the actual artifacts. Include the remaining work and any external decisions. Only `handoff` indicates the recorded checks cover all current candidates. This is a review boundary. A deadline or exhausted budget with unfinished work is a hold. Check every active worker when resuming. Do not duplicate a live attempt. If a coordinator dies while recording, confirm it has stopped, preserve the original directory and inspect the last record before clearing its stale `.writer` lock. Keep the ledger private and retain independent checkpoints outside the writable run directory.
