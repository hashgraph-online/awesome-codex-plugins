# Item receipt — the shape every item's receipt takes

## When to use

Every item of every shift, unless the item, its profile or its project names another template.

## Sections

- **What was delivered** — the behaviour that changed, in plain sentences.
- **Why** — what the item asked for and the reason behind the approach.
- **Tried and rejected** — what was tried, the measured result, how it was measured, and why it was set
  aside. When nothing was measured, say so.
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

Saving on page close: 4 of 10 writes were lost, counted by closing the tab ten times right after a
change. A closed tab can end before the write does.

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
