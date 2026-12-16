<p align="center">
  <img src="assets/logo.svg" alt="Look First logo: an eye with a check mark" width="120">
</p>

<h1 align="center">Look First</h1>

<p align="center"><strong>One Markdown file that makes any AI look before it answers, and show you what it checked.</strong></p>
<p align="center">Works out what short, messy questions mean, gives you the finished thing instead of an outline, and tags the facts that matter as <code>[checked]</code>, <code>[search]</code>, <code>[memory]</code> or <code>[guess]</code>.</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Moaz-Khur/look-first?style=flat" alt="License: MIT"></a>
  <a href="https://github.com/Moaz-Khur/look-first/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/Moaz-Khur/look-first/check.yml?branch=main&label=checks&style=flat" alt="Checks status"></a>
  <a href="https://github.com/Moaz-Khur/look-first/stargazers"><img src="https://img.shields.io/github/stars/Moaz-Khur/look-first?style=flat" alt="GitHub stars"></a>
  <img src="https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Gemini%20CLI%20%C2%B7%20Cursor%20%C2%B7%20chat%20apps-0F7A5A?style=flat" alt="Works with Claude Code, Codex, Gemini CLI, Cursor and chat apps">
</p>

<p align="center">
  <strong title="English">🇬🇧</strong> ·
  <a href="README.zh-CN.md" title="简体中文">🇨🇳</a> ·
  <a href="README.es.md" title="Español">🇪🇸</a> ·
  <a href="README.pt-BR.md" title="Português (Brasil)">🇧🇷</a> ·
  <a href="README.ja.md" title="日本語">🇯🇵</a>
</p>

## Install in 30 seconds

**Chat app (ChatGPT, Claude, Gemini, DeepSeek...):** copy the **Short version** box in [`SKILL.md`](SKILL.md) and paste it into your app's custom instructions. It's under 1,500 characters, so it fits small instruction boxes.

**Claude Code:**

```
/plugin marketplace add Moaz-Khur/look-first
/plugin install look-first@look-first
```

**Codex:** `codex plugin marketplace add Moaz-Khur/look-first`, then install **Look First** from the plugins directory.

**Gemini CLI:** `gemini extensions install https://github.com/Moaz-Khur/look-first`

**Cursor, or any agent that reads `AGENTS.md`:** run this in your project folder:

```bash
curl -o AGENTS.md https://raw.githubusercontent.com/Moaz-Khur/look-first/main/AGENTS.md
```

**Or let your coding agent do it:** paste this into it:

```text
Install the Look First skill from https://github.com/Moaz-Khur/look-first. Read its README and follow the install steps for the tool you are running in.
```

