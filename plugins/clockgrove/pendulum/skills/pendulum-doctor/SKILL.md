---
name: pendulum-doctor
description: "Check whether this repository and machine are ready for unattended Pendulum runs, and name the fix for each failure. Use when the user asks whether Pendulum is set up or working, why every Objective Blocks at its first step or none starts, or before a first run. Not for applying the fixes (pendulum-setup) or what one Objective is doing now (pendulum-status)."
---

# Pendulum doctor

Find out whether Pendulum can run here unattended, and leave the user with the next thing to do. This skill fixes nothing, a one-line change included: fixes go through pendulum-setup, which shows each one and asks before making it.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## Run

In a clone of the repository:

```sh
node "<plugin root>/scripts/doctor.mjs" --repo OWNER/NAME --checkout . --json
```

Add a flag only for what it gives:

- `--local` when the user runs or plans local mode (`pendulum serve`, `pendulum run`): this machine's checks (the token, the sandbox, the logins, each account).
- `--probe` to call the worker's harness: it shows that the login works, which model it resolves to, and that usage is reported. With `--local` it also runs the repository's own commands in the sandbox. It spends on the user's account, so ask first.
- `--run-setup` to run the repository's `setup` command, which doctor otherwise only finds. That is the repository's code on this machine, so ask first.

The GitHub checks use the Pendulum App's token, which the user exports in their own shell: `PENDULUM_APP_TOKEN`, or `PENDULUM_APP_ID` and `PENDULUM_APP_PRIVATE_KEY="$(cat <path>.pem)"`. Never read, print or ask for the key. Without it doctor reads GitHub on the user's `gh` login and checks the secrets by name: say which rows that left unchecked. Where each setting is read from: [reference.md](reference.md#flags-and-settings).

## Report

The JSON is `{ready, failures, checks}`. Each check has a `name`, a `status` (`PASS`, `WARN` or `FAIL`), the `detail` it found and its `fix`.

- Show every FAIL, then every WARN, one line each: name, detail, fix. Give the passes as a count unless the user asks for them.
- Give each fix in doctor's own words: it read the repository to write them.
- A FAIL matters now: every worker job runs these checks first and Blocks on one. A WARN stops nothing, so say what it leaves open and let the user choose.
- Asked what a check covers: [reference.md](reference.md#the-checks).

No JSON means doctor itself failed: relay its last line.

## After

End with one line:

- **Ready:** say so, and that the user can now say what to build; the pendulum-file skill files it.
- **Not ready:** the count of failures, and an offer to start pendulum-setup on the first. A fix only the user can make (a secret to paste, a pull request to merge) is theirs: give it as the command to run.
