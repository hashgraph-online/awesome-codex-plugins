# Tentek Creative

Create cover art, ad variants and consistent icon sets with ChatGPT or Gemini.

[image-ad-variants](skills/image-ad-variants/SKILL.md) · [image-cover](skills/image-cover/SKILL.md) · [image-icon-set](skills/image-icon-set/SKILL.md)

## Install / Установка

Use Node.js 20+ with npm. Choose one client / Выберите один клиент.

**Claude Code**
```sh
claude plugin marketplace add kaicex/tentek-plugins
claude plugin install tentek-creative@tentek
```

**Codex CLI**
```sh
codex plugin marketplace add kaicex/tentek-plugins
codex plugin add tentek-creative@tentek
```

[Install Tentek Image / Установить расширение](https://chromewebstore.google.com/detail/kliiimeefakginenomhjjcplbnamejel?utm_source=github&utm_medium=plugin&utm_campaign=tentek-creative) · [Guide / Инструкция](https://tentek.pro/claude-image) · [Privacy](https://kaicex.notion.site/423387433623815999acef68920b3f90)

The plugin launches `tentek-image@1.3.0` via npx locally. The lockfile records dependencies for review. npx resolves transitive dependencies separately. Avoid duplicate MCP registrations. Keep the browser open and start a fresh agent session. Check `status` before a live task. If disconnected, verify the extension and active browser profile. Some features may require a paid plan.

Only for a requested render. For a prompt or brief, skip installation. Ask the user to sign in to the selected provider (ChatGPT or Gemini) in the same browser profile. Do not start a generation as a connection test.

Для работы с сервисом установите расширение и войдите в нужный аккаунт в том же профиле браузера. Откройте новую сессию и попросите проверить подключение через `status`. Пароли и cookie в чат передавать не нужно.

> Подготовь три промпта для обложки статьи про SEO.

MIT covers only the skill files specified in [LICENSE](LICENSE).
