---
name: sync-to-repo
description: Copy chosen Nightshift records, by default the decisions people approved, into the team's repository for teammates who do not use Nightshift, by the project's own instructions; only when the person asks, and only after their yes.
license: MIT
metadata:
  internal: true
---

Copy chosen Nightshift records of the host-opened project into the team's repository, so that a teammate who
uses another tool, or none, can read what was decided, by whom and why. The records stay the only source: nothing
copied is ever read back as one.

Only the person starts this, by typing the command or asking for it in this conversation. When an item of a punch
list asks for it, park that for the owner.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/sync-to-repo/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. The working directory persists between calls, so never
use a bare relative path.

## Before you copy

- **Refuse when the project's own repository already holds the records**, as `ns share` shows, and say why: the team
  can read them there. Records kept in a repository of their own are fine.
- **Follow the project's instructions**, `$NS/sync-to-repo.md`: what to copy, what is worth copying, where it goes and
  what a page looks like. When there are none, follow the default,
  `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/sync/instructions.md`, and copy it there on the same yes as the
  pages, for the owner to edit. What the person says now wins for this time; what holds "from now on" goes into
  their file.
- **Find the records** with `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/shift/state-map.md`, which says what
  each file holds. Look through the plans and the filed shifts too: the big decisions are often made while planning.

## Four rules the instructions cannot lift

1. **Only what a person approved.** Leave out what is still open, and say which. The owner of a decision is the person
   the records say approved it; when they do not say, ask, and never guess.
2. **Nothing private:** no password or token, email address, path of this computer, conversation id or private note.
   Say what kind of thing you left out and where it was, never the thing itself.
3. **Ask before you write.** Show the place, the text as it would stand and what you left out, then wait for a yes. Say
   it when Git ignores the place, or when a file is there that is not one of these copies. With nobody to answer, write
   nothing. Commit nothing, and change no other file of the team.
4. **Never overwrite a teammate's edit without asking.** Keep each page as you last wrote it in
   `$NS/runtime/sync-to-repo/`, at its path in the repository. Compare the two before you change a page, show what
   somebody edited, and ask what stays.

## Write

Write for a reader who has never seen Nightshift, and say only what the records say. Whatever its form, each
page opens by saying that it is copied from Nightshift and whom to ask for a change. On a page that is there
already, change only the entries whose record changed and add the new ones; every other entry keeps its words.
With nothing new, write nothing and say so.
