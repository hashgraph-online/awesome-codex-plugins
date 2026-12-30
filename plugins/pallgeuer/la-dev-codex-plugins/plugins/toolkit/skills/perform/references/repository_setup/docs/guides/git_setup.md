# Recommended Git setup

Use this guide for a practical Git configuration and a small set of optional terminal/desktop tools on Ubuntu 18.04+ and macOS 14+. It works independently of Codex, the marketplace plugins and an administration workspace. Select the parts you want; none of the optional tools is a project dependency.

## Inspect and select

Inspect the installed Git, relevant configuration and existing repository state before changes:

```bash
git --version
git status --short --branch
git config --show-origin --get-regexp '^(user\.(name|email)|core\.(editor|pager)|init\.defaultbranch|pull\.ff|push\.default|fetch\.prune|merge\.conflictstyle|interactive\.difffilter|delta\..*|alias\.(lg|word-diff))$'
```

Run the status command inside an existing repository. An unset configuration query can exit with status 1. Review identity locally; avoid dumping complete configuration, which can include credentials or private remote URLs.

Preserve working tools, credential helpers, repository overrides and explicit preferences. Agree on proposed installations and global changes before applying them. Merge individual settings rather than replacing configuration files. Git settings affect ordinary commands; GUI options and command-line/environment overrides can change the effective behavior.

