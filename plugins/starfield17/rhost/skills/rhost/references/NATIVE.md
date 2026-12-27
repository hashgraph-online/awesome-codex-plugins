# Native helper channels and preparation policies

The standalone C99 helper powers native file operations (`fs read`/`write`/`patch`/`find`/`search`/`read-many`/`changeset`), recoverable Runs, and `--mode helper` tunnels. It is completely independent of the `bash`/`tmux` session path and never requires remote Python or `tmux`.

For day-to-day usage, open the guide for your task instead:

- [FILES.md](FILES.md) — reading, searching, CAS editing, changesets, state retention
- [RUNS.md](RUNS.md) — recoverable execution, tags, deadlines, log cursors, `run matrix`
- [MCP.md](MCP.md) — `rhost mcp` setup, profiles, structured requests
- [SESSIONS.md](SESSIONS.md) — persistent interactive `tmux` terminals

## How preparation works by default

You normally never need to invoke `helper prepare` manually—the first `fs` or `run` call sets up the private helper cache automatically:

1. Reuse a verified compatible binary already in the private remote cache.
2. Otherwise compile embedded C99 sources using an existing remote `cc`.
3. On supported Linux targets, otherwise download the version-matched static musl Linux release binary and verify its HTTPS SHA-256 sidecar.

FreeBSD amd64 uses the `freebsd-x86_64` ABI, and macOS (Darwin) uses `darwin-aarch64` or `darwin-x86_64`. Automatic preparation on FreeBSD and Darwin needs a verified cache or remote `cc` (e.g. Xcode Command Line Tools on macOS); there is no FreeBSD or Darwin release binary download (offline helper packs via `RHOST_HELPER_PACK_DIR` are supported).

On both platforms, the helper refuses Linux-only network isolation, cgroup containment, ephemeral overlays and lazy workspaces before execution with `UNSUPPORTED`. See [Run options](RUNS.md).

`rhost` never auto-installs compilers, SDKs, or remote packages. Bootstrap requires only SSH's shell plus basic POSIX tools (`sh`, `uname`, `id`, `stat`, `cat`, `chmod`, `mktemp`, `rm`).

Use `rhost helper prepare <host> --json` only when you want an explicit namespace setup (returns `generation`, `remote_time_unix`, `boot_id`, and helper SHA); `rhost helper status <host> --json` is read-only and refuses an absent namespace. (`rhost doctor` checks shell tools separately.)

## Helper channels (RH01 and RH02)

- **RH01**: single-shot request/reply frame over non-PTY OpenSSH.
- **RH02**: multiplexed channel over non-PTY OpenSSH that verifies the loaded helper image at startup and tags replies by request ID. `rhost mcp` reuses an RH02 channel across compatible Run and bounded file calls for the same target and boot guard. The channel lives only inside the local MCP process; detached Run monitors and remote records survive its exit.

## Preparation policies

Use environment variables when air-gapped networks, read-only filesystems, or strict artifact pinning apply. Explicit configurations fail closed—they never silently fall back to automatic compilation or downloads.

### Policy toggles

| Variable | Effect |
| --- | --- |
| `RHOST_NO_UPLOAD=1` | Reuse an existing cached helper only; forbid uploading a new binary. |
| `RHOST_NO_SOURCE_BUILD=1` | Disable remote C99 compilation via `cc`. |
| `RHOST_NO_DOWNLOAD=1` | Disable downloading GitHub Release helper binaries. |
| `RHOST_HELPER_CACHE_DIR` | Override the private remote helper cache root. |
| `RHOST_REMOTE_STATE` | Override the native helper state root (useful when the helper lives on a read-only filesystem). |
| `RHOST_TARGET_ABI` | Override inferred `uname` ABI (e.g. `linux-aarch64`, `linux-x86_64`, `linux-armv7-eabihf`); must match the helper's compiled ABI. |

### Offline helper packs (`RHOST_HELPER_PACK_DIR`)

Takes precedence over a supplied binary or compiler, and works with both `RHOST_NO_SOURCE_BUILD=1` and `RHOST_NO_DOWNLOAD=1`. Selects an exact binary by `(target, source_digest)`.

Place `manifest.json` in the pack root:

```json
{"helpers":[{"target":"linux-aarch64","source_digest":"<source_digest>","binary_sha256":"<binary_sha256>"}]}
```

Under `<target>/<source_digest>/<binary_sha256>/`, store `rhost-helper` and `rhost-helper.sha256` (lowercase 64-hex digest, two spaces, `rhost-helper`). The manifest, sidecar, and binary bytes must all match.

### Explicit local binary or cross-compiler

- **`RHOST_HELPER_BIN`**: uploads an exact local helper binary (verified by full SHA-256).
- **Configured LLVM/musl cross-build**: set `RHOST_HELPER_CC`, `RHOST_HELPER_SYSROOT`, `RHOST_HELPER_BUILTINS`, and `RHOST_HELPER_LD` to build locally for the observed Linux target. Any invalid or failed build refuses without fallback.

### Pre-installed remote helper (`RHOST_REMOTE_HELPER_PATH`)

Bypasses cache installation and runs an existing executable already on the remote host (absolute or `~`-relative path, zero symlinks in ancestry, regular executable file owned by `root` or the SSH account, unwritable by group/others):

- Set `RHOST_HELPER_SHA256` (or pair with a pack) to pin its bytes before execution; requires remote `sha256sum`, `sha256`, or `shasum`.
- Pair with a writable `RHOST_REMOTE_STATE` if the helper binary resides on a read-only mount.
