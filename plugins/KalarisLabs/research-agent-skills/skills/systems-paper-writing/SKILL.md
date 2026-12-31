---
name: systems-paper-writing
description: Plan, draft and check a systems paper (OSDI, SOSP, NSDI, ASPLOS, EuroSys) with page budgets per section, paragraph-level blueprints, writing patterns, an evaluation structure and a pre-submission checklist, using only the authors' own measurements and venue limits read from references/facts.yaml. Use when the user says "OSDI paper", "SOSP paper", "NSDI submission", "ASPLOS paper", "EuroSys", "systems paper intro", "design section", "evaluation section for a systems paper", "page budget", or "systems reviewers". Not for ML venues; use ml-paper-writing instead. Not for HCI; use hci-paper-writing. Not for citation checking; use citation-verification.
license: MIT
compatibility: Python 3.9+ standard library for checks; LaTeX for templates. Venue rules checked 2026-12-22; deadlines are never stored and must be read from the current call.
metadata:
  version: '2.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: systems papers, OSDI, SOSP, NSDI, ASPLOS, EuroSys, page budget, evaluation, blueprint, LaTeX
---

# Systems Paper Writing: Paragraph-Level Structural Blueprint

Fine-grained structural guidance for writing **10–12 page systems papers** targeting top systems venues: OSDI, SOSP, ASPLOS, NSDI, and EuroSys. This skill provides page allocation per section, paragraph-level blueprints, and writing patterns distilled from authoritative guides and best-paper analysis.

## When to use / when not

- Use to plan page allocation and paragraph structure of a systems paper, and to draft or check the introduction, motivation, design and evaluation sections from the authors' data.
- Use `ml-paper-writing` for NeurIPS, ICML, ICLR, ACL or AAAI papers and their checklists.
- Use `hci-paper-writing` for CHI-style venues.
- Use `citation-verification` for the bibliography and `scientific-writing` for the evidence ledger.
- Use `rebuttal-and-response-to-reviewers` once reviews arrive.

----------|---------------|------------------------------|
| Structuring a 12-page OSDI/SOSP paper | ✅ | |
| Page budget and paragraph planning | ✅ | |
| Systems-specific evaluation structure | ✅ | |
| General ML paper writing philosophy | | ✅ |
| Citation verification workflow | | ✅ |
| LaTeX templates and formatting | | ✅ |
| NeurIPS/ICML/ICLR paper structure | | ✅ |

**Boundary**: ml-paper-writing provides general writing philosophy, multi-venue templates, and citation verification. This skill focuses exclusively on **paragraph-level structural blueprints** for systems conferences.

---

## Authoritative Sources

This blueprint synthesizes guidance from established systems researchers:

