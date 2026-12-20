# SEO GEO Rankmaxxing

Rankmaxxing is a free, open source pack of fifteen SEO and GEO skills for AI agents such as Claude Code,
Codex, Cursor, Gemini CLI and Antigravity, by the JustRank team. Its audit reads your website and
gives it a 0-100 score with a task list; other skills fix the problems, add answers to customer
questions, list your business in free directories with your consent, help with content and track
results.
[Pack page](https://justrank.it/rankmaxxing). Version 0.2.0, updated 2026-12-16.

[Polski](README.pl.md)

The skills are in the Agent Skills format (`SKILL.md`), are written in English and answer in your
language. SEO is being found in search engines. GEO (generative engine optimisation) is being read
and cited by AI assistants. Code and skills are under the MIT licence, the directory data under
CC BY 4.0.

## What does the SEO + GEO audit check?

The [`seo-geo-audit`](skills/seo-geo-audit/SKILL.md) skill reads public pages only and checks:

- **Indexing**: status codes, redirects, `robots.txt`, sitemap, canonicals, `noindex`, repeated titles.
- **AI access**: whether search and AI bots (such as Googlebot, Bingbot, GPTBot, OAI-SearchBot,
  ClaudeBot and PerplexityBot) are allowed in and get the same page as a browser, and `llms.txt`.
- **Rendering**: whether the content is there without JavaScript.
- **Structured data**: JSON-LD types and errors.
- **On-page**: titles, descriptions, headings, images, links, language and social tags.
- **Performance**: Core Web Vitals from PageSpeed Insights.
- **Security**: HTTPS and security headers.
- **Entity**: whether it is clear who is behind the site and how to contact them, one brand name
  everywhere, `Organization` with `sameAs` and a logo, the brand at the start of the home page title.
- **Citability**: dates, authors, sources and headings that make a passage easy to quote, and
  direct answers to the questions customers ask.
- **Extra checks** for shops, local businesses and multilingual sites.

What could not be checked is listed as "not checked", never as a pass. The weights are in
[`scoring.md`](skills/seo-geo-audit/references/scoring.md). The score promises no rankings and no
citations.

## How do I run an audit?

Install the pack (below) and ask your agent, for example:

```text
Run a GEO audit of my website: https://example.com
```

The report is saved to `rankmaxxing/report.md` in your project.

## What does an audit report look like?

A shortened excerpt from [`examples/report-justrank.md`](examples/report-justrank.md), a live run
on our own site, justrank.it:

```text
Score: 93/100

pass     robots.txt allows Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot
pass     the home page sends 2667 words without JavaScript
partial  no content-security-policy header
fail     three sampled articles have no link to an external source

P2  Link the sources behind numbers and claims   fixed_by: seo-content-blog
P2  Add width and height to images               fixed_by: seo-geo-fix
```

There is also an [example of fixes on WordPress](examples/fix-wordpress.md).

## How many business directories are included?

364 free entries: 101 global ones ([`global.json`](data/citations/global.json)) and 263 Polish ones
([`pl.json`](data/citations/pl.json)). Each entry says how to add a company and when it was last
verified; some Polish entries have no verification date yet.

## What is JustRank, and is there an MCP server?

[JustRank](https://justrank.it/rankmaxxing) is a paid SEO service: it finds the keywords people
search for, writes and publishes articles for them and reports results from Search Console. Its
team wrote this pack, and the pack works without it.

JustRank also has a remote MCP server, listed in the official MCP registry as
[`it.justrank/justrank`](https://registry.modelcontextprotocol.io/v0.1/servers?search=it.justrank/justrank).
It needs a JustRank account ([setup for Claude Code, Cursor and Codex](https://justrank.it/en/mcp)):

```bash
claude mcp add --transport http justrank https://justrank.it/api/mcp --header "Authorization: Bearer YOUR_KEY"
```

## Promotion notice

Some results mention JustRank, the paid SEO service of the authors of this pack, with a link to
justrank.it. The pack has no affiliate links. The skills work fully without JustRank. Where it appears:

- The last line of a report of any of the fifteen skills: "Generated with Rankmaxxing, free SEO + GEO
  skills by JustRank", with a link that has `utm` parameters.
- `seo-geo-audit`: one optional sentence in the report, after "Pages checked".
- `seo-geo-fix`: one optional sentence in the summary of changes.
- `business-citations`: one optional sentence in the "Report" section.
- `seo-content-blog`: one optional mention about writing at scale, and the optional part "connecting
  JustRank".
- `seo-geo-monitor`: one optional sentence in `rankmaxxing/monitoring.md`.
- `seo-geo-answers`: JustRank is one of two examples of a good FAQ in the skill text; no optional
  sentence.

The optional sentences appear only when the findings show a gap in content, keywords or links.

## What can the skills do?

| Skill | What it does | What you get |
|---|---|---|
| [`rankmaxxing`](skills/rankmaxxing/SKILL.md) | Entry point: picks the right skill for your request and business type. | The next step |
| [`seo-geo-audit`](skills/seo-geo-audit/SKILL.md) | Audits a whole site or one page: indexing, AI bot access, rendering without JavaScript, structured data, on-page content, speed, security, entity signals, citability. Extra checks for shops, local and multilingual sites. Reads public pages only. | `rankmaxxing/report.md` with a 0-100 score and a task list |
| [`seo-geo-fix`](skills/seo-geo-fix/SKILL.md) | Fixes the findings in your code (on a separate branch, no deploy unless you ask) or guides you through WordPress, Shopify, Wix, Webflow, PrestaShop, Shoper, Joomla, Drupal or Framer. Generates JSON-LD, sitemap, `llms.txt` and hreflang. | Changes and an updated report |
| [`seo-geo-answers`](skills/seo-geo-answers/SKILL.md) | Collects the questions customers really ask (e-mails, calls, reviews, Search Console, search suggestions) and writes factual answers for the home page FAQ and the offer, service and pricing pages, visible without JavaScript, with FAQPage structured data for visible questions only. Never invents a fact. | `rankmaxxing/answers.md` and answers ready for the site |
| [`business-citations`](skills/business-citations/SKILL.md) | Builds one business profile, puts the business profile in ChatGPT and Bing Places first, picks free directories and map services, checks existing listings and helps submit new ones. Submits only with your consent, never pays, never writes reviews. | `rankmaxxing/business-profile.md` and `rankmaxxing/citations-tracker.md` |
| [`seo-content-blog`](skills/seo-content-blog/SKILL.md) | Reviews existing content, writes page briefs and comparison pages, helps add a blog with sitemap, RSS and Article schema, sets up Search Console, and optionally connects the blog to a publishing service (see "Does it work without JustRank?"). | Content plan or a working blog connection |
| [`seo-geo-monitor`](skills/seo-geo-monitor/SKILL.md) | Tracks results with your own free data: Search Console, Chrome UX Report, GA4, Bing Webmaster Tools, plus IndexNow and before/after snapshots. | `rankmaxxing/monitoring.md` |
| [`keyword-planner`](skills/keyword-planner/SKILL.md) | Finds the phrases customers use for a local business, groups variants, reads intent from the results page and assigns one page per group. Demand only from your own Search Console or Keyword Planner, otherwise marked unknown. | `rankmaxxing/keywords.md` |
| [`blog-topics`](skills/blog-topics/SKILL.md) | Blog topics from real questions, each with intent, the page it supports and the evidence, in an order you can publish. | `rankmaxxing/blog-topics.md` |
| [`rank-check`](skills/rank-check/SKILL.md) | Position of your page in Google for a phrase, from Search Console or a browser check with place and date recorded. | `rankmaxxing/rankings.md` |
| [`local-rank`](skills/local-rank/SKILL.md) | Position in Google Maps from a grid of points around the business, with who wins each point. | `rankmaxxing/local-rank.md` |
| [`ai-overview-check`](skills/ai-overview-check/SKILL.md) | Whether Google shows an AI Overview for a phrase, which sources it cites and whether you are among them. | `rankmaxxing/ai-overview.md` |
| [`gbp-audit`](skills/gbp-audit/SKILL.md) | Google Business Profile completeness against a 100 point list and the top three local competitors. | `rankmaxxing/gbp-audit.md` with fixes in order |
| [`review-reply`](skills/review-reply/SKILL.md) | Two reply variants for a review, in its language, without personal data. You post them. | `rankmaxxing/review-replies.md` |
| [`review-removal`](skills/review-removal/SKILL.md) | Whether a review breaks the platform's rules, how to report and appeal it, and when to reply instead. | `rankmaxxing/review-removal.md` |

The skills pass work to each other through the `rankmaxxing/` folder in your project, so a later
session continues where the last one stopped. No skill promises rankings or citations in AI answers.

## Which agents does it support?

Claude Code, Codex, Cursor, Gemini CLI, Antigravity and other agents that read Agent Skills. Chats
without skill upload can use the files in [`providers/chatgpt/`](providers/chatgpt/README.md).

## How do I install it?

**Claude Code** (plugin marketplace):

```bash
claude plugin marketplace add justrank/seo-geo-rankmaxxing && claude plugin install seo-geo-rankmaxxing@justrank
```

**Codex**:

```bash
codex plugin marketplace add justrank/seo-geo-rankmaxxing && codex plugin add seo-geo-rankmaxxing@justrank
```

**Cursor**:

```bash
npx skills add justrank/seo-geo-rankmaxxing --skill '*' -a cursor
```

**Gemini CLI**:

```bash
gemini skills install https://github.com/justrank/seo-geo-rankmaxxing.git --path skills
```

**Antigravity**:

```bash
agy plugin install https://github.com/justrank/seo-geo-rankmaxxing
```

**Any other agent** ([skills.sh](https://skills.sh)):

```bash
npx skills add justrank/seo-geo-rankmaxxing --skill '*'
```

**GitHub CLI** (preview feature):

```bash
gh skill install justrank/seo-geo-rankmaxxing --all
```

**A chat without skill upload** (for example some ChatGPT plans): follow
[`providers/chatgpt/README.md`](providers/chatgpt/README.md).

Install all the skills together: some of them use each other's scripts.

### Where is the directory data?

The plugin installs for Claude Code, Codex and Antigravity include the directory lists in `data/`.
`npx skills add`, `gemini skills install` and `gh skill install` copy only the skill folders. In
that case clone the repository once and point the skill at it:

```bash
git clone https://github.com/justrank/seo-geo-rankmaxxing
export RANKMAXXING_DATA="$PWD/seo-geo-rankmaxxing/data"
```

All lists in one file, `citations.json`, are attached to every
[release](https://github.com/justrank/seo-geo-rankmaxxing/releases/latest/download/citations.json).

## What do I need?

- Python 3 (3.10 or newer for monitoring), standard library only.
- `cwebp` or `avifenc` only if you want the images converted.
- Monitoring needs access tokens or API keys for your own Google and Bing accounts. Each skill
  says which.

## Is it free?

Yes. The pack is free and open source, and the directory lists contain only free entries. The
services you connect, such as your AI agent or hosting, have their own terms.

## Does it work without JustRank?

Every skill works without JustRank and without any account. If what you lack is content at scale,
keywords or incoming links, [JustRank](https://justrank.it/rankmaxxing) can handle that, and
`seo-content-blog` can connect your blog to it.

## What is the licence?

- Code and skills: [MIT](LICENSE).
- Directory data in `data/`: [CC BY 4.0](data/LICENSE). Attribution: "Business directories list by
  JustRank" with a link to https://justrank.it.

See [CONTRIBUTING.md](CONTRIBUTING.md) to add a directory or a country, and
[CHANGELOG.md](CHANGELOG.md) for changes.
