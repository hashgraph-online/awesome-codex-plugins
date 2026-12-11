<p align="center">
  <a href="https://github.com/danjdewhurst/blue-pencil">
    <img src="./assets/banner.svg" width="100%" alt="Blue Pencil. An agent skill that edits prose so it reads clear, specific, and human. It cuts the habits. It keeps the facts.">
  </a>
</p>

<p align="center">
  <a href="https://github.com/danjdewhurst/blue-pencil/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/danjdewhurst/blue-pencil?style=flat-square&label=release&color=2459D8"></a>
  <a href="https://github.com/danjdewhurst/blue-pencil/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/danjdewhurst/blue-pencil/ci.yml?branch=main&style=flat-square&label=CI"></a>
  <a href="./skills/blue-pencil/SKILL.md"><img alt="Agent Skill" src="https://img.shields.io/badge/agent%20skill-blue--pencil-173E9F?style=flat-square"></a>
  <a href="./LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17191F?style=flat-square"></a>
</p>

<p align="center">
  <a href="#install">Install</a> &middot;
  <a href="#use">Use</a> &middot;
  <a href="#before-and-after">Before and after</a> &middot;
  <a href="#the-script">The script</a> &middot;
  <a href="#evals">Evals</a> &middot;
  <a href="./CHANGELOG.md">Changelog</a>
</p>

Editors once marked copy with a blue pencil because the mark did not show up when the page was photographed for print. The reader saw the writer, not the edit. That is the aim here.

