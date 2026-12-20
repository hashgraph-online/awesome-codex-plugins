---
name: pragmatic-idea-assess
description: This skill should be used when the user asks "is this idea worth building", "should we build X", "assess this idea", "go or no-go on X", "evaluate this idea before we spec it", "is it worth doing", or has a raw idea whose problem, value, or fit is not yet established and wants an evidence-based verdict before any spec exists. Not for creating a spec or planning an initiative → `pragmatic-spec-create` / `pragmatic-initiative-create`.
argument-hint: "[--product] [idea]"
---

# pragmatic-idea-assess

Judge a raw idea against the repository's own facts and the user's answers, and record a go / needs-clarification / kill recommendation — without writing any spec, arch spec, or code.

## Purpose

Produce `docs/ideas/<idea-slug>.md`: the idea in the user's words, the problem and value as the user stated them, what the repository already says about it, the alternatives considered, the feasibility facts found, a short premortem, and a verdict with its next step. The verdict is a recommendation with sources; **the user decides.** This skill hands nothing off automatically.

## When This Skill Applies

Use when the question is whether something should be built at all — its problem, value, or fit is not yet established.

**Do not use when:**
- The user asks to create a spec for a feature they have already decided on → `pragmatic-spec-create`.
- The user asks to plan or break down a large effort → `pragmatic-initiative-create`.
- The user asks about how existing code works, or asks to build something already specified → answer directly, or `pragmatic-spec-build`.

**Product lens.** Off by default. On when the args contain `--product`, or the user explicitly asks for a product or market evaluation. It adds target users/consumers and success metrics to the value round, and one `fact-finder` alternatives survey. The verdict scale does not change; the lens only gives value more evidence.

## How to Assess an Idea

### Step 0 — Language and Constitution

Infer the document language as `pragmatic-spec-create` Step 0 does (detect the user's message language; fall back to existing documents under `docs/`; ask only if still ambiguous) and use it for the whole document.

Check whether `docs/constitution.md` exists. If it does, load it. If it does not, the constitution signals are N/A — do not stop and do not offer to create one here.

### Step 1 — Check for Existing Assessment

Determine the `<idea-slug>` from the user's message and check whether `docs/ideas/<idea-slug>.md` already exists.

If it exists:
> "An assessment already exists at `docs/ideas/<idea-slug>.md`. This skill will **replace** it. Did you mean to continue to the next step it recorded instead?
>
> I will only continue if you explicitly confirm you want to replace the existing assessment."

**STOP. Do not proceed until the user explicitly confirms they want to replace it.**

### Step 2 — Premise Check

Read `../pragmatic-spec-create/references/premise-check.md` and apply its `## Signals` to the idea, searching `docs/specs/`, `docs/initiatives/`, `docs/ideas/`, the constitution, and the code. It asks nothing while gathering facts.

**Do not ask its reconsider question here.** The user has not asked to build anything yet, so "proceed anyway / change course / stop" does not apply. Instead:

- Show every finding with its source, and carry them into Step 6 as evidence for the verdict. An "already solved" finding is the strongest evidence this skill can find: name the document or file.
- If no signal fired, print the reference's go line verbatim: "Premise check: nothing in the repo or constitution argues against this."
- If the only finding is a solution without a problem, the problem question (Step 3, Q1) becomes the first question asked.

### Step 3 — Problem and Value

One `AskUserQuestion` round. These questions are mandatory and the answers are the user's — never filled in from research:

1. What problem does this solve, and who feels it?
2. How is it handled today?
3. What happens if nothing is done?

Under the product lens, the same round also asks one more question combining who the target users or consumers are and what success metrics would show it worked (name them "success metrics" in the question), so the round stays at 4 questions or fewer. Without the product lens, ask no market, competitor, or success-metric questions, and do not mention or offer them as optional extras in what you show — the lens is the user's to turn on.

Mark a recommended answer with `➡️` only where a source supports it (constitution, then related documents, then a codebase pattern, then a stated pragmatic default); a question about the user's own pain has no recommendation.

**STOP. Do not proceed to Step 4 until the round is answered.**

### Step 4 — Alternatives

Under the product lens, dispatch the `alternatives survey` of Step 5 now and use its entries (with sources) in "reuse or buy". From facts found in Step 2 and the answers in Step 3, propose at least:

- **Do nothing** — what the answer to "what happens if nothing is done" implies.
- **Reuse or buy** something existing — code, a library, or a service already in the stack (cite where).
- **A smaller version** — the narrowest slice that would still address the stated problem.

The user can add or discard alternatives; they are confirmed in Step 6's question, not asked separately here. Record who discarded what.

### Step 5 — Feasibility and Premortem

Dispatch `fact-finder` **once** with question type `fact`: "What compliance requirements, known pitfalls, and constraints are relevant to `<the idea>`?" Under the product lens, the `alternatives survey` (which existing products, libraries or services already address the idea) was already dispatched before Step 4; reuse its result. Use only what comes back with its sources; keep "vendor claim" labels. Without a subagent tool, search from the main session, or leave `[TODO: verify]`.

Then write a short premortem: assume this shipped and failed — the three most likely reasons, each tied to a fact above or marked "conjecture".

### Step 6 — Verdict

Ask ONE `AskUserQuestion` presenting the recommended verdict (`➡️`, with its sources) and the alternatives from Step 4 (keep / discard each). **STOP. Do not proceed to Step 7 until it is answered.** The user decides.

- **go** — the problem is real and nothing found argues against it. Next step: `pragmatic-spec-create` for a single cohesive feature; `pragmatic-initiative-create` when the idea splits into several independently shippable features (apply the split-into-features test `pragmatic-spec-create` Step 2.5 uses); `pragmatic-arch-spec-create` when no arch spec covers a new component.
- **needs-clarification** — something that decides the outcome is unanswered. Next step: list the open questions and the owner if known.
- **kill** — nothing new is built from this. Record the reason. When the cause is "already solved", name the existing document and its continuation (e.g. build it, or `pragmatic-spec-update`; a change spec via `pragmatic-spec-create` when that spec is `Delivered`) instead.

Never recommend `kill` without a sourced fact or a user answer behind it. A premise-check finding is a fact; an unanswered question is not — that is `needs-clarification`.

### Step 7 — Write and Summarize

Only after Step 6's answer, create `docs/ideas/<idea-slug>.md` from `references/template.md`. Fill `Leads to:` for `go` with the slug(s) of the spec, initiative or arch spec the verdict points to; use `—` otherwise. Include the `## Product` section only when the product lens ran. Record each decision the user made in `## Clarifications` as `Q → A (accepted recommendation: <source> | user decision)`.

Then summarize: the file path, the verdict and its main evidence, and the next step. Offer the next skill, and invoke it only if the user confirms, passing the slug recorded in `Leads to:` so the names do not drift.

## Output Location

`docs/ideas/<idea-slug>.md` — create `docs/ideas/` if it does not exist.

## Additional Resources

- **`references/template.md`** — Idea document template.
- **`../pragmatic-spec-create/references/premise-check.md`** — the signals applied in Step 2.