Follow maintained [Git installation instructions](https://git-scm.com/install/) for the actual platform. Reuse an appropriate existing package manager; installing a package manager or adding a package source is a separate choice. Verify executable paths in the terminal that will use them.

## Core defaults and history

Confirm the intended author name/email and whether they should apply globally or only to a repository. Set the selected identity explicitly, using `git config --local` inside a repository for a project-specific identity. Do not copy another machine's author details.

For a new setup, the following are recommended defaults. Preserve existing choices unless changing them is agreed:

```bash
git config --global pull.ff only
git config --global push.default simple
git config --global fetch.prune true
```

- `pull.ff=only` stops when histories diverge, leaving an explicit merge/rebase decision.
- `push.default=simple` uses the current branch and checks the upstream branch name in the usual central workflow; it does not publish all branches or new tags.
- `fetch.prune=true` removes obsolete remote-tracking branches during fetch. It does not delete local branches or request tag pruning; inspect any existing custom refspecs/pruning settings.

On Git 2.28+, recommend `main` for newly initialized repositories; this does not rename existing branches:

```bash
git config --global init.defaultBranch main
```

On older Git, leave that unsupported default unset and choose the initial branch explicitly when establishing a repository. On Git 2.35+, recommend `zdiff3`, which includes the base version in conflicts while trimming matching boundary lines:

```bash
git config --global merge.conflictStyle zdiff3
```

With older Git, use the supported `diff3` style if base context is wanted. These optional preferences do not require a Git upgrade. See the [Git configuration manual](https://git-scm.com/docs/git-config) and the [2.28](https://github.com/git/git/blob/v2.28.0/Documentation/RelNotes/2.28.0.txt) and [2.35](https://github.com/git/git/blob/v2.35.0/Documentation/RelNotes/2.35.0.txt) release notes.

The following optional history alias shows the graph, abbreviated commits, decorations, subjects, relative committer dates and authors:

```bash
git config --global alias.lg "log --graph --pretty=format:'%Cred%h%Creset -%C(yellow)%d%Creset %s %Cgreen(%cr) %C(bold blue)<%an>%Creset' --abbrev-commit --date=relative"
git lg --all
```

### Editor

Choose an installed editor that stays running until editing is complete. For terminal use, for example:

```bash
git config --global core.editor vim
```

A desktop editor is also suitable when its invocation waits for the document to close; check its current CLI rather than assuming a `--wait` or `--block` flag. Preserve an explicitly selected `GIT_EDITOR`. Over SSH, use a terminal editor, for example `GIT_EDITOR=vim git commit` in an interactive terminal. If automating editor selection, adapt it to the actual shell and preserve existing initialization; a desktop session and an SSH session may need different editors.

## Delta and native word diffs

[Delta](https://dandavison.github.io/delta/) adds readable unified terminal diffs, within-line emphasis, line numbers and navigation. Install both its `delta` executable and a suitable `less` before setting the pager:

- Ubuntu: when `git-delta` is available in the configured repositories, review the transaction and install with `sudo apt-get install git-delta less`. Older Ubuntu releases may need another method from the [official installation guide](https://dandavison.github.io/delta/installation.html); select a compatible OS/architecture build rather than assuming a current binary works on an older system.
- macOS: with Homebrew already selected, use `brew install git-delta less`. Otherwise follow the same official guide for the chosen manager or compatible release. Verify that the intended `less` is on PATH.

```bash
delta --version
less --version
```

The recommended profile keeps diff colours and within-line emphasis while disabling language syntax colouring:

```bash
git config --global core.pager delta
git config --global interactive.diffFilter 'delta --color-only'
git config --global delta.side-by-side false
git config --global delta.line-numbers true
git config --global delta.navigate true
git config --global delta.syntax-theme none
git config --global delta.zero-style raw
git config --global alias.word-diff '-c core.pager="less -R" diff --word-diff=color'
```

`core.pager=delta` selects Delta for ordinary paged Git output; the interactive filter also formats `git add -p` display. Delta's `n`/`N` keys navigate diff sections and `q` exits the pager. Use `git -c delta.side-by-side=true diff` for a one-off wider comparison.

Use the dedicated `git word-diff` alias for Git-native word-level changes:

```bash
git word-diff
git word-diff --cached
git word-diff -- "path/to/file.md"
git word-diff --cached -- "path/to/file.md"
git --no-pager word-diff -- "path/to/file.md"
```

The alias preserves normal diff arguments and repository-relative paths while using `less -R` for this invocation. Ordinary diffs continue through Delta. `git --no-pager diff` bypasses Delta for ordinary raw output.

Do not pass native Git word-diff output through Delta. Git removes unified context prefixes in word-diff output, so unchanged Markdown bullets can look like deletion markers to Delta and appear falsely red. This was reproduced with Git 2.53.0 and Delta 0.18.2; `zero-style=raw` and Delta's raw/colour-only modes did not establish safe rendering. Keep this limitation distinct from actual source deletions.

If the alias is absent, use `git -c core.pager="less -R" diff --word-diff=color`. If paging differs from the configuration, inspect `GIT_PAGER` and applicable `pager.diff`/`pager.word-diff` settings: an explicit `GIT_PAGER` overrides `core.pager`. A leading `git --paginate word-diff` can start the configured pager before the alias's `-c` is processed. When forcing pagination, use `GIT_PAGER='less -R' git --paginate word-diff`; for capture, use `git --no-pager word-diff`. Do not change unrelated pager preferences automatically.

## Optional toolbox

Choose tools by the work you do. Review each installation's dependencies; a GUI is unnecessary for terminal/SSH workflows. On Ubuntu, install selected available packages with APT after reviewing the transaction. On macOS, use the linked provider's current instructions or a selected package manager; do not assume every Ubuntu package has an equivalent macOS build.

| Tool                                        | Purpose and first use                                                                      | Installation and platform notes                                                                                                                                                                               |
|---------------------------------------------|--------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [Tig](https://jonas.github.io/tig/)         | Terminal history, blame and staging: `tig --all`, `tig blame FILE`, `tig status`.          | Ubuntu package `tig`; macOS package-manager/build options in its [installation guide](https://jonas.github.io/tig/INSTALL.html).                                                                              |
| [Git Cola](https://git-cola.github.io/)     | Graphical staging, partial staging and commits: `git cola`.                                | Ubuntu package `git-cola`; Python/PyQt dependencies. Follow its [downloads](https://git-cola.github.io/downloads.html) for macOS.                                                                             |
| [git gui](https://git-scm.com/docs/git-gui) | Alternative graphical staging/commit interface: `git gui`.                                 | Tcl/Tk application, sometimes packaged separately from Git. Ubuntu package `git-gui`; with selected Homebrew, [`brew install git-gui`](https://formulae.brew.sh/formula/git-gui), which also includes `gitk`. |
| [QGit](https://github.com/tibirna/qgit)     | Optional graphical history/file-history browser: `qgit --all`.                             | Qt-based; Ubuntu package `qgit`. Follow its provider/build guidance where a suitable package is unavailable; it is not required on macOS.                                                                     |
| [KDiff3](https://apps.kde.org/kdiff3/)      | Optional two/three-way comparison and merge tool; integrate as described below.            | KDE/Qt application with additional dependencies. Ubuntu package `kdiff3`; check KDE's macOS availability and compatible build. Do not assume a KDE desktop or copy Linux paths to macOS.                      |
| [GitHub CLI](https://cli.github.com/)       | GitHub repository/PR workflows and authentication: `gh auth status --hostname github.com`. | Needed only for GitHub workflows. Ubuntu package `gh` where available; use the [provider installation instructions](https://github.com/cli/cli#installation) for the actual platform.                         |
| [Git LFS](https://git-lfs.com/)             | Large-file storage for repositories that use it: `git lfs version`.                        | Ubuntu package `git-lfs`; macOS installation choices include `brew install git-lfs`. Tracking patterns and server support are repository-specific decisions.                                                  |

### Graphical comparison and merging

Inspect installed choices with `git difftool --tool-help` and `git mergetool --tool-help`. Keep an existing preferred tool. If KDiff3 is selected and its executable is available:

```bash
git config --global diff.tool kdiff3
git config --global merge.tool kdiff3
git difftool -- "path/to/file.md"
git difftool --cached -- "path/to/file.md"
```

Set `difftool.kdiff3.path` and `mergetool.kdiff3.path` only when discovery requires an explicitly verified executable path. Use `git mergetool` during an actual conflict, inspect the saved result and finish the active merge/rebase deliberately. Keep native prompts, merge arguments and backup handling unless changing them is explicitly selected. Desktop/Wayland workarounds and serialized GUI layouts belong in machine-specific notes.

In Tig, Enter opens a selection, Tab switches focus, `s` opens status, `u` stages/unstages the selected file/hunk, `h` shows help and `q` closes a view. Check the installed version's view-specific navigation bindings before customization: Up/Down can change the parent selection rather than scroll the focused pane. Terminal-specific key sequences are not portable defaults.

### Git Cola diff colors

#### Use native settings in a supporting package

[Git Cola 4.21.0](https://github.com/git-cola/git-cola/releases/tag/v4.21.0) is the first upstream release with the [native diff color overrides](https://github.com/git-cola/git-cola/blob/v4.21.0/docs/git-cola.rst#configuration-variables). Use 4.21.0 or later, or a distribution build that backports these keys. Confirm that the packaged launcher shows the requested colors in a disposable repository. Git can store these keys even when the application ignores them. Builds without the overrides use `cola.color.add`, `cola.color.remove`, and `cola.color.text` and their derived colors.

| Keys under `cola.color`                | Color role                                                               |
|----------------------------------------|--------------------------------------------------------------------------|
| `addline`, `removeline`                | Backgrounds for entire added and removed lines                           |
| `wholelinetext`                        | Foreground for the base added and removed line formats                   |
| `addspan`, `removespan`                | Backgrounds for inserted and deleted spans                               |
| `preservedoldspan`, `preservednewspan` | Backgrounds for retained text on the old and new sides of an edited line |
| `replacedoldspan`, `replacednewspan`   | Backgrounds for replaced text on the old and new sides                   |
| `trailingwhitespace`                   | Warning background for trailing whitespace on added lines                |

Unset or invalid overrides retain their defaults, including colors derived from `add` and `remove`. `cola.color.text` still sets the foreground inside intra-line highlights and is the fallback for `wholelinetext`. Word and character modes use the same span keys. Line-only mode uses the base line formats and can still mark trailing whitespace. When whitespace warnings are enabled, they are drawn over overlapping spans.

Try this example in a disposable repository. It sets dark text for intra-line spans and light text for whole-line changes. The settings apply only to that repository.

```bash
git config --local cola.color.text '#030303'
git config --local cola.color.addline '#16483F'
git config --local cola.color.removeline '#663246'
git config --local cola.color.wholelinetext '#FFF8EA'
git config --local cola.color.addspan '#81D9BD'
git config --local cola.color.removespan '#FF9DA5'
git config --local cola.color.preservedoldspan '#E2C8B2'
git config --local cola.color.preservednewspan '#C8D9EC'
git config --local cola.color.replacedoldspan '#F6C75D'
git config --local cola.color.replacednewspan '#B9AAF7'
git config --local cola.color.trailingwhitespace '#FF9F54'
```

Open the repository in a fresh Git Cola instance. Compare whole-line additions and deletions and edits that insert, delete, preserve, and replace words. Include trailing spaces on a new line and an edited line, then check word, character, and line-only modes. Check foreground contrast with your active theme before selecting colors for everyday use.

If you want the tested palette as your user-wide default, review existing `cola.color.*` values and apply your chosen settings with `--global` in place of `--local`. Repository-local values override the global defaults. Open another repository without palette overrides in a fresh Git Cola instance to check the result.

#### Use a launcher on older Linux packages

The [fallback files](https://github.com/pallgeuer/la-dev-codex-plugins/tree/develop/docs/guides/git-cola) contain `git-cola-palette.py` and `diff-colors.example.json`. The launcher uses the Python interpreter and Qt bindings supplied by the distribution's Git Cola package. It applies the palette to that process and passes the original arguments to the packaged Python launcher. It was checked with the Linux Git Cola 4.20.1 package and uses its private highlighter interface, so repeat the color check after an upgrade. For a build that cannot use this launcher, the base Git config colors remain available.

1. Inspect the packaged Python launcher and its interpreter. The example uses `/usr/bin/git-cola` and `/usr/bin/python3`; edit `PACKAGED_ENTRY_POINT` and the shebang in your copy if the package uses different absolute paths. Confirm that the package imports `cola` and `qtpy` under that interpreter.
2. Save the example JSON as `git-cola/diff-colors.json` below `$XDG_CONFIG_HOME` (default `~/.config`). Edit the `#RRGGBB` values for whole lines, spans and trailing whitespace. Span foreground still comes from `cola.color.text`. Use `git config --local cola.color.text '#030303'` in the test repository to try the sample light-background spans. A missing or invalid palette or an incompatible highlighter reported by the launcher uses stock formatting and prints a warning.
3. Inspect any existing user commands and desktop overrides before installing. Copy the launcher as `~/.local/bin/git-cola` with mode `0755`, and put that directory before the package directory on `PATH`. If you use `cola` as an alternate command, a user symlink to `git-cola` can select the same wrapper. Check `git-cola --version`, `git cola --version`, and the same visual cases as the native example. An explicit invocation of the packaged executable bypasses the wrapper.
4. For application-menu and folder launches, derive user desktop entries from the current same-named package entries under `/usr/share/applications`. Use the absolute wrapper path in `Exec` and `TryExec` where present. Preserve the package arguments and desktop field codes, including the folder entry's `%f`. Validate the entries with `desktop-file-validate` and check each launch path. Refresh the desktop's application index if needed (on KDE Plasma 6, `kbuildsycoca6 --noincremental`).

When a supporting package is available, first verify the native palette using the packaged executable. After previewing the settings and checking for local edits, retire only the wrapper, symlink, palette file, and desktop overrides you installed for this setup. Recheck the terminal, menu, and folder launches through the package.

### Authentication and LFS

Preserve working Git transport authentication and existing credential stores. Git author identity, Git SSH/HTTPS access and GitHub API authentication are separate. For GitHub, follow [`gh auth login`](https://cli.github.com/manual/gh_auth_login), selecting the intended protocol and completing authentication in the user's own terminal/browser. Check secure credential storage; do not print tokens or silently accept plaintext fallback when a secure store fails.

After selecting LFS, `git lfs install --skip-repo` configures user filters without installing a hook in the current repository. Some package installers also initialize system filters; inspect effective state. In an adopting repository, review existing hooks before `git lfs install`, select tracking patterns explicitly, and commit the resulting `.gitattributes` through the normal review process. Do not implicitly migrate existing history. See the [LFS initialization options](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-install.adoc).

## Workflow and verification

Run these commands inside the intended repository. Commit, publication and destructive-operation permissions remain separate from setup recommendations.

| Task                        | Terminal workflow                                                                                                                                          |
|-----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inspect changes             | `git status --short --branch`; `git diff`; `git diff --cached`. Ordinary diffs omit untracked file contents.                                               |
| Inspect word changes        | `git word-diff -- FILE`; `git word-diff --cached -- FILE`.                                                                                                 |
| Stage selected work         | `git add -- FILE` or `git add -p`; inspect `git diff --cached` before committing.                                                                          |
| Inspect history             | `git lg --all`, `git log -- FILE`, `git blame -- FILE`, or the selected browser.                                                                           |
| Fetch and integrate         | `git fetch`; inspect the graph; `git pull` accepts a fast-forward under the selected policy. Resolve divergence through an explicitly chosen merge/rebase. |
| First push                  | `git push -u origin BRANCH` after reviewing the remote and branch; later `git push`.                                                                       |
| Resolve a conflict          | `git mergetool` if configured; inspect the result and status, then finish the active merge/rebase.                                                         |
| Create/publish one tag      | `git tag -a v1.0 -m "Release 1.0"`; inspect `git show v1.0`; publish that tag explicitly with `git push origin v1.0`.                                      |
| Inspect previous local tips | `git reflog`; inspect candidates with `git show COMMIT` before selecting recovery.                                                                         |

Review GUI command previews: explicit pull/push/tag options can override Git defaults. Automatic inclusion of every local tag is a separate preference, not part of this recommendation.

Verify only the selected features: effective settings and executable paths, normal versus word-level diffs (including unchanged Markdown bullets), staged/unstaged argument forwarding, editor wait behavior and optional tools. Use disposable fixtures for staging/merge/LFS checks, keeping real indexes and existing hooks intact. Confirm pager selection in an actual terminal; redirected output alone cannot establish which pager launches. Commits, remotes, pushes and credential changes used for tests still need applicable authorization.

Use the [computer workspace recipe](computer_workspace/computer_workspace_recipe.md) if you want an administration knowledgebase for machine-specific choices and verification records.
