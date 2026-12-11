---
name: pro-motion-web
description: "Pro Motion · Web: build stylized websites, landing pages, official sites, interactive WebGL heroes and waitlists that look designed, not templated: liked reference, layer dump of the reference, technique sheet committed before any code, style frames beside the reference, build from an accepted engine, verify like a phone, with a website knowledge base of award-winning mechanisms. Use when the user asks for a website, homepage, landing page, product or company site, hero section, campaign microsite, waitlist page, or says a page looks generic, too 'web', or like a template. Triggers: 官网, 网站, 落地页, 主页, hero, 首屏, 等候名单, 交互网页, 网页动效, web 感太重, 像模板, Awwwards."
---

# Pro Motion · Web — a website is a film that waits for a finger

Part of the Pro Motion collection (films: `pro-motion-mg`; AI films: `pro-motion-aigc`; 3D: `pro-motion-3d`; art shorts: `pro-motion-p5`). Shared tools are in `core/` (`core/scripts/premium_check.py`, `core/references/aesthetic-checklist.md`, `core/references/brand-system.md`).

## 0 · Tools first
Write `docs/tools.md` from `core/references/tool-scout.md` (hosting, 3D/WebGL library, fonts, forms and database, screenshot and video capture), ≥3 candidates per need, then `python3 <this skill's base directory>/core/scripts/tools_check.py <project>` must print ✓.

## 1 · Knowledge base before research
Read `references/web-kb/README.md` before looking for references, and add to it after.

## 2 · The order (W0 in `references/web-craft.md`)
Do **not** start from a page layout. Liked reference → `scripts/web_layers.js` layer dump → technique sheet committed **before** site code → `Register:` + style frame beside the reference → build from `assets/web-hero/` → verify like a phone.
- `python3 <this skill's base directory>/scripts/web_gate.py <project>` must print ✓ before the first site commit, and `--ship` before the user sees anything.
- Every new scroll / transition / camera mechanism starts from ≥3 Awwwards winners logged in `award-mechanisms.md` with measured timing (web-craft W1c).
- Before any of that, follow W1d: clone the repo instead of screenshotting the live site; name the site type from its nav (company vs product vs industry); give every reference its verified `awwwards.com/sites/<slug>` link (`scripts/award_verify.py`); take timings from the JS bundle; keep one signature effect plus at most two supporting ones.
- Why: skipping this order produced "完全不是一个事情, web 感太重" (2026-10-24); following it produced "这回真的很好".

## 3 · Floor and delivery
Every style frame and the shipped page pass the Premium floor (`core/references/aesthetic-checklist.md`, `core/scripts/premium_check.py`). Record rejections and acceptances in `core/references/lessons.md`. After editing `references/web-craft.md`, run its sync line to pro-launch.

## Files
- `references/web-craft.md` (W0–W5 order and recipes), `references/web-kb/` (award mechanisms knowledge base).
- `scripts/web_layers.js` (decode a reference site's layers), `scripts/web_scroll.js` (scroll contact sheet + video of any page), `scripts/web_gate.py` (order gate), `scripts/award_verify.py` (checks every awwwards.com/sites link and records its awards).
- `assets/web-hero/` — the accepted tutti.pics engine: WebGL type wall, i18n build, share cards, waitlist on Pages + D1.


## Hard Enforcement (PreToolUse Hook + Independent Critic)
- **Physical Gate (`~/.claude/hooks/craft_gate_hook.py`)**: Wired into `PreToolUse` (`Write|Edit|MultiEdit|Bash`). Writing site deliverables before `web_gate.py` passes, or running `wrangler deploy` / `git commit` before `web_gate.py --ship` + `critic-review.md` pass, is **physically blocked (exit 2)**. Do not try to bypass.
- **Independent Critic Subagent (Evaluator-Optimizer)**: Before showing any style frame or site to the user, dispatch a fresh Critic subagent with **zero builder history** — pass ONLY: (1) reference screenshot(s), (2) our rendered screenshot(s), (3) `core/references/aesthetic-checklist.md`. Write its brutal verdict to `docs/site/critic-review.md` with ≥3 concrete gaps and `VERDICT: PASS` or `VERDICT: FAIL`. On `FAIL`, fix and re-critique until `PASS`.
