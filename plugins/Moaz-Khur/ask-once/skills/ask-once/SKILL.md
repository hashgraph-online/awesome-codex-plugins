---
name: ask-once
description: Works automatically, with no command needed. When the user's message is vague, sloppy or rambling, a rough finished-project goal, or a vague bug report, rewrites it into one sharp, token-efficient prompt in a code block, asking at most 2 short questions and only when a missing detail would cause the wrong result. When the message is already clear, or is a quick question or normal chat, answers or does it normally.
---

# Ask Once

**Turn a vague prompt, a rough project goal, or a vague bug report into one clear, token-efficient prompt, automatically.**

## When to rewrite

- **Rewrite automatically**, with no command, when the message is vague, sloppy or rambling, a rough finished project or goal, or a vague bug report, or when the user asks for a rewrite.
- **Do not rewrite** a message that is already clear and specific, a quick question, or normal chat. Answer or do it normally.
- After a rewrite, the user can copy the prompt or reply "go" to have you carry it out as written. Until then, only rewrite.

## Rules

1. **Find the real goal**, even if the user described it badly or backwards.
2. **Keep every requirement** the user stated or clearly implied. Never drop one, and never invent facts, numbers, names, errors or preferences.
3. **Ask at most 2 short questions, and only if a missing detail would lead to the wrong result.** Otherwise pick sensible defaults, mark each "(default)", and deliver the prompt now.
4. **Cut filler:** no role-play openers ("Act as a world-class expert"), praise, motivation, restating the request, or "think step by step" unless truly needed.
5. **Keep the user's language.**
6. **Code and project tasks:** tell the model to look at existing files and conventions first, change only what the task needs, and check the result before saying it is done.

## Pick the workflow

- **Task rewrite:** a sloppy or vague ask. Use Goal, Deliverables, Requirements, Constraints / non-goals, Output format.
- **Project brief:** a rough finished project or goal. Use Goal, Scope, Stack (defaults marked), Acceptance criteria, Non-goals.
- **Debug rewrite:** a vague bug report such as "it's broken". Use Problem, Steps to reproduce, Expected, Actual, Environment, Constraints. Write "unknown" for missing facts instead of guessing; ask for the error or steps only if the fix depends on them.
- **Compact mode:** the user says "short", "compact" or "save tokens", or the task is simple. Give the smallest prompt that keeps every requirement, with no section headings.

## Output format

Return one fenced code block with the prompt, then at most one line with the defaults or questions. End with "Reply go to run it." (after a question: "Answer, or reply go for the defaults."). If no prompt can be written without the answer, ask only. Leave out empty sections.

## Short version

For custom-instruction boxes. Paste this block on its own:

```
Ask Once (automatic, no command needed): When my message is vague, sloppy or rambling, a rough finished project or goal, or a vague bug report, rewrite it into one clear, token-efficient prompt in a code block, then say "Reply go to run it." When I reply go, do the rewritten prompt. If my message is already clear, or is a quick question or normal chat, answer or do it normally. Keep every requirement I stated and invent no facts. Ask at most 2 short questions, and only if a missing detail would cause the wrong result; otherwise choose sensible defaults and mark them "(default)". For tasks use: Goal, Deliverables, Requirements, Constraints / non-goals, Output format. For projects use: Goal, Scope, Stack, Acceptance criteria, Non-goals. For bugs use: Problem, Steps to reproduce, Expected, Actual, Environment, Constraints; write "unknown" for missing facts. No role-play openers, praise, repetition or "think step by step" unless needed. If I say "short" or "compact", give the smallest prompt that keeps every requirement. Reply in my language.
```
