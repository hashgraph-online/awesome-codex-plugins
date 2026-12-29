# Found Issues

Your agent notices problems while it does something else. Found Issues writes
them down once, brings them back when they matter and takes them off the list
when they are solved. Everything stays in one Markdown file in your project.
[See it at work](https://github.com/AltDoug/found-issues#readme), with pictures and numbers.

## Every day

You don't have to do anything. In a session you can say:

- “What issues are open?”
- “Remember that the price in the welcome email is old.”
- “Fix the one about the empty export.” Or: “Work through the list.”
- “Close the one about the empty export, I checked it.”

## How a fix works

Two helper agents of your session do it, each in its own copy of the project:

1. The **fix agent** solves the issue and nothing else.
2. The **check agent** did not write the change and tries to break it.
3. If it finds something, the fix agent corrects it, at most twice.
4. You get a pull request that says what was wrong, what changed and what was tried.
   Without GitHub you see the change first and say yes or no.

It works for bugs, tests, typos and outdated documents. For an email or a note you get
the corrected text back. Nothing is sent. If only you can decide something, the issue
becomes a question for you.

## Settings

Say what you want, for example “turn on Auto-fix here” or “use Opus for the checks”.

| Setting | At first | What it does |
| --- | --- | --- |
| Auto-fix | off | New issues that need no choice are fixed in the background, one at a time. The others wait in line. The old list waits until you ask |
| Auto-merge | off | A pull request merges itself after the check agent and GitHub's own checks have passed |
| Model for fixes | auto | auto takes Sonnet, and Gemini Neon in Antigravity. Or a model and effort of your choice |
| Model for checks | auto | auto takes Opus at high effort, and Gemini Helium in Antigravity |
| Daily limit | 3 | Automatic fixes per project and day. Any number, or off for no limit |
| Always wait for me | empty | Files and folders whose changes never merge by themselves |
| List | project | project, private or off |

Each setting counts for one project, or for all if you say so.

**Auto-merge is careful.** GitHub must require at least one check. Changes to existing
tests, logins, payments, dependencies, database migrations and build files always wait
for you. So does everything that one of the agents wants a person to see. In Codex every
pull request waits: Codex doesn't show the program which agent gave the verdict.

**What it costs.** The two agents use the plan or the account of your session. Without
Auto-fix they start only when you ask.

**In Antigravity** a sandbox keeps Git's folder closed, and a fix needs it. So Antigravity may ask
before a step of a fix. Allow `found-issues` always, and it goes on without you.

## In the status line

Say “put Found Issues in my status line” in Claude Code or Antigravity:

```
Found Issues  ✓ ready to merge: #41 · 2 critical · 14 open · 3 questions for you
Found Issues  ▸ fixing “the empty export has no…” 1 of 2, +2 waiting · 14 open
```

It shows only what there is. A click opens the list or the pull request, in terminals that
know links. A fix that is merged no longer counts. Codex has no place for it.

## Where things are

- **The list** is `docs/found-issues.md`. It is part of your project and travels
  with each branch. The branch that fixes a problem also closes it.
- **Private or off.** A private list stays in this copy of the project and is
  never part of a commit. An issue there closes when its pull request is merged. Off
  means no list and no notes.
- **Settings** are in `~/.config/found-issues` (on Windows in `%APPDATA%`) and in
  the project's Git folder. A project you clone or download can't change them. If somebody
  gives you a folder with its `.git` inside, that folder is theirs: it can hold settings, and
  Git itself runs commands that it names. Open one only if you trust them.

## What it doesn't do

The program itself runs no model and collects nothing. It publishes only pull requests
for fixes that you asked for or that you allowed with Auto-fix. The status line asks GitHub
every few minutes what became of them. It says a few lines at
the start of a session and stays quiet otherwise, unless a commit changes the lines of
a problem that is still open.

## Coming from version 3

Your lists stay as they are, and version 3 can still read them. What is different:

- Two skills replace the 14 commands, and plain words are enough.
- The branch that fixes a problem closes it too. Nothing has to be synced any more.
- Auto-fix and Auto-merge start off, also if you had the old Auto-fix on. Two helper
  agents of your own session replace it, so nothing runs outside a session.
- Say “tidy up after version 3” once. You see first what would change: old hooks in
  Codex, the old `/fi`, and entries whose pull request is merged. With a counter in your
  status line these entries close by themselves.
- A counter in your status line keeps working and says more. Ask for the new row if you like.

Codex asks you to approve the hooks of a plugin after each update. Open `/hooks` there.
Until then the list and the skills work, but a session starts without the open issues.

## In a terminal

`found-issues --help` shows all commands. They work without an agent.
