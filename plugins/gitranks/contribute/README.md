# GitRanks Contribute

Contribute to open source on GitHub: find open-source issues worth fixing and open the pull request with your own coding agent.

After installing, say: `gitranks`

## Install

| Tool | Install | Sign in once | Then say |
| --- | --- | --- | --- |
| Claude Code | `claude plugin install gitranks-contribute --marketplace gitranks/contribute` | Type `/mcp`, choose `plugin:gitranks-contribute:gitranks`, then **Authenticate** | `gitranks`, or `/gitranks-contribute:gitranks` |
| Codex | `codex plugin marketplace add gitranks/contribute`, then `codex plugin add gitranks-contribute@gitranks` | In the terminal: `codex mcp login gitranks`, then press **Allow** in the browser that opens. Then start Codex | `gitranks`, or `@GitRanks Contribute` |
| GitHub Copilot CLI | `copilot plugin marketplace add gitranks/contribute`, then `copilot plugin install gitranks-contribute@gitranks` | Type `/mcp auth gitranks` | `gitranks`, or `/gitranks` |
| VS Code with Copilot | Run **Chat: Install Plugin from Source** from the Command Palette and enter `gitranks/contribute` | Say `gitranks`. When VS Code asks you to sign in to it, allow that and press **Allow** on the page that opens | `gitranks`, or `/gitranks-contribute:gitranks` |

Every other tool, and what to do when something does not work: [the install guide](docs/install.md).

