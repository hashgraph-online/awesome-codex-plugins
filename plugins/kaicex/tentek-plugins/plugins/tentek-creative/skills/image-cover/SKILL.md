---
name: image-cover
description: "Editorial cover images. Compose a hero image with room for a headline and check mobile cropping. Обложка статьи."
---

# Editorial cover images · Обложка статьи

Use the user’s language. For prompt-only requests return the prompt without running tools. For requested artwork use Tentek Image MCP generate_image if available, respecting the chosen provider and quantity. If unavailable, return the ready prompt and identify the missing connection. Send only authorized reference_images. Ask explicitly for an image in the prompt. Inspect the returned preview before claiming visual quality, report actual paths and any unchecked requirements. If a call times out, check for existing output before retrying. Do not silently switch accounts, purchase features or publish files.

Extract one visual claim and choose a recognizable subject. Specify placement, aspect ratio, focal point and a quiet area for typography. Keep exact headlines out of the generated pixels unless requested. Inspect the narrowest intended crop. For a requested revision reuse the returned chat link via chat, preserve composition and change the named detail. Distinguish requested ratio from measured dimensions.

## Connect Tentek Image · Подключение

Only for a requested render. For a prompt or brief, skip installation. Ask the user to sign in to the selected provider (ChatGPT or Gemini) in the same browser profile. Do not start a generation as a connection test.

If the connection is missing, show only the missing steps in the user's language. For an existing connection, check `status` on the Tentek Image server first. Skip setup when it is ready.

1. [Install Tentek Image from Chrome Web Store](https://chromewebstore.google.com/detail/kliiimeefakginenomhjjcplbnamejel?utm_source=agent_skills&utm_medium=setup&utm_campaign=image-cover) · [Setup guide / Инструкция](https://tentek.pro/claude-image?utm_source=agent_skills&utm_medium=setup&utm_campaign=image-cover)
2. The Tentek plugin includes the MCP server configuration. If it is already installed, enable it instead of registering a second server. For a standalone skill without MCP, offer the matching terminal command (Node.js 20+ and npm required).
   - Claude Code — `claude mcp add --scope user tentek-image -- npx -y tentek-image@1.3.0`
   - Codex CLI — `codex mcp add tentek-image -- npx -y tentek-image@1.3.0`
3. Let the user install and sign in themselves. After reconnecting or opening a new session, verify `status` and resume the original request. If the operation may already have run, check its result before retrying.

## Пример запроса

> Нарисуй обложку статьи о спросе на цветы. Букет справа, слева место под заголовок.

> Create a wide cover with tulips on the right and a quiet dark area for the headline.
