# Team Federation Reference (Git Coordination Ledger)

`swarm_it_team.py` is a lightweight Git coordination ledger (plain JSON repo)
for cross-machine quota tracking and CAS task claims. `swarm_it.py` stays
unchanged (12-subcommand budget).

## Current Boundary

- Handles `join --auto-quota`, cross-machine `census` aggregation, CAS `claim`
  locks, scope/contract `verify`, and instant `withdraw`.
- Between `claim` and `complete`, work runs manually or in the teammate's local
  Codex/Claude session. `verify` checks write scope and artifact contracts only;
  it does not replace unit tests or human code review.
- Foreground runner `swarm_it_team_run.py` and task context packets are in dev.

## Security and Ownership Rules

- Zero API keys, cookies, or credentials are shared; each host uses its own CLI.
- Explicit `--opt-in` required; `--authorized-paid` blocked; `NO_RESET_FOREVER`
  holds across re-advertises; `T1`/`T2` require `flagship`.
- Reserve floor `>= 10.0%`; `--allowed-repo` and trailing-slash
  `--allowed-branch-prefix team/` bound claims.
- Never checks out coordination objects: Git plumbing reads `100644` blobs
  `<= 64 KiB` from known paths; `cjk_boundary_redact` rejects leaks.

## Setup Paths

Default repo: `$XDG_DATA_HOME/swarm-it/team/default.git`
(`~/.local/share/swarm-it/team/default.git`).

1. **One person, multiple machines (LAN/ZeroTier/Tailscale)**: run `init` on
   the primary host and join via SSH URL:
   ```bash
   S="<skill_dir>/scripts/swarm_it_team.py"
   PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" init --member host-a
   PYTHONDONTWRITEBYTECODE=1 python3 -B "$S" join --remote ssh://host-a/path/to/default.git \
     --member m4-air --opt-in --auto-quota --reserve-pct 20 --max-contribution-pct 40 --allowed-repo app-core
   ```
2. **Teammates / small team**: create a private empty Git repo (JSON only, no
   force push). Host runs `init --member dev-a --remote <git-url>` and shares
   `join_command`. Teammates run `join --auto-quota`; leave with `withdraw`.

`--auto-quota` reads local Codex/Claude telemetry via `census --skip-remote`
(optional `--auto-pool <id>`). Missing/stale/reserve-capped telemetry fails
closed and prompts for `--remaining-pct <N>`.

## Quota Bridge (`SWARM_IT_REMOTE_CLI`)

```text
reserve = max(10.0%, team.reserve_floor_pct, member.reserve_pct)
usable  = max(0, min(remaining - reserve, max_contribution - contributed) - inflight)
```

`quota status` auto-fetches when `last_sync.json` is missing or `> 30s` old
(timeout `<= 3s`; offline marks `stale_cache`). Pass `--no-sync` offline.

```bash
export SWARM_IT_REMOTE_CLI="<skill_dir>/scripts/swarm_it_team.py"
PYTHONDONTWRITEBYTECODE=1 python3 -B "<skill_dir>/scripts/swarm_it.py" census --skip-local
```

Eligible peers emit `remaining_pct = 10 + usable` (`effective_stop_below_pct = 10.0`).

## Workflow & CAS Semantics

1. `init --member <id> [--remote <url>] [--team-repo <dir>]`: prints `join_command`; omits `--team-id` to adopt remote (mismatch fails closed).
2. `join --remote <url> --member <id> --opt-in (--auto-quota | --remaining-pct <N>) --max-contribution-pct <N> --allowed-repo <repo>`: 1-step `init` + `advertise` (`team/` default).
3. `submit --tasks examples/sample_team_tasks.json` (`id` or `task_id`; rejects `HEAD` and cycles).
4. `claim --task-id <id>` (or `--next`): CAS push with pending receipt; run work manually/locally on `<claim.branch>`, commit, push.
5. `complete --task-id <id> --commit <sha> [--used-pct 4] [--repo-dir <wt>]`: fenced by `claim_id`, `epoch`, active lease.
6. Verifier: `git fetch origin`, then `verify --task-id <id> --repo-dir <wt>` (scope/contract only; preserves `PASS`).
7. `withdraw [--in-flight keep|release]` (writes local `WITHDRAWN` first) and `status [--sync] [--format md|json]`.

## Trust Boundary

Plain Git stops accidental overwrites, duplicate claims, and stale leases, not
a malicious remote or forged JSON. Disable force push and restrict push access.
