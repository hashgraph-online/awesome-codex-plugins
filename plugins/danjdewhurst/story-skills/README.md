<a id="readme-top"></a>

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/readme/hero-dark.svg">
  <img src="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/readme/hero-light.svg" alt="Story Skills" width="408">
</picture>

<p><b>Write fiction in Markdown. Catch continuity errors across chapters.</b><br>
Agent Skills for Claude Code, Codex, and other agents, plus the optional <code>story</code> CLI.</p>

<p>
  <a href="https://www.npmjs.com/package/story-skills"><img src="https://img.shields.io/npm/v/story-skills?style=flat-square&color=7c3aed&label=npm" alt="npm version"></a>
  <a href="https://github.com/danjdewhurst/story-skills/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/danjdewhurst/story-skills/ci.yml?branch=main&style=flat-square&label=CI" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-7c3aed?style=flat-square" alt="MIT license"></a>
</p>

<p>
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#skills">Skills</a> ·
  <a href="#companion-cli">CLI</a> ·
  <a href="#examples">Examples</a> ·
  <a href="https://danjdewhurst.github.io/story-skills/">Documentation</a>
</p>

</div>

| [Chapter 2 · The Millpond](examples/the-unraveled-thread/chapters/chapter-02.md) | [Chapter 4 · The Lock Gate](examples/the-unraveled-thread/chapters/chapter-04.md) |
| :--- | :--- |
| *“Edran Vale was pulled from the millpond on a grey Tuesday.”* | *“Jonas met Edran at the lock gate at midnight, and Edran told him which page mattered.”* |

