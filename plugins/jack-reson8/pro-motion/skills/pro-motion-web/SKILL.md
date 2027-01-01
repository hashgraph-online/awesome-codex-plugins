---
name: pro-motion-web
description: "Pro Motion · Web: build stylized websites, landing pages, official sites, interactive WebGL heroes and waitlists that look designed, not templated: liked reference, layer dump of the reference, technique sheet committed before any code, style frames beside the reference, build from an accepted engine, verify like a phone, with a website knowledge base of award-winning mechanisms. Use when the user asks for a website, homepage, landing page, product or company site, hero section, campaign microsite, waitlist page, or says a page looks generic, too 'web', or like a template. Triggers: Web Build, React Bits, 原创交互, 叙事网站, webuild, scroll choreography, 网站复刻分析, 网页拆解, 官网, 网站, 落地页, 主页, hero, 首屏, 等候名单, 交互网页, 网页动效, web 感太重, 像模板, Awwwards."
---

# Pro Motion · Web — a website is a film that waits for a finger

When resuming work from another model or session, use the [handoff example](../pro-motion/references/handoff.md) to preserve approved decisions and verify available evidence.

For a new direction or a cross-media handoff, read the relevant row of [one brief across five media](core/references/studio-method.md). For a focused repair keep approved choices. Use `python3 core/scripts/doctor.py` to diagnose a partial install.

Part of the Pro Motion collection (films: `pro-motion-mg`; AI films: `pro-motion-aigc`; 3D: `pro-motion-3d`; art shorts: `pro-motion-p5`). Shared tools are in `core/` (`core/scripts/premium_check.py`, `core/references/aesthetic-checklist.md`, `core/references/brand-system.md`).

## Choose the task
- For reference analysis or a skill update, start with §1. Return evidence, transferable mechanisms, runnable studies where useful, and limits. Site delivery gates below apply when building or publishing a site.
- For site work follow §§0–3. Keep the existing engine for type-wall projects. For spatial narratives use the motion lab to prove the hardest handoff first, then adapt the rendering to the design.

## Original direction before references
For a new site start with [creative process](core/references/creative-process.md) and [original direction](references/web-kb/original-direction.md). Write into the existing docs/idea-trail.md. Name the audience, product verb, physical constraint, tracked object, consequence and final action. Derive three different causal stories. Reject two using actual content, interaction and readability evidence. For focused fixes keep the accepted direction.
- Look up the needed input → output mapping in the [source map](references/web-kb/libraries.md). Mix a product fact, a material behavior and a feedback technique. Identify the one variable they share. Explain why the simplest implementation is sufficient or why a library earns its cost.
- Before polish remove each support once, compare the same midpoint and retain only useful differences. Check for accidental copying of sequence, silhouette, text or assets. For authorized recreations respect the agreed scope. Record rejected choices and transfer limits in project notes.
- Track fragile joins with [continuity](core/references/continuity.md). Run the same interaction with touch, keyboard, reverse and reduced motion. Report untested cases.

## 0 · Tools first
Write `docs/tools.md` from `core/references/tool-scout.md` (hosting, 3D/WebGL library, fonts, forms and database, screenshot and video capture), ≥3 candidates per need, then `python3 <this skill's base directory>/core/scripts/tools_check.py <project>` must print ✓.

## 1 · Knowledge base before research
Read [the index](references/web-kb/README.md) first. Route by visitor action. Read only the relevant [case](references/web-kb/studies.md) and [shot brief](references/web-kb/brief.md). Add verified findings after research.
- For a liked reference, trace one subject through slow, fast, stopped and reverse input. Check the public front-end source or authorized repo for geometry, event boundaries and handoff logic. Cite the build and locator. Separate code constants, observed frames, inference and original tuning. Do not claim a visual match from code alone.
- Write a shot table into the W0 technique sheet. Include subject ID, input domain, camera, safe space for type, handoff, interruption, mobile recomposition and a falsifiable midpoint check. Choose one signature and up to two supports. Specify what to omit.
- Open `assets/motion-lab/index.html` offline for radial release, ordered ink, masked cuts and particle regrouping and an eight-note score that folds into a record. Run `node assets/motion-lab/test.cjs` for numerical checks and `node assets/motion-lab/browser.cjs` for the offline Chromium suite (playwright-core + Chromium, or set CHROME for the executable). Use original layouts, assets and copy. Never redistribute a captured bundle.

## 2 · The order (W0 in `references/web-craft.md`)
Do **not** start from a page layout. Chosen story → relevant references → `scripts/web_layers.js` layer dump → technique sheet committed **before** site code → `Register:` + style frame beside the reference → build from the selected prototype → verify like a phone.
- `python3 <this skill's base directory>/scripts/web_gate.py <project>` must print ✓ before the first site commit, and `--ship` before the user sees anything.
- Every new scroll / transition / camera mechanism starts from ≥3 Awwwards winners logged in `award-mechanisms.md` with measured timing (web-craft W1c).
- Classify references by navigation and purpose. Prefer authorized repos. Otherwise use public frontend code and recordings. Verify the actual award and edition. Run `python3 scripts/award_proof.py <project>/docs/site/award-mechanisms.md --minimum 6 --save` for W1c. Keep the generated award-mechanisms.proof.json with the table. Refresh after edits, then manually match domains, mechanisms and timings. HM, nominees and unrated technical studies stay in separate notes. Keep offline HTML snapshots by slug for repeat checks with `--archive DIR`. If a page is unavailable, mark it unverified.
- Why: skipping this order produced "完全不是一个事情, web 感太重" (2026-10-24); following it produced "这回真的很好".

## 3 · Floor and delivery
Every style frame and the shipped page pass the Premium floor (`core/references/aesthetic-checklist.md`, `core/scripts/premium_check.py`). Record rejections and acceptances in `core/references/lessons.md`. Sync to a separate launch project only when that project is in scope.

## Files
- `references/web-craft.md` (W0–W5 order and recipes), `references/web-kb/` (award mechanisms knowledge base).
- `scripts/web_layers.js` (decode a reference site's layers), `scripts/web_scroll.js` (scroll contact sheet + video of any page), `scripts/web_gate.py` (order gate), `scripts/award_proof.py` (checks W1c eligibility of listing URLs in table rows).
- `assets/web-hero/` — the accepted tutti.pics engine: WebGL type wall, i18n build, share cards, waitlist on Pages + D1.


## Production review
The packaged Claude hook runs only when enabled by the host. Use the route checks directly on other hosts. For a production review, attach evidence and put the final verdict on its own line. Missing evidence stays pending. Code-only maintenance and research use the checks for their actual scope.
- **Independent Critic Subagent (Evaluator-Optimizer)**: Before showing any style frame or site to the user, dispatch a fresh Critic subagent with **zero builder history** — pass ONLY: (1) reference screenshot(s), (2) our rendered screenshot(s), (3) `core/references/aesthetic-checklist.md`. Write its brutal verdict to `docs/site/critic-review.md` with ≥3 concrete gaps and `VERDICT: PASS` or `VERDICT: FAIL`. On `FAIL`, fix and re-critique until `PASS`.
