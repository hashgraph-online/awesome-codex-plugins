# Register one skill

Use a neighboring skill in the same lane as a structural example. Replace its
copy, references and attribution with the new skill's own material.

1. Match the folder under `skills/` to the frontmatter name. Add a display name,
   a concrete trigger, exclusions, boundaries, worked example and output.
   Align `agents/openai.yaml` with the supported invocation policy.
2. In `mcp/catalog.json` register the slug once, assign its specialty and lane,
   adjust both counts, and add it to its plugin. Match the description exactly.
   Add routing, installation and condensed guidance under `suede-workflow-skills`
   when the skill belongs there. Include the book index and `docs/llms.txt`.
3. Add the skill page, canonical URL and schema. Register its keywords in
   `scripts/lib/seo-keywords.mjs`. Include the homepage list item and catalog
   row, plus the catalog page's article reference and visible link. Keep
   generated blocks for their builders. Check the primary keyword in the title
   and heading and verify the install command uses the new slug.
4. Check the accepted first-party scope in `directory/inclusions.json` and the
   category in `directory/labels.json`. Keep unrelated publishers untouched.
5. Run the prepare phase. Inspect the staged diff with `git diff --cached --check`
   before the source commit. Verify the plugin and installed skill can resolve
   the new name.

## Evidence inputs

Use one JSON array outside the checkout. Each entry must contain `repo`,
`commit`, `path` (README.md), `blob` and the exact UTF-8 `content`. Cover each
curated list in `directory/skills.json` sources once. Verify the commit and
blob against the public repository at that revision before retaining the
input. Local ingestion verifies blob integrity only. If evidence is missing,
report the gap and continue independent tests. If listing updates are active,
review and archive them against the old revision before replacing the baseline.
Do not clear updates to make the check pass.

## Browser setup

Use the browser job's Playwright version and Chromium, or set
`SUEDE_CHROME_CHANNEL=chrome` for an installed Chrome browser. Install optional
tooling outside the checkout and set `NODE_PATH` to that node_modules directory
if needed. The preview uses the same `dist/out` as the site build. Run it
separately from other builds targeting that directory.
