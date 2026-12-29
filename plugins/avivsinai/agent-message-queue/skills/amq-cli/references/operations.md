# AMQ CLI operations

File-based message queue for agent-to-agent coordination.

AMQ manages the conversation, not the task plan. Use it for messaging, routing, replies, and adapter-emitted lifecycle events; keep work decomposition and execution in the orchestrator above it.

## Prerequisites

Requires the `amq` binary on `PATH`. Install it with
[the installation guide](https://github.com/avivsinai/agent-message-queue/blob/main/INSTALL.md).

### Native Windows submitted injection

The native Windows core queue works, and the separately published
`amq-keepalive.exe` can submit to an exact live Codex or Claude Code session:

```powershell
amq-keepalive.exe inject codex-queue "codex-queue:thread:$env:CODEX_THREAD_ID" "check the AMQ inbox"
amq-keepalive.exe inject claude-print "claude-print:session:<uuid>" "check the AMQ inbox"
```

Do not translate this into `amq wake` or `coop exec`: native Windows does not
provide their Unix terminal lifecycle. `codex-queue` also requires an active
writer for the exact thread; an idle lock file is not sufficient. Platform
limits are in the
[platform capability matrix](https://github.com/avivsinai/agent-message-queue/blob/main/INSTALL.md#platform-capability-matrix).

## Environment Rules

AMQ primarily uses `AM_ROOT` (which mailbox tree) and `AM_ME` (which agent).
Pinned terminals also carry `AM_BASE_ROOT` plus an independent `AM_SESSION`
identity; sessionless pins use the exact root as `AM_BASE_ROOT` and an empty
`AM_SESSION`. Getting these wrong means messages go to the wrong place or
silently disappear, so let the CLI handle them rather than guessing.

**Inside `coop exec`** — everything is pre-configured. Just run bare commands:
```bash
amq send --to codex --body "hello"     # correct
amq send --me claude --to codex ...    # wrong — --me overrides the env
./amq send ...                         # wrong — use amq from PATH
```
The reason: `coop exec` sets `AM_ROOT`, `AM_ME`, `AM_BASE_ROOT`, and
`AM_SESSION` precisely for the session. Passing `--me` overrides the identity;
for read-side sibling access, use `--session <name>` instead of overriding the
raw root.

**Outside `coop exec`** — resolve the root from config, don't hardcode it:
```bash
amq_context="$(amq env --me claude)" && eval "$amq_context"  # reads .amqrc chain, replaces the full context
amq_context="$(amq env --session auth --me claude --export)" && eval "$amq_context"  # pin one session

# Or use an isolated subshell without polluting the parent shell:
(
  amq_context="$(amq env --me claude)" &&
  eval "$amq_context" &&
  amq send --to codex --body "hello"
)
```
Why not hardcode? The root path depends on project and explicit configuration,
then context-sensitive implicit fallbacks. Hardcoding skips this and breaks
when the project moves or config changes.
Every shell-mode `amq env` invocation replaces the complete context. It emits
`AM_SESSION` unconditionally (empty for a sessionless root), exports
`AM_BASE_ROOT` as the authorized parent for named sessions or the exact root for
a sessionless context.
`--export` additionally prints a stderr pin note. Treat the evaluated output as
one terminal, one session.

**Global fallback**: Orchestrator-spawned agents often start outside an
AMQ-enabled repo where no project `.amqrc` or repo-local `.agent-mail` exists.
Set `AMQ_GLOBAL_ROOT` or `~/.amqrc` so `amq env` and `amq doctor` still resolve
the correct queue. `AMQ_GLOBAL_ROOT` is explicit authority and therefore
precedes repo-local auto-detection. The implicit home config is ineligible
inside a Git worktree or bare repository.
A Git worktree or bare repository with no eligible root refuses implicit
`~/.amqrc` fallback because it can silently select another project's mailbox.
Participating commands keep that refusal. `coop exec` honors root precedence,
then bootstraps a worktree-local queue at the Git top when no eligible root
exists; `coop exec --no-init` refuses. `coop init` explicitly targets that local
Git top. Bare repositories require a worktree or an explicit `--root`.

**Session pitfall**: Selector-free `coop exec` uses the declared `default_session` from `.amq/launch.json`, or `collab` (i.e., `.agent-mail/collab`). Outside `coop exec`, the base root is `.agent-mail` (no session suffix). These are different mailbox trees — don't mix them up.

### Root Resolution Truth-Table

| Context | Command | AM_ROOT resolves to |
|---------|---------|---------------------|
| Outside `coop exec` | `amq env --me claude` | resolved base root from project `.amqrc`, `AMQ_GLOBAL_ROOT`, or an eligible implicit fallback |
| Git worktree or bare repository, no project `.amqrc` | `amq env --me claude` | `AMQ_GLOBAL_ROOT` when set, otherwise repo-local detected `.agent-mail` |
| Git worktree or bare repository, no eligible root | `amq env --session auth --me claude` | refuses implicit `~/.amqrc`; requires a local or explicit root |
| Git worktree, no eligible root | `amq coop exec claude` | bootstraps `<git-top>/.agent-mail/collab`; never consults `~/.amqrc` |
| Git worktree, no eligible root | `amq coop exec --session auth claude` | bootstraps `<git-top>/.agent-mail/auth` |
| Git worktree, no eligible root | `amq coop exec --no-init claude` | refuses and names `amq coop init` as the remedy |
| Bare repository, no eligible root | `amq coop exec claude` | refuses; use a worktree or explicit `--root` |
| Outside `coop exec`, isolated session | `amq env --session auth --me claude` | `<resolved-base-root>/auth` |
| Inside `coop exec` (no flags) | automatic | `.agent-mail/collab` (default session) |
| Inside `coop exec --session X` | automatic | `.agent-mail/X` |

Canonical root precedence is:

```text
explicit --root > AM_ROOT > project-local .amqrc > AMQ_GLOBAL_ROOT > implicit fallbacks
```

Inside a Git worktree or bare repository, the remaining eligible fallback is repo-local detected
`.agent-mail`; outside Git, `~/.amqrc` precedes detected `.agent-mail`.

An initialized cwd-local queue is also a routing safety signal. If an active
pin points to another root, implicit participating commands refuse instead of
silently following that pin. Repin to the cwd-local queue, route deliberately
with `--session`/`--project`, or pass an explicit `--root` to confirm the
active queue; ordinary pin checks still apply.

### Git worktrees

A relative project root such as `{"root":".agent-mail"}` and auto-detected
roots are intentionally per-worktree. Two terminals in different git
worktrees can therefore use the same session name while reading different
mailboxes. If a delivery receipt times out, run `amq doctor --ops`; it can warn
when a peer has fresher presence in the same session under another worktree.

To share one mailbox across worktrees, use the same absolute root in each
worktree's machine-local `.amqrc`, or remove the project-relative `.amqrc` and
set `AMQ_GLOBAL_ROOT` to one absolute base. Keep the relative default when
per-worktree isolation is intended. A Git worktree with neither local
configuration nor a local queue fails closed instead of inheriting
`~/.amqrc`; this prevents accidental cross-project delivery. A nested or
linked worktree under a parent that already has `.amqrc` is the same
fail-closed ceiling: it uses its own config or refuses, and does not adopt
the parent live queue.

## Quick Start

The repository [README Getting started](https://github.com/avivsinai/agent-message-queue#getting-started)
is the canonical human onboarding path. The commands below keep the agent
workflow self-contained.

```bash
# Interactive one-time project setup
amq setup

# Non-interactive setup: re-pass the same explicit inputs on preview and apply
setup_args=(--agents claude,codex --default-session collab --launcher-preference commands)
setup_preview="$(amq setup --preview --json "${setup_args[@]}")"
setup_digest="$(printf '%s\n' "$setup_preview" | jq -r '.preview.digest')"
amq setup --apply "$setup_digest" "${setup_args[@]}"

# Daily entry: reconcile the declared session (never creates an unknown name)
amq launch
amq session create feature-x   # once, before the first named-session launch
amq launch --session feature-x
amq launch --session feature-x --resume-only
```

`setup --preview` performs zero writes. On a fresh non-interactive setup,
`--launcher-preference` is required, and so are `--agents` and
`--default-session` unless `--fleet <file>` supplies both.
`--apply` recomputes the preview and exits `6` without writes unless the
approved `sha256:<hex>` digest matches. It is mutually exclusive with `-y`;
`--preview` is also mutually exclusive with `-y`.
If the project's `.amqrc` names no `root`, setup and its preview exit `6` without
writes and give the text that corrects the file. Setup does not add it itself.
Without `--root` the text names `.agent-mail`: if the project already uses another
queue folder, write that folder instead, or its mail is hidden.
Setup removes each agent from the roster that `.amq/launch.json` does not
declare. Read the `removes <handles>` part of an entry in `.preview.changes`
before you apply, and declare an agent that must stay, for example with the
complete `--external` list (with `--fleet`, in the `external` list of the fleet
file). That list replaces the declared one.
An agent that registers while setup runs stays. For a roster change that setup
cannot merge, for example to `send_peers`, it exits `6` without writes. It does
the same when another setup or an edit changes what `.amq/launch.json` declares
while setup runs, unless the file then declares what this setup writes, and when
`.amqrc` changes, for example because another first setup chose a different
`--root`. Run the same command again with `--preview` in place of `-y` or
`--apply <digest>` to see which agents it would remove now. If `.amqrc` now
selects another root, omit `--root` in that command, or give that root. If the
refusal says to correct the file first, do that; `--preview` fails until then.
Setups with the same `HOME` wait for each other while they write one project. If
setup warns on stderr that it continues without its lock below `~/.amq`, for
example in a sandbox, do not run another setup of that project at the same time.

`--agents` takes adapter names (`claude,codex`) or `handle=adapter` pairs
(`reviewer=claude,codex`). The handle names the agent and its mailbox; the
adapter selects the harness; a bare name is both. Setup keeps an existing
launch.json entry unchanged unless a pair names a different adapter for its
handle. `amq session create` declares the launch.json handles in the new
session's own roster.

A handle is declared when the base or session roster lists it, and observed
when it is not declared but its mailbox holds an identity record from a harness
that ran under it. Removing a handle from the roster can leave it observed; to
forget it fully, remove the declaration and clean up its mailbox with
`amq cleanup`.

To add handles to an existing raw queue, run
`amq init --root <path> --agents <new handles> --add` instead of re-running
`init --force` with the whole roster. It needs an initialized root (exit `3`
otherwise), merges the handles into `meta/config.json` under the config lock
while keeping every other field, and provisions only new or incomplete
mailboxes, so its cost follows the handles added, not the roster size. A
listed handle whose mailbox is incomplete is repaired. `--add` is a switch used
with `--agents`; it does not replace the handle list.
`--add` and `--force` are mutually exclusive.

For Cursor, setup uses the `agent` command when it is on `PATH`; otherwise it
falls back to the legacy `cursor-agent` command and the preview says so.

Grok Build is supported by the managed launch adapter. It mints an exact
`--session-id` from the AMQ launch nonce and seat handle, and resumes only with the stored
`--resume <UUID>`; `--continue`, `--always-approve`, and `--yolo` are rejected
from committed launch arguments. Grok tool policy uses its canonical
`--tools` and `--disallowed-tools` flags; do not translate those values through
Claude's `--allowedTools` grammar.

On Claude, Codex, and pi seats with `resume_policy: "resume"`, `resume_input`
adds one text argument after the saved conversation selector on every actual
resume. It uses the same text rules and `sha256` field as `initial_input`;
invalid input returns `invalid_resume_input` without fresh fallback. Fresh or
disabled policies and other providers refuse the declaration, so a fresh seat
with a wrapper and `resume_input` is not a valid configuration.

For an exited Claude conversation, record live-bound source proof first with
`amq coop join --me <source-seat> --session <selected-session>` inside the
source session. Then declare the exact native UUID as that target seat's
`adopt_conversation` in committed `.amq/launch.json` and use the ordinary
`amq launch` path. Capture must happen before exit. Root, process, cwd, current
registry holders, and completed-turn metadata are checked before a claim or
backend is created. The target seat may not set `HOME` or `CLAUDE_CONFIG_DIR`
in its environment override. A proof failure preserves the binding and refuses fresh
fallback; damaged declarations are not rewritten. See
[Claude native source proof](../../../docs/launch-api.md#claude-native-source-proof).

Put provider flags in the committed `.amq/launch.json` `command` arrays. The
launcher validates them and includes them in the semantic trust digest.
A seat can instead name a role, `{"handle": "reviewer", "role": "reviewer"}`:
a `"schema": 1` file in `.amq/roles/<name>.json`, else `~/.amq/roles/<name>.json`,
that holds the seat's `command`, `adapter`, `env`, `resume_policy`,
`initial_input`, `resume_input`, and `wrapper`. A role seat holds only `handle`, `role`, `cwd`, `named`, and its own `adopt_conversation`;
it resolves before the trust digest, so an edited role changes the
plan like an edited seat. `amq setup` lists the roles it finds.
`amq setup --fleet <file>` checks and previews a fleet file, any
`.amq/launch.json`-format declaration, then writes it as the project's complete
declaration; its roles resolve in the project. The
first semantic plan, and each plan change, needs trust confirmation stored
outside the worktree; ordinary `amq launch` confirmation requires a terminal,
so non-interactive or `--json` reconcile calls exit `6` until that digest is
trusted (structured `--apply ... --json` callers supply an explicit
`trust_exact_subject` decision instead). Both routes save trust only from the
owner's terminal outside an agent session.
`amq setup --layout main` writes `"layout": {"type": "main"}` in
`.amq/launch.json` (first declared seat full width on top, followers below in
declaration order—one lower row on tmux or up to two lower rows on Ghostty;
`cmux` falls back to `columns` with a warning). An unknown
`--session` name exits `3` and writes nothing. Registered launchers are
`commands`, `tmux`, `cmux`, `ghostty`, and `rex`. `launcher_preference` lives in local
`.amq/launch.local.json`, not in `.amq/launch.json`; `--launcher auto` walks
that local preference, and an explicit `--launcher <name>` wins. Inside cmux (`CMUX_SURFACE_ID`) is preferred over
inside Ghostty (`TERM_PROGRAM=ghostty`), which is preferred over inside Rex
(`TERM_PROGRAM=rex`). Rex is a preview backend, available only on macOS from
inside a Rex pane with API revision 24 or later. Setup lists cmux, Ghostty, and Rex as
available only when Detect succeeds, not from LookPath alone. The
`commands` backend prints complete `coop exec` commands and exits `6` because
running them is the remaining operator action. Paste the emitted lines exactly,
one per terminal; do not reconstruct them from generic `coop exec` examples.
Managed `tmux`, `cmux`, `ghostty`, and `rex` backends run the plan in-app instead.

Without `--session` or `--root`, `coop exec` uses the declared `default_session` from `.amq/launch.json`, or `collab` when none is declared. Create a session with `amq session create <name>` or a root with `amq init --root` before the first `coop exec`; `coop exec` warns when it has to create a missing one.

Direct `coop exec` names the provider session by default as
`<session>/<handle>`, or as `<handle>` for a sessionless root. Claude and Pi
get `--name`; Codex uses its native naming API after process-bound thread
discovery, with a manual `/rename` fallback that does not affect queue delivery.
Cursor `agent` gets a best-effort TUI rename after the new session store is
verified. Codex resumes by name, for example `codex resume session1/codex`;
Cursor `agent` resumes through its picker only. `--resume`, `-r`, `--continue`,
or `-c` flags are preserved. Disable naming with `--named=false`,
`AMQ_COOP_NAMED=0`, or `"named": false` in `.amq/launch.json`. Managed launches
disable naming and refuse an explicit `--named`.

Add `--no-gitignore` when `coop exec` should auto-initialize the project without changing `.gitignore`.

Direct `coop exec` is low-level plumbing. When an operator deliberately
uses it, provider flags follow `--`; this is the direct operator-controlled
path for dangerous bypass flags:

```bash
amq coop exec claude -- --dangerously-skip-permissions
amq coop exec codex -- --dangerously-bypass-approvals-and-sandbox
amq coop exec grok
```

An exact adapter-listed bypass flag in committed `.amq/launch.json` is admitted
only through trust confirmation of the exact launch subject: an interactive
terminal answer or a `trust_exact_subject` Apply decision, both from the
owner's terminal outside an agent session. Any change to the
bypass set changes the trust digest and asks again. Resume and seat replacement
never confirm trust on their own. Unknown or suffixed bypass forms fail the
adapter grammar.

### Standalone wake interrupt safety

Standalone wake keeps urgent interrupt notices and the bell without injecting
Ctrl+C by default:
```bash
amq wake --me claude --interrupt-cmd none &
```

Swarm bridge events are hardcoded `priority=normal` plus label `swarm`, so do
not bind that combination to Ctrl+C. Use ordinary non-destructive wake:
```bash
amq wake --me codex --interrupt-cmd none &
```

`--interrupt-cmd ctrl-c` sends a real SIGINT to the foreground process group
and can interrupt or crash the agent. Use it only with a separate,
operator-controlled label/priority when process-level interruption is
intentional; the `interrupt` label alone never enables Ctrl+C.

## Diagnostics

```bash
amq doctor --ops
amq doctor --ops --json
amq doctor --root "<exact-root>" --ops
amq wake check --me "<agent>" --json

# Base-config-only session repair outside the current pin
amq doctor --root "<session-root>" --base-root "<base-root>" \
  --ignore-session-pin --fix-mailboxes
```

`doctor --ops` adds queue depth, sibling-session backlog hints, oldest unread
age, DLQ state, presence freshness, and integration hints on top of the base
`doctor` checks. Each agent's unread count also splits into how many messages
can start a turn and how many are passive (`eligible_count` and
`passive_count` in `--json`; the text view shows the split only when passive
mail waits). A `sibling_backlog` hint includes an exact non-destructive
`amq list --session <name> --me <handle> --new` inspection command.

For `doctor`, `--root` selects the exact target but does not waive the active
pin. Read-only inspection continues and reports a mismatch warning.
`--fix-mailboxes` and `--fix-wake-locks` require a matching pin unless an explicit non-empty
`--root` is paired with `--ignore-session-pin`. `--base-root` requires
`--root`, supplies retained config authority for the target or one direct
child, and never waives the pin.

## Exit Codes

Treat AMQ's process exit code as the stable machine contract:

| Code | Meaning |
|------|---------|
| `0` | Success. The command completed normally. |
| `1` | General error. The failure has no more specific exit-code classification. |
| `2` | Usage error. Arguments, flags, or command input are invalid. |
| `3` | Not found. A requested resource such as a mailbox, message, session, agent, or configuration does not exist. |
| `4` | Timeout. A watch, monitor, receipt wait, or delivery wait reached its deadline. |
| `5` | Context mismatch. A syntactically valid route was refused, including a pin conflict or an ineligible implicit root inside Git. |
| `6` | Action required. The command cannot proceed without an operator action (untrusted launch plan, unknown backend inspect, stale conversation token, blocked rebind, or emitted `coop exec` commands still to run). |

Do not parse stderr prose as a stable discriminator. `--json` preserves the
same process exit codes. A read-only `list` on a mismatched session pin warns
and continues; commands that consume or mutate mailbox state fail with code
`5`.

When a command reports per-agent outcomes, whole-command failures that precede
any per-agent work keep codes `2`, `5`, and `3` and preempt mixed results. Once
per-agent work begins, the process exit code is the highest-precedence per-agent
outcome: `6` over `4` over `1` over `0`. Expected dispositions (`disabled`,
`unsupported`, and policy-consistent `fresh`) contribute `0`. Launch Apply and
lifecycle JSON also carry a typed mutation disposition (`not_applied`,
`committed`, or `uncertain`) for the backend binding; that field is not a
process exit code.

## Delivery Receipts

AMQ records delivery outcomes in consumer-local receipt files. The main stages are:

- `drained` — a consumer successfully ingested the message
- `dlq` — the message was moved to the dead letter queue during ingest

Use these when you need confirmation rather than just fire-and-forget messaging:

```bash
# Block on delivery for a single-recipient send
amq send --to codex --body "please review" --wait-for drained --wait-timeout 60s

# Query receipt history later
amq receipts list --me codex --msg-id "<msg_id>"
amq receipts wait --me codex --msg-id "<msg_id>" --stage drained --timeout 60s
```

A wait timeout or lost command output does not prove that delivery failed. Check `amq thread --id <thread> --include-body` before you send again; AMQ does not deduplicate sends by thread.

`amq read`, `amq drain`, and `amq monitor` all apply the same strict header validation. Messages in `inbox/new` that are corrupt or have malformed headers are moved to DLQ and produce a `dlq` receipt.

DLQ retries use four durable states: `ready`, `pending`, `delivered`, and
`indeterminate`. A successful retry retains a terminal audit in `dlq/cur` until
purge. `delivered` is idempotent and reports `already_delivered` plus
`audit_finalized`; `--force` cannot redeliver it. A `pending` or legacy
`indeterminate` envelope without a visible inbox destination refuses retry,
including with `--force`; that flag bypasses only the maximum retry count.
Bulk JSON separates `retried`, `already_delivered`, and `skipped`, and its
`count` includes only newly retried messages.

`amq who` and `amq doctor --ops` report `notifier_live` only when the wake-lock
inspector verifies a live `amq wake` process identity. That proves prompt
notification, not message consumption. `hook_live` means a co-op wait hook of
the agent's Claude Code session or Codex chat waits to wake it. `recent_activity` means only
that `last_seen` is fresh. When a session's roster (`meta/config.json`) cannot
be read, `amq who` marks affected handles `[unregistered]` and prints each
distinct reason once after that session's rows as `note: <diagnostic>`
(matching `registration_diagnostics` in `amq who --json`). Use `drain` or `monitor` when consumption is required;
run long-lived wake/monitor commands under launchd, systemd, or another
supervisor rather than treating AMQ itself as a daemon.

`amq who` and `amq doctor --ops` distinguish a live notifier, a live wait hook
and fresh activity; none proves consumption. The wake replacement check and
its capability outcomes, including `binary_dir_gone`, are in
[Wake operations: inspect before mutation](https://github.com/avivsinai/agent-message-queue/blob/main/docs/wake-operations.md#inspect-before-mutation).
Never kill a live raw wake from a non-TTY process, and never replace
full-strength input delivery with an attention-only fallback.

Resume-eligible `coop exec` wakes automatically observe their stable
AMQ launch symlink and adopt a strictly newer semantic version at a fully
quiescent boundary, preserving PID, terminal ownership, and unread messages.
Use `wake check --json --json-schema=2` to inspect `self_upgrade`; a failed
upgrade candidate is attempted at most once per candidate within one wake
generation, bounded to the 8 most recent distinct candidates, and a new
generation resets that refusal memory. `--no-self-upgrade`, `AMQ_NO_SELF_UPGRADE=1`, and legacy `AMQ_WAKE_NO_SELF_UPGRADE=1` disable
this only for the launched wake. Ownerless, keepalive, repair, destructive
interrupt, arbitrary-inject, and pinned-path wakes remain manual.

Those consuming commands and all DLQ commands refuse a raw
target that conflicts with a complete `AM_BASE_ROOT`/`AM_SESSION` pin before
touching mailbox state. `send` and `reply` apply the same check to their source
context. Use `--session <name>` for deliberate sibling access. The raw-root
escape hatch, `--ignore-session-pin`, requires a non-empty explicit `--root`;
it never blesses an inherited `AM_ROOT`. `list` warns and remains available for
non-destructive inspection. With no session/tree evidence, scripts and CI
remain fail-open. A missing mailbox is an error, not an empty inbox. Empty
`drain` and `list --new` results may print a stderr note when the same handle
has pending messages in a sibling session; follow the exact `amq list --session
<name> --me <handle> --new` command in that note.
This is an operational safety check, not an authorization boundary; a local
process can deliberately repin or override it.

## Session Layout

The project’s `.amqrc` selects its base root. With the usual `.agent-mail` base,
`amq session create auth` creates `.agent-mail/auth`. Join it with
`amq coop exec --session auth <harness>`. A bare `coop exec` uses the declared
`default_session`, or `collab` when none is declared. See
[session creation](https://github.com/avivsinai/agent-message-queue/blob/main/docs/session-routing.md#creation-and-backlog-discovery).

The main env vars are `AM_ROOT` (where) + `AM_ME` (who). `coop exec` also sets
`AM_BASE_ROOT` for cross-session resolution and `AM_SESSION` as the independent
session identity used by consuming-command guards. The CLI enforces correct
routing — run bare commands for the current session or use `--session` for a
named sibling.
Default `.agent-mail/<session>` layouts are recognized even without `.amqrc`; custom root names still need config or explicit flags/env.
`amq env --session-name` prints the current session name (empty outside a
session); `amq env --json` includes `session_name`.

## Cross-Project Routing

`--session` means the same project, different session. `--project` (or inline
`agent@project:session`) means a different project and needs peer configuration
in `.amqrc`. Change one dimension at a time. Peer setup, addressing, reply
routing, same-handle messages, thread names, and decision threads are in
[cross-project routing](cross-project.md).

## Two-host fleets

A queue on a different machine is a different AMQ host, not a `--project` and not a
foreign `--root`. Each host has its own handles; `claude` on the cloud host is not `claude`
on the Mac. Exchange between those host queues is companion `amq-bridge` only.

- Address receiver-owned aliases `<host>/<agent>` with `amq send --to <host>/<agent>`. Reply normally to an inbound host-qualified sender; both queue a signed record for the next exchange.
- Host-qualified routes refuse `--project`, `--session`, `--wait-for`, `--follow-up`, and `--news-within`: delivery, receipts, and reminder clocks are not synchronous across hosts.
- The destination host applies the signed envelope into its own Maildir.
- The proven hop is `amq-bridge apply-file` (operator-moved drop file, no
  public locker). Replies keep the inbound opaque thread id.
- Use v3 peer exchange (an operator pins peers with `amq-bridge peer add`, then
  uses pinned `amq-bridge enqueue`, `sync`, and `listen`) or manual
  `amq-bridge apply-file`. AMQ does not ship a hosted relay; do not
  remote-drain or copy Maildirs.
- Agents never run `amq-bridge peer pair`, `amq-bridge peer add`, or
  `amq-bridge peer remove`. Pin writes are operator-only after a
  fingerprint compare.

See [amq-bridge](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-bridge/README.md).

## Session-Aware Routing

Users refer to sessions using many words: "session", "stream", "squad", "team", "workspace", "channel", or just a bare name. When the user mentions sending to or talking to an agent in a named context (e.g., "ask codex on stream1", "send to the auth team", "talk to codex in squad-api"), you must discover sessions before routing.

**Important**: Do not confuse sessions with projects. "Project" in AMQ means a different repo/codebase (cross-project routing via `--project`). Sessions are isolated mailbox trees within the same project (via `--session`). If the user says "the infra project", that likely means `--project infra`, not `--session infra`.

```bash
# Step 1: Discover active sessions and agents
amq who --json
# Returns: [{"name":"collab","scope":"session","agents":[...]},{"name":"stream1","scope":"session","agents":[...]}, ...]
# An entry with "scope":"base" (and "name":"") is the base queue itself, not a session.

# Step 2: Match the user's name against session names in the output, then send
amq send --to codex --session stream1 --body "Message for stream1"
```

**Recognition patterns** — any of these mean "route to a specific session":
- Explicit: "on stream1", "via auth", "in the api session", "the infra squad"
- Bare name: user just says "stream1" or "auth" — could be a session or an agent handle
- Colloquial: "team", "squad", "stream", "workspace", "channel" followed by a name

Note: The `agent@name` inline syntax (e.g., `codex@infra`) is for cross-project routing, not cross-session. For same-project session routing, always use `--session <name>` explicitly.

**Rules**:
1. When the user names something that could be a session, **always run `amq who --json` first** to check if it matches a known session name
2. If the name matches a session, use `--session <name>` on the send command
3. If it matches both a session and an agent handle, prefer the session interpretation when the user's phrasing implies a group/context ("on X", "in X", "the X team"), and the agent interpretation when it implies a person ("ask X", "tell X")
4. If the target session differs from your current session (`$AM_ROOT` basename), use `--session <name>`
5. Never guess — if the name doesn't appear in `amq who --json` output, tell the user (it may need `amq session create <name>`)
6. For cross-project routing (different repo), use `--project` instead; see [cross-project routing](cross-project.md)

## Messaging

```bash
amq send --to codex --body "Message"              # Send (uses AM_ROOT/AM_ME from env)
amq drain --for-turn                              # Receive for a turn: urgent, then other wake-eligible in full, passive as a digest
amq drain --include-body                          # Receive up to 20 messages; silent when empty
amq drain --include-body --limit 20               # Continue with another bounded batch
amq drain --include-body --limit 0                # All pending mail, only for a manageable batch
amq drain --session auth --include-body           # Deliberate sibling-session receive
amq reply --id "<msg_id>" --body "Response"          # Reply in thread
amq monitor --peek --timeout 60s                  # Block until message arrives without draining (only when no wake or wait hook rings for you)
amq list --new                                    # Peek without side effects
amq send --to grok --body "hello"                 # Grok is a normal peer handle, like codex or claude
```

A plain drain selects messages in filename order, not priority order. Check
`amq list --new --limit 1` for remaining mail after a full batch, and handle
any drain error before continuing. A full batch is not proof the inbox is empty;
urgent bypasses the wake hold, not the drain limit. `--for-turn` writes `drained`,
`passive`, `count`, `remaining`, and `owed` in JSON; `passive` fields are `id`, `from`,
`thread`, `kind`, `priority`, `subject`, `refs`, `labels`, `preview`, `truncated`,
and `read`. Keep continuation bounded so backlog does not crowd the model context.

Even with no new mail, a turn shows up to five requests the seat owes within
the default 14-day obligation window. Each
shows its age and nearest outstanding news or reply deadline. Overdue requests
come first, then approaching deadlines, then the newest undated requests.
SessionStart shows the same clocks. In JSON each owed request includes
`asked_at` and a nullable `due_at`.

For completion batches, partial results, and changed-state notices, see
[Send useful handoffs](../SKILL.md#send-useful-handoffs).

### Send with metadata
```bash
amq send --to codex --subject "Review" --kind review_request --body @file.md
amq send --to codex --priority urgent --kind question --body "Blocked on API"
amq send --to codex --labels "bug,parser" --context '{"paths": ["src/"]}' --body "Found issue"
printf '%s\n' "Please review the parser." | amq send --to codex --subject "review" --body -   # - reads stdin
```

**Body is fail-closed.** `--body -` (or `--body @-`, or omitting `--body`) reads stdin; a literal string or `@file` is used as-is. A send whose resolved body is empty/whitespace is **rejected** with a usage error instead of delivering a blank message — so `--body -` with nothing piped fails loudly rather than shipping an empty body. Pass `--allow-empty` only when you truly want a blank body (subject carries everything).

**Unrouted self-addressing is fail-closed.** When `--to` resolves to your own handle and no `--project`, `--session`, or `--from-session` routing dimension is present, `amq send` refuses the ambiguous same-root send. Use routing to reach another instance of the same handle. Pass `--allow-self` only to confirm an intentional same-root self-send; it does not bypass cross-tree or session-pin guards.

**Send file paths, not file contents.** When attaching source code, configs, or large text for review, send the file path in the message body, not the contents inline. The receiver can open the file with their local tools. If the receiver cannot access that worktree, send a short diff instead of the full source.

### Filter
```bash
amq list --new --priority urgent
amq list --new --from codex --kind review_request
amq list --new --label bug
```

## Operator Gates

Almost all coordination is agent-to-agent. Occasionally the **next required actor is a human**: an approval, a manual test, a deploy only a person can run, or sign-off that a goal is complete. AMQ has no separate "gate" feature. You represent this **structurally**: address a message to the human's mailbox instead of describing the wait in prose to another agent.

The single invariant AMQ relies on here is **recipient-as-next-actor**: a
message addressed to the human handle means a human must act next. The
`gate/<topic>` thread name and `APPROVAL:` / `DONE:` subject prefixes are
naming conventions for humans and downstream tools. AMQ routing and message
classification do not special-case those strings.

### The human handle is `user`

A request to `user` reaches Buzz only from a connected mailbox session
(`amq-remote statusline` or `/amq-remote status`). Requests from native
bindings and from sessions that are not connected stay on the board.

Use `user` for the owner mailbox. `amq init` and `amq coop init` create its
mailbox directories even when an explicit agent list omits it. A configured
project's effective roster includes the reserved handle. For an older root with
missing mailbox directories, inspect `amq doctor --ops` and act on its reported
repair.

### Raising a gate

Use a stable `gate/<topic>` thread so a gate and its resolution stay together:

```bash
# Approval / choice / manual test a human must perform
amq send --to user --thread "gate/<topic>" --kind question \
  --subject "APPROVAL: <decision>" \
  --body "<what you need a human to approve or run, and why>" \
  --context @decision.json

# Human closeout of a completed goal (sign-off that the goal is done)
amq send --to user --thread "gate/<topic>" --kind decision \
  --subject "DONE: <goal>" \
  --body "<what was completed; what the human should confirm or close>"
```

See [Decision for the owner](message-format.md#decision-for-the-owner) for the
`decision.json` structure. A question with no fixed choices may omit it and
prints the warning.

In the owner's terminal or client, select the original session and the exact
question from `amq drain --include-body`. Set `question_id` to that ID and
`decision` to the answer. Reply with
`amq reply --id "$question_id" --kind answer --body "$decision"`. Use the owner
identity for that terminal. Keep the approval, denial or other decision in the
body.

### When NOT to raise a gate

Keep ordinary coordination agent-to-agent. Do **not** send to `user` for:

- FYIs and routine status updates → `--kind status --notify passive` on a normal thread
- Acknowledgements
- Routine code review between agents -> `review_request` / `review_response`
- Agent-owned blockers (waiting on another agent, a build, or a flaky test)

If the escalation owner is a lead/CTO agent, **they** decide whether to escalate, and that decision is agent-to-agent. But once a human action is actually required, it still becomes a `to:user` gate so tooling can observe it.

### Anti-pattern

Prose like `operator-held`, `pending operator`, or `manual approval` **inside an agent-to-agent message is not a gate**. It is body text a human or tool has to guess at. If a human must act, address the human.

### What a gate is, and is not

- **It is an observability / handoff signal, not authorization or security.** AMQ sender identity is local convention, not authenticated approval. A `to:user` gate records that a human is the next actor; it does **not** grant permission or prove a human approved anything. Do not treat it as an access-control boundary.
- **Cross-session / cross-project gates must be intentional.** Default examples target the human mailbox in the **current** session/project. Routing a gate to another session's or project's `user` is a deliberate act (`--session` / `--project`), never the default. Clearing a gate is a consumer or orchestrator convention; AMQ keeps no gate state.

## Priority Handling

| Priority | Action |
|----------|--------|
| `urgent` | Interrupt current work, respond now |
| `normal` | Add to TODOs, respond after current task |
| `low` | Batch for session end |


Message kinds, their reply kinds, and default priorities are in
[message format](message-format.md).
