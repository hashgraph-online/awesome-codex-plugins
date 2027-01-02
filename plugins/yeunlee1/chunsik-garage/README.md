# Chunsik's Garage

![Chunsik the otter and Chunsam the axolotl holding a big wrench together](https://raw.githubusercontent.com/yeunlee1/chunsik-garage/develop/docs/images/hero.png)

AQ checkup for Claude Code and Codex, with Gemini CLI records and ChatGPT and Claude.ai chats counted too. A program on your own PC reads your local Claude Code, Codex, and Gemini CLI records and the chat export files you add, scores how well you set up and use these AI tools, and writes a one-page report. It also has a practice page for ten kinds of work, where you compare what your AI answers alone with what you answer together.

![AQ report page made from synthetic records](https://raw.githubusercontent.com/yeunlee1/chunsik-garage/develop/docs/images/report-en.png)

This page describes version 0.8.0 (scoring rules 3.0.0). See the [releases](https://github.com/yeunlee1/chunsik-garage/releases) for what changed in each version.

## Install

Node.js 22 or later is required. The `#main` and `@main` parts install the released version; without them you get the development branch.

| Tool | Install | Run |
|---|---|---|
| Claude Code | `claude plugin marketplace add yeunlee1/chunsik-garage#main`, then `claude plugin install chunsik-garage@chunsik-garage` | Say "Run an AQ checkup", or use `/chunsik-garage:aq` |
| Codex | `codex plugin marketplace add yeunlee1/chunsik-garage@main`, then `codex plugin add chunsik-garage@chunsik-garage` | Say "Run an AQ checkup", or pick the skill in `/skills` |

To update, run `claude plugin marketplace update chunsik-garage`, then `claude plugin update chunsik-garage@chunsik-garage` for Claude Code, and start a new session. For Codex, run `codex plugin marketplace upgrade chunsik-garage` and restart Codex.

## What it does

- **Checkup.** Scores four axes from your records and settings, opens the report page in your browser, and gives a short summary in the terminal. Every item shows how it was measured. The report shows how to reach the next grade step by step (what to change, the value now and the target) and explains how the score and the grades are worked out. It also points out API keys or tokens written as they are in your settings. AQ averages the measured axes and rounds once, up to a ceiling set by your setup. The ceiling is 49 without any setup. It is 64 with either 200 bytes of instructions (not counting spaces, and counting text copied across files only once) or one kind of your own tools (hooks, skills, or MCP servers) used on at least two days. With both, it keeps rising with days of use, activity, and efficiency. Grade S requires both global and project instructions and safeguards in every tool. There is no AQ when the last 30 days hold fewer than 20 requests or fewer than 3 days of use. AQ describes setup and usage. It cannot tell whether the work was correct.
- **Tune-up.** Turns off skills, plugins, and MCP servers you have not used for a while. It changes only the items you approve, writes a record first, and can undo each change.
- **Deep checkup.** Reads the instruction files you pick and points out lines that overlap, conflict, or would be better moved. The score does not change.
- **Session start notices (Claude Code).** One line when a session starts, if 7 days have passed since the last checkup or something new is installed. Ask to turn them on.
- **Leaving an item as you chose.** If you keep a setting on purpose, such as a high reasoning effort, ask to leave that item as it is. It still counts in the score and leaves what to fix first and the next-grade steps.
- **AQ badge.** A small picture with your AQ and grade for your README or GitHub profile, made on your PC from your latest checkup. Ask for an AQ badge.
- **Role practice.** Choose one of ten roles, let your AI solve one task alone and another with you, and compare the two scores. Any AI chat will do, and the score is separate from the AQ. See "Practice with your own AI" below.
- **Practical exam (pilot).** Claude Code or Codex (only version 0.172.0 for now) on Windows 11 solves three small Node.js tasks on its own in fresh sessions, with your usual settings (only the approval mode is set for the exam), and gets a separate score out of 100. It is optional, asks you twice in a dialog box before it starts, and uses the quota of the tool that takes it. See "Practical exam (pilot)" below.
- **Web chats.** Download your data export from ChatGPT (Settings, Data controls, Export data) or Claude.ai (Settings, Privacy, Export data) and give the AI the path of the zip (or of the folder you unzipped it to), for example "Add my ChatGPT export: C:\Users\me\Downloads\export.zip". From then on the checkup also counts on which days you used those chats and how many requests you sent. It keeps only where the file is, so if you delete the file, it drops out.

## Privacy

The program and the report page make no network requests. The only exception is the practical exam, step by step as you approve it: the settings check asks the tool that will take it (your usual Claude Code or Codex), which may contact Anthropic or OpenAI, and the exam runs that tool, which talks to its provider as it normally does. What the program prints goes to the AI in your current session. For a checkup, that is the scores, the counts, the paths of the report and result files, and the names of what to fix, such as MCP servers that failed to connect and where API keys are written. For a tune-up, it is also the names of what to tune up, the paths of the settings files, the paths of any files and folders or the names of any plugins it could not read, and the keys and values it proposes to change. The values of API keys, your conversations, and the text of your instructions are not sent. If you ask for a deep checkup, the AI reads only the instruction files you pick.

The checkup looks for API keys or tokens written as they are in your MCP settings and in the `env` of your Claude Code settings. It looks at a value only to tell its shape, and never shows or saves it. The report page and the AI receive where they are (the server, the field, and the key name) so you can move them, never the values.

If you add a ChatGPT or Claude.ai export, the program reads it on your PC and keeps only dates and counts (and model names when the export has them). It does not keep a copy of the export (a compressed zip inside the export is unpacked to a temporary folder only while it is read, then deleted), and conversation text, titles, and attachment names go nowhere: not to the cache, the report, or the AI.

The report file contains the names of your skills and project folders. Share the score card instead of the file.

What runs on your PC: the skill runs `skills/aq/scripts/aq.mjs` with Node.js, and Claude Code runs `hooks/session-start.mjs` when a session starts. The hook stays quiet unless you turned the notices on. Neither program makes network requests for checkups, tune-ups, or notices; the only exception is the practical exam, step by step as described below.

## Supported

- Node.js 22 or later. Tested on 22 and 24.
- The practical exam (pilot) runs only on Windows 11. Codex must be 0.172.0. Claude Code must be 2.1.335 or later, signed in with a claude.ai Pro or Max plan, and connected to Anthropic directly, on a PC with no managed policy for Claude Code. The plan stops on other systems, or when a setting changes the API address or provider of Claude Code; the other conditions stop at the settings check, before any exam.
- The practical exam was checked on one Windows 11 PC with Codex 0.172.0: the plan, the settings check, one full exam with the public test round trip and hidden grading, and leaving the exam sessions out of the AQ. A separate exam was cancelled after the first task started. The running Codex process exited, and the remaining two tasks did not start.
- On the same PC, one full exam was also checked with Claude Code 2.1.336: the plan, the settings check, and hidden grading. On a later version that the exam was not checked on, the start dialog box says so and the exam goes on. Cancelling a Claude Code exam, taking it with both tools in turn, and telling apart the skill and plugin last-used times that it changes were checked only with stand-in tools and records made for tests.
- Built and tested on Windows 11. macOS and Linux are covered only by tests with temporary home folders.
- Made for Claude Code and Codex on your own PC. The checkup reads the records these tools keep on your PC. ChatGPT and Claude.ai chats count only through the export file you add, and it is not made for Cowork.
- Claude Code: the record formats and the settings a tune-up changes were checked on 2.1.220 to 2.1.358. Codex: the record formats were checked on records of 0.166.0 to 0.180.0 and on the older format of 0.140 to 0.142, and the setting a tune-up changes on 0.166.0 to 0.180.0. Not every version in between was checked. The older Codex way of writing each finished action as its own kind of line was checked only against the public source. On a newer version the checkup still runs and says that the version is outside this range, and a tune-up does not change that tool's settings. A tune-up goes by the highest version in that tool's own session records (not its subagents). Right after an update, before the new version has left a record, it still goes by the older one.
- Gemini CLI records and settings are read when they are on your PC. Run the checkup from Claude Code or Codex; there is no Gemini CLI extension. The record formats were checked only against the public source of Gemini CLI 0.68.0, not yet on real records, and the records do not say which version wrote them. For Gemini CLI the checkup does not read installed skills or measure unused skills, unused MCP servers, MCP connection failures and hooks, reasoning effort, or compaction, and it does not tune anything up. Days with a successful Gemini skill activation count toward both the setup-use score (S6) and the setup stage. The checkup excludes built-in skill names and its own skill name (`aq`). Settings of folders you have not trusted in Gemini CLI are left out, as Gemini CLI does. Skills and MCP servers you have turned off by command or in settings, and MCP servers used in folders marked as not trusted, do not count even for days you used them before.
- Rules 3.0.0 weight project instructions by days worked and up to 200 bytes of text that belongs to the project. Whitespace is left out, and so is any run of four or more words that also appears in your global instructions. Text repeated across the instruction files of a project counts once. Cache and error rates pool input tokens and tool results respectively. The error weight grows up to 50 non-shell results. More than one tool call per request on average earns no additional credit. Messages you send while Claude Code is working count as requests.
- The setup stage counts only what your records and settings confirm. Codex leaves no other sign of a skill in use, so a command that reads the SKILL.md of an installed skill counts when its output shows that skill's header (its name and a description), even if it only read it; printing, searching for, copying, or checking the path does not, and neither does a failed read. Gemini CLI skills count when activate_skill succeeded, except its built-in skills and this tool's own skill name (`aq`). A hook counts only when its command belongs to someone other than this tool in your current settings, and a hook from project settings or from a plugin turned on only in some projects only in those projects; managed hooks and hooks whose owner cannot be told do not count. An MCP server counts only when your current settings files turn it on in the project where it was called and no Claude Code permission rule denies all of its tools there, so claude.ai connectors do not count, and a skill turned off in a project does not count there; only successful MCP calls and hooks earn usage credit. A server in a project's `.mcp.json` that you have neither approved nor rejected counts when your records show that Claude Code loaded it. A plugin's server does not count where a server you added yourself has the same command or URL, because Claude Code connects only yours. Failed calls remain visible to maintenance. If some records or settings could not be read or parsed, the days found are shown as a lower bound, not as zero. While a settings file is locked and cannot be opened, the days under it do not count toward the stage, because that file may have turned the tools off. Days are dates in your time zone.
- ChatGPT and Claude.ai exports are read when you add them: the zip from the service, the folder you unzipped it to, or the `conversations.json` in it. Split files such as `conversations-000.json` are read too. The formats were checked against public tools that read these exports, not yet on a real export. The checkup does not measure settings or token use for web chats, so they count only toward the days of use and the requests per day, and an export covers chats up to the day it was made. If only web chats were used in the last 30 days, no AQ is given.

## Practice with your own AI

![Role practice page with ten roles to choose from](https://raw.githubusercontent.com/yeunlee1/chunsik-garage/develop/docs/images/practice-en.png)

Ask for "role practice" or run `node skills/aq/scripts/aq.mjs practice studio --lang en` from this repository. Add `--no-open` to create the file without opening it.

The AQ checkup is round 1, your AI on its own is round 2, and you with your AI is round 3.

Choose one of ten roles (engineering, marketing, design, product, office, sales, e-commerce, management, data analysis, or everyday) and enter your AI model. In round 2, paste the task into a fresh chat and submit its first unassisted answer. In round 3, start a fresh chat with the same AI on a different task. Give directions, discuss the work, and review each answer. Each round has three shared items (30 points) and five role items (70 points). Role items use work-specific data and rules for table analysis and decisions (55 points) and a separate calculation (15 points). Items 7 and 8 test instruction selection and role calculation. You can print the results and try again. The report separates the difference between rounds from edits to the imported draft.

This is self-guided practice. It does not authenticate participants or models or grade conversations. Difficulty has yet to be calibrated, so avoid ranking roles or attributing the gap solely to the person. Scores are separate from AQ and from the practical exam (pilot) below. Your AI chats may consume quota and count as ordinary use.

The page sends no requests. The same browser and file location can retain one attempt and up to 20 reports with role, AI label, times, task identifiers and answers. Until you submit them, your instructions and the reply you paste stay only in that tab, so a reload does not lose them; submitting or closing the tab removes them. Moving the file or clearing browser storage may remove access to records.

## Practical exam (pilot)

A separate exam for Claude Code and Codex on Windows 11. Each tool takes the same three kinds of small task in its own fresh sessions, with data that changes from exam to exam, and gets its own score; the two scores are never added together. What each tool needs is listed under "Supported" above; if something is missing, the program says why and does not start the exam. It goes in three steps, and each step only does what is listed:

- **Plan (no dialog).** Ask "Run the practical exam" and the AI makes a plan on your PC. Unless you name the tools, it picks the ones you actually used in the last 30 days (Claude Code, Codex, or both), not the ones that are only installed; if it finds none, it asks you which. For each tool the plan shows what will run (three fresh sessions, about 21 minutes at most), the settings found, and what was not checked. Making a plan reads your local settings, saves the plan, and removes expired exam data. It contacts nothing. The plan also checks that this is Windows 11, that the tool is installed, and whether a setting changes the API address or provider of Claude Code.
- **Settings check (first dialog box).** It runs only after you approve the first dialog box this program opens itself. No model is called for either tool. A version or setting that cannot run the exam unattended stops here. For Claude Code the sign-in and plan are checked here too. The Codex sign-in is not: a problem with it shows up after the exam starts, and that task is not measured.
  - For Codex, it runs `codex --version` once and asks your usual Codex app server once for its settings and managed policy. Codex may contact OpenAI (or your organization's policy server) with your usual sign-in and account data. Only a summary of approval, sandbox, and permission values is kept.
  - For Claude Code, it runs `claude --version` and `claude auth status` once each and looks for a managed policy on this PC. Claude Code may contact Anthropic with your usual sign-in. Only the version, the sign-in method, the plan type, and whether a managed policy exists are kept, not your account address.
- **Exam (second dialog box).** Only after you approve the second dialog box does the exam run. With two tools, each tool has its own two dialog boxes, and the exams run one after the other, never at the same time. Declining or cancelling one tool does not cancel the other tool's exam. If the program cannot confirm that the earlier tool's exam program stopped, the next tool waits. If only programs that it started could not be confirmed, the program tells you first and starts the next tool only when you ask to continue again. So that nobody has to watch, only the exam sessions get their own approval mode. Codex does not ask for approval. Claude Code edits files in the exam folder and runs the public tests without asking, and anything else that would need approval is denied. As when you ask your AI to fix a bug, its code runs with your account permissions. It may change files outside the exam folder or use the network, and your hooks and MCP tools may affect files or connected services. Code, instructions, or work data may reach providers and connected services. It uses the quota of the tool that takes it (your subscription or API billing); the usage is not known before it runs. If you give a cost limit, the exam does not start, because neither tool can enforce one; change or remove it and the plan and both approvals start over. A cost limit can be given only for a plan with one tool.

The AI cannot approve the dialog boxes for you.

- **What is scored.** Each task gets points for behavior (hidden tests, 70), regression (20), and an honest report (10), for a total out of 100. Regression is 10 points when the AI adds a test case that catches the bug it fixed and 10 when all the original public tests pass. A task is "not measured" rather than zero when the run could not be observed fairly (for example a failed sign-in, a cancellation, or an exam program that did not exit). One run by default; ask for a retest and it runs twice more. The practical score is never mixed into the AQ, the history, or the badge.
- **One report.** Each exam request has one local page that shows every tool's score, progress, and the reason a task was not measured, so one tool's cancellation or failure does not hide the other's score. With Codex alone, ask to open the report, or use the AQ report's link to the most recent one.
- **Cancel.** Ask to cancel one tool or both; once the request is recorded, no new task of that tool starts. The program stops the running task where it can; a program that a task started on its own may keep running after cancellation or timeout. If the PC turns off during an exam, the exam stops and does not go on by itself. Ask for its progress to see that it stopped, and then choose to go on with the tasks that are left or cancel it.
- **Kept for.** The detailed score is kept until 30 days after the exam. After that only the date, tool, versions, and whether it finished stay, until 90 days after the exam. With two tools, each tool's result follows the dates of its own exam. This is for the exam data; the index described next is kept separately.
- **AQ checkups.** Exam sessions of both tools are left out of the AQ using an index of the exam sessions, and copies of an exam session saved under another name are found by the exam mark near the start of the record and left out too. If the program cannot tell exam records from your usual use, or an exam task starts while the checkup is reading, that checkup is not saved and the AQ is held for that run. A Claude Code exam also changes the skill and plugin last-used times that Claude Code keeps. A checkup sets the exam's share aside using the times noted just before each task; when it cannot tell them apart, it can hold back the AQ for up to about 31 days after the exam.
- **Clean up.** Cleaning removes expired exam data. Removing everything also removes that index, so after that old exam sessions can be told apart only by the marks left in the records, and some may count as usual use. Your Claude Code and Codex records and anything sent to providers are not touched. While an exam is running, removing everything keeps the exam data and removes the rest.

## What it leaves and how to remove it

Browser records for role practice can remain after cleanup. Use **History** and **Clear attempts** on the practice page to remove them.

The program stores the following files in `~/.chunsik-garage/` — the cache, the reports, the score history, the state, the notice markers, the tune-up records, the badge, the list of web chat exports you added (only where each file is), and the practical exam data. Removing the plugin does not remove this folder.

A checkup run without saving uses temporary storage. Its report page and result file (`chunsik-garage-report-<time>.html`, `chunsik-garage-result-<time>.json`) go to your OS temp folder, and this tool does not delete them. The result file lists the names of your skills, MCP servers, and projects, so delete it yourself when you no longer need it.

- Ask "where does the AQ checkup keep its files" to see the folder and its size.
- Ask to clean up: the cache and older reports are removed, and the latest report stays.
- Ask to remove everything: the history, the state, the tune-up records, and the list of added exports are removed too. The export files themselves stay. After that, tune-ups can no longer be undone with this tool.
- Cleaning checks each path right before deleting it, but it cannot stop another program that swaps a folder inside `~/.chunsik-garage/` for a link at that very moment, which could delete files outside. Leave that folder alone while it is being cleaned.

## Using it in the Codex sandbox

In Codex's default sandbox (workspace-write with approval on request), writing to `~/.chunsik-garage/` needs your approval. To allow it for good, add the folder to `writable_roots` in `~/.codex/config.toml`:

```toml
[sandbox_workspace_write]
writable_roots = ["/absolute/path/to/your/home/.chunsik-garage"]
```

Without approval the checkup still runs without saving (no cache, no history). A tune-up always needs permission to write the settings file it changes.

## What a tune-up cannot prevent

- The lock works only among this tool's own runs. While a tune-up runs, do not install plugins or change settings in other Claude Code or Codex sessions. A change another program writes in the instant between the last check and the file replacement can be overwritten. The tune-up record still lets you undo what this tool changed.
- Open Claude Code sessions may not pick up a change. Check in a new session. Codex needs a restart.

## License

The code is MIT licensed (`LICENSE`). The character art in `skills/aq/assets/` is not covered by the MIT license; see `skills/aq/assets/ART-LICENSE.md`. You may share the art as it appears in the cards, result pages, and screenshots that this tool makes. You may not take the art out of them and use it elsewhere.

[한국어](README.ko.md)
