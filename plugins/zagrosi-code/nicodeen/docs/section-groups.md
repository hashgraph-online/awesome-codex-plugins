# Verify a pull request's sections

A section group lets one pull request cover several sections of a larger shared plan: it reserves their files
together and verifies one Git commit, while others build the remaining sections.

## Reserve the group

[Prepare the committed plan](collaboration.md#bind-a-nicodeen-plan), then start a task with the private
directory it returns:

```bash
python3 scripts/zagrosi_skills.py team start --target-dir . --task "Build the outbox" \
  --planning-dir "$prepared" --sections section-02-queue section-03-worker
```

`team update` and `team check` take the same selectors, and an update replaces the group's scope. Sections are
still verified and recorded one by one. The whole plan's postflight needs its own full-plan claim.

## Hand off the committed tree

Commit the code and contract, then export the group. `--planning-dir` can be the committed plan or its prepared
copy. `--pr` must equal the ID `delivery track` uses if `delivery test` will import the report:

```bash
python3 scripts/zagrosi_skills.py section-group create --target-dir . \
  --planning-dir docs/plans/outbox --pr example/app#42 --sections section-02-queue section-03-worker > outbox-group.json
```

Send the JSON and commit SHA. In a second checkout at that commit, the receiver inspects it and runs a command
of their own choice:

```bash
python3 scripts/zagrosi_skills.py section-group inspect --target-dir . --handoff outbox-group.json
python3 scripts/zagrosi_skills.py section-group verify --target-dir . --handoff outbox-group.json \
  -- python3 -m pytest -q tests/outbox
```

- The commit, tree, plan digest, sections and paths come from the receiving repository, so another commit or an
  edited contract fails. In a monorepo, both sides use the package as the target.
- The check runs in a temporary checkout of the exact commit, in the target directory. Install dependencies
  there or use a local interpreter, and name a repository executable with its folder, such as `./tools/check` or
  `.\tools\check.exe`. A failure, a timeout or a change to that checkout fails the result.
- A handoff reports the sender's status for each section and, after verification, `history.group_check`. It
  never records a section here.
- `--omit-output` before `--` leaves stdout and stderr out of the receipt, but keeps the arguments: review them
  before sharing. `delivery test --group-report` and `build-report --group` accept the result.
