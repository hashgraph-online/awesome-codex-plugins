# Sharing records through Git, by category or path

Changing what a site shares, the personal room, and changes that come in with a pull.

To share more or less, use `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" share`, the same operation the
app's Sharing section and the CLI use. `ns share` shows each category (plans, decisions, receipts,
evidence, events, catalogs, rules) and each path with its actual files, what Git tracks, ignores or
does not know, links in shared records others cannot follow, and secrets, keys, raw sessions,
runtime state or databases that would be shared. `ns share --set <category|path>=shared|personal`
previews a change; show the owner that preview, including any tracked path it would ignore and that
ignoring it does not withdraw copies already in Git history, and add `--apply` only on their yes.
Apply rewrites only Nightshift's own block of `$NS/.gitignore` and keeps every line the owner wrote;
it never stages, untracks, commits, pushes or changes a remote. A public and a private repository
are treated the same.

Each person also has a room outside the repository for what stays theirs: `ns room` names it,
`ns room --init-git` gives it its own local Git history, and `ns room --promote <path>` previews
copying one personal record into the shared tree, with what it links to and anything sensitive,
before `--apply` copies it. When a pull changes shared rules, plans or catalogs, they stay data
until the owner accepts them with `ns share --accept`.
