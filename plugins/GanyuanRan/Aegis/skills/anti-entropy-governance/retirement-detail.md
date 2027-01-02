# Retirement Detail

Read on demand from `anti-entropy-governance`: for the full cards, a
compatibility exception, or a gap found after removal.

## Cards

```text
Anti-Entropy Declaration:
- Deletion Class:
- Old Path/Object:
- Invalid Responsibility / Authority:
- Legitimate Capability Remaining on Carrier:
- New Canonical Owner:
- Expected Preserved Behavior:
- Expected Retired Behavior:
- External Boundary Touched: no | yes
- Source-of-Truth Data Risk: none | possible | confirmed
- User Confirmation Required: no | yes

Retirement Decision:
- Path: delete-first | compat-exception | confirmation-first
- Why:
- Non-edits:

Verification Plan:
- Main-path check: the new canonical owner satisfies the intended behavior
- Lingering-reference check: the retired responsibility is no longer active
- Negative check: the retired trigger/path really stopped working
- Boundary check: no host/API/schema/persistence boundary broke
```

`User Confirmation Required: yes` stops the normal delete-first flow. For
external-unknown code fill it with `yes` unless the user already named the
concrete external risk, accepted its possible breakage, and authorized the exact
scope. Do not infer acceptance from awareness of external use or from your own
risk summary.

```text
Data Destruction Guard:
- Target Class:
- Exact Target(s):
- Environment:
- Why Irreversible:
- Backup / Rollback Note:
- Allowed Read-Only Next Steps:
- Blocked Destructive Steps:
- Confirmation Required: yes
- Status: awaiting scoped confirmation
```

## Compat Exception Gate

Retention is allowed only if all are true; otherwise do not retain compat:

- an external boundary is touched
- current active dependency evidence exists
- deletion would break a published or documented contract
- the current slice cannot complete owner repair or consumer migration
- an observation metric exists
- a retirement trigger exists

Report it as a `bounded compatibility exception`.

## Gap Taxonomy

Classify a gap found after deletion, then repair in this order:

| Gap type | Repair |
|---|---|
| `expected-retirement` | update tests, docs, or caller expectations |
| `missing-owner-logic` | fix the new canonical owner |
| `stale-internal-consumer` | migrate the internal consumer |
| `baseline-gap` | correct the requirement / spec / baseline first |
| `external-compat` | allow compat only through the gate above |
| `persistent-state-risk` | stop and ask for scoped confirmation; do not improvise a destructive repair |

```text
Gap Closure:
- Gap Found:
- Gap Type:
- Repair Action:
- Reintroduced Compat: no | yes
- If yes, External Dependency Evidence:
- Retirement Trigger:
```

## Common Mistakes

- treating missing dependency evidence as proof that deletion is safe across a
  proven external boundary
- adding a fallback before checking whether the gap belongs in the new owner
- confusing migration-file deletion with live database deletion, or
  source-of-truth cleanup with ordinary code retirement
- deleting a carrier because one authority on it was invalid while a separately
  evidenced legitimate role remains
- calling a task "cleaned up" when old logic still carries main-path behavior
