# <img src="./assets/logo.svg" width="36" height="36" alt=""> Blue Pencil

Blue Pencil is an [Agent Skill](https://agentskills.io) that helps your agent edit prose in your voice and check for facts it added or dropped.

> Light edit this, keep my voice. It's going to my boss.

In [Tom’s email to Priya](./evals/fixtures/keep-my-voice/input.md), the [light edit](./evals/examples/keep-my-voice.md) changes just a capital letter and an apostrophe.

```diff
- hey Priya, quick one.
+ Hey Priya, quick one.

- they just need 48 hours notice, which we've got
+ they just need 48 hours' notice, which we've got
```

The edit keeps “I think we should probably” because “We should” would make Tom sound more certain. The “lol” stays too.

**[Install](#install) · [Choose an edit](#use) · [Before and after](#before-and-after) · [Check an edit](#the-script) · [Evals](#evals)**

## Install

This command installs the skill for Claude Code, Codex, Cursor, Gemini CLI and other agents that support Agent Skills.

```bash
npx skills add danjdewhurst/blue-pencil
```

<details>
<summary>Other ways to install · Claude Code, Codex, Gemini CLI, Claude apps and manual setup</summary>

**Claude Code plugin**

```text
/plugin marketplace add danjdewhurst/blue-pencil
/plugin install blue-pencil@blue-pencil
```

**Codex plugin**

```bash
codex plugin marketplace add danjdewhurst/blue-pencil
codex plugin add blue-pencil@blue-pencil
```

**Gemini CLI extension**

```bash
gemini extensions install https://github.com/danjdewhurst/blue-pencil
```

**Claude apps.** Download [`blue-pencil-skill.zip`](https://github.com/danjdewhurst/blue-pencil/releases/latest/download/blue-pencil-skill.zip) from the latest release and upload it on the Skills page of Claude's settings.

**Manual setup.** Copy `skills/blue-pencil/` into your agent's skills folder, for example `~/.claude/skills/blue-pencil/`.

</details>

## Use

Give your agent the draft or notes. Say who will read the result and how much you want to change. Blue Pencil chooses the lightest edit that fits.

| Try this prompt | What the agent does |
| --- | --- |
| Fix the spelling in this button label. | **Proofread** · Corrects spelling only. |
| Light edit this, keep my voice. It's going to my boss. | **Light edit** · Fixes errors, clears up ambiguities and removes stray chatbot text and filler. |
| This README intro reads like marketing. Tighten it for developers. | **Rewrite** · Can reorder the material and cut whole passages. |
| Humanise this launch email. Keep every fact. | **Strict edit** · Also cuts isolated stock phrases the genre doesn’t need. |
| Write a short email to the team from these notes. | **Draft** · Marks gaps such as `[churn figure needed]` where the notes lack a fact. |
| Review this landing page. Does it read as AI? Don't rewrite it. | **Review** · Returns findings with [pattern IDs](./skills/blue-pencil/references/patterns.md) and leaves the text alone. |

## Before and after

These examples show the [reference edits](./evals/examples/) for two [test cases](./evals/fixtures/). An agent’s answer can vary.

### A reply to a pull request review

The reviewer asked whether the change affects the nightly export. The [original reply](./evals/fixtures/pr-reply/input.md) runs to about 120 words and buries the answer.

**Before** · Excerpt

> Great question! To recap the issue, the export job was failing intermittently because the database connection would time out under load, which caused the whole batch to be retried from the start. After a thorough investigation, I identified that the root cause was the retry logic in `export_runner.py`, … To answer your question: yes, the nightly export job is affected, but only positively …

**After**

> Yes, and only for the better. If a chunk fails, the nightly export now retries just that chunk, up to 3 times, instead of starting the whole batch again.

### A launch email

The [draft](./evals/fixtures/launch-email/input.md) opens with a stock greeting and a promise to revolutionize how teams plan their week. The strict edit puts the date and who qualifies in the first sentence. “Up to” and “under” matter as much as the numbers.

<details>
<summary>Before · Read the original paragraph</summary>

> I hope this email finds you well! We're absolutely thrilled to announce the launch of Shared Calendars, a groundbreaking new feature that will revolutionize the way your team plans its week. It's not just a calendar — it's a whole new way of working together. Starting Tuesday 4 March, every workspace on the Team plan can create up to 20 shared calendars, and changes sync across devices in under 5 seconds, ensuring everyone stays on the same page. Whether you're a small startup or a growing enterprise, Shared Calendars empowers you to unlock seamless collaboration. To get started, simply open Settings > Calendars and click New shared calendar. We can't wait to see what you build!

</details>

**After**

> From Tuesday 4 March, every workspace on the Team plan can create up to 20 shared calendars. Changes sync across devices in under 5 seconds, so everyone sees the same plan for the week.
>
> To set one up, open Settings > Calendars and click New shared calendar.

## How Blue Pencil decides what to cut

A lone “delve” or em dash usually stays. A stock opener, a string of superlatives and a vague promise in one paragraph give the agent a reason to rewrite it. The [genre guide](./skills/blue-pencil/references/genres.md) explains when a convention helps, such as passive voice in a methods section or bullets in release notes.

A leftover chatbot sign-off is enough evidence on its own. Even then, if you ask only for proofreading, the agent flags it and leaves it in place.

**Where the checks stop.** Blue Pencil can flag a doubtful claim, but it can’t verify it. It won’t try to beat AI detectors or promise a score. Detectors can misjudge fluent non-native and neurodivergent writers. A request to pass one gets a strict edit.

## The script

Your agent can run [`bluepencil.py`](./skills/blue-pencil/scripts/bluepencil.py) to check its work. To try it yourself from the repository root, use Python 3.9 or later. The script needs only the standard library. CI tests it on Python 3.9, 3.10 and 3.13.

```bash
python3 skills/blue-pencil/scripts/bluepencil.py scan evals/fixtures/launch-email/input.md
```

<details>
<summary>Output excerpt · 2 artefacts, 8 pattern hits, 1 cluster</summary>

```text
evals/fixtures/launch-email/input.md: 2 artefact(s), 8 pattern hit(s), 1 cluster(s)

Artefacts (act on these; one is enough evidence):
  7:42  A4 chatbot scaffolding  "if you'd like me to make any changes"
  10:1  A5 unfilled template placeholder  "[Your Name]"

Pattern hits (places to look, not verdicts):
  5:1  S4 throat-clearing or stock opener  "I hope this email finds you well"
  5:107  P3 promotional tone  "groundbreaking"
  5:192  S1 binary contrast  "It's not just a calendar — it's"
  5:408  P2 participle tail  ", ensuring"
  ...

Clusters (3+ different patterns in one paragraph):
  paragraph at line 5: P2 P3 S1 S4 S10
```

</details>

| Command | What to look for |
| --- | --- |
| `scan FILE` | Artefacts such as leaked citations or unfilled placeholders, pattern IDs, clusters and rhythm notes. |
| `scan FILE --guide MODE GENRE` | The same scan plus the mode rules and an optional genre card. For example, `scan input.md --guide light email` returns the email card, artefacts, filler and what to keep. |
| `compare SOURCE EDIT` | Changes to numbers, dates, names, quotes, code, links and email addresses. Check for shifts in voice too, such as lost hedges or fewer contractions. |
| `profile FILE` | Sentence lengths, contractions, pronouns, hedges and punctuation in a sample of the writer’s work. |

See [the skill](./skills/blue-pencil/SKILL.md#check) for mode and genre names. Use `chat` for PR replies and `pr` for descriptions. The `legal` card also covers medical, financial and policy text. If no card fits, use `none`, as in `scan speech.md --guide rewrite none`. For proofreading, use `scan FILE` alone. With `--guide proofread GENRE`, the script ignores the genre and returns the scan alone.

The CLI also accepts these aliases.

| Card | Aliases |
| --- | --- |
| `chat` | `pr-reply`, `issue-reply` |
| `docs` | `readme` |
| `release` | `changelog` |
| `social` | `newsletter` |
| `essay` | `blog` |
| `report` | `memo` |
| `legal` | `medical`, `financial`, `policy` |

All three commands accept `--json`. When a scan returns a guide, the JSON includes a `guide` string. Unknown modes, unknown genres outside `proofread` and missing required guides cause exit code 2. You can still run `scan FILE` without a guide.

Add `--context BRIEF` to `compare` if the edit draws on a second source.

If “You qualify if you pay” becomes “You qualify unless you pay”, `compare` shows both clauses. It also flags “You qualify only if you pay” becoming “You qualify if you pay”. Dropping “only” removes the explicit requirement to pay. Both checks work in either direction. The second skips “not only if”. The rest of the clause must match. The check skips repeated matches and clauses with more than one “if” or “unless”. Check the full sentence because a comma can separate the condition from its result. JSON lists the pairs under `condition_warnings` with `before` and `after` fields. The exit code stays the same.

If “Submit before 15 March” becomes “Submit after 15 March”, `compare` shows both clauses. It checks both directions when a date follows “before” or “after” directly and the rest of the clause matches. It skips repeated matches and clauses with more than one “before” or “after”. Check the context, as a clause can omit a condition. JSON lists these pairs under `deadline_warnings` with `before` and `after` fields. The exit code stays the same.

If “You must notify us” becomes “You should notify us”, `compare` shows both clauses. It also flags the reverse change. JSON lists the pairs under `obligation_warnings` with `before` and `after` fields. The exit code stays the same.

This check uses the clause boundaries below. It looks for one “must” or “should” with text after it. The rest of the clause must match, including any negation. It skips repeated matches and can miss paraphrases. Check the context to decide whether the edit changes a duty.

If “The bug may cause data loss” becomes “The bug will cause data loss” or “The bug causes data loss”, `compare` shows both clauses. It checks “may”, “might” and “could”, and it also flags the reverse change. The rest of the clause must match. If an edit also adds or removes a negation, as in “It may fail” to “It won’t fail”, this check reports nothing. The check skips repeated matches, questions and clauses with more than one of these words or “will”. It can miss irregular or negative past forms, such as “may have broken” to “broke”, and verbs after an adverb. Check the context, because “You may cancel” gives permission and “She could see the harbour” can describe a past ability. JSON lists the pairs under `certainty_warnings` with `before` and `after` fields. The exit code stays the same.

If “Sarah approved the budget” becomes “Tom approved the budget”, `compare` shows both sentences. A capital letter at the start of a sentence does not show whether a word is a name, so `compare` does not list such a word as a missing or new name. The rest of the sentence must match. The warning can also show a changed subject such as “Users” to “Admins”, or a reworded instruction. The check skips repeated matches, common opening words, common instructions such as “Restart Docker” and sentences whose second word is a pronoun or article, such as “Click the button”. If the rest of the sentence changes too, look for the name yourself. JSON lists the pairs under `subject_warnings` with `before` and `after` fields. The exit code stays the same.

<details>
<summary>How to read negation warnings</summary>

If “We do not store logs” becomes “We do store logs”, `compare` shows both clauses. JSON puts them in `before` and `after` fields in `negation_warnings`. Check that the clauses refer to the same subject. The check can pair unrelated passages. It splits clauses at commas, semicolons, vertical bars, “and”, “but” and “while”, so a warning can omit a condition such as “On weekdays,”. These warnings do not change the exit code.

The check looks for an added or lost “not” after an auxiliary verb in otherwise matching, unique clauses. It treats “can’t” and “cannot” alike, so “We can’t export” to “We can export” triggers a warning. It recognises common negative contractions with straight or curly apostrophes and shows the original words in each warning. It skips ambiguous forms such as “ain’t”.

The check includes block quotes and recognises emphasis such as “**not**”. It ignores case and normalises whitespace. It skips “not only”, “not just”, “not merely” and “not even”. It can miss headings, repeated clauses, inline code, links and paraphrases. It misses “We can’t” to “We can” because no word follows the verb.

For direct instructions, the check also catches “Do not share” or “Don’t share” becoming “Share”, and the reverse. It also flags “We don’t store logs” changing to “We store logs” and the reverse. This second check matches “do not” or “don’t” immediately after “I”, “we”, “you” or “they” at the start of a clause. The rest of the clause must match. It misses “Users don’t pay” changing to “Users pay”.

</details>

<details>
<summary>How to read quantity warnings</summary>

`compare` also flags possible swaps such as "Team costs $20. Pro costs $50." becoming "Team costs $50. Pro costs $20." It looks for two otherwise unchanged clauses with one numeric value each. It also checks for different explicit limits on the same value, such as "up to 20" becoming "at least 20". When the surrounding clause matches, it can also flag a limit that disappeared. It also flags a change in what a number counts, such as "7 days" becoming "7 business days" or "30 days" becoming "30 users", when the rest of the clause matches. These warnings appear in `quantity_warnings` in JSON. They are advisory. It can miss paraphrases, subjects in separate clauses, number words, exchanges across three or more subjects, and table rows with multiple values. Repeated values can refer to different things. Check the meaning against the source.

</details>

<details>
<summary>CI, exit codes and Markdown exclusions</summary>

`scan --fail-on artefacts` exits 1 when it finds an artefact. It exits 2 if it cannot read a file. Phrase patterns and most artefacts are skipped in code blocks, inline code, link URLs, block quotes, front matter and HTML comments, so a README that quotes a bad example there does not fail. Link text is prose and is scanned. Hidden characters and chat-tool tracking parameters are found everywhere, quotes and code included, because they hide in pasted text and URLs.

</details>

## Evals

**On 12 December 2026, Claude Sonnet 5.5 passed 8 of 9 edits with Blue Pencil and 5 of 9 without it.** We ran three selected edits three times each with the same checks, before we shortened the skill instructions.

Two more cases favour the skill. The churn report requires a source marker that the brief never mentions. It passed three times with the skill and never without it. The review requires Blue Pencil pattern IDs. It passed once with the skill and never without it.

The [trial results and commands](./evals/README.md#paired-trials) show which cases failed. This small sample measures compliance with the briefs and checks. It cannot tell us which edit a reader prefers. The [blind ballot](./evals/README.md#blind-comparisons) lets readers compare two edits without labels that identify the skill edit.

<details>
<summary>Earlier results on the original 14 cases</summary>

**Claude Sonnet 5.5 passed 8 of 14 cases in the single run shown for 10 December 2026.** Two failures recurred in every run that day. The churn report kept an unsourced “industry experts” claim and the review exceeded 500 words. Other failures varied by run.

The [runner](./evals/README.md) starts Claude Code without your settings and loads this repo as a plugin. The model has to find the skill from its description. Each case specifies what must stay and what must go. A second model checks for unsupported claims.

The checks changed before the 10 December run. **Compare results within a date only.** Each score covers one run per case. Fourteen cases run once each can’t measure small differences. The review case expects pattern IDs that only the skill supplies.

| Date | Model | With Blue Pencil | Without |
| --- | --- | --- | --- |
| 10 December 2026 | Claude Sonnet 5.5 | 8 of 14 | not run |
| 8 December 2026 | Claude Opus 5.5 | 14 of 14 | not run |
| 8 December 2026 | Claude Sonnet 5.5 | 12 of 14 | 7 of 14 |

**Baseline failures and how to repeat the checks**

On 8 December, runs without the skill invented lines (“and that was the part that scared me”), dropped a source link, lost hedges and expanded a post by half.

```bash
python3 evals/run.py --repeat 3
python3 evals/run.py --repeat 3 --no-skill
```

The first command gives per-case pass rates. The second runs the same checks without the skill.

For a separate check on false positives, the scanner ran on 306,000 words of public-domain prose from before 2022. It flagged 0.33 hits per 1,000 words and found a cluster in under 1% of passages.

</details>

## Contributing

We welcome new patterns, false-positive reports and test cases. See the [contribution guide](./CONTRIBUTING.md) and [changelog](./CHANGELOG.md).

PR titles follow [Conventional Commits](https://www.conventionalcommits.org). [release-please](https://github.com/googleapis/release-please) reads the squash-merged commits, keeps a release PR open with the next version and changelog entry, and publishes the release with the skill zip attached when that PR is merged.

## Credits and licence

Blue Pencil succeeds [Better Writing](https://github.com/forjd/better-writing) and uses the [MIT licence](./LICENSE).

Editors once marked copy with a blue pencil because the marks disappeared when the page was photographed for print. The reader saw the writer, not the edit.

Its ideas draw on [blader/humanizer](https://github.com/blader/humanizer), [stop-slop](https://github.com/hardikpandya/stop-slop), Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), and a dozen other projects and papers, each credited with its licence in [`references/sources.md`](./skills/blue-pencil/references/sources.md). All text and code here is original.

The logo and banner are set in [Instrument Serif](https://github.com/Instrument/instrument-serif), [Caveat](https://github.com/googlefonts/caveat), [Inter](https://github.com/rsms/inter), and [IBM Plex Mono](https://github.com/IBM/plex), all under the SIL Open Font License. [`scripts/brand.py`](./scripts/brand.py) rebuilds them.

---

<p align="center">
  <a href="https://github.com/danjdewhurst/blue-pencil/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/danjdewhurst/blue-pencil?style=flat-square&label=release&color=2459D8"></a>
  <a href="https://github.com/danjdewhurst/blue-pencil/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/danjdewhurst/blue-pencil/ci.yml?branch=main&style=flat-square&label=CI"></a>
  <a href="./skills/blue-pencil/SKILL.md"><img alt="Agent Skill" src="https://img.shields.io/badge/agent%20skill-blue--pencil-173E9F?style=flat-square"></a>
  <a href="./LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17191F?style=flat-square"></a>
</p>
