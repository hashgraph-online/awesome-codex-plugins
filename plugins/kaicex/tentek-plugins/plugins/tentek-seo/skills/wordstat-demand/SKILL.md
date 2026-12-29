---
name: wordstat-demand
description: "Yandex Wordstat demand analysis. Compare broad and exact search volumes, check seasonal peaks and choose a demand test. Оценка спроса в Яндексе."
---

# Yandex Wordstat demand analysis · Оценка спроса в Яндексе

Используй Wordstat Bridge MCP. Если инструменты недоступны, предложи подключить сервер и расширение, войти в Яндекс самостоятельно или прислать выгрузку. При ошибке проверь wordstat_status. Повтори только пропущенные фразы один раз после восстановления связи. Сохрани частичные результаты, обозначь пропуски как «нет данных».

Зафиксируй регион (Россия 225, Москва 213, Казань 43) и устройства. Если география меняет решение и её нет в контексте, уточни. Указывай фактический period ответа. Базовые частоты пересекаются, не суммируй их. Поисковые запросы не равны числу клиентов. Отвечай на языке пользователя.

1. Отдели название категории от намерения заказать. Для локального сервиса включи варианты с названием города и без него при том же региональном фильтре. Проверь формулировки через wordstat_top.
2. Передай в wordstat_frequencies список phrases (до 50), region и mode=both. Сопоставь base и exact по каждой фразе. При большой разнице посмотри уточнения в выдаче top.
3. Для сезонности вызови wordstat_dynamics по главной фразе. Сравни полные месяцы год к году, укажи пропуски. Один пик не доказывает ежегодную сезонность.
4. Верни таблицу «запрос / базовая / точная / намерение», обычный диапазон и пики с датами, если доступны. Предложи один проверяемый тест предложения и метрику реальных обращений.

## Connect Wordstat Bridge · Подключение

Only for live Yandex data. For an uploaded export, work from the file without requiring installation. Ask the user to sign in to [Yandex Wordstat](https://wordstat.yandex.ru/) in the same browser profile.

If the connection is missing, show only the missing steps in the user's language. For an existing connection, check `wordstat_status` on the Wordstat Bridge server first. Skip setup when it is ready.

1. [Install Wordstat Bridge from Chrome Web Store](https://chromewebstore.google.com/detail/deohadmdopjheebclbepkpiboiafjieo?utm_source=agent_skills&utm_medium=setup&utm_campaign=wordstat-demand) · [Setup guide / Инструкция](https://tentek.pro/wordstat?utm_source=agent_skills&utm_medium=setup&utm_campaign=wordstat-demand)
2. The Tentek plugin includes the MCP server configuration. If it is already installed, enable it instead of registering a second server. For a standalone skill without MCP, offer the matching terminal command (Node.js 20+ and npm required).
   - Claude Code — `claude mcp add --scope user wordstat -- npx -y wordstat-bridge-mcp@1.0.3`
   - Codex CLI — `codex mcp add wordstat -- npx -y wordstat-bridge-mcp@1.0.3`
3. Let the user install and sign in themselves. After reconnecting or opening a new session, verify `wordstat_status` and resume the original request. If the operation may already have run, check its result before retrying.

## Пример запроса

> Проверь спрос на доставку цветов в Казани и отдели сезонные пики от обычных месяцев.

> Compare flower delivery queries in Kazan across full months. Show seasonal spikes separately.
