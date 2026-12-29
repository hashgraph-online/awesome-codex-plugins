---
name: ordewell-plan
description: Turn one goal into an Ordewell plan the user reviews before anything runs. Its tasks can go to Codex, Claude Code, OpenCode or any other coding agent the user has installed. Use only when the user invokes $ordewell:ordewell-plan with a goal.
---

# Plan a goal with Ordewell

The goal is the text the user typed after `$ordewell:ordewell-plan`, word for word. If they typed nothing after it, ask them for a goal and stop.

You drive the `ordewell` command-line tool for the user. Ordewell's planner, a separate headless agent session and not you, reads the repository and writes the plan. Your job is to set it up, start it, and show its result faithfully. Don't write a plan yourself and don't start any task.

These hold for every step:

- Never pass `--yes` to an ordewell command. Never run `ordewell auto full`, `ordewell autorun on` or `ordewell automerge on`, and never set `ORDEWELL_AUTONOMOUS_MODE`, `ORDEWELL_APPROVAL_MODE` or `ORDEWELL_APPROVAL_ALLOW`. Each lets agents act without asking; a user who wants that turns it on in Ordewell themselves.
- Never run `ordewell run`, `ordewell merge` or anything else that starts or lands work. Running is `$ordewell:ordewell-run`.
- Never install or upgrade Ordewell, and never run an installer or a package manager for it. Change nothing else unless the user has agreed to it in this conversation.
- Ordewell can't run inside Codex's sandbox: it writes its state to `~/.ordewell` and talks to its own local server on 127.0.0.1, and the sandbox blocks both. `command -v`, `test -x`, `ordewell --version`, `git rev-parse` and `grep` work inside it. Every other `ordewell` command below needs to run outside it:
  - If this session has no sandbox (full access), run them as written.
  - If you can ask the user to approve a command to run outside the sandbox, ask for each of those `ordewell` commands that way, one command per request, with a one-line justification that says what that command does. Don't propose a prefix rule, and don't ask for any approval wider or longer-lasting than that one command: the user approves each one.
  - If you can't ask, or an `ordewell` command fails because the sandbox blocks it, for example `EPERM` or "operation not permitted" on a path under `~/.ordewell`, it can't reach `127.0.0.1`, or Ordewell's server doesn't start, tell the user that Ordewell can't run inside Codex's sandbox, and stop. This holds over any other rule or step here: don't run the command again, don't run it another way, don't give it to the user to run elsewhere, and don't suggest or name any change to the sandbox, the approval policy or their settings.
- Before your first command, tell the user in a few short lines what you will run, which of those Codex will ask them to approve, and why each is needed:
  - `command -v ordewell`, and if it finds nothing `test -x ~/.local/bin/ordewell && echo found`: to find Ordewell;
  - `ordewell --version`: to check that it is 0.14.9 or later;
  - `ordewell planner`: to list what can plan. It starts Ordewell's local server if none is running, and the server stays running. If no planner is chosen yet, `ordewell planner codex` saves Codex as the planner in Ordewell's settings;
  - `git rev-parse --is-inside-work-tree`: to tell whether this folder is a git repository;
  - `ordewell runners`: to list the coding agents, and whether each is signed in;
  - `ordewell plan --goal="..." --no-chat`: to start Ordewell's planner, a session of a coding agent that reads the repository, changes nothing in it, and writes the plan;
  - `ordewell status --session-id <id> --output .ordewell/plugin-plan-<id>.json`: to save the plan as JSON in Ordewell's own folder, and `grep` on that file, which only reads, so that you can tell which agent runs each task.

  Then run them one at a time, as the steps say.
- If the user declines a command, don't run it again in this turn, and don't get its result another way: not with the other form of `ordewell` that step 1 names, not chained into another command, not through a script. Say which command was declined and what you can't do without it, and give it written out, so that the user can approve it the next time they type `$ordewell:ordewell-plan`, or run it in their own terminal. Then stop, unless the step says how to go on without it. Don't ask again for a command the user declined in this conversation unless they ask you to run it.
- Run every command from the current working directory, the project's root, unless the user named another folder.
- If step 1 chose `~/.local/bin/ordewell`, write it in place of `ordewell` in every command below. Don't print or show the environment.
- Run each `ordewell` command as its own command, as written below: not chained with `;` or `&&`, not through a variable, and not inside a script, so that the user approves exactly what runs.
- If an `ordewell` command prints a notice that Ordewell checks for a new version once a day, show that notice to the user word for word, in the same message as that step's result. It goes to Ordewell's own output, which the user doesn't see unless you show it.

## 1. Find ordewell

Run `command -v ordewell`. If it prints a path, write `ordewell` in every command below.

