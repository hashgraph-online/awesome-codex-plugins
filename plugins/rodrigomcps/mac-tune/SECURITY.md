# Security Policy

`mac-tune` operates on system paths and optional root `LaunchDaemon` jobs, so safety and transparency are top priorities.

## Security Principles

- Every script is plain-text, zero-dependency, and inspectable before execution.
- No network calls, telemetry, or remote binary downloads occur anywhere in `scripts/`.
- `scripts/guard.sh` only cleans explicitly bounded, regenerable system/log/cache paths and never uses `eval`.
- As root, the guard deletes only inside two system-owned folders (`uarpd/assets` and the root Trash), without crossing into another volume. For everything in a folder a user can write to (Homebrew logs, the Photos Spotlight journal, updater caches) it reads the folder's owner when it checks the target and runs the cleaner as that account through `sudo -u`, from inside the folder and only after confirming the shell landed in the path it checked. Root's privileges are therefore never used there, so a symlink or hard link planted in such a folder cannot make root truncate or delete anything. If root owns such a folder the guard skips it, because cleaning it would mean acting as root. The check and the action are still separate steps: an account that controls a parent folder could, by winning a race, point the guard at another account's folder of the same kind, where it would act as that account on that account's own oversized logs or stale updater files. It also skips targets behind a symlink, hard-linked logs and logs that belong to another account.
- `--install` copies the guard to `/Library/PrivilegedHelperTools`, which only root can write to. Version 1.0.0 used `/usr/local/bin`, which Homebrew makes user-writable on Intel Macs; run `sudo bash scripts/guard.sh --install` again to move an existing install.
- `bash scripts/guard.sh --print-plist` shows the exact LaunchDaemon definition before anything is installed.

## Reporting a Vulnerability or Unsafe Path

If you discover a symlink attack vector, unsafe shell expansion, privilege escalation risk, or a path that could cause unintended data loss on any macOS version:

1. Please **do not** disclose an exploitable issue publicly before a fix is ready.
2. Open a [GitHub Private Security Advisory](https://github.com/rodrigomcps/mac-tune/security/advisories/new) with reproduction steps and affected macOS version.
3. We aim to acknowledge reports within 48 hours and ship a verified fix promptly.
