# Persistent terminals (Sessions)

Use sessions when you need interactive terminal state that persists across invocations: a shell that retains `cwd`/environment, a REPL (`python3 -i`, `psql`), or a debugger (`gdb`, `lldb`). For non-interactive builds and tests that need durable completion logs, use [Runs](RUNS.md) instead.

Sessions run on remote `bash`, `tmux`, and `flock`—they do not require the native C99 helper. Use `rhost doctor <host> --json` if those dependencies need checking. (`rhost session attach` is intentionally refused with `USAGE_ERROR` because there is no honest structured representation of an attached terminal.)

## CLI quick start

```bash
rhost session create gpu --name debug --cwd '~/work/project' --json
rhost session list gpu --json
rhost session exec gpu debug --command 'export FOO=1 && pwd' --json
rhost session send gpu debug --data 'python3 -i' --enter
rhost session send gpu debug --key C-c
rhost session read gpu debug --tail 8192 --max-bytes 4096 --json
rhost session read gpu debug --mode screen --json
rhost session recover gpu debug --json
rhost session close gpu debug --json
```

### Driving shells vs. REPLs

- **Shell commands (`session exec`)**: runs one command (via `--command` or a regular local `--command-file` <= 64 KiB) and waits for the shell completion boundary. Do **not** run a REPL through `session exec`—its timeout can interrupt the program.
- **Interactive programs (`session send` + `session read`)**: launch the REPL with `send --data '<cmd>' --enter`, then interact with `send` and `read`. `send --data` pastes verbatim; `--enter` belongs only to `--data` (not `--key`).
- **Writer lock**: writers are serialized remotely. `SESSION_BUSY` means another program owns the pane and your command was not submitted—drive it via `send`/`read`, or call `recover` to explicitly interrupt the pane.

## Reading logs and screen snapshots

Session `read` supports two modes:

1. **Raw byte stream (default)**:
   - Budget: `--max-bytes` from `4` to `262144` (256 KiB), default `4096` raw bytes. Incomplete trailing UTF-8 sequences are held for the next page.
   - Offsets (mutually exclusive): `--tail N` (start `N` bytes from measured end; `--tail 0` returns an empty page at the end), `--since <offset>` (continue from `data.next` while `data.more` is `true`), or `--since last` (resume from the local caller ledger).
   - **Always use returned byte cursors, never rendered text length**—ANSI/terminal sequences are stripped from displayed `data.content`, so byte offsets differ from string length.
   - `data.size` reflects the measured window at read time; concurrent appends show up on later reads.
2. **Rendered screen snapshot (`--mode screen`)**:
   - Returns the visible pane (`rows`, `columns`, truncation indicator) without raw byte offsets. Accepts `--max-bytes` and rejects `--since`/`--tail`.

```bash
# Start from recent log tail, then paginate with data.next while data.more is true
rhost session read gpu debug --tail 8192 --max-bytes 4096 --json
rhost session read gpu debug --since <data.next> --max-bytes 4096 --json
```

### Exact log ranges from `session exec`

`session exec` returns `data.session_id`, `data.session_ref`, `data.execution`, `data.session_preserved`, and an inline PTY preview at `data.output.content` (`data.output.kind == "pty"`, default 4096 bytes, max 2 MiB via `--max-bytes`, with `bytes` and `truncated`).

When the preview truncates, completed exec results include a half-open `output_range` and an executable `next_request` (`since` + exclusive `until`). Use `session read --since <from> --until <to>` to fetch that exact command's output even after later commands append to the pane—do not re-run the command just to see truncated output.

## Creation and failure semantics

- `session create --cwd` resolves and records the absolute remote path (so `~` resolves identically in `create` and later `list`). Without `--cwd`, `initial_cwd` is omitted and the session starts wherever the login shell lands.
- If a `session create` reaches the host but fails before returning its full record, inspect `data.session_id`/`data.session_ref` and `data.creation_status` (`not_created`, `unknown`, or `created`), then check `session list` before retrying. Local argument errors return `data: null`.

## MCP interaction (`rhost_term`)

Call `rhost_term` with `host` and `action` (`create`, `list`, `exec`, `send`, `read`, `recover`, `close`), using the canonical ID returned by `create`:

```json
{"host":"gpu","action":"create","name":"debug","cwd":"~/work/project"}
{"host":"gpu","action":"send","session":"<session-id>","data":"python3 -i","enter":true}
```

- Pass `since: "last"` to resume the local cursor, or `mode: "screen"` for a rendered snapshot.
- `timeout_ms` defaults to 60s for `create`/`exec` and 30s for `list`/`read`/`recover` (`0` selects the default); `send`/`close` have a fixed 30s budget. `exec` accepts inline `command` only (`--command-file` is CLI-only). Sessions do not accept `if_boot_id`.
- **Cancellation**: MCP cancellation/EOF stops the local observer without sending Ctrl-C or closing the session. However, an already-submitted `exec` timeout is not revoked and may still interrupt the pane if its remote wrapper continues. Sessions have no Run idempotency keys—always inspect with `read` or `list` before repeating input.

## Conditional interaction

```bash
rhost session read gpu work --contains '>>>' --timeout 10s --json
rhost session send gpu work --if-cursor "$cursor" --if-tail-contains '>>>' --data 'print(42)' --enter --json
```

`--contains` polls the last `--max-bytes` raw bytes (4096 by default) for a single-line literal. Existing output counts. Use it without range flags. Copy `data.cursor` verbatim. Its `pane_id:next` binds the session, tmux pane and dimensions to the next raw byte. A partial page with more bytes already present cannot authorize a send.

A complete `--mode screen` read supplies `data.screen_digest` for `--if-screen` (remote `sha256sum`). All supplied conditions must hold under the remote writer lock. Tail matching checks the final 4096 raw bytes. The program can still produce output between the check and paste. On `SESSION_CONFLICT`, inspect the new cursor and up to 4096 bytes of rendered pane before deciding what to do. Never automatically resend.