**Edran died in chapter 2.** Why is he in the cast of chapter 4? The [continuity checker](#the-continuity-engine) compares the death record with each chapter’s cast and points you to the file to fix.

## Quick start

Choose one install method, then ask your agent to **“Start a new story.”** The agent creates a story bible, folders, and indexes. As you add characters, scenes, and chapters, each gets a Markdown file you can edit in any text editor.

**Claude Code** · Run these commands inside a Claude Code session.

```shell
/plugin marketplace add danjdewhurst/story-skills
/plugin install story-skills@story-skills
```

**Codex** · Run these commands in a terminal.

```shell
codex plugin marketplace add danjdewhurst/story-skills
codex plugin add story-skills@story-skills
```

**Other agents** · For agents that read `SKILL.md`, use the [Agent Skills CLI](docs/getting-started.md#install-the-skills).

```shell
npx skills add danjdewhurst/story-skills
```

| If you want to… | Start here |
| :--- | :--- |
| Use Claude without a terminal | [Upload a skill to claude.ai](docs/writers-start-here.md) |
| Work on a book you already started | [Import a manuscript](#import-an-existing-manuscript) |
| Try a guided first session | [Getting started](docs/getting-started.md) |
| Work in a browser without setup | [Plothold](#prefer-an-app), a paid, hosted app with a free trial |

## The continuity engine

Try [The Unraveled Thread](examples/the-unraveled-thread/), a mystery with deliberate mistakes. Watch the demo below, or clone the repository and run the check with Node 18 or later. The command exits with status 1 because the story has continuity errors.

```shell
git clone https://github.com/danjdewhurst/story-skills.git
cd story-skills
node bin/story.js continuity examples/the-unraveled-thread
```

<div align="center">

<img src="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/demo.gif" alt="story continuity flags a character who died in chapter 2 but appears in chapter 4, a payoff that lands before its setup, and a question resolved before it is asked" width="900">

</div>

The checker reads YAML frontmatter. It does not infer deaths or promises from the prose. Here it finds four errors and three warnings, including a payoff that comes before its setup.

<details>
<summary><b>See all seven findings</b></summary>

<!-- replay exit=1 -->
```text
$ story continuity examples/the-unraveled-thread
Continuity check failed: 4 errors, 3 warnings, 0 dismissed
Coverage: 4/4 drafted prose chapters with a known cast, 3 characters, 1 died-in record, 1 knowledge entry
error: chapters/chapter-04.md lists edran-vale, who died in chapter-02; move posthumous appearances to mentions
error: continuity/promises/the-broken-compass.md pays off in chapter-02 before it is planted in chapter-03
error: continuity/questions/who-burned-the-mill.md resolves in chapter-02 before it is introduced in chapter-03
error: continuity/state.md knowledge-state[0] references missing chapter chapter-05
warning: chapters/chapter-03.md POV character nessa-thorn is not listed in characters [pov-not-in-cast]
warning: continuity/promises/the-sealed-letter.md was planted in chapter-01, 3 chapters ago, and has no payoff yet [promise-unpaid]
warning: continuity/state.md object-state[0] status active conflicts with worldbuilding/artifacts/vales-compass.md status destroyed [state-status-conflict]
```

</details>

For a memory or a posthumous reference, put the character in `mentions` instead of the cast. Record intentional exceptions in `continuity/exemptions.md`.

[How the checker works](https://ddewhurst.com/blog/story-skills-continuity-compiler-for-ai-fiction/) · [Project files](#how-it-works)

## Skills

<b>25 skills, premise to print</b> · Ask for the task in your own words. The [skills catalogue](docs/skills.md) explains which files each skill reads and updates.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/readme/skills-dark.svg">
    <img src="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/readme/skills-light.svg" alt="The skills in five stages: set up, plan, draft, revise, and send it out. series-continuity loops back to start the next book, and story-maintenance runs the CLI checks under every stage." width="100%">
  </picture>
</p>

<details>
<summary><b>Browse all skills and sample prompts</b></summary>

| Skill | Try saying |
|-------|------------|
| **premise-workshop**<br>Tests a spark as a premise, then hands off to `story init` | *"Is there a novel in this idea?"* |
| **story-init**<br>Scaffolds the story bible, folders, and registries | *"Start a new story"* |
| **manuscript-bible**<br>Extracts a cast, locations and events for your approval | *"Build a bible from my draft"* |
| **character-management**<br>Builds character profiles, relationships, and arcs | *"Create a character"* |
| **worldbuilding**<br>Builds locations, systems, factions, and invented terms | *"Design a magic system"* |
| **plot-structure**<br>Plans arcs with three-act, hero's journey, Save the Cat, and other structures | *"Create a plot arc"* |
| **theme-craft**<br>Finds the controlling idea, the moral argument, and the motifs | *"What's my story really about?"* |
| **genre-craft**<br>Checks genre conventions, such as mystery fair play, romance beats, and horror | *"Plan a fair-play mystery"* |
| **research**<br>Checks the real-world facts a story relies on, with sources and confidence | *"Fact-check the sailing in chapter 4"* |
| **chapter-writing**<br>Drafts chapters from an outline and the story context | *"Write the next chapter"* |
| **discovery-drafting**<br>Drafts from a story kernel, then reconciles the bible after each chapter | *"I want to discovery-write"* |
| **scene-craft**<br>Checks scene structure, dialogue, POV, and chapter openings | *"Does this chapter breathe?"* |
| **voice-style**<br>Keeps the style sheet: spellings, dialogue punctuation, and character voices | *"Set up a style sheet for this book"* |
| **verse-craft**<br>Writes and scans verse, with stresses and rhyme schemes shown | *"Does this limerick scan?"* |
| **interactive-fiction**<br>Plans branching books: choice graphs, endings, and Twine and ink builds | *"Plan where the branches rejoin"* |
| **revision-continuity**<br>Revises drafts and audits continuity and character state | *"Continuity-check chapter 3"* |
| **line-editing**<br>Edits lines with a reason for each change, and checks that character voices differ | *"Line edit chapter 3. Everyone sounds the same."* |
| **reader-panel**<br>Runs simulated persona reads before human readers see a chapter | *"Give me a simulated beta read of chapters 1 to 5"* |
| **feedback-triage**<br>Turns alpha and beta reader feedback into a revision plan | *"Triage the beta feedback"* |
| **editorial-review**<br>Handles sensitivity reads, permissions, the AI-use statement, and editor rounds | *"I'm quoting a song lyric as my epigraph. What do I need?"* |
| **submission**<br>Checks submission readiness and drafts the query letter, synopsis, and comp titles | *"Help me query agents"* |
| **publishing**<br>Self-publishing production: retailer metadata, ISBNs, EPUB and print interiors, and pricing | *"Get my book ready for KDP and IngramSpark in 6x9"* |
| **adaptation**<br>Carries the story into audiobook, screenplay, picture-book, comics, and translated editions | *"Make a narration script so I can audition narrators"* |
| **series-continuity**<br>Starts sequels and prequels, and checks shared canon across books | *"Start a prequel to The Last Ember"* |
| **story-maintenance**<br>Runs the deterministic CLI checks: validation, continuity, reports, and exports | *"Validate my story project"* |

</details>

For a general prose check alongside `line-editing`, try [blue-pencil](https://github.com/danjdewhurst/blue-pencil).

## Companion CLI

Use `story` with or without an agent. The CLI checks files, tracks progress, and builds books. It has no runtime dependencies beyond Node 18 or later.

```shell
npm install -g story-skills
story --help
```

For a standalone binary, use `brew install danjdewhurst/tap/story-skills` on macOS or Linux, or [download and verify a release](docs/getting-started.md#install-the-story-cli).

| Command | Purpose |
|---------|---------|
| `story init "The Last Ember"` | Create a story project |
| `story check [path] --strict` | Run validation, link checks, and continuity in one scan; `--strict` also fails on warnings |
| `story next [path]` | Recommend the next writing or maintenance action |
| `story knowledge sera-voss --at chapter-03` | Show what a character knew at a chapter |
| `story build [path] --format epub` | Build an EPUB with the cover, publishing metadata, and accessibility metadata |

The [CLI reference](docs/cli-reference.md) covers all commands and flags. See [import, export, and builds](docs/manuscripts.md) for Word, print, HTML review copies, screenplays, Twine, and ink.

## Import an existing manuscript

```shell
story import draft.md --title "The Lost Coast" --genre mystery
```

Import Markdown, plain text, Word, OpenDocument, EPUB, or a folder of chapter files. The CLI splits the draft at chapter headings and creates a story project with a chapter registry and word counts. See [import options](docs/manuscripts.md#import-an-existing-manuscript).

## How it works

Each skill reads the story bible in `story.md`. Chapters identify characters and locations by ID. Each scene names its chapter. The files in `continuity/` track who knows what, who owns each object, and which promises still need a payoff. The next session starts from those same files.

<details>
<summary><b>The project layout that <code>story-init</code> creates</b></summary>

```
my-story/
├── story.md                  # Story bible: title, genre, themes, POV, tense
├── style-sheet.md            # Voice, house spellings, and watch words
├── characters/
│   └── _index.md             # Character registry
├── worldbuilding/
│   ├── _index.md             # World overview
│   ├── locations/
│   ├── systems/
│   ├── factions/
│   └── artifacts/
├── plot/
│   ├── _index.md             # Arc overview
│   ├── arcs/
│   └── timeline.md
├── scenes/
│   └── _index.md             # Machine-readable scene registry
├── continuity/
│   ├── state.md              # Character, object, and knowledge state
│   ├── questions/
│   │   └── _index.md
│   ├── promises/
│   │   └── _index.md
│   └── clues/
│       └── _index.md
├── glossary/
│   ├── _index.md
│   └── terms/
└── chapters/
    └── _index.md             # Chapter registry
```

</details>

Some files appear only when needed: `matter/` for front and back matter, `research/` for research notes, `progress.md` for the session log, and `continuity/exemptions.md` for dismissed findings. The [Project format reference](docs/project-format.md) and [`schemas/story.schema.json`](schemas/story.schema.json) define the contract.

## Examples

Complete books made with Story Skills:

- [**The Cormorant Tide**](https://github.com/danjdewhurst/the-cormorant-tide)
- [**Pippa and the Borrowed Star**](https://github.com/danjdewhurst/christmas-childrens-story), a children's Christmas story

| Project | What to look for |
| :--- | :--- |
| [The Last Ember](examples/the-last-ember/) | A fantasy with a magic system, a plot arc with foreshadowing, and a drafted chapter |
| [The Fall of the Citadel](examples/the-fall-of-the-citadel/) | A prequel to The Last Ember, linked with `series`. Run `story series examples/the-last-ember` for the chronology |
| [Harbor of Second Light](examples/harbor-of-second-light/) | A near-future mystery with memory technology and populated continuity state |
| [The Gull Rock Light](examples/the-gull-rock-light/) | A short branching story, built to Twine and ink |
| [Bo and the Missing Moon](examples/bo-and-the-missing-moon/) | A 32-page picture book with spread briefs |
| [The Left Luggage Office](examples/the-left-luggage-office/) | A weekly serial with episode questions and cliffhangers |
| [Salt and Lantern](examples/salt-and-lantern/) | An anthology of three stories by different writers |
| [The Unraveled Thread](examples/the-unraveled-thread/) | A deliberately broken project that shows the continuity findings |
| [Quatre heures dix-sept](examples/quatre-heures-dix-sept/) | A short story in French |
| [霧見駅の忘れもの](examples/kirimi-eki-no-wasuremono/) | A short story in Japanese, set in vertical columns |
| [ليست للبيع](examples/laysat-lil-bay/) | A short story in Arabic, built right to left |
| [Tide Tables](examples/tide-tables/) | A poetry collection that keeps every line break in its builds |

[Writing in other languages](docs/languages.md) covers what works in each language and script.

## Write a book with pull requests

[Story checks](templates/github/story-checks.yml) run on every push to `main` and every pull request. Other [GitHub Actions templates](templates/github/) can draft a chapter on a schedule or publish a review copy with paragraph links.

[Set up the workflows](docs/automation.md) and [check manuscript privacy](docs/automation.md#keeping-the-manuscript-private) before you publish. GitHub Pages sites are public by default.

## Prefer an app?

[Plothold](https://plothold.com/?ref=story-skills) pairs a writing partner with a chapter view and the same continuity checks. It imports Word drafts and exports EPUB, PDF, and Word.

The Story Skills maintainer runs Plothold as a separate paid service with a free trial. Subscriptions fund Story Skills development. Plothold stores your book on its servers. See its [privacy policy](https://plothold.com/privacy).

<a href="https://plothold.com/?ref=story-skills">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/readme/plothold-dark.png">
    <img src="https://raw.githubusercontent.com/danjdewhurst/story-skills/main/assets/readme/plothold-light.png" alt="Plothold with a sample mystery open: the writing partner on the left, and on the right each chapter's promises and open questions, with the story check all clear" width="900">
  </picture>
</a>

## Contributing

[Contributing guide](https://github.com/danjdewhurst/story-skills/blob/main/CONTRIBUTING.md) · [Development setup](docs/development.md) · [Skill evaluations](https://github.com/danjdewhurst/story-skills/blob/main/evals/README.md) · [Code of conduct](https://github.com/danjdewhurst/story-skills/blob/main/CODE_OF_CONDUCT.md) · [Changelog](CHANGELOG.md)

## License

Story Skills is released under the [MIT License](LICENSE).

<div align="center">
<br>
<sub><a href="#readme-top">Back to top</a></sub>
</div>
