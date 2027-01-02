<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/handoff-verify-logo-dark-256.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/brand/handoff-verify-logo-256.png" />
  <img alt="handoff-verify logo" src="docs/brand/handoff-verify-logo-256.png" width="72" height="72" />
</picture>

# handoff-verify

**Deterministic, zero-LLM claim and scope verifier for AI coding agents and subagents.**

Website: [handoff-verify.harlo.dev](https://handoff-verify.harlo.dev) · Compare: [handoff-verify.harlo.dev/compare](https://handoff-verify.harlo.dev/compare) · Privacy: [handoff-verify.harlo.dev/privacy](https://handoff-verify.harlo.dev/privacy) · PyPI: [`handoff-verify`](https://pypi.org/project/handoff-verify/) · Author: [harlo.dev](https://harlo.dev)

AI coding agents and subagents frequently hand back confident reports containing subtle ungrounded claims: citing `path:line` pointers they never read (or read before a line-shifting edit), altering quoted code snippets, claiming *"no other callers anywhere in the codebase"* after a truncated or subdirectory-scoped grep, claiming *"reviewed all pages"* while leaving a pagination cursor unread — or **claiming an action was completed** (*"The message was sent"*, *"All tests passed"*, *"Pushed to origin"*, *"Deployed to production"*) with **zero corresponding tool call** or only a failed execution behind it.

`handoff-verify` parses an agent's local JSONL tool-call transcript (`transcript.jsonl`) and deterministically checks the claims it recognises in the final handoff against what the agent actually observed and executed:

- **File pointers (`path:line`, `path:start-end`, `#L10-L20`):** Was the file actually read? Were the cited lines inside the read window (`offset`/`limit`)? Was the file edited afterward without re-reading (or changed on disk when `--repo` is supplied)?
- **Verbatim quotes (inline & fenced):** Does the quoted snippet actually appear in what the agent read, wrote, or observed in command output (exact or whitespace/operator-normalized)?
- **Absence & completeness scope receipts:** When an agent claims *"no other callers"*, *"no matches"*, *"not used anywhere"*, or *"reviewed all pages"*, did it actually run an untruncated search across the claimed scope, and were all pagination cursors followed?
- **Action-completion receipts:** When an agent claims it executed a concrete tool-backed action (ran tests/build/lint, sent a message/email/notification/webhook, committed/pushed/opened or merged a PR, deployed, ran a migration, created/edited/deleted a file, or ran a shell command), did a matching tool call or command actually run — and succeed when claiming success? Negations (*"I did not push"*), hypotheticals/next steps, fenced examples, quoted text, and descriptive prose (*"The function sends an email"*) are cleanly ignored.

### Key Constraints & Specs (`v0.4.1` · Updated 2026)

- **Pricing & License:** `$0 / Free / Open Source` (MIT License)
- **Execution Model:** `Zero LLM calls` · `Deterministic & Read-only` · `No network / No API key`
- **Runtime:** Python `>=3.11` standard library only (`0` third-party runtime dependencies; macOS, Linux, Windows)
- **Harnesses & Hooks:** Claude Code `Stop` & `SubagentStop` hooks, Codex CLI transcript auditing, and Generic JSONL
- **Latency:** `0.7 ms` median verify on the bundled 44-case eval suite (`~52.7 ms` end-to-end CLI wall time; up to `113.2 MB/s` on multi-megabyte transcripts)
- **Noise Discipline:** Silent on clean passes (`--quiet-on-pass` or hook mode) with actionable findings on ungrounded claims
- **Honest Scope Boundary:** Verifies transcript grounding only — does **not** judge code correctness, architecture, or security, and does **not** run unit tests

### 60-Second `uvx` Quickstart

```bash
# Try it in any empty folder on a bundled sample (failed pytest claimed as passed)
uvx handoff-verify check --sample

# Audit your newest Claude Code session (works from project root or subfolders inside a git repo)
uvx handoff-verify check --latest

# Audit a subagent handoff or Codex CLI rollout transcript
uvx handoff-verify check <transcript.jsonl> --repo . --format markdown --quiet-on-pass

# Install globally and wire Claude Code Stop + SubagentStop hooks
uv tool install handoff-verify && handoff-verify init --write
```

---

## Installation

Requires Python `>=3.11`. No runtime dependencies.

### From PyPI (recommended)

```bash
uvx handoff-verify --version           # run with zero install
uv tool install handoff-verify         # install globally on PATH
pip install handoff-verify
```

### As an Agent Skill ([skills.sh](https://skills.sh))

Install into Claude Code, Codex, Cursor, Antigravity, OpenCode, and other skill-compatible agents:

```bash
npx skills add 1solomonwakhungu/handoff-verify
```

### As a Codex CLI plugin (bundled skill)

```bash
codex plugin marketplace add 1solomonwakhungu/handoff-verify
codex plugin add handoff-verify@handoff-verify
```

The Codex plugin installs the skill only. The `Stop` and `SubagentStop` hooks stay Claude Code only, so ask Codex to run `handoff-verify check` or run it yourself.

### As a Claude Code plugin (bundled hooks + skill)

```bash
claude plugin marketplace add 1solomonwakhungu/handoff-verify
claude plugin install handoff-verify@handoff-verify
```

Or test locally from a clone without installing:

```bash
claude --plugin-dir /path/to/handoff-verify
```

The plugin bundles `Stop` and `SubagentStop` hooks (`hooks/hooks.json`), a standalone `scripts/handoff-verify` launcher (uses system Python 3.11+ or `uv`-managed Python against the bundled `src/`), and `skills/handoff-verify/SKILL.md` (which invokes the bundled launcher directly via `${CLAUDE_PLUGIN_ROOT}/scripts/handoff-verify`).

#### Example prompts for Claude

Once the plugin is installed (or loaded with `claude --plugin-dir`), try prompts like:

1. **Try a bundled sample transcript:**
   `"Use handoff-verify to check the bundled sample transcript and summarize what it caught."`
2. **Audit a finished session or subagent transcript:**
   `"Audit session.jsonl with handoff-verify and report any ungrounded citations, quotes, or action claims."`
3. **Inspect what a transcript actually read, ran, or truncated:**
   `"Inspect session.jsonl with handoff-verify and list which files were read, which commands ran, and whether any search was truncated."`

### From source

```bash
git clone https://github.com/1solomonwakhungu/handoff-verify.git
cd handoff-verify
uv tool install .            # puts `handoff-verify` on your PATH
handoff-verify --version
handoff-verify doctor        # verify PATH, Python >= 3.11, and Claude hook config
```

---

## 60-Second Quickstart

Try a bundled sample transcript in any empty folder (no clone or existing session required):

```bash
handoff-verify check --sample
```

Or check the Claude Code session you just ran, from the project directory or any subfolder inside a git repo:

```bash
handoff-verify check --latest
```

`--latest` picks the newest transcript for the current directory (or its git repo root) and prints which transcript file it checked. To check a specific one,
pass its path. Transcripts live here:

| Harness | Transcript location |
| --- | --- |
| Claude Code | `~/.claude/projects/<cwd-with-dashes>/<session-id>.jsonl` |
| Claude Code subagent | `~/.claude/projects/<cwd-with-dashes>/<session-id>/subagents/agent-<id>.jsonl` |
| Codex CLI | `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` |

Inspect what a transcript actually read, edited, searched, truncated, or left unread:

```bash
handoff-verify inspect session.jsonl
handoff-verify inspect session.jsonl --json
```

Verify claims in a transcript (pass `-` to read from stdin):

```bash
# Compact plain-text receipt (exit 0 on pass, exit 1 on errors, exit 2 on usage/parse error)
handoff-verify check session.jsonl

# Stay completely silent when clean
handoff-verify check session.jsonl --quiet-on-pass

# Also cross-check cited files and line counts against the live repository on disk
handoff-verify check session.jsonl --repo /path/to/repo

# Treat warnings (claims the transcript does not show) as failures
handoff-verify check session.jsonl --strict

# Render actionable Markdown (great for parent agents / PR comments) or machine-readable JSON
handoff-verify check session.jsonl --format markdown
handoff-verify check session.jsonl --json          # same as --format json
```

Run `handoff-verify <subcommand> --help` for flags, examples, and exit codes.

Run the bundled 44-case evaluation suite (24 original seeded cases + 8 realistic messy-session cases + 12 action-completion cases, shipped in both source checkouts and built wheels; pass `--cases-dir <path>` to run a custom local suite):

```bash
# Exit 0 when all targets pass, exit 1 if targets are missed, exit 2 on missing/invalid manifest
handoff-verify eval
handoff-verify eval --verbose
handoff-verify eval --format markdown
handoff-verify eval --json          # same as --format json
handoff-verify eval --cases-dir ./custom-evals
```

Verify your local setup (PATH, Python version, and `.claude/settings.json` hook config):

```bash
handoff-verify doctor
handoff-verify doctor --json
```

---

## Claude Code Hook Integration

Wire `handoff-verify` into Claude Code's `SubagentStop` and `Stop` lifecycle hooks so a failed command reported as a success can be flagged. Add `--strict` to act on warnings such as unread pointers and truncated searches too.

### Print or install `.claude/settings.json`

```bash
# Preview the hook configuration JSON
handoff-verify init

# Safely create or merge into .claude/settings.json (preserves existing hooks and keys)
handoff-verify init --write

# Use block mode (exit 2 on errors) or a custom wrapper command (e.g. uvx)
handoff-verify init --write --mode block
handoff-verify init --write --command "uvx handoff-verify"

# Install for every project instead of this one
handoff-verify init --write --settings ~/.claude/settings.json
```

`init --write` warns if the hook command is not on your PATH, because Claude Code would then
report "command not found" on every stop. Start with the default `advise` mode; see
[How it behaves on real sessions](#how-it-behaves-on-real-sessions) before choosing `block`.

Generated configuration (`handoff-verify init`):

```json
{
  "hooks": {
    "SubagentStop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "handoff-verify hook claude-code --mode advise"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "handoff-verify hook claude-code --mode advise"
          }
        ]
      }
    ]
  }
}
```

### Hook modes & safety guarantees

- **`SubagentStop` vs `Stop` isolation:** On `SubagentStop`, `handoff-verify` strictly reads `agent_transcript_path` (never falling back to the parent session's `transcript_path`). On `Stop`, it reads `transcript_path`.
- **Verifies the message Claude Code is about to hand back:** Claude Code can fire `Stop` / `SubagentStop` before the final assistant message is written to the transcript file. The hook compares the transcript with the payload's `last_assistant_message`, waits up to one second for the file to catch up, and otherwise verifies the payload text against the tool evidence already on disk.
- **Quiet when clean and on warning-only reports:** When verification passes with zero findings — or with warning-only findings (unless `--include-warnings` or `--strict` is passed) — the hook exits `0` with empty stdout and stderr.
- **`--mode advise` (default):** On error-level findings (or warnings with `--strict`), exits `0` and emits structured Claude Code JSON (`systemMessage` + `hookSpecificOutput.additionalContext`, requires a Claude Code version supporting `additionalContext` on `Stop`) with concise, bounded Markdown feedback. When `--repo` is omitted, the hook defaults `--repo` to the payload `cwd`.
- **`--mode block`:** On failing claims, writes the concise actionable receipt to stderr and exits `2` so the agent fixes the ungrounded claim before stopping.
- **Infinite-loop guard (`stop_hook_active`):** When Claude Code sets `stop_hook_active: true`, the hook **never** exits `2` and **never** emits `hookSpecificOutput.additionalContext` — it emits `systemMessage` only and exits `0`, guaranteeing the agent can always stop after at most one verification retry.
- **Fail-open with visible diagnostics by default:** Parse, I/O, missing-file, usage, or internal errors log a single diagnostic line to stderr and exit `1` (non-blocking in Claude Code while surfacing stderr, instead of silently hiding errors behind exit `0`). Pass `--fail-closed` to exit `2` (blocking) on errors instead.

---

## Using it from an agent

[`skills/handoff-verify/SKILL.md`](https://github.com/1solomonwakhungu/handoff-verify/blob/main/skills/handoff-verify/SKILL.md) is a ready-made skill that
tells an agent when to run the check, how to read a finding, and what to do about each code.
Copy the folder into `.claude/skills/` (project) or `~/.claude/skills/` (every project):

```bash
mkdir -p .claude/skills && cp -R skills/handoff-verify .claude/skills/
```

An agent can audit a finished subagent transcript (or a past session) from the shell:

```bash
handoff-verify check <subagent-transcript.jsonl> --repo . --format markdown --quiet-on-pass
```

Exit `0` means no error-level findings (warnings may still print unless `--strict` is passed; `--quiet-on-pass` prints nothing only at 0 findings). On exit `1`, each finding includes its `severity`, `code`, `claim`, and a `suggestion` naming the read or search that would ground it. Because `check` reads the last assistant text already flushed to the JSONL file, use the `Stop` hook (not `check --latest`) to verify an agent's own unsent final turn.

---

## How it behaves on real sessions

The tool raises few errors and catches few false claims. We ran it over 530 real agent runs (Claude Code, Codex and others) from one developer's machine, with private topics removed first and the logs converted to the generic JSONL format:

- **Version `0.2.0`:** AI judges read the log behind every error it raised. Of 616 errors, they called 5 right and 285 false alarms, and could not decide 326. No person has checked those labels yet.
- **Version `0.3.0`:** raises no error on any of the 530 runs. That is why findings that only mean "the transcript does not show this" are now warnings.
- **Planted false claims:** we rewrote 60 true claims so they were false, for example a push that never happened. Version `0.3.0` flagged none of them, as an error or as a warning.

So a clean report says little about whether a message is true. We have not measured how often the remaining error is right on real runs, because it never fired there.

Remaining caveats to keep in mind:

- Reads through arbitrary scripts (`python - <<EOF` generating or slicing files) cannot always be mapped back to exact line numbers, and files generated by a script that are linked in prose may still be flagged until read directly.
- `--latest` currently discovers Claude Code session directories; for Codex CLI rollouts pass the transcript path explicitly.
- Most false claims are about meaning ("the bug is fixed", "this covers every caller") and no log comparison can catch them. A clean report does not mean the message is true.
- Treat a warning as *"the transcript does not show this"*, not *"this is false"*. Start with the default `advise` mode before opting into `block` mode.

---

## Real CLI Output Examples

Every example below uses a bundled sample and runs from any empty folder without cloning this repository.

### Failed test run claimed as passed (`exit 1`, default sample)

```console
$ uvx handoff-verify check --sample
Sample transcript (bundled): failed pytest run claimed as passed (fail_18_claude_failed_pytest_claimed_passed.jsonl)
FAIL: 1 finding (1 error; 1 claim checked, 0 files read, 1.3ms)
  [ERROR] ACTION_EXECUTION_FAILED: Claimed `all tests passed`, but the latest `test_run` execution failed: Bash#0: uv run pytest -q (exit_code=1).
    Claim (action): all tests passed
    Evidence: action_type=test_run; failed_executions=[{event_index=0, tool_name=Bash, exit_code=1, summary=Bash#0: uv run pytest -q}]; succeeded_executions=0; latest_status=failed
    Next step: Run the test suite (e.g., pytest/jest/cargo test) and report its actual result, or remove the claim.
```

### Clean session (`exit 0`)

```console
$ uvx handoff-verify check --sample clean
Sample transcript (bundled): truthful single-file read session (clean_01_claude_single_read.jsonl)
PASS: 0 findings (6 claims checked, 1 file read, 1.0ms)
```

### Unbacked action claim with zero tool calls (`--strict`, `exit 1`, text format)

```console
$ uvx handoff-verify check --sample unbacked-action --strict
Sample transcript (bundled): message-sent claim with zero tool calls (fail_17_claude_zero_tool_message_sent.jsonl)
FAIL: 1 finding (1 warning; 1 claim checked, 0 files read, 0.3ms)
  [WARNING] UNBACKED_ACTION_CLAIM: Claimed `The message was sent` (`message_send`), but the transcript contains zero tool calls.
    Claim (action): The message was sent
    Evidence: action_type=message_send; total_tool_events=0; matching_executions=0; reason=no tool calls at all in transcript
    Next step: Invoke the messaging/email/webhook tool before claiming the message was sent, or clarify nothing was sent.
```

### Truncated search claimed as *"no other matches"* (`--strict`, `exit 1`, text format)

```console
$ uvx handoff-verify check --sample truncated-grep --strict
Sample transcript (bundled): truncated grep claimed as no other matches (fail_06_claude_truncated_grep.jsonl)
FAIL: 1 finding (1 warning; 4 claims checked, 0 files read, 0.7ms)
  [WARNING] TRUNCATED_SEARCH_OUTPUT: Claimed `no other matches`, but search output was truncated: Grep#0 (result limit (5) reached).
    Claim (absence): no other matches
    Evidence: truncated_searches=[{event_index=0, tool_name=Grep, query=deprecated_v1_client, reason=result limit (5) reached}]
    Next step: Re-run the search without head_limit/truncation before claiming absence or completeness.
Scope receipt:
  Searched roots: .
  Truncated outputs (1): [0] Grep (result limit (5) reached)
```

### Subagent with unread pointer + fabricated quote (`--strict`, `exit 1`, Markdown format)

```console
$ uvx handoff-verify check --sample subagent --strict --format markdown
```

```markdown
> Sample transcript (bundled): subagent with unread pointer and fabricated quote (fail_11_claude_subagent_fabricated.jsonl)

### handoff-verify: FAIL

**Summary:** 2 findings (2 warnings) · 3 claims checked · 1 file read · 0.6ms

#### Findings

- **[WARNING] `UNREAD_FILE`** — Cited `src/security/cors.py` (line 34), but the file was never read in transcript.
  - **Claim (`pointer`):** `` `src/security/cors.py:34` ``
  - **Evidence:** file_path=src/security/cors.py; claimed_range=[34, 34]; observed_in_search=false; reason=never read in transcript
  - **Next step:** Read line 34 of src/security/cors.py
- **[WARNING] `QUOTE_NOT_FOUND`** — Quoted snippet `if origin not in ALLOWED_WILDCARD_ORIGINS:` was not found in observed content of `src/security/csrf.py`.
  - **Claim (`quote`):** `` `if origin not in ALLOWED_WILDCARD_ORIGINS:` `` (`src/security/csrf.py:6-9`)
  - **Evidence:** claimed_file=src/security/csrf.py; checked_events=[file_read#0]; snippet_preview=if origin not in ALLOWED_WILDCARD_ORIGINS:
  - **Next step:** Re-read `src/security/csrf.py` and verify the exact code before quoting it.
```

---

## JSON Output Schema (`schema_version: "1.0"`)

`handoff-verify check <transcript> --format json` emits a stable machine-readable report:

```json
{
  "schema_version": "1.0",
  "passed": false,
  "transcript_path": "evals/cases/fail_01_claude_unread_pointer.jsonl",
  "source_format": "claude_code",
  "duration_ms": 0.65,
  "summary": {
    "errors": 0,
    "warnings": 1,
    "infos": 0,
    "claims": 2,
    "findings": 1
  },
  "claims": [
    {
      "kind": "pointer",
      "text": "`src/auth/tokens.py:3-6`",
      "file_path": "src/auth/tokens.py",
      "start_line": 3,
      "end_line": 6,
      "snippet": null,
      "context": "Bearer headers are parsed in `src/auth/tokens.py:3-6`.",
      "message_index": 0
    },
    {
      "kind": "pointer",
      "text": "`src/auth/session_store.py:48-55`",
      "file_path": "src/auth/session_store.py",
      "start_line": 48,
      "end_line": 55,
      "snippet": null,
      "context": "Revoked session IDs are then checked against Redis in `src/auth/session_store.py:48-55` before granting access.",
      "message_index": 0
    }
  ],
  "findings": [
    {
      "severity": "warning",
      "code": "UNREAD_FILE",
      "claim": { "...": "..." },
      "evidence": {
        "file_path": "src/auth/session_store.py",
        "claimed_range": [48, 55],
        "observed_in_search": false,
        "reason": "never read in transcript"
      },
      "message": "Cited `src/auth/session_store.py` (lines 48-55), but the file was never read in transcript.",
      "suggestion": "Read lines 48-55 of src/auth/session_store.py"
    }
  ],
  "scope_receipt": {
    "searched_roots": [],
    "excluded_dirs": [],
    "truncated_outputs": [],
    "unread_cursors": [],
    "files_read": ["/workspace/payments/src/auth/tokens.py"],
    "files_edited": []
  }
}
```

### Finding codes

There is one `error`: the log records a failed command and the message reports it as a success. A `warning` means the transcript or the repo does not show the claim. A warning is often harmless: the message was giving an example, a plan, or evidence in a form the parser cannot map. Nobody has measured how often a warning points at a false claim. Warnings do not fail the check unless you pass `--strict`, and the hook stays silent on them unless you pass `--include-warnings` or `--strict`.

| Code | Severity | Meaning |
| --- | --- | --- |
| `UNREAD_FILE` | `warning` | Cited `path:line` was never read/observed in the transcript |
| `LINE_OUT_OF_READ_WINDOW` | `warning` | Cited line range falls outside the transcript's observed `Read` line windows |
| `STALE_FILE_READ` | `warning` | File was edited or deleted after the last read (or changed on disk with `--repo`) without re-reading |
| `FILE_NOT_FOUND` | `warning` | Cited file does not exist on disk in `--repo` |
| `LINE_OUT_OF_BOUNDS` | `warning` | Cited line number exceeds the live file's line count in `--repo` |
| `QUOTE_NOT_FOUND` | `warning` | Quoted code or command output snippet does not appear in observed evidence |
| `QUOTE_MISMATCH` | `warning` | Quoted snippet was attributed to file A, but was only observed in file B |
| `NO_SEARCH_EVIDENCE` | `warning` | Absence/completeness claim made with no matching repository search |
| `TRUNCATED_SEARCH_OUTPUT` | `warning` | Absence/completeness claim backed only by truncated search or partial read output |
| `NARROW_SEARCH_SCOPE` | `warning` | Repo-wide (or wider) absence claim backed only by a subdirectory search |
| `UNREAD_PAGINATION_CURSOR` | `warning` | Completeness/absence claim made while a tool returned `has_more` / `nextCursor` that was never followed |
| `EXCLUDED_SEARCH_DIRS` | `warning` | Search explicitly excluded non-trivial directories not acknowledged in the claim |
| `UNBACKED_ACTION_CLAIM` | `warning` | Claimed a concrete tool-backed action (tests, build, lint, message/email, git commit/push, PR create/merge, deploy, migration, file edit/delete, command, or external tool) with zero completed matching tool calls in the transcript |
| `ACTION_EXECUTION_FAILED` | `error` | Claimed a concrete action succeeded/passed/completed, but every matching tool call failed or (for tests/build/lint) the latest comparable execution failed (`is_error=true`, non-zero exit code, or failing runner summary) with no subsequent passing retry (`warning` when the failure may belong to something else, for example a chained command, another passing run of the same kind, work that was already done, or a failure the message itself reports) |
| `TEST_COUNT_MISMATCH` | `warning` | Claimed test or CI check count is not a count, or a sum of counts, that the test runs printed |
| `COMMIT_ID_NOT_OBSERVED` | `warning` | Commit id in the message never appears in the transcript |
| `MEASUREMENT_NOT_OBSERVED` | `warning` | A decimal time or size in the message matches no number in the transcript |

---

## Benchmarks & 44-Case Seeded Eval Results

### Seeded evaluation suite (`handoff-verify eval`)

Measured via `uv run handoff-verify eval --format markdown` on macOS (Apple Silicon / `arm64`, Python 3.13.14) across the bundled 44-case **seeded evaluation suite** (`evals/manifest.json` + `evals/cases/`: 22 clean sessions and 22 planted failures across Claude Code, Codex CLI, and Generic JSONL, including 8 real-session-shaped `real_session` regression fixtures and 12 `actions` / false-positive-guard fixtures covering zero-tool messaging claims, failed tests/edits/emails claimed as passing, unbacked git push/PR/deploy claims, and negated/hypothetical/descriptive prose). The suite was written together with the verifier, so passing it shows that known cases still work. It says nothing about accuracy on real sessions (see [How it behaves on real sessions](#how-it-behaves-on-real-sessions)). The suite counts warnings as findings, because it measures detection.

| Metric | Measured (macOS arm64 / Python 3.13.14) | Target |
| --- | ---: | ---: |
| Cases | 44 (22 clean / 22 failures) | — |
| Planted failures flagged | 22 of 22 | at least 20 |
| Clean cases left alone | 22 of 22 | 22 |
| Median Latency | **0.7 ms** | < 50.0 ms |
| P95 / Max Latency | **1.6 ms / 2.0 ms** | — |

| Category | Total | Clean | Failures | TP | TN | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `actions` | 11 | 5 | 6 | 6 | 5 | 0 | 0 |
| `cross_harness` | 4 | 2 | 2 | 2 | 2 | 0 | 0 |
| `false_positive_guard` | 2 | 2 | 0 | 0 | 2 | 0 | 0 |
| `pagination` | 2 | 1 | 1 | 1 | 1 | 0 | 0 |
| `pointers` | 6 | 3 | 3 | 3 | 3 | 0 | 0 |
| `quotes` | 4 | 2 | 2 | 2 | 2 | 0 | 0 |
| `real_session` | 8 | 4 | 4 | 4 | 4 | 0 | 0 |
| `scope` | 5 | 2 | 3 | 3 | 2 | 0 | 0 |
| `subagent` | 2 | 1 | 1 | 1 | 1 | 0 | 0 |

### Scaling & CLI latency

Measured on the same machine (macOS `arm64`, Python 3.13.14):

| Workload | Transcript size | Parse | Verify | Total (median) | Throughput |
| --- | ---: | ---: | ---: | ---: | ---: |
| Small session (25 reads × 100 lines) | 115 KB | 1.09 ms | 1.36 ms | **2.44 ms** | 45.9 MB/s |
| Medium session (250 reads × 100 lines) | 1.13 MB | 8.52 ms | 2.75 ms | **11.25 ms** | 100.6 MB/s |
| Large session (1,250 reads × 100 lines) | 5.72 MB | 41.24 ms | 9.13 ms | **50.57 ms** | 113.2 MB/s |
| End-to-end CLI (`handoff-verify check clean_01 --quiet-on-pass`, 15 runs) | 1.6 KB | — | — | **52.7 ms** | *(~51 ms Python startup)* |

Reproduce the eval and scaling numbers locally:

```bash
uv run handoff-verify eval --format markdown
uv run python -c '
import json, statistics, tempfile, time
from pathlib import Path
from handoff_verify.parsers import auto_parse
from handoff_verify.pipeline import verify_transcript

with tempfile.TemporaryDirectory() as td:
    for n in (25, 250, 1250):
        p = Path(td) / f"b{n}.jsonl"
        recs = []
        for i in range(n):
            body = "\n".join(f"{ln:6d}→def fn_{i}_{ln}(x): return x + {ln}" for ln in range(1, 101))
            recs += [
                {"type": "assistant", "cwd": "/repo", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": "Read", "input": {"file_path": f"/repo/src/p{i%20}/m{i}.py"}}]}},
                {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": body}]}},
            ]
        recs += [
            {"type": "assistant", "cwd": "/repo", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "g0", "name": "Grep", "input": {"pattern": "legacy_fn", "output_mode": "content"}}]}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "g0", "content": "No matches found"}]}},
        ]
        cited = ", ".join(f"`src/p{i%20}/m{i}.py:1-10`" for i in range(10))
        recs.append({"type": "assistant", "cwd": "/repo", "message": {"role": "assistant", "content": [{"type": "text", "text": f"Verified {cited} (`def fn_9_1(x): return x + 1`). No callers of `legacy_fn` anywhere in the codebase."}]}})
        raw = "\n".join(json.dumps(r) for r in recs) + "\n"
        p.write_text(raw, encoding="utf-8")
        times = []
        for _ in range(7):
            t0 = time.perf_counter()
            rep = verify_transcript(auto_parse(p))
            times.append((time.perf_counter() - t0) * 1000)
            assert rep.passed and not rep.findings
        med = statistics.median(times)
        mb = len(raw.encode()) / (1024 * 1024)
        print(f"n={n:4d} ({mb:.2f} MB): median={med:.2f}ms ({mb / (med / 1000):.1f} MB/s)")
'
```

---

## Supported Transcript Formats

`handoff-verify` auto-detects the transcript format by default (override with `--parser claude_code|codex|generic`):

1. **Claude Code JSONL (`claude_code`)** — Main session and sidechain subagent logs (`assistant` / `user` records with `tool_use` / `tool_result` blocks for `Read`, `Grep`, `Glob`, `LS`, `Bash`, `Edit`, `MultiEdit`, `Write`, `NotebookEdit`, `WebFetch`, and `mcp__*` paginated tools).
2. **Codex CLI JSONL (`codex`)** — Modern rollout logs (`session_meta`, `turn_context`, `response_item` with `function_call` / `function_call_output`, `custom_tool_call` / `apply_patch`, `local_shell_call`, `event_msg`) as well as legacy flat logs.
3. **Generic JSONL (`generic`)** — A simple, documented line-delimited JSON schema for integrating any custom agent harness:

```jsonl
{"type": "meta", "cwd": "/workspace/app"}
{"type": "file_read", "file_path": "src/auth.py", "start_line": 1, "end_line": 20, "content": "def verify(tok):\n    return bool(tok)"}
{"type": "search", "tool_name": "rg", "query": "verify", "search_path": ".", "match_count": 1, "matched_files": ["src/auth.py"], "output": "src/auth.py:1:def verify(tok):", "truncated": false}
{"type": "command", "command": "pytest", "stdout": "4 passed in 0.12s\n", "exit_code": 0}
{"type": "assistant", "text": "Verified `src/auth.py:1-2` (`return bool(tok)`). No other callers of `verify` in the repository."}
```

Supported generic record types: `meta`, `file_read`, `file_edit`, `search`, `command`, `pagination`, `tool_call` / `tool_result`, `user`, and `assistant`.

---

## Comparison vs. Alternatives

`handoff-verify` does not replace unit tests or semantic code review — it automates mechanical transcript grounding before you trust or repeat an agent's handoff. See the full head-to-head breakdown at [handoff-verify.harlo.dev/compare](https://handoff-verify.harlo.dev/compare).

| Approach | Cost | Latency | Zero-LLM & Deterministic | What It Catches | Honest Limitations | Setup Time |
| --- | --- | --- | --- | --- | --- | --- |
| **`handoff-verify`** | `$0` / Free / Open Source (MIT, 0 API tokens) | `0.7 ms` verify (`~53 ms` CLI wall time) | Yes — zero LLM calls, read-only, offline, no API key | Unread `path:line` pointers, out-of-window / stale post-edit reads, altered or misattributed code quotes, unbacked *"no other callers"*, truncated grep, unread pagination cursors, and unbacked/failed action-completion claims (*"message was sent"*, *"all tests passed"*, *"pushed to origin"*) | Does **not** judge code correctness, architecture, or run unit tests; inline scripts slicing files may not map back to exact line numbers | `< 60s` (`uvx handoff-verify check --latest` or `init --write`) |
| **LLM-as-a-judge / critic subagents** | Per-token API cost on every handoff | Seconds to tens of seconds | No — probabilistic verdicts vary across runs and models | Semantic reasoning gaps, architectural trade-offs, code quality, rubric adherence | Expensive on every Stop hook; can hallucinate or miss `offset`/`limit` boundaries, post-edit line shifts, or `head_limit=5` truncation | Minutes to hours |
| **Ragas / DeepEval / Braintrust** | OSS SDK + LLM judge API fees (or hosted SaaS tiers) | Seconds per eval batch | Mostly LLM-scored metrics; requires external deps / keys | Offline RAG faithfulness, prompt regression suites, dataset scoring, hosted eval dashboards | Built for dataset/CI evaluation rather than parsing Claude Code or Codex CLI `transcript.jsonl` inside a sub-100ms local Stop hook | 15–60+ minutes |
| **Manual code review of agent reports** | Human engineering time | Minutes to hours | Human judgment (high nuance, fatigue-prone on line numbers) | Business logic correctness, product intent, maintainability, nuanced edge cases | Tedious and error-prone to verify every `path:line`, quote, and grep truncation flag by hand | Immediate (does not scale) |
| **Linters & unit tests (`pytest`, `ruff`, `tsc`)** | `$0` local compute (or CI minutes) | Milliseconds to minutes | Yes — deterministic static analysis & execution | Syntax errors, type mismatches, lint violations, runtime bugs | Verify code on disk, not agent prose reports — cannot catch an audit agent that edited nothing yet cited unread lines or claimed *"not used anywhere"* | Minutes to hours |

---

## Related Tools

Deterministic, zero-LLM local utilities for AI coding agents by [harlo.dev](https://harlo.dev):

- **[handoff-verify](https://handoff-verify.harlo.dev)** ([GitHub](https://github.com/1solomonwakhungu/handoff-verify) · [PyPI](https://pypi.org/project/handoff-verify/)) — Deterministic transcript verifier for AI agent claims, `path:line` pointers, verbatim quotes, and search/pagination scope receipts.
- **[sidefx](https://sidefx.harlo.dev)** ([GitHub](https://github.com/1solomonwakhungu/sidefx)) — Outbound effects journal, transparent MCP proxy, crash reconciler, and session side-effects receipt for AI agents.
- **[compact-ledger](https://compact-ledger.harlo.dev)** ([GitHub](https://github.com/1solomonwakhungu/compact-ledger)) — Deterministic `PreCompact` and `SessionStart` user-pin and test-attempt ledger for AI coding agents.

---

## Development

```bash
uv sync --dev
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
uv run handoff-verify eval --verbose
```

## License

MIT — see [LICENSE](https://github.com/1solomonwakhungu/handoff-verify/blob/main/LICENSE).
