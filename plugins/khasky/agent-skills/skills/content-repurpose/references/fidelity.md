# Fidelity - the evidence model and the checks that keep the source central

Every check here compares against `source/`, the notes, or a count, never against the writer's memory of what the source said. Findings name a rule and quote a span; nothing is scored.

## 1. Evidence notes

`source-notes.md` opens with `Source paragraphs: N`, `Source type`, `Primary subject`, `Thesis`, `Source promise`, `Audience`, `Form sources`, then evidence lines, each with its position `(at pN)` where it comes from the source:

```text
[C1] <claim in the source's own terms> (at pN)
[N1] <number + the exact condition the source attaches> (at pN)
[S1] <scope, hedge, preview status, population, platform> (at pN)
[Q1] "<verbatim quotation>" (at pN)
[E1] <exact product, model or tool spelling>
[V1] <verified current fact>  source: <official URL>  checked: <date>  propagation: core | local | long-only | omit-short
[X1] source said: <stale statement>  current: <verified correction>  source: <URL>  checked: <date>  propagation: ...
[D1] <derived value>  inputs: N1, V2  calculation: <explicit arithmetic>
```

A number without its condition is not reusable. A `[D]` line combines grounded numbers and never invents a measurement. `local` is the default propagation; `core` is reserved for a fact that changes the reader's main decision; exact windows, alias and deprecation history, policy and jurisdiction wording are `long-only` or `omit-short`.

Write `source-notes.md` with the evidence lines defined here: `[C#]` claims, `[N#]` numbers with their conditions, `[S#]` scope and hedges, `[Q#]` quotations, `[E#]` named entities, later `[V#]` verified facts, `[X#]` corrections and `[D#]` derivations, and `[A#]` author lines. An author line is a sentence the author turned well that carries a stance rather than a fact; it may be used in the long form and once more in one other form, never as the closing of two.

## 2. The module map

For explicit project promotion, map only the reader's task, the behavior that helps, its practical consequence, how to start and material limitations. Use the repository to verify each point. Leave unrelated sections out of the map.

Then the module map `[M#]`, which is what keeps the output recognisably the source. For a guide the modules are its real sections and paths, each with a role: `prerequisite` (what must exist before any path works: an account, a key, a runtime version, a plan tier), `primary-path` (at most 2), `secondary-path`, `decision-axis`, `caveat`, `troubleshooting`, `auxiliary-detail`. Each module records its portable takeaway (one sentence that survives in a short post), its medium details, its deep details, its representation in the source (prose, list, steps, code/config, table) and the evidence IDs behind it. For the other source types the modules follow the source's own sections, and the shapes in `references/authored-style.md` section 4. For a project whose repository was read in Phase 0, the modules are the project's own parts: what it is, what it contains, how it works, how it is installed and updated, how a user checks it works, and where it stops.

Where the subject came from is context, never a module: the projects it learned from, the tools that inspired it, the competitors it answers. It gets one sentence in the long form's opening at most, and it stays out of the short form and every title, unless the source is itself a comparison.

```text
[M1] <module name>
role: prerequisite | primary-path | secondary-path | decision-axis | caveat | troubleshooting | auxiliary-detail
portable takeaway: <one sentence that survives the short form>
medium details: <supporting specifics for feeds>
deep details: <raw rates, exact windows, policy wording, alias history, long config>
representation: prose | list | steps | code/config | table | mixed
evidence: C#, N#, S#, Q#, E#
```

At most 2 `primary-path` modules. A `prerequisite` module exists only where the source lists what must be in place first, and in the long form it comes before the first path. The map is structural evidence: a post can be accurate in every sentence and still be unfaithful when it drops most modules for one derived theme. For a guide, module coverage is a first-class check; for the other source types the modules follow the shapes in `authored-style.md` section 4.

## 3. Ledgers

`claims.md`, one row per atomic factual claim per form: `| form | claim | evidence |`. Every factual claim has evidence; framing and opinion need no row; no `UNSUPPORTED` survives; quotations stay verbatim; a volatile claim cannot rest on old source text alone when verification was required.

`coverage.md`, one row per form: `| form | modules present | modules grouped or omitted, with the reason |`. A long form that omits a core module fails whatever the reason; a regular or short form omits deep details by design and keeps the portable takeaways.

## 4. Verification is correction and support, not expansion

Research may validate a claim, update a stale value, name or command, supply the current value a source-requested comparison needs, or settle a caveat that changes usability. It may not discover a new theme and make it the article, add a detailed policy regime to a source that gives a generic warning, add unrelated benchmarks, or build a framework from adjacent documentation. Long-form balance: source-origin facts at least twice the externally added ones, corrections of stale claims exempt. The repository of a `project/repository` source counts as source-origin, since Phase 0 read it as part of the source (`SKILL.md`), and its README, layout and contributing guide supply the long form's modules. A user who asked for more facts lifts the ratio for the forms they named (`SKILL.md` Phase 3), and nothing else: every added fact still substantiates the thesis or one of the source's own reasons, and the thesis stays the lead.

