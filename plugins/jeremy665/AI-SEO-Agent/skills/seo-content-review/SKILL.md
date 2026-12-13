---
name: seo-content-review
description: "Review a draft article before it ships: flag and rewrite common AI tells (em dashes, stock openers, 'not just X but Y', empty transitions, repetition), mark unsupported or likely fabricated claims, check search-intent match, structure and keyword stuffing, and return a cleaned draft with an AI-tell verdict. Use when the user asks to review, edit, fact-check or de-AI a blog post or SEO article."
license: MIT
---

# SEO content review

Catch AI tells, unsupported claims and keyword stuffing in a draft before it ships. Free, no key, no account. This skill never calls The SEO Agent's servers or any paid API.

Given a draft (pasted in, or a `.md` file), review it on these axes and return a marked-up version plus a short verdict.

## 1. AI-tell scan

Flag and rewrite each instance:

- **Em dashes.** Replace every one with a period, comma, colon or parentheses.
- **Stock openers**: "In today's fast-paced world", "In the ever-evolving landscape", "Imagine a world where".
- **"Not just X but Y"** constructions.
- **Empty transitions**: "moreover", "furthermore", "in conclusion", "it is worth noting that".
- **Repetition**: the same keyword or phrase three or more times in one paragraph.
- **Stitched-in short quotes** used as filler rather than evidence.

Give the draft an AI-tell verdict: human, mixed, ai-heavy or fully-ai, with the specific evidence behind it.

## 2. Fact and claim check

- Find every factual claim, statistic and named source.
- Mark anything unsupported, vague ("studies show") or likely fabricated.
- Suggest a specific source that can be named, or a rewrite that drops the claim.

## 3. Intent and structure check

- Does the article match what the target keyword's searcher wants (comparison, how-to or explainer)?
- Is there a real intro hook, scannable H2s, and at least one concrete example or list?
- Is the keyword used naturally, not stuffed?

## 4. Output

Return the cleaned draft, a bullet list of what you changed and why, and the AI-tell verdict.

## Optional hosted MCP connector

This review workflow runs locally with no account or API key required. Users who already have a workspace on The SEO Agent can connect via the hosted MCP server (`https://www.theseoagent.ai/mcp`).

## Guardrails

- Never use em dashes, including in your own notes back to the user.
- Be specific about what you flag. Quote the offending text.
