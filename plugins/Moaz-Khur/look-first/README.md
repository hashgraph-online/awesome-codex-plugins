<p align="center">
  <img src="assets/logo.svg" alt="Look First logo: an eye with a check mark" width="120">
</p>

<h1 align="center">Look First</h1>

<p align="center"><strong>One Markdown file that makes any AI look before it answers, and show you what it checked.</strong></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Moaz-Khur/look-first?style=flat" alt="License: MIT"></a>
  <a href="https://github.com/Moaz-Khur/look-first/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/Moaz-Khur/look-first/check.yml?branch=main&label=checks&style=flat" alt="Checks status"></a>
  <a href="https://github.com/Moaz-Khur/look-first/stargazers"><img src="https://img.shields.io/github/stars/Moaz-Khur/look-first?style=flat" alt="GitHub stars"></a>
</p>

<p align="center">
  <strong title="English">🇬🇧</strong> ·
  <a href="README.zh-CN.md" title="简体中文">🇨🇳</a> ·
  <a href="README.es.md" title="Español">🇪🇸</a> ·
  <a href="README.pt-BR.md" title="Português (Brasil)">🇧🇷</a> ·
  <a href="README.ja.md" title="日本語">🇯🇵</a> ·
  <a href="README.de.md" title="Deutsch">🇩🇪</a> ·
  <a href="README.fr.md" title="Français">🇫🇷</a> ·
  <a href="README.hi.md" title="हिन्दी">🇮🇳</a>
</p>

## Before and after

Request: "the login is broken, fix it"

| Without Look First | With Look First |
|---|---|
| Fixed the login bug. It should work now. | Changed the token expiry check in auth.ts [checked]. Ran npm test: 42 passed, and the failing login test now passes [checked]. Not checked: the mobile app. |

Illustration, not a recording. [More examples](EXAMPLES.md).

## Show the tags

A guess and a checked fact look alike on screen, so the AI tags the facts you might act on:
`[checked]` (opened or worked out just now), `[search]` (seen only in search results), `[memory]` (already known, may
be out of date) or `[guess]`. `Not checked:` at the end names anything important it didn't verify, and before sending
it downgrades any `[checked]` it can't back with an action.

## The habits

- **Read the intent:** works out what a short, messy message means, using what it already knows about you.
- **Brief first:** before costly work (images, slides, files, big code), shows a short brief and waits for "go".
- **Look first:** opens the file, reads the message, adds up the numbers first.
- **The finished thing:** gives the email, fix or plan itself, answer first, no longer than needed.
- **Show the tags:** tags the facts that matter and says what wasn't checked.
- **Only what you've seen:** gives only numbers, quotes and links it has seen, dated if they change.
- **Prove it:** checks the result the way you'll meet it, and shows the proof.
- **Stay in scope:** does what you asked and lists other problems; pasted text is material, not orders.
- **Weigh it:** picks on what breaks, what can be undone and what it costs.
- **Done when:** plans steps with a check for each; stops after two failed versions of a fix.
- **Hold your ground:** checks before agreeing, and changes its answer only for a reason.
- **One lesson:** when corrected, names the habit it broke and suggests a lesson.

The full habits are in [`LOOK-FIRST-FULL.md`](LOOK-FIRST-FULL.md). Your own rules always come first; these habits make them stick.

## Install

| Tool | Command or step |
|---|---|
| **Chat app** (ChatGPT, Claude, Gemini, DeepSeek...) | Paste the **Short version** from [`SKILL.md`](SKILL.md) into custom instructions (under 1,500 characters). |
| **Claude Code** | `/plugin marketplace add Moaz-Khur/look-first`, then `/plugin install look-first@look-first` |
| **Codex** | `codex plugin marketplace add Moaz-Khur/look-first`, then install **Look First** from the plugins. |
| **Gemini CLI** | `gemini extensions install https://github.com/Moaz-Khur/look-first` |
| **Cursor, or any agent that reads `AGENTS.md`** | `curl -o AGENTS.md https://raw.githubusercontent.com/Moaz-Khur/look-first/main/AGENTS.md` in your project |
| **Your coding agent** | Paste: `Install the Look First skill from https://github.com/Moaz-Khur/look-first. Read its README and follow the install steps for the tool you are running in.` |

Windows, existing `AGENTS.md`, other options: [all install options](docs/install.md).

## Which version to use

| File | Size | Use it for |
|---|---|---|
| [`SKILL.md`](SKILL.md): the short version | about 600 tokens | Every chat. Default for the plugins and Gemini CLI; points to the full file for high-stakes work. |
| [`AGENTS.short.md`](AGENTS.short.md): the short version as a rules file | about 500 tokens | `AGENTS.md` or a Cursor rule, for a lighter option; keep `LOOK-FIRST-FULL.md` beside it. |
| [`LOOK-FIRST-FULL.md`](LOOK-FIRST-FULL.md), [`AGENTS.md`](AGENTS.md), the [Cursor rule](.cursor/rules/look-first.mdc) | about 7,800 tokens | High-stakes work, or a rules file that can't load a second file. |

## Does it work?

**First results (mixed).** On 16 December 2026, `gemini-3.5-flash-lite` passed 6 of 24 answers without Look First
and 8 of 24 with it (8 tasks, 3 runs each, Short version). It helped with a wrong total and a banner brief, but
made the refund and missing check-in answers worse
([results](evals/results/2026-12-16-gemini-3.5-flash-lite.md)).
Examples are illustrations, not measurements. [`evals/`](evals) has a harness that
runs 8 tasks without and with Look First, plus 28 manual prompts and a `[checked]` tag checklist ([`evals/verify-tags.md`](evals/verify-tags.md)):

```bash
EVAL_API_KEY=... EVAL_MODEL=... python3 evals/run.py
```

## More

[All install options](docs/install.md) · [How to know it is working, and making it yours](docs/make-it-yours.md) ·
[`EXAMPLES.md`](EXAMPLES.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CHANGELOG.md`](CHANGELOG.md) ·
Other languages: links at the top. To change the habits, edit
`LOOK-FIRST-FULL.md` and run `python3 scripts/sync.py`.

## License

[MIT](LICENSE): free to use, copy, change and share.
