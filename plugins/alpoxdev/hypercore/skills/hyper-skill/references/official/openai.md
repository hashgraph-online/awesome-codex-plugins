# OpenAI Official References

## Contents

- Refresh Policy
- Codex Agent Skills
- Codex Skill Discovery and Distribution
- Evaluating Skills
- API Skills
- AGENTS.md Guide
- Prompt Engineering
- Evaluation Best Practices
- Safety in Building Agents
- Sources

## Refresh Policy

- last_verified_at: 2026-12-10
- refresh_when:
  - Codex skills guidance changes materially
  - Codex skill discovery locations, the listing budget, or `agents/openai.yaml` change
  - AGENTS.md/custom instruction guidance or subagent inheritance changes materially
  - skill evaluation or API surface guidance changes in ways that affect validation rules
  - Model Spec authority hierarchy or tool-calling guidance changes in ways that affect skill safety gates
- supports_rules:
  - `rules/trigger-design.md`
  - `rules/skill-anatomy.md`
  - `rules/progressive-disclosure.md`
  - `rules/resource-placement.md`
  - `rules/context-and-harness-alignment.md`
  - `rules/validation-and-iteration.md`

## Codex Agent Skills

- source_url: https://learn.chatgpt.com/docs/build-skills
- last_verified_at: 2026-12-29
- applies_to: skill package shape, `name`/`description`, invocation, resources, scripts, progressive disclosure, the listing budget
- summary: A skill packages instructions, resources, and optional scripts, and its `SKILL.md` must
  include `name` and `description`. Explicit invocation is `@` in ChatGPT and `/skills` or `$` in Codex
  CLI and the IDE extension; implicit invocation happens when the skill's `name` matches the task.
  **Starting in Codex CLI 0.176.0 the default initial list includes only names and locations.** If the
  task appears only in the description, the page says to mention the skill explicitly or to give it a
  name that describes the task (`release` becomes `write-release-notes`). Setting
  `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml` and restarting Codex
  restores descriptions; the CLI skill picker still shows them either way. The initial list uses **at
  most 2% of the model's context window, or 8,000 characters when the context window is unknown**, and
  `skills.max_context_tokens` sets a different budget **up to 10,000 tokens**. Over the limit, Codex
  **shortens any included descriptions first**, then **omits some skills and shows a warning**. The
  budget applies only to the initial list; the full `SKILL.md` is still read once the skill is selected.
- implication_for_hyper_skill: the `name` alone must identify the job, the key trigger must still lead the
  description for runtimes that list it, and a skill can fail by never appearing at all. The
  repository measurement lives under Sources in `rules/trigger-design.md`.

## Codex Skill Discovery and Distribution

- source_url: https://learn.chatgpt.com/docs/build-skills
- last_verified_at: 2026-12-29
- applies_to: where Codex finds skills, how to disable one, UI metadata, invocation policy, distribution
- summary: Codex scans `.agents/skills` in every directory from the current working directory up to the
  repository root, plus `$HOME/.agents/skills` (user), `/etc/codex/skills` (admin), and system skills
  bundled with Codex. **If two skills share the same `name`, Codex does not merge them; both can appear
  in skill selectors.** Codex follows symlinked skill folders to their target. `[[skills.config]]`
  entries in `~/.codex/config.toml` disable a skill without deleting it; when more than one entry matches
  a skill, the last matching entry wins. `[skills.bundled] enabled = false` in a trusted project's
  `.codex/config.toml` turns off bundled system skills for that project. `agents/openai.yaml` configures
  UI metadata (`interface`), invocation policy (`policy.allow_implicit_invocation`, default `true`; when
  `false`, implicit selection stops while explicit `$skill` invocation still works), and tool
  dependencies (`dependencies.tools`). For distribution beyond one setup, the page recommends packaging
  skills as a **plugin**. `$skill-installer` adds curated skills and `$skill-creator` walks a new skill
  through creation.
