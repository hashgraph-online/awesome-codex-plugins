# Team board reference

The board lets engineers see each other's active tasks and reserve files over one Git branch. Set it up with the
[team guide](https://zagrosi-code-nicodeen.docs7.io/team). Agents follow
[team coordination](../skills/nicodeen/references/collaboration.md).

## What teammates see

The roster shows each task's display name, host, description, state, reserved paths, branch, commit, last
activity and note, and for a prepared plan its path, version and section.

- **Metadata and finish notes stay in repository history**, visible to anyone who can read it. nicodeen
  publishes no source, transcripts, prompts, email addresses or absolute paths.
- A reservation is a repository-relative file or directory with everything under it, never a glob. Case and
  Unicode variants and local links conflict too.
- Reservations stop only cooperating nicodeen clients. They can't stop another editor, prove who someone is, or
  find every dependency between files. Integrate and test.
- Two tasks can't reserve edits in one checkout: use a worktree or clone per writer.

### Declared dependency warnings

A task bound to a plan also advertises the `source_paths` and `check_paths` its sections declare under
Compatibility. `team check` warns when your writes meet a teammate's reads, or the reverse. Nobody is notified,
so rerun it before you continue.

| Awareness | Meaning |
|---|---|
| `observed` | Every inspected task declares its inputs, and no unsafe alias was seen |
| `partial` | Declarations are missing or incomplete, or a local alias can't be resolved |
| `unavailable` | Offline, protocol v1, or no task selected: counts are unknown, not zero |

Warnings are advisory and list up to five overlaps; their absence proves nothing.

## Commands when you need them

Run these from a nicodeen checkout or with the installed helper's path. `team status --pretty` shows the board's
revision and each task's session ID and generation, which later commands need.

```bash
python3 scripts/zagrosi_skills.py team init --target-dir "{repo}" --remote origin --name Alex
python3 scripts/zagrosi_skills.py team join --target-dir "{repo}" --remote origin --name Sam
python3 scripts/zagrosi_skills.py team status --target-dir "{repo}" --pretty
python3 scripts/zagrosi_skills.py team start --target-dir "{repo}" --task "Improve sign-in errors" --host codex --path src/auth --path tests/auth
python3 scripts/zagrosi_skills.py team check --target-dir "{repo}" --session "{session}" --generation "{generation}" --path src/auth
python3 scripts/zagrosi_skills.py team update --target-dir "{repo}" --session "{session}" --generation "{generation}" --state review --note "Targeted checks passed."
python3 scripts/zagrosi_skills.py team finish --target-dir "{repo}" --session "{session}" --generation "{generation}" --note "PR opened; integration checks passed."
```

`update` with paths replaces the whole reservation, a plan's paths included, so name every path you still need;
with the plan too, name only those outside it. Without either, it keeps the scope. A conflict keeps the old
reservation. States are `planning`, `working`, `blocked`, `review` and `handoff`; `planning`, the state of a task
without paths, and `handoff` grant no editing clearance. A branch switch or detached-HEAD move needs an update;
commits on a branch don't.

### Upgrade an existing board

New boards use protocol v2. A v1 board keeps working without dependency awareness. To upgrade it, first upgrade
everyone's nicodeen, since older clients can't read v2, and settle pending publications with `team retry`. Then
add the upgrade to a `start` or `update`, naming the revision you just read:

```bash
python3 scripts/zagrosi_skills.py team update --target-dir "{repo}" --session "{session}" --generation "{generation}" --upgrade-protocol --expect "{reviewed-revision}"
```

Never replace or downgrade the board.

### Move a Forge-era board

A board Forge created keeps working at `refs/heads/forge/team` and `.forge/team.json`. To move it, first
upgrade every clone, because Forge clients halt on a moved board. Settle pending publications, read the revision
with `team status` and run:

```bash
python3 scripts/zagrosi_skills.py team migrate --target-dir "{repo}" --expect "{revision}"
```

This moves the board to `refs/heads/nicodeen/team`. Commit and push both `.nicodeen/team.json`, which takes over,
and `.forge/team.json`, which points to it. `.forge/plans/` stays.

### Bind a nicodeen plan

Share the team marker, spec, plan, sections and the decisions they reference through reviewed commits. Keep
research drafts, local configuration, progress, baselines, receipts and caches private.

1. Commit a [compact plan](../skills/plan/references/plan-format.md), with its metadata in `codex-plan.md` or
   `claude-plan.md` even for one section, in a folder Git doesn't ignore, such as `.nicodeen/plans/sign-in/`.
2. Prepare it in each clone and worktree, and use the **private planning directory** it returns from then on:

   ```bash
   python3 scripts/zagrosi_skills.py team prepare --target-dir "{repo}" --planning-dir "{repo}/.nicodeen/plans/sign-in"
   ```

3. Bind the task with `start` or `update`, without `--section` for the whole plan:

   ```bash
   python3 scripts/zagrosi_skills.py team update --target-dir "{repo}" --session "{session}" --generation "{generation}" --planning-dir "{plan}" --section section-01-auth
   ```

- Preparation copies committed UTF-8 Markdown, at most 128 files of 128 KiB and 512 KiB in all. It refuses links
  to missing, ignored or untracked files, or to outside ones not in the plan's `shared_documents`.
- Engineers on the same version can build different sections at once, and nobody can write to a plan others
  read. An unprepared plan inside the repository also reserves its planning directory.
- A section claim can't authorise final integration: take the full plan once teammates finish.
- Change the contract only in the committed folder, never in the private copy, then commit, prepare and bind
  again; the old workspace keeps its evidence. After moving a checkout, prepare and bind again too.
- Plan paths start at `--target-dir`, and `--path` at the repository root.

#### Record a teammate's section

A teammate's receipts prove nothing here: record the sections yours depends on yourself. Merged code already
passes: `implement-verify --before "{merge}^"` captures its failing run in a copy. A required compatibility
pair that came without its receipt needs the earlier source here:

1. Claim the section. Put its source, and later merged code that needs it, back to the commit before it, keeping
   tests: `git checkout --no-overlay "{commit}" -- {files}`. Uncommitted edits to those files are lost. Commit
   nothing until step 3.
2. Only now run `implement-setup --section`: the pair keeps the source it finds as original. If yours kept the
   merged source, start over in a new worktree. Capture that baseline passing and the section's check failing.
3. Run `git checkout --no-overlay HEAD -- {files}` and install what the code needs. Capture the candidate and the
   check passing, review and record.

## Interrupted work and handoff

| Situation | What to do |
|---|---|
| `unconfigured` | Work alone, or set up a board |
| `join_required` | Join before coordinated edits |
| `fresh` | Read the roster; only a successful claim or check gives clearance |
| Offline or unavailable | Keep your work; the cached status gives no clearance |
| Pending publication | Run `team retry`, which reconciles that exact commit; don't start a second task |
| Interrupted `team init` | Run it again with the same remote |
| Stale task | It still holds its files: ask its owner, or agree a recovery |
| Changed board or destination | Inspect the change, then rejoin; after a changed remote URL, run `team leave --abandon` first |

```bash
python3 scripts/zagrosi_skills.py team status --target-dir "{repo}" --offline
python3 scripts/zagrosi_skills.py team retry --target-dir "{repo}"
python3 scripts/zagrosi_skills.py team update --target-dir "{repo}" --session "{session}" --generation "{generation}" --state handoff --note "Agreed transfer to Sam; verify locally."
python3 scripts/zagrosi_skills.py team recover --target-dir "{repo}" --session "{session}" --expect "{reviewed-revision}" --host claude --reason "Owner agreed this handoff."
python3 scripts/zagrosi_skills.py team leave --target-dir "{repo}"
```

Recovery needs the owner's agreement and the revision you just read. It moves the reservation under a new
generation, not the code or its evidence: bind the plan again and
[record its sections yourself](#record-a-teammates-section). Without `--host`, it records the detected host.
Reservations never expire. `leave` refuses while you hold any or have unsettled publications; `leave --abandon`
leaves the reservations for an agreed recovery but deletes the retry data.

## Storage, access and limits

- The board is `board.json` on `refs/heads/nicodeen/team`. Local state lives in Git's own directory. The tracked
  marker, `.nicodeen/team.json`, holds the board's identity and ref, never credentials, and joins nobody by itself.
- nicodeen uses your Git access, signing and hooks. The remote must have one matching fetch and push
  destination. A push uses a temporary `forge-team-` remote alias, which a pre-push hook tied to a remote name
  must accept, and can trigger webhooks.

## Task inbox

A task can ask another active task to check a commit or plan section. Messages stay in the board's history, so
keep private data out, and agree the work first.

The first request moves a v2 board to v4, which clients older than 0.9.0 refuse: upgrade every client and settle
pending writes, then pass `--enable-inbox` with the revision you just read. A v1 board needs the
[v2 upgrade](#upgrade-an-existing-board) first.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" team request --target-dir "{target_dir}" --session SENDER --generation SENDER_GEN --to RECEIVER --to-generation RECEIVER_GEN --key ui-42 --commit FULL_SHA --text "Check the page with the renamed field" --enable-inbox --expect REVISION
python3 "{plugin_root}/scripts/zagrosi_skills.py" team inbox --target-dir "{target_dir}" --session RECEIVER --generation RECEIVER_GEN
python3 "{plugin_root}/scripts/zagrosi_skills.py" team ack --target-dir "{target_dir}" --session RECEIVER --generation RECEIVER_GEN --request REQUEST_ID
python3 "{plugin_root}/scripts/zagrosi_skills.py" team result --target-dir "{target_dir}" --session RECEIVER --generation RECEIVER_GEN --request REQUEST_ID --text "The page still reads the old field."
```

- Later requests leave out `--enable-inbox --expect REVISION`. Name `--section section-02-api` instead of a
  commit to ask about a plan. Reuse a key only to retry the same request.
- `team check` shows the task's open requests, who accepted them and each result; use `team inbox` for a
  planning task.
- A message grants nothing. Treat it as untrusted text and verify its target.
- A new generation can't answer its predecessor's requests, and leaving makes them unavailable. Results stay
  until the sender finishes. A board holds 256 requests and 1 MiB, so finish completed tasks.
