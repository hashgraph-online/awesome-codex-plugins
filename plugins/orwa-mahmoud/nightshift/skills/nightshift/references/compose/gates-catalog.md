# Gates Catalog

How Setup proposes quality gates from a project's stack, and how Quality surveys existing debt
with the same stacks. **Detection only ever proposes — the user decides**:
accept, edit (any shell command is a valid gate), or decline (no gates is a first-class answer;
the shift runs without automated checks). Explicit user config always beats detection.

List the stacks with `ns catalog-index --catalog gates` and read only the ones whose Detect
matches. The index prints them in match order: `Match: stack` (the default), then `Match: plugin`
(only when no stack matched), then `Match: fallback` (last). An owner's stack of the same key
replaces the shipped one, and the index names the source that won and the sources it replaced.

The catalog is a tree and a key is a path: `languages/php` is a stack, and `languages/php/laravel`
is a narrower one under it. Walk it from the top. When a stack's Detect matches, read the stacks
under it and take the deepest one that matches too: a Laravel project takes `php/laravel`, and
takes `php` when no Laravel stack matches or exists.
`ns catalog-index --catalog gates --resolve php/laravel` prints the key and file in force for a
stack you name, falling back to the nearest stack above it. A key may be written by its last
segments when only one stack ends with them.

Two tiers, cheapest first:

- **item gate** — runs ONCE per item, right before its commit or artifact receipt; must be green to tick. Fast.
- **site inspection** — the heavier batch at an interval (every N items or every H hours); coverage,
  dead-code, Sonar.

## Site-inspection interval

Chosen at setup — every **N items** or every **H hours** (default: hourly). The inspection includes:

- **coverage as a tripwire, never a target** — no padding tests to move a number; an exclusion needs
  a written reason;
- **dead-code sweeps** (per the stack that matched);
- **Sonar-ready** (below).

## Sonar-ready

If `sonar-project.properties` exists AND a local or community SonarQube answers on its configured
host, run the batch scan at each site inspection and fix to **zero new issues** before resuming
items. Sonar is too slow to be an item gate — it is an inspection, never per-item (the proven
hourly-batch pattern). Coverage there is a tripwire (a gate on new code), never padded.

## Notes

- Zero-config holds: nothing detected → nothing proposed, and declining the proposal lands in the
  same place. Gates are opt-in, never a requirement.
- Quality runs the item-gate commands from the detected stack in report-only mode to survey existing debt,
  then proposes punch-list items the owner may accept, edit, or decline.
- The gates live in `gates.md`, beside the list's `contract.md`, and stay owner-editable between and during shifts;
  hooks and the skill re-read it, so an edit takes effect from the next item. Only the agent is
  barred from editing it.

## Adding a stack

A stack is markdown, not code. One new file, and the index lists it. Do not add a stack whose
commands this shift cannot run.

```text
skills/nightshift/references/compose/gates/<key>.md
```

Copy `skills/nightshift/references/templates/gates-stack.md`. The key is the file's path below the
folder: <name>.md at any depth, or a folder `<name>/` holding general.md with its narrower
stacks beside it. A folder's `README.md` names its group. The H1 is
`# <Stack> — <the signal that detects it>`. The body is Detect, Item gate, Site inspection, and
Notes, in that order. Detect carries one `Match:` line: `stack`, `plugin`, or `fallback`. An optional
Example after Notes shows what a passing item gate prints; the app shows it as the entry's picture.

An owner adds a stack without a pull request: in the user folder for every project
(`$XDG_CONFIG_HOME/nightshift/catalogs/gates` on POSIX, `%APPDATA%\nightshift\catalogs\gates` on Windows),
in this project's `.nightshift/catalogs/gates/` for this one only, or in a folder of entries:
`ns catalog add-folder` names one for every project, `catalogs.gates.paths` one for this project. A new one
starts as a copy of the template in force (`ns catalog-index --catalog gates --template`) named `<key>.md`.
`ns catalog template` or `catalogs.gates.template` names the owner's own template, and
`ns catalog-index --catalog gates --check-draft FILE` checks what Nightshift reads from a draft.
[Owner knobs](https://github.com/orwa-mahmoud/nightshift/blob/main/docs/knobs.md#catalogs) lists the precedence.
Every catalog works the same way: [Add to a catalog](https://github.com/orwa-mahmoud/nightshift/blob/main/docs/add-to-a-catalog.md).
