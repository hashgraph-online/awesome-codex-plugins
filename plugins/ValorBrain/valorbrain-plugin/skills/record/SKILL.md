---
name: record
description: Save a decision, a dated fact or a lesson so that the next person or agent finds it. Use when the user decides something (a price, a date, an owner, a rule, a yes or a no), asks to remember or write something down, or says that what memory has is out of date.
---

# Record

Save little, and save it so that a stranger can use it.

## What goes where

A decision has two halves:

- **The value** goes to `upsert_keyed_fact`: a stable key such as `pricing.pro_plan.monthly`, the value, and `as_of` with the day it became true. The next change uses the same key, and the old value stays in the history. `action: "check"` shows similar keys and writes nothing.
- **The reasoning** goes to `memory_store` with `type: "decision"`: what was decided, who decided it, why, and what was turned down. Name the key in the text.

Something learned the hard way goes to `memory_store` with `type: "lesson"`: what happened, the cause, and what to do next time.

## Before you save

- Save what the user asked for or clearly decided. A plan you proposed is not a decision until they agree.
- Leave out passwords, tokens, whole conversations and personal data the team does not need.
- Everyone in the workspace can read an entry. Use `visibility: "private"` when it is for this user only.
- If the user corrects a fact, write the new value under the same key. Do not save a second entry that contradicts the first.

## After you save

Tell the user in one line what was saved and its reference. If the call failed, say so and keep the text in the answer, so nothing is lost.

## If the tools are missing

This skill uses the ValorBrain MCP server. Tell the user to add `https://mcpbrain.valor.digital/mcp?profile=team` to their client and sign in, then continue. Do not keep the memory in a local file instead.
