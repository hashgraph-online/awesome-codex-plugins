# Attachment Memory

**Your AI coding assistant forgets what you paste. This fixes that.**

Attachment Memory keeps a short written note for every screenshot, file and
link you share: what it showed, the exact details in it, why you shared it and
what was decided. New sessions, and the same session after it is shortened,
get those notes back automatically.

- **Private.** Everything stays in one file on your computer. No account, no
  cloud, no usage tracking.
- **Small.** It keeps notes, never your original files.
- **Automatic.** You paste as usual. It only notes what you share.
- **Free and open source** under the Apache 2.0 licence.

## Example

You paste a screenshot of a failed upload and decide to raise the quota. A
week later, in a brand-new session:

> **You:** What was that storage error last week, and what did we decide?
>
> **Claude:** ERROR 4471 on vol-7, a disk quota problem: 62 GB requested
> against a 40 GB limit. You decided to raise vol-7's quota to 80 GB.

## Install

In Claude Code on macOS or Linux:

```
/plugin marketplace add hulagerushikesh/attachment-memory
/plugin install attachment-memory@attachment-memory
```

Then start a new session. The first time it runs, the plugin downloads one
small program file for your computer from this project's GitHub releases and
checks it against a checksum written into the plugin itself. After that it
never uses the network.

On Windows, use the installer described in the
[full README](https://github.com/hulagerushikesh/attachment-memory#readme).
The same page covers Codex.

## Your notes

Ask the assistant to "list my attachment notes", or to search, pin or delete
one. Export and the other commands are in the
[full README](https://github.com/hulagerushikesh/attachment-memory#using-your-notes).

The assistant is told never to copy passwords, keys or tokens into a note, and
every note is checked for secret-looking text before it is saved. That check
cannot recognise every password, so treat it as a safety net. See
[PRIVACY.md](https://github.com/hulagerushikesh/attachment-memory/blob/main/PRIVACY.md).

## Decisions

The assistant also keeps the decisions you agree about a project (a choice,
something ruled out, a plan, a question parked on purpose), without asking
you. A new session, in Claude Code or Codex, starts with them. Ask it to
"list our decisions", or see the
[full README](https://github.com/hulagerushikesh/attachment-memory#decisions).

## Remove

```
/plugin uninstall attachment-memory@attachment-memory
```

Your notes are kept. The full README explains how to delete them too.
