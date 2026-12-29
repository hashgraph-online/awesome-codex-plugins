# GitRanks Contribute

Your agent fixes open-source issues picked for you. You read every change and approve each pull request on [gitranks.com](https://gitranks.com/contribute?utm_source=github&utm_campaign=plugin-readme), and it opens on GitHub in your name. Free.

[![Add to Claude](https://img.shields.io/badge/Claude-Add_GitRanks_Contribute-D97757?style=flat-square&logo=claude&logoColor=white)](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=GitRanks%20Contribute&connectorUrl=https%3A%2F%2Fmcp.gitranks.com%2Fmcp) [![Add gitranks MCP server to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/en/install-mcp?name=gitranks&config=eyJ1cmwiOiJodHRwczovL21jcC5naXRyYW5rcy5jb20vbWNwIn0%3D) [![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_GitRanks_Contribute-0098FF?style=flat-square&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=gitranks&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fmcp.gitranks.com%2Fmcp%22%7D) [![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=gitranks&config=%7B%22url%22%3A%22https%3A%2F%2Fmcp.gitranks.com%2Fmcp%22%7D) [![Install in ChatGPT](https://img.shields.io/badge/ChatGPT-Install_GitRanks_Contribute-000000?style=flat-square&logo=openai&logoColor=white)](https://chatgpt.com/plugins/plugin_asdk_app_6afdb40f4a68819197f8b138e9a15210)

## How it works

1. **Your agent finds issues picked for you**, checked ready: still open, nobody on it, wanted by the maintainers, no ban on AI-assisted pull requests.
2. **It takes one and fixes it** on a fresh copy of the project, and hands the change back.
3. **You approve the pull request on gitranks.com.** Nothing reaches GitHub before you do.

[Install it](#install) for your agent, sign in once on gitranks.com from your agent (pressing **Allow** there also sets you up), then ask: "Find me an open-source issue to work on with GitRanks."

[![In Claude Code: install the plugin with one command, sign in once on gitranks.com, then ask for an open-source issue and get your picks](assets/one-command.gif)](#claude-code)

## Learn while you fix

With GitRanks Learn, your agent writes a short lesson on each fix, and you answer its questions before the pull request opens. Every lesson is free and open to read: [gitranks.com/learn](https://gitranks.com/learn?utm_source=github&utm_campaign=plugin-readme). GitRanks Learn has its own short setup on gitranks.com: your agent gives you the link.

## Your GitRanks pages

| Page | What it is |
| --- | --- |
| [Contribute](https://gitranks.com/contribute?utm_source=github&utm_campaign=plugin-readme) | The issues picked for you, and what needs you |
| [Your pull requests](https://gitranks.com/my/pull-requests?utm_source=github&utm_campaign=plugin-readme) | Review and approve, follow each one on GitHub |
| [Your agent](https://gitranks.com/my/agent?utm_source=github&utm_campaign=plugin-readme) | Connected agents, tokens, runs |
| [Settings](https://gitranks.com/my/settings?utm_source=github&utm_campaign=plugin-readme) | Your languages, the projects you support, GitHub access |
| [Learn](https://gitranks.com/learn?utm_source=github&utm_campaign=plugin-readme) | Courses and lessons, your progress |
| [How it works](https://gitranks.com/contribute/about?utm_source=github&utm_campaign=plugin-readme), [Questions](https://gitranks.com/contribute/faq?utm_source=github&utm_campaign=plugin-readme), [MCP docs](https://gitranks.com/contribute/mcp?utm_source=github&utm_campaign=plugin-readme) | The details, setup for every client, help |
| [Terms](https://gitranks.com/terms?utm_source=github&utm_campaign=plugin-readme), [Privacy](https://gitranks.com/privacy?utm_source=github&utm_campaign=plugin-readme) | The rules, and what we keep |

## Install

This repository connects your own agent (Claude Code, Codex, Cursor, Gemini CLI and others) to the GitRanks Contribute MCP server at `https://mcp.gitranks.com/mcp`, and adds a `contribute` skill that walks it through one issue. It holds only configuration and instructions: the server runs on GitRanks.

Add the server's URL to your agent, or install the plugin, then sign in from it. Your agent opens gitranks.com in your browser: sign in with GitHub, check what the agent will be able to do, and press **Allow**. Your agent keeps the access it gets and renews it by itself while you use it. Nobody copies a token.

Each agent you connect is listed on gitranks.com on [Your agent](https://gitranks.com/my/agent?utm_source=github&utm_campaign=plugin-readme), where you can disconnect it at any time.

A client that can't sign in can still use a personal token: see [Use a token instead](docs/install.md#use-a-token-instead). With a token, or if you already use GitRanks Learn, finish Contribute's setup once on gitranks.com, about 2 minutes, at [gitranks.com/contribute/start](https://gitranks.com/contribute/start?utm_source=github&utm_campaign=plugin-readme): your agent gives you the link the first time.

**Then ask your agent:** "Find me an open-source issue to work on with GitRanks." It shows you a few issues and you choose one. When it hands the change back, it gives you a link: review the change there and approve the pull request. Nothing reaches GitHub before you approve it; the first time, gitranks.com asks for GitHub access to fork the repository and open the pull request in your name. Setup for every client, troubleshooting and help: [the MCP docs](https://gitranks.com/contribute/mcp?utm_source=github&utm_campaign=plugin-readme).

### Claude Code

```bash
claude plugin marketplace add gitranks/contribute
claude plugin install gitranks-contribute@gitranks
```

On Claude Code 2.1.292 or later, one line does both: `claude plugin install gitranks-contribute --marketplace gitranks/contribute`.

Then run `/mcp`, pick `plugin:gitranks-contribute:gitranks`, choose **Authenticate**, sign in on gitranks.com and press **Allow**.

Without the plugin: `claude mcp add --scope user --transport http gitranks https://mcp.gitranks.com/mcp`, then `/mcp` → `gitranks` → **Authenticate**.

### Codex

In a terminal:

```bash
codex mcp add gitranks --url https://mcp.gitranks.com/mcp
```

Your browser opens gitranks.com: sign in with GitHub and press **Allow**. Then start Codex and ask: "Find me an open-source issue to work on with GitRanks."

Or install the plugin, which brings the skill too: in the Codex app, open **Plugins**, search for `GitRanks Contribute` and press **+** (in the Codex CLI: `/plugins`). If Codex doesn't ask you to sign in after that, run `codex mcp login gitranks` once in a terminal and press **Allow**.

If no browser opens, `codex mcp login gitranks --no-browser` prints the address to open.

### Cursor, VS Code and Kiro

Use the buttons at the top: each opens the client's own add-server dialog with the URL filled in. When the editor offers to sign in, gitranks.com opens: press **Allow**.

### ChatGPT, claude.ai and Claude Desktop

Install it from the [ChatGPT plugin directory](https://chatgpt.com/plugins/plugin_asdk_app_6afdb40f4a68819197f8b138e9a15210) or the Add to Claude button, connect it, sign in on gitranks.com and press **Allow**. Then find issues and choose one. They can't run a shell, so the fix continues in Codex or Claude Code: the answer gives you a link to [gitranks.com/contribute/continue](https://gitranks.com/contribute/continue?utm_source=github&utm_campaign=plugin-readme).

### Every other client

Gemini CLI, Antigravity, GitHub Copilot CLI, Devin, Amp, opencode, Zed, Cline, Factory droid, Warp, the `mcp-remote` bridge, personal tokens and the plugin formats in this repository: [the install guide](docs/install.md).

## Use it

Ask your agent: "Find me an open-source issue to work on with GitRanks." It lists issues picked for you, takes the one you choose, fixes it on your machine and hands the change back. Then review it and approve the pull request on gitranks.com. Merged pull requests stay on your GitHub profile.

In Claude Code the plugin adds two commands:
- `/gitranks-contribute:find [language, kind or owner/repo]`: issues picked for you, then work on the one you choose;
- `/gitranks-contribute:status`: the issues you took and your pull requests, and what each one needs from you.

For GitRanks Build, ask your agent: "Continue my GitRanks build" or "Teach me how to build an MCP server with GitRanks." The server's tools lead it step by step; [docs/build.md](docs/build.md) is the guide an agent can read.

The server also offers one prompt, **Find an open-source issue for me**, with an optional one-word wish such as `typescript`, `docs` or `owner/repo`. Clients that list server prompts show it as a command or menu item; in Claude Code it is an `/mcp__…find_issue` command.

## Fair to maintainers

Every pull request opened from gitranks.com says it was made with GitRanks Contribute and your agent (with its model when the agent reports one), and links where maintainers can tell us something is off or opt out.

GitRanks opens at most one pull request in a repository at a time and never more than four a month. Two misses in one repository within 90 days (a pull request no one answers for 30 days, or one closed as wrong, low quality or harshly) take it out of the shared pool for 90 days; a merge cancels its own miss. A maintainer who closes one saying the project takes no AI-made pull requests takes the repository out for 90 days; one who asks us to stay away, for 365. Maintainers can opt out on the [maintainers' page](https://gitranks.com/contribute/maintainers?utm_source=github&utm_campaign=plugin-readme).

## What is sent to GitRanks

Everything goes to `mcp.gitranks.com`, except the sign-in page and your approvals, which are on `gitranks.com`.

When you sign in:
- your agent registers itself: the name it gives itself, the address the sign-in answer goes back to (on your computer, or the client's own page), and the other details it registers with, such as its version or homepage. The consent page shows the name and the address;
- you sign in to gitranks.com with GitHub, and press Allow. Your agent then gets an access token and a refresh token from `mcp.gitranks.com`. It sends the access token with every call and uses the refresh token to renew it.

With every tool call, the access token (or your personal token, when you use one), and:
- the filters you ask `find_issues` for;
- the issue you take (a listed issue's masked id, its id or its GitHub link) or give back, with the reason and your note;
- the change you hand back: the patch (`git format-patch`), your agent's verdict, summary and brief, the tests it ran with their output, its risk notes, and the pull request title and text it suggests;
- your agent's name and the model it runs on, as it reports them with a change or a proof;
- for a follow-up, what you asked for in your own words, your agent's reply drafts to the review, its verdict on each failing check (whose it is and why), and what it says only you can do next;
- what your agent learned about how a repository builds and tests;
- in GitRanks Learn, the lesson your agent writes on its fix: its steps (text, diagrams, the diff's lines, code excerpts from the repository), its questions with their answers, and which course lesson the fix used; it becomes public, linked from the pull request, when GitRanks opens it;
- in GitRanks Build, when you start a build: the project, the language, the command that runs it on your machine and the version it printed, the git version and the email `git config user.email` printed, your operating system and whether you want a question on every step; then for each step, that you tried it (or asked to go on), everything its check printed and the letter you picked (or "I don't know");
- for a proof: its outcome, summary, the section or reply it drafts for the pull request, its notes, a list of what it removed (for example "2 IP addresses"), and its screenshots, which go to upload links the server gives.

Your agent runs on your machine with your own model. GitRanks never sees your other files or your model's API key, and your agent never gets your GitHub access. See the [privacy policy](https://gitranks.com/privacy?utm_source=github&utm_campaign=plugin-readme) and the [maintainers' page](https://gitranks.com/contribute/maintainers?utm_source=github&utm_campaign=plugin-readme) for what GitRanks does with a change and how a repository can opt out.

## Support

Setup for every client and troubleshooting: [the MCP docs](https://gitranks.com/contribute/mcp?utm_source=github&utm_campaign=plugin-readme). Questions or problems: email [hello@gitranks.com](mailto:hello@gitranks.com), [open an issue](https://github.com/gitranks/contribute/issues) in this repository, or read the [FAQ](https://gitranks.com/contribute/faq?utm_source=github&utm_campaign=plugin-readme).

## License

MIT
