<p align="center">
  <img src="assets/echo.svg" alt="Echo: put the best minds to work on yours" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-5eead4?style=flat-square"></a>
  <a href="https://github.com/romene-dev/echo/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/romene-dev/echo/tests.yml?style=flat-square&label=tests"></a>
  <img alt="Agent skill" src="https://img.shields.io/badge/agent-skill-a78bfa?style=flat-square">
  <a href="https://x.com/Romene_x"><img alt="Follow @Romene_x on X" src="https://img.shields.io/badge/follow-%40Romene__x-000000?style=flat-square&logo=x"></a>
</p>

**Echo puts the thinking of the people you admire to work on your own tasks.** Name a great engineer, designer, athlete or founder. Your agent researches their own interviews, writing and decisions, and builds an *echo*: their working principles, the questions they ask, what they reject, and how they talk. Then hand it real work.

- A legendary programmer **reviews your pull request** against the principles they actually code by.
- A design icon **critiques your onboarding screen**.
- A champion **diagnoses your training plateau**.
- A founder **pressure-tests your launch plan**.
- Their principles **export as a brief** you can drop into CLAUDE.md, a plan, or any other agent.

It runs inside your AI coding agent, right where you code, plan and research. You can also invent your own character, from a strict code reviewer to an over-the-top hype friend.

<p align="center">
  <img src="assets/demo.gif" alt="Echo in an AI agent: create a John Carmack echo, have it review report.py with the exact lines highlighted, then export his principles as a brief" width="100%">
  <br><sub>Condensed from a real test run.</sub>
</p>

## Not just famous people

Echo works for the people you actually learn from too: your tech lead, a mentor, the sharpest reviewer on your team. Give it the material you're allowed to use and it builds the same sourced echo:

- Slack threads or channels you've exported
- Code review comments and design docs
- Meeting notes, emails, talks and recordings

Say **"Create an echo of my tech lead Sam from these files"** and attach them. Echoes of private people are built only from what you supply, never from web searches, and they stay in your own project.

