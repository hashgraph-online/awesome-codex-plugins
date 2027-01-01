# References

One file answers one question for one moment. A skill points at a file at the step that needs it,
with the condition that makes it needed in the same sentence — never in a list of things to read
first. Nothing here is loaded because it might come up.

- `compose/` — read while composing a shift or its contract: Hunt, Quality, and Setup proposing
  gates. A shift already running one has no reason to open any of it. `compose/shifts/` holds the
  catalog entries; `ns catalog-index` lists them without reading them.
- `shift/` — read by the shift that is working: other agents, parking and drafting, direct-mode decisions,
  the cited-research contract, the state map, item budgets, the owner's questions and changes while it is
  armed, and filing as it ends.
- `setup/` — read by Setup: where the records are kept, sharing by category or path, and a site that
  already exists. Customize opens the first of these when the owner changes the storage location.
- `history/` — read by Archive and History cleanup: the history index, records that moved, a
  filing that stopped part way, and what to keep or drop.
- `sync/` — read by Sync to repo in a project without instructions of its own: what is copied to the team's
  repository, what is worth it, where and in what form.
- `plan/` — read by Plan and Hunt only after the owner picks a planning option: each option's
  method, and the edge-case catalog.
- `evidence/` — the evidence catalog. `evidence/catalog.md` is the entry page Plan and Hunt read
  after the owner says yes to evidence lines; `ns catalog-index --catalog evidence` lists the
  entries, including entries the owner added, and only the entries that fit the drafted items are read
  in full. The baseline and checkpoint ledger records live here too, and the working shift writes
  those.
- `receipts/` — `writing.md` says what an item's receipt owes; every other file is one receipt kind.
  The file names are the index; open the one you are writing.
- `hosts/` — read only when a Start verdict names that host. Every verdict-tied paragraph already
  travels on the preflight's own `explain` and `repair` lines, so what is left here is genuinely
  per-host.
- `templates/` — copied into `$NS/` by `ns scaffold`, never read into context. Copying a file does
  not require its text.
- The rules template, its schema and the other schemas are in the plugin's `config/` folder. An owner's
  `rules.json` carries a `$schema` pointer to them, so they stay where they are.
