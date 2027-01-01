# Ingesting sources and building the knowledge map

Phase 1 of the run. Read it before the first source is opened.

## The working folder

Working state lives in `content-campaign/<slug>/` (slug proposed from the product name, confirmed in Phase 2; a folder of that name already there means a previous campaign for the same product, so this one takes `<slug>-<YYYYmmdd>` or the next free suffix, and an existing campaign folder is never written into, merged with or emptied - it holds posts that may already be scheduled or published): `sources/` for dumps, `knowledge-map.md` for the distilled result. That one subfolder, created under the invocation directory, holds EVERYTHING this skill writes — working state, posts, media, manifest; the skill never drops loose files into the invocation root. Invoked inside a git repository → the folder will sit untracked: say so and ask whether to keep it there, add a `.gitignore` entry, or point the campaign at a folder outside the repo. Large source text stays OUT of the conversation context — dump to disk, analyze from disk (the same discipline `style-mimic` uses for its crawl corpus: context compaction must not be able to lose source data).

## Reading each source type

Per source type:

- Website URL — prefer a live browser (Playwright MCP or equivalent) so JS-rendered content is not silently missed; a plain HTTP fetch tool is acceptable for static pages but say which was used. A browser here is one of the user's browsers: when the session exposes more than one bridge, ask which before the first navigation and keep that answer for the run, name the browser used, and say it is busy while the crawl runs. Anything behind a login stops being a public read — run the target gate in `content-publish/references/browser-interaction.md` first; without that skill, name the browser and the profile and get a yes before the first navigation. Crawl only what the topic needs (product pages, docs, changelog, pricing, about) — this is targeted reading, not a full-site crawl. Dump extracted text per page into `sources/`.
- Repository (URL or path) — read `README`, docs, changelogs, release notes, manifests (`package.json` and kin), and the public surface of the code (exported APIs, CLI help strings, feature flags). Clone shallow if remote.
- Local files/folders — read directly; folders get a file inventory first, then the prose-bearing and fact-bearing files.
- Pasted text — save into `sources/` so it survives compaction like everything else.

## Large corpora

For large corpora (>30 files), fan out read-only subagents per batch writing observations to `sources/analysis-N.md`. Resource preflight (before fan-out): keep a wave to a few sub-agents, fewer when each runs a browser, a language server or tests; go serial when the machine is already short on CPU or memory; where the runtime caps sub-agent concurrency itself, defer to it.

## The knowledge map

`knowledge-map.md` has fixed sections, each entry carrying its source reference (`file:line`, URL, or dump filename):

- Product facts — what it is, who it is for, pricing, platforms, install path.
- Features with evidence — one line per feature, with where the source proves it.
- Numbers — versions, counts, benchmarks, dates. Only numbers a source states; each with its reference.
- Audience and pains — who buys and what hurts, as far as the sources show.
- Differentiators — versus what alternatives, on what grounds.
- Lexicon — the product's own terms, spelled the way the sources spell them.
- Links and CTAs — the URLs posts may point to (site, repo, store listing, docs).
- Unverified — claims wanted for the campaign that appear in NO provided source. These may NOT appear in posts unless the user explicitly confirms them — and a user confirmation is itself a source: record it in the map.

The summary of the map is confirmed by the user before any writing; that gate is in `SKILL.md`, Phase 1.
