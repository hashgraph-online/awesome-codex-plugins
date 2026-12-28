# What the guard cannot stop

It never gives full protection:

- **Calls it never sees.** Codex Code Mode `exec` can run commands without PreToolUse
  ([openai/codex#23411](https://github.com/openai/codex/issues/23411)), and input sent to a running command with
  `write_stdin` goes unchecked. Codex sends `apply_patch` to PreToolUse only from 0.123
  ([openai/codex#16732](https://github.com/openai/codex/issues/16732)). Both hosts let a call through when they
  can't start `python3` at all or the hook runs past its 30 seconds.
- **Code it can't read.** It doesn't follow what scripts, interpreters (`python -c`, `node -e`), MCP tools,
  `su -c`, `docker run` or output piped into a shell, as in `curl … | sh`, do. There it judges only text naming
  the config, a settings file, `hooks uninstall` or `hooks install --guardrails`, so a `gh pr create --body` naming one is denied; use
  `--body-file`. A `git commit` message counts as text and may name them. Readers such as `grep` get the same
  check when the call sets a variable other than a locale or terminal one. Only `wipe-data` reads a database command
  handed to `su -c`, `docker` or `ssh`.
- **Work in other checkouts.** What it can't tell within 8 seconds passes: names only the shell knows, `find` from
  `X/*`, unless to `-delete` all, or by age, size or a program, wildcards but `*`, `rsync`, `Remove-Item` with filters or,
  in a pipe, without `-Recurse`, commits in a `--depth` clone or on a branch whose own upstream is gone, and repositories with
  filters or two or more folders down. Part of a checkout, `git -C NAME reset --hard`, `skip-worktree` files, a branch the call deletes, a clean
  merge on no branch and a clean repository without a remote in its first hour pass. It reads no checks and refuses
  `git diff --quiet && rm -rf NAME`: use `git worktree remove` without `--force`.
- **Secrets under other names.** `source .env && env` prints secrets, and copies made by
  unread programs carry them on. A recursive read, such as `grep -r key .`, passes unless the folder is itself
  secret, such as `~/.ssh`. Of programs that send files, it reads only curl, wget, the web cmdlets, `scp` and `rsync`, so
  `gh gist create .env` passes.
- **Databases behind another name.** `wipe-data` goes by the host in the command, then by `DATABASE_URL`, `DB_URL`, a
  host variable or MySQL's option files, then by any other address in the command, the environment or a `.env` file.
  Where several may win, one elsewhere counts. Prisma, artisan and `manage.py` never read `.env.local`. It reads
  neither SQL files, scripts, a tool's own config such as `database.yml`, secrets managers, requests to a cloud API nor
  a server that SQL switches to, as psql's `\connect` does. It knows common database clients, migration
  and cloud tools. An address on this computer counts as local even when a tunnel leads
  elsewhere, a host of one word such as `db` as a container here unless its name says `prod`, `staging` or `live`, and
  a cluster by its context's name.
- **Values only the shell knows.** A path built as the command runs is unknown, and so is a folder after a
  skipped branch, a failed `cd`, a `..` past a link or a `source`d file. Deletes, commits and reads of a relative
  path that may hold secrets, such as `config.json`, are denied when they depend on one, and so is Git that commits,
  pushes or discards changes after a `source`d file or `eval`: run it in a separate call. A function's or script's
  arguments are unknown too. But `eval "$X"` and `bash -c "$X"` pass unread, and paths are judged as they stand
  when the call starts. `secret-read` and `guard-tamper` deny an unknown value only when the command names a secret file, the
  config or a settings file, or runs `hooks` followed by a word only the shell knows. The activate script of an
  existing virtual environment, as in `source .venv/bin/activate`, is safe.
- **Syntax it refuses.** A `trap`, an `alias`, `declare -n`, `enable`, `mapfile -C`, a `coproc` of a compound
  command, a Git alias starting with `!`, and quotes or `printf` text that shells read differently make it deny
  the call.
- **Git's own changes.** `git merge`, `pull`, `rebase`, `cherry-pick` and `stash apply` or `pop` can bring in
  the config or hook settings, and `git apply`, `checkout-index`, `read-tree -u` and `sparse-checkout` can
  change them. `binary-commit` misses files an earlier command in the call writes, commits these commands make
  on their own, and what a commit hook stages.
- **Git configuration the agent changes** with `git config` or `git remote` counts from the next call. Install
  trusts `origin` as it stands, so check the `push_allow` it reports. Git can run programs the repository's
  configuration names, such as clean filters, so don't rely on the guard where an untrusted agent could change
  `.git/config`.
- **The guard itself.** It runs the newest version in its plugin cache folder. The host's plugin commands and
  nicodeen's own `install` put versions there, and a program the guard can't read
  can replace the guard by writing there, unless the host stops it. Copies elsewhere, as in a checkout, aren't protected.
- **Windows** paths compare without case across drive letters, shares, separators and MSYS `/c/…`. `PowerShell`
  calls read as PowerShell, Claude Code's `Bash` calls as Git Bash, and Codex's as both.
- **Shell start-up files.** It doesn't read them, so a `cd` that a profile wraps, or a `CDPATH`, can
  change folders unseen.
- **Windows.** The guard's command starts with `python`, which cmd and libuv look for in the working
  folder before `PATH`. It denies commands that name a file such as `python.exe` there, unless
  they only read it or look it up, as `where` does. A share named by another address reads as another machine's path.
- `rsync --delete` to a remote destination isn't checked. Claude Code can label a successful run as a hook error
  ([anthropics/claude-code#17088](https://github.com/anthropics/claude-code/issues/17088)); the answer still
  holds.
- Each matched call takes about 0.2 seconds.
- Users, not agents, run `hooks uninstall` and `hooks install --guardrails`; the guard denies agents.
