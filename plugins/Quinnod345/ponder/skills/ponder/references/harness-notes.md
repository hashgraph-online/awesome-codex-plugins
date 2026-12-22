# Harness notes - Claude Code, claude.ai, Codex, and OpenClaw

This skill is one self-contained folder: `SKILL.md`, the references, the lens packs, and the engine
itself (`lib/cli.js`). It needs Node.js 20+ and nothing else - no npm packages, no database, no
network. Everything here is the set of differences that actually change what you type.

## Install

Pick the line for your harness. Each one installs the same folder.

| Harness | Install | How `ponder` runs |
|---|---|---|
| Claude Code 2.1.275+ | `/plugin install ponder --marketplace Quinnod345/ponder` | The plugin's `bin/` is on PATH, so `ponder` works by name. |
| Claude Code, older | `/plugin marketplace add Quinnod345/ponder`, then `/plugin install ponder@ponder` | Same. |
| claude.ai or Claude Desktop | Upload `ponder-skill.zip` (the `ponder/` folder zipped) under Settings, Capabilities, Skills | `node <skill folder>/lib/cli.js` in the code-execution sandbox, if it has Node 20+. |
| Any harness, from a shell | `curl -fsSL https://raw.githubusercontent.com/Quinnod345/ponder/main/install.sh \| sh` | Links `ponder` into `~/.local/bin`. |
| By hand | Copy `skills/ponder` into the harness's skills folder (`~/.claude/skills/ponder` for Claude Code, `~/.agents/skills/ponder` for Codex and other agents; one copy per root, because Codex lists a skill twice when it is in both `~/.agents/skills` and `~/.codex/skills`) | `node ~/.claude/skills/ponder/lib/cli.js` (adjust the path). |

`install.sh` keeps one checkout (an existing `~/code/ponder` if you have one, otherwise
`~/.local/share/ponder`; set `PONDER_CHECKOUT` to choose) and **symlinks** it everywhere, so pulling
the checkout updates every harness at once. It uses git when it is installed and a plain tarball
download when it is not. Re-running is safe: it replaces its own symlinks and refuses to clobber a
real directory. `ponder install --copy` copies the folder instead of linking it.

`bin/ponder` at the repository root is a POSIX `sh` shim, not JavaScript. That is deliberate: an
extensionless JS file trips Node's module resolution. It walks its own symlink chain before
`exec node …/skills/ponder/lib/cli.js "$@"`, because without that a `ponder` symlinked onto PATH
would look for its engine next to `~/.local/bin`. Do not "fix" either part.

### Front matter

Only two keys, `name` and `description`, because those are the only two every harness reads the
same way. Codex understands an optional `metadata:` block while Claude Code reads the same keys at
the top level, so a `metadata:` block would make two installs of one file behave differently. This
skill has none.

Two more rules bite silently - a skill that breaks either one simply does not load:

- **YAML.** A plain scalar cannot contain `: ` (colon-space). The `description` is a long line of
  quoted trigger phrases, and one stray colon-space makes the whole block unparseable.
- **Length.** claude.ai caps `description` at 1,024 characters and `name` at 64, and the folder name
  must match `name`.

The conformance suite checks all three (`./test/conformance.sh -f install`), so run it after any
edit to the front matter.

### Checking the install

```sh
ls -l ~/.claude/skills/ponder           # a symlink or a copy of the skill folder
head -4 ~/.claude/skills/ponder/SKILL.md # front matter intact
ponder doctor                           # node, lenses, and where sessions will be stored
```

In **Claude Code**, the skill then appears in the available-skills list; `/ponder` invokes it, as does
the Skill tool with `skill: "ponder"`. In **Codex**, skills under `~/.agents/skills` (or `$CODEX_HOME/skills`,
default `~/.codex/skills`) are picked up on the **next turn** after installation, not the current one - if it
does not fire immediately, that is why.

## Invocation

Both harnesses model-invoke skills from the `description`, and both take an explicit `/ponder`. The
practical difference: Claude Code surfaces the skill list to the model every turn, so a trigger
phrase reliably fires mid-conversation. In Codex, a skill invoked deep in a long session sometimes
needs the explicit `/ponder` - if the user says "keep pondering" and nothing loads, read the SKILL.md
by path and carry on rather than debating it:

```sh
cat ~/.agents/skills/ponder/SKILL.md
```

## Subagents and fan-out

| | Claude Code | Codex |
|---|---|---|
| In-process subagents | **Agent tool.** Multiple calls in one message run in parallel. Returns text to the parent. | None. |
| Very large sweeps | **Workflow tool** - handles batching, retries and collection better than hand-rolled parallel agents. | None. |
| Subprocess agents | possible, rarely worth it | **`codex exec`** - the primary mechanism |
| Background | Bash tool `run_in_background`, plus Monitor to wait on a condition | `&` + `wait`, or `nohup … &` and poll the output file |

`codex exec` flags that matter for fan-out:

