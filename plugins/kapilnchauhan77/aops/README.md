# aops

**Automatically route coding tasks across multiple AI providers, models, and accounts.**

Give aops a brief and a working directory. It chooses an available login for the task, passes progress to the next eligible CLI when a worker stops, and records each attempt.

**[Explore a handoff in your browser](https://kapilnchauhan77.github.io/aops/)** · See what the next worker received after a quota limit, an expired login, or a timeout. These recordings use the real router and mock accounts.

[Run the experiment in Google Colab](https://colab.research.google.com/github/kapilnchauhan77/aops/blob/main/examples/agent-handoff.ipynb) or [read the notebook on GitHub](examples/agent-handoff.ipynb). Compare a quota failure with and without a task key, then resume a timed-out task. The notebook uses mock workers and needs no API keys.

| Goal | What aops does | What you control |
| --- | --- | --- |
| Keep work moving | Spreads concurrent runs across available accounts and skips those in cooldown. | Which accounts can run and how many tasks each can handle. |
| Resume interrupted work | [Continue a Claude conversation](#continue-a-claude-code-conversation) or pass a progress note to the next worker. [Save failed runs automatically](#save-progress-automatically-on-failed-writes) for selected write tasks. | Which tasks to retain and which Claude sessions can share notes. |
| Catch mistakes | Excludes the builder from review and requires an explicit verdict. [Check batch results for missing IDs](#check-one-decision-per-id). | The acceptance criteria, tests, and changes the reviewer sees. |
| Limit retry time | [Compare retry limits](https://kapilnchauhan77.github.io/aops/friction.html#retry) to see which failures and recoveries it would skip. | How much time to allow for failed attempts before stopping retries. |
| Track costs | [Compare failed time and list prices by model](#compare-costs) or [explore a sample failure report](https://kapilnchauhan77.github.io/aops/friction.html). | Which models to try first and where to reduce repeat work. |

[Install aops](#install-aops) · [Try the offline demo](#try-the-offline-demo) · [Codex plugin](#codex-plugin) · [Claude Code plugin](#claude-code-plugin) · [Configure accounts](#configure-accounts) · [Resume work](#resume-after-an-account-switch) · [Review a change](#review-a-change) · [Find repeated failures](#find-repeated-failures) · [Compare costs](#compare-costs)

## Install aops

Use Python 3.10+ on macOS, Linux or WSL. If you have Git and [uv](https://docs.astral.sh/uv/), install the current main branch in an isolated environment. For a published build, use the [latest release](https://github.com/kapilnchauhan77/aops/releases/latest).

```sh
uv tool install git+https://github.com/kapilnchauhan77/aops.git@main
aops init
```

If your shell cannot find `aops`, add the executable directory printed by uv to your `PATH`. You can also use the [standalone Python script](https://github.com/kapilnchauhan77/aops/releases/latest/download/aops). Verify it against the [release checksums](https://github.com/kapilnchauhan77/aops/releases/latest), make it executable and put it on your `PATH`.

`aops init` creates two configuration files in `~/.agent-ops`. It leaves an existing pair alone and stops if one file is missing. Both providers and automatic discovery start disabled. [Choose your CLIs](#configure-accounts) when you're ready.

## Try the offline demo

You need Bash and Python 3.10+ on macOS, Linux, or WSL. The router uses the Python standard library. Once you have the checkout, the demo runs offline without API keys or agent subscriptions.

```sh
git clone https://github.com/kapilnchauhan77/aops.git
cd aops
bash examples/accounts.sh
```

The [account demo](examples/accounts.sh) sends the same task through the real router three times. Both providers and all three logins are local stand-ins.

```text
Run 1
  alpha-one  quota
  alpha-two  cannot (jq is unavailable)
  beta-one   ok
  Result: test_login, test_logout
Run 2
  alpha-one  skipped (quota cooldown)
  alpha-two  cannot (jq is unavailable)
  beta-one   ok
  Result: test_login, test_logout
Replay with --retry-budget 0
  Both runs would have stopped before beta-one succeeded.
Run 3 with --retry-budget 0
  alpha-two  cannot (jq is unavailable)
  Stopped after one failure. No call to beta-one.
```

**Why did the second run take one fewer attempt?** The first login hit its quota, so aops skipped it during cooldown. A missing tool calls for a different response. When the second login reports `CANNOT`, aops passes the task and the reason to the next CLI.

<details>
<summary>Try a single handoff and watch the terminal recording</summary>

```sh
bash examples/demo.sh
```

```text
first-mock: cannot
second-mock: ok
HELLO FROM AOPS
```

The demo runs the real router with two local mock operators. The first deliberately declines the task. The second checks that it received the reason before returning the answer. The script removes its temporary configuration and logs on exit.

[![Terminal recording of the offline handoff between two mock workers](docs/fallback-demo.gif)](https://youtu.be/xWbYDPRttZw)

[Watch the 52-second walkthrough](https://youtu.be/xWbYDPRttZw) · [Download the demos](https://github.com/kapilnchauhan77/aops/releases/tag/v0.1.0)

</details>

To reproduce the [browser examples](https://kapilnchauhan77.github.io/aops/), run `python3 examples/handoff.py` from this checkout. Add `--check` to compare all three runs with the published data.

## Configure accounts

An **operator** is a CLI such as Codex or Claude Code. An **account** selects a login for that CLI. A **route** lists the operators and models to try for a task type.

If you cloned the repository for the demo, run `export PATH="$PWD/bin:$PATH"` from the checkout root and then `aops init`. Skip this step if you already installed and initialized aops.

Sign in to the CLIs you want to use. Run only the enable commands for those CLIs, then check your setup.

```sh
aops operator enable codex
aops operator enable claude
aops health --quick
```

The quick check looks for the CLI executables without calling a model. For a second Codex login, point `CODEX_HOME` at a separate profile you've already authenticated. Replace the example path with yours.

```sh
aops account add codex work --env "CODEX_HOME=$HOME/.codex-work"
aops accounts
```

This adds a profile alongside the default login. For Claude Code, use `CLAUDE_CONFIG_DIR`. Only pool accounts authorized for the same work. If two profiles share a login, give them the same `account_key` under that operator in `operators.yaml` so they share a concurrency limit and cooldown.

<details>
<summary>Use a separate configuration or change discovery settings</summary>

To try the starter configuration without touching your existing one, run these commands in a fresh shell.

```sh
aops_config="$(mktemp -d)" &&
  export AOPS_HOME="$aops_config" &&
  aops init &&
  aops validate &&
  aops routes
```

Warnings about disabled routes are expected until you enable providers. The [starter configuration](examples/operators.yaml) uses `auto_discover: false`. Older configurations without this field retain automatic discovery. To prevent automatic discovery for a shell, set `AOPS_NO_DISCOVER=1`. To preview which local profiles aops can discover, run `aops discover --dry-run` and keep its output private.

</details>

## Run a task

The following examples can use your provider accounts. Start with a read-only lookup.

```sh
printf '%s\n' 'What license is this project released under?' |
  aops run --task-type quick-lookup --prompt-file - --cwd "$PWD" --max-wait 0 --json
```

The [starter routes](examples/routing.yaml) try Codex first for `quick-lookup` and `backend-build`, and Claude Code first for `code-review`. Edit `$AOPS_HOME/routing.yaml` to change the order. Run `aops validate` after edits.

Within an operator, aops prefers the account with the fewest active runs. Ties go to the least recently used login. If a provider reports a quota or authentication failure, aops puts that account in cooldown and tries another eligible account. A worker that replies `CANNOT: <reason>` sends the task to the next eligible operator.

**A route sets the order of preference.** After the listed steps, aops can try other enabled operators with suitable access. Use `--exclude` to rule out an operator. To restrict a run to one login, combine `--operator codex --account work --no-fallback`. Use `--max-wait 0` to skip waiting for capacity.

For write access, use `backend-build` with a task brief in a separate checkout. A failed attempt can leave edits that the next worker will see.

### When an account runs out of quota

Run `aops accounts` to see when each login becomes eligible again. If two profiles share an `account_key`, a quota limit applies to both.

For example, suppose Antigravity reports that an individual quota resets in 48 hours. A 30-minute cooldown would send more work to the same login too early. With aops 0.11.0 or later, the router waits at least 48 hours before picking that login automatically. Other eligible logins can take the task immediately. `--max-wait` still limits how long your command waits for capacity.

This applies to the `antigravity` operator when it exits with code 3 and provides one recognized `AGY_ERROR` record for an individual quota with a reset within seven days. aops keeps the longer of that delay and your configured cooldown. Unrecognized notices use the configured wait. An explicit `--account` on a regular run can override the cooldown on its first attempt.

## Resume after an account switch

Suppose Claude has edited the parser and its login expires before it runs the tests. The next account gets the original brief, the outcome of the previous attempt, and any progress note the worker saved. With a task key you supply, aops also checks which Git paths changed during a failed write attempt. The next worker can inspect those edits and run the tests.

[Write a handoff note for Codex or Claude Code](https://kapilnchauhan77.github.io/aops/handoff.html). Edit a real debugging example in your browser, then copy the note or download it for `aops checkpoint save`.

### Continue a Claude Code conversation

Use `--claude-session` when you have the original [Claude Code session ID](https://code.claude.com/docs/en/cli-reference) and want to send a new message in that conversation. Use `--task-key` and `--resume` for an interrupted aops task, including work that may move to another provider.

Suppose Claude edited a parser, then you switched profiles. To ask which tests are still missing, run this from the original project with Claude Code 2.1.341 or later. Replace the example UUID with yours.

```sh
printf '%s\n' 'Which parser cases are still untested? Read the tests without editing them.' > follow-up.txt
aops run --claude-session 123e4567-e89b-42d3-a456-426614174000 \
  --task-type quick-lookup --cwd "$PWD" --prompt-file follow-up.txt --json
```

The starter Claude configuration uses JSON without `--verbose`. If you use streaming output, set the CLI flags to `--output-format stream-json --verbose` and the aops output format to `jsonl`.

**Choose who can receive the conversation.** Only use this option when the selected accounts may access its history. Add `--account NAME` to limit the follow-up to one registered Claude profile. Otherwise aops can choose among enabled profiles that share the same saved conversation. It asks Claude Code to resume with `--allow-account-switch`. It does not copy transcripts between profiles or send the request to another provider.

aops checks the saved session ID and working directory before starting Claude. Missing history, conflicting copies, and an unverified project stop the run. Keep the original chat idle while sending the follow-up. Two aops runs using the same `AOPS_HOME` cannot claim the same session at once. A separate Claude process is outside that lock.

**If the command times out, check the conversation and any side effects before retrying.** aops sends the message once. It requires a successful receipt for that session before reporting success. A missing receipt can mean the action already happened.

### Routed work

Give long tasks a unique key. Keep the brief so you can supply it again.

```sh
aops run --task-type backend-build --task-key parser-fix \
  --prompt-file brief.txt --cwd "$PWD" --json
```

Retries within the same run happen automatically while eligible accounts remain. If the entire run stops, inspect the checkpoint and the workspace before resuming.

```sh
aops checkpoint list
aops checkpoint show parser-fix
git status --short
aops run --task-type backend-build --task-key parser-fix \
  --prompt-file brief.txt --cwd "$PWD" --resume --json
```

Resume requires an unfinished task with the same key, workspace, task type, access mode, and brief. Check the branch and any external actions yourself. A checkpoint cannot undo an edit or tell you whether a deployment finished. Run `aops checkpoint clear parser-fix` when you no longer need the record.

### Save progress automatically on failed writes

[Watch a timed-out render resume](https://youtu.be/N0jH0xp193w) or try the [offline test](examples/resume-render.py). Run it from the repository root with Python 3.10+, `ffmpeg` and `ffprobe` on your path.

```bash
python3 examples/resume-render.py
```

A local script plays both workers. The first renders a clip, saves its SHA256 in a note and times out after four seconds. The second checks that hash before rendering the next clip. The test compares the first file's hash and modification time before and after resume, then decodes both clips. It uses a temporary workspace and needs no model accounts.

A long job can time out before you realize you needed a task key. In `$AOPS_HOME/routing.yaml`, add `auto_checkpoint: true` under the write task you want to protect. Keep your existing route. For example, this is the starter build route with automatic checkpoints enabled.

```yaml
task_types:
  backend-build:
    access: write
    auto_checkpoint: true
    route:
      - operator: codex
        model: default
      - operator: claude
        model: sonnet
```

Run `aops validate`. Start the task as usual, keeping a copy of the brief. If a worker starts and the run fails, use the generated `checkpoint_key` from the JSON output or look it up with `aops checkpoint list` in the same directory.

```sh
aops checkpoint list
# Replace the example value with the exact key from the failed run.
key=auto-REPLACE_ME
aops checkpoint show "$key"
# Check any edits and external actions before you resume.
aops run --task-type backend-build --task-key "$key" --resume \
  --prompt-file brief.txt --cwd "$PWD" --json
```

Automatic checkpoints keep the worker's latest note if it wrote one, recent attempt history and a hash that identifies the brief and task settings. They skip Git path collection. Workers may include paths in their notes. A successful run clears its automatic checkpoint. Use your own `--task-key` to keep the record after success and collect Git path hints on failed writes.

This setting is off by default. It does not apply to read tasks, raw prompts or reviews. Resuming still requires your action. A saved note can be stale, so verify completed work before repeating a step.

### Check how old a note is

Run `aops checkpoint show parser-fix` to compare `note_updated_at` with `recorded_at` on each of the last six attempts. Both use UTC. The next worker sees these times too. For example, if a worker saved a note at 10:05 and a later attempt timed out at 10:20 without writing a note, the note still says 10:05. Check what changed in the meantime.

For routed work, the note time comes from the progress file’s modification time. For interactive sessions, it comes from `aops checkpoint save`. A missing time in an older checkpoint means the age is unknown. A timestamp alone cannot verify the work.

Without a key, progress travels only between attempts in that run. Write workers can leave a note of up to 4,096 UTF-8 bytes in `$AOPS_CHECKPOINT_FILE`. A sandbox may prevent that write, or a worker may stop before saving. File paths are hints and can include concurrent edits. Raw prompts and independent reviews skip checkpoints.

### Codex plugin

Install the [aops marketplace](.claude-plugin/marketplace.json) from GitHub. The same repository supports Codex and Claude Code. These commands were tested with Codex CLI 0.175.0.

```sh
codex plugin marketplace add kapilnchauhan77/aops
codex plugin add aops@aops-tools
codex plugin list
```

Start a new Codex session in a trusted project. Open `/hooks` and [review the commands](https://learn.chatgpt.com/docs/hooks) before trusting the [aops hooks](hooks/hooks.json). For routing and manual notes, [install the CLI](#install-aops) on your path. [Configure accounts](#configure-accounts) before asking Codex to use the distribute skill.

#### Continue a Codex patch in Claude Code

Install the [Claude Code plugin](#claude-code-plugin) in the same project. Both sessions need enabled hooks, a shared private `AOPS_HOME` and the same task key. Use a fresh key for each unrelated task.

```sh
# In the project directory, start Codex and make your edit.
AOPS_CHECKPOINT_KEY=parser-fix codex

# After leaving Codex, save a note describing the actual work.
printf '%s\n' 'Moved the parser. Check the imports and run tests next.' |
  aops checkpoint save parser-fix
aops checkpoint show parser-fix

# Start Claude Code from the same directory.
AOPS_CHECKPOINT_KEY=parser-fix claude
```

The [Codex hook](https://learn.chatgpt.com/docs/hooks#posttooluse) reads file headers from `apply_patch`, including both paths of a move. It saves relative path hints, omitting patch bodies. Edits through shell commands are outside its scope. Verify the current diff before continuing. The next session can see the saved note and paths, so keep sensitive details out of notes.

### Claude Code plugin

The plugin bundles the CLI, the [distribute skill](skills/distribute/SKILL.md) and two checkpoint hooks. It runs in Claude Code on macOS, Linux or WSL with Python 3.10+. The bundled executable makes it incompatible with claude.ai.

From a trusted project, install it for your local checkout. Repeat for each profile with its own Claude configuration.

```sh
claude plugin marketplace add kapilnchauhan77/aops --scope local
claude plugin install aops@aops-tools --scope local
```

For checkpoint hooks alone, start a fresh session with a [task key](#claude-code-in-orca). The plugin provides `aops` inside Claude Code. To set up routing from your terminal, [install and initialize the CLI](#install-aops), then [configure accounts](#configure-accounts). Use `/aops:distribute` in Claude Code to route a task or request independent review.

### Claude Code in Orca

Use the plugin above **or** merge the [example hooks](examples/claude-checkpoints.json) into a trusted project's `.claude/settings.local.json`. Manual hooks require `aops` on your path. Keep unrelated hooks.

Give both profiles the same project directory and private `AOPS_HOME`. Set `AOPS_CHECKPOINT_KEY` only for sessions you want to connect. For example, start Claude from each profile's shell with the same key.

```sh
AOPS_CHECKPOINT_KEY=release-notes claude
```

The [Claude Code hooks](https://code.claude.com/docs/en/hooks) record relative paths after supported edits. At session start, aops provides the saved paths and note and asks Claude to update the note at milestones. Use a different key for every unrelated thread. Without a key, the hooks skip checkpointing.

If Orca switches accounts inside an existing session, the startup hook may never run. You can save a note before switching and read it from the next profile, even with hooks disabled.

```sh
printf '%s\n' 'Draft saved in CHANGELOG.md. Next check the links.' |
  aops checkpoint save release-notes
aops checkpoint show release-notes
```

Keyed records live under `$AOPS_HOME/checkpoints/`. They store selected progress and, for routed tasks, a hash of the brief and task settings. aops does not import chat transcripts or restore a running process. Keep sensitive data out of notes. Any eligible provider for the task may see them.

### When a run stops

| Symptom | What to do |
| --- | --- |
| Quota reached or Claude login expired | aops puts that account on cooldown and tries another eligible login. Sign in again on the affected profile if authentication expired. |
| Claude cannot reach its API | Check network connectivity and service availability. Changing logins alone may leave the problem in place. |
| Empty reply | Run the CLI directly to check its output. Inspect the checkpoint before retrying. |
| Timeout or interruption | Look at the last saved milestone. For a large task, split the remaining work or set a longer `--timeout` in seconds per attempt. |
| Timeout with output | A worker returned text but aops could not confirm completion. Inspect the workspace and any external actions before retrying. Look for `timeout_with_output: true` in the attempt or saved history. |
| Missing or conflicting review verdict | Use a single `VERDICT: APPROVE` or `VERDICT: REQUEST_CHANGES` line for text reviews. Claude Code also supports [structured verdicts](#get-a-structured-verdict-from-claude-code). |


## Review a change

If Codex built the change, give another operator the original requirement and the diff. Run this from the target Git checkout with your requirement saved in `brief.txt`.

```sh
aops review --builder codex --task-file brief.txt --working-tree --cwd "$PWD" --json
```

After fallback, use the final `operator` from the run as the builder. Review excludes that operator and aliases pointing to the same executable. You can also pass `--diff-file`, `--git-range`, or `--artifact` instead of `--working-tree`.

Check **both** `ok` and `verdict`. A completed review can return `ok: true` with `REQUEST_CHANGES`. A missing verdict fails the attempt. Even with `APPROVE`, run the tests that establish correctness. Exit code 4 means no attempt completed successfully.

### Review customer outcomes

Ask what the customer should be able to do and how they will know it worked. For example, a customer who leaves during a ticket submission should see the ticket number when they return, without submitting twice.

Starting with v0.12.0, the standalone CLI includes seven checks for software work. It adds them to `frontend-build`, `backend-build`, `ui-check`, `code-review` and independent review prompts. Raw prompts bypass these additions. Skip the checks for other deliverables.

| Round | What to check |
| --- | --- |
| R1 | A1 defines observable success and recovery. A2 asks a different operator to challenge assumptions using the requirement and evidence, without the builder's reasoning. |
| R2 | A3 follows interruptions, retries, concurrent events and session changes. A4 checks what customers see and can safely do after each API outcome. |
| R3 | A5 challenges what regression tests assert. A6 exercises public interfaces and real integrations where authorized. A7 separates verified, simulated and untested paths in the release report. |

```sh
aops review --builder codex --round R1 --task-file brief.txt --working-tree --cwd "$PWD" --json
```

Each call requests one independent review. Omit `--round` for a general review. For a release, the caller runs R1, R2 and R3 in order with the current changes and evidence. Limit fixes to two cycles and report any unresolved risks. The flag selects a focus. It does not schedule later rounds, enforce a counter or publish a release.

### Get a structured verdict from Claude Code

A reviewer can describe a bug in detail and still omit the verdict line. If you see `invalid_verdict` or `empty_reply` in your [failure report](#find-repeated-failures), you can ask Claude Code for a [structured response](https://code.claude.com/docs/en/headless#get-structured-output).

Check that `claude --help` lists `--json-schema`. In `operators.yaml`, add `review_schema: claude` to your Claude operator's existing `output` block. Keep its other settings, including the token fields. The relevant lines look like this.

```yaml
    output:
      format: json
      review_schema: claude
```

Run `aops validate` and use `aops review` as usual. The operator must already invoke Claude with `--output-format json`. Let aops supply the schema. Other task types and operators keep their current format.

aops checks the decision and each finding. A valid structured review can have an empty text reply. A missing structured decision, a conflicting verdict line, or an approval with a major or critical finding fails that attempt. The next eligible reviewer can still try. The CLI and JSON output keep the same `APPROVE` and `REQUEST_CHANGES` values.

### Keep build reminders out of read-only reviews

A reviewer can start in the same checkout as a writer. A hook that scans the whole checkout may ask the reviewer to deploy the writer's changes. I saw that reminder replace a review verdict.

aops gives each worker `AOPS_RUN_ID`, `AOPS_OPERATOR`, `AOPS_ROLE` and `AOPS_ACCESS`. If you own a hook that only reminds writers about build steps, put this check before it scans the checkout or records a reminder.

```sh
if [ -n "${AOPS_RUN_ID:-}" ] && [ "${AOPS_ROLE:-}" = review ] && [ "${AOPS_ACCESS:-}" = read ]; then
  exit 0
fi
```

This leaves the reminder active for writers and interactive sessions. These values describe how the task was routed. Anyone who starts a process can set environment variables, so keep permission checks and security controls independent of them.

### Check the review inputs

A reviewer once [rejected a live feature](examples/review-cost.md) because we sent it an old checkout. To catch the wrong revision before a model call, take the commit ID from a trusted source, such as your deployment record. Set `--cwd` to the checkout root and pass the full ID to `--expect-head`. A matching commit can still have local edits.

For an exported directory without Git, compare the files that matter. In this example, run the commands from the source clone. Set `REVIEW_DIR` to the exported directory and provide the brief and diff in the current directory.

```sh
(
  set -eu
  : "${REVIEW_DIR:?Set REVIEW_DIR to your export}"
  digest=$(python3 -c 'import hashlib, subprocess
data = subprocess.check_output(["git", "show", "7f1af00:docs/handoff.html"])
print(hashlib.sha256(data).hexdigest())')
  aops review --builder codex --cwd "$REVIEW_DIR" --task-file brief.txt \
    --diff-file change.diff --expect-file "docs/handoff.html=$digest" --json
)
```

Repeat `--expect-file` for each file you want to check. A missing file or a mismatched hash stops the review before dispatch. The JSON `review_input` records the working directory, Git revision at the checkout root or for Git-based reviews, checked files and a hash of the supplied artifact text after any truncation. The hash excludes the brief and focus instructions. Keep that output private. The receipt describes the starting inputs. It cannot tell you which files the reviewer opened.

### Catch a stale file elsewhere in an export

[Watch a 40-second example](https://youtube.com/shorts/w-0xxFnsaik) showing how one line of CSS hid a download link.

Checking `handoff.html` alone missed an outdated `handoff.css` in our test. For a whole folder, create a manifest from a trusted export. Keep the manifest outside both folders. Compare it with the copy the reviewer will use.

```sh
aops manifest --cwd ./trusted-export > expected.json
aops review --builder codex --cwd ./review-copy --expect-manifest expected.json \
  --task-file brief.txt --diff-file change.diff --json
```

The first command works offline without a configured operator. It lists each relative file path and the SHA256 of its bytes, including hidden files. Use a dedicated export that contains only material you intend the reviewer to see. Keep the manifest private. A copy made from the wrong source can match itself.

A missing, added, renamed or modified file stops the review before a model call. The error gives counts. To locate differences locally, run `aops manifest --cwd ./review-copy > actual.json` and compare the two JSON files. On a match, `review_input.manifest` records the file count and SHA256 of the sorted, compact JSON with its final newline. The check does not add the listing to the prompt.

Both folders must be static exports without `.git`, symlinks or special files. File modes and empty directories are outside the comparison. Use Git checks separately. Keep the copy read-only while the review runs. The check runs once at the start, so it cannot catch later edits or tell you which files the reviewer opened.

### What if a file changes during review?

Suppose the reviewer sees a visible button. You edit the stylesheet while the review runs, and the button disappears. The reviewer could still approve the earlier version.

With aops 0.12.1 or later, use `--expect-file` for that stylesheet or `--expect-manifest` for the export. aops checks the inputs again before accepting the verdict. If the inputs changed or aops cannot verify them, it stops without sending the same review to another worker. It keeps the attempt time and any reported list price.

A mismatch at the initial check exits with code `2` before a reviewer runs. If an input check fails during the run, the command exits with code `4`. The JSON returns `ok: false`, `outcome: "inputs_changed"` and `verdict: null`. The command leaves `--out` untouched, so an older file may still exist. Check the exit code before reading it. Confirm which version you intend to review, refresh the expected hashes from that trusted source and run the review again.

Each check covers only the inputs you specify. `--expect-head` checks the commit and can miss local edits. Changes that are undone between checks can go undetected. Use an isolated checkout or export when other processes are editing the same files.

## Check one decision per ID

A worker can return three rows for three test cases and still skip a case. Here `T02` appears twice and `T03` is missing. Run this example in an empty directory. It uses no provider account.

```sh
printf 'id\nT01\nT02\nT03\n' > cases.csv
printf 'id,decision\nT01,pass\nT02,review\nT02,pass\n' > results.csv
aops coverage --expected cases.csv --results results.csv \
  --allow pass --allow review --show-ids
```

The check exits with `1`. Only `T01` has one valid decision. Ask the worker to resolve the duplicate and fill the gap, then run the check again.

```sh
printf 'id,decision\nT01,pass\nT02,review\nT03,pass\n' > results.csv
aops coverage --expected cases.csv --results results.csv \
  --allow pass --allow review --json
```

Exit `0` means every expected ID has exactly one allowed decision and there are no extra rows. Exit `2` means the command could not read or validate the input. Use the original ID list as the reference. Coverage alone cannot tell you whether the decisions are correct.

The command reads UTF-8 CSV files locally. Each field can hold up to 8,388,608 characters. Use `--id-column` for the ID header in both files and `--decision-column` for the results header. It trims surrounding whitespace and treats IDs as case-sensitive text, so `001` and `1` stay distinct. Without `--allow`, any nonblank decision counts. Reports show counts by default. Use `--show-ids` only where it is safe to print identifiers.

## Find repeated failures

[Try the interactive report](https://kapilnchauhan77.github.io/aops/friction.html) with sample data. Groups start with the most time spent on failed attempts. You can also sort by reported cost or by how many runs lacked a later `ok` result.

```sh
aops usage --friction --days 2
aops usage --friction --days 2 --json > failures.json
```

To inspect your own summary, run the commands with aops 0.6.0 or later. Choose **Open report** and select `failures.json`. The page reads it in memory and never uploads or saves it. For offline use, open [docs/friction.html](docs/friction.html) from a local clone. Keep the raw ledger private.

Find which tasks spent the most time on unsuccessful attempts. The report reads the local usage ledger and groups attempts by operator, task type and issue. A run can have several failed attempts and still get a usable response later. The same run can appear in multiple groups. Attempt times can overlap.

Each group shows how many failed attempts reported a USD list price. With two receipts for three attempts, the subtotal covers only those two. JSON reports the count in `list_cost_reported_attempts` and the subtotal in `reported_list_cost_usd`. The subtotal is `null` without receipts. The full `total_list_cost_usd` stays `null` until every attempt in the group has a price. Your provider's bill can differ.

For repeated review failures, check the brief for competing output instructions or [try structured verdicts](#get-a-structured-verdict-from-claude-code). For recurring timeouts, split the task and [save a checkpoint](#resume-after-an-account-switch).

## Limit time spent on failed attempts

[Try the comparison in your browser](https://kapilnchauhan77.github.io/aops/friction.html#retry). In the sample, a video task times out after 40 minutes. The next attempt takes another 10 minutes and fails. The third returns an answer. A 40-minute limit would skip both the second timeout and the answer.

To see which retries paid off on your machine, replay the past week with aops 0.10.0 or later.

```sh
aops usage --days 7 --retry-budget 40m
```

This reads your local ledger without contacting a provider. For each task type it shows how much time went to **later failed attempts** and how many runs **later succeeded**. A lower limit can reduce both. The report counts worker time, so parallel runs can overlap. Elapsed savings also depend on capacity waits and the work you have to repeat when a run stops early. It skips histories with missing or inconsistent attempt numbers and reports how many it excluded. The ledger has no end marker. An active run can still recover, and an interrupted run can end with a partial history.

To apply a limit to one run, use the same flag with `run` or `review`.

```sh
aops run --task-type backend-build --prompt-file task.txt --cwd "$PWD" \
  --task-key parser-fix --timeout 1800 --retry-budget 40m --max-wait 0 --json
```

Suppose the first attempt fails after 25 minutes. The next fails after 20 minutes. aops stops there because the failures took 45 minutes in total. If the second attempt had succeeded, you would have received its answer.

| Option | What it controls |
| --- | --- |
| `--timeout 1800` | Gives each attempt up to 1,800 seconds to finish. |
| `--retry-budget 40m` | Checks the total after each failure, including quota and login errors. Once it reaches 40 minutes, aops starts no further attempts or capacity waits. |
| `--max-wait 0` | Skips waiting when every eligible account is busy or cooling down. |

Omit `--retry-budget` to keep normal routing. Set it to `0` to stop after the first failure. It never cuts off an attempt in progress. The JSON response includes `failed_attempt_seconds`, `retry_budget_seconds` and `retry_budget_reached` when you set a limit.

A stopped run exits with code 4. Check the last attempt and any external actions. If `resume_available` is true, use the same brief and project with `--task-key` and `--resume`. Each invocation starts a fresh budget. A [Claude conversation follow-up](#continue-a-claude-code-conversation) still gets at most one send.

## Compare costs

Start with the models that spent the most time on failed attempts. These commands in aops 0.11.0 or later read your local history without calling a provider.

```sh
aops usage --days 2 --by-model
aops usage --days 2 --by-model --json
```

Each row combines tasks and reviews for one operator and routed model. A run that retries twice contributes three attempts. Worker times can overlap. The reported cost for all attempts already includes failures.

If two of three failed attempts report $0.02 and $0.08, their subtotal is $0.10. The third attempt has no receipt, so the full failed cost stays unknown. In JSON, use `failed_reported_list_cost_usd` for the subtotal and `failed_total_list_cost_usd` for the full amount. Check `failed_priced_attempts` against `failed_attempts`.

A reported price of $0 counts as a receipt. With no failed attempts, the failed cost is $0 and the failed subtotal is `null` because there are no receipts to add. Check the attempt count first.

For a breakdown by task type, omit `--by-model`.

```sh
aops usage --days 7 --json
```

Usage groups attempts by operator, routed model, and task type. For a single run, read `attempts` in the JSON response. It includes failed attempts as well as the successful one. `elapsed_s` includes time waiting for capacity.

| Field | Meaning |
| --- | --- |
| `list_cost_usd` | The provider's reported list price for one attempt, when available. |
| `list_cost_reported_attempts` | How many attempts supplied a price. |
| `total_list_cost_usd` | The sum when every attempt has a price. A missing price makes the total `null`. |

A missing price is **unknown**, never zero. List prices can differ from your bill. aops follows your route order without comparing live prices.

Compare **cost per verified result**. Try a cheaper model first for routine lookups, then compare both routes on the same tasks with the same acceptance checks. Include retries and reviews. For example, a $0.02 failed attempt followed by a $0.08 success costs $0.10 before review. A model that gets it right on the first try for $0.07 would cost less.

[How an outdated test directory led to a second review](examples/review-cost.md). The two reviews took 67 seconds and reported $1.52 in list prices. The example includes a local Git check that would have caught the mismatch.

## Permissions and privacy

Only send work that every eligible provider may receive. Keep credentials in the CLI's login store or use a private `env_file` for an account. Keep your registry, logs, and ledger out of version control.

<details>
<summary>What can each CLI read or change?</summary>

The starter configuration asks Codex for its `read-only` sandbox and limits Claude Code to `Read`, `Glob`, and `Grep` for read tasks. For writes, it requests Codex's `workspace-write` or Claude Code's `acceptEdits` mode. The CLI enforces these controls. A prompt alone cannot restrict file access.

For generic adapters, verify the read restrictions before routing sensitive tasks. Explicit routes and operator pins can launch an adapter without read flags or a guard. The optional macOS `invoke.read_guard: sandbox-exec` blocks writes within the working directory and Git root, subject to `read_guard_allow` exceptions. Other paths remain outside that protection.

aops writes state even for read tasks. `$AOPS_HOME/logs/` contains per-attempt output and metadata. `$AOPS_HOME/ledger.jsonl` contains account labels, working paths, usage, and outcomes. Redaction can miss sensitive text in logs, answers, and `--out` files. Providers can also retain their own records.

</details>

## Use aops from a coding agent

For the skill alone, install the [distribute skill](skills/distribute/SKILL.md) with the Skills CLI. Skip this if you installed the [Codex plugin](#codex-plugin) or [Claude Code plugin](#claude-code-plugin).

```sh
npx skills add https://github.com/kapilnchauhan77/aops --skill distribute
```

<details>
<summary>Install the skill manually</summary>

From the checkout root, copy the skill into a new directory. For Claude Code, use `$HOME/.claude/skills/distribute` instead.

```sh
skill_dir="$HOME/.agents/skills/distribute"
mkdir -p "${skill_dir%/*}" &&
  mkdir "$skill_dir" &&
  cp skills/distribute/SKILL.md "$skill_dir/"
```

</details>

Start an agent session with `aops` on `PATH` and the configured `AOPS_HOME` in its environment. Ask it to use the [distribute skill](skills/distribute/SKILL.md) for routing or independent review.

## Contributing

To report a routing problem, include your operating system, operator CLI version, and a minimal example with private data removed. For a new adapter, show its invocation, how it signals failure, and one reproducible run. [Open an issue](https://github.com/kapilnchauhan77/aops/issues).

## License

[MIT](LICENSE)
