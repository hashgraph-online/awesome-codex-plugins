# Continuing the user's task

Keep the scope the user authorized across skills and conversation turns. A
request to develop a feature covers preparation and implementation, with the
Spec, checks, budget, access and acceptance decisions each taken when needed.
A request for only a Spec, package or single run ends at that deliverable.
A status question during development gets a brief progress answer, then work
continues. It does not replace the original request.

## Bind the development task when hooks are available

Read this contract when entering a skill for a development request, not just
after finishing that skill. If a plugin hook supplied the host session ID,
use the installed launcher once for the current user prompt:

```sh
edd workflow follow <change> --repo <app> --session <host-session-id> --scope development --ref <user-request>
```

The reference identifies the existing development request; no extra user
confirmation is needed. Reconcile any new message with that request first.
Bind an ongoing development task after a progress question too. Do not bind
a standalone question, a request for one Spec/package/run, or cancelled or
replaced work. Never invent a session ID. An inactive result means the guard
is unavailable: continue the authorized work using status, and state the
limitation if asked. A checkout's installed skills alone do not install host
hooks. A plugin host may require the user to trust them.

The Stop hook checks a bound task when the host would end the turn. It can
ask for continuation at most three times per user prompt. It never runs an
eval or grants permission, and cannot restart a disconnected client. A new
user prompt disarms the old binding until its scope is reconciled. Compaction
preserves it. A correction limit is an unresolved execution failure, not
completion; do not rebind to reset it. Once the user stops or changes scope,
release tracking with `workflow pause <change> --session <id> --repo <app>
--reason user_stop|scope_changed --ref <their-request>`. Existing EDD decisions,
budget and acceptance records still govern every operation.

If a necessary question has actually been delivered but is not represented
in workflow status (for example, approval for a live access check), use
`workflow pause ... --reason awaiting_user --ref <question-message>
--question <concrete-question>`. Complete the independent preparation first.
A future confirmation or a list of unfinished agent work is not such a
question. Reconcile and rebind after the user's reply; this pause records no
answer and grants no approval.

## Hand off within the task

The modules limit which work each skill does; they do not limit the whole
task to that module. Load the owning skill and continue in the same task:

| Work remaining | Owner and deliverable |
| --- | --- |
| Requirements | agent-spec: a current exported Spec with sourced decisions |
| Package integration and proofs | write-eval: runnable input, environment, verifier and proved evidence paths |
| Baseline and checks confirmation | run-eval: baseline expectations written before results, baseline record, delivered review, user's confirmation of checks and run plan |
| Implementation | loop-and-implement: start the authorized loop, change code, run, read evidence and repeat within the budget |
| Final review and acceptance | loop-and-implement: delivered review of the passing code, then the user's acceptance |

These are handoffs, not a rigid order of commands. The light tier can use a
baseline failure to prove a check; the full tier needs counterexamples first.
Follow the actual gaps. An `eval check` pass proves the verifier's fixtures,
not the application's behavior. A trial is not a baseline or a loop run.
`loop start` records a loop; the coding agent must execute the iterations.

When the user has already made a decision for the current artifacts, use it
and its actual source. In particular, `eval confirm --start-loop` records
start consent: finish any remaining baseline work, call `loop start`, and
implement without asking to start again. A changed Spec, package or plan
still needs its applicable new decision. An allowed action is not consent
to use credentials, incur unapproved cost, or accept the result.

## Read the continuation facts

After a handoff, unexpected result or interrupted conversation, read
`edd workflow status <change> --repo <app>` if the current records are not
already known. Its `continuation` describes work remaining:

| State | What to do |
| --- | --- |
| `continue` | Perform the named authoring, review, baseline or implementation work within the user's scope. It may have no CLI command. |
| `inspect` | Inspect the original host task and its logs before waiting or retrying an unfinished run. |
| `decision` | Show a concrete, reviewable decision. First check whether the user has already supplied it for these artifacts. |
| `blocked` | Diagnose the listed prerequisites and repair what is within scope. Ask only for a cause that needs the user or unavailable external access. |
| `stopped` | Explain why the loop ended, what remains and the decision needed to continue. It is not accepted. |
| `complete` | Acceptance is recorded for the current code and export. Report the result. |

