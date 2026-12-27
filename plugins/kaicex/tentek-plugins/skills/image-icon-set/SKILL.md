---
name: image-icon-set
description: "AI icon sets for Figma and the web. Design consistent interface icons on one sheet and check individual PNG exports. Набор иконок."
---

# AI icon sets for Figma and the web · Набор иконок

Use the user’s language. For prompt-only requests return the prompt without running tools. For requested artwork use Tentek Image MCP generate_image if available, respecting the chosen provider and quantity. If unavailable, return the ready prompt and identify the missing connection. Send only authorized reference_images. Ask explicitly for an image in the prompt. Inspect the returned preview before claiming visual quality, report actual paths and any unchecked requirements. If a call times out, check for existing output before retrying. Do not silently switch accounts, purchase features or publish files.

List one distinct silhouette per action. Specify a grid, equal optical scale, shared palette, light direction and stroke, wide white gutters and no labels or touching shadows. For 2–12 individual PNGs use split=N and transparent=true on a white sheet when Pro processing is available. If unavailable, offer a sheet and explain manual separation. Avoid white foreground details that disappear during background removal.
Compare the number of files with the requested count. Check cropped edges and readability at target size. Map filenames to subjects only after inspection. Do not describe a PNG as an editable vector.

## Connect Tentek Image · Подключение

Only for a requested render. For a prompt or brief, skip installation. Ask the user to sign in to the selected provider (ChatGPT or Gemini) in the same browser profile. Do not start a generation as a connection test.

If the connection is missing, show only the missing steps in the user's language. For an existing connection, check `status` on the Tentek Image server first. Skip setup when it is ready.

1. [Install Tentek Image from Chrome Web Store](https://chromewebstore.google.com/detail/kliiimeefakginenomhjjcplbnamejel?utm_source=agent_skills&utm_medium=setup&utm_campaign=image-icon-set) · [Setup guide / Инструкция](https://tentek.pro/claude-image?utm_source=agent_skills&utm_medium=setup&utm_campaign=image-icon-set)
2. The Tentek plugin includes the MCP server configuration. If it is already installed, enable it instead of registering a second server. For a standalone skill without MCP, offer the matching terminal command (Node.js 20+ and npm required).
   - Claude Code — `claude mcp add --scope user tentek-image -- npx -y tentek-image@1.3.0`
   - Codex CLI — `codex mcp add tentek-image -- npx -y tentek-image@1.3.0`
3. Let the user install and sign in themselves. After reconnecting or opening a new session, verify `status` and resume the original request. If the operation may already have run, check its result before retrying.

## Пример запроса

> Нарисуй четыре иконки для доставки цветов — букет, курьер, календарь и подарок.

> Create four matching icons for a bouquet, courier, calendar and gift. Leave space between objects.