Want Echo to pull straight from Slack, Notion or Google Docs? [Vote for the one you'd use](https://github.com/romene-dev/echo/issues/3) and we'll build the most requested one first.

## How well it works

See it on a real screen: [a Dieter Rams echo reviews a settings screen, before and after](docs/examples/rams-settings-review.md). Or run one locally: [a John Carmack echo reviews a Python file](docs/examples/carmack-code-review/README.md), with the input file and a script that checks its findings.

Same echoes, same tasks, judged blind (1 to 5) against an earlier version of the skill:

| Segment | Measure | Before | Echo 1.0 |
| --- | --- | --- | --- |
| **Conversation** | Replies free of assistant habits | 2.0 | **4.5** |
| | Naturalness | 3.0 | **4.5** |
| | Factual accuracy | 4.5 | **5.0** |
| **Code review** | Clean, focused experience | 3 | **5** |
| **Product design** | Usefulness of the critique and plan | 3 | **5** |
| | Grounding in the designer's principles | 4 | **5** |

[How we test](docs/results.md)

## Install

**Plugin install** (one command):

```text
/plugin install echo --marketplace romene-dev/echo
```

<details>
<summary>Other ways to install</summary>

**Plugin install, two steps:**

```text
/plugin marketplace add romene-dev/echo
/plugin install echo@echo
```

**Into one project.** This copies the skill into the project and creates the folders your echoes live in:

```bash
git clone https://github.com/romene-dev/echo.git
python3 echo/scripts/install_project.py --host claude --project /path/to/your/project
```

Use `--host codex` if your agent reads skills from `.agents/skills/`. Requires Python 3.10+.

**Skills CLI** (Claude Code, Codex, Cursor and other agents):

```bash
npx skills add romene-dev/echo
```

**Skill installer:**

```text
$skill-installer install https://github.com/romene-dev/echo/tree/main/skills/echo
```

Restart your agent after installing so it picks up the skill. Upgrading from an older `/persona` version? See [setup](docs/setup.md).

</details>

## Ready-made briefs

Don't want to install anything yet? Copy a brief into your CLAUDE.md, AGENTS.md or any agent's instructions:

- [Code like John Carmack](briefs/john-carmack.md): explicit state, measure before optimizing, no platforms for imaginary requirements.
- [Design like Dieter Rams](briefs/dieter-rams.md): as little design as possible, honest, self-explaining products.

Each is generated from a sample echo with `brief.py`, with sources listed. Make your own with "[Name]'s principles as a brief".

## Use

Type `/echo` (or `$echo`, depending on your agent), then just ask:

```text
Create an echo of Dieter Rams
Ask Dieter Rams to review the settings screen in ./design/settings.png
How would Dieter Rams simplify it?
Dieter Rams's principles as a brief
```

| Say | What happens |
| --- | --- |
| **Create an echo of [name]** | Researches their own words: beliefs, working principles, and how they speak. |
| **Create an echo of [name] from these files** | Builds an echo of someone you know (a lead, a mentor) only from the material you attach. |
| **Create an echo** + any description | Invents a custom character, e.g. "a strict code reviewer who hates clever one-liners". Say "Talk to [name]" to start. |
| **Ask [name] to review this** | Reviews your code, design, doc or plan against their principles, with specific fixes. |
| **How would [name] plan this?** | Does the work their way: a plan, a refactor, copy, a training block. |
| **Ask [name] to coach me on...** | Diagnoses your problem with their methods and gives a next step. |
| **[Name]'s principles as a brief** | Writes `echo-briefs/<name>.md` to hand to other agents, plans or CLAUDE.md. |
| **Get feedback from [name] and [name]** | A panel: each view separately, then where they agree and disagree. |
| **Talk to [name]** / **End echo** | Just talk, in their voice. One echo is active at a time. |
| **List echoes** / **Delete** / **Restore** | Manage your library. Deletes are recoverable. |

More examples, from code review to an invented character:

<p align="center">
  <img src="assets/demo.svg" alt="Four echoes: John Carmack reviewing code, Dieter Rams critiquing a settings screen, Ada Lovelace in conversation, and a custom hype-friend echo" width="100%">
</p>

## What makes it different

- **Principles, not impressions.** Every echo stores the rules the person actually works by, each linked to a dated source, so reviews and plans are specific, not a list of famous quotes.
- **It does your work.** Reviews point at the exact line or element and suggest the fix. Plans are concrete. Correctness and your requirements always come first.
- **It sounds like them.** Creation studies unscripted interviews for how they actually talk: answer length, bluntness, whether they ask questions back.
- **It holds their views, not yours.** Unpopular positions stay as the person stated them, and gaps are admitted instead of filled with stereotypes.
- **Portable.** A brief carries their principles into any other agent or workflow.

## How an echo is stored

Each echo is a folder of plain Markdown in your project. Nothing is sent anywhere.

```text
echoes/
  ada-lovelace/
    philosophy.md     values, beliefs and working principles
    psychology.md     decision patterns, plus "How they speak"
    emotions.md       feelings they described or others reported
    experiences.md    key events, linked to evidence
    evidences/
      communication/  interviews and letters, with dates and links
      work/           what they built and did
```

Want to see a finished one first? The [samples](samples/README.md) folder shows two complete, clearly labeled echoes. They are samples only and are never installed for you.

## Fine print

- Echoes of real people are AI simulations built from public material, or private material you are authorized to use. They never claim to be the person, and answer honestly if you sincerely ask.
- A profile is a synthesis of linked sources, not a verified statement of the person's views. Applying it to work they never saw is an interpretation of how they work, not their actual opinion of your code.
- Echoes keep short excerpts and summaries, not copies of whole articles or transcripts.
- Video works through captions or transcripts. Audio and voice are not supported yet.

## Learn more

[The story behind Echo](https://dev.to/romene/john-carmack-reviewed-my-code-and-dieter-rams-roasted-my-ui-well-their-echoes-did-51j0) · [Beginner guide](docs/guide.md) · [Results](docs/results.md) · [Setup and upgrading](docs/setup.md) · [Testing](docs/verification.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)

---

Made by Romene · [X @Romene_x](https://x.com/Romene_x) · [Medium](https://medium.com/@romene)