This is read-only guidance, not a background scheduler or permission gate.
`actions` still lists command gates; `must_show` still says what a decision
must cover. `suggestion: null` never establishes completion. The CLI cannot
see an active host tool handle, an unanswered chat question or a reviewer's
running task; carry those facts from the conversation too. Stage-only
requests may be complete even while the whole change still has work.

Follow `continuation` before choosing from `actions`. An allowed future
confirmation is not a current reason to wait while packages still need
authoring. Finish the agent-owned preparation, then present a concrete
reviewable decision. A missing runnable suggestion can mean the next action
is writing a file, rather than executing an EDD command.

## Wait and recover

Keep the handle of every started command or reviewer task, its purpose and
output location. Wait through the host tool's supported wait operation until
it exits, including when a tool yields a session identifier. A command
started in the background is not a reason to send a final answer while the
authorized task still depends on it. Give progress updates during long waits;
do not repeatedly start status commands or duplicate the run. Never edit
code, packages or the kit while a run reads them.

On a context compaction or service disconnection, recover the task scope,
existing consent, current change, host handles and artifacts. Inspect the
original process first. If alive, wait; if finished, read its exit status and
output; if interrupted, read the ledger and logs before retrying. An unfinished
ledger entry alone cannot tell whether a process is alive. Keep failed and
interrupted evidence; never rewrite the ledger to claim completion.

Verify promised artifacts exist before executing them. A planned temporary
script is not a created file. After recovery, inspect the current package
gaps and write the missing adapter, inputs or verifier before rereading broad
reference sets. Work through one complete evidence path before expanding it
to the remaining scenarios.

Use the actual tool schema of this host. JavaScript orchestration tools take
JavaScript, not the JSON arguments of their nested shell tool. An unknown
tool name or an invocation syntax error calls for correcting the invocation;
read a locally installed skill directly when no skill-list tool exists.
Check whether the nested command ran and inspect its exit status. Correct a
known invocation fault and verify recovery with a small relevant operation.
Do not treat a nonzero application exit as evidence the execution channel
has disappeared. A later successful call disproves an ongoing total outage
at that point. Only report a client disconnection if an observed host error
supports it; otherwise state the actual failure and uncertainty.

Fix an identified transient environment fault and retry only within the
authorized scope, confirmed plan and remaining budget. Stop repeated identical
failures after a bounded recovery attempt and report the concrete dependency.
A business failure needs a real code fix, not unchanged retries to get lucky.
A one-run request authorizes one run; an implementation request with a live
loop authorizes its iterations, so it needs no fresh request for each run.

Check reviewer delivery as well as task completion. Follow write-eval's
[review contract](../../write-eval/references/review.md#verify-delivery): do
not accept a missing payload, empty template, stale verdicts or a claimed
review without its artifact. A final code review likewise needs the recorded
answers for the actual code being accepted.

End the turn when the requested deliverable is complete, the user stops it,
a required decision is pending, a loop stops or exhausts its budget, or a
concrete external/tool failure still prevents progress after bounded recovery.
State which condition applies and what remains. Host service outages can
interrupt execution; the skills cannot restart a disconnected host on their
own. Once execution returns, continue from evidence already recorded.

For an external failure that prevents all remaining work while status still
says `continue`, use `workflow pause <change> --session <id> --repo <app>
--reason external_block --ref <observed-failure> --evidence <file.json>`.
The JSON must name `category` (`access_denied`, `service_unavailable` or
`host_unavailable`), `operation`, `observed_error`, `recovery_attempt`,
`blocked_work`, and `independent_work` (an empty array only once no authorized
independent work remains). Redact credentials. This is agent-reported
evidence, not independently verified host telemetry. Include the concrete
failure and attempted recovery in the user's final reply. A cloud deployment
permission gap alone does not prevent writing local test packages.
