# pendulum-doctor: reference

## Flags and settings

Without the App's installation token, doctor checks the secrets by name and reads GitHub with the user's `gh` login; inside a job, it FAILs `app token` ("no installation token") and checks nothing else on GitHub. `--run-setup` runs `setup`, not only finds it. `--local` adds local mode's checks (a Postgres repository needs `PENDULUM_LOCAL_DB=1` there). Off Actions the settings (harness, models, credential) are the workflow's env block: without `--checkout`, the default branch's copy on GitHub (unreadable, a warning names the harness assumed); with it, that checkout's (`--local`: its default branch's). Repository `PENDULUM_*` variables go over it (`--local`: read with the local token), and this shell's win; `settings` names each layer. Unknown flags exit 64.

## Merge queue

Off while required checks gate merges is a warning: concurrent Objectives are then not re-tested on the integrated head, and GitHub offers no queue on a repository a user owns.

With the queue on, `ci split` warns on a CI workflow on `pull_request` and `merge_group` that nothing splits by event: no paths filter on `pull_request`, no `if:` on any job or step, no reusable workflow, no expression in a job's `runs-on` or `strategy.matrix`. Each pull request then runs what the queue runs. Fix: on `pull_request` the fast checks a change touches, on `merge_group` the full suite (an `if:` on `github.event_name` on the heavy job, or separate workflows), and `validation` set to what a worker runs before it pushes.

## The checks

What doctor reads, by area, when the user asks what a check covers. Each fix doctor prints is written for this repository, so it goes before the one here.

### Credentials

- The harness's credential is present and is an API credential: Claude `ANTHROPIC_API_KEY` or workload identity federation (`id-token: write` on the job and the Anthropic organization linked); Codex `PENDULUM_CODEX_VERCEL_AI_GATEWAY_KEY` (a Vercel AI Gateway key; `--probe` checks it against the gateway's free model list) or `CODEX_API_KEY`; Copilot `COPILOT_GITHUB_TOKEN`, which a probe shows cannot write to the repository. Fix: add the secret the workflow names.
- `credential: plan` runs Claude on `CLAUDE_CODE_OAUTH_TOKEN` alone, the user's subscription: a warning, as plan limits assume ordinary individual use on their own repository. Fix: the secret if missing.
- `--local` reports each stage's memory limit or warns why the machine cannot enforce it. The start rule still applies. Set `pressure.stage_gb` in `~/.cache/pendulum/machine.json` to override the calculated size.
- Accounts: `PENDULUM_ACCOUNTS` parses, matches the rendered workflow, and each account's secret exists; `PENDULUM_AUTO_ACCOUNT` is `1` or `0`, and with it on, one locked holds issue; `--local`: one `account <name>` row per declared account. Fix: per row (pendulum-setup's reference.md, Several accounts).
- With `--probe`, a one-call probe through the worker's harness command reports the resolved model and that usage output is present. Fix: install or log in to the CLI; for Codex confirm the key is on the step, not the job.

### GitHub

- The App's installation token mints with pendulum-setup's permission list on this repository (a missing read FAILs) and nothing more. Fix: create or reinstall the App (the pendulum-setup skill).
- The workflow checks read the default branch's `.github/workflows/pendulum.yml` on GitHub, as runs do; a differing local copy is a warning. Fix: pull the default branch.
- The job token is read-only on code (`permissions: contents: read`, plus `actions: read` for the usage artifacts). Fix: edit the workflow's `permissions:`.
- No `secrets[...]` lookup, which sends the runner every secret. Fix: re-render.
- The default branch requires checks (none FAILs). Its merge queue: off is a warning while required checks gate merges (Merge queue, above), a FAIL with none. Workflows on `pull_request` and, with the queue on, `merge_group` make each required check (unread, or unmade: a warning). Fix: setup's protection step; add the missing event to its `on:`. With the queue on, a CI workflow on both with no `if:` warns. Fix: fast checks on `pull_request`, the full suite on `merge_group`.
- Labels `pendulum:objective` and `pendulum:waiting` exist; the board has Queued, Waiting, Running, In review, Blocked and Done (Waiting's absence warns); `notify` is a collaborator. Fix: setup.

### Repository

- Doctor checks `named:` runners for single-test selection along with other commands. A list containing only `named:` entries fails because validation would run nothing.
- `setup` and validation parse, their first command exists (else a warning), an `npm|pnpm run` script exists; `--run-setup` runs `setup`; a lockfile is recognised (or `install` is set); the protected paths exist and cover every repository file the `setup` command names, each literally (no variable or glob; a `Makefile` those read is not followed: protect it yourself); repository skills under `.agents/skills/` parse (frontmatter `name` and `description`) and fit one page; with Git LFS, `git-lfs` is installed and a large default fetch warns (`.lfsconfig`). Fix: named per failure.

### Runner

- The harness CLI, `gh` and `git` are on PATH; `timeout_minutes` fits the runner's ceiling (360 hosted, 7200 self-hosted). Fix: lower the timeout or self-host.
