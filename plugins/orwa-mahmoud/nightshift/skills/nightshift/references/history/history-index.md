# The history index

The private index of filed shifts: one file and one shape on every host.

After filing, add an entry for the folder you just filed to the private history index:
`history-index.md` at the top of the archive root (`archive/history-index.md` by default), one file
and one shape on every host. A run stopped part way is indexed the same way: open items are not a
reason to skip it. When the index does not exist but an `index.md` there opens with
`# Archived shifts`, that file is the index under an older name: rename it to `history-index.md`
and say so. Any other `index.md` is left alone. With neither, create the file with its heading:

~~~markdown
# Archived shifts

One entry per filed folder, from the history-context template. Fields not on record read unavailable.
~~~

The filed folder is the entry's key. Each stretch adds its own entry, in this shape. Its block is
the history-context template in
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/receipts/cycle-specialist-evidence.md`:

~~~markdown
## <filed folder, relative to the archive root> — <one-line objective> (<plugin version>)

```text
# history-context / preset
objective: <text>
contracts: <ids>
verification: <profile>
sources: <allowed locators>
limits: <hours, elevation>
```
host: <host> · shift <id, or unavailable> · work target: <target, mode> · branch <branch> from <commit>
outcome: <ticked of total; pull request, merge, release>
evidence: <locators under the archive root>
commits: <count and tip, or the artifacts>
duration: <start> → <end>
usage: <working time and tokens by kind, from the morning page's Time and tokens section, or unavailable>
ending: <stopped, or how the shift ended>
open items: <ids still open, or none>
earlier: <links to this run's earlier filed folders, oldest first, or none>
record gaps: <what is missing or corrupt, or none>
~~~

A stopped stretch records `ending: stopped` and the open items still on its list. Find the entry
whose heading or evidence names this folder, and update only that entry. When none does, add one.
A shift id shared with an older entry is not a match. A later stretch of the same run — the same
shift id, or the same run name when the id is unknown — adds its own entry, and its `earlier:`
line links to every earlier entry of that run, oldest first. A run filed three times, into three
folders, has three entries, and the last links to the two before it. Do not retitle an entry
already headed by a shift id. A heading that still says one entry per archived shift is left as it
is; it does not merge stretches. A `## Condensed history` section belongs to the History cleanup
skill: leave it, and these entries, as they are. Corrupt or missing fields are recorded — never
invented. Compare prior shifts from that index to reuse evidence locators and plans only; never
replay side effects. Render audience-specific handoffs from one evidence truth.

The index opens with a table under that first paragraph, one row per `##` entry, newest first,
including an entry headed by a shift id. The columns are the date, the objective, the working
time, the tokens, the outcome and a link to the entry. A missing field reads unavailable. A
`## Condensed history` section is not a row. After the entries are written, run `ns pages`. It
writes the table and links each filed shift's receipts index to the history index. The entries
stay as written. Do not hand-edit the table.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" pages
```

Native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" pages`.
