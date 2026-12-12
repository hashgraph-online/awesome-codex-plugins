# Slatebox plugin

Slatebox is a free, open-source team canvas for people and agents.

This plugin gives Claude and Codex seven skills (and Claude three commands) for drawing and reading slates with the hosted Slatebox directory server at `https://app.slatebox.com/mcp/apps`:

- Skills: make a mind map, make a flowchart (from steps or Mermaid), plan a project as a smart plan board (or a Gantt chart), add a smart board, read and summarize a slate, present a slate, ask the Slatebox agent (with an `@Slatebox` comment).
- Commands: `/slatebox:mindmap`, `/slatebox:flowchart`, `/slatebox:plan`.

Install it in Claude Code:

```text
/plugin install slatebox --marketplace Slatebox/slatebox-plugin
```

Install it in Codex:

```bash
codex plugin marketplace add Slatebox/slatebox-plugin
codex plugin add slatebox@slatebox
codex mcp login slatebox
```

Sign in to Slatebox when asked; every call acts as you and reaches only the slates you can open. Anything that deletes, changes other people's notes or widens sharing waits for your confirmation.

- Docs: https://docs.slatebox.com/developers/slateboxapi/mcp/
- Support: https://slatebox.com/support/
- Privacy: https://slatebox.com/privacy/
- Security: report problems privately at https://github.com/Slatebox/slatebox-plugin/security/advisories/new
