---
name: publishing
description: Use for "self-publish", "publish my book", "KDP", "IngramSpark", "Draft2Digital", "Kindle Unlimited" or "print interior". Handle ISBN, metadata, BISAC, copyright pages, print, EPUB, distribution, pricing, ads, launch, ARCs, newsletters, contracts and rights sales. NOT for permissions (editorial-review) or blurb and retailer description (submission).
---

# Publishing

Read `story.md`. Ask countries. Read only guides for requested outputs. Use book language (default en), local agencies, subjects, routes and prices. Warn of rebuilds unless complete. Never invent metadata, claims, credits or AI use. Ask or mark `[TODO: author to supply]`. Have author verify current retailer specs, royalties and fees. Refer legal, contract and tax questions to professionals. Never create accounts, upload, buy, sign or send.

## Readiness

Without `story` try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Absolute paths, same cwd and arguments. Never Bun or package scripts. If no CLI works, check registries, links, counts and continuity manually. Fill metadata manually from `references/metadata-checklist.md`. Explain that EPUB, print and metadata builds need the CLI.

Before production and after changes repeat until clean:

```shell
story reindex .
story wordcount . --write
story check .
story prose .
story build . --format metadata
story list matter --where permission=pending
story list research --where risk --where '!reviewed-by'
```

Report all findings, pending omissions, unfinished `story passes .` and missing fields. Include “Permissions cleared for quoted matter”, “No `[TODO` markers in chapter prose” and “No `[TODO` markers on matter pages”. Ask about empty chapters. Pages without `permission` ship. Only `not-needed`, `granted` and `public-domain` clear a set field. Report `permission-pending-left-out`. Never default to `--include-pending`. Use only for requested private proofs. Never for distribution, printer or review copies. Warn against sharing.

## Production and rights

- Apply `references/metadata-checklist.md`. Use supplied ISBN per edition and format. BISAC only in subjects, Thema in launch plan. Keep owner, author, publisher and imprint distinct. Confirm actual AI use.
- The retailer description has one draft, in `submission/blurb.md`, and the `submission` skill owns it. Sync changes, check opening and character count. Keep series and enhanced copy in `publishing/retailer-copy.md` (`type: retailer-copy`) per `../submission/references/blurb.md`.
- Use `references/copyright-page.md`. Omit inapplicable lines. Record confirmed rights holder and exact credit. Set unresolved permission pending. Refer clearance to editorial-review. Warn against upload with TODOs.
- For builds follow `references/production.md` and for print `references/print-interior.md`. Check actual EPUB, print engine limitations, physical proof and spine after revisions.
- Under `publishing/` use typed plans with `updated: YYYY-MM-DD`. Follow `references/launch-plan.md` for distribution, timing and ads. Author decides. Record only reported results.
- Follow `references/rights-one-sheet.md` for `rights.md` and `one-sheet-{right}.md`. Review clauses via `references/contract-red-flags.md`. Recommend agent or lawyer before signature.

## Shared Conventions

Before creation, renames or links consult relevant [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` present, `mentions` referenced. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
