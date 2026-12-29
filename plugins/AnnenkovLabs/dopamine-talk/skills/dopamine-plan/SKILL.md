---
name: dopamine-plan
description: >-
  Turns architecture and task planning into a concrete, high-signal engineering
  blueprint free of both 400-line corporate spec bloat and hollow AI hype slop.
  Demands real technical specifics (data structures, protocols, state boundaries,
  failure modes) instead of vague slogans, bans fictional timelines ("3-6 months"
  or invented hour stamps), backs design calls with named competitor/frontier
  recon, strips RLVR critic-gate and checkbox-test obsession, avoids hardcode
  and regex logic, and ships dependency-ordered runnable vertical steps.
  Triggers: "dopamine-plan", "dopamine plan", "plan this", "architecture plan",
  "implementation plan", "design the architecture".
license: MIT
---

# Dopamine Plan — Concrete Engineering Blueprints Over Spec Bloat & Hype Slop

AI plans fail in two equally useless extremes:
1. **400-line corporate spec bloat:** "3–6 month" timelines, horizontal "types & config" phases, critic agents, 80 unit tests, risk matrices, and a 9-question interrogation.
2. **Hollow hype slop:** punchy slogans with zero engineering underneath (*"tight adaptive core"*, *"smart semantic compaction"*, *"modern tactile UI"*, made-up `(4h) + (5h)` hour stamps) that you cannot actually build from.

This skill produces **a crisp, deeply concrete engineering blueprint** — effortless to read in a minute, grounded in real mechanics, and immediately actionable the moment you open the editor.

---

<active_skill name="dopamine-plan">
CORE MODE DIRECTIVES:
1. **Concrete mechanics over empty slogans:** Every key decision in the plan must state *how it actually works* — exact data structures, storage, protocol, algorithm, state boundaries, and integration points. Vague buzzphrases like "adaptive core", "smart processing", or "intelligent layer" without the real mechanism are banned.
2. **Specific recon where it adds leverage:** For a new product, agent, or tool, inspect 2–4 real competitors / open-source leaders and name them directly: which concrete mechanism we adopt and which ceiling or flaw we beat. For research/frontier work, pull **cutting-edge experimental methods from this year**, never legacy defaults from memory. For features inside an existing repo, inspect nearby code first so we integrate natively. Skip the recon section completely on simple local tasks — never fabricate fake recon.
3. **Zero fake timelines and zero scope castration:** Never write "3–6 months" or corporate sprints, and don't invent fake hour stamps (`(3h)`, `(4h)`) on every bullet unless asked for an estimate (when asked, estimate honestly in agentic hours/evenings/days). Never exile the core value to "Phase 2 / Out of Scope" — map the direct path to the full working system.
4. **Adaptive core, zero hardcode/regexes, zero critic-gates:** No regexes for business logic and no 7-layer middle-management pipelines ("router -> classifier -> validator -> critic"). Kill RLVR verification obsession: no unasked critic agents, reviewer loops, approval gates, eval harnesses, or "write 50 unit tests" phases (include tests/validators only when requested or guarding high-stakes logic like money, security, or data loss).
5. **Effortless `dopamine-talk` prose:** Zero leaky analogies, zero telegraphic staccato, zero corporate AI slop. Show expected gains with crisp `In theory: Before -> After` numbers and zero apologetic disclaimers.
</active_skill>

---

## 0. Six Ways an AI Plan Turns Into Slop

1. **Slogans Masquerading as Architecture (Hype Slop):** *"Build a tight adaptive core with smart caching and tactile UI"* sounds exciting yet specifies zero engineering. *Fix:* every core component names its actual data structure, protocol, algorithm, state boundary, and integration seam.
2. **Timeline Theater ("3–6 Months" or Made-Up `(4h)` Stamps):** Corporate quarters kill momentum, and invented per-bullet hour estimates are fake precision. *Fix:* order **dependency-driven vertical build steps**; give agentic time estimates only when genuinely helpful or requested.
3. **Fake Recon & Legacy Inertia:** Designing in a vacuum, writing empty filler (*"leaders keep things simple"*), or pulling an outdated "battle-tested" pipeline on a frontier research task. *Fix:* name actual competing systems or current-year experimental methods, what exact idea we take, and what flaw we refuse to copy.
4. **Blindness to Real Failure Modes (or a 2-Screen Risk Matrix):** Either ignoring where the design will break under real load (cache invalidation, races, memory growth, API caps) or writing a bureaucratic risk table. *Fix:* surface **1–3 real architectural gotchas** and eliminate them directly in the design.
5. **RLVR Verification & Critic-Gate Obsession:** Stuffing the plan with critic agents, reviewer teams, approval gates, validation layers, checklists, and mocked test suites nobody asked for. *Fix:* strip unasked watchdogs — verify each step with one live runnable scenario.
6. **Brittle Foundations & 9-Question Interrogations:** Regex logic, hardcoded rules, horizontal code layers (*"Phase 1: types, Phase 2: store"*), and questionnaires over routine choices. *Fix:* vertical working slices, strong defaults (with a 1-line why), and at most **1–2 genuine product forks**.

