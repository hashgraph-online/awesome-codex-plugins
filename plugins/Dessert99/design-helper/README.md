# design-helper

Design needs human review. This Claude Code and Codex skill builds alternative designs as HTML screens that look like your product and shows them side by side. In a project, it links the project's design system and styles (Tailwind, CSS variables, tokens) without touching the project's code.

To improve an existing order list, ask to make delivery status easier to find. The skill recreates the current list and the alternatives with your project's styles, and every alternative uses the same fixed dummy data. The alternatives live in a sheet folder under `~/.design-helper/sheets/`; nothing is written to your repository.

Ask for a neighborhood festival schedule where events overlap across venues, with no project at all. Each alternative still becomes an HTML screen, and where a difference only shows through interaction, clicks and state changes work. Cases that everyday data hides, such as long event titles or overlapping programs, are shown under the same conditions in every alternative.

The comparison sheet opens as a local page that shows the screens side by side, with what changed, where each design helps, its tradeoffs and a recommendation. Closing the server keeps the sheet folder, so a follow-up request adds to the same sheet. Ask to delete a sheet and it is removed at once; sheets nobody opened for seven days are cleaned up the next time a sheet server starts.

Unless you ask for references, the skill uses only your design system. Share a link or screenshot and point out what you like, or ask it to find references: it proposes screens from real, live services first and builds the parts you choose on top of your design system. Applying a chosen design to product code requires a separate request.

## Install

In a Claude Code session, run:

```text
/plugin marketplace add Dessert99/design-helper
/plugin install design-helper@design-helper
```

For Codex, run in a terminal:

```sh
codex plugin marketplace add Dessert99/design-helper
codex plugin add design-helper@design-helper
```

To install from this checkout, substitute its absolute path for the repository name in the marketplace command. Start a new session after installation.

This revision consolidates the previous seven skills into `design-helper`. Ask for direction, UX, branding or motion alternatives through the same skill. The former `design-sync` command and automatic project decision records have been retired.

[한국어](README.ko.md) · [Skill instructions](skills/design-helper/SKILL.md) · [MIT license](LICENSE)