The budget: verify what the source claims, correct what is stale, and add only the minimum external facts a source-requested comparison needs. Do not introduce a theme because official documentation contains it. The repository of a `project/repository` source is not external here: it was read as source in Phase 0, and the budget counts only what lies outside the project. A user who asked for more facts widens that budget for the forms they named: facts that substantiate the thesis and its existing reasons, found in the subject's own primary sources (its repository, its documentation, its history), each one a `[V#]` line like any other. They support the source's modules and never become a module or a lead of their own. A correction repairs the stale statement where it occurs: the correct name goes into every block silently, and the sentence explaining what changed appears once, in the long form. A correction that changes the reader's decision travels to every form that carries the decision, as one sentence.

## 5. Comparison peers

When the source discusses price and names competing providers, resolve the comparison peers once, before any draft, by the rule below, and record each ratio as `[D#]` with one range per peer.

Resolve once, before any draft, and lock for the run:

1. the exact model the source or user names;
2. else the exact family or tier named;
3. else, when only a provider or product brand is named, rung 2 of that provider's current flagship family, counting rungs from the top of its own pricing page (rung 1 premium, rung 2 standard, rung 3 and below small); rung 1 only when the family has two rungs; a tier the source names by name fixes the rung for every family; both peers sit at the same rung; record the page, the ladder and the rung;
4. else omit the peer.

Never the peer: a client's current default model, a premium top rung, a preview, a reasoning-only or specialist model, a product-bound model, or any model chosen because its page was easier to find. When a routine tier and a premium tier are both named, the routine tier is the headline peer and each family's premium rung is an optional extra line in `proof-full`. Up to two provider families. Every ratio: verified API against verified API, like units, input and output distinguished, peak and off-peak distinguished, recorded as `[D]`, one range per peer, rounded to a readable range. A same-provider tier table is supporting detail, never the proof. Changing a peer on one platform is drift.

## 6. Correction locality

A `[X]` correction repairs the stale statement where it occurs. The current correct name goes into every block silently. The sentence explaining the change appears once, in the relevant section of the long form, unless the correction is `core` (it changes the reader's decision), in which case one sentence travels to every form that carries that decision and may carry an `as of <date>` qualifier. A correction repeated across sections, or promoted to its own section without being a source module, is drift.

The same budget binds source-derived deep details: exact clock windows, jurisdiction and storage wording, retired names, long diagnostic sequences appear in the long form only, inside their module, and so does a workload cost example.

## 7. Commands

Publish a command only if it appears in the source and remains valid, or was corrected or confirmed by current official documentation. Never infer a variable name or flag from a similar tool, and never add a launch line, a variable or a step to a block because it seems implied: a setup block is the source's lines and nothing else. A remote script URL may appear in a code block when the official source documents it; it is never a frontmatter link. The minimal setup block per primary path is identical in every form that shows it.

Where the source shows what a command prints, or how the reader confirms a step worked, that output or check stays beside the command in the long form, as the source shows it. An output the source does not show is never written, and a run of the command in this session never supplies one.

Some commands stay verbatim and still need a sentence: a remote script piped to a shell, a switch that turns off certificate or signature checks, permissions opened wide (`chmod 777`), a credential passed on the command line. The long form adds one sentence beside such a command saying what it does, and the safer step where the source or the official page names one. A credential-shaped value (a token, a key, a password that looks real) never reaches a post: it becomes a placeholder, and the report names the change. The same holds for anything private the source or the working context carries: internal hostnames and IPs, account IDs, env values, file paths that expose a user or machine name, and the names of clients, colleagues or internal projects. A command or example is generalized with obvious placeholders (`<TOKEN>`, `example.com`, `/path/to/project`), and the report lists each change.

## 8. Personal framing

Voice is not evidence. Allowed without a ledger row: `I would use`, `I like the separation between`, `for me the useful part is`, `I have been looking at X as Y`. Not allowed without source or user evidence: `I tested`, `we deployed`, `it saved us`, `it caught`. A personal frame that carries a measurable outcome needs a row.

## 9. Title drift

A title fails when it no longer names the primary subject or turns a practical guide into a generic essay. Cold test: could this title be reused unchanged for ten unrelated tools? Then it is too abstract.

## 10. Clean run

By default ignore runtime memory, previous posts and previous briefs; derive type, modules and anchors from the supplied source; verify normally; ask the six interview questions. Stability across reruns comes from the classification, the module map, the anchors and the shapes, never from replaying prior prose.

## 11. Drift after editing

After any wording fix re-check numbers, model and tool names, negations, peers, commands, module coverage and the caveat against the copy taken before the fix. A shorter version may omit detail; it may not change a claim.

## 12. Finding format

```text
form:
span:
rule:
verdict: FIX | REWRITE
```

`REWRITE` for source-promise drift, major module loss in the long form, an unsupported current claim, wrong voice, or the wrong source type's structure. `FIX` for local wording or format. An anchor defect is fixed in `anchors.md` and every form that carries it is rebuilt.
