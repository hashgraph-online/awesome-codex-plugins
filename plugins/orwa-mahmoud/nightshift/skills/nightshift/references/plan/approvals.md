# Who proposed a plan, and who approved it

Read this when the owner says a plan is complete, or asks who approved one.

Each plan keeps a record beside it, written only through

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" plan-record --plan "<name>" --action proposed|approved|reviewed|decided
```

The line carries the owner's own name, as `ns person` prints it: the one they set, else Git's.
`--by "<name>"` records somebody else's. The command stamps the plan's current revision, so an approval names
exactly the content it reviewed, whatever edit records it later. `ns plan-record --plan "<name>"` prints the
plan's revision and every line, a line written without a name as `unknown`. A record gates nothing.

- When the owner says the plan is complete, record `proposed`. A solo owner
  approves their own plan directly: record `approved` too. Record neither on your own judgement: a plan
  nobody has called complete has no such line.
- In a team, approval is a review in Git: the proposer commits and pushes the plan, a teammate
  reviews it with their own agent and merges it or asks for changes. Record `approved` with
  `--by` and the name of whoever approved it, so the record shows who did.
- A plan changed after an approval shows a new revision in its record and its change in Git; say so when
  the revision about to start is not the one approved.
- Before relying on an approval (starting from it, or telling someone the plan is approved), run
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" verify` and report the approval's state as it prints it:
  verified, unsigned, unknown, invalid, revoked, disputed or stale. A signature says who signed, not
  that the plan is complete, and this copy knows only the revocations it has seen.
- When someone needs proof of a name on a record, check the commit that wrote that line and whether
  its signature verifies, and report what you find: an unsigned line may not be who it says.
- An owner who wants signed records turns on Sign what I do, or sets their key up with `ns keys` and signs
  with `ns sign`; `ns dispute` contests an action somebody recorded. Each says how with `--help`.
- When Sign what I do is on and the owner approves in a chat, record it as always: the command signs that
  you recorded it for them and prints one question. Write that question last, and wait. After a plain yes
  run `ns sign-ask --answered`, which signs it as them. Never write yes yourself.
- An owner may grant an agent's conversation a key for named actions, such as `plan.approved`. That
  agent signs those itself with `ns sign`; a refusal names what no grant covers, and only the owner
  widens it.
