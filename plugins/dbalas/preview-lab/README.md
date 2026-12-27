# brief-it

<sub>Part of [skills](../../README.md).</sub>

Turns what your agent just built into the note you'd send a teammate, as one short page: where to open it, two to four real screenshots, what changed, status. Styled with the project's own colours, font and logo. No marketing copy, no feature tour.

In Claude it becomes an artifact (private until you share it); anywhere else, one self-contained HTML file that opens offline.

## Use

```
/brief-it
/brief-it the audit screen, for the founders
```

It reads the session and git, finds the project's design tokens, captures screenshots with your installed Chrome, Edge or Chromium (or takes yours), writes the note, checks it at desktop and phone width, and delivers it.

A note holds at most 4 ways in, 4 screenshots, 6 changes and 4 status items, in about 150 words. Real personal data in screenshots is replaced, cropped or flagged before publishing.

## Install

| Agent | Command |
|---|---|
| Claude Code | `/plugin marketplace add dbalas/skills`, then `/plugin install brief-it@skills` |
| Codex | `codex plugin marketplace add dbalas/skills`, then `codex plugin add brief-it@skills` |
| Gemini CLI | `gemini extensions install https://github.com/dbalas/skills` (installs every skill of the repo) |
| Other agents | `npx skills add dbalas/skills --skill brief-it` |

**Requirements:** Node 18+ (22+ for cropped and interactive screenshots), and Chrome, Edge or Chromium for screenshots.

## Scripts

`skills/brief-it/scripts/brief-it.mjs`, zero dependencies; the agent runs them.

| Command | What it does |
|---|---|
| `capture <jobs.json>` | Screenshots: viewport, full page, element (`selector`), region (`clip`), after clicks or hovers. `.jpg` files come out as JPEG. |
| `build <note.json> [out.html]` | One HTML file with images and fonts inlined; prints the word count and warnings. Default output `~/.brief-it/<slug>.html`. |

The note format and writing rules are in [SKILL.md](skills/brief-it/SKILL.md).

## Develop

```bash
npm test
```