1. **Levin & Redell** — "How (and How Not) to Write a Good Systems Paper" (SOSP'83 PC Chairs, USENIX/ACM SIGOPS)
2. **Irene Zhang** (MSR/UW) — "Hints on how to write an SOSP paper" (SOSP/OSDI PC)
3. **Gernot Heiser** (UNSW, seL4) — Style Guide + Paper Writing Talk
4. **Timothy Roscoe** (ETH Zürich) — "Writing reviews for systems conferences"
5. **Mike Dahlin** (UT Austin/Google) — "Giving a Conference Talk"
6. **Yi Ding** — "How to write good systems papers?"
7. **hzwer & DingXiaoH** — WritingAIPaper (GitHub 1.3k+ stars)

Full citations and URLs: see [references/section-blueprints.md](references/section-blueprints.md).

---

## 12-Page Systems Paper Blueprint

### Overview: Page Allocation

| Section | Pages | Purpose |
|---------|-------|---------|
| Abstract | ~0.25 | 150–250 words, 5-sentence structure |
| S1 Introduction | 1.5–2 | Problem → Gap → Insight → Contributions |
| S2 Background & Motivation | 1–1.5 | Terms + Production observations |
| S3 Design | 3–4 | Architecture + Module details + Alternatives |
| S4 Implementation | 0.5–1 | Prototype details, LOC, key engineering |
| S5 Evaluation | 3–4 | Setup + End-to-end + Microbenchmarks + Scalability |
| S6 Related Work | 1 | Grouped by methodology, explicit comparison |
| S7 Conclusion | 0.5 | 3-sentence summary |
| **Total** | **~12** | Scale the allocation to the limit in `facts.yaml` (12 content pages at OSDI, NSDI, SOSP and EuroSys; 11 at ASPLOS, checked 2026-12-22). References are outside the limit; appendices are not content. Re-check the limit at the current call. |

### Abstract (150–250 words, 5 sentences)

```text
Sentence 1: Problem context and importance
Sentence 2: Gap in existing approaches
Sentence 3: Key insight or thesis ("X is better for Y in environment Z")
Sentence 4: Summary of approach and key results
Sentence 5: Broader impact or availability
```

**Source**: Levin & Redell — "Can you state the new idea concisely? Use them in the abstract." Irene Zhang — "The abstract is harder to write because you cannot use terms or concepts you introduced in the paper."

### S1 Introduction (1.5–2 pages)

**Paragraph structure**:

1. **Problem statement** (~0.5 page) — Establish the domain and why it matters. Use concrete numbers (cluster sizes, workload statistics, latency requirements).
2. **Gap analysis** (~0.5 page) — Enumerate specific gaps G1–Gn in existing systems. Each gap is one sentence with evidence.
3. **Key insight** (1 paragraph) — The thesis statement: "X is better for applications Y running in environment Z." (Irene Zhang formula)
4. **Contributions** (~0.5 page) — Numbered list of 3–5 concrete contributions. Each contribution is testable and maps to a section.

**Writing pattern**: hzwer Move 1 (Establish territory) → Move 2 (Find niche) → Move 3 (Occupy niche).

**Source**: Irene Zhang — "clearly state your target environment (Z) and application (Y)" + "clearly state why previous systems do not meet the needs"; Levin & Redell — "What exactly is the problem being solved?"

### S2 Background & Motivation (1–1.5 pages)

**Paragraph structure**:

1. **Technical background** (~0.5 page) — Define terms and systems the reader needs. Follow Gernot Heiser's "define-before-use" principle.
2. **Production observations** (~0.5–1 page) — Present Observation 1, 2, 3 from real data or measurements. Each observation leads to a design insight.

**Source**: Irene Zhang — "clearly motivate Y and Z. Why is application Y important?"; Gernot Heiser — "define-before-use."

### S3 Design (3–4 pages)

**Paragraph structure**:

1. **System architecture overview** (~0.5 page) — Architecture diagram first (Yi Ding: "draw a picture first"). One-paragraph walkthrough of major components and data flow.
2. **Module-by-module design** (~2–2.5 pages) — Each subsection: what the module does, the design choice made, alternatives considered, and why this choice wins.
3. **Design alternatives and trade-offs** (~0.5–1 page) — For each major decision, explicitly discuss what was not chosen and why.

**Source**: Irene Zhang — "Every design choice made in X should be discussed with alternatives and the reasons for the choice"; Levin & Redell — "What were the alternatives considered at various points, and why were the choices made?"

### S4 Implementation (0.5–1 page)

1. **Prototype description** — Language, framework, LOC, integration with existing systems.
2. **Key engineering decisions** — Non-obvious implementation choices worth documenting.

**Source**: Levin & Redell — "Does the paper describe something that has actually been implemented?"; Irene Zhang — "explain how you constructed a prototype to test your hypothesis."

### S5 Evaluation (3–4 pages)

**Paragraph structure**:

1. **Experimental setup** (~0.5 page) — Hardware, baselines, workloads, metrics. Enough detail to reproduce.
2. **End-to-end comparison** (~1–1.5 pages) — X vs baselines for application Y on environment Z. Main performance results.
3. **Microbenchmarks / Ablation** (~1–1.5 pages) — Isolate each design decision's contribution. Ablation experiments decompose the gains.
4. **Scalability** (~0.5 page) — Show behavior as problem size, cluster size, or load increases.

**Critical rule** (Irene Zhang): State every experimental conclusion **three times**:
- Section opening: hypothesis ("We expect X to outperform Y because...")
- Section closing: conclusion ("Results show X outperforms Y by Z%")
- Figure caption: evidence ("Figure N shows X achieves Z% better throughput than Y")

**Two experiment types**:
- Type 1: X vs baselines for Y on Z (end-to-end comparison)
- Type 2: Ablation — remove each design component to measure its individual impact

### S6 Related Work (1 page)

- Group by **methodology or approach**, not by individual papers.
- For each group: what they do, what limitation remains, how your work differs.
- Use a comparison table when comparing 4+ systems on specific dimensions.

**Source**: Levin & Redell — "Are comparisons with previous work clear and explicit?"; Irene Zhang — use comparison tables.

### S7 Conclusion (0.5 page)

Three sentences (Irene Zhang formula):
1. The hypothesis / problem addressed
2. The solution approach
3. The key result

---

## Writing Patterns

Four reusable patterns for structuring systems papers. See [references/writing-patterns.md](references/writing-patterns.md) for detailed examples.

### Pattern 1: Gap Analysis (Lucid, ASPLOS'23)
Enumerate gaps G1–Gn in Introduction → map to answers A1–An in Design. Creates a clear contract with the reader.

### Pattern 2: Observation-Driven (GFS, arXiv 2025)
Present production observations (O1–O3) in Motivation → derive design insights → build system around insights. Effective when you have real workload data.

### Pattern 3: Contribution List (Blox, EuroSys'24; Sia, SOSP'23)
Numbered contributions in Introduction, each mapping to a section. Readers (and reviewers) can track claims through the paper.

### Pattern 4: Thesis Formula (Irene Zhang)
Structure the entire paper around: "X is better for applications Y running in environment Z." Introduction states it, Design explains how, Evaluation proves it.

---

## Conference differences

Limits, tracks, review phases and AI policies change every cycle and are kept, with sources and
check dates, in [references/facts.yaml](references/facts.yaml). Do not copy numbers from
this file or from memory. Four differences worth knowing when planning: NSDI prescreens the
Introduction (at most 3 pages); ASPLOS runs a rapid review of the first two pages; OSDI and NSDI
have operational-systems tracks with their own anonymization rules; NSDI forbids substantively
AI-written papers. Open the current call to confirm each.

---

## Writing Philosophy

### Manage Reader State (Gernot Heiser)
Treat the reader's cognitive load like an OS managing process state. Never introduce a concept without context. Never reference something defined later without a forward pointer.

### Six-Dimensional Quality (Levin & Redell)
Self-check against: **Original Ideas**, **Reality** (is it built?), **Lessons** (what did you learn?), **Choices** (alternatives discussed?), **Context** (related work fair?), **Presentation** (clear writing?).

### Page-One Figure (hzwer)
Include a figure on the first page that captures the core idea. Reviewers form first impressions from the title, abstract, and page-one figure.

---

## Intake

| Input | Why | If missing |
|---|---|---|
| Venue, year, track, cycle | Limits and policies differ | Ask; never assume |
| System description, design notes | Design section content | Ask |
| Measurements: traces, logs, benchmark scripts, hardware, baselines | Every number in the evaluation | Stop; write `[INPUT NEEDED: result]`, never a number |
| Production observations (if any) | Motivation section | Ask; do not invent observations |
| AI-tool use in research or writing | Venue AI policy | Ask the authors; do not decide for them |

## Rules

- MUST take every number, trace, deployment claim and baseline setting from the authors' files. NEVER fabricate production observations, traces, deployment experience or results.
- MUST NOT copy paragraph-level text from reference papers; the blueprint gives structure only. Cite inspirations.
- MUST check the venue's AI policy before drafting prose; where it restricts AI-written text (see `nsdi27.ai_policy`), limit the agent to planning, structure and copy-editing the authors' own text.
- Do not state page limits, track rules, deadlines or AI policies from memory; read `references/facts.yaml` and open the call. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
- NEVER write a citation from memory; use the `citation-verification` skill. Mark gaps `[CITATION NEEDED]`.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Page limit and exclusions | The current CFP | Open `source` | `osdi27.length`, `nsdi27.length`, `asplos27.length`, `sosp2026.length`, `eurosys27.length_and_ai` |
| Tracks and prescreening | Same | Open | `osdi27.tracks`, `nsdi27.prescreen_and_tracks`, `asplos27.rapid_review` |
| AI policy | Same | Open | `nsdi27.ai_policy`, `eurosys27.length_and_ai` |
| Deadlines | The CFP | Read there; they are not stored | none |
| A venue or year not listed (SOSP 2027, OSDI 2028...) | Its call | Open, or write `[UNVERIFIED: call not published]` | none |

## Procedure

1. **Fix the target.** Ask venue, year, track. For each fact above whose `expires` date has passed, open the source and compare. Write `limits.json` (`{"content_pages": N, "source": URL, "checked": date}`). Done when each limit has a URL.
2. **State the thesis** "X is better for applications Y in environment Z" with the authors; wait for approval.
3. **Collect results** into `results/` with the scripts that produced them. Every evaluation claim maps to a file. Done when no planned figure lacks a source.
4. **Pick a pattern** from `references/writing-patterns.md` and read `references/section-blueprints.md` for each section before drafting it.
5. **Draft section by section** using the page allocation; show each for approval. Put a figure on page one.
6. **Run the checklist** in `references/checklist.md`; tick only what you verified in the draft.
7. **Citations.** `citation-verification` skill's `verify_citations.py references.bib` has no `mismatch` or `not-found`.
8. **Length.** Compile; run the `venue-templates` skill's `validate_format.py --file paper.pdf --max-pages <N> --source-url <CFP URL>`. Exit 0 required (N from `limits.json`).
9. **Report** per the Output contract.

## Verification gate

Step 7 clean, step 8 exits 0 with the limit from the current call, every number traces to `results/`, the AI policy was checked, the thesis was approved. Max 2 fix-and-rerun loops, then report what fails.

## Output contract

```
Venue/year/track: <...> (rules from <URL>, checked <date>)
Thesis (approved: yes/no): <sentence>
Gates: citations <n verified/n>; length <exit code>; checklist <items verified/total>
Claims: | claim | source file | status verified/unverified/missing |
AI policy: <rule, source, authors' statement|missing>
Not checked: technical correctness, fairness of baselines, artifact readiness, anonymization of links and supplements
```

## Stop and escalate

| Situation | Action |
|---|---|
| Evaluation numbers missing or contradict the thesis | Stop drafting evaluation; list the conflicts |
| The venue forbids substantively AI-written text | Restrict to planning, structure and copy-editing; tell the authors |
| Call for the target year not published | `[UNVERIFIED: call not published]`; do not reuse last year's limit |
| Deployment or production claims have no data | Remove them; ask for traces or logs |
| Paper cannot meet the page limit after cuts | Report remaining overage; propose moving material to an appendix only if the venue allows it |

## Worked example

User: "Plan our OSDI '27 paper." Open the OSDI '27 call: 12 pages, two tracks; record in `limits.json`. Thesis approved. `results/` has throughput and latency CSVs but no scalability data -> the Scalability subsection is `[INPUT NEEDED: scalability run]`. Compiled PDF is 13 pages -> `validate_format.py` exit 1 -> cut the related work, rerun -> exit 0.

Case with no answer: "What is the SOSP 2027 page limit?" The call is not published -> `[UNVERIFIED: SOSP 2027 call not published on 2026-12-22]`; last known value labelled as the 2026 rule.

## Known traps

- Deadlines in older versions of this skill went stale within one cycle; none are stored now (2026-12-22).
- A 12-page USENIX limit counts footnotes, figures and tables; ACM venues may count differently (ASPLOS 11 pages). Do not transfer a limit between venues.
- The bundled `templates/` folders are named for past years; use the style files from the current call.
- Appendices are not a place for content the paper needs; NSDI and ASPLOS require the paper to stand alone.

## Related skills

| Skill | Switch when |
|---|---|
| `ml-paper-writing` | NeurIPS, ICML, ICLR, ACL, AAAI |
| `hci-paper-writing` | CHI, CSCW, UIST |
| `citation-verification` | Bibliography verification |
| `scientific-writing` | Evidence ledger and consistency |
| `rebuttal-and-response-to-reviewers` | After reviews |

## References

- [references/section-blueprints.md](references/section-blueprints.md): per-section paragraph templates with source quotes.
- [references/writing-patterns.md](references/writing-patterns.md): four writing patterns.
- [references/checklist.md](references/checklist.md): pre-submission checklist.
- [references/reviewer-guidelines.md](references/reviewer-guidelines.md): how systems reviewers assess papers.
- [references/systems-conferences.md](references/systems-conferences.md): venue overview and format-conversion guides (rules and dates are in `facts.yaml`).
- `templates/`: LaTeX folders named for past years (osdi2026, nsdi2027, asplos2027, sosp2026); not current unless the year matches the call.
