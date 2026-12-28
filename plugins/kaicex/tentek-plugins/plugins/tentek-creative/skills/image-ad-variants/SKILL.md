---
name: image-ad-variants
description: "AI advertising creative variants. Prepare a controlled A/B comparison of two ad visuals and flag unintended differences. Рекламные креативы."
---

# AI advertising creative variants · Рекламные креативы

Use the user’s language. For prompt-only requests return the prompt without running tools. For requested artwork use Tentek Image MCP generate_image if available, respecting the chosen provider and quantity. If unavailable, return the ready prompt and identify the missing connection. Send only authorized reference_images. Ask explicitly for an image in the prompt. Inspect the returned preview before claiming visual quality, report actual paths and any unchecked requirements. If a call times out, check for existing output before retrying. Do not silently switch accounts, purchase features or publish files.

Define a control with subject, framing, copy zone and lighting. Write a second brief changing just the requested variable. For requested renders use the approved base as a reference or continue its chat, asking to preserve all other details. Keep real logos, prices and approved copy as layout layers unless requested in the image. Compare previews for unintended changes. Mark mismatched pairs unsuitable for isolating the variable. Deliver A/B paths and the intended comparison, without predicting a winner.

## Connect Tentek Image · Подключение

Only for a requested render. For a prompt or brief, skip installation. Ask the user to sign in to the selected provider (ChatGPT or Gemini) in the same browser profile. Do not start a generation as a connection test.

If the connection is missing, show only the missing steps in the user's language. For an existing connection, check `status` on the Tentek Image server first. Skip setup when it is ready.

1. [Install Tentek Image from Chrome Web Store](https://chromewebstore.google.com/detail/kliiimeefakginenomhjjcplbnamejel?utm_source=agent_skills&utm_medium=setup&utm_campaign=image-ad-variants) · [Setup guide / Инструкция](https://tentek.pro/claude-image?utm_source=agent_skills&utm_medium=setup&utm_campaign=image-ad-variants)
2. The Tentek plugin includes the MCP server configuration. If it is already installed, enable it instead of registering a second server. For a standalone skill without MCP, offer the matching terminal command (Node.js 20+ and npm required).
   - Claude Code — `claude mcp add --scope user tentek-image -- npx -y tentek-image@1.3.0`
   - Codex CLI — `codex mcp add tentek-image -- npx -y tentek-image@1.3.0`
3. Let the user install and sign in themselves. After reconnecting or opening a new session, verify `status` and resume the original request. If the operation may already have run, check its result before retrying.

## Пример запроса

> Подготовь два варианта баннера для цветочного магазина. Поменяй только фон.

> Create two flower shop banners. Change only the background and report any other differences.
