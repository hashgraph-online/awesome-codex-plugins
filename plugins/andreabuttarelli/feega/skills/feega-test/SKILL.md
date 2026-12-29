---
name: feega-test
description: Test a web app with AI personas through Feega. Use when the user asks to test their app or UX, find usability or UX problems, see who would buy or whether users get stuck, or run user tests with AI personas or agents.
---

# Feega test

Feega sends simulated visitors (personas) through the real pages of the running app. You are the brain of each persona; Feega draws the cursors, moods and report. Feega spends no model credits of its own.

Runs use the user's agent tokens: each persona takes up to 12 steps, each step is one model turn. Say so before the first run, and ask before running more than one team.

## 1. Feega is open on the project

Done when `feega_session` answers with this project and `feega_check` returns.

1. Call `feega_session`. If it says no editor runs, start one: `npx feega` in the app folder, in the background (`--no-open` if no browser is wanted), or the VS Code command "Feega: Open from current workspace".
2. If the MCP tools are missing, the user adds the local server: `claude mcp add feega -- npx -y feega mcp` (Cursor: `.cursor/mcp.json`, Codex: `~/.codex/config.toml`). `feega_team editors` lists the editors on this machine.
3. If the dev server is not running, `npx feega` starts it. For an app Feega cannot start, ask the user for the dev command.

## 2. Routes and flows

Done when you hold the list of routes and the main flows as `route -> goal`.

- Routes: `feega_check` with no `route` checks every static route and names them. Add routes that need params from the router files.
- Flows to cover: signup, pricing, checkout, and the key task of the product. Each becomes a persona goal with a `start` route.
- Feega has no tool to record a flow. The Flows canvas shows every page as a card; for a flow that needs a login or data, tell the user what to set up (a test account, "Sign in with your browser" on the card) before the run.

## 3. Personas

Done when 3 or 4 personas exist and the user has seen them.

- If `.feega/personas/` exists, read its `.md` files and use them.
- Otherwise draft 3 or 4 from the landing page and the README: different goals, devices and patience. Include one sceptic and one phone user. Save each as `.feega/personas/<slug>.md` and show the user the list.

```
---
name: "Dana, indie founder"
role: "Founder"
company_type: "Two-person SaaS"
goals: "Find out whether it replaces my current tool"
frustrations: "Hidden pricing, forced signup"
device: desktop
tech_savvy: 4
patience: 2
price_sensitivity: 4
would_pay: "Up to 20 a month"
---
Free notes: how she shops, what she distrusts.
```

`device` is `desktop`, `phone` or `tablet`; the levels are 1 to 5. Quote every text value. Slug: lowercase letters, digits and hyphens.

## 4. Run the tests

Done when every team has finished and its report is read.

A team is one run: up to 6 personas at once. Vary the mix between teams (other personas, or the same ones on phone then desktop). Run teams one after the other, at most 3 runs in total unless the user asks for more.

For each team:

1. `feega_swarm start` with `personas`: each has `goal`, and `name`, `device` (`desktop` or `phone`) and `start`, taken from the persona file. Pilot `agent` (the default). Flows must be open in the editor.
2. Loop `feega_swarm next`, decide one action as that persona, send it with `feega_swarm act`, until `feega_swarm next` says finished. The tool description carries the rules of play: follow them.
3. `feega_swarm report` returns the report as markdown.

`feega_swarm stop` ends a run early, on the user's word or when turns stop arriving.

## 5. Report to the user

Done when every item below is covered, each tied to a page and an element.

- Blockers: what stopped a persona, with page and element.
- Per persona: where they got stuck or gave up, and their mood low point.
- Buy or no buy: `would_buy`, `would_sign_up`, top objection and quote, per persona, then the count across teams.
- Top fixes, ranked by how many personas they hit. Each names the page, the element and, from `feega_screenshot look` on that route, the source `file:line`.
- Confirm a suspected technical cause with `feega_check` on that route before you list it.

End with the offer: "Fix with agent: I fix the top items in the source, then rerun the same team to compare." Edit only after the user says yes.
