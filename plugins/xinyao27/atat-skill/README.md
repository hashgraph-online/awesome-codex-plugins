# AtAt skills

Give Claude Code, Codex, Antigravity, and other Mac agents eyes and hands through [AtAt](https://atatapp.com/): capture a window, area, or scrolling page, read clipboard history and Finder selections, operate native macOS apps safely, share a local Git Memory repo, and film app demos.

This repository packages AtAt's CLI, Memory, and extension-authoring skills as a plugin for Claude Code, Codex, and Antigravity. Requires an Apple silicon Mac running macOS 15 or later with [AtAt](https://atatapp.com/download) installed (free forever for core CLI capture, clipboard, Finder, and app control; 14-day preview of AtAt One). The local ZIP is only an archive and does not imply eligibility for any external directory.

## What agents can do

| Command | Capability | Guide |
| --- | --- | --- |
| `atat capture window / area / scroll` | Grab any Mac window, screen region, or stitched scrolling page as PNG | [Send screenshots to Claude Code on Mac](https://atatapp.com/blog/send-screenshot-to-claude-code-mac) · [Scrolling capture](https://atatapp.com/scrolling-screenshot-mac) |
| `atat context clipboard / favorites / finder` | Read recent clipboard copies, saved Favorites, or selected Finder files | [Mac clipboard history](https://atatapp.com/blog/how-to-see-clipboard-history-mac) |
| `atat app see / do` | Inspect any Mac app (Accessibility tree, menus, Vision OCR) and act with confirmation gates | [Full `atat` CLI docs](https://atatapp.com/cli) |
| `atat memory …` | Share a local Git-backed `MEMORY.md` repo across Claude Code, Codex, and AtAt | [Full `atat` CLI docs](https://atatapp.com/cli) |
| `atat record start / prepare / compose` | Film desktop sessions or scripted window demos with auto-trimmed idle time | [Mac screenshot & capture tools](https://atatapp.com/mac-screenshot-tool) |

## Install

1. Install AtAt on Mac (creates `~/.local/bin/atat` automatically):

```bash
brew install --cask xinyao27/tap/atat
```

2. Add the skills to your agent (lets you choose skills, agents, and scope):

```bash
npx skills add xinyao27/atat-skill
```

Claude Code plugin:

```bash
claude plugin marketplace add xinyao27/atat-skill
claude plugin install atat@atat
```

Codex plugin:

```bash
codex plugin marketplace add xinyao27/atat-skill
codex plugin add atat@atat
```

Antigravity plugin:

```bash
agy plugin install https://github.com/xinyao27/atat-skill
```

Sources: atat and atat-memory are maintained in AtAt; atat-extension is maintained in atat-extensions. Generated with pnpm publish:skill.

## Links

- Website: https://atatapp.com/
- CLI & Agent Skills reference: https://atatapp.com/cli
- Download AtAt for Mac: https://atatapp.com/download
- Guide: [How to paste & send screenshots to Claude Code on Mac](https://atatapp.com/blog/send-screenshot-to-claude-code-mac)
- Guide: [AI autocomplete for Mac (TabTab)](https://atatapp.com/blog/tabtab-ai-autocomplete-mac)
- Machine-readable docs: https://atatapp.com/llms.txt
