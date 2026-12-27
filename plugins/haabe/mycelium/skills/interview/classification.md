# Interview: project classification

Part of the interview skill (`${CLAUDE_PLUGIN_ROOT}/skills/interview/SKILL.md`), in its own file since v0.338.4. The skill's narration rule holds here: never say phase numbers to the user.

## Phase 6: Project Classification (NEW in v0.2)

At the end of the interview, classify the project to determine which canvas files are required:

Ask: "Let me understand the project scope to tailor the framework:"

**Product type** (v0.11.0 -- ask first, determines delivery profile):
- "What type of product are you building?"
  - Software (app, API, tool, library)
  - Online course or educational content
  - Written publication (ebook, newsletter, docs)
  - Media content (video, podcast, audio)
  - AI tool or agent (prompts, fine-tuned models, AI workflows)
  - Service offering (consulting, coaching, agency)
  - Other (describe)

Store as `product_type` on the L0 diamond entry in `.claude/diamonds/active.yml` (per-diamond field, not root-level). Child diamonds inherit product_type from their parent unless overridden. Load delivery profile from `${CLAUDE_PLUGIN_ROOT}/engine/canvas-guidance.yml#product_types`.

**Runtime-LLM flag** (v0.39.19 -- ask second, orthogonal to product_type):
- "Does this product itself make production LLM API calls at runtime, or does it only use AI in the build process?"
  - **Runtime LLM calls** (chatbot, RAG app, agent product, an LLM-backed feature in any other product): set `runtime_llm: true`
  - **Build-time AI only** (prompt library, eval harness, dev-time agent; or no AI at all): set `runtime_llm: false`

Store as `runtime_llm` on the L0 diamond entry in `.claude/diamonds/active.yml`. The flag is orthogonal to `product_type` — a `content_publication` with an LLM-backed reader-Q&A is `product_type: content_publication, runtime_llm: true`. See `${CLAUDE_PLUGIN_ROOT}/engine/canvas-guidance.yml#runtime_llm` for the full rationale + downstream gate implications (Runtime-LLM Harness Gate planned for L3 Delivery in v0.40.x). Source: [S5] Datadog, *State of AI Engineering* (2026).

If unclear, ask: "Would a user, when they use this product, ever trigger a paid call to an LLM API? If yes — `runtime_llm: true`." Default to `false` if no clear answer; the flag is honest-default-conservative.

**Project scope**:

If `project_type` is already set (the brief flow asks it before question 1, since 0.328.0), say what it is and ask only whether it still holds; do not ask the questions below again. Ask them when it is empty.

- Is this a solo or team project?
- Is this a hobby/learning project, a real product, or enterprise?
- Will it have external users?
- Will it handle user data?

Classify into one of:
- **solo_hobby**: Personal project, no commercial intent
- **solo_product**: Solo developer, real product with users
- **team_startup**: Small team (2-10), product with users/revenue
- **team_enterprise**: Larger team, regulatory/compliance needs

Load canvas guidance from `${CLAUDE_PLUGIN_ROOT}/engine/canvas-guidance.yml` for the classified type.

**Also ask the dogfood question**:

"Is this primarily a real product that you intend to ship, or are you using this project mostly as a vehicle to test and learn Mycelium itself?"

If the user says it's primarily about learning Mycelium:
- Set `dogfood: true` in `.claude/diamonds/active.yml` (in addition to `project_type`)
- Explain what this enables: mocked personas via `/mycelium:mocked-persona-interview`, honest stop conditions, dogfood reports as the real deliverable
- Reference `${CLAUDE_PLUGIN_ROOT}/engine/dogfood-mode.md` for the pattern (when/how to run, report structure, anonymization rules). Reports themselves go to `.claude/evals/dogfood-reports/` in the user's project.
- Note that the gates take "documented Mycelium learning" as evidence, and that an L0 or L2 still needs at least one real person outside the project before it ships

See `${CLAUDE_PLUGIN_ROOT}/engine/canvas-guidance.yml#dogfood_modifier` for the full effect list.

Report to user: "Based on this being a [type] project [+ dogfood modifier if applicable], here's what we'll focus on:"
- **Required canvas files**: [list] -- "These will be populated as we work."
- **Recommended**: [list] -- "Worth doing if time allows."
- **Optional**: [list] -- "You can skip these for this project type."
- **If dogfood**: "Mocked personas are acceptable via `/mycelium:mocked-persona-interview`. The real deliverable is a dogfood report at session end."

Store classification in `.claude/diamonds/active.yml` as `project_type`. If dogfood, also store `dogfood: true`.

### Threshold Implications (v0.11.0)

After classifying project_type (and dogfood status), inform the user of threshold adaptations from `${CLAUDE_PLUGIN_ROOT}/engine/confidence-thresholds.yml#project_type_adaptations`:

"Based on your project type, confidence thresholds are adapted:
- L0 Purpose: from [base] to [effective] (base [base] x [project_type multiplier] [x dogfood multiplier if applicable])
- L1 Strategy: from [base] to [effective]
- ... (list all scales)
- [If dogfood: 'Dogfood mode stacks an additional 0.8x multiplier. Example: solo_product (0.85) x dogfood (0.8) = 0.68 effective multiplier. L0: 0.9 x 0.68 = 0.612.']
- This means you need [plain language: 'less formal evidence' / 'the same rigor as a full team'] to progress diamonds.
- Note: evidence quality and external evidence requirements are NOT reduced -- you still need at least one real human conversation before shipping purpose or opportunity diamonds."

**Canvas setup**: Based on the product_type, create the appropriate delivery metrics canvas:
- software: `.claude/canvas/dora-metrics.yml` (create it; nothing ships a template for it)
- content_course, content_publication or content_media: `.claude/canvas/content-metrics.yml`
- ai_tool: `.claude/canvas/ai-tool-metrics.yml`
- service_offering: `.claude/canvas/service-metrics.yml`

Tell the user: "I've set up [canvas name] for tracking your delivery metrics. When you reach L4, run `/mycelium:dora-check` to assess delivery health."

**Metric source detection** (v0.14): After the tech-stack conversation and canvas setup, detect which **external metric sources** apply to this product — GitHub, Plausible, Stripe, app stores, support channels, etc. These feed L0/L1/L2/L5 evidence loops (replacing manual "I checked the dashboard" reports).

Follow `${CLAUDE_PLUGIN_ROOT}/jit-tooling/metrics-detector.md`:
1. Scan for signals (git remote, SDK installs, env vars).
2. Ask the user about things the repo can't reveal: deployed product URL, payment processor, app stores, support channels.
3. Confirm each candidate source. For novel sources with no adapter, follow `${CLAUDE_PLUGIN_ROOT}/jit-tooling/metrics-adapters/GENERATING.md`; it saves the adapter in the project.
4. Write `.claude/jit-tooling/active-metrics.yml`.

Tell the user: "I've configured N metric source(s) in `.claude/jit-tooling/active-metrics.yml`. Run `/mycelium:metrics-pull` whenever you want a fresh snapshot — I'll also remind you before `/mycelium:diamond-assess` at L0/L1/L2/L5 if the latest is >7 days old."

If the user prefers to defer this: skip, note in the interview summary, and suggest `/mycelium:metrics-detect` later.