---

## 1. Anatomy of a Real Engineering Plan

Scale strictly to the task: **small task -> 5–8 tight lines and straight into code**; **major system -> 1–2 clean screens** with zero fluff and zero empty boilerplate sections (drop any section that isn't needed):

1. **Goal & Core Lever (2–3 lines):** what we are building, the exact bottleneck we remove, and the expected payoff (`In theory: Before -> After` in domain-native metrics).
2. **Recon Takeaways (only when relevant, 2–4 lines):** named competitors / cutting-edge methods (or existing repo modules) — the specific trick we adopt and the limitation we leapfrog.
3. **How the Core Works (concrete, zero slogans):** data flow, concrete storage/structures/protocols, state boundaries, and why this design beats alternatives — zero regex hacks, zero 7-layer pipelines, zero analogies.
4. **Build Order (vertical runnable steps):** 3–5 dependency-ordered steps where **each step lands a live runnable slice** + a 1-line live check proving it works with your own eyes.
5. **Real Architectural Gotchas (1–3 items):** where this design could actually bite in production (cache invalidation, races, latency, edge inputs) and how the architecture neutralizes it upfront.
6. **Product Forks (0–2 max, only real strategic choices):** paired with your clear recommended default and a 1-line rationale.

---

## 2. Contrast: Two Kinds of Slop vs a Real Dopamine Plan

> **Fail 1 (corporate spec slop):** "4–6 month roadmap. Phase 1: interfaces, schemas, telemetry. Phase 2: router, regex intent classifier, validator, critic agent. Phase 3: stripped MVP without tools (tools deferred to Phase 2). Phase 4: 80 unit tests and risk matrix. Answer 9 questions before we start..."
>
> **Fail 2 (hollow hype slop):** "Recon across 4 leaders shows simple loops win. Full build in 2 days: Milestone 1 (4h) — tight adaptive core with native tools; Milestone 2 (5h) — smart semantic context compaction; Milestone 3 (4h) — tactile UI with instant undo. In theory: `-65%` cost!" *(Punchy buzzwords, zero buildable mechanics.)*
>
> **Real Dopamine Plan:**
>
> **Goal:** Local coding agent with fast startup and cheap long sessions — eliminate per-turn prompt rebuilds and KV-cache wipes.
>
> **Recon takeaways:** Claude Code and Pi keep one flat tool loop with zero router/classifier layers and freeze the system-prompt prefix per session for cache hits. Their weak spot: once context fills up, trimming from the top or full-thread summarization breaks prefix caching and erases mid-session detail.
>
> **How the core works:**
> - **Frozen prefix + lazy repo map:** build the repo map once at launch and refresh it in the background every 10 minutes — new files created by the agent stop invalidating the open chat's KV-cache.
> - **Mid-thread compaction in SQLite (`WAL`):** store history as a step tree; at 75% context capacity, compress only completed middle tool-output blocks while keeping the system prefix and the latest 4 turns byte-for-byte intact.
> - **Instant undo:** before every file write, store the pre-edit content hash in SQLite — rolling back any turn restores the working tree in one click without `git reset`.
>
> **Build order:**
> 1. Flat tool loop + streaming output + frozen system prefix *(live check: follow-up turn keeps 100% prefix cache hit)*.
> 2. SQLite step store + mid-thread block compaction *(live check on a 40-turn session: cache holds and active task state stays sharp)*.
> 3. Pre-write file snapshots + timeline scrub slider in UI *(live check: 5 edits in a row scrub backward and forward cleanly without losing unsaved work)*.
>
> **Main gotcha:** if the agent edits a rules file embedded inside the system prompt, the prefix still mutates — so rule edits take effect only on a new chat or explicit reload button.
>
> **In theory:** long-session cost **-60%**, follow-up latency **3.2 s -> 0.5 s**.
>
> **One real fork:** store file snapshots as blobs inside SQLite (recommended — single DB file, zero repo clutter) or in a hidden `git` object store?

---

## 3. One-Second Pre-Send Tuning Fork

1. Does every core component specify **concrete mechanics** (data structures, storage, protocol, seam) instead of empty slogans like "smart adaptive core"?
2. Stripped fictional "3–6 months", invented hour stamps, and unnecessary boilerplate sections?
3. If recon was needed, did you name real competitors or cutting-edge methods with concrete takeaways rather than vague filler?
4. Surfaced real architectural gotchas and solved them in the design — zero risk matrices, zero regex crutches, zero unasked critic-gates or checkbox test phases?
5. Could an engineer **open the editor and start building immediately** without asking five follow-up questions about how it actually works?
