# Sharing records through Git, by category or path

Changing what a site shares, the repository that holds the records, the personal room, and changes
that come in with a pull.

To share more or less, use `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" share`, the same operation the
app (the project's Settings, What your team gets) and the CLI use. `ns share` shows each category (plans, decisions, receipts,
evidence, events, catalogs, rules) and each path with its actual files, what Git tracks, ignores or
does not know, links in shared records others cannot follow, the pages Nightshift draws that others
can rebuild from what is shared (`reconstructable`), the person's own files and folders the team gets
(`own`), except evidence, keep, characters, the provision baseline, the receipts repository, and an image or JSON file in an item's receipt folder, secrets, keys, raw sessions, runtime state or databases that would
be shared, shared records that name this computer, and, while `takeOutSecrets` is true, shared files whose text seems to hold a
password, key or token. Category paths include ignored ones; own, secrets and naming list what Git shares, including a tracked file an ignore rule would hide. What is not listed as shared stays
with the owner. `ns share --set <category|path>=shared|personal`
previews a change; show the owner that preview, including any tracked path it would ignore and that
ignoring it does not withdraw copies already in Git history, and add `--apply` only on their yes.
To take those files out of Git, follow `skills/nightshift/references/setup/out-of-git.md`.
Apply rewrites only Nightshift's own block of `$NS/.gitignore` and keeps every line the owner wrote;
it never stages, untracks, commits, pushes or changes a remote. A public and a private repository
are treated the same. The first `--apply` that newly shares, while signing is off, prints
`offerSigning`. Offer Sign what I do once: a key's secret part stays on this computer, its public
part goes into the project so the team can check a signature. Saying no runs `ns share --offer declined`
and changes nothing else; it is not offered again.

`events` is the event history: each shift's events and log, the actions signed outside a shift (`events/`) and the
list of public keys (`roster/`), so a teammate can check a signature. Where the events of the shifts are shared
already, the next conversation, signature or `ns share` lets the other two in too. A line of the owner's that names
one of them keeps it out. `ns share --set events/=personal` and `--set roster=personal` keep one apart, each with
its preview; with the `/`, `events/` is the folder, not the category. Private keys are never in the records.

## Records that name this computer

What Nightshift writes into a shared record holds no path of the owner's home folder and no real
conversation id: a path in the workspace is written from the workspace root, another in the home
folder from `~`, and a conversation as `ns conversation <label>`. Write your own prose the same way.
While a shift whose records are shared runs, a password, key or token in those records is replaced
with `…` at each ticked item and at its end. Nightshift looks for common passwords and keys and can
miss some, and it can also take out harmless text that looks like one. Checking what goes in before
a push stays the owner's job.

Records from before sharing began still hold them. `ns share` and every `--set` preview list each
one that would be shared, as `names <file>: a path and 2 conversations`. Before anything is shared
for the first time, read that list to the owner and ask which files to clean. Never clean one they
did not name. A shift that is running cleans its own files at its next ticked item and at its end: say
so when one is.

- `ns share --clean <file or folder>...` previews; `--apply`, on their yes, writes those files. It
  takes files that are still personal too.
- The words, times and tokens stay. A cleaned plan counts as edited, so an approval of it shows as
  given to the text before.
- Settings, files with signed lines and a shift's raw data are never written again: keep them
  personal, or change a path in a settings file by hand.
- A copy Git already holds keeps what it says. Tell the owner. To take those files out of Git, follow `skills/nightshift/references/setup/out-of-git.md`.

## Records that seem to hold a password or key

Records from before still hold them. While `takeOutSecrets` is true, `ns share` and every `--set` preview list each shared file
whose text seems to hold a password, key or token, as `secrets <file>: a password on line 3 and a
key on line 5`. The kind and the line are shown, never the value. Nightshift looks for common
passwords and keys and can miss some, and it can also take out harmless text that looks like one.
Checking what goes in before a push stays the owner's job. Before anything is shared for the first
time, read that list to the owner and ask which files to clean. Never clean one they did not name.

- `ns share --clean <file or folder>...` previews; `--apply`, on their yes, writes those files
  without the secrets as well as without what names this computer. It takes files that are still
  personal too.
- Settings, files with signed lines and a shift's raw data are listed and never written again:
  keep them personal, or share them as they are.
- A copy Git already holds keeps what it says. A secret already pushed must be changed: taking it
  out of the file does not take it out of Git's history. To take those files out of Git, follow
  `skills/nightshift/references/setup/out-of-git.md`.

When the owner asks to open a conversation a record names, run `ns conversation <label>` and give
them the command or the link it prints. Only the computer that ran the conversation knows it.

## The repository that holds the records

`ns share` prints it as `repository`. It is `$NS/`'s own when that has a remote, else the one the project is
in, and everything works the same in both: `ns share` and `--apply`, Doctor, naming what a pull changed,
going on with a teammate's shift, and the code each shift's folder ends in. A repository inside `$NS/` with no remote is the owner's private
backup: it is shared with nobody, the project's Git cannot see into it, and `--apply` refuses beside it.

To share records that have a private backup, or to start a repository of their own:

1. Without `$NS/.git`, run `git -C "$NS" init`. When the project is in a repository too, keep a
   `.nightshift/` line in its `.gitignore`.
2. Before the first commit, run `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" scaffold shared`. It keeps a `.gitignore` that is there. A
   backup's leaves out less than a team's does, so for one offer the owner the shipped team file in its place,
   `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/templates/gitignore.txt`, and carry over the lines they wrote.
3. Show what the first push would send. `git -C "$NS" ls-files -ci --exclude-standard` lists the files the
   backup committed that the rules now keep private: with the owner's yes, `git -C "$NS" rm --cached --quiet`
   on each stops tracking it. Earlier commits still hold them, so say that a push of that history shares them
   too, and that a new repository is the way to share none of it.
4. The owner creates the remote and adds it. Before their first push, run `ns share`, read back what it calls
   sensitive, which records name this computer, and which shared files seem to hold a password or key, and
   clean those they say yes to.

Never add the remote and never push yourself, unless the owner orders that exact step.

## The room, and what a pull changes

Each person also has a room outside the repository for what stays theirs: `ns room` names it,
`ns room --init-git` gives it its own local Git history, and `ns room --promote <path>` previews
copying one personal record into the shared tree, with what it links to and anything sensitive,
before `--apply` copies it. When a pull changes shared rules, plans or catalogs, `ns share` lists them,
and the next start names the ones it follows in one line and goes on.

Shared records carry each person's name, so tell the owner which name theirs is: `ns person` prints it,
with Git's while they set none. Record another only when they give one, with `ns person --name "<name>"`,
and `--computer "<name>"` when they work on several computers and want them told apart. Both stay in the
person's own folder and are never shared as a setting.