- implication_for_hyper_skill: a "reusable Codex skill folder" is only half the story. State the
  discovery locations, note that `.agents/skills` is shared with other runtimes, and treat plugins as the
  documented distribution path. `allow_implicit_invocation: false` is the Codex way to make a skill
  manual-only, and it is a runtime-only switch (SK-P-3).

## Evaluating Skills

- source_url: https://developers.openai.com/blog/eval-skills
- last_verified_at: 2026-12-10
- applies_to: trigger tests, process checks, output style checks, deterministic graders, the prompt-set size
- summary: Skill quality is evaluated with small prompt sets and observable checks across four axes -
  **outcome, process, style, and efficiency** ("did it get there without thrashing"). "A small set of
  10-20 prompts is enough to surface regressions and confirm improvements early", covering explicit,
  implicit, contextual, and negative-control invocations. `codex exec` is the automation path: it
  streams progress to stderr and writes only the final result to stdout. The post's example skill paths
  use the older `.codex/skills` locations; the build-skills page's `.agents/skills` locations win.
- implication_for_hyper_skill: the four axes and the invocation-mode split are the load-bearing parts;
  keep the case count as a starting recommendation rather than a validated optimum.

## API Skills

- source_url: https://developers.openai.com/api/docs/guides/tools-skills
- last_verified_at: 2026-12-10
- applies_to: skills mounted through the OpenAI Responses API shell tools and Agents API, versioning, bundle limits, security posture
- summary: Covers both **Responses API** shell tools (`skill_reference.version` such as `"2"` or
  `"latest"`) and the **Agents API** (`environment.capability_directories`, up to 32 directories) using
  bundles compatible with the open Agent Skills standard. A bundle holds exactly one `SKILL.md`, at most
  500 files, and has a 50 MB zip / 25 MB uncompressed-file limit. Skill instructions enter user-prompt
  context, not system-prompt context. The page warns that skills "introduce security risks such as
  prompt injection-driven data exfiltration" and says to treat them as privileged code and instructions,
  and not to expose an open skills repository to end users.
- implication_for_hyper_skill: a skill is code plus instructions with real authority over planning and
  tool use, so the artifact audit and version pinning apply across both Responses API and Agents API.

## AGENTS.md Guide

- source_url: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- last_verified_at: 2026-12-10
- applies_to: project instruction discovery, scope, size cap, subagent permission inheritance
- summary: Codex aggregates `AGENTS.md` and `AGENTS.override.md` from user home and from repository root
  down to the current working directory, skipping empty files and stopping once the combined size reaches
  `project_doc_max_bytes` (**32 KiB** by default) in root-to-leaf order, so an oversized root file can
  silently starve nested instructions. Separately, custom Codex subagents (`.codex/agents/*.toml`)
  inherit the parent turn's `sandbox_mode` and `approval_policy` rather than enforcing an independent
  read-only sandbox.
- implication_for_hyper_skill: keep root instruction files compact so nested docs and skills stay within
  the 32 KiB aggregation budget, and do not assume a Codex subagent file enforces sandbox isolation on
  its own.

## Prompt Engineering

- source_url: https://developers.openai.com/api/docs/guides/prompt-engineering
- last_verified_at: 2026-12-10
- applies_to: clear instructions, examples, structured context, prompt versioning, Responses API caching order
- summary: Clear instructions, examples, and explicit output formats improve followability. OpenAI's
  reusable prompt objects (`/v1/prompts`) and dashboard prompt optimizer **shut down on 2026-11-30**
  (version prompts in application code instead). On **GPT-6.2 and later** in the Responses API, top-level
  `instructions` are appended *after* `input` (beyond cache breakpoints) and billed at the uncached
  input rate; reusable developer guidance therefore belongs in the first `developer` message in `input`.
- implication_for_hyper_skill: do not design skill workflows around `/v1/prompts` or OpenAI's retired
  prompt optimizer, and place stable skill/developer instructions ahead of dynamic user input for cache
  reuse.

## Evaluation Best Practices

