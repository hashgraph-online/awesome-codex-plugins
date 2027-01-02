# Files: reading, searching, CAS editing, and changesets

All `fs read`/`write`/`patch`/`find`/`search`/`read-many`/`changeset` operations run through the native C99 helper—no remote Python is required, and helper preparation happens automatically on first use. If helper preparation is blocked by policy or environment constraints, see [NATIVE.md](NATIVE.md#preparation-policies).

Prefer these operations over `rhost exec` with `cat`, `sed`, `grep`, or shell heredocs whenever you inspect or modify remote files: you get bounded byte budgets, whole-file SHA-256 hashes, atomic same-directory replacement, and symlink refusal out of the box.

## Everyday CLI editing

Plain `fs read` prints the text page and warns on stderr if more bytes remain. Successful reads, writes and patches record the whole-file hash in the same best-effort caller ledger with or without `--json`. Use `--json` for an explicit full hash, continuation, per-file `read-many` results or recovery decisions.

Both `fs write` and `fs patch` read from stdin by default (implicit `--from -` / `--patch -`, up to 8 MiB), so you do not need local scratch files. Always quote a leading `~` so your local shell does not expand it.

```bash
# Create a new file from stdin (default mode: 0600; --parents creates missing dirs)
rhost fs write gpu '~/work/example.txt' --create --parents << 'EOF'
line 1
line 2
EOF

# Read bounded UTF-8 text (defaults: --start 1 --lines 200 --max-bytes 8192)
rhost fs read gpu '~/work/example.txt'

# Patch an existing file using the hash already cached by your prior fs read
rhost fs patch gpu '~/work/example.txt' << 'EOF'
{"edits":[{"old":"line 2\n","new":"updated line 2\n"}]}
EOF

# Replace an existing file (omitting --if-hash uses the last observed hash)
printf 'line 1\nmodified line 2\n' | rhost fs write gpu '~/work/example.txt'
```

Key editing rules:

- **Compare-and-swap (CAS) by default**: modifying an existing file requires an observed whole-file SHA-256—either automatically from the local caller ledger (populated by `fs read`, `fs read-many`, or `fs search`) or explicitly via `--if-hash <sha256>`. If neither is present, `rhost` refuses locally with `PRECONDITION_REQUIRED` before opening SSH.
- **Creating vs. replacing**: pass `--create` only to create a missing file (no hash needed). A patch cannot insert into an empty file; use a hash-guarded `fs write` instead.
- **Permissions and symlinks**: `--mode` accepts 3 or 4 octal digits (new files default to `0600`; replacements preserve existing permissions when omitted). Editing targets exact regular files and refuses symlinks in any path component (`INVALID_TARGET`).
- **Limits** — `--max-bytes` defaults to 8 KiB for text (8 MiB maximum). For images, `fs read --format auto` detects PNG, JPEG, GIF and WebP (2 MiB default, 8 MiB maximum). Redirect binary stdout to a file or use `--json` for base64. `--format image` requires a recognized image.

### Patch document

`fs patch` accepts either **exact-text replacements** (`old`/`new`, recommended for coding agents) or **1-based inclusive line-range replacements** (`start`/`end`/`text`), not unified diffs.

Line-range patch document (copy `data.sha256` from `fs read --json`, or omit `"sha256"` to use the caller ledger):

```json
{
  "sha256": "<sha256-from-read>",
  "edits": [{"start": 2, "end": 2, "text": "gamma\n"}]
}
```

Apply from a file or stdin:

```bash
rhost fs patch gpu '~/work/example.txt' --patch ./patch.json

# Exact-text replacement patch (recommended for coding agents):
rhost fs patch gpu '~/work/example.txt' << 'EOF'
{
  "sha256": "<sha256-from-read>",
  "edits": [{"old": "modified line 2\n", "new": "gamma\n"}]
}
EOF
```

Ranges must stay inside the file and must not overlap. Replacement text is literal (including newlines); an empty string deletes the target lines. An explicit `--if-hash` overrides `"sha256"` in the document. On `FILE_CONFLICT`, re-read and merge before retrying.

## MCP structured editing

Use `rhost_read`, `rhost_find`, and `rhost_edit` when MCP is connected:

```json
{"host":"gpu","action":"patch","path":"~/work/project/config.toml","edits":[{"old":"debug = true","new":"debug = false"}]}
```

- `rhost_edit` with `action: "write"` takes inline UTF-8 `content` (plus `create: true` for new files).
- Explicit `if_hash` overrides the local caller ledger; omitting both on an existing file returns `PRECONDITION_REQUIRED` before SSH.
- Successful edits show a short receipt. Use `structuredContent.data.sha256` for an explicit guard or let the ledger supply it. On errors inspect `error.mutation` and `error.recovery` before retrying. See [RECOVERY.md](RECOVERY.md).

## Finding, searching, and reading multiple files

`fs find` and `fs search` skip common dependency, cache, and build directories at any depth by default (pass `--no-default-excludes` to include them).

- **`fs.find`** discovers regular-file paths without reading content.
- **`fs.search`** finds literal text matches and returns per-file SHA-256 hashes from the exact observed bytes—valid directly for subsequent CAS edits.
- **`fs.read_many`** reads up to 64 explicit `paths` under a single aggregate `max_bytes` budget. `data.items[]` keeps input order with per-file results/errors; `unread` lists paths skipped due to budget. Each hash is an individual file observation, not a workspace snapshot.

CLI entry points take a JSON params document (`--from params.json`, or `--from -` for inline stdin):

```bash
printf '{"root":"~/work"}\n' | rhost fs find gpu --from - --json
printf '{"root":"~/work","pattern":"TODO"}\n' | rhost fs search gpu --from - --json
printf '{"paths":["~/work/a.toml","~/work/b.toml"]}\n' | rhost fs read-many gpu --from - --json
```

Collection pagination and bounds:

- Both `fs.find` and `fs.search` take `root`, `glob`, explicit root-relative `exclude_dirs`, result budgets, optional `cursor`, and `collection_ttl_seconds` (default 600s, max 3600s). Note: structured `exclude_dirs` has no implicit ignores when passed via JSON requests; CLI defaults apply to the CLI flags.
- The first page pins the discovered path list (not a frozen content snapshot). Resume with `next_cursor` and the exact same `root`/`glob`/`pattern`/`exclude_dirs`; page budgets may vary. Later search pages read newly visited files fresh.
- Always check `incomplete`, `reasons`, `skipped`, and per-file `matches_truncated`—an incomplete page may still offer a continuation. Expired, missing, or corrupt collections refuse explicitly rather than silently restarting.
- Hard caps: 100,000 entries/paths, depth 32, 8 MiB path manifest, 8 MiB per file, 64 MiB per page. Glob matching uses POSIX `fnmatch` (`*` can cross `/` and match leading dots; `**` has no special recursive semantics).

## Recoverable byte coverage and continuations

- `fs.read` returns `coverage.from`, `next`, `observed_bytes`, `more`, and an executable `next_request` (carrying canonical path, byte offset, and whole-file hash). If the file changes mid-pagination, continuation refuses instead of stitching two versions together.
- Reaching `--lines` does not mean EOF, and long lines can span UTF-8 byte pages. For byte-offset continuation on CLI, pass `--offset-bytes` and `--if-hash` (mutually exclusive with `--start`/`--lines`).
- When a `fs.search` page stops partway through a file, `pending` supplies `match_offset` and `if_hash`. Continue with the path cursor plus those two fields until that file finishes—do not carry an old `pending.if_hash` onto the next file. Truncated match excerpts include a `next_request` for full text.

## Named multi-file changesets

Use changesets when you want journaled, recoverable multi-file edits (up to 64 named files, 8 MiB aggregate originals, 8 MiB aggregate replacements) without touching Git:

```bash
rhost fs changeset apply gpu --from params.json --json
rhost fs changeset query gpu --from params.json --json
rhost fs changeset recover gpu --from params.json --json
rhost fs changeset list gpu --from params.json --json
rhost fs changeset prune gpu --from params.json --json
```

- Each entry in `changes` is either a `write` (`content`, optional octal `mode`, `if_hash` for existing files) or a `patch` (`if_hash`, `edits`). Omit `if_hash` only when creating a missing file. Parent directories must already exist.
- All targets pass preflight verification before any file is replaced.
- **No silent resume or automatic rollback**: retrying an identical `apply` only observes status. Use `fs.changeset.recover` with explicit `action: "resume"` or `"rollback"`—recovery checks installed/original file versions and preserves later external edits.
- Inspect `status`, per-file states, `mutation`, and `cleanup_pending` even when `ok: false`. `mutation` records historical forward application (rollback does not erase that history). There is no global multi-file atomic visibility; run your own validation afterward.

## Pushed trees and results

Device Mode moves whole working directories without remote Git (`push` creates a content-addressed or named tree; `pull` copies files/directories back from a tree or Run `cwd`). It does not replace individual CAS file reads/edits. See [CLI.md](CLI.md#device-mode) and [SAFETY.md](SAFETY.md#pushed-trees-and-multi-host-runs).

## State discovery and retention

Helper state (Runs, changesets, search collections) is bounded and explicitly managed—expiry never triggers hidden background deletion.

- **List**: `run.list`, `fs.changeset.list`, and `state.list` (for `kind`: `runs`, `changesets`, or `queries`) return paginated `{items, next_cursor}` (default 64, max 256). Pass the same `generation` and `kind` with `next_cursor`. Individual items may report evidence errors; lists are not atomic snapshots.
- **Usage**: `state.usage` reports logical bytes, reserved bytes, counts, limits, and `complete`. Incomplete accounting blocks new registrations. Admission caps: 16,384 retained records, 8 GiB reserved logical state, and 32 active queries.
- **Prune**: `state.prune` takes `generation`, `kind`, and 1–64 explicit IDs. It defaults to `dry_run: true` (preview without advancing the clock or deleting). Submit the same IDs with `dry_run: false` once retention is no longer needed. Active/lost Runs and partial/unknown changesets stay protected; partial failures leave tombstones for explicit retry. Only `rhost` records and logs are touched—never project or Git directories.