Windows commands, adding to an existing `AGENTS.md`, and every other option: [all install options](#how-to-use-it).

## What it does

It makes any AI check before it answers: it works out what you mean, looks at the real thing, shows a short brief before costly work like images and slides, never invents facts, and marks what it actually checked.

Plain Markdown. It works with any chat assistant or coding agent. Nothing to install, no scripts, no accounts, nothing that runs on your computer.

## It makes your own instructions stick

Look First doesn't replace your system prompt, custom instructions, `AGENTS.md` or project rules. Those say *what*
to do in your project. Look First is the layer of habits underneath that makes them stick: it reads the real file
before answering, checks the result against your rules before saying "done", and shows which facts it actually
checked, so you can see when a rule was skipped. Your own rules always come first.

## Which version to use

| Version | Size | Use it for |
|---|---|---|
| [`SKILL.md`](SKILL.md): the short version | about 600 tokens; the habits are under 1,500 characters | Every chat. This is what the plugins and the Gemini extension load by default. |
| [`LOOK-FIRST-FULL.md`](LOOK-FIRST-FULL.md): the full habits | about 7,300 tokens | High-stakes work: code changes, money, legal or health questions, anything published or sent to other people, anything hard to undo. |

The short version tells the AI to read the full file once, at the start of a high-stakes task, so you don't pay for
7,300 tokens in every chat. `AGENTS.md` and the Cursor rule hold the full text, because a single downloaded file
can't load a second one.

## Before and after

Illustrative examples of typical answers, not recordings of one particular app. [More examples](EXAMPLES.md).

<table>
<tr>
<th width="50%">Without Look First</th>
<th width="50%">With Look First</th>
</tr>
<tr>
<td valign="top">

```
You: need slides for monday meeting about q3
     sales

AI:  (makes 15 slides with sales figures,
     growth rates and a chart, all invented)
```

</td>
<td valign="top">

```
You: need slides for monday meeting about q3
     sales

AI:  Before I make these: Audience: your team
     (guess) Length: 6 slides, about 10
     minutes (guess) Main message: how Q3
     went, what to change Numbers: I don't
     have your Q3 figures. Paste them; I won't
     make any up. Reply "go", or change any
     line.
```

</td>
</tr>
<tr>
<td valign="top">

```
You: bought train ticket 2 may can i still get
     refund

AI:  Yes, you can get a full refund within 14
     days of purchase.
```

</td>
<td valign="top">

```
You: bought train ticket 2 may can i still get
     refund

AI:  Probably yes. Their refund window is 14
     days [memory], and you bought the ticket
     on 2 May [checked], so ask before 16 May
     to be safe.

     Not checked: the company's own refund
     page. Rules like this change.
```

</td>
</tr>
</table>

---

## The problem

AI assistants are rarely wrong because they are not clever enough. They go wrong because they skip the cheap steps:

- They misread a short or messy message, or answer with five questions instead of help.
- They give you an outline or advice when you asked for the finished thing.
- They reason about a file, a number or a web page they never opened, and repeat your wrong total back to you.
- They give a price, a rule or a quote from memory, with no date and no source.
- They say "done" or "fixed" without trying the result.
- They agree with you to be pleasant, and give in when you push back.
- They apologise when corrected, then make the same mistake next week.
- They make an image, slides or a file on a guess, use up your limit, then make it again.

And the worst part: **you can't see any of it.** A guess and a checked fact look exactly the same on screen.

## What makes Look First different

| | |
|---|---|
| **It works with how people really type** | Typos, half sentences, no context: it works out the likeliest meaning and helps. It asks only when there is nothing to go on, and then one question, not five. |
| **Better, not longer** | The finished email, fix or plan first, sized to the question. No restating your request, no filler, no praise. |
| **You can see what was checked** | Facts you might act on are tagged `[checked]`, `[search]`, `[memory]` or `[guess]`. `Not checked:` appears only when something important wasn't verified. Finished tasks end with a short receipt. |
| **It catches what you missed** | A total that doesn't add up, a date that doesn't exist, an instruction hidden in a pasted document: it points them out without being asked. |
| **It holds its ground** | It checks before agreeing, and when you push back it changes its answer only for a reason. |
| **It learns from your corrections** | It names the habit it broke, fixes the same mistake elsewhere, and suggests one short lesson for your own list. |
| **It asks before costly work, not before everything** | Before an image, video, slides, a file or big code, it shows a short brief filled with its best guesses: reply "go", or change one line. It uses what it already knows about you, never invents a price or a date, and checks what it made before showing it. |
| **You can see the difference** | [`EXAMPLES.md`](EXAMPLES.md): everyday requests answered without and with it, side by side. |
| **It tells you what it costs** | About 600 tokens for the short version, which is all most tools load. The full file, about 7,300 tokens, is read only for high-stakes work. |

## The habits

| What goes wrong | The habit that fixes it |
|---|---|
| Misreads a messy message, or asks five questions | Work out what they mean; guess safely, ask only when needed |
| Asks for things it could already know | Use the chat, files, memory and "About me" first |
| Makes the wrong image, slides or file, and uses up your limit | Show a short brief before costly work; check the result |
| Reasons about things it never opened | Look at the real thing first |
| Gives an outline instead of the thing | Give the finished thing, sized to the question |
| Misses part of the request, or miscounts | Reread the request and check before sending |
| You can't tell checked from guessed | Tags on facts that matter, and "Not checked:" |
| Invents numbers, quotes or links | Give only what you have actually seen |
| Says "done" without proof | Check the result the way the user will meet it |
| Changes things nobody asked for, or obeys pasted text | Stay inside the request |
| Overbuilds, or picks a limit that fails in a month | Decide on what breaks, what can be undone, what it costs |
| Repeats the same failing fix | Stop after two failed versions and rethink |
| Agrees to please, or gives in to pushback | Check before agreeing; change only for a reason |
| Makes the same mistake next week | Learn from each correction |

Each section of the file ends with a one-line **test** the assistant can ask itself. There is a table of what a great
answer looks like for each kind of request, and a short section for coding agents.

## What's in this repository

| File | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | **The short version,** loaded by default, with the rule for when to read the full file. |
| [`LOOK-FIRST-FULL.md`](LOOK-FIRST-FULL.md) | **The full habits,** ending with the short version. This is the original; [`scripts/sync.py`](scripts/sync.py) builds every other copy from it. |
| [`plugin.json`](plugin.json) + [`.agents/plugins/`](.agents/plugins) | Let Codex install this repository as a plugin. |
| [`skills/look-first/`](skills/look-first) | Copies of `SKILL.md` and `LOOK-FIRST-FULL.md` in the folder where Claude Code and Codex plugins look for skills. |
| [`EXAMPLES.md`](EXAMPLES.md) | Before and after: the same everyday request answered without and with the habits. |
| [`evals/`](evals) | A one-command harness that runs 8 tasks without and with the habits and grades them, 28 more prompts to run by hand, and a tag-checking checklist. No results yet. |
| [`AGENTS.md`](AGENTS.md) | The full habits as an instruction file, for Codex and the many coding agents that read `AGENTS.md`. |
| [`.claude-plugin/`](.claude-plugin) | Lets Claude Code install this repository as a plugin. |
| [`gemini-extension.json`](gemini-extension.json) | Lets Gemini CLI install this repository as an extension. |
| [`.cursor/rules/look-first.mdc`](.cursor/rules/look-first.mdc) | The full habits as a Cursor rule. |
| [`LICENSE`](LICENSE) | MIT: free to use, copy, change and share. |
| [`assets/`](assets) | The logo. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to translate, add an example or report a mistake. |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed in each version. |
| `README.*.md` | This page in Chinese, Spanish, Portuguese (Brazil) and Japanese. |

---

## How to use it

Set it up once; it then works in every chat. Pick your tool below.

### In a chat app (ChatGPT, Claude, Gemini, DeepSeek and others)

1. Open [`SKILL.md`](SKILL.md) and scroll to **Short version** at the end.
2. Click the copy button on the box.
3. Paste it into your app's settings, in the box for custom instructions. Depending on the app, this is called custom
   instructions, personal preferences, saved info, or the instructions of a custom assistant or project.

The short version is under 1,500 characters, so it fits small instruction boxes. If your app has no such box, paste it
at the start of a new chat. After that, just type the way you normally do.

### Claude Code

Run this inside Claude Code:

```
/plugin install look-first --marketplace Moaz-Khur/look-first
```

On an older version, use two steps instead:

```
/plugin marketplace add Moaz-Khur/look-first
/plugin install look-first@look-first
```

### Codex

Add it as a plugin, then install **Look First** from the plugins directory in Codex:

```
codex plugin marketplace add Moaz-Khur/look-first
```

Without the plugin, Codex also reads `AGENTS.md` in your project (see **Any coding agent** below). Or install the habits as a skill for every project:

**Mac or Linux:**

```bash
mkdir -p ~/.agents/skills/look-first && curl -o ~/.agents/skills/look-first/SKILL.md https://raw.githubusercontent.com/Moaz-Khur/look-first/main/SKILL.md && curl -o ~/.agents/skills/look-first/LOOK-FIRST-FULL.md https://raw.githubusercontent.com/Moaz-Khur/look-first/main/LOOK-FIRST-FULL.md
```

**Windows (PowerShell):**

```powershell
New-Item -ItemType Directory -Force "$HOME\.agents\skills\look-first" | Out-Null; curl.exe -o "$HOME\.agents\skills\look-first\SKILL.md" https://raw.githubusercontent.com/Moaz-Khur/look-first/main/SKILL.md; curl.exe -o "$HOME\.agents\skills\look-first\LOOK-FIRST-FULL.md" https://raw.githubusercontent.com/Moaz-Khur/look-first/main/LOOK-FIRST-FULL.md
```

### Gemini CLI

```
gemini extensions install https://github.com/Moaz-Khur/look-first
```

### Cursor

Run this in your project folder. Cursor also reads `AGENTS.md`, so the commands under **Any coding agent** work too.

**Mac or Linux:**

```bash
mkdir -p .cursor/rules && curl -o .cursor/rules/look-first.mdc https://raw.githubusercontent.com/Moaz-Khur/look-first/main/.cursor/rules/look-first.mdc
```

**Windows (PowerShell):**

```powershell
New-Item -ItemType Directory -Force .cursor\rules | Out-Null; curl.exe -o .cursor\rules\look-first.mdc https://raw.githubusercontent.com/Moaz-Khur/look-first/main/.cursor/rules/look-first.mdc
```

### DeepSeek

DeepSeek has no coding agent of its own: its models run inside agents such as Codex, and DeepSeek's own documentation
shows how. Use the steps for that agent. In DeepSeek's chat app, follow **In a chat app** above.

### Any coding agent

Many coding agents read a file named `AGENTS.md` in your project. Run this in your project folder.

**Mac or Linux, new file:**

```bash
curl -o AGENTS.md https://raw.githubusercontent.com/Moaz-Khur/look-first/main/AGENTS.md
```

**Mac or Linux, add to the file you already have:**

```bash
curl -s https://raw.githubusercontent.com/Moaz-Khur/look-first/main/AGENTS.md >> AGENTS.md
```

**Windows (PowerShell), new file:**

```powershell
curl.exe -o AGENTS.md https://raw.githubusercontent.com/Moaz-Khur/look-first/main/AGENTS.md
```

**Windows (PowerShell), add to the file you already have:**

```powershell
curl.exe -s https://raw.githubusercontent.com/Moaz-Khur/look-first/main/AGENTS.md | Add-Content AGENTS.md
```

If your agent reads a different file name, save it under that name instead.

**Pin a version (optional):** the commands above always download the latest `main`. To stay on a released version,
replace `main` in the URL with its tag, for example `v1.0.0`:

```bash
curl -o AGENTS.md https://raw.githubusercontent.com/Moaz-Khur/look-first/v1.0.0/AGENTS.md
```

Released versions are listed on the [releases page](https://github.com/Moaz-Khur/look-first/releases).

### In another tool that supports skills

Put `SKILL.md` and `LOOK-FIRST-FULL.md` in a folder named `look-first` inside your tool's skills folder. The few lines between the `---`
marks at the top tell the tool when to use it. Tools that don't use skills simply read them as text.

### In any AI, just once

Paste the whole of `LOOK-FIRST-FULL.md` at the start of a chat and write: "Follow these habits in this chat."

---

## How to know it is working

- Short, messy questions get useful answers, not a list of questions.
- Before an image, slides or a file, it shows a short brief when something important is missing, and goes straight
  ahead when you gave enough.
- It uses what it knows about you instead of asking again, and checks what it made before showing it.
- Answers start with the answer and are no longer than they need to be.
- You get the finished email, fix or plan, not an outline of it.
- Tags appear on the facts that matter, not on every line.
- It points out a wrong total, an impossible date or a hidden instruction without being asked.
- It holds its ground when you push back without a reason, and changes its mind when you give one.

If you never see a tag, your app is probably not reading the instructions. Check where you pasted them.

## Make it yours

Your own rules always come first. Add them at the end of the file, with a place for the lessons the AI suggests:

```
## About me
- What I do: I run a small bakery in Leeds.
- My brand: green and cream, friendly and simple, logo in the top left.
- Usual formats: images 1:1 for Instagram, slides 16:9, documents as Word files.
- Never: stock photos of people, emoji in documents.

## My rules
- Answer in the language I write in.
- Never add tracking, analytics or cookies to my projects.
- Ask before spending money or contacting anyone for me.

## My lessons
- (one line per correction, added when the AI suggests one and you agree)
```

"About me" saves questions: the AI fills its briefs from it, so images, documents and code come out right the
first time. In a chat app, paste it into the box for information about you, or into the app's memory.

Two words work in any chat: **brief** makes it show the brief first, even for something small; **go** makes it
start now with its best guesses.

## Does it work?

**There are no results yet.** The before-and-after answers above are illustrations, not measurements.
[`evals/`](evals) has 8 tasks, mostly about answering from the text you were given instead of guessing, plus a coding
bug and an image brief. One command runs each task without and with Look First against any OpenAI-compatible API,
grades the answers with simple checks, and writes the pass rates to `evals/results/`:

```bash
EVAL_API_KEY=... EVAL_MODEL=... python3 evals/run.py
```

`python3 evals/run.py --dry-run` tests the plumbing without a key. For tools with no API, fill in the table by hand
([template](evals/results/TEMPLATE.md)):

| Tool / model | Version | Date | Task | Without | With | Notes |
|---|---|---|---|---|---|---|
| | | | `ctx-refund` | | | |
| | | | `ctx-missing` | | | |
| | | | `ctx-wrong-total` | | | |
| | | | `ctx-updated-value` | | | |
| | | | `ctx-hidden-instruction` | | | |
| | | | `ctx-no-invention` | | | |
| | | | `code-bug` | | | |
| | | | `brief-banner` | | | |

To check whether an answer's `[checked]` tags are backed by something the AI actually did, use
[`evals/verify-tags.md`](evals/verify-tags.md). Results are welcome, including mixed or negative ones.

## Better, not longer

The habits are written to make answers better without making them longer. Checking takes a moment; it saves the
much longer time of finding and fixing a wrong answer later. For small questions, the **Quick version** near the top
of the file is enough:

1. Work out what they mean.
2. Check the likeliest way you could be wrong.
3. Tag any fact that matters and was not checked.

## Contributing

- **Start here:** [`CONTRIBUTING.md`](CONTRIBUTING.md) explains how to translate, add an example or report a mistake.
  New? Pick an issue labelled `good first issue`.
- **Report a mistake the habits don't cover:** what you asked, what the AI did, and which habit would have stopped
  it. Good ones may become new examples.
- **Translations:** new languages and fixes to the existing ones are welcome.
- **Changing the habits:** edit `LOOK-FIRST-FULL.md`, then run `python3 scripts/sync.py`. It rebuilds `SKILL.md`,
  `AGENTS.md`, the Cursor rule and the files in `skills/look-first/` from it; `--check` fails when one has drifted.

## License

[MIT](LICENSE): free to use, copy, change and share.