```sh
codex exec -C "$PWD" \
  --sandbox workspace-write \
  --skip-git-repo-check \
  -o .ponder/tmp/batch-3.txt \
  "…prompt…"
```

- `-C, --cd <DIR>` - working root for the child.
- `-s, --sandbox read-only|workspace-write` - the child's own sandbox, independent
  of yours.
- `--add-dir <DIR>` - extra writable directory, needed if the session state lives outside the workspace.
- `-o, --output-last-message <FILE>` - writes the child's final message to a file. **This is what makes
  fan-out collectible.** Have the child write its JSONL to disk anyway and return only the path plus a
  count; then `-o` is your receipt, not your payload.
- `--output-schema <FILE>` - a JSON Schema for the final response, when you want the shape enforced.
- `--json` - event stream as JSONL on stdout, for progress monitoring.
- `--ephemeral` - no session files on disk, for throwaway batches.

Two of those are load-bearing rather than optional, and both were checked against
codex-cli 0.147.0:

- **`--skip-git-repo-check` is not paranoia.** Without it the child refuses before doing any work -
  `Not inside a trusted directory and --skip-git-repo-check was not specified`, exit `1`. Fan out over
  a subject that is not a git checkout and every batch dies at once, identically and instantly, which
  reads like a prompt problem and is not one.
- **`codex exec` reads stdin even when the prompt is an argument** (`Reading additional input from
  stdin...`). Backgrounded with `&` it inherits the parent's stdin, so redirect it: `… </dev/null &`.
  From `/dev/null` it takes the EOF and carries on; from a pipe nobody closes it does not.

`codex exec` starts a **fresh session**. It inherits none of your context, and it loads its own
`AGENTS.md` chain from `-C`. Everything the batch needs goes in the prompt or in a file it can read.

### Concatenating batch outputs safely

Two failure modes bite when collecting JSONL from parallel batch agents:

1. **Always call `process.stdin.setEncoding("utf8")` when wrapping JSONL into `findings.json`.** Without it, stdin chunks arrive as raw buffers and each buffer is stringified independently, so a multi-byte UTF-8 character straddling a 64 KB read boundary is corrupted into `U+FFFD` replacement characters with a clean exit code.
2. **Stage batch files in `.ponder/tmp/batch/` and write the concatenated file to `.ponder/tmp/`.** Never run `cat .ponder/tmp/deltas-*.jsonl > .ponder/tmp/deltas-2.jsonl` in the same directory: on a retry, the glob matches its own output file `deltas-2.jsonl`, which either fills the disk in a self-reading loop (if batch 1 sorts before the target) or truncates the file before reading it. Always keep batch shards in `.ponder/tmp/batch/deltas-2-*.jsonl` and redirect to `.ponder/tmp/deltas-2.jsonl`.

## The session lock

**The engine locks. Do not architect around a lost-update race - there isn't one.** Earlier revisions
of this file said the opposite and told you to defend against a hazard that does not exist. Here is
what actually happens, read out of `lib/session.js` and reproduced.

`lockSession()` takes an exclusive lock on the session directory before any command that writes
state: `units`, `predict`, `grade`, `deliberate`, `delta`, `judge`, `decide`, `apply`, `abort`, and
`verify --repair`. The read-only commands - `status`, `report`, `list`, `doctor`, and a plain
`verify` - take no lock, so you can always ask where a session is even while a pass is being written
into it. `verify` is the only command whose locking depends on a flag, for the obvious reason: with
`--repair` it rewrites the state files, without it it writes nothing at all.

| | |
|---|---|
| Mechanism | `open(.ponder/<slug>/.lock, 'wx')` - atomic create-exclusive. The winner writes its pid and a timestamp into the file; the file's *existence* is the lock |
| Contending command | polls every 60 ms (`Atomics.wait`, no CPU spin) for up to **10 seconds** |
| Wait exhausted | exits **`1`**: `another ponder command is already working on <slug>.` - and names the lock file |
| Stale reclaim | a `.lock` whose mtime is older than **120 seconds** is deleted and taken. This is what covers a `kill -9` |
| Normal release | `unlink` when the command finishes, plus a process `exit` hook for `process.exit()` |
| Unlockable store | if the lock cannot be created for any reason other than `EEXIST`, the command runs without one. A safety net must not become a new way to fail |

**What the loser of a real race sees.** Two `ponder delta` calls fired at the same pass, measured:

```
A rc=2   error out of order: "ponder delta" satisfies revise, but this session owes judge.
B rc=0   ponder delta - pass 1, 1 delta applied
```

The lock serialises them and the phase machine finishes the job. B takes the lock, applies its batch,
and advances the phase from `revise` to `judge`. A waits a few milliseconds, takes the lock, reloads
`session.json` from disk - and now owes `judge`, so its `ponder delta` is out of order and exits `2`
without applying anything. The ledger grew by exactly one line, `findings.json` agrees with it, and
the phase advanced exactly once. Two `ponder decide` at once record one pass, not two. Two
`ponder start` on one slug: `mkdir` without `recursive` is the atomic claim, so the second exits `1`
with `session "<slug>" already exists`.

