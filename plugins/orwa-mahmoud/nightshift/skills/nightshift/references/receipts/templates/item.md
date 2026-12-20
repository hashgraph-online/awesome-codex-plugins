# Item receipt — the shape every item's receipt takes

## When to use

The receipt each punch-list item leaves at `$NS/receipts/<NN>-<slug>-<id>.md`, written as the item
goes. Point `receipts.templatePath` at a copy of this entry, or at any other entry of this catalog,
to change the shape every receipt takes.

## Sections

- **What was delivered** — the behaviour that changed, in plain sentences.
- **Why** — what the item asked for and the reason behind the approach.
- **Tried and rejected** — what was tried, and why it was set aside.
- **Verification** — what ran and what it showed.
- **Not verified** — what no check covered, said plainly.
- **Check it yourself** — how the owner sees the change with their own eyes.
- **Outputs** — the commits, files or artifacts the item produced.
- **Parked decisions and snags** — what waits on the owner, and what was found along the way.

## Example

### What was delivered

The settings page saves the theme on change; reopening the page shows the theme last chosen.

### Why

The item asked for the choice to survive a reload. It was kept in memory only.

### Tried and rejected

Saving on page close: a closed tab loses the write.

### Verification

`npm test settings` — 14 passed, including the new reload test. Checked in the browser: dark, reload,
still dark.

### Not verified

The Windows build; no Windows machine was available.

### Check it yourself

Open Settings, pick Dark, reload the page.

### Outputs

Commit `a1b2c3d` — `fix: keep the chosen theme across reloads`.

### Parked decisions and snags

None.
