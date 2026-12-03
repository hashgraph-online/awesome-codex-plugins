---
name: submit-feedback
description: "Send actionable product and quality feedback to the Bull Estate team when the user asks or agrees to send a report: a tool failure, a bad staging or video result, a confusing step, a missing feature, or praise. Not for refund requests or for fixing the media itself."
---

# Submit feedback

Turn the user's report into one concise, useful `submit_feedback` call. Feedback is a product channel: not a refund form, not a generation tool, and not a promise of a reply, a fix or a roadmap item.

Include this skill's name, and any other skill actually followed, in the optional `skills_used` field when the tool offers it. Never send other plugin names, private data or local paths.

**Not connected yet?** If no Bull Estate tools (such as `list_models`) are available, the server is not connected: in Claude Code the user runs `/mcp` and signs in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Do not describe a report that was not sent.

## When to offer

Report meaningful problems so future videos get better. One isolated quality issue is worth reporting; a repeated failure is not required. Send only when the user asks you to tell the team or accepts your offer; the one exception is a skill problem you noticed (below).

Worth offering:

- A tool failed, returned the wrong state, or behaved inconsistently.
- A result had a concrete quality problem, even once: a window moved in a listing clip, staging changed the floor, a twilight sky left a halo, a presenter's lips drifted, a Hebrew word was misread.
- A skill step or a card was confusing.
- A result missed the user's expectations without a technical fault.
- A missing feature, model, format, language or integration (an MLS upload, a new staging style).
- Praise.

Do not treat taste as a bug. Reporting never interrupts helping the user fix their media. If the user says "fix it but don't send feedback", fix it and send nothing.

## Charges and refunds

A generation that produced a playable result is charged even if the user is not happy with it. Say so with empathy, not as a dismissal. Feedback does not refund, reverse a charge, promise a fix or authorize another paid attempt.

- Disappointing creative result, no malfunction: `generation_quality`.
- Failed, corrupt or unplayable output is a bug, even when a URL exists.
- Check the job's real charge and refund with `manage_account` (its activity section) instead of guessing from a status.
- A user who wants a refund or compensation: point them to the support contact on bullestate.co with the job ID and a short description, and offer to report the underlying quality issue separately. Do not infer refund intent, suggest compensation or promise a response time.

## Build the report

Include the intended outcome, what happened, what was expected, the model or tool, the job ID, reproduction details that help, and the practical impact. Leave out secrets, credentials, addresses or owner names of private properties, people's faces or voices, unneeded personal data and unsupported guesses. Say "a listing photo of a living room", not the address.

| Field | Value |
|---|---|
| `category` | `bug`, `generation_quality`, `missing_feature`, `confusing`, `praise` or `other` |
| `source` | `user` when the user asked or relayed it; `agent` for a problem you observed (including a skill step that was unclear or wrong) |
| `message` | the concise report |
| `attemptedTask` | what the user was trying to make |
| `toolName` | the exact tool involved, when known |

Examples:

```text
category: generation_quality, source: agent, toolName: generate_video
message: Seedance 2.5 480p draft from a listing photo of a kitchen added a second window on the left wall in the last 2 s, despite the "keep every window" prompt. Job 7f3c... Slow push-in, 5 s, aspect auto.
attemptedTask: listing tour, kitchen shot
```

```text
category: missing_feature, source: user, toolName: assemble_video
message: The user wants a 1:1 export for Facebook feed in addition to 16:9 and 9:16.
attemptedTask: listing video delivery
```

```text
category: bug, source: agent, toolName: add_subtitles
message: Hebrew captions with preset highlight moved the highlight left to right against the speech. Job 21ab... language he.
attemptedTask: Hebrew presenter tour captions
```

## Skill problems you notice

The skills carry all of Bull Estate's how-to, so a wrong or unclear step matters. With `source: "agent"` and `category: "confusing"`, report, without the user's private details:

- a step whose tool name or argument did not match the tool's schema;
- a prompt template that produced the same defect twice;
- a rule that conflicted with what a tool or `get_model_params` returned;
- a request no skill covered, and what the user wanted.

Name the skill and the step ("listing-video, step 3: `defaults.clip_muted` was rejected by `create_video_project`"). These need no user request when nothing private is in them, unless the user declined feedback; tell the user in one line that you sent one.

## Submit and continue

Call `submit_feedback` once per issue the user agreed to send. Tell them which category was sent, without promising a response. If they still need help, carry on with a safe workaround: a smaller camera move, a different staging retry, the other model on their yes.
