# Build one plan with several agents at once

You coordinate: nicodeen hands each ready section to an agent in its own worktree, holds its words against its files and
recorded runs, and merges and records what holds on your branch. The
[guide](https://zagrosi-code-nicodeen.docs7.io/parallel) is for the user.

`plugin_root` is the one the loaded nicodeen skill resolved.

## Before you start

- The plan is admitted. For a project of several, `--project-dir` in place of `--planning-dir` takes its ready units together.
- The user's changes are committed: workers start from `HEAD`. The plan itself need not be.
- You are on the branch the work should land on, not on `main`, and stay on it: each section becomes a merge commit there.
- See what can go on at once, and whether it pays:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" parallel plan --planning-dir "{planning_dir}" --target-dir "{target_dir}" --workers 4 --pretty
```

Where it does not pay, say so and build one section after another, unless the user insists. Each worker is a session
on the user's account. Take the number, hosts and models the user named.

## Build

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" parallel run --planning-dir "{planning_dir}" --target-dir "{target_dir}" --workers 4 --pretty
```

Workers run on your own host. `--host claude --host codex` lets both take turns, and `--model codex=NAME` picks a
model. Later calls remember it. It works until everything is in or something new has to be decided, which can
take an hour:

- In Claude Code, run it in the background and wait for the notice that it ended.
- In Codex, ask for approval to run it outside the sandbox: it writes beside the project and in `.git`, and starts
  agents that need the network. Add `--wait 8`, and run it again until it is done.

After a compaction or restart, the same command goes on where it was, and `parallel status` shows the picture
at any time. Meanwhile edit, commit and record nothing in this checkout, and leave the workers' folders alone.

## Decide

The command ends with exit code 1 and names what is yours to decide, each with the commands that settle it. Run it again
at once, so that the other sections go on, and settle these meanwhile, in Codex between two calls.

| It says | What to do |
|---|---|
| It changed a file that its section does not name | Read it. Small and needed: accept it with the reason. A file that every section adds to: let them all write it. Else send it back, and say what to do instead |
| It lost or took out lines of others, left a stand-in, weakened a check, or its test checks nothing | Send it back, unless its section asks for that |
| It recorded no failing run, and says why | Accept documentation, settings or a pure move, nothing else |
| Git ignores a file that it needs | Put the same into your checkout and accept it, or take it out of `.gitignore` and send it back |
| It asks something | Answer from the spec, architecture and code. Ask the user only where the answer changes what they get |
| It tried again twice, and still something is open | Read its change and words. Say what to do, or give it to a new agent. A wrong plan is yours to [amend](verification.md); the worker gets the new one |
| It waits for a ruling | Ask the user. Reopen it with the command shown once the plan says what they ruled |
| The depth of its plan asks for a review | Have a [fresh reviewer](../../nicodeen/references/providers.md) read the change. Send findings back, else bring it in with the review's status, artifact and model |
| Its host is at a limit, or needs the user first | The user chooses: sign in, wait, or take another host |
| No sign of life | Look into its folder: a long test run is no fault. Else end it, and send it back |
| No agent can have it, or its agent could not start | Repair the cause: commit changes, name what makes the environment with `--setup`, or list ignored settings that checks need in `.worktreeinclude` |
| Its host did not allow it something | If the section needs it, allow it with the command shown. For every worker, add it to `parallel run --host claude` after `--`, as in `-- --allowedTools "Bash(npx prisma *)"` |

Accept nothing only to get on. Never edit a worker's files, or merge or record its section by hand.

## Agents that you or the user start

For a host that cannot run alone, or a user who wants to watch: `parallel start` makes the worktrees, and prints a
sentence for a subagent and a line for a terminal. Give each subagent its sentence, word for word, all in one message.
In Claude Code the user first types the `/add-dir` line that it prints. Once they report:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" parallel merge --planning-dir "{planning_dir}" --target-dir "{target_dir}" --pretty
```

It brings in what holds and says what is open in the rest. `parallel resume` gives one the words to go on, and
`parallel start` hands out the next. nicodeen cannot see such an agent end: if one is gone without a report, say so
with `parallel stop --section NAME`.

## Finish

Once everything is in, the answer names the check of the whole plan. Go on with *Finish* in the
[implement skill](../SKILL.md): that check, the whole-change review, which also covers sections recorded as `deferred`,
and postflight. `parallel clean` removes worktrees that are left, and keeps each with work found nowhere else.
To build the rest yourself, free it first with `parallel stop --give-up`, or one with `parallel stop --give-up --section NAME`.

Tell the user what came in, which claims were false, what you accepted and why, and what it took: the first line of
`parallel status`.
