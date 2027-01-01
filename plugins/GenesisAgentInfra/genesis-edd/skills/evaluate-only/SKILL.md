---
name: evaluate-only
description: Assess whether a finished application is ready for release, test current behavior and report evidence and impact. Use for evaluation without changing the application or its existing checks. 上线前只看当前表现、给出证据和影响，不改应用。
---

# Evaluate Only

Use this skill when the application already exists and the user wants to use
Genesis EDD for its Spec, runtime preparation, eval package and evaluation
path. The application can adopt the EDD project files or call the standalone
`genesis-edd-evaluate` entry from another integration.

For an application without an exported change, identify the existing behavior
and requested checks with [agent-spec](../agent-spec/SKILL.md), then use
[prepare](../prepare/SKILL.md). Keep the scope evaluation-only throughout.
Preserve existing tests and report any limits on what can be established.
If the user already has the tests and only needs a missing mock, use
[twin-only](../twin-only/SKILL.md).

Run the entry with `--repo <app>` and the exported change name. The entry reads the
change’s environment, defaulting to Cloud if unset. An explicit Cloud-only
project instruction also selects Cloud and overrides a stale local Docker
preference: pass `--env instabox` for mock-backed work and never offer Docker
as an equivalent. `--env cloud` and `--env instabox` preview the same target
without saving or starting a job. Add `--authorize-upload` only after the user explicitly
authorizes uploading the sealed request. Select `--env docker` explicitly when a local
compatibility run is intended. The command never falls back from Cloud to
local Docker.

For actual Cloud probes use `run verify <change> --env instabox --authorize-upload`
with `--input FILE` or `--proposal FILE`. For synthetic business records use
`--probe-seeds FILE` and the [reviewed probe plan](../agent-spec/references/prepare.md#synthetic-probe-data).
Prove packages separately with
`eval check <change> --env instabox --authorize-upload`. Review the scope and
obtain one approval for a bounded `eval check --plan-upload` batch, then use `--approved-plan <plan.digest>` and the upload flag.
For the formal Cloud Eval, preview `run start <change> --env instabox --plan-upload`
with the exact baseline, case, attempt, timeout and concurrency options.
Review the file list, generated inputs, job bounds and login status. Obtain
separate approval. Replace `--plan-upload` with
`--approved-plan <plan.digest> --authorize-upload` using the complete digest.
If the plan changes, review the new preview before proceeding.
A local proof cannot substitute for a Cloud proof.

The path preserves these boundaries.

- Agent Spec remains local to the user's coding-agent session and project context.
- Prepare and Verify use the existing EDD runtime APIs and do not edit business code.
- Write Eval consumes the existing Spec and packages without starting a baseline or implementation loop.
- Cloud Eval requires the hosted runner transport and explicit upload authorization.
- Map context is advisory authoring context. It is never acceptance evidence.

When a result's `must_show` has `map_tool`, tell the user its `message` and
that the first use may install Genesis Map. Use the result's `stages`, `gaps` and
`next` fields to continue from the first blocked stage. A blocked Cloud API or missing hosted capability is a real
blocked reason. Do not replace it with a local run.

Example

```sh
genesis-edd-evaluate report-notifications --repo /path/to/app
```

For a local compatibility path

```sh
genesis-edd-evaluate report-notifications --repo /path/to/app --env docker
```

The entry is read-only. Use the existing `agent-spec`, `prepare`, `write-eval`
and `run-eval` skills when the user asks the coding agent to create or repair
those artifacts.
