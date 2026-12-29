# AOPS

**The last skill you’ll ever need?** That’s the goal. AOPS learns the steps you keep repeating, asks once and carries the ones you approve into your next task.

Say you check the mobile checkout after every frontend change. AOPS can notice that pattern and offer to run your Playwright test when the component changes. If a review misses a bug, AOPS helps you compare what the reviewer saw with what broke, prove the failure with a test and keep the fix covered.

| What you want | How AOPS helps |
| --- | --- |
| Catch mistakes before review | [Inspect your repo](#check-a-repository-before-the-first-change) for languages, test frameworks and configured linters. Approve a setup once. A failing check stops the review before it spends model tokens. |
| Spend less time repeating yourself | [Teach AOPS a follow-up](#learn-from-repeated-work-and-review-misses). Local scripts handle repeatable checks. The current agent handles judgment, such as when to include a worked example. |
| Stop the same bug coming back | [Turn a missed bug into a regression test](#when-a-bug-escapes-review). Reproduce it, fix it and rerun the same test on relevant changes. |
| Know what actually helped | [Inspect your local report](#measure-what-helped) for timings, failures, recoveries and your own feedback. Pause noisy rules. |

**Start in one repo.** [Install AOPS](#install-aops), then run `aops setup` to see what it found. Use `aops learn enable` when you want it to learn there. Both features are optional. A check covers the behavior it exercises. It cannot guarantee bug-free code.

[![HOL Guard](https://hol.org/api/registry/badges/plugin?slug=kapil-chauhan%2Faops&metric=release&format=svg)](https://hol.org/registry/plugins/kapil-chauhan%2Faops?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=kapil-chauhan%2Faops&ref=plugin-author-65d535aa)

**AOPS routes work across accounts and models in Codex, Claude Code and Antigravity. A different operator reviews what changed.** Set the order once. AOPS skips accounts in cooldown, preserves progress and tracks reported costs.

**[Review only what changed](#review-only-the-delta).** On one five-file change, six regression tests failed. With `--quick`, AOPS stopped in **1.74 seconds** before calling a model. The same change took 26.07 seconds with the reviewer and tests running together. Both runs blocked approval. [See the timings, costs and timeout cases](verify/README.md#four-second-review-target).

**Would your cart accept an order for zero apples?** [Run the example in Google Colab](https://colab.research.google.com/github/kapilnchauhan77/aops/blob/main/examples/quick-review.ipynb), [watch the 65-second walkthrough](https://youtu.be/3C3me8gv2P8) or [see the test results on GitHub](examples/quick-review.ipynb). The notebook adds one equals sign. AOPS catches the bug before it calls a model. You need no API keys.

New code still needs an independent reviewer. The default budget is 55 seconds. In an [84-file trial](verify/README.md#timing-and-proof-scope), four parallel calls found all six planted defects in **38.88 seconds**. We haven't classified the eight other findings. A timeout preserves the work and leaves the review incomplete.

Suppose Claude Code edits a parser and hits its quota before running the tests. If Codex is next, it gets the brief, the reason Claude stopped and any saved progress note. With a task key, aops also checks which Git paths changed during the failed write attempt. Codex can inspect the edit and run the tests.

[Explore a simulated handoff](https://kapilnchauhan77.github.io/aops/) · [Try the offline demo](#try-the-offline-demo) · [Install aops](#install-aops) · [Compare retry limits](https://kapilnchauhan77.github.io/aops/friction.html#retry) · [Compare costs](#compare-costs)

## Try the offline demo

Run the real router in a temporary directory with two simulated accounts. You need Git and [uv](https://docs.astral.sh/uv/) on macOS, Linux or WSL. The first download needs internet access. The demo needs no API keys or provider accounts.

```sh
uvx --isolated --from git+https://github.com/kapilnchauhan77/aops.git@main aops demo
```

```text
aops demo uses two simulated local accounts.
Task: Add 8, 13, and 5.
Alpha saved 8 + 13 = 21, then hit its quota.
Beta verified the subtotal and finished with 21 + 5 = 26.
```

How do you know Beta read the note? Alpha saves a unique marker alongside the subtotal. The demo fails if Beta returns 26 without that marker.

If `aops --help` lists `demo`, run `aops demo` directly, even before `aops init`. Older installations such as v0.14.0 lack this command. Use the `uvx` command above to try it without replacing your installation.

<details>
<summary>Run more offline examples from a Git checkout</summary>

These examples need Bash and Python 3.10+ on macOS, Linux, or WSL. Once you have the checkout, the scripts run offline without API keys or agent subscriptions. The router uses the Python standard library.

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

On the second run, aops skips the login that hit its quota because it is still in cooldown. When a worker reports `CANNOT` because a tool is missing, aops passes the task and the reason to the next CLI.

For a shorter example, run the two-worker demo.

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

[Watch the 52-second walkthrough](https://youtu.be/xWbYDPRttZw) · [Browse the AOPS demo playlist](https://www.youtube.com/playlist?list=PLL-iLTRmU8ck) · [Download the original demo videos](https://github.com/kapilnchauhan77/aops/releases/tag/v0.1.0)

To reproduce the [browser examples](https://kapilnchauhan77.github.io/aops/), run `python3 examples/handoff.py` from this checkout. Add `--check` to compare all three runs with the published data.

</details>

[Run the experiment in Google Colab](https://colab.research.google.com/github/kapilnchauhan77/aops/blob/main/examples/agent-handoff.ipynb) or [read the notebook on GitHub](examples/agent-handoff.ipynb). Compare a quota failure with and without a task key, then resume a timed-out task. The notebook uses mock workers and needs no API keys.

## Review changes and track costs

- **[Tool selection](#use-the-optional-tools).** After setup, aops selects relevant tools for each task. A frontend edit can trigger browser checks at phone and desktop widths. The 11 commands include nine adapters plus `aops tools 100x` and `aops tools verify`.
- **[Kapil UI](#kapil-ui)** applies your locally saved project preferences to frontend builds and UI checks.
- **[Independent review](#automatic-software-review).** A second CLI checks the changes against your brief in read-only mode. The Prashanth review format ranks findings by severity and explains each problem, its impact and the fix. The builder can make up to two repairs.
- **[Release checks](#check-a-release-against-the-brief).** After setup, [100x](#verify-software-changes-with-100x) checks evidence for changed source files on frontend builds, backend builds and UI checks. An acceptance file specifies which properties and user journey must pass before aops reports release readiness.
- **[Failed attempts by model](#compare-costs).** In aops 0.11.0 or later, `aops usage --days 2 --by-model` reads local history to show time spent on failed attempts and reported list prices. If a price is missing, the full cost stays unknown.

<details>
<summary>What the v0.15.0 tests and live review covered</summary>

**[v0.15.0 results at `1dfae52`](https://github.com/kapilnchauhan77/aops/tree/1dfae52af085e9330f40232af9e51fe6d434ce1d/verify)** · All **86 verification checks** passed. A separate run passed **120 tests**. Of the 86 checks, 85 used samples and one covered all 64 combinations of the [release decision's six inputs](https://github.com/kapilnchauhan77/aops/blob/1dfae52af085e9330f40232af9e51fe6d434ce1d/tests/test_shipment.py#L28-L35).

In a live test on a sample page, Codex changed the label on a contact link. Design and browser checks ran before and after the edit. Claude Code approved the change. With no acceptance file, `shipment.ready` stayed `false`. Antigravity tests used simulated responses because a quota limit blocked the live run.

</details>

| Goal | What aops does | What you control |
| --- | --- | --- |
| Keep work moving | Spreads concurrent runs across available accounts and skips those in cooldown. | Which accounts can run and how many tasks each can handle. |
| Resume interrupted work | [Continue a Claude conversation](#continue-a-claude-code-conversation) or pass a progress note to the next worker. [Save failed runs automatically](#save-progress-automatically-on-failed-writes) for selected write tasks. | Which tasks to retain and [which checkpoint to inspect](#find-a-checkpoint-after-losing-the-key). |
| Catch mistakes | A different operator reviews software changes and checks up to two repairs. [See how automatic review works](#automatic-software-review). [Check batch results for missing IDs](#check-one-decision-per-id). | The acceptance criteria, tests, and changes the reviewer sees. |
| Limit retry time | [Compare retry limits](https://kapilnchauhan77.github.io/aops/friction.html#retry) to see which failures and recoveries it would skip. | How much time to allow for failed attempts before stopping retries. |
| Track costs | [Compare failed time and list prices by model](#compare-costs) or [explore a sample failure report](https://kapilnchauhan77.github.io/aops/friction.html). | Which models to try first and where to reduce repeat work. |

[Install aops](#install-aops) · [Try the offline demo](#try-the-offline-demo) · [Codex plugin](#codex-plugin) · [Claude Code plugin](#claude-code-plugin) · [Configure accounts](#configure-accounts) · [Resume work](#resume-after-an-account-switch) · [Review a change](#review-a-change) · [Find repeated failures](#find-repeated-failures) · [Compare costs](#compare-costs)

## Install aops

To install aops on macOS, Linux or WSL, use Python 3.10+. With Git and uv, you can install the current main branch in an isolated environment. For a published build, use the [latest release](https://github.com/kapilnchauhan77/aops/releases/latest).

```sh
uv tool install git+https://github.com/kapilnchauhan77/aops.git@main
```

If your shell cannot find `aops`, add the executable directory printed by uv to your `PATH`.

The Python package includes [nine optional tool adapters](#use-the-optional-tools). The [standalone Python script](https://github.com/kapilnchauhan77/aops/releases/latest/download/aops) omits them. If you choose the script, verify it against the [release checksums](https://github.com/kapilnchauhan77/aops/releases/latest), make it executable and put it on your `PATH`.

To route tasks to real provider CLIs, initialize aops.

```sh
aops init
```

This creates two configuration files in `~/.agent-ops`. It leaves an existing pair alone and stops if one file is missing. Both providers and automatic discovery start disabled. [Choose your CLIs](#configure-accounts) when you're ready.

## Check a repository before the first change

Run `aops init` from a Git checkout to see the project inventory during setup. For an existing installation, `aops setup` inspects the current directory without sourcing files, running package scripts, installing tools or contacting providers. It lists languages, package managers, lint and type configuration, test frameworks, known script names and missing tools. Check the warnings for conflicting lockfiles or an incomplete scan. Detection cannot establish that a test ran.

```sh
aops setup
# After inspecting the proposed tools and their project configuration
aops setup --apply DIGEST
aops setup --check
aops setup --check --path src/cart.py
```

Approval applies to this checkout. Reviewed builds and local working-tree or Git-range reviews run the checks on changed files before the reviewer. A failure, timeout or changed tool or configuration prevents approval. Reinspect with `aops setup` if the setup changes. To remove these checks, use `aops setup --remove`. This leaves personal learning settings alone.

The built-in checks look for unresolved merge conflicts and parse Python and JSON files. Use `aops setup --basic` and then `aops setup --basic --apply DIGEST` for just those checks. If Python has no configured linter and Ruff is available, the preview offers a small isolated set of error checks. The full preview lists the file-level tools AOPS can run and flags tools that require a separate plan. Tests and package scripts are never selected for execution by name alone. Use a [pinned check plan](#run-tests-and-proof-checks) for a project-specific test command.

Tools run with a temporary home and a small environment. Project tools and plugins can still execute code with your OS permissions. Inspect the checkout and dependencies before approval. Checks cannot establish correctness, authorize releases or replace the independent review.

## Learn from repeated work and review misses

Enable learning separately in each checkout. The [AOPS learning skill](skills/aops-learn/SKILL.md) guides the current agent through an escaped defect or a repeated request. The Codex and Claude plugins supply hooks. In a terminal, set `AOPS_LEARN_SESSION` to a different opaque ID per conversation so follow-ups stay with the right task. The CLI also recognizes host thread IDs. No transcript import or extra model call is needed.

```sh
aops learn enable
aops learn list
```

After two distinct matching turns, AOPS proposes a rule once. For instance, if you repeatedly ask for a worked example after an explanation, approval adds that instruction to future explanations. A repeated targeted test can produce a suggestion tied to the source and the test. Inspect the proposal before accepting it. A detected action alone never grants permission to run a command.

```sh
aops learn accept ID
aops learn accept ID --manual
aops learn reject ID
```

Choose one response to each proposal. Accept enables automatic use, `--manual` enables on-demand use, and reject declines the proposal. A generic test suggestion needs the test details below before approval.

Manage approved rules separately.

```sh
aops learn run ID
aops learn pause ID
aops learn resume ID
aops learn forget ID
```

`run ID` runs an approved automatic or manual check once, or returns the instruction for a rule without a check. Pending and paused rules cannot run. Only automatic rules can be paused, and only paused rules can be resumed.

For a generic test suggestion supply `--path src/cart.py --test tests/test_cart.py`, adding `--runner pytest` for pytest. A Python script must run its assertions when started directly. Node tests, Bun tests and local Playwright specs are also supported.

A browser or screenshot proposal needs a target. If AOPS has already suggested one, inspect it before accepting. Otherwise, supply a source file and page, for example `--path src/cart.tsx --page http://127.0.0.1:3000/cart`, or bind an approved test or check plan. The bundled Playwright and axe-core checks use new browser contexts at 390 and 1280 pixels. Screenshot rules keep the latest captures in the private output folder printed on approval. Use a local Playwright spec for interactions. A manual page check has 90 seconds to finish. Automatic checks keep the shorter deadline of the hook or review.

To reuse an approved native, Rattle, Lean or other deterministic check, supply `--path FILE --check-plan PLAN --check-sha256 DIGEST` with a single matching check. Changes to the plan, direct test or executable require inspection. Pinning cannot freeze transitive dependencies. Learned checks supplement an explicit plan and cannot make an uncovered explicit plan pass. A detached diff or artifact does not authorize code execution in the current directory.

For a new habit, the current agent can group two actual follow-ups by a short name. Use `aops learn observe --after explain --action instruction --name show-units --event-id TASK_ID` once per distinct occurrence. Use opaque task IDs. For the resulting proposal, approve a reviewed instruction with `aops learn accept ID --instruction-file FILE --instruction-sha256 DIGEST`. The file can contain up to 900 bytes. Its content goes to the active operator on matching tasks. Keep it free of secrets. For a repeatable custom check use `--action check` with a named check and pin a plan instead.

### When a bug escapes review

A single report is enough. In the next turn of the same session, a report such as “I clicked Save and it crashed” can open an incident against the recent approval. Compare the user's action with the actual approved files, source fingerprints and passing checks. A matching check can still miss an input, state transition or assertion. Record the observed difference. Leave it unknown if the evidence is incomplete.

```sh
aops learn miss --path src/cart.py --difference input
# Use the incident ID returned above. Give the regression assertion a unique message.
aops learn red ID --test tests/zero_quantity.py --expect zero-quantity
# Fix the bug, keeping the same test.
aops learn green ID
# Only after approving future use
aops learn accept ID
```

A reported incident invalidates the old review context. An open incident with a known affected path stops approval of changes to that path until verified or explicitly dismissed. The red step requires a nonzero assertion failure with the named message. The green step requires changed source and a passing run of the pinned test. This demonstrates the counterexample under the tested conditions. Future variants can still escape.

### Measure what helped

```sh
aops learn usage
aops learn usage --all-projects
aops learn feedback EVENT_ID --outcome useful
```

Rate an event in its own checkout as `useful`, `noisy` or `missed`. The report shows the most recent 12 events and summarizes up to 256 per project. It records UTC timestamps, trigger source, local identifiers, check duration and result. It distinguishes instructions offered to an agent from ones skipped because their approved text changed or disappeared. It also counts failed checks that later passed. Only your feedback tells AOPS whether that helped. No accounts, repository names, paths, test output or prompt text appear in the report.

If a rule fires too often, pause it. If you find a missed defect, use `aops learn miss` to reproduce it. AOPS keeps these records locally and has no background monitoring service.

### Keep control of what is shared

Project state lives under `$AOPS_HOME/learn`. It contains action labels, event and source hashes, selected paths, check pins, incident categories and consent decisions. It excludes raw prompts, shell transcripts and test output. Existing task logs have their own retention rules. Use `aops learn disable` to stop personal learning, or `aops learn forget --all` to clear that project's learning state. Screenshot evidence is separate. The skill cannot observe unrelated browser windows or commands outside supported hooks.

Sharing requires a separate decision. Custom instructions and custom checks cannot be shared. `aops learn share ID --repo OWNER/REPO` previews a built-in generic skill, its destination and digest. Only after reviewing the content and target should you append `--confirm DIGEST`. The GitHub CLI creates one new skill file and never overwrites an existing file. No local test, file path, captured image or user prompt is uploaded. After an uncertain response use `--reconcile` to check the destination without another write.

## Configure accounts

An **operator** is a CLI such as Codex or Claude Code. An **account** selects a login for that CLI. A **route** lists the operators and models to try for a task type.

For real provider routing, sign in to the provider CLIs you want to use. If you run aops from a Git checkout, run `export PATH="$PWD/bin:$PATH"` from the checkout root. Run `aops init` if you have yet to initialize aops.

Enable only the CLIs you want to use, then check your setup.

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

This adds a named CLI profile alongside the default login. For Claude Code, use `CLAUDE_CONFIG_DIR`. Selecting a CLI profile in aops does not switch your desktop app login. Only pool accounts authorized for the same work. If two profiles share a login, give them the same `account_key` under that operator in `operators.yaml` so they share a concurrency limit and cooldown.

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

Warnings about disabled routes are expected until you enable providers. The [starter configuration](examples/operators.yaml) sets `auto_discover: false`. Older configurations without this field retain automatic discovery. To turn off automatic discovery in this shell, run `export AOPS_NO_DISCOVER=1`.

[Preview local profiles](https://youtube.com/shorts/QVijLAsByJc) with `aops discover --dry-run`. It shows proposed edits to `operators.yaml` without saving them or calling a model. Keep the output private.

If you see `no changes`, check your configured CLIs with `aops list`. An installed CLI can show `DISABLED`. Missing CLIs also show `(not installed)`. Discovery skips manually disabled operators, including Codex and Claude Code in the starter configuration.

If Codex is installed, try `aops operator enable codex` in the trial shell above and repeat the preview. This saves the setting in the temporary configuration. Close that shell to return to your usual setup.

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

For Antigravity, aops uses the reset from one recognized `AGY_ERROR` record for an individual quota when the CLI exits with code 3 and the reset is within seven days.

On `main` after v0.14.3, aops reads Claude Code’s reset time from a single JSON quota error with status 429. It uses the time zone in the notice. A five-hour limit can reset overnight. For a weekly limit without a date, the time must still be ahead on the same local day. An individual spend limit requires a date. Dated resets must be within seven days.

aops keeps the longer of the provider's wait and your configured cooldown. If the notice is unrecognized or the time is ambiguous, aops uses the configured wait. An explicit `--account` on a regular run can override the cooldown on its first attempt.

### When Claude Code asks you to sign in again

On `main` after v0.14.3, `aops accounts` shows `sign in again` when Claude Code returns a specific JSON error saying the login has expired and cannot be renewed. For regular runs, reviews and live health checks, aops pauses automatic retries on that profile for six hours or your configured cooldown, whichever is longer. Other eligible profiles can still take work. Follow-ups with `--claude-session` keep their existing authentication rules.

The timer controls when aops tries again. To restore access sooner, sign in to the affected profile. Replace `PROFILE` with its name and run `aops health --operator claude --account PROFILE`. This makes a small model call that may cost money. A successful live check of that profile clears the pause early, even during a check of all profiles. `aops health --quick` checks the CLI installation without calling a model or clearing the pause.

## Use the optional tools

The Git checkout and Python package include nine tool adapters. Install the dependencies once in your AOPS home. Copying just `bin/aops` gives you the router, Kapil UI and the 100x commands. Use the full installation for these nine tools.

```sh
aops tools list
aops tools setup
aops tools doctor
```

Setup downloads pinned source files, Python wheels and npm packages. Use Git, Node with npm, and preferably uv with Python 3.12. Impeccable must be on your PATH or in its version 0.1.46 cache. Install FFmpeg and Chrome for video exports. You can install a subset with `aops tools setup review webtest` or select the groups `python`, `native`, `npm`, `playwright` and `design`. Run the doctor to check local prerequisites. The separate 100x installation is below.

| Command | Use |
| --- | --- |
| `aops tools design index.html` | Check the design and copy with Impeccable and Taste Skill. |
| `aops tools ui index.html` | Run Playwright and axe-core at phone, tablet and desktop widths. |
| `aops tools webtest` | Read the webapp testing guide. |
| `aops tools leads saved.html` | Extract unverified public contacts from saved pages with Scrapling. |
| `aops tools read file.pdf` | Convert a local document with MarkItDown. |
| `aops tools docs /microsoft/playwright "Locate by role"` | Send a public library question to Context7. |
| `aops tools review race` | Read a gstack checklist. Use `aops review --gstack race` to select a topic during a review. |
| `aops tools logs build.log` | Preview a log with Headroom. Check the original for omitted lines. |
| `aops tools video lint clip` | Lint a trusted HyperFrames composition. Rendering executes project code and requires an explicit request and a new destination. |

After toolkit setup, `aops run` selects relevant tools before dispatch across operators. It checks changed HTML again after a write. Inspect `tools` in the JSON response for runs, findings and errors. Reviewers get checklists and supplied evidence. For private tasks, use a trusted operator and scope the workspace to the files it can read. An explicit website check can visit the target. Context7 receives a fixed library query when you name Context7 or enable `AOPS_AUTO_DOCS=1`. Use `offline` for local checks or `AOPS_NO_TOOLS=1` to skip automatic tools.

### Kapil UI

`frontend-build` and `ui-check` include the [design skill](skills/kapil-ui/SKILL.md) and matching local preferences. Your brief and fixed design requirements take priority. The parent session records explicit choices. Project settings override parent folders and global defaults. The selected rules go to the chosen operator, so keep client details, secrets and personal data out of them.

```sh
aops kapil-ui set typography.headings "Use the existing sans serif" --project "$PWD"
aops kapil-ui show --project "$PWD"
aops kapil-ui forget typography.headings --project "$PWD"
```

Omit `--project` only for reusable preferences. AOPS stores the rules in `$AOPS_HOME/kapil-ui.json`. Raw runs and independent reviews skip the design context.

## Verify software changes with 100x

Install [100x Engineer 0.1.8](https://github.com/DeadInternetStudios/100x-engineer-skill/tree/89e387a65fa761db1b628a713d07af676313531a) once per AOPS home. Setup needs Git and Node 22.13 or later. It fetches the pinned revision and installs all 13 skills under `$AOPS_HOME/tools`. It leaves shell profiles and provider settings alone. For an offline install, append `--from-checkout /path/to/100x-engineer-skill` to the setup command.

```sh
aops tools 100x setup
aops tools 100x doctor
aops tools 100x modes
aops tools 100x verification
```

After setup, `frontend-build`, `backend-build` and `ui-check` use 100x across operators. Before dispatch, aops reads the project ledger and checks coverage for named source files. The worker gets the verification procedure and a local `100x` command. For code reviews, the reviewer sees criteria and uses only the supplied evidence. Other task types skip 100x.

For write tasks, aops compares source files under the working directory before and after the run, including earlier attempts resumed from a checkpoint. For resumable writes, the private checkpoint keeps the initial source paths and file metadata until the worker finishes. This inventory stays out of prompts and checkpoint display. A changed file or an existing source file named in the brief needs current evidence, even in a follow-up that only edits checks. If an older checkpoint has no baseline, review its earlier edits manually. A waiver for code without logic flags the change for human review. The check skips hidden paths, dependencies, output folders at project and package roots, and conventional test folders. Read the `tools` entries in the JSON result for affected files, waivers, hand-written failure records and engine warnings.

If the operator finishes with missing, stale, broken or waived evidence on a changed file, aops exits 4 with `outcome: verification_required`. The answer remains in `operator_answer`. Inspect the changes before doing anything else. Repeating the task could repeat an external action.

```sh
aops tools verify cover src/price.js
aops tools verify status
aops tools verify gaps
aops tools 100x proof src/price.js
```

The automatic check reads the ledger, file hashes and recorded failures. It never executes commands from the project ledger. Inspect commands and scripts before running them. Use `aops tools verify add`, `run`, `mutate` and `sync` to check the actual implementation and document a seeded failure. The [verification guide](https://github.com/DeadInternetStudios/100x-engineer-skill/blob/89e387a65fa761db1b628a713d07af676313531a/docs/verification.md) explains the model and its limits. A passing ledger covers only the properties and inputs tested.

Use `no verification` as a separate instruction in the brief or `100x-mockup` for one exception. The project and global `verify.enabled` settings apply. Raw runs, explicit no-tools briefs and `AOPS_NO_TOOLS=1` skip automatic checks. Use `aops tools 100x skill NAME` to read any installed skill. Run `aops tools 100x browsers` separately if you need screenshots.

### Update only affected checks

With the full package, `aops tools verify plan` shows which rules need a run, a sync or missing evidence. Inspect the commands first. The automatic probe never runs them.

```sh
aops tools verify plan
aops tools verify run
# After checking the changed rules and their results
aops tools verify sync --changed --note "Reviewed both price calculations against the new rounding rule."
aops tools verify status
```

A bare `run` skips current checks and green runs waiting for sync. Repeating it without changes writes nothing. A failed check remains eligible for retry. A missing input blocks the check. Only a successful run against the current inputs can advance the ledger on sync.

By default each rule tracks its covered files. For a large Python file, [declare the functions each rule exercises](verify/README.md#track-python-functions). AOPS can reuse evidence for unrelated edits in that file. It reports the original check time and leaves that rule's ledger row and history untouched. A shared dependency change selects every rule that uses it.

### Check a release against the brief

A successful build can still have `shipment.ready` set to `false`. For a release, give AOPS a trusted acceptance file before the build. Keep it outside the workspace. Bind it to the UTF-8 task text with a SHA-256 digest, using LF line endings. Each property must match a 100x ledger entry and a named exhaustive check in its version 2 model report. The ledger entry must cover the report and the implementation it checks. The journey entry must cover all listed files with a separate command. Include a trusted SHA-256 hash for each test script in the plan. The ledger must cover each script and use the exact command `node verify/NAME.mjs`. Review the implementation, the tests and their imports before running them.

```json
{
  "task_sha256": "<SHA-256 of the brief>",
  "files": ["orders.mjs"],
  "requirements": [
    {
      "id": "paid",
      "property": "Only paid orders can ship.",
      "script": "verify/model.mjs",
      "sha256": "<SHA-256 of verify/model.mjs>",
      "report": "verify/order.json",
      "model": "order workflow, total 3",
      "check": "inv:shipped-means-paid"
    }
  ],
  "journey": {
    "id": "buy",
    "property": "A buyer can pay and receive the order.",
    "script": "verify/buy.mjs",
    "sha256": "<SHA-256 of verify/buy.mjs>"
  }
}
```

```sh
aops run --quick --task-key release-check --task-type backend-build --prompt-file ../task.txt --acceptance-file ../acceptance.json --json
aops ship-check --prompt-file ../task.txt --acceptance-file ../acceptance.json --json
```

The first command requires a completed build, independent approval, coverage of the reviewed files, current evidence, a passing customer journey and unchanged inputs. It exits 4 on incomplete verification and preserves the result. The second command checks the supplied evidence without calling a provider. It reports `evidence_ready` only. It cannot grant independent review approval.

Both commands replay the approved scripts on a temporary copy of the listed files. Use Node with network permissions support, tested on Node 26. The runner allows reads within this copy and removes inherited environment settings. It runs no ledger shell commands. The model script must emit the matching JSON with `--json`. The journey script must finish successfully and report failures through assertions. The snapshot has a 16 MiB limit. Each script has 30 seconds. Use only trusted projects and isolated CI workers. Node permissions alone cannot contain hostile code.

[The integration test](tests/test_shipment.py) uses the pinned 100x example to build a report, plant a defect and check a purchase. A model proves only its declared properties within its assumptions. The caller must review the model and confirm it represents the brief. The ledger and reports are local evidence without cryptographic signatures. Keep them in a trusted build environment. AOPS cannot prevent direct pushes or deployments outside its process.

### Direct editor sessions

With 100x installed, the [Claude Code and Codex plugin hooks](hooks/hooks.json) record relative source paths for direct editor tools. The stop hook asks the parent to complete missing proof and run an outstanding independent review once. The parent must act on the reminder. The hook itself makes no provider calls. Codex requires [review and trust](https://learn.chatgpt.com/docs/hooks) for new hooks. For [Antigravity](https://antigravity.google/docs/hooks/), merge the [hook example](examples/antigravity-100x.json) into the global hooks configuration with `aops` on the command path. Routed workers skip these reminders. Shell-only edits can bypass editor hooks, so use `aops run` for the full workspace check.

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
aops run --quick --task-type backend-build --task-key parser-fix \
  --prompt-file brief.txt --cwd "$PWD" --json
```

Retries within the same run happen automatically while eligible accounts remain. If the entire run stops, inspect the checkpoint and the workspace before resuming.

```sh
aops checkpoint list
aops checkpoint show parser-fix
git status --short
aops run --quick --task-type backend-build --task-key parser-fix \
  --prompt-file brief.txt --cwd "$PWD" --resume --json
```

Resume requires an unfinished task with the same key, workspace, task type, access mode, and brief. Check the branch and any external actions yourself. A checkpoint cannot undo an edit or tell you whether a deployment finished. Run `aops checkpoint clear parser-fix` when you no longer need the record.

On `main` after v0.15.0, check `aops checkpoint show parser-fix` for `files_warning`. The next worker gets the same warning if the list exceeds 20 distinct paths, a previously visible path disappears from Git status, or the second Git scan fails. The checkpoint keeps up to 20 paths. Compare `git status --short` and recent commits with the saved note. Even a clean checkout can be missing an earlier edit.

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

Run `aops validate`. Start the task as usual and keep the original brief. If the run fails after a worker starts, look for `checkpoint_key` in the JSON output.

### Find a checkpoint after losing the key

Your terminal closed during a long run. You still have `brief.txt`, but `aops checkpoint list` shows several keys. From the original workspace, run

```sh
aops checkpoint find --task-type backend-build --prompt-file brief.txt --cwd "$PWD"
```

The command lists all unfinished runs that match the workspace, task type, configured access and brief. Keep the exact text, including the final newline. Use `--prompt-file -` to read it from standard input. The lookup works offline and never starts a worker.

Inspect the matching keys before you choose one. A saved note can be stale. A run marked `running` might still be active. Check the files and any external actions before you retry.

```sh
# Replace the example value with the exact key from the failed run.
key=auto-REPLACE_ME
aops checkpoint show "$key"
# Check any edits and external actions before you resume.
aops run --quick --task-type backend-build --task-key "$key" --resume \
  --prompt-file brief.txt --cwd "$PWD" --json
```

For scripts, add `--json`. Each entry in `matches` contains `key`, `status`, `updated` and `has_note`. The lookup keeps note text private. It exits with `0` for matches, `1` for none or `2` for an input or scan error.

Automatic checkpoints keep the worker's latest note if it wrote one, recent attempt history and a hash that identifies the brief and task settings. They skip Git path collection. Workers may include paths in their notes. A successful run clears its automatic checkpoint. Use your own `--task-key` to keep the record after success and collect Git path hints on failed writes.

Automatic checkpoints are off by default. They skip read tasks, raw prompts and reviews.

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

In a trusted project, use one of these installation options. Repeat for each profile with its own Claude configuration.

If you already use [Build with Claude](https://github.com/davepoon/buildwithclaude), install AOPS from that marketplace.

```sh
claude plugin install aops@buildwithclaude --scope local
```

Otherwise, add the AOPS marketplace and install the plugin locally.

```sh
claude plugin marketplace add kapilnchauhan77/aops --scope local
claude plugin install aops@aops-tools --scope local
```

To test the bundled CLI, run `claude plugin list --json` in that project. Find the AOPS entry and change to the directory shown in `installPath`. Keep the full output private.

Run `./bin/aops demo` in that directory. The demo uses two simulated accounts and ends with `Beta verified the subtotal and finished with 21 + 5 = 26.` Return to your project before starting Claude Code.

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
| Timeout with output | Look for `"timeout_with_output": true` on the matching `--json` attempt, in its row in `$AOPS_HOME/ledger.jsonl`, or in saved checkpoint history. The flag means aops captured answer text. Completion is unconfirmed, and side effects are possible even without the flag. Inspect the workspace and any external actions before retrying. |
| Missing or conflicting review verdict | Use a single `VERDICT: APPROVE` or `VERDICT: REQUEST_CHANGES` line for text reviews. Claude Code also supports [structured verdicts](#get-a-structured-verdict-from-claude-code). |


## Review a change

### Review only the delta

Start each required review with `--quick`. Include it on `aops run` when the task includes a review. Use the actual builder and choose a unique task key for the change. Keep the same key and brief as you commit fixes.

```sh
aops review --quick --builder codex --prashanth --task-file brief.txt \
  --git-range main...HEAD --task-key parser-fix --json
```

After an approval, AOPS starts at the approved commit if it still belongs to this history. A rejection never advances the starting point. A changed brief, base, review round or reviewer selection starts a new review. With no new changes, expect `outcome: no_changes`, a null verdict and no model call. Add `--walkthrough` to review the full range and trace the user journey. A rejection on that pass invalidates the old baseline.

A named `--working-tree` or `--diff-file` review can skip unchanged file patches. AOPS records hashes under `$AOPS_HOME/review-cursors`. It falls back to the full input for removed patches, untracked files or unsupported patch formats. Inspect `review_input.range` or `review_input.prior_files` for the scope. Use a walkthrough for changes that might break interactions with earlier code.

The default review budget is **55 seconds**. Set `--review-budget` to 1 through 59 seconds. The budget applies to `review`, `check`, `run --task-type code-review` and the automatic review after a software build. Building, writing repairs and release verification have separate runtimes. Process startup, filesystem operations and cleanup can extend wall time. Use `--effort low` for a supported first reviewer or `--review-effort low` on a software build. The latter leaves the builder's effort unchanged.

Use `--quick` for a four-second target on `review` or the review phase of `run`. AOPS reserves half a second for startup and shutdown. A shorter explicit budget still wins. Use the same `--task-key` across quick and normal reviews. If you omit the key, `--quick` and `--walkthrough` can identify a Git review by the checkout and task file. Changing the brief still requires a new review.

A timeout leaves the change unapproved. Only after a timeout, if you still need a verdict and the time limit allows it, retry the review once. Replace `--quick` with `--review-budget 55`. Keep the builder, key, inputs, checks, round and any `--walkthrough` flag unchanged. Respect shorter limits. Never repeat a build or an external action to get a review.

AOPS splits inputs over 400,000 bytes at file boundaries, subject to available operator slots. Every part must return a valid verdict. One material finding blocks approval. Reviewers see their own parts, so use a focused follow-up to check contracts across parts. A single item over the limit or more than four parts requires a smaller diff. On a deadline, inspect `review_timing` or `review.status` and retry the unfinished review against the saved work. Keep a previous `--out` report separate from the latest command result.

### Run tests and proof checks

Use the full installation. Keep the plan outside the checkout. For a project with a Python parser and a regression test, an example plan is

```json
{
  "version": 1,
  "checks": [{
    "id": "parse-amount",
    "kind": "test",
    "covers": ["src/parser/**", "tests/test_amount.py"],
    "claim": "The parser rejects negative amounts.",
    "argv": ["/usr/bin/python3", "-B", "-m", "unittest", "tests.test_amount"]
  }]
}
```

Review the command, interpreter, dependencies and checkout before you approve them. Save the inspected file's SHA-256 separately in `CHECK_SHA256`. The pin protects the plan bytes only. Commands can execute project code with your permissions. Use a trusted checkout.

To run only local checks, use `aops check`. This command never calls a model.

```sh
aops check --working-tree --check-plan ../checks.json --check-sha256 "$CHECK_SHA256" --json
```

For an independent review, start with `--quick`. AOPS runs the pinned checks first. A failed check or a missing path stops the review before a model call. Standard mode runs the checks and reviewer together.

```sh
aops review --quick --builder codex --prashanth --task-file ../brief.txt \
  --task-key parser-fix --working-tree --check-plan ../checks.json \
  --check-sha256 "$CHECK_SHA256" --json
```

Pass both check flags to `aops run --quick` for a reviewed software build. Range checks require a clean checkout at the requested tip. Working-tree checks use the [checkout guard](#review-a-change) and include untracked paths. Use a checkout without symlinks, submodules or Git environment overrides for checked reviews. AOPS runs up to two matching checks at once. No matches, uncovered files, failures, unavailable tools, changed inputs or expired time prevent approval. Keep claims narrow and list any assumptions in `assumptions`.

| Kind | Approved command | Evidence |
| --- | --- | --- |
| `test` | Absolute executable and argument list | The selected command exited successfully. |
| `100x` | `/path/to/100x proof` | Reads recorded evidence for matched paths. No ledger commands run. |
| `lean` | `/path/to/lean -j2 /path/to/Proof.lean` | Checks the file and rejects a reported `sorry`. Inspect assumptions, imported axioms and the [link to the implementation](verify/README.md#timing-and-proof-scope). |
| `rattle` | `/path/to/bazel test --nofetch //tests/runner/stack:stack_test` | Builds or tests explicit targets in a prepared [Rattle workspace](https://github.com/anthropics/rattle/blob/main/rattle/README.md). Requires a compatible toolchain and cached dependencies. |
| `native` | `/path/to/compiled-test` plus optional arguments | Runs a prebuilt ELF or Mach-O executable on a compatible host. Verify its source revision separately. |

Use the actual Bazel executable. Rattle's source bootstrap takes hours on x86-64 Linux. Do it outside a review. AOPS refuses direct `.dev` targets and code-only build flags. A successful Bazel command alone cannot establish a theorem about the program. Release decisions still use the [task-bound acceptance plan](#check-a-release-against-the-brief).

### Automatic software review

With a read-only `code-review` route, `aops run` reviews changes from `backend-build`, `frontend-build` and `ui-check` after the builder and any enabled 100x checks succeed. Each review can use up to four concurrent calls plus eligible retries. Repairs use separate builder calls. Keep the working directory scoped to one task. Files edited there concurrently can be included in the change.

AOPS compares the sources, tests and styles in that directory with their contents at the start of the task. It sends the original requirement, scoped changes and available verification or UI evidence to a different operator. The review excludes aliases of the builder, earlier operators that changed the source, builder explanations and previous verdicts. The private checkpoint keeps file metadata. After a restart the reviewer may receive the current file with a note that the earlier contents are unavailable.

| Severity | Meaning | Action |
| --- | --- | --- |
| Blocker | The default path silently loses human work or counts money twice. | Request a fix. |
| Should fix | A reachable defect gives wrong data, compromises security or leaves a workflow stuck. | Request a fix. |
| Nit | An advisory improvement or an issue outside the change. | Report it and leave the code alone. |

The original builder can make up to two scoped repairs. After a repair the reviewer gets the changed files and files implicated in outstanding findings. A removed file or an ambiguous location restores the full change. Enabled checks still cover the build. AOPS stops on stalled progress, an inconsistent or missing verdict with no eligible fallback, changed inputs, or unresolved material findings at the limit. Repair instructions prohibit publishing and repeating external actions. Operator permissions still determine what a worker can do.

Read `review.status` in the JSON result. Only `approved` means a reviewer cleared the change. `review.rounds` contains each verdict, ranked findings, strengths, evidence digest and Markdown report. `review.repairs` contains the builder responses and proof receipts. The top-level attempts describe the original build. Total time and list cost include the subsequent calls.

If the result is `review_required` or `verification_required`, the command exits 4 and preserves the worker result. Inspect the files and receipts before taking another action. Use a scoped manual review for large, private or unavailable inputs. Hidden files, generated outputs and unsupported file types can fall outside the scan. `no_changes` means there was no reviewable source change or UI evidence. Registries without a `code-review` route return `unconfigured`.

Use `--no-review` or `AOPS_NO_REVIEW=1` to skip review for a build and keep its proof checks. Raw, no-tools, no-verification and mockup requests skip the automatic loop. Non-software tasks and review requests never launch repairs.

If you interrupt a review or repair, inspect the completed build and any partial repair in the working directory. The private run directory keeps a `review-pending.json` marker. A handled interrupt returns the operator response with status 130. Review the existing changes without rerunning the original task.

### Review a direct change

For a change built outside the router, give another operator the original requirement and the diff. Run this from the target Git checkout with your requirement saved in `brief.txt`.

```sh
aops review --quick --prashanth --builder codex --task-key parser-fix --task-file brief.txt --working-tree --cwd "$PWD" --json
```

New registries set `prashanth: true` under `task_types.code-review`. The default report ranks findings by severity and gives the problem, impact and fix. Use `--walkthrough` for a complete pass with supported strengths. Existing registries can add the setting or pass `--prashanth`. Use `aops review --no-prashanth` for the original verdict format. Standalone reviews never start repairs.

With `aops run --quick --task-type code-review`, the brief controls the answer format. The configured review style applies where the brief leaves it open. Use `--no-prashanth` to remove that guidance while keeping the task rules. Use `--prashanth` to require a validated report. With `--json`, the original reply stays in `answer`, the parsed findings in `report` and the rendered review in `markdown`. These flags apply to standalone reviews. Software builds trigger independent review automatically.

Avoid a duplicate review when `aops run` already returned an approval for the same inputs.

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
aops review --quick --builder codex --task-key ticket-submit --round R1 --task-file brief.txt --working-tree --cwd "$PWD" --json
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

aops checks the decision and each finding. A valid structured review can have an empty text reply. A missing structured decision, a conflicting verdict line, or an approval with a material finding fails that attempt. The next eligible reviewer can still try. The CLI and JSON output keep the same `APPROVE` and `REQUEST_CHANGES` values.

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

To catch edits during a review of uncommitted work, run this from the checkout root. Use a build from `main` that lists `--guard-worktree` in `aops review --help`.

```sh
aops review --quick --builder codex --task-key guard-edit --working-tree --guard-worktree --json
```

The guard checks HEAD, the Git index entries, and the paths, bytes, and executable bits of tracked files and non-ignored untracked files. It skips ignored untracked files and empty folders. It requires a checkout with a commit and refuses symlinks, nested Git repositories, submodules, unmerged entries, and special files among the inputs it checks. You can also pass `--expect-head` or `--expect-file`.

The guard reads the files again before dispatch, each time aops checks for available capacity, after a reviewer returns and before retries. On a large checkout, these scans take time and disk I/O. Add `--max-wait 0` to skip waiting for capacity.

If the inputs change or a recheck fails, aops discards the verdict and leaves `--out` alone. JSON includes the starting snapshot as `review_input.worktree_sha256`. The guard detects accidental changes. An edit that is undone between scans can go undetected.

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
aops review --quick --builder codex --task-key export-check --cwd ./review-copy --expect-manifest expected.json \
  --task-file brief.txt --diff-file change.diff --json
```

The first command works offline without a configured operator. It lists each relative file path and the SHA256 of its bytes, including hidden files. Use a dedicated export that contains only material you intend the reviewer to see. Keep the manifest private. A copy made from the wrong source can match itself.

A missing, added, renamed or modified file stops the review before a model call. The error gives counts. To locate differences locally, run `aops manifest --cwd ./review-copy > actual.json` and compare the two JSON files. On a match, `review_input.manifest` records the file count and SHA256 of the sorted, compact JSON with its final newline. The check does not add the listing to the prompt.

Both folders must be static exports without `.git`, symlinks or special files. The manifest excludes file modes and empty directories. Use Git checks separately. `--expect-manifest` checks the review copy before the reviewer starts and again before aops accepts the verdict. It cannot tell you which files the reviewer opened.

In one review, a tool added a hidden state file. All 124 original file hashes still matched, but aops rejected the result after 69 seconds. The retry succeeded with a fresh, read-only export checked against the original trusted manifest.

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

[Open the interactive report](https://kapilnchauhan77.github.io/aops/friction.html) to see which tasks spent the most time on failed attempts. You can also sort by reported cost or runs without a recorded reply.

If `aops usage --help` lists `--report`, export two days of activity.

```sh
aops usage --report --days 2 --json > aops-report.json
```

Choose **Open report** and select `aops-report.json`. Under **Compare retry limits**, pick a task to see how much failed worker time each limit would skip and how many later replies you would miss. All nine limits (0 to 120 minutes) use one snapshot. Your settings stay the same.

The page reads the file in memory without uploading or saving it. You can also use the [offline page](docs/friction.html) in your checkout. Keep the ledger private. Exported labels can identify projects.

For text, run `aops usage --friction --days 2`. On older versions with `--friction`, `aops usage --friction --days 2 --json > failures.json` exports just the failure summary.

Find which tasks spent the most time on unsuccessful attempts. The report reads the local usage ledger and groups attempts by operator, task type and issue. A run can have several failed attempts and still get a usable response later. The same run can appear in multiple groups. Attempt times can overlap.

`timeout_with_output` identifies timeouts with a recorded output marker. Captured text does not establish completion. Check files, checkpoints and external actions before retrying. Other timeouts appear as `timeout`, including attempts with no marker. To count all timeouts in scripts, sum attempts for both issue values.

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
aops run --quick --task-type backend-build --prompt-file task.txt --cwd "$PWD" \
  --task-key parser-fix --timeout 1800 --retry-budget 40m --max-wait 0 --json
```

Suppose the first attempt fails after 25 minutes. The next fails after 20 minutes. aops stops there because the failures took 45 minutes in total. If the second attempt had succeeded, you would have received its answer.

With the settings above, an attempt that times out after 30 minutes leaves enough budget to start another full 30-minute attempt. To stop after one full timeout and still allow a retry after a quick quota error, pair `--timeout 1800` with `--retry-budget 30m`.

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

On `main` after v0.14.3, `aops usage` shows how many attempts reported token counts. If a timeout reports no input count and a retry reports 17, you’ll see `17 (1/2)` under `tokens in`. If neither attempt reports a count, you’ll see `unknown`. A reported zero counts. Input and output coverage can differ.

```sh
aops usage --days 2 --token-coverage
aops usage --days 2 --token-coverage --json
```

With `--token-coverage`, the table includes fractions for every group, even `0/2` and `2/2`. In JSON, `tokens_in` and `tokens_out` keep their original numeric subtotals. A subtotal of zero alone cannot tell you whether any attempt reported a count. The flag adds `tokens_in_reported_attempts` and `tokens_out_reported_attempts` plus `total_tokens_in` and `total_tokens_out`. Each total is `null` if any attempt omitted that count. Use this flag with the task breakdown. Other report modes such as `--by-model` have their own summaries.

| Field | Meaning |
| --- | --- |
| `list_cost_usd` | The provider's reported list price for one attempt, when available. |
| `list_cost_scope` | `session` for attempts made with `--claude-session`. |
| `list_cost_reported_attempts` | How many attempts supplied a price. |
| `total_list_cost_usd` | The sum when every attempt has a price. A missing price makes the total `null`. |

Claude Code can return a cumulative price for the whole conversation, including earlier turns on other models. With `--claude-session`, the attempt and ledger row have `list_cost_usd` set to `null`. Usage still counts the attempt, including its time, and excludes the session receipt from price coverage, totals and subtotals.

Usage also treats historical rows marked `list_cost_scope: "session"` or carrying a nonempty `claude_session` as unpriced. Reports leave the ledger intact. Untagged historical rows keep their stored prices because the receipt scope is unknown.

A missing price is **unknown**, never zero. These reports cannot tell you what the provider charged. aops follows your route order without comparing live prices.

Compare **cost per verified result**. Try a cheaper model first for routine lookups, then compare both routes on the same tasks with the same acceptance checks. Include retries and reviews. For example, a $0.02 failed attempt followed by a $0.08 success costs $0.10 before review. A model that gets it right on the first try for $0.07 would cost less.

[How an outdated test directory led to a second review](examples/review-cost.md). The two reviews took 67 seconds and reported $1.52 in list prices. The example includes a local Git check that would have caught the mismatch.

### How much input came from cache?

Run `aops usage --help` and look for `--cache-reads`. If the flag is missing and you installed aops with uv, use Git and uv to update from `main`.

```sh
uv tool install --reinstall git+https://github.com/kapilnchauhan77/aops.git@main
```

If you use the standalone script, follow the [download and checksum instructions](#install-aops). Run `aops usage --help` again to confirm that the updated command lists `--cache-reads`.

```sh
aops usage --cache-reads --days 2
aops usage --cache-reads --days 2 --json
```

If two of three attempts report 9,900 cached tokens out of 10,000 input tokens, the report shows `2/3` and `99.00%`. The third attempt has unknown counts. Each percentage uses the combined counts for that operator, model and task type.

aops records these counts for new, successful Codex and Claude attempts with one complete usage receipt. Codex includes cache reads in its input total. For Claude, aops adds ordinary input, cache writes and cache reads. The report leaves older attempts and resumed sessions unknown. It reads only the ledger. The share alone cannot tell you what a job cost.

In JSON, `attempts` counts all attempts in the group. Only `reported_attempts` contribute to `reported_input_tokens` and `reported_cache_read_tokens`. Both token counts are `null` if no attempt reported them. The `cache_read_percent` field is also `null` when reported input is zero.

## Permissions and privacy

Only send work that every eligible provider may receive. Keep credentials in the CLI's login store or use a private `env_file` for an account. Keep your registry, logs, and ledger out of version control.

<details>
<summary>What can each CLI read or change?</summary>

The starter configuration asks Codex for its `read-only` sandbox and limits Claude Code to `Read`, `Glob`, and `Grep` for read tasks. For writes, it requests Codex's `workspace-write` or Claude Code's `acceptEdits` mode. The CLI enforces these controls. A prompt alone cannot restrict file access.

For generic adapters, verify the read restrictions before routing sensitive tasks. Explicit routes and operator pins can launch an adapter without read flags or a guard. The optional macOS `invoke.read_guard: sandbox-exec` blocks writes within the working directory and Git root, subject to `read_guard_allow` exceptions. Other paths remain outside that protection.

aops writes state even for read tasks. `$AOPS_HOME/logs/` contains per-attempt output and metadata. `$AOPS_HOME/ledger.jsonl` contains account labels, working paths, usage, and outcomes. Redaction can miss sensitive text in logs, answers, and `--out` files. Providers can also retain their own records.

</details>

## Use aops from a coding agent

Two optional caller-side skills complement [distribute](skills/distribute/SKILL.md):

- [aops-resume-work](skills/aops-resume-work/SKILL.md): check whether to resume interrupted work or retire it. For a read-only check, ask “Which of my largest Git worktrees have open files? Which are only a shell’s working directory?”
- [aops-pr-followthrough](skills/aops-pr-followthrough/SKILL.md): prepare a PR, bind checks to its current commit, and use one read-only watcher when requested.

The Codex and Claude Code plugins bundle both skills; the Python package ships their
files under `share/aops/skills` for manual installation. They do not add hooks,
watchers, model calls, or permissions on their own. See the [tstack review](docs/tstack-adoption.md)
for attribution and the selection rationale.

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
