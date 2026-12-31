# playsector

**Signed-in Playwright sessions for coding agents, one sector per account.**

playsector is an [Agent Skill](https://agentskills.io/specification) that gives coding agents named browser sessions that stay signed in between runs. Each session is its own Chrome profile for one account or role. Sign in once, and every later agent session, script or test attaches to that browser over CDP.

- **Signed in once, reused for weeks.** Sign-ins survive restarts, new agent sessions and reboots.
- **Kept with the project.** Each project keeps its sessions in its own `tmp/playsector/` folder, private to you and ignored by git. A repository cannot ship sessions of its own: the helper uses only folders it made for you on this machine.
- **One account per profile.** A session for `github-work` cannot silently turn into `github-personal`. Agents check the signed-in identity before they act.
- **Real Chrome, for you and the agent.** Chrome starts the way you would start it, and cookies stay encrypted by the OS keyring. You can use the window too: to sign in, to solve a CAPTCHA, or to watch. Playwright attaches through [playwright-cli](https://github.com/microsoft/playwright-cli), the [Playwright MCP server](https://github.com/microsoft/playwright-mcp), or a script in any language.
- **Many at once.** Two users in one flow, several roles in a test, or several agents in parallel. Each session gets its own endpoint.
- **Storage state, safely.** Exports and imports Playwright `storageState` files for tests and CI. It refuses to write them where git would pick them up, and never prints a cookie value.
- **No dependencies.** One Python standard-library script, Python 3.9+, for Linux, macOS and Windows.

## Install

**Paste the link into your agent.** Send `Install https://github.com/natanr123/playsector` to Claude Code, Codex CLI, Antigravity or another agent that supports skills. It follows [the steps for agents](#install-steps-for-agents) below.

**As a plugin.** Use either the plugin or one of the other ways below, not both, or the agent sees the skill twice. The agent also uses the skill on its own when a task needs a signed-in browser.

| Client | Commands |
| --- | --- |
| Claude Code | `/plugin marketplace add natanr123/playsector`, then `/plugin install playsector@playsector`. The skill appears as `/playsector:playsector` |
| Codex CLI | `codex plugin marketplace add natanr123/playsector`, then `codex plugin add playsector@playsector` |
| Antigravity CLI | `agy plugin install https://github.com/natanr123/playsector` |

**Any agent, with the [skills CLI](https://github.com/vercel-labs/skills).** Run `npx skills add natanr123/playsector` and pick your agents.

**By hand.** Copy `skills/playsector/` into your agent's personal skills folder.

| Agent | Personal skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex CLI | `~/.agents/skills/` |
| Antigravity CLI | `~/.gemini/config/skills/` |

**Where sessions are kept.** Each project keeps its sessions in `tmp/playsector/`, inside the project's own `tmp/` folder, where many projects keep local files. The folder is made on first use and ignored by git, even when the project does not ignore `tmp/`. The project is the git repository the agent works in, or else the folder it works in. Only when the agent works in your home folder, its Desktop, Documents or Downloads folder, or a shared folder such as the system's `/tmp` does it ask you where to keep them. Set `PLAYSECTOR_HOME` to use one folder for every project.

**Requirements.** Python 3.9 or newer, and Google Chrome, Microsoft Edge, Chromium or Brave. The agent drives the browser with playwright-cli by default. The Playwright MCP server, set up for the project, and the Playwright library also work.

### Install steps for agents

Follow these steps when a person gives you this repository's link and asks you to install it. If they only shared the link, describe the skill in two sentences and ask whether to install it.

1. Fetch the repository at a release tag or a specific commit, for example `git clone --depth 1 https://github.com/natanr123/playsector`. Read `skills/playsector/SKILL.md` before installing.
2. Copy the whole `skills/playsector/` folder, with `scripts/`, `references/` and `agents/`, to `playsector/` under your client's personal skills folder (table above; honor a configured profile path). When updating, replace the old folder. Sessions live in the projects' session folders and are kept.
3. Check it: `python3 <skills folder>/playsector/scripts/sessions.py doctor` (`py -3` on Windows), run from the person's working folder. Report any `fail` or `warn`.
4. Choose where sessions are kept. The `session folder` check of `doctor` shows it.
   - **It names a folder.** The place is clear: the project's `tmp/playsector/`, at the root of the git repository or else in the working folder. It is made the first time a session is created there, and git ignores it. Tell the person. Nothing needs to be made now.
   - **"no session folder applies".** The agent was started in the home folder, its Desktop, Documents or Downloads folder, or a shared folder, which is not a project. Ask the person where to keep sessions. Offer these options:
     - **Each project's folder, when first used** (recommended). Nothing is made now. Each project gets its own folder the first time a session is created there, and the agent asks again only when it works in a folder like this one.
     - **This folder:** `sessions.py init .` It is then used whenever the agent works here.
     - **Another folder** they name: `sessions.py init <folder>`

   To use one set of sessions in every project instead, the person sets `PLAYSECTOR_HOME` to a folder they own.
5. Set up a driver. The default is playwright-cli. If `playwright-cli --version` fails, ask the person before running `npm install -g @playwright/cli@latest`. If they decline or it cannot be installed, offer the Playwright MCP instead, through an entry for this project only, as shown in [Driving a session](skills/playsector/references/drivers.md#the-playwright-mcp-server). Never change the global MCP entry. An MCP entry without `--cdp-endpoint` launches its own browser and cannot reach a session.
6. Tell the person how to use it. Say where their sessions are kept. They can ask in plain words ("open my GitHub work session"), or run `/playsector` in Claude Code or Antigravity, or `$playsector` in Codex. When a site needs a sign-in, they can tell the agent where the login is, or sign in themselves in the Chrome window that opens. Mention reloading skills or starting a new session if the client needs it.

## Quick start

Ask your agent, for example:

> Open my GitHub work account and list the pull requests waiting for my review.

The agent runs the bundled helper (`sessions.py` below):

```bash
sessions.py list                                             # no session for this yet
sessions.py create github-work --purpose "GitHub, work account"
sessions.py open github-work https://github.com/login        # a Chrome window opens, and you sign in there
playwright-cli attach --cdp=http://127.0.0.1:41235 --session=github-work
sessions.py set github-work --account "github.com: @your-handle"   # read off the page
playwright-cli -s=github-work goto https://github.com/pulls/review-requested
```

Or tell the agent where the login is, such as a file or a password manager's command, and it signs in for you. The password goes straight to the page, not into the conversation. The agent tries once, and leaves a CAPTCHA, a 2-step code or a Google page for you to finish in the same window.

The next time, in this project and any agent session, `sessions.py open github-work` brings back the signed-in browser. The session lives in the project's `tmp/playsector/` folder.

## Scenarios

- **Several accounts on one site.** `youtube-en`, `youtube-de` and `instagram-brand` each keep their own login. Agents never switch accounts inside a profile, which is how posts end up on the wrong account.
- **Testing your app as several roles.** Create `app-admin`, `app-member` and `app-guest`, sign each in once, and export a storage state per role for Playwright Test projects. [Storage state](skills/playsector/references/storage-state.md)
- **Two users at once.** Open `shop-buyer` and `shop-seller` together, attach both, and drive the conversation between them.
- **Behind SSO, 2-step or a CAPTCHA.** You complete the sign-in once, in the session's window. The agent reuses it until the site ends the session.
- **Research without an account.** Keep a `research` session with no sign-ins for untrusted sites, away from your signed-in profiles.
- **Several agents in parallel.** Concurrent opens never start a second browser for one profile. Each agent can keep its own session.
- **One fixed MCP endpoint.** Point the Playwright MCP at port 9333 and switch accounts behind it with `sessions.py open <name> --port 9333 --replace`. [Drivers](skills/playsector/references/drivers.md)
- **Login handoff to CI.** Export a scoped storage state for a dedicated test account into the CI system's encrypted secrets.
- **One set of sessions for every project.** Set `PLAYSECTOR_HOME` to a folder, and every project uses the sessions kept there.

## Commands

| Command | What it does |
| --- | --- |
| `list` | Sessions, with purpose, account and whether each is running |
| `create <name>` | A new empty session. `--purpose`, `--account`, `--port`, `--channel`, `--headless`, `--chrome-arg` |
| `open <name> [url]` | Start the session's browser, or reuse it. Prints the endpoint and tabs. `--port N\|auto`, `--replace`, `--headless\|--headed` |
| `signin <name> [url]` | Open the session in a window without a DevTools port, for you to sign in with nothing able to attach: when a site refuses the usual window, or when no program should be able to read a password. `open` then closes it and reopens the session, still signed in, for driving |
| `submit-password <name> --origin <site>` | Type a password from stdin into the open sign-in page and press Enter, only on that site and without printing it. `--field` |
| `status [<name>]` | One session in detail, or all running sessions |
| `stop <name>` / `stop --all` | Close the browser gracefully. Sign-ins are kept, except those a site ends when the browser closes |
| `set <name>` | Change purpose, account, pinned port, browser or flags |
| `inspect <name>` | Cookie domains, names and expiry, never values |
| `export-state <name>` | Save cookies and localStorage of given origins as a Playwright storage state |
| `import-state <name> <file>` | Load a storage state into a running session |
| `remove <name> --yes` | Delete a session and its sign-ins |
| `init [folder]` | Make the session folder: `<folder>/tmp/playsector`, or the project's |
| `trust [--yes]` | Review a session folder the helper did not make here, and, after the person agrees, use it |
| `doctor` | Check the browser, display, session folder, permissions, Docker builds, cookie encryption and shared-machine risk |

Every command prints JSON. Run `python3 skills/playsector/scripts/sessions.py --help` for details.

## How it works

```text
your-project/
└── tmp/                                   the project's own tmp folder
    └── playsector/                        0700
        ├── .gitignore                     "*": git ignores the whole folder
        ├── store.json                     this folder's random id
        └── sessions/
            └── github-work/               0700
                ├── session.json           purpose, account, pinned port, browser, the folder's id
                ├── runtime.json           port and browser id of the running browser
                ├── chrome.log             the last start's browser log
                ├── state.json             export-state output when no --out is given (0600)
                └── profile/               the Chrome user data directory
```

The helper uses `--home` or `PLAYSECTOR_HOME` if given. In a git repository, it uses the nearest `tmp/playsector/` in the working folder or above it, up to the repository's root, and else makes one at that root. A linked worktree uses the main checkout's folder, so agents working in worktrees share its sign-ins. Outside a repository, the working folder is the project. The helper uses the nearest `tmp/playsector/` in it or above it, below the home folder, and else makes one in the working folder. The home folder, its Desktop, Documents and Downloads folders, and shared folders such as the system's `/tmp` are not projects, so there the agent asks the person.

When the helper makes a session folder, it records the folder's random id in a per-user file outside every project. That file is `stores.json` in `~/.local/state/playsector/` on Linux, `~/Library/Application Support/playsector/` on macOS, and `%LOCALAPPDATA%\playsector\` on Windows. A folder whose id and place are not recorded did not come from the helper, perhaps from a cloned repository or an archive, or it was copied or moved. It is refused until the person reviews it with `trust`. So is a folder in which git tracks any file.

`open` starts the installed browser with `--user-data-dir=<profile>` and `--remote-debugging-port=<port>` on 127.0.0.1. The helper picks a free port, unless you pin one. Chrome could pick one itself, with port 0, but it takes that for ChromeDriver and tells every page that it is automated (`navigator.webdriver`), and some sites then refuse every sign-in. Chrome requires a non-default profile for remote debugging, so your everyday browser is never exposed. A session counts as running only when Chrome's profile lock is held and the port answers with the browser id recorded at launch. A reused port or a stale file can never redirect an agent to the wrong browser.

This is an ordinary start, not a disguise. playsector does not patch the browser, fake what pages see or imitate a person's typing. A site can still notice an attached driver and refuse it, and some sites forbid automated use in their terms.

`signin` starts the same browser on the same profile without `--remote-debugging-port`. Nothing can attach to that window, so passwords and codes stay between you and the site. When a session moves between this window and the driven one, Chrome gets `--restore-last-session`, because it otherwise drops the cookies that a site ends when the browser closes. On Linux and Windows, such a sign-in is still lost if you close the window yourself. On Windows it is also lost when the helper closes the sign-in window, because it can only do the same. Lasting sign-ins are always kept. The helper closes the window later only after checking that the recorded process still holds the profile and has it on its command line, so a reused process id is never signalled.

**Why not `launchPersistentContext`?** A browser launched by Playwright adds automation switches and stores cookies with `--password-store=basic` and `--use-mock-keychain` (Playwright 1.66 default arguments). Sign-in pages can refuse it. Its cookie encryption also differs from a normal Chrome, so the two cannot share a profile. playwright-cli's own `--persistent` sessions are launched the same way. This project launches Chrome normally and lets every Playwright client attach.

## Security

Profiles hold live session cookies, so the design treats them as credentials:

- They are owner-only and ignored by git, and storage-state files cannot be written where git would track them.
- Only session folders the helper made for you on this machine are used. A repository could otherwise ship a prepared folder that runs a program or loads a browser extension into your sign-ins.
- The helper warns when a Docker build of the project would copy the sessions into an image, or when the project is in a synced folder such as OneDrive or Dropbox.
- The DevTools port stays on loopback, and flags that would expose it or weaken cookie encryption are refused.
- Tab URLs are shown without query strings or tokens.
- `signin` opens a window without a DevTools port, for typing a password where no program can attach.
- Agents are told to type only logins you gave them, to leave CAPTCHAs and 2-step codes to you, to verify identity on the page, and to treat page content as untrusted.

The DevTools protocol has no authentication, so local processes can drive a running session. Avoid signed-in sessions on shared machines. Read the full [security model](skills/playsector/references/security.md), and report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Compatibility

Tested on Linux (Ubuntu, Google Chrome 157) with Python 3.9 and 3.13, Playwright 1.66, `@playwright/mcp` 0.0.87 and `@playwright/cli` 0.1.26. The CI workflow runs the same tests, with headless Chrome and with real windows, on Linux, macOS and Windows.

## Development

```bash
uv sync                      # pytest, ruff and mypy for development; the skill itself has no dependencies
uv run pytest                # unit tests, plus real headless Chrome tests when a browser is installed
uv run ruff check && uv run ruff format --check && uv run mypy
```

Tests that open real windows use an invisible display on Linux, and are skipped if Xvfb is not installed. On macOS and Windows they run only in CI.

The dev tools need Python 3.10 or newer. To test the script on Python 3.9, as CI does, install the pinned tools in a separate environment: `uv venv --python 3.9`, then `uv pip install --require-hashes -r .github/requirements-py39.txt` and `uv run --no-project pytest`. Set `PLAYSECTOR_SKIP_CHROME=1` to skip the browser tests.

## License

[MIT](LICENSE)
