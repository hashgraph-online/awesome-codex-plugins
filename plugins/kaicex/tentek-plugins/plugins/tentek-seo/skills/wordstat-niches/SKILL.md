---
name: wordstat-niches
description: "Market niche comparison. Compare product categories using regional Yandex search data and flag misleading phrases. Сравнение ниш."
---

# Market niche comparison · Сравнение ниш

Используй Wordstat Bridge MCP. Если инструменты недоступны, предложи подключить сервер и расширение, войти в Яндекс самостоятельно или прислать выгрузку. При ошибке проверь wordstat_status. Повтори только пропущенные фразы один раз после восстановления связи. Сохрани частичные результаты, обозначь пропуски как «нет данных».

Зафиксируй регион (Россия 225, Москва 213, Казань 43) и устройства. Если география меняет решение и её нет в контексте, уточни. Указывай фактический period ответа. Базовые частоты пересекаются, не суммируй их. Поисковые запросы не равны числу клиентов. Отвечай на языке пользователя.

1. Выбери сравнимые категории, один регион и одинаковые устройства. Для каждой найди через wordstat_top название товара и запрос о покупке. Убери чужие значения и бренды с пояснением.
2. Сравни категории отдельно от коммерческих вариантов через wordstat_frequencies с mode=both. Сверь даты. Сопоставь динамику основных фраз через wordstat_dynamics за одинаковые полные месяцы.
3. Покажи по каждой нише частоты, сезонность и возможный источник искажения. Если порядок меняется при смене формулировки, явно снизь уверенность. Не выводи конкуренцию, прибыль или конверсию из частотности.
4. Предложи первый тест и критерий выбора по целевым обращениям при сопоставимом охвате. При неполных данных назови недостающий замер.

## Connect Wordstat Bridge · Подключение

Only for live Yandex data. For an uploaded export, work from the file without requiring installation. Ask the user to sign in to [Yandex Wordstat](https://wordstat.yandex.ru/) in the same browser profile.

If the connection is missing, show only the missing steps in the user's language. For an existing connection, check `wordstat_status` on the Wordstat Bridge server first. Skip setup when it is ready.

1. [Install Wordstat Bridge from Chrome Web Store](https://chromewebstore.google.com/detail/deohadmdopjheebclbepkpiboiafjieo?utm_source=agent_skills&utm_medium=setup&utm_campaign=wordstat-niches) · [Setup guide / Инструкция](https://tentek.pro/wordstat?utm_source=agent_skills&utm_medium=setup&utm_campaign=wordstat-niches)
2. The Tentek plugin includes the MCP server configuration. If it is already installed, enable it instead of registering a second server. For a standalone skill without MCP, offer the matching terminal command (Node.js 20+ and npm required).
   - Claude Code — `claude mcp add --scope user wordstat -- npx -y wordstat-bridge-mcp@1.0.3`
   - Codex CLI — `codex mcp add wordstat -- npx -y wordstat-bridge-mcp@1.0.3`
3. Let the user install and sign in themselves. After reconnecting or opening a new session, verify `wordstat_status` and resume the original request. If the operation may already have run, check its result before retrying.

## Пример запроса

> Сравни в Казани букеты невесты и цветы в коробке. Какую категорию проверить первой?

> Compare bridal bouquets and boxed flowers in Kazan. Suggest one experiment.