The sign-in opens gitranks.com in your browser: sign in with GitHub and press **Allow**. It asks for your GitHub profile and email only. Best started in an empty folder, with `git` and the [GitHub CLI](https://cli.github.com) signed in to the same GitHub account.

## How it works

1. You say `gitranks` and see one open-source issue worth fixing, why it is a good one, and what you can say next.
2. You start it. GitRanks holds the issue for you, and your agent reads the whole thread.
3. Your agent makes the fix in a fresh copy on your computer and runs the project's tests.
4. It shows you what it changed and what it will post. The skill tells it to wait for your yes, then to open the pull request from your own GitHub account.
5. GitRanks follows the pull request. Say "What do my pull requests need?" and your agent helps with reviews, failing checks and conflicts.

## What your agent can call, and what your client asks

GitRanks has these fourteen tools. The plugin approves none of them ahead: your client asks before it uses them as it is set to. None of them writes on GitHub or on your computer.

| Tool | What it does | What GitRanks stores |
| --- | --- | --- |
| `home` | Shows what needs you, or one issue worth fixing | Which issue you were shown, and the version of the skill |
| `list_issues` | Shows a list of issues | Which issues you were shown |
| `get_issue` | Shows one issue in full | That you opened it |
| `start_issue` | Holds an issue for you, so nobody else can start it on GitRanks | That it is yours, and which GitHub login this computer uses |
| `skip_issue` | Hides an issue from you and shows the next one | The issue, and the reason if you gave one. It stays hidden until you ask in the settings to see skipped issues again |
| `release_issue` | Gives an issue back, so others can start it | The reason, and a sentence if there is one |
| `prepare_pull_request` | Shows you the change before anything is sent | The title, how many files and lines changed, the commands of your checks and which passed, and the commands that install, build, test and lint the project, for your next work there. When a pull request did not open, only a count of the step that was refused |
| `report_pull_request` | Tells GitRanks the address of your pull request | The address. GitRanks follows that pull request from then on |
| `my_pull_requests` | Shows your pull requests and what each one needs | When you started to work through them, if you asked for that |
| `get_pull_request` | Shows what one pull request needs | Nothing new |
| `report_resolution` | Records what was done about a review, a failing check or a conflict | What was done, how many commits and replies were sent, the last commit's id, and a sentence on a check that fails for another reason |
| `answer_fair_use` | Sends your answer when GitRanks asks you something | Your answer |
| `get_settings` | Shows your settings | Nothing new |
| `update_settings` | Changes your settings. It can turn emails off, remove your address, send an email with a code to a new address, and show skipped issues again | What you chose |

These limits hold whoever makes the calls: 3 issues held at once, 10 starts a day, 30 issues skipped a day, 10 changes of settings a day and 20 pull requests reported a day.

The plugin approves no shell command ahead either. Your client asks for each as it is set to. The skill tells your agent to change nothing on GitHub before your yes: no fork, push, pull request, reply or close.

What comes next is yours to choose. In Claude Code and Copilot most steps come as a question: pick an answer, or type your own. A list of issues is plain text: type a row's number. In Codex the choices stand in the last line: type one. Nothing goes to GitHub before you pick that step yourself or tell your agent to do it, such as "open the pull request". To pick answers in Codex too, run `codex features enable default_mode_request_user_input`. A step on GitHub is typed there all the same.

What each client asks today. The counts are from single sessions on 30 and 31 December, with earlier versions of the skill, which approved GitRanks' own tools ahead:

- **Claude Code in a terminal, automatic mode:** In auto mode Claude Code normally does the work without permission questions. GitRanks still waits for your yes before it opens a pull request.
- **Claude Code in a terminal, ask-every-time mode:** Claude Code asks before each GitRanks step, each command and each file change. We counted about 20 questions for a small fix. It also asked before it loaded the skill, only because that skill approved tools ahead. This one approves none, so we expect that question to go.
- **GitHub Copilot in a terminal:** it asks before it uses GitRanks' own tools, and before most commands and each file change. We have not counted yet how many questions that makes for a small fix.
- **Codex, in a terminal and in VS Code, set to ask for approval:** it asks before each command that needs the network: about four questions for a small fix, and one more to send it. Files and commits in the work folder brought no question. It can also ask before an issue is given back or a setting is changed.
- **GitHub Copilot in VS Code:** it asks before it uses GitRanks' own tools here too. In one session it was ten questions for a small fix, and two more to send it. File changes brought none.
- **Claude Code in VS Code, ask-every-time mode:** it asks about the same things as in a terminal. We counted at least 24 questions in one session that started two issues and fixed one of them. We have not counted its automatic mode there.

Claude Code also asks once per folder whether you trust it. The answer it marks first is "No, exit", so choose yes before you press Enter. Another client may ask that too.

## What GitRanks receives

Your agent runs on your computer with your own model. The plugin is one skill (a text file) and the address of one server, `https://mcp.gitranks.com/mcp`. It has no hook and no script.

GitRanks' answers hold text to show you, your choices, facts about the issue, text from GitHub marked as data, and steps in words for your agent. They hold no script. An answer may repeat the install, build and test commands your agent reported before, as a record.

- **When you sign in:** your GitHub login, profile and verified email, and your tool's name and the address its sign-in answer goes back to.
- **When you look for an issue:** what you ask for, the programming languages of the project open in your tool, the version of the skill, and which issues you opened, started, passed over or gave back, with the reason and a sentence if there is one.
- **When you start one:** the GitHub login that `git` or `gh` uses on your computer, and which of them can push and open a pull request.
- **For a pull request:** its title, the names of the changed files with their line counts, the commands and tests that ran and whether they passed, why one could not run, and the pull request's address. If it could not be sent, which step was refused and the words of the refusal, which can name a folder on your computer. GitRanks shows you those words again without tokens, email addresses and paths in your home folder, and does not store them. Never the code.
- **For an open pull request:** what was done about each review, check or conflict, how many commits and replies were sent, the last commit's id, and a sentence on a check that fails for another reason. If something could not be done, also a sentence on why: GitRanks shows it to you again and does not store it.
- **When you change settings or answer GitRanks:** what you chose or wrote, and an email address if you give one.

GitRanks reads your pull requests on GitHub as anyone can, and may email you when one needs you. Through this plugin it never pushes, comments or opens a pull request: your agent does that. It never gets your agent's access to GitHub or your model's key.

When you start an issue, your agent clones its project from GitHub, installs it and runs its tests. That runs the project's own code on your computer. The skill tells it to install without the packages' own scripts where the project allows that.

**How long it is kept.** GitRanks holds an issue for a day after your last step on it, 7 days at most. Your records stay until you delete them: on gitranks.com, open Settings and choose **Delete all data**. The [privacy policy](https://gitranks.com/privacy) names the few that stay for a while or without your name.

## Fair to maintainers

- GitRanks stops handing out a project's issues once about 10 pull requests found with it were opened there in 30 days.
- Each pull request says in its description that it was found with GitRanks Contribute and that an agent wrote it, with the agent's name where GitRanks knows it.
- A project that wants none can use the link in any of them, or write to [hello@gitranks.com](mailto:hello@gitranks.com).

## Links

[Documentation](https://gitranks.com/contribute/mcp) · [Privacy policy](https://gitranks.com/privacy) · [Terms](https://gitranks.com/terms) · [Source](https://github.com/gitranks/contribute) · Support: [open an issue](https://github.com/gitranks/contribute/issues) or write to [hello@gitranks.com](mailto:hello@gitranks.com)

Published by GitRanks. MIT license.
