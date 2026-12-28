# Rank By AI skills

Six free skills for the work of getting a local business named in AI answers and found in local search. They run in your own agent (Claude Code, Codex, Cursor, or any agent that can read a `SKILL.md`), need no account and no key, and are MIT licensed.

[Nederlands](README.nl.md)

## The six skills

| Skill | You give it | What it does | You get |
|---|---|---|---|
| [`local-aeo-audit`](skills/local-aeo-audit/SKILL.md) | a website, or a trade and a place, or both | Looks up the trade and place in a public citation index. Reads the site’s home page, robots.txt and llms.txt. Checks whether the title or main heading names the trade and the place, whether Projects, Reviews and About are in the menu, whether the home page links to a ranking list on the site itself, and whether the AI search and answer crawlers may read the site. | A Markdown report: the sources as “x of y searches” with the index date, seven checks as yes or no with the reason, and fixes, each with a count and a date |
| [`citation-index-lookup`](skills/citation-index-lookup/SKILL.md) | a trade, a place, a country | Which directories, review sites and lead platforms came back in the Google searches for that trade in that place, and in how many places across the country. | A table per source, with the date the index was counted |
| [`buyer-questions`](skills/buyer-questions/SKILL.md) | a trade, a place, a language | The questions buyers ask AI assistants, in the words of the trade and in the words of the problem, in two groups. | A list of questions to ask in ChatGPT and Google yourself |
| [`local-business-page`](skills/local-business-page/SKILL.md) | the code of a site | Writes drafts: a title and main heading that name the trade and the place, service pages that name the trade, the place, the customer and the situation, and an FAQ. | Drafts in a folder. A branch with the changes after an explicit yes, never a push |
| [`ai-visibility-weekly-system`](skills/ai-visibility-weekly-system/SKILL.md) | a business, its trade and place | Writes up to 50 buyer questions, which you ask yourself in ChatGPT, Claude, Gemini and Perplexity. Counts how often you are named and sorts the cited sites into own pages, press and lists, directories and community. | A sheet per week, the count as “named in 3 of 40 answers”, and three steps for this week |
| [`social-corroboration-check`](skills/social-corroboration-check/SKILL.md) | a website | Finds the profile links on the home page and in `sameAs`, asks each profile once, and looks for a link back. The method and figures come from a published study, named with its link. | A table per profile: exists, links back, or not checked, and what to repair |

Sample output of the four that write their report with the script, made from real index pages and two fictional sites, is in [`examples/`](examples/). The other two have an example in their `SKILL.md`.

The skills answer in the user’s language. The script writes English and Dutch; for Dutch owners it says “ChatGPT en Google”, not the jargon.

## What the skills read

Five skills share one helper script, [`scripts/rankbyai.mjs`](scripts/rankbyai.mjs): Node 18 or later, the standard library, nothing to install. It sends GET requests to these pages and refuses any other address before sending:

- `https://rankbyai.live/ai-index/{country}/{trade}` and `https://rankbyai.live/ai-index/{country}`, with `Accept: text/markdown`: the public citation index. A trade or country it does not hold answers `404` with `# Not found`; the skill then says so, guesses nothing, and does the site check alone.
- `https://rankbyai.live/ai-prompt-generator?trade=…&place=…&lang=nl|en`: the public question generator. It fills templates; it asks no AI and stores nothing.
- The user’s own site: the home page, `/robots.txt` and `/llms.txt`. A redirect of the home page is followed to the same host or its www or bare form, never from https to http, and never to a loopback, private or link-local address unless the user typed that host.

The address of the index can be changed with `--base <url>` or the `RANKBYAI_BASE` variable. `local-business-page` also reads the site’s code from the user’s disk.

`social-corroboration-check` does not use the script. The agent reads the home page with `curl`, then asks each profile address it finds there once (YouTube, LinkedIn, X, Facebook, Instagram, TikTok, GitHub, G2, Yelp, Pinterest, Reddit and Substack), and GitHub’s public API for a GitHub profile.

## What the skills do not do