Blue Pencil is an [Agent Skill](https://agentskills.io): a folder of instructions, references, and a small script that your coding or chat agent loads when you ask it to edit, review, or draft prose. It removes the habits that make text read as generic or machine-made, and it checks its own work so that no fact is lost or invented on the way.

Blue Pencil is the successor to [Better Writing](https://github.com/forjd/better-writing).

## Install

Any agent that reads [Agent Skills](https://agentskills.io) (Claude Code, Codex, Cursor, Gemini CLI, and others):

```bash
npx skills add danjdewhurst/blue-pencil
```

As a Claude Code plugin:

```text
/plugin marketplace add danjdewhurst/blue-pencil
/plugin install blue-pencil@blue-pencil
```

As a Codex plugin:

```bash
codex plugin marketplace add danjdewhurst/blue-pencil
codex plugin add blue-pencil@blue-pencil
```

As a Gemini CLI extension:

```bash
gemini extensions install https://github.com/danjdewhurst/blue-pencil
```

In the Claude apps: download [`blue-pencil-skill.zip`](https://github.com/danjdewhurst/blue-pencil/releases/latest/download/blue-pencil-skill.zip) from the latest release and upload it on the Skills page of Claude's settings.

By hand: copy `skills/blue-pencil/` into your agent's skills folder, for example `~/.claude/skills/blue-pencil/`.

## Use

Ask in your own words. The skill picks the lightest edit that does what you asked.

```text
Fix the spelling in this button label.
Light edit this, keep my voice. It's going to my boss.
This README intro reads like marketing. Tighten it for developers.
Humanise this launch email. Keep every fact.
Review this landing page. Does it read as AI? Don't rewrite it.
Write a short email to the team from these notes.
```

| You ask to | It changes |
| --- | --- |
| proofread, fix spelling or grammar | the errors, and nothing else |
| light edit, keep my voice | errors, real ambiguities, artefacts, and filler it can name |
| rewrite, tighten, make clearer | clusters of patterns, order, and length |
| humanise, de-AI, remove slop | every cluster, in a stricter pass |
| draft from notes | everything, from your substance only, with gaps marked |
| review | nothing: you get findings with pattern IDs |

## What makes it different

Most anti-slop skills are a list of banned words and a rule to make everything punchy. Blue Pencil starts from a different idea: generic prose is a pile of defaults, choices that suit the widest range of readers and so fit none of them. It replaces each default with a choice made for this reader, from what the writer actually knows.

- **It does not invent.** "Make it concrete" tempts a model to make up numbers, customers, and quotes. Blue Pencil keeps every fact at the strength the source gives it, and where a fact is missing it writes a gap marker such as `[churn figure needed]`. Its script lists any number, name, date, quote, or link that a rewrite dropped or added.
- **It keeps your voice.** Rewrites drift towards model house style: fewer contractions, less first person, fewer hedges, longer words. The script measures that drift, so "keep my voice" can be checked instead of assumed.
- **It acts on clusters, not single words.** A lone "delve" or em dash is a word choice, which only a strict pass (humanise, de-AI) removes. Most entries in the catalogue say when to leave the pattern alone, and genre cards exempt what is correct in a genre, such as passive voice in a methods section or bullets in release notes.
- **It does not ban the em dash.** The dash is the best known and least reliable tell, and text with nothing but commas and full stops now reads as machine-made too.
- **Its thresholds come from human prose.** The scan fires 0.33 times per 1,000 words on 306,000 words of public-domain writing from before 2022, and finds a cluster in under 1% of passages.
- **It is tested.** Fourteen eval fixtures run through Claude Code with the skill installed, and a second model checks each output for invented claims. See [Evals](#evals).

## Before and after

Each "after" is the reference rewrite for an eval fixture in [`evals/`](./evals/).

**A launch email** (strict pass, "keep every fact"). Before:

> I hope this email finds you well! We're absolutely thrilled to announce the launch of Shared Calendars, a groundbreaking new feature that will revolutionize the way your team plans its week. It's not just a calendar — it's a whole new way of working together. Starting Tuesday 4 March, every workspace on the Team plan can create up to 20 shared calendars, and changes sync across devices in under 5 seconds, ensuring everyone stays on the same page. Whether you're a small startup or a growing enterprise, Shared Calendars empowers you to unlock seamless collaboration. To get started, simply open Settings > Calendars and click New shared calendar. We can't wait to see what you build!

After:

> From Tuesday 4 March, every workspace on the Team plan can create up to 20 shared calendars. Changes sync across devices in under 5 seconds, so everyone sees the same plan for the week.
>
> To set one up, open Settings > Calendars and click New shared calendar.

The date, the plan, the limit, the sync time, and the menu path all survive. Nothing new was added to fill the space.

**A PR review reply.** The reviewer asked whether a retry change affects the nightly export. Before (about 120 words):

> Great question! To recap the issue, the export job was failing intermittently because the database connection would time out under load, which caused the whole batch to be retried from the start. After a thorough investigation, I identified that the root cause was the retry logic in `export_runner.py`, … To answer your question: yes, the nightly export job is affected, but only positively …

After:

> Yes, and only for the better. If a chunk fails, the nightly export now retries just that chunk, up to 3 times, instead of starting the whole batch again.

**A light edit that keeps the voice.** "Light edit this, keep my voice. It's going to my boss." The draft has "I think", "probably", "honestly", "lol", and one "delve". The right answer keeps all of them and fixes "48 hours notice" to "48 hours' notice".

## The script

[`bluepencil.py`](./skills/blue-pencil/scripts/bluepencil.py) ships inside the skill. It needs Python 3.9 or later and nothing else; CI tests it on 3.9, 3.10, and 3.13. The agent runs it; you can too.

```text
$ python3 skills/blue-pencil/scripts/bluepencil.py scan launch-email.md
launch-email.md: 2 artefact(s), 8 pattern hit(s), 1 cluster(s)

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

| Command | What it reports |
| --- | --- |
| `scan FILE` | artefacts (leaked citation markup, hidden characters, chat-tool tracking parameters, chatbot leftovers, unfilled placeholders), pattern hits with IDs, clusters, and rhythm notes |
| `compare SOURCE EDIT` | numbers, dates, names, quotes, inline and fenced code, and links dropped or added, and voice drift. `--context BRIEF` names other source material, such as the notes for a draft, so its facts do not count as new |
| `profile FILE` | a writer's voice profile: sentence lengths, contractions, pronouns, hedges, punctuation |

Add `--json` for machine-readable output. `scan --fail-on artefacts` exits 1 when it finds one, for use in CI or a pre-commit hook; a file it cannot read exits 2. Phrase patterns and most artefacts are skipped in code blocks, inline code, link URLs, and block quotes, so a README that quotes a bad example there does not fail. Link text is prose and is scanned. Hidden characters and chat-tool tracking parameters are found everywhere, quotes and code included, because they hide in pasted text and URLs.

## Evals

Each fixture in [`evals/fixtures/`](./evals/fixtures/) is a brief, an input, the facts that must survive, and what must go. The runner starts Claude Code with none of your settings, loads this repo as a plugin, and leaves the model to find the skill from its description. A second model then lists any claim in the output that the source does not support.

Results, one run per fixture. The checks became stricter on 10 December 2026, before that day's run, so compare results only within one date:

| Date | Model | With Blue Pencil | Without |
| --- | --- | --- | --- |
| 10 December 2026 | Claude Sonnet 5.5 | 8 of 14 | not run |
| 8 December 2026 | Claude Opus 5.5 | 14 of 14 | not run |
| 8 December 2026 | Claude Sonnet 5.5 | 12 of 14 | 7 of 14 |

On 10 December, two fixtures failed in every run: the churn report kept an unsourced "industry experts" claim, and the review went past its 500-word limit. The other failures changed from run to run. On 8 December, without the skill, the failures were invented lines ("and that was the part that scared me"), a dropped source link, lost hedges in a keep-my-voice edit, and a post that grew by half. One fixture, the review, expects pattern IDs, which only the skill provides. Fourteen fixtures and one run each cannot measure small differences; read the outputs, not only the count. [`evals/README.md`](./evals/README.md) explains how to run them.

## What it will not do

**It will not try to beat AI detectors.** Detectors misjudge fluent non-native and neurodivergent writers, and no edit can guarantee a score. If you ask, it does a strict editing pass and says in its note that nothing is guaranteed. It never uses evasion tricks such as synonym swaps, inserted typos, look-alike characters, or translation round trips, because they damage the text and current detectors are trained to spot them.

It will not fact-check, either. If something in your draft looks wrong, it flags it and leaves the correction to you.

## Contributing

New patterns, false-positive reports, and fixtures are welcome. See [CONTRIBUTING.md](./CONTRIBUTING.md).

PR titles follow [Conventional Commits](https://www.conventionalcommits.org). [release-please](https://github.com/googleapis/release-please) reads the squash-merged commits, keeps a release PR open with the next version and changelog entry, and publishes the release with the skill zip attached when that PR is merged.

## Credits

Blue Pencil is a rewrite of [forjd/better-writing](https://github.com/forjd/better-writing) by the same author. Its ideas draw on [blader/humanizer](https://github.com/blader/humanizer), [stop-slop](https://github.com/hardikpandya/stop-slop), Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), and a dozen other projects and papers, each credited with its licence in [`references/sources.md`](./skills/blue-pencil/references/sources.md). All text and code here is original.

The logo and banner are set in [Instrument Serif](https://github.com/Instrument/instrument-serif), [Caveat](https://github.com/googlefonts/caveat), [Inter](https://github.com/rsms/inter), and [IBM Plex Mono](https://github.com/IBM/plex), all under the SIL Open Font License. [`scripts/brand.py`](./scripts/brand.py) rebuilds them.

## License

[MIT](./LICENSE)
