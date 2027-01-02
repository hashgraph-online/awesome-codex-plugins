# Tentek Publisher

Adapt an article for several platforms and prepare drafts with Tentek Poster.

[poster-article](skills/poster-article/SKILL.md) · [poster-crosspost](skills/poster-crosspost/SKILL.md) · [poster-repurpose](skills/poster-repurpose/SKILL.md)

## Install / Установка

Use Node.js 20+ with npm. Choose one client / Выберите один клиент.

**Claude Code**
```sh
claude plugin marketplace add kaicex/tentek-plugins
claude plugin install tentek-publisher@tentek
```

**Codex CLI**
```sh
codex plugin marketplace add kaicex/tentek-plugins
codex plugin add tentek-publisher@tentek
```

[Install Tentek Poster / Установить расширение](https://chromewebstore.google.com/detail/ligofcljddclhdbjjnifknimjlmihhhm?utm_source=github&utm_medium=plugin&utm_campaign=tentek-publisher) · [Guide / Инструкция](https://tentekposter.ru) · [Privacy](https://tentekposter.ru/privacy)

The plugin launches `tentek-poster@1.0.1` via npx locally. The lockfile records dependencies for review. npx resolves transitive dependencies separately. Avoid duplicate MCP registrations. Keep the browser open and start a fresh agent session. Check `status` before a live task. If disconnected, verify the extension and active browser profile. Some features may require a paid plan.

Only for a requested platform action. For text in chat, skip installation. Ask the user to sign in on the selected platform in the same browser profile. Check the target account before saving. Never publish as a connection test.

Для работы с сервисом установите расширение и войдите в нужный аккаунт в том же профиле браузера. Откройте новую сессию и попросите проверить подключение через `status`. Пароли и cookie в чат передавать не нужно.

> Сделай из статьи два черновика для Дзена и vc.ru без публикации.

MIT covers only the skill files specified in [LICENSE](LICENSE).
