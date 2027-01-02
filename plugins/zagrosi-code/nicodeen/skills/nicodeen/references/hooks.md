# Project hooks

Opt-in hooks for Claude Code and Codex. Each one runs nicodeen's helper, which answers from the
run's records or, for the guard, from plain rules, never from a model. Install them only when the
user asks.

| Hook | Claude Code | Codex | Answer |
|---|---|---|---|
| `permission` | `PermissionRequest`, matcher `Bash` | `PermissionRequest`, matcher `^Bash$` | Allow, or no decision |
| `compact` | `SessionStart`, matcher `compact` | `SessionStart`, matcher `^compact$` | The resume brief |
| `scope` | `UserPromptSubmit` | `UserPromptSubmit` | One scope line |
| `stop` (opt-in) | `Stop` | `Stop` | Block once, or nothing |
| `guard` (opt-in) | `PreToolUse`, matcher `^(Bash\|PowerShell\|Read\|Grep\|Write\|Edit\|MultiEdit\|NotebookEdit)$` | `PreToolUse`, matcher `^(Bash\|apply_patch)$` | Deny, or nothing; see [Guardrails](#guardrails) |
| `brief` (opt-in) | `PostToolUse`, matcher `^(Read\|Bash)$` | `PostToolUse`, matcher `^(Bash\|apply_patch)$` | The rules governing the files read, or nothing; see [Rule briefs](#rule-briefs) |
| `brief-reset` (opt-in) | `SessionStart`, matcher `compact` | `SessionStart`, matcher `compact` | Nothing; files get briefs again |

- **Permission.** Allows a command only when its words are exactly `python3`, the helper path
  this hook runs, and `status`, `next-section`, `team status` or `resume`, then any arguments.
  Another version's helper in the same plugin cache folder counts too, since a session that started
  before an update still names it.
  On Windows, `python` and `py -3` also count, and a backslash only inside quotes, as Git Bash
  drops an unquoted one. Any shell metacharacter, expansion, glob, comment, redirection,
  chaining, control character, unquoted backslash, doubled or unbalanced quote, quoted first
  word, or text right after the closing quote of a word that starts with one, which PowerShell
  reads as another word, means no decision, and so does any other subcommand or helper. The
  hook never denies, and deny rules still apply. It runs only when the host would otherwise ask.
- **Compaction brief.** After compaction, it adds the section, its stage, the next action,
  owned files, open rulings (unproven sections included) and the `status` command, in at most
  4,000 characters (about 1k tokens). `resume --planning-dir "{planning_dir}"` prints the same
  brief. For a run without one, such as a plan folder that holds only Markdown or a detached root,
  `resume` gives the `status` command that reads it, and for a file in a run, the folder to pass.
  PostCompact hooks can't add context on either host, so the brief uses `SessionStart(compact)`.
- **Scope line.** Each prompt gets `nicodeen scope: <section> owns <files> (run <planning_dir>).`
  A blocked or disputed section adds that it is unproven until the user rules. The line is
  omitted when no section is active.
- **Stop gate.** This hook is off unless installed with `--stop-gate`. It blocks a stop when a
  pending record, a completion `status` no longer counts, saved progress or a receipt names a
  section that isn't recorded, when a receipt is stale, or when every section is recorded but the
  final integration receipt is missing or the whole-change rulings don't yet declare each section
  recorded with a deferred review. The reason ends with the exact postflight command. It
  doesn't block again while the host reports `stop_hook_active`, and it stays silent for
  state-first, Direct and detached runs.
- Blocked and disputed sections are recorded outcomes waiting for the user's ruling, so the Stop
  gate never blocks on them, nor on the integration receipt while they exist. It adds a one-line
  `systemMessage` naming them, which both hosts show as a warning.

Only the Stop gate and the guard block. Without a run, the context hooks print nothing. On an
error, a context hook or a brief exits 1, which both hosts report and move past. The guard denies
instead, or exits 2 when it can't start, which blocks the call on both hosts.

## Install

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --planning-dir "{planning_dir}" --target-dir "{target_dir}" --dry-run
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --planning-dir "{planning_dir}" --target-dir "{target_dir}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks self-test --host claude --target-dir "{target_dir}"
```

- Show the user the `--dry-run` `content` first. It's the exact file text, and `--dry-run` writes
  nothing. `--pretty` before `hooks` prints it as text, after the counts and next steps. Install
  and uninstall print `content` whenever the file exists or will. `changes` says whether the call
  changes the file, or would without `--dry-run`, and `written` whether it did. Only a change
  needs the review in `/hooks`, so only then is it the first of `next_steps`.
- `--host claude` merges into `.claude/settings.json`; `--host codex` writes `.codex/hooks.json`.
  Other settings and hooks stay as they were. A reinstall replaces only nicodeen's entries,
  Forge-era ones included. Each new entry takes the place of the one it replaces, and other
  entries and events keep theirs, so unchanged entries leave the file as it was.
  `replaced_entries` counts the entries of the kinds it installs that it changed or dropped.
- Add `--stop-gate` to include the Stop gate, `--guardrails` to include the [guard](#guardrails),
  and `--rule-briefs` to include [rule briefs](#rule-briefs). The Stop gate needs `--planning-dir`
  (`stop-gate-needs-planning-dir`), `--brief-session-limit` needs `--rule-briefs`
  (`brief-limit-needs-rule-briefs`), and install needs `--planning-dir`, `--guardrails`,
  `--rule-briefs` or any of them together (`nothing-to-install`).
- `hooks uninstall --host <host> --target-dir "{target_dir}"` removes only nicodeen's entries,
  Forge-era ones included, and counts them as `removed_entries`.
- Install refuses user configuration (`~/.claude`, `$CLAUDE_CONFIG_DIR`, `~/.codex`,
  `$CODEX_HOME`), a symbolic link or junction anywhere on the settings path, a planning directory
  without a run (`no-forge-run`), and files that aren't a JSON object of hook lists.
- These are project hooks, not plugin hooks. Plugin hooks would run in every session, and on
  Codex they would bar directory listing.
- `hooks self-test` runs each installed entry with sample events and compares its output with
  the answer nicodeen computes from the same records. It refuses entries whose run is gone
  (`no-forge-run`), and fails when an entry differs from a fresh install or a hook of a kind it
  finds is missing: a core hook, or half of the rule briefs' pair. The guard installs alone.
  Called from another copy of nicodeen than the one the entries run, such as the copy a session
  loaded before an update, it stops with `other-copy-runs` and the command to run instead.
  `--pretty` before `hooks` lists each hook with its checks or problems, then what is missing
  and the next action.

## Trust and updates

- Claude Code runs project hooks only after the folder's workspace trust is accepted. Check
  them with `/hooks`.
- Codex trusts each hook by hash. It skips new or changed hooks until you review them in
  `/hooks`.
- Installed hooks follow updates. An entry installed from a host's plugin cache names its folder
  with `*` for the version, as in `~/.codex/plugins/cache/zagrosi/nicodeen/*/scripts/…`. Each call
  runs the newest complete version there, one that Claude Code marked as replaced (`.orphaned_at`)
  only when no other is left. The entry's text stays the same, so Codex keeps its trust. An entry
  installed from anywhere else, such as a checkout, names that one copy.
- The command alone says where to look, and no variable, setting or working folder changes that.
  Whatever can write to that folder can change what runs, as with every plugin, so the guard denies
  [direct writes](#guardrails) there.
- Without a copy to run, or with a `python3` too old to run it, a hook says so in one line. The guard
  then blocks every call it checks, and the others exit 1. Run `hooks uninstall` before you remove
  nicodeen, or delete its entries from the settings file afterwards.
- Entries from older releases name one version's folder and stop once an update removes it. In a Git
  project, `team status`, the first command of a run, finds those of its own host and gives the
  command that installs them once more as `hooks_notice`. Elsewhere, run `hooks install` once more
  yourself. A new run and a moved checkout also need that. Codex then asks for a new review.
- Entries name this machine's paths, so keep them out of shared commits. On a machine without that
  folder, a guard entry blocks calls.

## Guardrails

The opt-in `guard` hook answers each matched tool call before it runs with a deny and its reason,
or with nothing. Plain rules decide; no model does. It never allows or asks, so the host's
permissions and the other hooks still decide whatever it leaves alone. It catches honest
mistakes. It is not a sandbox, so read its [limits](#limits).

| Rule | Denies | To allow |
|---|---|---|
| `delete-outside-project` | A recursive or forced delete (`rm -r` or `-f`, `Remove-Item -Recurse` or `-Force`, `del /s`, `rd /s`, `rimraf`, `find -delete`, `xargs rm`, `rsync --delete`) of a root, the home folder, the project root, a parent of these, a path it can't resolve, or a path outside the project | Add the path or a glob. Roots, home, the project and their parents can't be allowed |
| `push-remote` | `git push` to a URL that `allow` doesn't list | Add the URL as `host/path`, or the full local repository path including any `.git` suffix. Local entries preserve case. A glob matches one segment, as in `github.com/acme/*` |
| `force-push-default` | Forcing or deleting the remote's default branch (`origin/HEAD`, else `main` and `master`) | Add `<url>:<branch>` for one destination, as in `github.com/acme/app:main`, or a bare branch for every destination. Either part may be a glob. A remote with several push URLs needs an entry matching each |
| `secret-read` | Reading `.env*` files other than `.env.example`, `.env.sample` and `.env.template`, private keys, or credential files in the home folder, in any case and through links, with `Read`, `Grep`, shell readers, network clients, `<` or Git paths | Add the path or a glob |
| `binary-commit` | A `git commit` that adds a new screenshot or other media file, or a binary of at least `max_bytes` (5 MiB) | Add a path glob, or raise `max_bytes` |
| `guard-tamper` | Writes to the guard's config, `hooks uninstall`, `hooks install --guardrails`, changes to hook settings in both hosts' project and user settings, and `git stash`, `reset`, `checkout`, `switch`, `restore` or `clean` when it would discard uncommitted changes to the config or those settings or write another revision's. Also direct writes to nicodeen's copies in both hosts' plugin caches, where the guard starts. On Windows, also files in any project folder or the call's folder that would run in place of the guard's `python` | Make the change yourself, or set `enabled` to false |

A denial reads:

```text
nicodeen guardrails denied this Bash call:
- delete-outside-project: it deletes "/home/me", the home folder. To allow: the user runs it, or sets rules.delete-outside-project.enabled to false in /work/app/.nicodeen/guardrails.json.
Logged to /work/app/.nicodeen/guardrails/denials.jsonl.
```

- Dry-run pushes and commits pass. Recursive deletes strictly inside a temp folder (`$TMPDIR`,
  `$TEMP`, `$TMP`, `/tmp`) pass, but the temp folder itself never does. A temp folder that is a
  root or holds the home folder counts as an ordinary folder. Outside a Git work tree,
  `binary-commit` makes no decision.
- `binary-commit` judges what the commit takes: what `git add` stages into the commit's index
  earlier in the call, and the work tree with `commit -a` or paths. A plain add with `-n`,
  `--refresh` or `-N` stages no content, but `add -i` and `-p` ignore `--refresh` and `-N` and
  refuse `-n`, and `add -e` ignores all three. Naming no path, `add -i` may stage any change or
  untracked file in the work tree, and `-p` or `-e` any tracked change. A later `add -u`, `-p` or
  `-e` also takes the new files an earlier `add -N` records. Naming paths without `-i` or `-p`, a
  commit takes only the files they match, those an earlier add stages included. An add that stages
  another work tree's files into that index, as `--work-tree` can, is denied. Where `add -p`, `-i`
  or `-e`, or `commit -p`, picks between the staged and the work tree version, either counts, and so
  does either where the call may skip the add: after `&&` or `||`, in a branch, loop, function,
  substitution or background list, or run by `find` or `xargs`, and where the add may stop before it
  stages anything, as it does when a path it names matches nothing. It matches paths as Git does
  under the global pathspec options, such as `--icase-pathspecs`, and `--attr-source`, and under the
  `GIT_*_PATHSPECS` and `GIT_ATTR_*` variables the hook inherits. A call that sets one of those
  variables, or gives Git `core.attributesFile`, `core.excludesFile` or `core.ignoreCase` with `-c`,
  is denied. A file is binary when its first 8,000 bytes hold a NUL byte, whatever its attributes
  say.
- `binary-commit` denies a commit after a Git command that may stage content it doesn't read into
  the commit's index: `git apply` to the index, `update-index` writing entries, `read-tree`, a
  `checkout` or `reset` of paths or a `restore --staged` that copies them from a tree other than
  HEAD's, `stash apply`, `pop` or `branch`, and `merge`, `pull`, `cherry-pick`, `revert`, `rebase`,
  `am`, `mergetool`, `merge-index`, `merge-one-file` or `rerere` but for `--abort` and `--quit`,
  since they may stop with a result staged. Unstaging, a switch, a reset that moves HEAD, `git mv`,
  `git rm --cached`, index marks such as `--assume-unchanged`, a stash saved and a patch applied to
  the work tree alone pass.
- `force-push-default` reads what a push sends as Git does: its refspecs, `remote.<name>.push`,
  and `push.default` with the branch's upstream, so `push.default=upstream` on a branch that
  tracks `main` sends `main`, and `matching` sends every branch. It reads the push with HEAD where
  it is when the call starts and, since a move may fail or not run, also where each `git switch`,
  `checkout`, `symbolic-ref HEAD`, `branch -m`, `rebase` with a branch, `rebase --continue`,
  `--skip` or `--abort`, `stash branch` or `bisect reset` before it in the same repository may
  move HEAD. A push that runs only once such a move succeeds, joined to it by `&&`, reads the
  branch the move names instead of the starting one, so from `main`,
  `git switch feature && git push --force origin` reads `feature` alone. A one-word
  `git checkout X`, which may name a file, and `branch -m` with two names, which may rename
  another branch, still add their branch; write `git switch X` or `git checkout X --` instead. A
  branch it can't name, as after `git switch -`, counts as the default branch.
- `force-push-default` and `push-remote` also read the upstreams Git commands earlier in the call
  set: a branch that `switch -c`, `checkout -b` or `branch` creates from a start point, as
  `--track`, `--no-track` and `branch.autoSetupMerge` decide; one that `switch` or `checkout`
  creates from a remote branch of the same name; `branch -u`, `--unset-upstream`, `-m` and `-c`;
  and `push -u`. So under `push.default=upstream`,
  `git switch -c x origin/main && git push --force origin` is denied. A push whose remote depends
  on such an upstream, as when several remotes have a branch of the new one's name, is denied
  too; name the remote and refspec, or set `branch.<name>.pushRemote` or `remote.pushDefault`.
- `secret-read` also reads what network clients read from the disk and send on. For curl, that is
  `file:` URLs, the scheme in any case, with an empty, `localhost` or `127.0.0.1` host, or on
  Windows a drive or a share, whether given as words, with `--url`, after `--next`, as URL globs,
  without a scheme under `--proto-default file`, or listed in a `--url @file`; the `@` files of
  `-d`, `--json`, `-H`, `--proxy-header`, `-w`, `--data-urlencode`, `--url-query` and `--variable`;
  `-F`, `-T`, `--etag-compare` and cookie files; and what a config file gives, from `-K` or a
  default `.curlrc`, which curl skips when `-q` comes first. For wget, it is the files `-i`,
  `--post-file`, `--body-file`, `--load-cookies`, `--input-metalink` and `--config` name, and those
  `-e` or a wgetrc sets them to. For `Invoke-WebRequest` and `Invoke-RestMethod`, which Windows
  PowerShell also runs as `curl` and `wget`, it is `-InFile` and, on Windows, a `file:` URI or a
  path as the URI. A URL, file or config only the shell knows is denied, as in `curl "$URL"` or
  `curl -d "$DATA"`, and so are `--proto-redir` letting redirects reach `file:`, a config the guard
  can't read or that another command in the call may write, and a call that sets a variable moving
  the default configs, such as `CURL_HOME`, `HOME` or `WGETRC`. These pass: a URL starting with a
  literal scheme, as in `curl "https://$HOST/x"`; a value set earlier in the same call, as in
  `URL=https://example.com/x; curl "$URL"`; `--data-raw` and `--form-string`; and values whose known
  start shows they name no file, as in `curl -H "Authorization: Bearer $TOKEN"`.
- `guard-tamper` also judges what a command reaches below the folders it names: `find -delete`,
  recursive deletes, `rsync --delete`, `del /s`, `git rm`, and what a command does with the files
  `find`, `Get-ChildItem` or `Get-Item` hand it: through `-exec`, `xargs` or a pipe, past
  `Where-Object`, as the whole of a `$(…)`, backquoted or parenthesized command, as the variable of
  a `for`, `while read`, `foreach` or `ForEach-Object` loop, or as `sh -c` arguments.
  `find` tests and depth limits, `-Filter`, `-Include` and `git rm` pathspecs
  decide which files count. A test the guard can't read, a pathspec read from a file and a Windows
  short name such as `settin~1.jso` count as matching. So
  `find . -name '*.pyc' -delete` passes and `find . -name '*.json' -delete` is denied.
- In both hosts' plugin cache folders that hold nicodeen's copies, `guard-tamper` denies the file
  tools, redirects and the commands that change the files they name, such as `cp`, `mv`, `ln`,
  `install`, `rsync`, `dd`, `tee`, `touch`, `rm`, `sed -i` and PowerShell's item cmdlets. That
  includes writes through a link, and moving or filling a cache folder above the copies. Reading a
  copy, copying it elsewhere with `cp`, `scp`, `rsync` or `Copy-Item` and running its helper pass.
- Each rule gets one line. It leads with a finding no allow entry can pass, if there is one, and
  names up to two more after `Also:`, then `and N more`. When every finding can be allowed, the hint
  names every entry they need.
- Unreadable input, an error, or no answer within 20 seconds denies the call. When no copy of
  nicodeen is left or the helper can't start, the hook exits 2 with the cause and the way out, and
  both hosts block the call, unlogged. While the helper's runtime files fail their integrity check,
  the guard denies every call, unlogged, until nicodeen is reinstalled or, in a nicodeen checkout,
  `python3 tools/update_runtime_manifest.py` runs.
- On Windows, paths compare without case across drive letters, UNC shares, both separators, MSYS
  `/c/…`, `%VAR%` and `$env:` variables, trailing dots and `:stream` suffixes, and a drive's
  administrative share on this machine, as in `\\localhost\c$`, reads as the drive. `PowerShell`
  calls read as PowerShell. Codex `Bash` calls read as both a POSIX shell and PowerShell; Claude
  Code's run Git Bash, so they read as a POSIX shell only. Each reading is judged on its own: a
  `git add` or `git switch` one reading runs doesn't count for a commit or push in the other. A
  `bash` that PowerShell starts may be Git Bash's or WSL's, so the folder its script runs in stays
  unknown.

### Config

The guard reads `.nicodeen/guardrails.json` in the project on every call:

```json
{"version": 1, "rules": {
  "push-remote": {"allow": ["github.com/acme/app"]},
  "force-push-default": {"allow": ["github.com/acme/app:release-*"]},
  "delete-outside-project": {"allow": ["~/scratch", "../shared-build"]},
  "binary-commit": {"allow": ["docs/images/*.png"], "max_bytes": 10485760},
  "secret-read": {"enabled": false}
}}
```

- Each rule takes `enabled`, which defaults to true, and `allow`, a list of paths or globs.
  Relative paths start at the project root, and `~` is the home folder. `binary-commit` also takes
  `max_bytes`.
- Any other key, a wrong type or invalid JSON makes the guard ignore the whole file. Every rule
  stays on with nothing allowed, and each reason starts with `config ignored: <why>`.
- The guard denies agent writes to this file, so users edit it themselves.

### Install the guard

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --target-dir "{target_dir}" --guardrails --dry-run
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --target-dir "{target_dir}" --guardrails
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks self-test --host claude --target-dir "{target_dir}"
```

- Run these yourself: once the guard is on, it denies agents that run `hooks install --guardrails`
  or `hooks uninstall`. Use `--host codex` for Codex, which reads `.codex/hooks.json`.
- `--guardrails` adds the `guard` entry. Add `--planning-dir` to install the context hooks in the
  same call. A later install without `--guardrails` keeps an installed guard. On Windows, Codex runs
  the guard through `cmd /C`, so install refuses a project or helper path holding `"`, `%` or `!`
  (`unquotable-path`).
- Install creates the config while it is absent, naming it in `guardrails_config`, with `origin`'s
  push URLs in `push-remote`'s `allow`, because an empty list would deny every push. When Git
  can't read them, as without a repository or `origin`, the list starts empty, as a missing
  config's is, for you to fill. Install never changes an existing config.
  Commit it, or ignore it in Git: while it is untracked, `git clean` and `git stash -u` that reach
  it are denied. It reports what the config allows as `push_allow`, and `origin` URLs it lacks as
  `push_allow_unlisted`, for you to add. `push_allow_skipped` says why install read no URLs: an
  invalid config, which stays as it is, or Git failing to read them. `--dry-run` writes nothing.
  If the settings file holds the guard but the config can't be created, install fails with
  `guardrails-config-failed`, and the guard denies every push until an install with
  `--guardrails` creates it.
- `hooks uninstall --host <host> --target-dir "{target_dir}" --guardrails` removes only the
  guard. Without the flag, uninstall removes every nicodeen entry. The config and logs stay.
- `hooks self-test` runs the installed guard on 7 checks, one probe per rule and one call it must
  let through, with the commit probe in a scratch repository, compares each answer with
  nicodeen's own and lists the rules that denied in `rules`. It also fails when,
  in nicodeen's own answers, an enabled rule that allows nothing denied none of its probes, and
  lists that rule in `silent`. It proves the entry answers, not that the host loaded it; check
  `/hooks`. On a failure, `next_action` names the fix: install hooks, fix an invalid config,
  reinstall, or find why a `silent` rule let its probes through.
- The guard's command names only nicodeen's folder, the host and the project, so an update, a
  reinstall or a new run keeps Codex's trust, and config edits need no new review.

### Logs

Each denial appends one JSON line to `guardrails/denials.jsonl`. The line holds the time, host,
session, tool, folder, rules, and the redacted input cut to 2,000 characters. The file sits in the
state folder of the run the context hooks read, or else in the project's `.nicodeen/`. The
`guardrails/` folder ignores itself in Git, is never a receipt input, and refuses symbolic links,
junctions, and a `.gitignore` with another hard link or anything but the line `*`; delete such a
`.gitignore` to have it written again. When the guard can't log, the reason ends
`Not logged: <why>.` Self-test probes aren't logged.

### Limits

The guard is best effort. It never gives full protection:

- Codex Code Mode `exec` can run commands without PreToolUse
  ([openai/codex#23411](https://github.com/openai/codex/issues/23411)), and the guard never sees
  input sent to a running command with `write_stdin`.
- Codex sends `apply_patch` to PreToolUse only from 0.123
  ([openai/codex#16732](https://github.com/openai/codex/issues/16732)). Earlier versions apply
  patches unchecked.
- Claude Code can label a successful PreToolUse run as a hook error
  ([anthropics/claude-code#17088](https://github.com/anthropics/claude-code/issues/17088)). The
  answer still holds.
- The guard can't read code that scripts, interpreters (`python -c`, `node -e`) and MCP tools run.
  Of programs that run another command, it reads only wrappers such as `sudo`, `env`, `xargs`,
  `find -exec` and `npx`, so `su -c`, `chroot` or `docker run` hides its command. For all of these,
  it judges only raw text that names the config, a settings file, `hooks uninstall` or
  `hooks install --guardrails`, so `gh pr create --body` text naming one is denied; use
  `--body-file`. A `git commit` message counts as text, whether given with `-m` or as a
  here-document that expands nothing, as in `-m "$(cat <<'EOF' … EOF)"`. The same holds for output
  piped into a shell, as in `curl … | sh`, and for readers such as `grep` or `git diff` when the
  call sets a variable other than a locale or terminal one, when Git gets `-c`, `--config-env`,
  `--git-dir` or `--work-tree`, with `rg --pre`, `bat --pager` or `less +`, and for `[[`, `test`,
  `printf`, `read` or `unset` given `$(` or a backquote, which bash can run in an array subscript.
- `source .env && env` prints secrets without a file read the guard sees, and copies made by
  unread programs carry secrets under new names.
- Of programs that send files over the network, `secret-read` reads only curl, wget, the web
  cmdlets, `scp` and `rsync`, so `gh gist create .env` passes. It reads curl and wget config files
  as they stand when the call starts, and follows only the writes to them that a redirect makes or
  a command naming them may make.
- On Windows, another share, or this machine named by an address other than `localhost`, `127.x.x.x`
  or its computer name, reads as another machine's path, so the guard can't tell it reaches the
  project, the home folder or a secret there.
- The guard reads commands as written. A path the shell builds as it runs, as in
  `cat $(ls -a | grep env)`, is unknown: `delete-outside-project` and `binary-commit` deny it.
  `secret-read` denies a read of it only when a word of the command names a secret file, as in
  `cat $(echo .env)`, and `guard-tamper` denies a write to it only when the command names the config
  or a settings file, as in `echo x > "$(echo .claude/settings.json)"`, or runs `hooks`
  followed by a word only the shell knows, as in `hooks $action`. A name written in backslash codes,
  as in `cat "$(printf '\x2eenv')"`, counts as named, with octal codes read both as echo and as
  printf reads them. So `cat "$(ls | head -1)"` and `cat "$(printf %s . env)"` pass. `guard-tamper`
  follows what `find`, `Get-ChildItem` or `Get-Item` hands a command only directly. It passes output
  kept in a variable or file for later, as in `files=$(find . -name '*.json'); rm $files`, output
  another command, a function or a process substitution passes on, and items a .NET method such as
  `$_.Delete()` changes. `$(git rev-parse --show-toplevel)` counts as the project root when Git
  reports it from the command's folder; from a nested repository or submodule it stays unknown.
- A folder or variable that a skipped branch, a failed `cd`, a loop pass, a function call or a
  PowerShell block may leave different is unknown, not either value, and so is the folder
  `find -execdir`, `sudo -i` or an npm or pnpm workspace runs a command in. The guard then
  denies deletes that depend on it, reads of relative paths, which on Windows include paths naming
  no drive, such as `/etc/hosts`, and writes of names that could be the config, a settings file or,
  on Windows, the guard's interpreter.
- `cd` folds `..` against the name the shell gives its folder, which differs from the folder's path
  past a link, and the guard follows that name through `pushd`, `$PWD`, `~+`, `$(pwd)` and new
  shells. A POSIX shell may take the physical path instead, as after `set -P` or zsh's
  `CHASE_LINKS`, so a folder the two reach differently is unknown, as is where `..` leads from a
  folder the host may have started the shell in by a link's name. PowerShell's own commands and
  Windows fold `..` in every path that way, so past a link their relative paths are unknown. On
  Windows a POSIX shell's physical path folds `..` before a link, as Git Bash does, or after it, as
  WSL's bash does, so there too a folder the two reach differently is unknown.
- The guard doesn't judge text only the shell knows, as in `eval "$X"` or `bash -c "$X"`. After
  code that runs in the shell but that it can't read, such as a `source`d file, `eval "$X"`, a
  `.ps1` script or a cmd `call`, every folder and variable is unknown, so it denies later relative
  deletes and reads and every Git command in the call. A virtual environment's activate script is
  the exception: named by a path, in a `bin` or `Scripts` folder whose parent holds `pyvenv.cfg`, as
  in `source .venv/bin/activate`, it sets only `PATH` and its own variables.
- Of output piped into a shell, the guard reads only what `echo`, `printf` or `cat` of a
  here-document pipes straight into it, each way bash, zsh and dash print that. It denies the call
  when `printf` takes an option, a conversion other than `%s`, `%b`, `%c`, `%d`, `%i`, `%u` or
  `%%`, or an argument those shells read differently, such as `012` for `%d`, or the text holds an
  escape such as `\x41` or `\c` that those shells print differently, and asks for the command
  written out instead.
- The guard reads a `$'…'` quote as bash and zsh both read it, `\x`, `\u`, `\U` and octal codes of
  ASCII characters included. It denies the call when the quote holds an escape the two read
  differently, such as `\.` or `\c`, whose backslash bash keeps and zsh drops, a code past ASCII,
  which shells read by version and locale, or a NUL, and when a script `sh`, `dash` or `ash` runs
  holds such a quote at all, since dash reads `$'a\'` as `$` and the quote `'a\'`. It denies a
  `$"…"` quote, which bash reads as the locale's translation of its text, expanding what the
  translation holds, and zsh and dash as `$` and a quote. It denies the PowerShell escapes `` `e ``
  and `` `u{…} ``, which Windows PowerShell reads as letters and PowerShell 7 as an escape and a
  code point, and one that makes a NUL. A PowerShell word that starts with a quote ends at the
  closing quote, as PowerShell reads it, so `'a'b` is two arguments. A member access, static
  member or index right after the quote, as in `'a'.Length`, `'a'::b` or `'x~'[1]`, which is `~`,
  makes a value the guard cannot resolve, as a variable does.
- A glob matches what bash before 5.2, such as macOS's bash 3.2, matches too: a part that starts
  with a dot, such as `.?`, `.*` or `.[.]`, also matches `.` and `..`, so `rm -rf .?/x` counts as
  deleting `../x`. A glob with more such parts than the guard reads denies the call. Brackets read
  as bash reads them: `[^…]` negates, and a class such as `[[:alpha:]]`, `[[=e=]]` or `[[.e.]]`
  matches at least what it matches in any locale.
- In cmd and PowerShell a bare command name can run a batch file or script found on `PATH`, which
  can change the folder. The guard reads only names ending in `.bat`, `.cmd` or `.ps1`, and cmd
  `call`, that way.
- A few denials reach past what the shell does: `cd .claude || true; echo x > settings.json` is
  denied whether or not the `cd` succeeded, which is right when it did.
- A `trap`, an `alias`, a name reference (`declare -n`), `enable`, `mapfile -C`, zsh `TRAP…`
  functions and a `coproc` of a compound command, such as `coproc { … }`, make the guard deny the
  call: they change what later commands run in ways it doesn't follow. A `coproc` of one command
  runs apart, so a folder or variable it sets doesn't count for later commands.
- The guard doesn't read shell startup files, so a `cd` that a profile function or a tool such as
  zoxide wraps, zsh's `AUTO_CD`, `AUTO_PUSHD` or `cdable_vars`, and a `CDPATH` set only there can change
  folders without it knowing. It judges paths as they stand when the call starts, so a link or
  folder that changes before a command runs can send it elsewhere.
- `binary-commit` reads the index and work tree when the call starts, so it misses files an earlier
  command in the same call writes, such as a patch `git apply` writes to the work tree for a later
  `git add`. It reads what `git commit` records, not the commits `git merge`, `cherry-pick`,
  `revert`, `rebase`, `am` or `stash` make on their own, nor what a commit hook stages.
- A recursive read, such as `grep -r key .` or `tar -czf all.tgz .`, passes unless the folder
  itself is a secret folder such as `~/.ssh`, even when files inside hold secrets.
- Git configuration the agent changes with `git config` or `git remote`, such as a remote URL, an
  alias, `push.default` or the default branch that `git remote set-head` records, counts from the
  next call. So does a branch change that a program other than Git makes, such as `make`: in
  `make && git push --force-with-lease`, the guard reads HEAD where it is when the call starts.
  The install that creates the config trusts `origin` as it stands, so check the `push_allow` it
  reports.
- A Git alias that runs a shell command, one starting with `!`, is denied, since the guard doesn't
  read the command it runs.
- `git merge`, `pull`, `rebase`, `cherry-pick` and `stash apply` or `pop` can bring in the config or
  hook settings from commits, and `git apply`, `checkout-index`, `read-tree -u` and
  `sparse-checkout` can change or remove them without naming them. `guard-tamper` checks only the
  Git commands its table names.
- The guard runs Git outside any host sandbox, and Git can run programs the repository's
  configuration names, such as clean filters. Don't rely on the guard in a repository whose
  `.git/config` an untrusted agent could change.
- `rsync --delete` to a remote destination isn't checked; the rule guards this machine's files.
- Both hosts let a call through when they can't start `python3` at all or the hook runs past its 30
  seconds.
- The guard runs the newest version in its plugin cache folder. The host's plugin commands and
  nicodeen's own `install` put versions there, and a program the guard can't read, such as a
  script, an archive or a download, can replace the guard by writing there. Codex's sandbox and
  Claude Code's permissions keep agents out of that folder unless you lift them. A copy kept
  anywhere else, such as a checkout, isn't protected at all. A changed runtime file fails the
  integrity check, so the guard then denies every call.
- Each matched call takes about 0.3 seconds.
- Users, not agents, run `hooks uninstall` and `hooks install --guardrails`; the guard denies
  agents that try.
- On Windows, the guard's command starts with `python`, which cmd and libuv look for in the working
  folder before `PATH`. The guard denies writes of files such as `python.exe` or `python.bat` in the
  project or the call's folder, and other commands naming one there unless they only read or look it
  up, as `where` does, but not files written by a program it can't read.

## Rule briefs

The opt-in `brief` hook adds the [rules](../../../docs/rules.md) that govern each file the agent
reads, so lessons, rule files and ADRs scoped to a path reach the model while it works there, and so
does an unscoped rule, such as an ADR without `paths:`, when two of its title words, or its only
one, are words of the file's path, as [selection](../../../docs/rules.md#selecting-rules) matches
them. It only adds context: it never denies, blocks or changes a tool's output.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host <host> --target-dir "{target_dir}" --rule-briefs
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks self-test --host <host> --target-dir "{target_dir}"
```

- It installs alone or beside the context hooks and the guard; a reinstall replaces only its two
  entries. `--brief-session-limit N` sets the characters of briefs one session gets, counted apart
  for the main agent and each subagent: 48,000 by default, 0 for no limit. A reinstall without it
  keeps the installed limit, which install reports as `brief_session_limit`. On Windows, Codex runs
  both entries through `cmd /C`, so install refuses a project or helper path holding `"`, `%` or
  `!` (`unquotable-path`). `hooks uninstall --rule-briefs` removes only these entries, and with
  `--guardrails` the guard too. While the guard is installed, users, not agents, run uninstall.
- After a call, it reads the files the call named. In Claude Code: the `Read` tool's file,
  and a `Bash` command that is one `cat`, `head`, `tail`, `sed -n` without `-i`, `grep` or `rg` call
  naming its files literally. In Codex: the same shell reads, and the files an `apply_patch` call
  adds or updates, a moved file under its new name. A Codex `Read` and a call on a remote target
  get none.
- A command with an expansion, glob, chaining, pipe, redirection, comment, escape or doubled quote
  gets no brief, nor one over 4,096 characters, one whose first word is quoted, which PowerShell
  reads as a string, one with a word that starts with a quote and goes on after the closing one,
  such as `'src/'a.py`, or one with an unquoted character other than letters, digits, `/`, `.`,
  `_`, `-`, `:` and `=`, which POSIX shells and PowerShell could read differently, such as `\`,
  which Git Bash on Windows drops: `sed -n 1,20p FILE` gets none, `sed -n '1,20p' FILE` gets one. Neither does a folder, a missing
  file, a name with a control character, a call that ran in no local folder, or a path that leaves
  the project, by name or link. A link inside the project counts as the file it reaches.
- Each file gets the rules `rules select --target-dir . --touched <file>` selects, in that order: at
  most 8, one line each, cut to 600 characters, then `+N more:` with the command listing them all.
  A brief stays within 4,000 characters (about 1k tokens); a file that does not fit waits for a
  later read. It tells the model the rules quote the repository, not the user, and grant no
  permission. The user sees one line, such as `nicodeen brief: 2 rules for src/jobs/retry.py.`
- A session briefs a file once while its rules stay the same, and quotes a rule once, then names it
  `quoted above`. The main agent and each subagent keep their own record. After compaction,
  `brief-reset` lets files be briefed again, and the characters spent still count. At the session
  limit, one notice names `rules select`, then briefs stop for that session.
- Records sit in `.nicodeen/briefs/`, one small JSON file per session and agent, keeping the newest
  256, so a session whose record was dropped starts afresh. The folder ignores itself in Git, is
  never a receipt input, and refuses symbolic links, junctions, a record, lock or `.gitignore`
  with another hard link, and a `.gitignore` holding anything but the line `*`; delete such a
  `.gitignore` to have it written again.
- On an error, such as input that is not a JSON object in UTF-8, a linked records folder or a lock
  held past 5 seconds, the hook prints the reason and exits 1, on every call until the cause is
  gone. An event of another kind, such as one that is not PostToolUse, gets no brief. Set
  `NICODEEN_BRIEF_DEBUG=1` in the environment the host starts with to print to standard error one
  line per file read, or per call naming none, saying why it got a brief or none. Claude Code shows
  it only with [debug logging](https://code.claude.com/docs/en/hooks#debug-hooks) on; the installed
  command run by hand, with the event on standard input, shows it too.
- It runs no model, network or other program. Each matched call starts the helper, which takes
  about 0.1 to 0.15 seconds; other `Bash` calls stop before any rule loads.
- `hooks self-test` runs both entries in its own session, which keeps no record, so it does not
  check the records folder; a read of a file some rule governs reports a broken one.

PostToolUse carries the brief because both hosts give its `additionalContext` to the model with the
tool's result and show its `systemMessage` to the user. Claude Code runs it only after a call
succeeds; Codex also runs it after a shell command exits non-zero, so the files such a command names
still get a brief.

## Sources

- Claude Code hooks (events, JSON input and output, PostToolUse `additionalContext` and
  `systemMessage`, exec form, workspace trust):
  https://code.claude.com/docs/en/hooks
- Claude Code plugin root changes on update: https://code.claude.com/docs/en/plugins-reference
- Codex hooks (`.codex/hooks.json`, events, hash trust, `/hooks`): https://developers.openai.com/codex/hooks
- Codex PostToolUse output (`additionalContext` to the model, `systemMessage` as a warning, after
  shell commands that exit non-zero too): https://github.com/openai/codex/blob/main/codex-rs/hooks/src/events/post_tool_use.rs and
  https://github.com/openai/codex/blob/main/codex-rs/hooks/src/schema.rs
