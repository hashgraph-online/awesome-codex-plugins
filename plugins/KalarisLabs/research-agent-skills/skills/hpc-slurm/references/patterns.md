# Slurm job patterns (read before step 3 of the procedure)

All options are Slurm standard; partition names and numeric caps are site-specific and must come from the user.
Confirm any flag you are unsure of at https://slurm.schedmd.com/sbatch.html (see `facts.yaml`).

## Array job for a parameter sweep
- Use `--array 1-N%K` (N tasks, at most K at once). The task's index is `$SLURM_ARRAY_TASK_ID`.
- The command must derive its seed and parameters from that index so a rerun of one task is identical.
- Logs: `%A` job-array id, `%a` task id; `make_sbatch.py` already uses `%x_%A_%a`.

## Checkpoint and resume (for TIMEOUT)
- Write a checkpoint at a fixed interval to a path that includes the task id; at start, resume if it exists.
- Resubmit with the same command; never delete the checkpoint to "start clean" unless the user says so.

## Right-sizing after a first run
1. Run one representative job (or a 1-task array).
2. `sacct -j <id> -P -o JobID,JobName,Partition,State,ExitCode,ElapsedRaw,Timelimit,ReqMem,AllocCPUS,MaxRSS > acct.txt`
3. `python scripts/parse_sacct.py acct.txt`; request about 1.2x MaxRSS and about 1.5x elapsed for the rest, within limits.

## What to ask the user for (never guess)
Partition name, account, QOS, GPU type string as the site writes it (`--gres`), module names, scratch path,
and the partition's limits. These differ on every cluster.