The conformance suite pins this: **45 checks** in `concurrency: racing deltas have exactly one winner`
and 14 more in `concurrency: racing decisions and starts have one winner too`, run over three fresh
sessions because a lock-free engine only loses the race some of the time. Making `lockSession` a
no-op fails both.

**What this means for fan-out.** The rule is unchanged - *only the parent runs `ponder`* - but the
reason is sequencing, not corruption. A race has a winner and a loser, and **the loser's work is
refused, not merged**. A subagent that calls `ponder delta` and does not check its exit code will
report success while its entire batch went nowhere. So: batch agents write JSONL to disk and return a
path plus a count, the parent concatenates, and the parent makes one call. That also keeps `f-NNNN`
assignment and the ledger in one place, which is where they belong.

Two practical notes. The 10-second wait is generous against a command that finishes in well under a
second, but with the optional OCA bridge switched on, a command stuck on a slow bridge call (5 s per call) can outlast it - if a queued
command exits `1` on the lock, re-run it rather than deleting the file. And delete a `.lock` by hand
only when you know the process that made it is gone; otherwise wait, or let the 120-second stale
reclaim do it for you.

## Sandboxing

Ponder writes only to its session store (`<project>/.ponder/`, or `~/.ponder/` when the project is
not writable) and needs no network, so sandboxes mostly do not matter. The cases that do:

- **Claude Code:** the Bash tool may be sandboxed. Writes into the project tree are fine.
- **claude.ai code execution:** sessions live in the sandbox's working directory and are gone when
  the conversation ends. Run `ponder report` before you finish and hand the user the report.
- **Codex `workspace-write` (including any `codex exec -s workspace-write` you spawn):** writes
  outside the workspace are blocked, so the `~/.ponder/<slug>/` fallback fails. Keep the session in
  the project with `ponder start --project "$PWD"`, or widen the child's sandbox with
  `codex exec --add-dir ~/.ponder`. `--add-dir` is a **`codex exec`** flag, not a ponder one;
  `ponder start --add-dir` exits `1` with `unknown flag --add-dir`.
- **Codex `read-only`** cannot run a pass at all - every command in the loop writes state. The
  commands that write nothing (`status`, `list`, `verify` without `--repair`) still work, which is
  enough to see where a session stands but not to move it.

Rule of thumb: run `ponder doctor` first in any unfamiliar harness, inside the sandbox that will run
the loop. It reports node, the lenses, and which store roots are writable.

The optional OCA bridge (`PONDER_OCA=auto`) is the one part that wants the network: it talks to a
Postgres over `psql`. In a sandbox without network it degrades to nothing and logs to
`.ponder/<slug>/oca.log`; the loop runs identically. It is off unless someone turns it on.

## Context and compaction

Claude Code compacts long sessions, and a compaction is the single most likely way a long ponder
dies. Codex has no compaction guarantee and a smaller effective working window in practice. The
mitigation is the same in both and it is already built in: state lives in files, and every command
prints `NEXT:`. After any loss, `ponder status` tells you what you owe; `.ponder/<slug>/ledger.jsonl`
tells you everything every pass did and why.

Practical consequence for Codex specifically: prefer sequential batches that write JSONL to disk and
drop the detail, over holding 40 units' worth of code in one context. The disk is the memory.

## Paths

Skill-relative paths (`references/protocol.md`, `lenses/ui.md`, `lib/cli.js`) resolve from the
skill folder, wherever the harness put it - `~/.claude/skills/ponder/`, `~/.codex/skills/ponder/`, a
plugin cache, or a claude.ai sandbox. In Claude Code, `${CLAUDE_SKILL_DIR}` in SKILL.md is that
folder. Anywhere else, `ponder doctor` prints it on its `engine` line.

Session state goes in `<project>/.ponder/`. It is plain JSON and JSONL. Commit it when the ledger is
worth keeping across branches and machines - that history is the point of the append-only design -
otherwise add `.ponder/` to `.gitignore`. Do not commit `.ponder/tmp/`.

## Known bites

- **`codex exec` hangs with no output, including `--version`.** Seen on macOS when codex is
  launched over SSH or tmux: a macOS Gatekeeper/amfid block keyed to the install path. Run a
  clean-path copy of the binary instead.
- **A queued command that exits `1` on the lock.** Not corruption - the session lock did its job and
  the wait ran out. Re-run the command. See [The session lock](#the-session-lock); do not delete a
  `.lock` file unless the process that wrote it is gone.
- **A skill edit that does not take effect.** Harnesses read SKILL.md at load; edit the copy the
  harness actually loads (or the checkout it links to) and start a new turn - in Codex, a new session.
- **`ponder: command not found`.** The skill is installed but nothing put `ponder` on PATH. Run
  `node <skill folder>/lib/cli.js` instead, or add `~/.local/bin` to PATH after `install.sh`.