- source_url: https://developers.openai.com/api/docs/guides/evaluation-best-practices
- last_verified_at: 2026-12-10
- applies_to: AI system variability, eval-backed iteration, hosted-eval migration
- summary: Model behavior varies, so production-facing changes need repeatable evals rather than
  intuition. OpenAI's hosted Evals API and dashboard (plus Datasets, prompt optimizer, and eval-workflow
  graders) were deprecated on `2026-06-03` and **shut down on 2026-11-30**; OpenAI directs migration to
  **Promptfoo** ("Promptfoo is part of OpenAI") alongside local CLI automation such as `codex exec`.
- implication_for_hyper_skill: do not anchor skill evaluation instructions on OpenAI's retired hosted
  Evals API; use portable local scripts, `codex exec`, or Promptfoo-backed harnesses under your control.

## Safety in Building Agents

- source_url: https://model-spec.openai.com/2026-10-29.html
- last_verified_at: 2026-12-10
- applies_to: instruction hierarchy, prompt injection, untrusted data, tool-calling and side-effect gates
- summary: Replaces the retired OpenAI Agent Builder safety guide (`agent-builder-safety`), which became
  a short post-shutdown notice after Agent Builder **shut down on 2026-11-30**. OpenAI's Model Spec
  (`2026-10-29`) defines a six-level chain of command and states that quoted text, attachments, and tool
  outputs are **untrusted data and have no authority by default**.
- implication_for_hyper_skill: skills that handle retrieved files, logs, web pages, MCP/tool outputs,
  credentials, network calls, or destructive/production side effects must treat retrieved content as
  evidence only and gate side effects explicitly.

## Sources

> Checked 2026-12-10. `developers.openai.com/codex/skills` still resolves only via a 308 redirect to `learn.chatgpt.com/docs/build-skills`, so the canonical URL is cited.

| Claim | Source |
|---|---|
| (checked 2026-12-29) Skill package shape, required `name`/`description`, `@` / `/skills` / `$` invocation, the names-and-locations default list from CLI 0.176.0 with `omit_skill_descriptions`, the 2% / 8,000-character listing budget, `skills.max_context_tokens` up to 10,000 tokens, shorten-then-omit, discovery locations, same-`name` non-merge, symlinks, `[[skills.config]]`, `[skills.bundled]`, `agents/openai.yaml` (`allow_implicit_invocation`), plugins, `$skill-installer`, `$skill-creator` | <https://learn.chatgpt.com/docs/build-skills> |
| The four evaluation axes, the 10-20 prompt starting set, the four invocation modes, and `codex exec` for repeatable runs | <https://developers.openai.com/blog/eval-skills> |
| Responses API shell tools and Agents API `environment.capability_directories` (up to 32), versioned bundles, 500-file / 50 MB zip / 25 MB uncompressed limits, user-prompt context, and prompt-injection/exfiltration warning | <https://developers.openai.com/api/docs/guides/tools-skills> |
| `AGENTS.md` discovery, root-to-leaf `project_doc_max_bytes` (32 KiB default), and custom subagent sandbox/approval inheritance | <https://learn.chatgpt.com/docs/agent-configuration/agents-md>, <https://learn.chatgpt.com/docs/agent-configuration/subagents> |
| Clear instructions, examples, structured formats, and Responses API caching/prompting guidance | <https://developers.openai.com/api/docs/guides/prompt-engineering>, <https://developers.openai.com/api/docs/guides/prompting/migrate-from-prompt-object> |
| Eval-backed iteration and `2026-11-30` shutdown of OpenAI Evals/Datasets/prompt optimizer/`/v1/prompts`/Agent Builder with migration to Promptfoo | <https://developers.openai.com/api/docs/guides/evaluation-best-practices>, <https://developers.openai.com/api/docs/guides/evals>, <https://developers.openai.com/api/docs/deprecations> |
| Six-level instruction hierarchy and untrusted-data "no authority by default" rule (replacing retired Agent Builder safety guide) | <https://model-spec.openai.com/2026-10-29.html> |

### Evidence grade

`VENDOR` - these are OpenAI's statements about OpenAI's own products and Model Spec. A vendor statement
about its own loading mechanics, deprecations, or API limits is a fact about that product; the same
vendor's statement about what makes a skill good is a heuristic.
