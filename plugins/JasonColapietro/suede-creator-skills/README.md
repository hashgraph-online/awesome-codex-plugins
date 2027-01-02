<a href="https://skills.suedeai.ai/skills/">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/readme/hero-mobile.svg">
    <img src="docs/assets/readme/hero.svg" alt="Suede Skills Catalog. Find your next skill. Choose your pack. Browse six specialties in the searchable catalog." width="100%">
  </picture>
</a>

**[Search the catalog](https://skills.suedeai.ai/skills/#catalog)** · **[Browse by pack](#browse-by-pack)** · **[Browse skill source](#the-skills)** · **[Install all 92 skills](#install-all-92-skills)**

Suede publishes open-source skills for Claude Code, Codex, and other agents. Search by task, inspect a skill’s instructions on GitHub, or install a focused pack.

## Install all 92 skills

One line gets you the whole pack. Paste the one for your agent into a terminal, then restart the agent.

**Claude Code**

```bash
claude plugin marketplace add JasonColapietro/suede-creator-skills && claude plugin install suede-skills@suede
```

**Codex**

```bash
codex plugin marketplace add JasonColapietro/suede-creator-skills --ref main && codex plugin add suede-skills@suede-codex
```

**Cursor, Copilot, Windsurf and other agents** (installs into the folder you run it from)

```bash
npx skills add JasonColapietro/suede-creator-skills --all
```

Already installed? Run `claude plugin marketplace update suede && claude plugin update suede-skills@suede` to pick up the newest skills. More routes, smaller packs and Python are under [Install in 30 seconds](#install-in-30-seconds).

## New: The Open Web Foundation

**Vibe code anything. Ship it properly.** [The Open Web Foundation](skills/open-web-foundation) scans your site for the foundations AI builders skip, from indexing and structured data to security headers and tests. Your coding agent then repairs the gaps in the framework you already use and scores the site before and after. The demo site goes from 28 to 100 on the 15 checks measured in both runs.

```bash
npx skills add JasonColapietro/suede-creator-skills --skill open-web-foundation
```

[Read the skill](skills/open-web-foundation/SKILL.md) · [See every check](skills/open-web-foundation/references/checks.md) · [Browse framework recipes](skills/open-web-foundation/references/recipes)

## Browse by pack

| Pack | Use it to | Skills |
| --- | --- | ---: |
| [**Open GEO**](packs/open-geo/README.md#install) | Audit technical SEO, check which sources AI answers cite, and plan what to improve. | 22 |
| [**REA**](packs/rea/README.md#install) | Trace how a product grew with Reverse Engineer Anyone, or trace an iOS or Android feature to shipped code with App REA. | 2 |

To support either pack, use the **Star** button on this repository. [![GitHub stars](https://img.shields.io/github/stars/JasonColapietro/suede-creator-skills?style=social)](https://github.com/JasonColapietro/suede-creator-skills)

## The skills

Every skill is a folder with a readable `SKILL.md`. Each name below links to that folder, and the [skill catalog](https://skills.suedeai.ai/skills/) has install commands for each skill. You can also just describe the job: the pack routes it to the right specialist.

<!-- skills:start -->

[Ship](#spec-ship) · [Craft](#spec-craft) · [Get found](#spec-found) · [Demand channels](#spec-demand) · [Revenue & retention](#spec-revenue) · [Strategy & rights](#spec-position)

<a name="spec-ship"></a>

### Ship · 15

*Get the change built, reviewed, and merged.*

| Skill | What it does for you | Try asking |
|---|---|---|
| [`suede-graph-flo-xr`](skills/suede-graph-flo-xr) | Make competing fixes fight it out, build only the winner, and see the tests that proved it. | “Pressure-test two fixes for duplicate bookings” |
| [`suede-ops-architecture`](skills/suede-ops-architecture) | Settle what gets automated and who owns each step before anyone builds the system. | “turn this ops assessment into a plan” |
| [`suede-ops-assessment`](skills/suede-ops-assessment) | See where your team loses hours, and what those hours cost, before you automate anything. | “where is our team losing time” |
| [`suede-pack-ship`](skills/suede-pack-ship) | Ship a Suede skill with updated docs, a verified directory listing and a preview of the live theme. | “ship a Suede skill” |
| [`suede-ship-copy`](skills/suede-ship-copy) | Run your most important page past research agents, a fact check, and a tough editor. | “research and draft this launch page” |
| [`suede-upskill`](skills/suede-upskill) | Find the corrections you keep making and choose a test, hook or skill to prevent them. | “find recurring agent rework” |
| [`suede-workflow-skills`](skills/suede-workflow-skills) | Not sure which skill you need? Describe the job and this one picks for you. | “which Suede skill should I use?” |
| [`suede-ai-eval`](skills/suede-ai-eval) | Write the tests that tell you when your AI feature gets an answer wrong. | “write evals for this AI feature” |
| [`suede-ci-gate`](skills/suede-ci-gate) | Stop broken code from merging, and unstick the checks that hang on pending. | “fix a required check stuck pending” |
| [`suede-code`](skills/suede-code) | Get a pull request reviewed and graded A to F, with the file and line behind each finding. | “review this PR” |
| [`suede-parity-contract`](skills/suede-parity-contract) | Keep one rule identical on your site, app, and docs, with a test that fails when they drift. | “these app and web thresholds disagree” |
| [`suede-v2-simplifier`](skills/suede-v2-simplifier) | Cut duplicate code, then run the same cases on old and new to see what's worth keeping. | “simplify this code without breaking behavior” |
| [`android-app-factory`](skills/android-app-factory) | Take an Android app from an idea to a signed build and a Google Play listing. | “build an Android app” |
| [`suede-app-rea`](skills/suede-app-rea) | Open an Android or iPhone app file and trace a feature to the code that runs it. | “Which Android split implements this screen?” |
| [`suede-play-release`](skills/suede-play-release) | Promote your tested Android build on Google Play, then confirm which version is live. | “promote this Android build” |

<a name="spec-craft"></a>

### Craft · 17

*Make the thing look and read like someone built it on purpose.*

| Skill | What it does for you | Try asking |
|---|---|---|
| [`suede-animation-tools`](skills/suede-animation-tools) | Animate your interface with the lightest tool that works, often plain CSS alone. | “which animation library should I use” |
| [`suede-component-lab`](skills/suede-component-lab) | See a component loading, empty, broken, and disabled before your users do. | “stress test this component” |
| [`suede-copy`](skills/suede-copy) | Write a page that sells, with three headlines to choose from and a score out of 70. | “rewrite this landing page” |
| [`suede-design`](skills/suede-design) | Have a screen reviewed or rebuilt in your own colors and type, on desktop and phone. | “review this UI diff” |
| [`suede-design-guides`](skills/suede-design-guides) | Fix a cramped layout with the actual spacing rules from Apple, Google, IBM, or Microsoft. | “which design guide should this follow” |
| [`suede-deslop`](skills/suede-deslop) | Take the AI sound out of your writing and keep your voice and facts intact. | “deslop this draft” |
| [`suede-interface-explain`](skills/suede-interface-explain) | Point at an effect on a website and learn how it was built, layer by layer. | “explain this interface” |
| [`suede-storytelling`](skills/suede-storytelling) | Turn true facts into a story people finish, and mark every fact that is still missing. | “tell the story of how we started” |
| [`suede-unslop-ui`](skills/suede-unslop-ui) | Clean up an AI-made screen or cluttered dashboard, and keep every filter, figure and feature. | “unslop this UI” |
| [`suede-ad-creative`](skills/suede-ad-creative) | Fill your ad account with fresh headlines that already fit each platform's limits. | “write Google ad variants” |
| [`suede-camera-tricks`](skills/suede-camera-tricks) | Make an AI shot look filmed by setting distance, height, lens, layers and movement first. | “make this AI shot look filmed” |
| [`suede-clip-to-guide`](skills/suede-clip-to-guide) | Pull the strongest moment from a video and use it to send people to your full guide. | “turn this clip into a guide funnel” |
| [`suede-image`](skills/suede-image) | Make share images and banners at the right size for the place they'll run. | “create an Open Graph image” |
| [`suede-media-transcript`](skills/suede-media-transcript) | Turn a recording into a timed transcript and captions you can publish. | “Transcribe this webinar and send me VTT” |
| [`suede-release-to-marketing`](skills/suede-release-to-marketing) | Announce what went live this week, and only that, written up for each channel. | “What actually shipped this week?” |
| [`suede-ugc`](skills/suede-ugc) | Turn a topic into tall guide pages for your feed, in your colors, one idea to a page. | “a guide in the Suede UGC style” |
| [`suede-video`](skills/suede-video) | Go from a rough idea to a script and storyboard for your next marketing video. | “turn this demo into a short video” |

<a name="spec-found"></a>

### Get found · 28

*Be discoverable by search, by AI answers, and by an audience.*

| Skill | What it does for you | Try asking |
|---|---|---|
| [`open-web-foundation`](skills/open-web-foundation) | Fix what AI site builders skip, and see your site's score before and after. | “harden this vibe-coded site” |
| [`suede-ai-seo`](skills/suede-ai-seo) | Give ChatGPT and Perplexity a reason to cite your pages, then measure how often they do. | “improve our AI citations” |
| [`suede-aso`](skills/suede-aso) | Write the title, keywords, and screenshots that help people find your app in the store. | “improve our App Store listing” |
| [`suede-directory-submissions`](skills/suede-directory-submissions) | Choose the directories worth your time and track which of your links go live. | “plan our directory submissions” |
| [`suede-domain-migration`](skills/suede-domain-migration) | Move to a new domain with your old URLs mapped and a way back if something breaks. | “move this site without breaking search” |
| [`suede-internal-linking`](skills/suede-internal-linking) | Track down pages nothing links to and connect them to the ones that sell. | “find our orphan pages” |
| [`suede-organic-gap-research`](skills/suede-organic-gap-research) | Spot the searches and links your competitors win and you don't. | “find competitor keyword or backlink gaps” |
| [`suede-patient-reviews`](skills/suede-patient-reviews) | Learn what patients complain about, then draft a page on each worry for a clinician to approve. | “mine patient reviews” |
| [`suede-programmatic-seo`](skills/suede-programmatic-seo) | Build location and comparison pages at scale, each with something worth reading. | “build location pages at scale” |
| [`suede-rea-healthcare`](skills/suede-rea-healthcare) | Take apart a health brand's article library and leave with a search plan of your own. | “how does this health brand rank” |
| [`suede-rea-practice`](skills/suede-rea-practice) | Compare how local clinics get found and booked, and see where your site falls behind. | “how do local practices get patients” |
| [`suede-search-titles`](skills/suede-search-titles) | Rewrite the page titles searchers skip, using your own Search Console data. | “rewrite these SEO titles” |
| [`suede-seo-audit`](skills/suede-seo-audit) | Audit your site for search and get a letter grade in each area, with exact fixes. | “audit this site for SEO” |
| [`suede-seo-proof-kb`](skills/suede-seo-proof-kb) | Keep the source behind every claim on your site, and know which pages to fix when one changes. | “prove the claims on this page” |
| [`suede-seo-sprint`](skills/suede-seo-sprint) | Spend one month on one page that matters, and measure what changed. | “run an SEO sprint on this page” |
| [`suede-serp-research`](skills/suede-serp-research) | Learn whether two keywords need one page or two by comparing real search results. | “cluster keywords by live SERP overlap” |
| [`suede-visibility-grader`](skills/suede-visibility-grader) | Grade a page A to F before you promote it, with up to five fixes in order of impact. | “grade this page before promotion” |
| [`suede-co-marketing`](skills/suede-co-marketing) | Team up with a brand that reaches your buyers, on a campaign that pays off for both. | “find co-marketing partners” |
| [`suede-community-marketing`](skills/suede-community-marketing) | Launch a community knowing who joins first and why they'll come back. | “plan our community launch” |
| [`suede-content-factory`](skills/suede-content-factory) | Keep short videos coming, from ideas that already worked to a board of what waits on you. | “set up a content factory for us” |
| [`suede-content-strategy`](skills/suede-content-strategy) | Decide what to publish next, and which old posts to refresh or drop. | “plan our content strategy” |
| [`suede-link-outreach`](skills/suede-link-outreach) | Pick the pages that should link to your guide and write each editor a personal note. | “Which resource pages should link to our guide?” |
| [`suede-newsroom`](skills/suede-newsroom) | Run each idea through six editorial roles, so your AI content stops repeating itself. | “build an AI content team” |
| [`suede-public-relations`](skills/suede-public-relations) | Pitch the right journalist an angle they can use, with a press kit behind it. | “draft a journalist pitch” |
| [`suede-reddit-serp`](skills/suede-reddit-serp) | Read the Reddit threads your buyers land on, and know when to stay out of them. | “Can we contribute to threads buyers actually read?” |
| [`suede-social`](skills/suede-social) | Learn what worked in your last 30 posts, then plan the next month around it. | “audit our Instagram growth” |
| [`suede-syndication`](skills/suede-syndication) | Adapt one report or launch for several publications, with the rights and links sorted out. | “Adapt our benchmark for three publications” |
| [`suede-viral-formats`](skills/suede-viral-formats) | Pick a post format from the reason people would share it, then build the text and the picture. | “what format should this post be” |

<a name="spec-demand"></a>

### Demand channels · 9

*Reach people who have not heard of you yet.*

| Skill | What it does for you | Try asking |
|---|---|---|
| [`suede-ads`](skills/suede-ads) | Know where to spend on ads, and when to cut a campaign or scale it. | “audit our paid campaigns” |
| [`suede-cold-email`](skills/suede-cold-email) | Send cold emails under 75 words that give a stranger a real reason to reply. | “write a cold email” |
| [`suede-influencer-outreach`](skills/suede-influencer-outreach) | Pitch a creator with one specific message that says what you'll pay. | “pitch this creator” |
| [`suede-prospecting`](skills/suede-prospecting) | Build a scored list of people to sell to, with a dated source for every name. | “find our first design partners” |
| [`suede-emails`](skills/suede-emails) | Write the welcome, follow-up, and win-back emails that send themselves. | “build a welcome email sequence” |
| [`suede-sms`](skills/suede-sms) | Text customers who said yes, with the wording, timing, and opt-outs worked out. | “draft our SMS welcome flow” |
| [`suede-free-tools`](skills/suede-free-tools) | Pick a free calculator or grader worth building, one that leads to your paid product. | “scope a free calculator” |
| [`suede-lead-magnets`](skills/suede-lead-magnets) | Offer a free download your best buyers want, and plan what happens after they get it. | “design a lead magnet” |
| [`suede-referrals`](skills/suede-referrals) | Reward customers for bringing in customers, with payouts you can afford and fraud checks. | “design our referral program” |

<a name="spec-revenue"></a>

### Revenue & retention · 10

*Convert the attention, then keep what it earned.*

| Skill | What it does for you | Try asking |
|---|---|---|
| [`suede-offers`](skills/suede-offers) | Rebuild your offer so the scope, proof, and guarantee answer the buyer's doubts. | “improve this service offer” |
| [`suede-onboarding`](skills/suede-onboarding) | Get new users to their first win sooner by cutting the steps that lose them. | “users sign up but never activate” |
| [`suede-paywalls`](skills/suede-paywalls) | Ask for the upgrade right after people see the value, with the screen copy written. | “improve this upgrade prompt” |
| [`suede-pricing`](skills/suede-pricing) | Set prices and tiers around what buyers value and what each customer costs you. | “restructure our pricing tiers” |
| [`suede-site-alchemy`](skills/suede-site-alchemy) | Work out why visitors leave without signing up, then fix the page. | “fix this page that gets no signups” |
| [`suede-ab-testing`](skills/suede-ab-testing) | Know how long to run a test, and what counts as a win, before you start it. | “design an A/B test” |
| [`suede-analytics`](skills/suede-analytics) | Repair broken tracking in Google Analytics and confirm every event arrives. | “fix our analytics events” |
| [`suede-attribution`](skills/suede-attribution) | Figure out which marketing brought in the money when your dashboards disagree. | “explain why dashboards disagree” |
| [`suede-revops`](skills/suede-revops) | Get every lead to the right rep on time, with clear rules for scoring and handoff. | “fix our lead routing” |
| [`suede-sales-enablement`](skills/suede-sales-enablement) | Hand your reps the battle cards, demo scripts, and objection answers they keep asking for. | “build a competitive battle card” |

<a name="spec-position"></a>

### Strategy & rights · 13

*Know the market you are in and own what you make.*

| Skill | What it does for you | Try asking |
|---|---|---|
| [`suede-competitor-profiling`](skills/suede-competitor-profiling) | Keep a sourced file on what each rival charges, ships, and gets praised for. | “research these competitors” |
| [`suede-competitors`](skills/suede-competitors) | Write a fair comparison page that helps buyers choose you and switch. | “write a comparison page” |
| [`suede-customer-research`](skills/suede-customer-research) | Turn interviews, tickets, and reviews into customer quotes you can trace and use. | “synthesize these interviews” |
| [`suede-gtm-roadmap`](skills/suede-gtm-roadmap) | Decide which marketing channel to add next, and what has to work before you add another. | “which channel should we add next” |
| [`suede-marketing-council`](skills/suede-marketing-council) | Put one hard marketing call to a panel of simulated advisors and hear where they split. | “pressure-test this channel bet” |
| [`suede-marketing-loops`](skills/suede-marketing-loops) | Hand a weekly marketing chore to an agent, with rules for when to act and when to stop. | “create a weekly ranking watch” |
| [`suede-marketing-plan`](skills/suede-marketing-plan) | Plan your next 90 days of marketing around the budget and people you have. | “what should we try next” |
| [`suede-product-marketing`](skills/suede-product-marketing) | Write down who you sell to and why they buy, so every other marketing skill starts there. | “create our product marketing context” |
| [`suede-reverse-engineer-anyone`](skills/suede-reverse-engineer-anyone) | Trace how a company or creator grew, move by move, and choose which moves to copy. | “how did X grow” |
| [`suede-campaign-in-a-box`](skills/suede-campaign-in-a-box) | Roll out a song, show, or catalog from first tease to follow-up, with the posts drafted. | “plan a release campaign” |
| [`suede-release-linter`](skills/suede-release-linter) | Catch missing files, bad artwork, and split gaps before you send a release out. | “check this release folder” |
| [`suede-rights-passport`](skills/suede-rights-passport) | Gather who owns what on a track, from splits to samples, in one package you can hand over. | “prepare a rights handoff” |
| [`suede-sync-packaging`](skills/suede-sync-packaging) | Get a song ready to pitch for film, TV, and games, with open clearances listed up front. | “make a sync one-sheet” |

<!-- skills:end -->

## Install in 30 seconds

**Claude Code** — add the marketplace, install the pack:

```text
/plugin marketplace add JasonColapietro/suede-creator-skills
/plugin install suede-skills@suede
```

`suede-skills` installs every skill. Want less? Three focused subsets: `/plugin install suede-marketing@suede` (62 marketing and growth skills), `/plugin install suede-agent-workflows@suede` (Suede Thought Graph shipping, orchestration, workflows, evals), and `/plugin install suede-code@suede` (review, grade, ship-gate).

**Codex** — add the Codex-native marketplace, install the complete plugin:

```bash
codex plugin marketplace add JasonColapietro/suede-creator-skills --ref main
codex plugin add suede-skills@suede-codex
```

The Codex plugin loads every skill and registers 1 read-only MCP server with 12 tools. Restart Codex after installing or updating.

**Hermes Agent** ([Nous Research](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)) — this repo is a skills tap. Subscribe to browse and search the whole pack, or install one skill without subscribing:

```bash
hermes skills tap add JasonColapietro/suede-creator-skills
hermes skills search seo
hermes skills install JasonColapietro/suede-creator-skills/skills/suede-seo-audit
```

Hermes installs the whole skill folder — `references/`, `agents/`, `evals/` — into `~/.hermes/skills/`, security-scans it first, and shows it as `/suede-seo-audit` in chat. It carries the skills only: the MCP discovery server and the bundled Suede Thought Graph workflow are Claude Code and Codex surfaces.

**Any agent** (Cursor, Copilot, Windsurf, Claude Code, Codex) via the [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add JasonColapietro/suede-creator-skills --all
```

Drop `--all` to choose skills from a list.

**Python ([PyPI](https://pypi.org/project/suede-creator-skills/)):** install the package, then load the pack into your agent. `--target codex` installs into Codex, and existing folders are kept unless you pass `--force`:

```bash
pipx install suede-creator-skills && suede-skills install
```

**Prefer a clone?** `install.sh` copies every skill into `~/.claude/skills/` and prints the installed count:

```bash
git clone https://github.com/JasonColapietro/suede-creator-skills.git && bash suede-creator-skills/install.sh
```

You can also copy individual skill folders into `.claude/skills/` (project) or
`~/.claude/skills/` (user). One exception: the hardened `suede-graph-flo-xr` JavaScript
workflow also requires the skill's bundled `agents/suede-graph-flo-xr-*.md` profiles in
`~/.claude/agents` and macOS `sandbox-exec`. The `suede-skills` and
`suede-agent-workflows` Claude plugins, plus `install.sh`, install those profiles;
a skill-folder-only or generic skills-CLI install does
not. Codex can use the skill's orchestration contract, but does not execute this
Claude Workflow runner. The caller passes the namespace explicitly on every
launch: `suede-skills` for the full plugin, `suede-agent-workflows` for the
focused plugin, and the empty string for clone or manual user-agent installs.

<details>
<summary><b>More install routes</b> (single-skill Codex installer, project-level copy, MCP)</summary>

<br>

**Codex — install one skill from GitHub:**

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo JasonColapietro/suede-creator-skills \
  --path skills/suede-workflow-skills
```

Swap `skills/<skill>` for any skill folder, or pass extra `skills/<name>` paths to install several at once. Restart Codex after installing.

**Claude Code — project-level copy of a single skill:**

```bash
git clone https://github.com/JasonColapietro/suede-creator-skills.git /tmp/suede-creator-skills
mkdir -p .claude/skills
cp -R /tmp/suede-creator-skills/skills/suede-workflow-skills .claude/skills/
```

For a user-level install, copy into `~/.claude/skills/` instead. Claude.ai and organization-managed Claude Skills may use upload or admin-managed flows instead of filesystem copy.

**MCP — dependency-free stdio server:**

```bash
node mcp/suede-skills-mcp.mjs --profile all
```

Exposes 12 tools (`list_suede_skills`, `list_suede_specialties`, `search_suede_skills`, `get_suede_skill`, `plan_suede_workflow`, `suede_live_page_audit`, `suede_copy_check`, `suede_install_options`, `suede_copy_seo_audit`, `suede_visibility_grade`, `suede_code_grade`, `suede_qa_checklist`), 7 resources, a `suede://skill/{name}` template, and 5 prompts over JSON-RPC. `suede_live_page_audit` grades any public URL A-F for Google and AI search from the HTML it serves. Run it in Docker with `docker build -t suede-skills-mcp . && docker run -i --rm suede-skills-mcp`.

</details>

## Find it on skills marketplaces and MCP registries

<!-- listings:start -->
Listed on [skills.sh](https://www.skills.sh/jasoncolapietro/suede-creator-skills) · [SkillsMP](https://skillsmp.com/creators/jasoncolapietro/suede-creator-skills) · [SkillsLLM](https://skillsllm.com/skill/suede-creator-skills) · [Skills Directory](https://www.skillsdirectory.com/authors/jasoncolapietro) · [ClaudSkills](https://claudskills.com/author/jasoncolapietro/) · [Awesome Claude Plugins](https://awesomeclaudeplugins.com/JasonColapietro/suede-creator-skills) · [PyPI](https://pypi.org/project/suede-creator-skills/) · [Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.JasonColapietro%2Fsuede-skills-mcp/versions/latest) · [npm](https://www.npmjs.com/package/suede-skills-mcp) · [Glama](https://glama.ai/mcp/servers/JasonColapietro/suede-creator-skills) · [MCP Market](https://mcpmarket.com/server/suede-creator-skills) · [Ext Ops Panel](https://extops.dev/plugins/mcp/io.github.JasonColapietro/suede-skills-mcp) · [Awesome Claude Skills (awesomeclaude.ai)](https://awesomeclaude.ai/awesome-claude-skills) · [VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills) · [Trendshift](https://trendshift.io/repositories/82031).

All 36 directories, registries and curated lists: [skills.suedeai.ai/listings.html](https://skills.suedeai.ai/listings.html)
<!-- listings:end -->

## Try a skill in Claude Code or Codex right now

<img src="docs/assets/readme/how-it-works.svg" alt="How a request runs: you describe the job in plain words, each skill's NOT FOR clause routes it to exactly one specialist, that skill loads its references on demand, and it returns evidence such as A to F lanes and exact fixes." width="100%">

Install the pack, then give your agent a page to audit:

```text
Use suede-seo-audit to audit this page for search visibility and return prioritized findings with exact copy fixes: [your page URL]
```

For a nontrivial multi-file change, run the ship DAG:

```text
Use suede-graph-flo-xr on /absolute/path/to/my-app to stop duplicate bookings without changing the API contract. Budget: light. Compare a UI fix, an API fix, and a combined fix. Build only the winner and show what proved the fix.
```

If the pack saves you an hour, [star the repo](https://github.com/JasonColapietro/suede-creator-skills) — stars are how other builders find it.

## Claude Code subagent orchestration: broad outcomes, adversarial review

Tell your agent "max effort, spare no compute, fix everything" and most of the time you get enthusiasm, not engineering. The orchestration lane turns that intent into structure:

- [`suede-graph-flo-xr`](skills/suede-graph-flo-xr): **Make the plans compete, not the patches.** Challenge competing fixes against the repo, build only the winner in an isolated worktree, and hand back the diff and evidence. Pick **Light** (3 plans, 55 calls max), **Standard** (5, 110), or **Deep** (8, 200). The bundled runner is for Claude Code on macOS.
- [`suede-ship-copy`](skills/suede-ship-copy) is a separate copy-only orchestration DAG for one high-stakes piece of writing: five blind research lenses, a claim audit that closes the set of assertable facts, disjoint section writers, adversarial refutation, a deslop pass, and a publish-readiness gate.

## AI code review with an A–F ship grade

[`suede-code`](skills/suede-code) turns Claude Code or Codex into a code reviewer. It runs a findings pass (TypeScript, React, Next.js, OWASP, and database checklists), then returns a grade card scoring seven lanes: Correctness, Security and permissions, Data and state, Domain truth, UX and release behavior, Tests and verification, and Deploy readiness. The weakest lane caps the grade, and auth and payment surfaces carry grade caps of their own.

<img src="docs/assets/readme/ship-grade.svg" alt="The ship grade: seven graded lanes and one verdict. Instant-F triggers such as a hardcoded secret lock the grade to F with the exact file and line." width="100%">

If it hits an instant-F trigger — a hardcoded secret, a permission check bypassable via a request param — the grade locks to F with the exact file and line, and no other lane can raise it. A polite review tells you what could be better. A grade tells you whether to ship.

## Claude Code skills for SEO, marketing and business growth

**Suede Skills is an open-source pack of agent skills for Claude Code and OpenAI Codex, created by Jason Colapietro and Suede.** Install it as a Claude Code plugin or a Codex plugin and your agent gets inspectable `SKILL.md` workflows for SEO audits, AI search visibility (GEO and AEO), marketing, AI code review, iOS and Android app delivery and creator releases, plus a dependency-free MCP server on npm and a PyPI installer.

**These are the same skills Suede and Jason Colapietro use for 6-figure contracts.**

Suede Skills gives founders, marketers, and small teams reusable workflows for SEO audits, AI search visibility, conversion copy, and business operations. Run them in Claude Code or OpenAI Codex, with instructions you can inspect and adapt to your business.

**Start with the business task:**

- **Search visibility:** audit a page with `suede-seo-audit`, or plan content for AI search with `suede-ai-seo`.
- **Positioning and conversion:** define your audience and offer with `suede-product-marketing`, then write page copy with `suede-copy`.
- **Business operations:** map bottlenecks with `suede-ops-assessment` and define the system with `suede-ops-architecture`.

These are **public, broadly reusable, open-source skill folders**, installable from one path. Every `skills/<name>/SKILL.md` is readable on GitHub. The pack also covers campaign planning, code review, app delivery, and music release prep. Original work is MIT licensed; adapted components keep their upstream licenses, listed in [NOTICE.md](NOTICE.md). No binaries, no telemetry, no accounts.

<img src="docs/assets/readme/pack-map.svg" alt="The pack at a glance: 92 skills in 6 specialties. Ship 15, Craft 17, Get found 28, Demand channels 9, Revenue and retention 10, Strategy and rights 13, each broken into lanes with every skill listed." width="100%">

## Suede Awesome Everything

**AI agent skills, scored 0–99.**

**[Compare skills by their 0–99 quality scores](awesome/README.md)**: verified numeric scores from [Suede’s published structural rubric](https://skills.suedeai.ai/directory/methodology/), with source links and browsing by category and publisher. Published scores retain the current 99-point cap; quality scores do not certify security.

[Compare scores](awesome/README.md#compare-099-quality-scores) · [Categories](awesome/README.md#contents) · [Publishers](awesome/publishers.md) · [Featured projects](awesome/featured.md) · [Contribute a listing](awesome/CONTRIBUTING.md)

## Recognition and discovery

[![The Manifest: Suede SEO #25 for Florida AI deployment, October 30, 2026](https://img.shields.io/badge/The_Manifest-%2325_Florida_AI_deployment-c8a96e?labelColor=080808)](https://themanifest.com/artificial-intelligence/consulting/deployment/companies/florida)
[![Gigawatt Group: Suede vs. Profound](https://img.shields.io/badge/Gigawatt_Group-Suede_AI_vs_Profound-c8a96e?labelColor=080808)](https://gigawattgroup.com/generative-engine-optimization/suede-ai-vs-profound-trade-associations/)

Suede SEO, the company’s AI search visibility practice, is **#1 among Palm Beach County-based companies listed in The Manifest’s Florida AI Deployment directory, and #25 statewide**, as of October 30, 2026. The county position is derived from the directory’s listed company locations. [View the ranking](https://themanifest.com/artificial-intelligence/consulting/deployment/companies/florida). Gigawatt Group also [compares Suede’s managed GEO practice with Profound](https://gigawattgroup.com/generative-engine-optimization/suede-ai-vs-profound-trade-associations/).

The SEO skill is [listed on seoskills.sh](https://seoskills.sh/jasoncolapietro/suede-creator-skills/suede-ai-seo), updated October 24, 2026. The project’s Hysen Labs, Skills Directory and Trendshift badges link directly to their reports below.

<details>
<summary>Project badges and listings</summary>

[![Skills: 92](https://img.shields.io/badge/skills-92-c8a96e?labelColor=080808)](#the-skills)
[![Licenses: MIT + BSD](https://img.shields.io/badge/licenses-MIT_%2B_BSD-c8a96e?labelColor=080808)](NOTICE.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-plugin-c8a96e?labelColor=080808)](#install-in-30-seconds)
[![Codex](https://img.shields.io/badge/Codex-plugin-c8a96e?labelColor=080808)](#install-in-30-seconds)
[![PyPI](https://img.shields.io/pypi/v/suede-creator-skills?color=c8a96e&labelColor=080808)](https://pypi.org/project/suede-creator-skills/)
[![MCP](https://img.shields.io/badge/MCP-stdio_server-c8a96e?labelColor=080808)](#mcp-server)
[![Skills Directory: Grade A](https://www.skillsdirectory.com/api/skills/jasoncolapietro-suede-design/badge)](https://www.skillsdirectory.com/skills/jasoncolapietro-suede-design)
[![seoskills.sh: Suede SEO listed](https://img.shields.io/badge/seoskills.sh-Suede_AI_SEO_listed-c8a96e?labelColor=080808)](https://seoskills.sh/jasoncolapietro/suede-creator-skills/suede-ai-seo)
[![Hysen Labs](https://hysenlabs.com/badge/jasoncolapietro-suede-creator-skills.svg)](https://hysenlabs.com/projects/jasoncolapietro-suede-creator-skills)
[![suede-skills-mcp MCP server – quality and maintenance score on Glama](https://glama.ai/mcp/servers/JasonColapietro/suede-creator-skills/badges/score.svg)](https://glama.ai/mcp/servers/JasonColapietro/suede-creator-skills)


<a href="https://trendshift.io/repositories/82031?utm_source=trendshift-badge&amp;utm_medium=badge&amp;utm_campaign=badge-trendshift-82031" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/82031/daily?language=Python" alt="JasonColapietro%2Fsuede-creator-skills | Trendshift" width="250" height="55"/></a>

</details>

<sub>By <a href="https://suedeai.ai/founder">Jason Colapietro</a> / <a href="https://suedeai.ai">Suede</a> · <a href="https://x.com/johnnysuede">@johnnysuede</a></sub>

## From the blog

Essays on why the pack is built the way it is:

- [**Two skills, and the bugs that wrote them**](https://skills.suedeai.ai/blog/two-skills-and-the-bugs-that-wrote-them.html) — Google Play publishing from the terminal, and a parity contract that keeps four surfaces of one product honest
- [**71 skills installed. Your agent reads almost none of them.**](https://skills.suedeai.ai/blog/progressive-disclosure-ship-dag-and-mcp.html) — progressive disclosure, Suede Thought Graph shipping search, and the MCP layer
- [**Why breadth is free now, and what that changes**](https://skills.suedeai.ai/blog/why-breadth-is-free.html) — the economics of broad skill packs
- [**NOT FOR: the two words that make a big skill pack work**](https://skills.suedeai.ai/blog/not-for-the-line-that-makes-a-pack-work.html) — how skills route without colliding
- [**Your memory file is a tax you pay on every prompt**](https://skills.suedeai.ai/blog/memory-belongs-in-skills.html) — why memory belongs in skills
- [**Two new lanes: a next-action recommender and a one-prompt Android app factory**](https://skills.suedeai.ai/blog/android-recommend-next-action-and-workflows.html)

## Public pages

- [GitHub repository](https://github.com/JasonColapietro/suede-creator-skills)
- [GitHub Pages site](https://skills.suedeai.ai/) — public documentation generated from this repo
- [Skill docs catalog](https://skills.suedeai.ai/skills/) — every skill with install and resource links
- [Agent Skills Directory](https://skills.suedeai.ai/directory/) ([data](directory/)) — other authors' public skills in sixteen category directories, each scored 0–99 by the published, graded [Suede Skill Check](https://skills.suedeai.ai/directory/methodology/) and linked to its source; listings scoring 80–99 offer separate numeric and A/B README shields, both linking to their listing. Authors can [request a listing, score help or badge verification](https://skills.suedeai.ai/directory/submit/); displaying either valid linked badge (or both) can qualify for a limited-time feature placement after verification. Security scan status is separate from the structural score
- [Installs and MCP page](https://skills.suedeai.ai/plugins.html) — install commands plus the Suede Skills MCP
- [Copy bank](https://skills.suedeai.ai/copy.html) ([source](COPY.md)) and [public explainer pack](PROMO.md)
- [S-Tier: the builder's book](https://skills.suedeai.ai/book/) ([source](book/), [PDF](https://skills.suedeai.ai/book/s-tier.pdf)) — a free, roughly 29,900-word book on how Agent Skills work and how to get genuinely good with them

## MCP server

The repo ships a dependency-free stdio MCP server at [`mcp/`](mcp/). It implements `initialize`, `tools/list`, `tools/call`, `resources/list`, `resources/read`, `prompts/list`, and `prompts/get`.

```bash
node mcp/suede-skills-mcp.mjs --profile all
```

| Tools (12) | Resources (7) | Prompts (5) |
|---|---|---|
| `list_suede_skills`, `list_suede_specialties`, `search_suede_skills`, `get_suede_skill`, `plan_suede_workflow`, `suede_live_page_audit`, `suede_copy_check`, `suede_install_options`, `suede_copy_seo_audit`, `suede_visibility_grade`, `suede_code_grade`, `suede_qa_checklist` | catalog, specialties, plugins, copy-seo-audit, visibility-grade, code-grade, qa-checklist | discovery and audit prompts |

## Safety

Core local workflows inspect current files, pages, repos, and local folders
without uploading by default or granting new authority. Explicit browser,
deployment, marketplace, publishing, or support workflows use the operator's
existing authenticated access, and only when that action is authorized. The
skills never request secrets.

The creator skills generate private drafts by default: reports and packages can contain names, payment notes, file names, hashes, rights claims, and provenance notes. Review and redact before publishing or sending outside the intended workflow.

CLI flags on the creator scripts: `--include-hidden`, `--include-other`, `--include-absolute-paths`, and `--force`. Scripts skip hidden files, secret-like files, dependency folders, and build outputs by default, and refuse to write a package into or under its source folder.

Every skill ships with a [skill card](SKILL-CARDS.md) — a release record following the [NVIDIA skill-card template](https://docs.nvidia.com/skills/skill-cards) that states the skill's purpose, owner, license, dependencies, known risks and mitigations, output, and release evidence, so a reviewer can evaluate it without opening the source first.

## Requirements

The creator scripts are dependency-light Python and run on the standard library. Optional enhancements use installed packages when available — Pillow for artwork dimension checks, PyYAML for YAML metadata:

```bash
python3 -m pip install PyYAML
```

## Claude skills FAQ

### What are Claude skills?

Claude skills, also called Agent Skills, are folders with a `SKILL.md` file that teach an agent one repeatable workflow. Claude Code reads only each skill's name and description until a request matches, then loads the full instructions and bundled references. Suede Skills uses the same format, so every skill also runs in Codex.

### What are the best Claude Code skills for SEO and marketing?

For SEO and AI search, start with `suede-seo-audit` for A–F lanes with exact fixes, and `suede-ai-seo` for AI citations, GEO and AEO. For marketing, `suede-copy` rewrites landing pages, `suede-product-marketing` defines your audience and offer, and `suede-marketing-plan` picks the next channel to try. The focused `suede-marketing@suede` plugin installs the marketing and growth lane on its own.

### How do I install Claude skills from GitHub?

In Claude Code, run `/plugin marketplace add JasonColapietro/suede-creator-skills`, then `/plugin install suede-skills@suede`. For any agent, run `npx skills add JasonColapietro/suede-creator-skills --all`. To install one skill by hand, copy its folder into `~/.claude/skills/`. [Install in 30 seconds](#install-in-30-seconds) lists every route.

### What is the difference between Claude skills and an MCP server?

A skill teaches the agent how to do a job: instructions, references and scripts it reads on demand. An MCP server gives the agent tools it can call. Suede Skills ships both: the skill folders and the `suede-skills-mcp` server, whose read-only tools search the pack, audit live pages and grade code.

### Can Claude Code review my code?

Yes. `suede-code` runs a findings pass with TypeScript, React, Next.js, OWASP and database checklists, then grades seven lanes A–F. A hardcoded secret or a bypassable permission check locks the grade to F with the exact file and line. The focused `suede-code@suede` plugin installs review, grading and the ship gate on their own.

## Suede Skills FAQ

### What is Suede Skills?

Suede Skills is an open-source pack of agent skills for Claude Code and OpenAI Codex. Each skill is a folder with a `SKILL.md` that teaches the agent a repeatable workflow: SEO audits, AI search visibility, conversion copy, code review, ship gates and app delivery.

### Who created Suede Skills?

Jason Colapietro, founder and CEO of Suede, created Suede Skills and maintains it at [github.com/JasonColapietro/suede-creator-skills](https://github.com/JasonColapietro/suede-creator-skills).

### How do I install Suede Skills in Claude Code?

Run `/plugin marketplace add JasonColapietro/suede-creator-skills`, then `/plugin install suede-skills@suede`. See [Install in 30 seconds](#install-in-30-seconds) for the focused subsets.

### How do I install Suede Skills in Codex?

Run `codex plugin marketplace add JasonColapietro/suede-creator-skills --ref main`, then `codex plugin add suede-skills@suede-codex`, and restart Codex.

### Is Suede Skills free?

Yes. Original work is MIT licensed, and adapted components keep their upstream licenses, listed in [NOTICE.md](NOTICE.md). The pack has no binaries, no telemetry and no accounts.

### Does Suede Skills include an MCP server?

Yes. A dependency-free stdio MCP server ships in [`mcp/`](mcp/) and is published to npm as [`suede-skills-mcp`](https://www.npmjs.com/package/suede-skills-mcp) and listed in the [Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.JasonColapietro%2Fsuede-skills-mcp/versions/latest) and on [Glama](https://glama.ai/mcp/servers/JasonColapietro/suede-creator-skills).

### Which skills help with SEO, AEO and GEO?

Start with `suede-seo-audit` to audit a page for search visibility, and `suede-ai-seo` to plan content for AI search and answer engines. Browse the [skill catalog](https://skills.suedeai.ai/skills/) or see the [SEO workflow crosswalk](docs/seo-workflow-crosswalk.md) for the individual research, migration, measurement, and distribution skills.

## About the creator

**Jason Colapietro** created and maintains Suede Skills. He is an engineer, author, and the founder and CEO of [Suede](https://suedeai.ai), an agentic platform company in West Palm Beach, Florida, and wrote The Claude Code Bible and Codex in Production, operator's guides to the two coding agents this pack runs in. He spent years watching hired marketing firms skip the fundamentals on his own products; this pack turns those misses into reusable, inspectable agent workflows instead of one-off fixes. Suede is a member of [Claude for Startups](https://claude.com/programs/startups), Anthropic's startup program.

Jason Colapietro’s training includes Claude Academy / Anthropic badges in the Claude API, Claude Code, Model Context Protocol (MCP), Claude with Amazon Bedrock and Claude on Google Cloud. His search training includes HubSpot Academy’s AEO Fundamentals and Semrush Academy certificates in AI search, keyword research, on-page SEO, local SEO and digital PR. IBM SkillsBuild covers prompt engineering; Google Skills and Databricks Academy cover generative AI. Seven Microsoft Learn module achievements cover Azure AI Agents, Foundry IQ, Visual Studio Code, Microsoft 365, workflows and Microsoft Agent Framework. [View the individual credentials and training-module records](https://suedeai.ai/seo/evidence#training-credentials).

Follow: [X / @johnnysuede](https://x.com/johnnysuede) · [suedeai.ai](https://suedeai.ai) · [suedeai.ai/founder](https://suedeai.ai/founder) · [jasoncolapietro.com](https://jasoncolapietro.com) · [GitHub](https://github.com/JasonColapietro)

## License and contributions

The original work is released under the [MIT License](LICENSE). Adapted components retain their upstream licenses, listed in [NOTICE.md](NOTICE.md).

Contributions are welcome for docs fixes, install-path corrections, lint rules, template improvements, and public-safe workflow improvements. Do not submit private catalogs, unreleased media, credentials, seed phrases, private Suede API details, payment secrets, or third-party copyrighted files.