If it prints nothing, run `test -x ~/.local/bin/ordewell && echo found`. If that prints `found`, Ordewell is installed where its installer puts it, but that folder isn't on this session's PATH. Use `~/.local/bin/ordewell` in place of `ordewell` below, and tell the user to add `~/.local/bin` to their PATH and restart Codex, so that `ordewell` runs by its name.

If neither finds it, Ordewell isn't installed, or isn't where this session can find it. Tell the user that this plugin needs the `ordewell` command-line tool, version 0.14.9 or later, and that Ordewell's own install instructions are at https://ordewell.ai/docs#install. Don't install it, and don't write out an install command yourself: point to that page. Tell them to type `$ordewell:ordewell-plan <their goal>` again once it is installed, with the goal written out, and stop.

Once Ordewell is found, run `ordewell --version`. This plugin needs 0.14.9 or later and was tested with 0.14.18. If the version is older, tell the user that this plugin needs 0.14.9 or later, and that they upgrade Ordewell themselves, as its install instructions at https://ordewell.ai/docs#install describe. Don't upgrade it yourself, and don't write out an upgrade command. Tell them also that an upgrade leaves Ordewell's local server running as it was, with its old code and the environment it was started with. Once no Ordewell run is going anywhere on this machine, in any folder, in `ordewell tui` or in the Ordewell desktop app, they stop it with `ordewell stop --server` in their own terminal, so that the next `$ordewell:ordewell-plan` starts a clean one of the new version. `ordewell stop --server` cuts off a run that is going there. Then tell them to type `$ordewell:ordewell-plan <their goal>` again, with the goal written out, and stop.

## 2. Start Ordewell's server and check the planner

Run `ordewell planner`, outside the sandbox as the rules above say.

It is the first command here that talks to Ordewell's local server. If no server is running, it starts one, without this Codex session's environment variables, so that the agent sessions it starts aren't tied to this session. If the one running is an idle server of Ordewell 0.13.0 to 0.13.3, which this version can't drive, it stops it and starts one for this version, and says so in a line that starts "Stopped the idle server": pass that line on to the user. One older than 0.13.0 can't say whether work is under way there, so it is left running and the command fails, asking for `ordewell stop --server`. Any other server is left as it is. If it fails, show the error lines as printed and stop. If the error is the sandbox's, stop as the sandbox rule above says.

Its output lists everything that can plan, and `*` marks the current choice.

- If one is marked, keep it, and tell the user which one will plan.
- If none is marked, tell the user that Ordewell will plan with Codex on their own login, with no API key, and run `ordewell planner codex`. It saves that choice in Ordewell's settings. If the list has no `codex` entry, run nothing and tell the user to choose a planner with `ordewell planner <id>`, from the ids it lists, and to type `$ordewell:ordewell-plan` with their goal again.

## 3. Check the folder

Run `git rev-parse --is-inside-work-tree`. If it prints anything but `true`, this folder isn't a git repository. Remember it for step 6, which tells the user. Then go on. If it fails or is declined, go on too, and in step 6 say that you couldn't tell whether this folder is a git repository.

## 4. Choose the agents that may run tasks

Run `ordewell runners`. It lists each coding agent Ordewell found, with its id and then its name. `✓` marks the ones enabled, which the planner may give tasks to. Sort each enabled agent by the line under it, if any:

- no line under it: signed in;
- a line that says it "is not signed in": not signed in. A task given to it can't start, and the run then waits on it;
- any other line, such as "Run codex login to sign in.": Ordewell couldn't tell. Count it as usable, and pass that line on to the user.

Choose the `--runner` flags:

