---
name: openingsfirst-market-check
description: "Use when the user asks about this part of their job search: what a role pays or needs, who hires for it, adjacent titles, or keyword gaps. Uses the OpeningsFirst connector."
---

# market_check: what the market wants for a role

1. Call the OpeningsFirst tool `get_resource` with `name: "skills/market_check"` and follow that playbook: it is the full,
   current version. Guides and templates it mentions are `get_resource` names too.
2. Start from `agenda` if the user hasn't said what they want.
3. Remember what you learn (`update_profile`, `save_answer`) so the user is never asked twice; let the user direct
   everything, ask few questions, confirm only what matters.

Your own tools come first for everything outside OpeningsFirst's data: web search, a browser (Claude in Chrome, Playwright MCP, Computer Use, ChatGPT agent), files (pdftotext, PDF rendering, JSON Resume themes), and mail/calendar connectors (Gmail, Outlook, Google Calendar). If a step isn't covered here, do it yourself.

If the OpeningsFirst connector isn't connected, tell the user how: {"url": "https://openingsfirst.com/mcp"} as a remote
MCP server (OAuth sign-in), or see https://openingsfirst.com/connect . Then carry on with your own tools.
