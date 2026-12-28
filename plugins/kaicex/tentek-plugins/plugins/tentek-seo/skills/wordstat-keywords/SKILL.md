---
name: wordstat-keywords
description: "SEO keyword research and clustering. Group Yandex Wordstat keywords by search intent and map them to landing pages. Семантическое ядро."
---

# SEO keyword research and clustering · Семантическое ядро

Используй Wordstat Bridge MCP. Если инструменты недоступны, предложи подключить сервер и расширение, войти в Яндекс самостоятельно или прислать выгрузку. При ошибке проверь wordstat_status. Повтори только пропущенные фразы один раз после восстановления связи. Сохрани частичные результаты, обозначь пропуски как «нет данных».

Зафиксируй регион (Россия 225, Москва 213, Казань 43) и устройства. Если география меняет решение и её нет в контексте, уточни. Указывай фактический period ответа. Базовые частоты пересекаются, не суммируй их. Поисковые запросы не равны числу клиентов. Отвечай на языке пользователя.

1. Определи ассортимент и ограничения. Отправь в wordstat_semantic_core от 1 до 5 разных seeds, region и только очевидные minus_words. Начни с expand=1 и exact_top=3 для быстрой проверки.
2. Разбери clusters по задаче человека. Объедини варианты одной услуги. Раздели справку, покупку и разные товары. Пометь неподдерживаемые условия отдельно. Проверь suspicious вручную до исключения.
3. Если exact отсутствует у важных фраз, запроси wordstat_frequencies с mode=both. top_count показывает лидера группы. При обрезанном ответе укажи, сколько групп показано из clusters_found.
4. Выведи «страница / главный запрос / варианты / частота лидера / что ответить». Сопоставь с существующими URL, если даны. Новые адреса пометь как предложения. Отдельно перечисли исключения с причинами.

## Connect Wordstat Bridge · Подключение

Only for live Yandex data. For an uploaded export, work from the file without requiring installation. Ask the user to sign in to [Yandex Wordstat](https://wordstat.yandex.ru/) in the same browser profile.

If the connection is missing, show only the missing steps in the user's language. For an existing connection, check `wordstat_status` on the Wordstat Bridge server first. Skip setup when it is ready.

1. [Install Wordstat Bridge from Chrome Web Store](https://chromewebstore.google.com/detail/deohadmdopjheebclbepkpiboiafjieo?utm_source=agent_skills&utm_medium=setup&utm_campaign=wordstat-keywords) · [Setup guide / Инструкция](https://tentek.pro/wordstat?utm_source=agent_skills&utm_medium=setup&utm_campaign=wordstat-keywords)
2. The Tentek plugin includes the MCP server configuration. If it is already installed, enable it instead of registering a second server. For a standalone skill without MCP, offer the matching terminal command (Node.js 20+ and npm required).
   - Claude Code — `claude mcp add --scope user wordstat -- npx -y wordstat-bridge-mcp@1.0.3`
   - Codex CLI — `codex mcp add wordstat -- npx -y wordstat-bridge-mcp@1.0.3`
3. Let the user install and sign in themselves. After reconnecting or opening a new session, verify `wordstat_status` and resume the original request. If the operation may already have run, check its result before retrying.

## Пример запроса

> Собери ядро для доставки цветов в Казани. Магазин работает до 20 часов.

> Group queries for a florist in Kazan that closes at 8 pm. Separate unsupported delivery hours.
