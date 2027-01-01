---
name: edd-entry
description: Choose a Genesis EDD workflow from an ordinary request to build a new application with acceptance tests, fix behavior and show before/after tests, assess an existing application for release, or supply missing services for tests the user already has. Works without project instructions. 识别从零写程序并验收、修复并验证、上线前只评估、保留原测试并补齐模拟服务的请求。
---

# Genesis EDD Entry

Start the CLI through this skill's own launcher:
`node <absolute path of this skill>/scripts/run.mjs`. Below, `edd` stands for
that command. It locates this installed package's CLI without using PATH or a
CLI inside the project being evaluated. Every project command takes
`--repo <app>`.

Use the user's request to select one lane. Project files and a Genesis Map are
facts; they do not decide what the user asked for. If the request does not make
the lane clear and that choice changes the work, ask one short question.

Building a new program with before/after tests is a development request.
Sample inputs such as simulated orders do not establish an existing test
suite or a missing service. Follow the stated scope if a route conflicts.
In an empty folder, follow agent-spec through the path decision. Include
any local Git setup in that question. A first commit is unnecessary.
After Direct approval, use the CLI to record tests before and after the
implementation when requested. Keep acceptance pending until the user
reviews the evidence and explicitly accepts.

The user need not name EDD or a workflow. Check the scope in their own words.
The installed prompt hook can suggest a skill. Without hooks, use these rules
directly. `edd workflow route --stdin` also accepts a plain-text request for a
local suggestion without a project. Never include credentials. An ambiguous or
unmatched result gives no default development scope.

| User intent | Route | Scope |
| --- | --- | --- |
| “Fix this and show before and after results” | Develop via [agent-spec](../agent-spec/SKILL.md) | Carry the requested code change through the Spec and the authorized development loop |
| “Is this ready to ship? Show me how it behaves today” | [Evaluate-only](../evaluate-only/SKILL.md) | Gather evidence and explain failures while preserving the app and the user's existing checks |
| “The tests are ready but missing a service. Make them run unchanged” | [Twin-only](../twin-only/SKILL.md) | Inspect the existing Harbor task and supply the missing service. Preserve the app, inputs and verifier |

When the requested work is limited to missing services for existing tests,
choose Twin even if the user also asks for the test results. For a fresh
Develop or Evaluate project, start with the owning skill's setup and Spec
steps. Do not require an existing change or a project `AGENTS.md` for intake.

For an existing Develop change, read `edd workflow status <change> --repo <app>`
before choosing a step when the current records are not already known. Use its
`continuation`, `actions`, `gaps`, `must_show` and `layers` as the current state.
Keep interrupted runs visible and inspect their original run or host task. A
missing result is not a failed business check, and a previous success does not
complete new work on changed code.

For Twin, read the Twin workflow's own status. If that status is unavailable,
stale, or does not identify the task being resumed, stop as blocked and report
the missing state. Never substitute EDD's local workflow records for a Twin
task's records.

## Authorization and outcomes

The intent selects a workflow. It does not authorize an execution, cost,
external service access, upload, retry or acceptance. Check the owning status's
`by`, `needs`, `blocked_by`, `effect` and recorded-consent fields for the exact
action. Reuse earlier user consent only when it still covers that action and
its current plan; otherwise show the decision that is actually pending. A
status cache or successful earlier request is not authorization.

Keep warnings, errors, blockers and business results separate. A warning must
not replace an error or a blocked state. A failing business check is evidence
for repair; unavailable prerequisites, missing status and mismatched evidence
are blocked execution and must not be reported as business failures.

A change remembers Cloud (`cloud` or `instabox`) or local Docker, not consent.
`workflow status` and `workflow check` only preview `--env`. For Cloud `run verify`
and `eval check`, review the payload and get permission before adding
`--authorize-upload` each time. For `eval check` preview the entire batch with `--plan-upload` and obtain one decision for its exact plan, not one per case. Inherited Cloud `run start` needs the same flag;
explicit `run start --env instabox` itself authorizes one upload unless
`--plan-upload` is present. For a reviewed Cloud Eval, preview the exact
run arguments with `--plan-upload`. After separate approval replace that flag
with `--approved-plan <plan.digest> --authorize-upload` using the full digest.
Never turn a status suggestion into permission. Do not retry locally on Cloud failure.

When the selected Cloud workflow supports Verify, Check and Eval, follow the
mode named by its current status. Verify and Check do not count as an Eval.
Cloud status must not depend on local Docker. If a submission's outcome is
unknown before a job ID is recorded, stop as blocked; do not submit it again
automatically. Recover a known job by reading that job's current status. A mode,
source, runtime, input or service-binding mismatch is blocked, with no fallback
to another runtime or automatic resend.

Do not report an unimplemented route as working functionality. In particular,
use Twin only when its dedicated skill and status provider are present.

The first launcher use may install Genesis Map. When a result's `must_show` has `map_tool`, tell the user its `message`; routing does not treat Genesis Map installation status as acceptance evidence or execution authorization.
