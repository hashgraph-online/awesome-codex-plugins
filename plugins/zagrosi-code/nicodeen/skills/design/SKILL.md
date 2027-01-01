---
name: design
description: Design and build a website, landing page, dashboard or app screen at the level of the best start-up sites, with a story told by scrolling, pictures made for it and proof from a real browser. Use when asked to design, redesign, restyle, polish, animate or critique a page, app, component or design system. Not for back-end work, or for a bug whose look is right.
license: MIT
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
---

# Design and build pages worth remembering

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before
work or resume and, unless it reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md),
reusing one task across phases and delegated agents.

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

The bar is this year's best start-up sites and the leaders they learn from: exact type, real product, unforgettable pictures, and one story
the scroll tells. The user judges; never offer a model's ranking as proof.

The user's words on look, brand and content always win. In an existing product its system wins too: read its tokens, components and nearest
screens, and extend them. For a small change there, start at step 4, then [compare](references/compare.md): it names every other screen that changed too. A critique runs steps 5 and 6 without edits.

## 1. Brief

Start `design.md` beside the plan:

- **Visitor:** who opens this, what they came to find out, and the one thing they should do.
- **Truth:** each fact, name and number the page may state, with its source. Never invent a customer, quote, logo, rating or result. Sample
  data sits inside `data-sample`, with a visible word that says so.
- **World:** the objects, places, documents, sounds and moments of this trade, and what goes wrong in it.

For an app, a dashboard or any tool, follow [product screens](references/product.md), then go on at step 4.

## 2. Story and look

Read [story](references/story.md) and [looks](references/looks.md). Then write in `design.md`: a headline that says what it does in ten words or fewer, the one object or scene
that stays on stage, what scrolling does to it beat by beat, the moment a visitor will tell a friend about, and how the object returns at the end.
The stage fills the screen and holds still while five pictures or more play, a screen of scroll for each. Without it you have a brochure.

Write three stories that differ in kind, each in another look, none the expected one. With the user there, make a first screen
for each, picture and real headline, side by side; they choose. Alone, take the one that explains the product
fastest and photographs best.

## 3. Pictures and type

Read [pictures](references/pictures.md), and [a world of pictures](references/world.md) when the story travels, with a camera
that never cuts. List them in `pictures.json` and take them:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design pictures pictures.json --out shots
```

It uses Codex's image tool on the user's account: ask first. With your own, follow the order `--print` gives.
`design` commands open a browser: in Codex, run them with escalated permissions. `design prepare` grades, cuts out
and compresses pictures; `design type --over` sets the headline in several faces on the first.

## 4. Build

Read [craft](references/craft.md), [motion](references/motion.md) for what moves, [one take](references/take.md) for that camera and
[living drawings](references/drawing.md) for what is built or measured. Copy `{plugin_root}/skills/design/kit/` into the project: `stage.css` and `scene.js` run
the scenes, `still.js` brings a photograph to life, `take.js` flies through many, `gather.js` orders a heap and `draw.js` builds a drawing. Look at each part before the next: first screen, scene, product, rest, phone. Build all states.

## 5. Look

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design look index.html --out {scratch}
```

It saves what a reader sees in `{scratch}`, which you never ship. `--at .35` shows a place between its stops. Read the `film` sheets
first and answer the questions it prints. Then fix the cheapest-looking thing and look again, three rounds at most.

You no longer see your own page, so hand the sheets of every state and the Visitor line, never your reasons, to a fresh `nicodeen:design-critic`, or to a
subagent with [its brief](../../agents/design-critic.md). Check each finding against the picture first: critics invent faults.

## 6. Check

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design check index.html --facts design.md
```

With [`design.json`](references/product.md), both take `--plan design.json` in place of the page. It measures 30 widths, contrast on the drawn pixels, each stop of the scroll,
the keyboard, every button, reduced motion, lost scripts and each claim against its source. Fix every FAIL and decide each WARN. Exceptions
go under `accept`, with a reason.

## 7. Show

Show the user early: the first screen, the scene, then the whole, on film sheets or as a film from
`design film PAGE --out scroll.mp4`. Their verdict decides; keep the reason for each correction as a
[lesson](../../docs/lessons.md). At the end say what was checked and what not (Safari never is: ask for a look on an iPhone), which pictures
were generated, and what must replace them.
Keep `design.md` and the JSON files.

Several screens go through [Plan](../plan/SKILL.md): its first section builds the shared system, and each later one proves its screens with
`design check --plan design.json --screen NAME`.
