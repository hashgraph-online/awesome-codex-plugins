# Tentek SEO

Explore Yandex Wordstat keywords, compare regional demand and evaluate niches.

[wordstat-demand](skills/wordstat-demand/SKILL.md) · [wordstat-keywords](skills/wordstat-keywords/SKILL.md) · [wordstat-niches](skills/wordstat-niches/SKILL.md)

## Install / Установка

Use Node.js 20+ with npm. Choose one client / Выберите один клиент.

**Claude Code**
```sh
claude plugin marketplace add kaicex/tentek-plugins
claude plugin install tentek-seo@tentek
```

**Codex CLI**
```sh
codex plugin marketplace add kaicex/tentek-plugins
codex plugin add tentek-seo@tentek
```

[Install Wordstat Bridge / Установить расширение](https://chromewebstore.google.com/detail/deohadmdopjheebclbepkpiboiafjieo?utm_source=github&utm_medium=plugin&utm_campaign=tentek-seo) · [Guide / Инструкция](https://tentek.pro/wordstat) · [Privacy](https://kaicex.notion.site/4233874336238144a8e1e2bd2c396557)

The plugin launches `wordstat-bridge-mcp@1.0.3` via npx locally. The lockfile records dependencies for review. npx resolves transitive dependencies separately. Avoid duplicate MCP registrations. Keep the browser open and start a fresh agent session. Check `wordstat_status` before a live task. If disconnected, verify the extension and active browser profile. Some features may require a paid plan.

Only for live Yandex data. For an uploaded export, work from the file without requiring installation. Ask the user to sign in to [Yandex Wordstat](https://wordstat.yandex.ru/) in the same browser profile.

Для работы с сервисом установите расширение и войдите в нужный аккаунт в том же профиле браузера. Откройте новую сессию и попросите проверить подключение через `wordstat_status`. Пароли и cookie в чат передавать не нужно.

> Сгруппируй запросы по ремонту квартир в Казани по намерению пользователя.

MIT covers only the skill files specified in [LICENSE](LICENSE).
