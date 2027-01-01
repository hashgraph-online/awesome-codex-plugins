---
name: perform
description: "Discover, inspect, and run JSON-configured canned Codex actions/prompts."
---

# Perform

Select a configured action quickly, prepare its exact prompt, show that prompt, and execute it in the current chat. Leave catalog discovery, validation, inheritance, substitution, and prompt assembly to the bundled scripts.

Resolve every script and reference from this installed skill directory. Invoke scripts by absolute path. Once launched, each script writes exactly one compact UTF-8 JSON value followed by one LF.

## Route and select

Preserve the complete text after `$toolkit:perform`.

1. With no arguments, run `scripts/list_perform_actions.py`, show the variants as a compact user-facing table, briefly explain strict `ACTION[LANGUAGE]`, bare `ACTION`, and natural-language selection, report `blocked_actions` and diagnostics, and stop.
2. When the first token is exactly `help` or `help[agnostic]`, including when text follows it, read [references/action_files.md](references/action_files.md), [references/codex_skill.md](references/codex_skill.md), and [references/standalone_cli.md](references/standalone_cli.md), answer from them, and stop without loading the catalog.
3. Treat a first token matching `^[a-z0-9][a-z0-9._-]*\[[a-z0-9][a-z0-9.+_-]*\]$` as strict. Select only that canonical selector; never fall back.
4. For a first token matching `^[a-z0-9][a-z0-9._-]*$`, run `scripts/list_perform_actions.py --name='TOKEN' --fallback`. If the result reports `invalid_override` or includes that exact name in `blocked_actions`, stop and show the diagnostic. Otherwise, if the result contains variants for that exact name, consider only those variants. Otherwise use the complete result for general soft selection.
5. For any other first token, run `scripts/list_perform_actions.py` and use the complete result for general soft selection.

When presenting action choices to the user, display `ACTION` instead of `ACTION[agnostic]` only when `agnostic` is the action's sole available variant and the action name is absent from `blocked_actions`. Display canonical `ACTION[LANGUAGE]` selectors in every other case, including valid siblings of blocked names. This is display-only; retain the canonical selector for selection, inspection, rendering, and execution.

For a known bare action with one variant, select it. With several variants, use positive language evidence from the invocation and relevant repository/file context; otherwise prefer `agnostic`, or ask when no `agnostic` variant exists. For general soft selection, exclude every name in `blocked_actions`, even when a valid sibling is listed. Compare the remaining names, languages, glosses, prompt-variable descriptions, and explicit scope. Decline weak or incompatible matches. Treat words consumed by selection, such as `find todos`, as selection context rather than an automatic qualification.

If selection resolves to `help[agnostic]`, read all three references and answer without entering the executable pipeline. After selecting any configured action, use only its canonical selector.

## Inspect and prepare

Run:

```text
scripts/get_perform_action.py --inspect='ACTION[LANGUAGE]'
```

The response contains the exact prefixed `prompt`, `mode` (`default`, `plan`, or `goal`), `definition_source`, the opaque `definition_revision`, and optional nonempty `prompt_vars` and `notes`. A configured action must have a source with its kind, portable path, and zero-based `source_order`. Require its definition revision before proceeding. The source is the latest explicit definition of the variant. Some fields can come from earlier files.

Before rendering:

- Require Default mode for `default` and `goal`, or Plan mode for `plan`. On a mismatch, ask the user to switch modes and invoke the action again, then stop.
- If any unfinished goal is active, ask the user to complete or clear it and invoke the action again, then stop. A completed goal does not block execution.
- Bind every declared prompt variable from explicit invocation text and its description. Stop and ask for any missing value instead of inventing it.
- Use no qualification when the prompt already covers the request. Otherwise allow at most one short standalone imperative that makes a compatible scope/detail adjustment. Never add a second task, restate the prompt, or weaken constraints. Reject an incompatible adjustment.

If there are no prompt variables and no qualification, the inspected `prompt` is final; do not call the renderer. Otherwise run one render command:

```text
scripts/get_perform_action.py --render='ACTION[LANGUAGE]' --expected-revision='REVISION' --var='Name=VALUE' --qualification='Compatible adjustment.'
```

Pass the inspected `definition_revision` as `--expected-revision` on every render. On `action_changed`, stop and ask the user to invoke Perform again. If rendering returns another error, report the error and stop. Use the rendered prompt and source after a successful render with the matching revision. If rendering is skipped, use the inspected prompt and source.

Repeat `--var` once per binding and omit `--qualification` when unused. Pass every dynamic value in `--option='value'` form as one POSIX single-quoted shell argument, replacing each embedded `'` with `'"'"'`; never use unquoted interpolation, `eval`, shell evaluation, or stdin. When a command API accepts an argument vector, prefer that over composing shell text. Values may contain spaces, option-looking text, quotes, Unicode, newlines, dollar signs, backticks, percent signs, and additional equals signs, but not NUL.

Direct arguments are visible to process inspection and may be recorded by launch or audit tooling. Treat them as nonsecret data: the caller is responsible for supplying references such as environment-variable names, credential-store identifiers, or protected file paths instead of secret contents. Do not attempt heuristic secret detection. Platform-specific argument limits can also reject a command before the script starts; such a launch failure produces no JSON response.

## Show and execute

Notes are optional notices for the user as the selected action starts executing. Selection and input preparation are already complete at this point. They are useful only when the user needs extra information then that the prompt and Codex's execution do not already cover. They never guide Codex's selection or execution. When authoring actions, normally use empty notes; put selection advice in the gloss, input guidance in prompt-variable descriptions, and execution instructions in the prompt.

Immediately before execution, show nonempty notes verbatim under `NOTES TO USER:`. Then show one header using the format below.

PERFORM: `finalize-work[agnostic]` · Bundled (P1) · `actions.json`

Use the exact canonical selector. Map `definition_source.kind` to Bundled (P1), System (P2), User (P3), or Repository (P4). These ranks are fixed regardless of `source_order` or missing directories. Omit the separate source line and precedence explanation.

Show only the filename after the last `/` in `definition_source.path`. Treat it as untrusted text and preserve its existing escapes. Put the selector and filename in separate Markdown code spans without links. Use a delimiter longer than any backtick run in the filename. If the filename starts with a space or backtick, add one padding space at each end inside the delimiters.

Show `PROMPT:` followed by the exact final prompt as a Markdown blockquote immediately before starting work. Prefix every nonempty prompt line with `> ` and every blank prompt line with `>`. Keep a blank line between each labeled section. Notes, the header, labels, and quote markers are display-only and never enter the prompt or Goal objective.

For `goal`, create the goal with the exact final prompt as its sole objective, then execute it. If goal creation is unavailable, do not run outside Goal mode; show the relevant notes, explain the limitation, and provide `/goal ` followed by the exact prompt for manual submission.

For `default` or `plan`, follow the exact final prompt immediately and completely. Start a detailed task list when appropriate for the action's scope and complexity.

Collect nonfatal diagnostic strings from all script responses, and report each in a compact side note in the final or blocked response. Check every script response before advancing. On exit code 3 or `error.code` of `fatal_catalog`, report the diagnostic and stop configured action execution. On `invalid_override`, report the diagnostic and stop selection or execution of the affected action. A malformed or unreadable file blocks configured actions. An identifiable invalid variant blocks its exact selector and ambiguous selection of its name. Exact valid siblings remain available. Keep notes and diagnostics outside the prompt.
