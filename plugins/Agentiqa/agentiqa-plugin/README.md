# Agentiqa CLI Plugin

Test your agents for safety and quality: check files your agent wrote, test web apps your coding agent builds. Free with Community Edition.

Agentiqa is an AI Quality System for production AI agents and web apps. This plugin brings the Agentiqa CLI into Claude Code, Cursor and Codex: an AI agent tests your web app like a real user, can call your API endpoints with the same login session, and reports bugs with reproduction steps, screenshots, and video when ffmpeg is available. Save the checks that matter as test plans and re-run them before each release. It can also test an agent you built: give the agent a task, then check the files and folders it wrote.

Use it from a coding agent (Claude Code, Cursor, Codex) or from a terminal: `npx -y agentiqa@latest`

## What it tests

- **Web apps:** `agentiqa explore` opens your app in a real browser and works through it like a user; `agentiqa run` re-runs your saved test plans.
- **APIs behind the app:** during a test, the agent can send HTTP requests to your endpoints with the browser's login session, to set up test data or to check what the API holds after a UI action.
- **An agent you built:** `agentiqa agent connect` links a command that takes a task and writes files. A run gives it a task and checks what changed in the files and folders you name. See [Test an agent you built](#test-an-agent-you-built).

## Test an agent you built

An agent project tests an agent instead of a URL: a command that takes a task and writes files. You connect it from the CLI, on the machine where the agent runs.

```bash
npx -y agentiqa@latest login
npx -y agentiqa@latest agent connect --talk "node agent.cjs {message}" --watch out
```

`node agent.cjs {message}` is the example agent from the guide. Put your own agent's command there, and the folder it writes to after `--watch`.

Then write a plan as a JSON file, save it with `agentiqa plan save --file plan.json --project <project-id>`, and run it with `agentiqa run --project <project-id> --plan-id <plan-id>`. The app shows the project, its plans and its runs.

Today, agent tests run from the CLI on the machine where your agent runs and check the files and folders your agent writes. The CLI side supports macOS and Linux; on Windows, use WSL.

The agent's own reply is shown next to the result, as its claim, not as evidence. A check with nothing to observe is reported as "not confirmed".

Step by step: [Test an agent: the guide](https://docs.agentiqa.com/docs/guides/agent-projects?utm_source=github&utm_medium=readme&utm_campaign=plugin&utm_content=agent-guide)

## Plans

Start free with Community Edition: 20 runs a month, no credit card to sign up.

- **Community (free):** 20 runs a month.
- **Pro ($39/month):** more runs a month.
- **Teams and businesses:** on request.

See [pricing](https://agentiqa.com/en/pricing?utm_source=github&utm_medium=readme&utm_campaign=plugin&utm_content=pricing).

## What it finds

- Visual bugs (layout issues, overflow, contrast problems)
- Logical bugs (broken validation, stale state, wrong behavior)
- UX issues (confusing flows, missing feedback)
- Accessibility problems
- Failed API requests during a UI flow
- For an agent you built: checks you write can look for a false "done", wrong data, duplicate writes and partial writes in the files it writes

Each issue includes severity, category, confidence score, and step-by-step reproduction instructions.

[Learn more](https://agentiqa.com/en?utm_source=github&utm_medium=readme&utm_campaign=plugin&utm_content=learn-more)

## Install

### Claude Code

```
/plugin marketplace add Agentiqa/agentiqa-plugin
/plugin install agentiqa@agentiqa
```

### Cursor

```
/add-plugin https://github.com/Agentiqa/agentiqa-plugin
```

### Codex CLI

```bash
codex plugin marketplace add Agentiqa/agentiqa-plugin
```

### Other / Terminal

```bash
npx -y agentiqa@latest login
npx -y agentiqa@latest explore "Test the signup flow" --url http://localhost:3000
```

Or install it globally: `npm install -g agentiqa`

## Example

### Coding Agents

Once the plugin is installed, ask the assistant in natural language — it picks the right command for the request.

Open-ended discovery runs `agentiqa explore`:

> "Test the login page for bugs"

> "QA the checkout flow on http://localhost:3000/checkout"

Fixed, enumerated, or repeatable checks (and regression re-checks) run `agentiqa run` against a saved or local test plan:

> "Re-run my checkout regression plan against http://localhost:3000"

> "Verify these steps: log in, add the Pro plan to the cart, check the cart shows it"

For an agent you built, ask for a plan; the assistant writes it with you and runs commands only when you ask:

> "Write a plan for my agent project: it writes its answer to out/answer.txt"

> "Connect my agent (`node agent.cjs {message}`, it writes to `out/`) as an Agentiqa agent project"

The skill runs the command in the background and presents results when done:

```
Done — 12 actions, 0 issues in 84s
Verdict: ship
Artifacts: /tmp/agentiqa-abc123 (12 screenshots)
```

### Re-run saved plans

Re-run the test plans you saved, picked by label, then read the verdicts:

```bash
agentiqa run --label-ids regression
agentiqa runs get <plan-id>
```

In the [Agentiqa app](https://agentiqa.com?utm_source=github&utm_medium=readme&utm_campaign=plugin&utm_content=home), open **Run from CLI** for a project, tick the labels you want, and copy the generated command.

### Review results

After a run, `agentiqa review` shows what AI Quality Manager found. You approve or reject each item.

## Setup details

### For video recording (optional)

Install ffmpeg to enable video recording of test sessions:

```bash
brew install ffmpeg
```

Without ffmpeg, tests still work — screenshots are saved as fallback.

## Links

- [Agentiqa](https://agentiqa.com?utm_source=github&utm_medium=readme&utm_campaign=plugin&utm_content=home)
- [CLI docs](https://docs.agentiqa.com/docs/cli)
- [Test an agent: the guide](https://docs.agentiqa.com/docs/guides/agent-projects)
