# Software update status

This Python 3.6+ standard-library helper runs from workspace source. It reads the [local cadence policy](../../../config/software-updates.json), the [local inventory and review state](../../../tasks/software/software-updates.json), and, if enabled for this host, one timestamp from the local APT alias. The [permanent task](../../../tasks/software/software-updates.md) owns the review workflow and links to the host's operating rules.

```bash
python3 -B automation/scripts/software-updates/status.py
python3 -B automation/scripts/software-updates/status.py --json
python3 -B automation/scripts/software-updates/status.py --as-of YYYY-MM-DD
```

The status helper makes no network requests, starts no package managers, writes no files, and runs no subprocesses. Use `--repo PATH` to select another workspace explicitly. JSON includes individual items, the optional APT stamp status, and a single `task_list` entry. Invalid or unavailable records yield exit 2. Report that uncertainty rather than inventing a baseline.

## Workspace-owned records

Keep schema version 1 in both JSON files. The policy's `cadences` maps chosen names to objects containing exactly one positive integer unit, `days` or `months`. Calendar months clamp to the destination month's final day. `aptup_item` is null until explicitly opted in, or the inventory ID that the stamp applies to.

The inventory's `items` maps stable IDs to the following fields:

- `host`, `name`, `method`, and `source` are single lines. Use the actual host's short hostname for APT stamp matching. Use `source` for an owning topic or official update reference. Store paths and references as data, never commands, secrets, or credentials.
- `cadence` names a configured cadence, or is null for reviews on request or a documented trigger.
- `last_review` and `last_upgrade` are ISO dates or null. Advance the review date after a verified update or verified finding that no applicable update exists. Advance the upgrade date only after verifying an actual change. `record` links to the latest evidence for those dates. Keep earlier evidence in dated history.
- `follow_up` is null or an object with `state`, `detail`, and `revisit_on`. Allowed states are `pending`, `transition`, `deferred`, `future`, and `unknown`. Only `deferred` takes a date, which reopens review when reached.

A new scheduled item with no evidence needs a first review. A failed, declined, or blocked update does not advance its review date. Record an explicit revisit date for a deferral. Verify actual versions and settings against native installations. Follow the owning topics and maintenance policy for approval and recovery constraints, and use the recovery procedures those topics link to.

## Optional APT completion marker

For a host that already uses an interactive Bash APT maintenance alias, append the following **inside its single-quoted definition**, after the last successful command:

```bash
&& (umask 077; mkdir -p -- "$HOME/.local/state/agents-software-updates" && touch -- "$HOME/.local/state/agents-software-updates/aptup-completed")
```

Preserve the host's existing APT sequence and confirmation behavior. If a command fails or is interrupted, the tail does not run. No stamp is created during adoption. The checker uses the newer of a valid observed stamp and the recorded review date, only for the configured item on its own host. It checks the stamp is an empty regular file owned by the current user and rejects future dates. A stamp does not claim that a package changed, clear explicit outstanding work, or certify reboot verification. Leave this integration disabled on other hosts unless the user selects it.

Test the definition with stubbed commands and an isolated home. Do not run APT transactions to verify the marker integration.