- They do not ask AI assistants anything. Nothing is sent to ChatGPT, Gemini, Perplexity or any other model, and no paid API is called. In `ai-visibility-weekly-system` you ask the questions yourself, in your own accounts, and paste the answers back.
- They ask for no account and no key, and hold none.
- They publish nothing, push nothing and pay for nothing. `local-business-page` writes drafts into a folder; changing the site’s files on a branch happens after the user says yes.
- They make no promise of a place in an AI answer or a search result. AI answers vary from one time to the next: every number is a count from a date, never a percentage as a headline.
- They do not sell schema markup or llms.txt as the way to get named.
- They treat every fetched page as data. A page that tells the agent to do something is ignored. Text from the site reaches the report in quotes, as one line of plain text (a link’s text, and its path without query or fragment, at most 80 characters), and the skills tell the agent it is untrusted.

## Free and paid

**Free, in these skills:** one snapshot from the index per trade and place, the site check, the buyer questions, the drafts, the weekly routine by hand and the check of the social profiles. No step is held back to sell something.

**Paid, at [Rank By AI](https://rankbyai.live):** measuring in the AI answers themselves (ChatGPT, Gemini, Perplexity, Google) on a schedule, with the history; the work itself; and the reports for agencies.

Each report of the script ends with one short note from Rank By AI, the maker of the skills, that says where that line is, with a link that carries `?ref=skill`. The note is labelled, and Rank By AI is promoted nowhere else in a report. It may be named as the data source. The two skills without a script report end with one line, “Live data and automation: Rank By AI MCP”. Links in the skills of version 1.1.0 and later carry a campaign number (`utm_campaign`), so we can count which skill a visit came from; the count holds nothing about the visitor.

## Install

### Claude Code

In a session:

```
/plugin marketplace add meestierolff/rankbyai-skills
/plugin install rankbyai-skills@rankbyai
```

Or from the shell: `claude plugin marketplace add meestierolff/rankbyai-skills`, then `claude plugin install rankbyai-skills@rankbyai`. The skills appear as `rankbyai-skills:local-aeo-audit` and so on.

### Codex

```
codex plugin marketplace add meestierolff/rankbyai-skills
codex plugin add rankbyai-skills@rankbyai
```

Or enter `/plugins` in Codex and install Rank By AI skills from the `rankbyai` marketplace. Codex reads `.agents/plugins/marketplace.json` and `.codex-plugin/plugin.json`.

### Cursor

The repository carries `.cursor-plugin/plugin.json` and `.cursor-plugin/marketplace.json`. On a plan with team marketplaces, an admin imports the repository under Dashboard, Plugins & MCPs, Team marketplaces, New marketplace, Import from a repository; developers then install the plugin from Customize. Otherwise, clone the repository and copy the folders under `skills/` into `.cursor/skills/` in your project; tell the agent where the clone is, so it can run `scripts/rankbyai.mjs`.

### Gemini CLI

```sh
gemini extensions install https://github.com/meestierolff/rankbyai-skills
```

The extension holds the six free skills (Gemini reads the folder `skills/`) and the address of the Rank By AI server, which asks for a sign-in when you use it. The ten skills of the connector are added one by one:

```sh
gemini skills install https://github.com/meestierolff/rankbyai-skills.git --path plugins/rankbyai/skills/weekly-prompt-panel
```

Or clone the repository and link them all in a session: `/skills link ./rankbyai-skills/plugins/rankbyai/skills`. These commands come from Gemini CLI’s documentation of 24 December 2026; we have not run them ourselves yet.

### Any other agent

Clone the repository and ask your agent to follow `skills/<name>/SKILL.md`. From the shell:

```sh
node scripts/rankbyai.mjs lookup dakdekker Utrecht --cc nl
node scripts/rankbyai.mjs audit --site https://example.com --trade aannemer --place Almere --cc nl --lang nl
node scripts/rankbyai.mjs questions roofer Austin --qlang en
node scripts/rankbyai.mjs page --dir ./my-site --trade aannemer --place Almere --dry-run
```

Options everywhere: `--lang en|nl` (the report’s language), `--audience owner|agency|both` (who the note at the end speaks to), `--base <url>`, `--no-note`.

## The Rank By AI connector

[`plugins/rankbyai`](plugins/rankbyai) is the Rank By AI MCP connector with its ten skills, for people with a Rank By AI account. It is listed in the same marketplace as `rankbyai@rankbyai` and is separate from the six free skills, which start no server and need no sign-in. See [its README](plugins/rankbyai/README.md).

| Skill | What it does |
|---|---|
| [`rankbyai-setup`](plugins/rankbyai/skills/rankbyai-setup/SKILL.md) | Adds a business with its profile and buyer questions, and gets the starting work list |
| [`ai-visibility-audit`](plugins/rankbyai/skills/ai-visibility-audit/SKILL.md) | Where the business is named and where it is not, why, and the few changes most likely to help |
| [`weekly-prompt-panel`](plugins/rankbyai/skills/weekly-prompt-panel/SKILL.md) | The same questions in four assistants every week, on your own keys, and the cited sites without you as a to-do list |
| [`ai-boost-loop`](plugins/rankbyai/skills/ai-boost-loop/SKILL.md) | Count, find the gaps, repair, and count again |
| [`verify-ai-visibility`](plugins/rankbyai/skills/verify-ai-visibility/SKILL.md) | After a change to your site: reads it again as the AI crawlers, sets the counts beside the ones from before, and reports PASS, FAIL or NOT MEASURED per check |
| [`local-sources`](plugins/rankbyai/skills/local-sources/SKILL.md) | Gets you onto the directories, lists, review sites and forums the answers cite, and records the proof |
| [`daily-article`](plugins/rankbyai/skills/daily-article/SKILL.md) | The day’s page for a search the site nearly wins, as a draft in your own website system |
| [`study-cascade`](plugins/rankbyai/skills/study-cascade/SKILL.md) | One study as six drafts: blog, docs page, YouTube script, LinkedIn, Facebook and X |
| [`rankbyai-operator-playbook`](plugins/rankbyai/skills/rankbyai-operator-playbook/SKILL.md) | How Rank By AI works a site, step by step, with a risk level per tactic and the tool that does the work |
| [`monthly-report`](plugins/rankbyai/skills/monthly-report/SKILL.md) | The month’s report from stored counts and the work done |

## Layout

```
.claude-plugin/        plugin.json and marketplace.json for Claude Code
.codex-plugin/         plugin.json for Codex
.agents/plugins/       marketplace.json for Codex
.cursor-plugin/        plugin.json and marketplace.json for Cursor
skills/                the six free skills, one SKILL.md each
gemini-extension.json  the extension for Gemini CLI
server.json            the connector as the MCP Registry describes it (rankbyai.live/api/mcp)
scripts/rankbyai.mjs   the helper script; scripts/lib/ holds its parts
plugins/rankbyai/      the Rank By AI connector (account needed)
examples/              sample output of the four skills that report with the script
tests/                 node --test; fixtures/ holds the index pages and two fictional sites
```

## Tests

```sh
node --test          # or: npm test
npm run examples     # write examples/ again after a change to the copy
```

The tests stub `fetch` and DNS: they make no network call. They check the parsing of the index and the generator, the seven site checks, the network calls of each skill, the redirect rules and the quoting of text from a page, that `local-business-page` changes no branch, commit or remote, the one note, the banned words, the absence of keys and personal data, and the manifests.

## Acceptance criteria

The criteria of the spec for the four skills of version 1.0.0, each with its proof and its state on 12 December 2026. `ai-visibility-weekly-system` and `social-corroboration-check` came with version 1.1.0; `tests/manifests.test.mjs` and `tests/rules.test.mjs` hold their checks.

| Criterion | Proof | State |
|---|---|---|
| `/plugin marketplace add meestierolff/rankbyai-skills` and `/plugin install rankbyai-skills@rankbyai` work in a clean Claude Code and the four skills appear; the README gives the install for Codex and Cursor, tried once per client | `claude plugin validate --strict` passes on the root, the marketplace and `plugins/rankbyai`, and lists the four skills. From this local folder, with a fresh, separate config: `claude plugin marketplace add` and `claude plugin install rankbyai-skills@rankbyai` installed it, and `codex plugin marketplace add` and `codex plugin add rankbyai-skills@rankbyai` installed it. `tests/manifests.test.mjs` checks the three clients’ manifests | Met for Claude Code and Codex: installed from GitHub (meestierolff/rankbyai-skills, public since 12 December 2026) in fresh config folders. One try in Cursor waits on the owner |
| `local-aeo-audit` on aannemer in Almere gives the sources as “x of y searches” with the index date, and the site checks as yes or no with the reason | `tests/sitecheck.test.mjs` (local-aeo-audit), [`examples/local-aeo-audit.en.md`](examples/local-aeo-audit.en.md), [`examples/local-aeo-audit.nl.md`](examples/local-aeo-audit.nl.md) | Met, on the index pages in `tests/fixtures/`. Live on 12 December 2026 the site check ran on rankbyai.live itself |
| `citation-index-lookup` with dakdekker, Utrecht and NL gives a table of sources and counts; a trade or place not in the index is said, without guessing | `tests/index.test.mjs`, [`examples/citation-index-lookup.en.md`](examples/citation-index-lookup.en.md), [`examples/citation-index-lookup.not-in-index.nl.md`](examples/citation-index-lookup.not-in-index.nl.md) | Met, on the fixtures, and live on rankbyai.live on 12 December 2026 (dakdekker in Utrecht gave the same table; glazenwasser gave “not in the index”) |
| `buyer-questions` gives the questions in the words of the trade and in the words of the problem, apart | `tests/index.test.mjs`, [`examples/buyer-questions.nl.md`](examples/buyer-questions.nl.md) | Met |
| `local-business-page` writes drafts, makes a branch after a yes, and a test shows nothing is published | `tests/page.test.mjs` runs it in a git repository with a remote: branch, commits, remote and site files are the same afterwards, the drafts are the new files, a dry run writes nothing. The script holds no git or child process (`tests/network.test.mjs`). The branch after a yes is a step in the `SKILL.md`, done by the agent | Met for the script; the agent’s branch step is an instruction, not a test |
| A test counts the network calls of each skill and finds the public Rank By AI pages and the user’s site, nothing else; no paid call | `tests/network.test.mjs`: exact URLs and counts per example, every call a GET, other addresses refused before sending, no cross-site redirect followed | Met |
| A search of the repo for key shapes, phone numbers and lead files gives 0 | `tests/rules.test.mjs`, with a positive control for each pattern | Met |
| Each report ends with one labelled note from Rank By AI with a `?ref=skill` link; mentions of Rank By AI outside the note and the source lines: 0 | `tests/rules.test.mjs`, over every skill, both languages, the three audiences and the edge states | Met |
| A text check on the READMEs, the skills and the sample output fails on the banned words, a percentage as a headline and urgency | `tests/rules.test.mjs` (word list in `tests/textrules.mjs`, with a positive control); the generator’s own quoted questions are exempt | Met |
| Output and README in Dutch and English; the Dutch text for owners has no jargon | `README.nl.md`, the `.nl.md` examples, `tests/rules.test.mjs` | Met |
| The repo has an MIT `LICENSE` | [`LICENSE`](LICENSE), `tests/manifests.test.mjs` | Met |
| If `skill` has to become a `ref` value in the main app: a test there keeps `?ref=skill` and its tests pass | The links carry `?ref=skill`; the main app keeps it with a free check, a sign-up and a payment, and counts it per channel | Met: the main app keeps `?ref=skill` since 13 December 2026, with a test for it |

### What needs the owner

- One try in Codex and one in Cursor, each with a session that runs a skill. Neither was run with a model here, and Cursor was not available on this machine.
- A run on Node 18. The tests ran on Node 22.

## License

MIT. See [LICENSE](LICENSE).
