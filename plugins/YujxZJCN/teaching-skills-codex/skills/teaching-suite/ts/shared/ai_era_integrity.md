# AI-Era Assessment Integrity

Shared reference used by `assessment-architect`'s integrity audit, `course-designer`'s
policy advisor, `lab-forge`, and the Quality Gate (Q1–Q4). Premise: generative AI and
coding agents are permanently part of the environment students work in. Integrity strategy
is therefore a *design* problem, not a *detection* problem.

## Ground truths the suite designs against

1. **Detection is unreliable.** AI-text detectors produce false positives at rates that
   make individual accusations indefensible, and are biased against non-native English
   writers (Liang et al., 2023). No artifact in this suite may rely on a detector as its
   integrity mechanism (Quality Gate Q4), nor cite detector scores in misconduct cases
   (`ts/student-mentor/agents/integrity_case_agent.md`).
2. **Bans without structure don't hold.** A "no AI" policy on an unsupervised take-home
   essay or coding project is unenforceable; pretending otherwise penalizes only honest
   students.
3. **AI competence is also a learning outcome.** In most disciplines, graduates will use
   these tools professionally. Some assignments should teach disciplined use, verification,
   and critique rather than prohibit tools outright.

## Policy Tier Models

Every assessment declares an explicit AI policy tier in `assessment_plan[].ai_tier` and
the syllabus states per-tier rationales — students respect rules whose purpose is clear.

### Default: Three-Tier Model (`P` / `D` / `O`)

| Tier | Label | Meaning | Typical use |
|------|-------|---------|-------------|
| `P` | Prohibited | No generative AI; assessment measures unaided capability | In-class exams, oral defenses, supervised lab checks |
| `D` | Permitted with disclosure | AI use allowed; student appends `ai_declaration_template.md` (tool, prompts, verification, changes) | Essays, projects, problem sets with reflection |
| `O` | Open | AI use expected; assessment evaluates judgment, verification, and what the student adds beyond the tool | AI-collaboration assignments, professional-practice simulations |

### Optional Granular Model: Five-Level AI Assessment Scale (`L1`–`L5`)

For departments or courses that distinguish planning/editing from co-creation (adapted from
the Perkins et al., 2024 AI Assessment Scale):

| Level | Maps to 3-Tier | Label | Permitted AI Role |
|-------|----------------|-------|-------------------|
| `L1` | `P` | No AI | Unaided work under supervised or structured conditions |
| `L2` | `D` | AI-Assisted Idea Generation & Structuring | Brainstorming, outlining, concept clarification only — no AI prose/code in submission; disclosed |
| `L3` | `D` | AI-Assisted Editing & Feedback | Grammar/clarity polish, debugging hints, formatting checks on student-authored drafts; disclosed |
| `L4` | `D` / `O` | AI-Assisted Task Completion with Human Critique | Co-drafting or code generation permitted; student explicitly verifies, critiques, and owns every claim/line |
| `L5` | `O` | Full AI Integration | Full tool/agent workflow expected; graded on problem framing, validation rigor, and synthesis |

Use `ts/assessment-architect/templates/ai_declaration_template.md` for `D` / `L2`–`L4`
disclosures so every student reports tool usage in a consistent, non-punitive format.

## Resilience patterns (what the integrity audit looks for)

Ordered roughly by strength:

1. **Supervised components** — in-class exams, oral defenses, live demos, whiteboard
   problem-solving. The anchor: at least some grade weight measures the student directly.
2. **Process evidence** — staged drafts with feedback responses, version history, lab
   notebooks, annotated bibliographies built across weeks. AI can fake a product far more
   easily than a coherent process trail.
3. **Personalized inputs** — each student analyzes their own seeded dataset (`lab-forge`),
   interviews their own subject, or critiques a uniquely assigned source.
4. **Class-context coupling** — assignments referencing this semester's discussions, a
   guest lecture, or in-session lab results.
5. **Sampled 5-minute oral verification (large-class viva protocol)** — announced in the
   syllabus as a routine completion check (never an accusation):
   - Randomly select 10–15% of submissions per major deliverable (or rotate across terms
     so every student does one 5-min check per semester).
   - Ask 3 standardized questions directly from the student's own artifact:
     (1) *"Walk me through why you chose X over Y in section/function Z."*
     (2) *"If input/assumption W changed to W', what changes in your output?"*
     (3) *"Point to one limitation or dead end you hit while building this."*
   - Grade pass/follow-up against an announced rubric: fluent ownership confirms credit;
     inability to explain one's own work triggers a structured follow-up conversation or
     institutional process routing (`student-mentor` `integrity-case`), never an on-the-spot
     accusation.
6. **Coding-Agent era lab verification (`lab-forge` STEM assignments)** — modern coding
   agents can generate entire passing repositories in minutes. Counter with:
   - **Git commit cadence & milestone diffs**: require staged commits across lab phases
     (starter → prototype → debugged final) and inspect commit history as process evidence,
     NOT as an automated cheating detector.
   - **Live modification / counterfactual check**: a short in-lab or 5-min oral extension
     asking the student to modify one constraint or trace one edge case without agents.
   - **Hidden specification & diagnostic reasoning**: pair autograded correctness with a
     short explanation of failure modes, invariants, or complexity tradeoffs on the
     student's unique dataset.
7. **AI-aware tasks** — give students an AI-generated answer containing subtle flaws and
   grade the critique; require disclosure appendices and grade verification quality.

## The audit procedure (`assessment-architect` `integrity-check` mode; pipeline Stage 3)

For each assessment in the plan:

1. Classify vulnerability: could a current frontier model / coding agent complete this to
   a passing standard with ≤3 prompts and no course context? (honest estimate: high / medium / low)
2. Record the tier the professor intends (`P`/`D`/`O` or `L1`–`L5`) in `assessment_plan[].ai_tier`.
3. Check coherence: a Tier-P / L1 take-home with high vulnerability is incoherent — flag it
   with redesign options drawn from the patterns above; a Tier-O / L5 assignment needs
   grading criteria that reward human judgment and verification — flag if missing.
4. Set `ai_resilience: reviewed` (coherent as-is) or propose changes; after the professor
   accepts changes, set `redesigned`.
5. Never inflate: if an assessment stays vulnerable and the professor accepts the risk
   (legitimate for low-stakes work), record `reviewed` with an accepted-risk note —
   that is an honest outcome, not a failure.

## Tone rules

- Frame integrity design to students as fairness and learning protection, not policing.
- The audit reports to the professor in plain risk language; it never drafts accusatory
  policy text. Sanction policy is the institution's domain — link to it, don't invent it.
