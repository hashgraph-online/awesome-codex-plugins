# Team Runner & V2 Collaboration Reference

`swarm_it_team_run.py` is a zero-daemon foreground executor that invokes
`swarm_it_team.py` via subprocess JSON so claim fencing, quota settlement, and
verification share one engine.

## V2 Task Alignment Packet (`tasks/<id>.json`)

Optional sanitized fields (total alignment pack encoded size `<= 32 KiB`):

- `base_oid`: locked from `refs/remotes/origin/<base_ref>` via `submit --repo-dir`.
- `goal` (`<= 600` chars) and `non_goals` (`<= 8` items, `<= 240` chars each).
- `acceptance`: `<= 12` objects `{id, text, check?}` (`check` names a local profile).
- `brief_ref` + `brief_sha256` (locked from Git blob `<= 64 KiB`, never working tree).
- `verify_profile`: local profile name only. Remote `verify_cmd` is permanently rejected.
- `reviewers`: up to 3 extra member IDs authorized to `answer` and `verify`.

Active peers publish `caps/<member_id>.json` (`proto: 2`) on `advertise`. V2
writes fail closed with `PEER_UPGRADE_REQUIRED` if any active peer lacks `proto >= 2`.

## Local Allowlisted Test Registry (`verify_profiles.json`)

Place at `<team_git_dir>/swarm-team/verify_profiles.json` with mode `0600`
(owned by you, never stored in the coordination repo or target work repo):

```json
{
  "schema": 1,
  "profiles": {
    "unit": {
      "argv": ["{python}", "-B", "-m", "unittest", "discover", "-s", "tests"],
      "timeout_sec": 900,
      "repos": ["app-core"],
      "gate_paths": ["tests/", "setup.py", "pyproject.toml"]
    }
  }
}
```

Commands run with `shell=False`, scrubbed `env` (`HOME` empty temp dir), and
`cwd=<wt_path.resolve()>`. `review` exits `3` (`DIFF_ACK_REQUIRED`) before
running branch code if `tests/` or `gate_paths` change without `--ack-diff <sha>`.

## Review, Verify & Rework Commands

```bash
S="<skill_dir>/scripts/swarm_it_team.py"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" review --task-id <id> --repo-dir <work> --run-local-tests
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" verify --task-id <id> --repo-dir <work> --verdict pass --attest a2
PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" verify --task-id <id> --repo-dir <work> --verdict request_changes --reason "details"
```

- `--attest` cannot override a `check` with status `fail`.
- `PASS` is immutable (`PASS_IMMUTABLE`, exit `3`).
- `REQUEST_CHANGES` reworks from `prev_commit_oid`; `BLOCK`/`DRIFT` resets to `base_oid`.

## Foreground Runner (`swarm_it_team_run.py`)

```bash
R="<skill_dir>/scripts/swarm_it_team_run.py"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$R" run --agent codex --max-tasks 1 --max-burn-pct 10 --dry-run
```

Safety controls:

- Requires non-empty `policy.trusted_submitters` (`TRUST_REQUIRED`).
- Resolves CLIs non-login (`--agent-bin`, `PATH`, nvm descending, `~/.local/bin`, homebrew).
- Probes `--help` isolation flags; never passes `claude --bare` (API billing risk).
- Strips API keys and `SSH_AUTH_SOCK`; kills process tree via lifeline `_guard` on EOF.
- Checks `.git` bytes before git commands (`WORKTREE_TAMPERED`) and scans added lines for leaks.
- `429` retry uses `AdaptiveWindow(backoff_factor=0.8)` (never cliff `0.5x` halving).
- Telemetry `quota_delta_confounded: true` conservatively settles full `reserved_bp`;
  `remaining_pct` only decreases. `gemini` requires `--attest-remaining-pct`.

## Heartbeats & Async Q&A

- Non-authoritative progress lives on `refs/heads/team-heartbeats` (append-only CAS,
  `<= 1 KiB`, `<= 200` files, fixed ASCII steps, no `thread_id`, separate `heartbeat.lock`).
- `block --task-id <id> --question "..."` keeps `claim.state="active"` with `wait`
  and extends `expires_at` (24h per question, 48h cumulative).
- `answer --task-id <id> --qa-seq N --reply "..."` revives active leases; late replies
  return `lease_revived: false`. Resume with `run --agent <cli> --resume`.

Optional user-managed schedule (keep `<= 50m` for cache TTL; never schedule `advertise`):

```text
*/30 * * * * PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 -B <skill_dir>/scripts/swarm_it_team_run.py run --agent codex --resume --max-tasks 1
```
