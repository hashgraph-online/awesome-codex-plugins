# aops

**Automatically route coding tasks across multiple AI providers, models, and accounts.**

Give aops a brief and a working directory. It chooses an available login for the task, passes progress to the next eligible CLI when a worker stops, and records each attempt.

**[Explore a handoff in your browser](https://kapilnchauhan77.github.io/aops/)** · See what the next worker received after a quota limit, an expired login, or a timeout. These recordings use the real router and mock accounts.

[Run the experiment in Google Colab](https://colab.research.google.com/github/kapilnchauhan77/aops/blob/main/examples/agent-handoff.ipynb) or [read the notebook on GitHub](examples/agent-handoff.ipynb). Compare a quota failure with and without a task key, then resume a timed-out task. The notebook uses mock workers and needs no API keys.

| Goal | What aops does | What you control |
| --- | --- | --- |
| Keep work moving | Spreads concurrent runs across available accounts and skips those in cooldown. | Which accounts can run and how many tasks each can handle. |
| Resume interrupted work | Passes progress between accounts. [Save failed runs automatically](#save-progress-automatically-on-failed-writes) for selected write tasks. | Which tasks to retain and which Claude sessions can share notes. |
| Catch mistakes | Excludes the builder from review and requires an explicit verdict. | The acceptance criteria, tests, and changes the reviewer sees. |
| Control cost | Records retries, time, tokens, and available USD list prices. | Which model runs first for each task type and when to allow fallback. |

[Install aops](#install-aops) · [Try the offline demo](#try-the-offline-demo) · [Codex plugin](#codex-plugin) · [Claude Code plugin](#claude-code-plugin) · [Configure accounts](#configure-accounts) · [Resume work](#resume-after-an-account-switch) · [Review a change](#review-a-change) · [Find repeated failures](#find-repeated-failures) · [Compare costs](#compare-costs)

## Install aops

Use Python 3.10+ on macOS, Linux or WSL. If you have Git and [uv](https://docs.astral.sh/uv/), install the CLI in an isolated environment.

```sh
uv tool install git+https://github.com/kapilnchauhan77/aops.git@v0.5.0
aops init
```

If your shell cannot find `aops`, add the executable directory printed by uv to your `PATH`. You can also use the [standalone Python script](https://github.com/kapilnchauhan77/aops/releases/download/v0.5.0/aops). Verify it against the [release checksums](https://github.com/kapilnchauhan77/aops/releases/tag/v0.5.0), make it executable and put it on your `PATH`.

`aops init` creates two configuration files in `~/.agent-ops`. It leaves an existing pair alone and stops if one file is missing. Both providers and automatic discovery start disabled. [Choose your CLIs](#configure-accounts) when you're ready.

## Try the offline demo

You need Bash and Python 3.10+ on macOS, Linux, or WSL. The router uses the Python standard library. Once you have the checkout, the demo runs offline without API keys or agent subscriptions.

```sh
git clone https://github.com/kapilnchauhan77/aops.git
cd aops
bash examples/accounts.sh
```

The [account demo](examples/accounts.sh) sends the same task through the real router twice. Both providers and all three logins are local stand-ins.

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

## Resume after an account switch

Suppose Claude has edited the parser and its login expires before it runs the tests. The next account gets the original brief, the outcome of the previous attempt, and any progress note the worker saved. With a task key you supply, aops also checks which Git paths changed during a failed write attempt. The next worker can inspect those edits and run the tests.

[Write a handoff note for Codex or Claude Code](https://kapilnchauhan77.github.io/aops/handoff.html). Edit a real debugging example in your browser, then copy the note or download it for `aops checkpoint save`.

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

Try the [offline render test](examples/resume-render.py) from the repository root with Python 3.10+, `ffmpeg` and `ffprobe` on your path.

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
| Missing or conflicting review verdict | Ask for a single line containing `VERDICT: APPROVE` or `VERDICT: REQUEST_CHANGES`. aops rejects ambiguous verdicts. |


## Review a change

If Codex built the change, give another operator the original requirement and the diff. Run this from the target Git checkout with your requirement saved in `brief.txt`.

```sh
aops review --builder codex --task-file brief.txt --working-tree --cwd "$PWD" --json
```

After fallback, use the final `operator` from the run as the builder. Review excludes that operator and aliases pointing to the same executable. You can also pass `--diff-file`, `--git-range`, or `--artifact` instead of `--working-tree`.

Check **both** `ok` and `verdict`. A completed review can return `ok: true` with `REQUEST_CHANGES`. A missing verdict fails the attempt. Even with `APPROVE`, run the tests that establish correctness. Exit code 4 means no attempt completed successfully.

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

Repeat `--expect-file` for each file you want to check. A missing file or a mismatched hash stops the review before dispatch. The JSON `review_input` records the working directory, Git revision at the checkout root or for Git-based reviews, checked files and a hash of the supplied artifact text after any truncation. The hash excludes the brief and focus instructions. Keep that output private. These checks describe the inputs at the start. Files can change later, and the report cannot tell you which files the reviewer opened.

## Find repeated failures

```sh
aops usage --friction --days 2
aops usage --friction --days 2 --json
```

Find which tasks spent the most time on unsuccessful attempts. The report reads the local usage ledger and groups attempts by operator, task type and issue. A run can have several failed attempts and still get a usable response later. The same run can appear in multiple groups. Attempt times can overlap.

If reviews often return `invalid_verdict`, check for a conflicting output format in the brief. For `empty_reply`, check the CLI result before retrying. For recurring timeouts, split the task and [save a checkpoint](#resume-after-an-account-switch).

## Compare costs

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