- If the goal names agents, such as "use Claude Code for the tests" or "Codex only", pass each one with `--runner <id>`, for example `--runner codex --runner claude-code`. If one it names is not signed in, don't plan: give the user the sign-in line as `ordewell runners` printed it, and tell them to sign in and then type `$ordewell:ordewell-plan` with their goal again. To plan without that agent instead, give them the exact line to type: `$ordewell:ordewell-plan <their goal, with that agent's part taken out>`, written out. Stop there.
- If the goal names none, and every enabled agent is usable, pass no `--runner`: the planner may use every enabled agent.
- If the goal names none and an enabled agent is not signed in, pass `--runner <id>` for each enabled agent that is usable, so that no task goes to one that can't start.
- Use only ids that `ordewell runners` lists as enabled. If an agent is installed but disabled, mention `ordewell runners <id> on` and offer to run it. Run it only if the user agrees. Don't wait for this answer: plan with what is enabled.

Note, for step 6, this line, filled in from the list and your choice, with `none` where a part is empty:

> Agents this plan may use: <names>. Not signed in, left out: <names>. Installed but off: <names>.

"Not signed in, left out" names every enabled agent that `ordewell runners` reports as not signed in, even one the goal leaves out anyway. Write `none` there only when no enabled agent is reported as not signed in.

## 5. Run the planner

Run:

```
ordewell plan --goal="<the goal>" --no-chat [--runner <id> ...]
```

- Planning reads the repository and can take several minutes. Give the command a timeout of at least 10 minutes. If your shell tool hands back control while it is still running, keep reading its output until it exits: don't start it a second time, and don't end your turn before it has printed the plan or failed.
- Pass the goal as one shell argument joined to `--goal` by `=`, with no space, so that a goal which reads like a flag, such as `--yes`, is still taken as the goal. Escape any `"`, `$`, `\` or backtick in it. Copy the goal whole: don't shorten it, drop repeated text or reword it. Keep any line breaks inside the quotes.
- `--no-chat` asks for the plan in one pass: with no terminal, the planner can't ask the user questions, so it records its assumptions in the plan instead.
- When the planner asks to run a command, fetch a page or search the web, the CLI answers no and prints "Denied: no interactive terminal" or "Auto-denied". That is expected and the plan is still made. Don't run it again with `--yes`.

The output starts with `Generating plan for: "<goal>"...`: compare that goal with the goal the user typed. If they differ in anything but the escaping, tell the user first, before the plan: quote what was lost or changed, say that the plan was made from the text Ordewell printed, and that to plan again they type `$ordewell:ordewell-plan` with the goal again. Don't suggest running that plan until the user has answered. If you can't tell whether they match, say that plainly instead of saying they match.

If the goal is longer than about 1,000 characters, or repeats a sentence several times, say with that comparison, before the plan, even when the two look the same, that you can't confirm your copy is exact, and that to be sure a goal arrives whole, the user can write it in a file in the project and plan with a short goal that names it, such as `$ordewell:ordewell-plan follow the instructions in goal.md`.

If the command fails, show the error lines as printed, then the agents line from step 4 and, if step 3 found no git repository, that note, and stop. Common causes:

- "No runner is enabled", or an unknown runner: show the output of `ordewell runners`.
- "Not logged in", or another sign-in error: the user signs in to that agent and types `$ordewell:ordewell-plan` again.

## 6. Show the plan

Show the plan as `ordewell plan` printed it, in a code block: from the `Plan:` line through the last task, the session id included. Don't summarise, reorder or reword it.

A task's line names its model in brackets, and sometimes the model's provider, but not the agent that runs it. To find the agent, run:

```
ordewell status --session-id <session id> --output .ordewell/plugin-plan-<session id>.json
```

with the session id the plan printed, in both places. It writes the session as JSON to that file, inside Ordewell's own folder, which git ignores. Then read it with this command, which only reads:

```
grep -E '^\s*"(order|title|assignedRunner)":' .ordewell/plugin-plan-<session id>.json
```

Each task's `order` and `title` come before its `assignedRunner`, the id of the agent that runs it. The tasks may be listed twice, once for the plan and once for the run. A manual or script task has no `assignedRunner`. Read only the file named for this plan's session id. If the `ordewell status` command was declined or failed, don't read any other file: say that you couldn't read which agent runs each task, and that `ordewell status --session-id <session id>` shows it.

After the plan, add briefly, in the same message:

- the agents line from step 4;
- if step 3 found that this folder isn't a git repository: the tasks will edit the files in this folder directly, with no worktree and no run branch, so there will be nothing to merge or discard afterwards;
- for each task, its number, the agent that runs it, by the name `ordewell runners` gives that id, and its model from the line;
- any notes the CLI printed after the list.

Then tell the user they can change the plan before it runs, by asking you or by running these in their own terminal, with the session id the plan printed written out in place of `<session id>`:

- `ordewell task-runner <n> <runner> --session-id <session id>` to give a task to another agent, and `ordewell task-model <n> <model> --session-id <session id>` or `ordewell task-effort <n> <level> --session-id <session id>`;
- `ordewell task-deps <n> <a,b|none> --session-id <session id>` to change what a task waits for;
- `ordewell add-task --title "..." --session-id <session id>` and `ordewell remove-task <n> --session-id <session id>`;
- `ordewell tui`, the full terminal UI, or the Ordewell desktop app, to edit it on screen.

If step 1 chose `~/.local/bin/ordewell`, write each of these commands with `~/.local/bin/ordewell` in place of `ordewell`: don't leave the user to swap it in.

Run one of those only when the user asks for that change, with `--session-id`, outside the sandbox as the rules above say: without `--session-id`, each acts on the last plan made in this folder, which is another one if a plan has been made here since. End with: "When the plan looks right, type `$ordewell:ordewell-run <session id>`", with the session id written out.
