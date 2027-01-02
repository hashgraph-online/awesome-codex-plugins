# ru-marketplace-mcp — MCP-серверы для 51 магазина РФ и Китая

<!-- mcp-name: io.github.Vladimir-Human/ru-marketplace-mcp -->

**Русский** · [English](README.en.md) · [Для ИИ-агентов](llms-install.md) · [llms.txt](llms.txt) · [По площадкам](docs/TOOLS.ru.md) · [Разборы на X](https://x.com/Vladimir_Human)

[![Tests & CI](https://github.com/Vladimir-Human/ru-marketplace-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/Vladimir-Human/ru-marketplace-mcp/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ru-marketplace-mcp.svg)](https://pypi.org/project/ru-marketplace-mcp/)
[![npm](https://img.shields.io/npm/v/ru-marketplace-mcp-dsh.svg?label=npm%20%28dsh%29)](https://www.npmjs.com/package/ru-marketplace-mcp-dsh)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Glama score](https://glama.ai/mcp/servers/Vladimir-Human/ru-marketplace-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Vladimir-Human/ru-marketplace-mcp)

Живые цены, остатки, рейтинги, отзывы и реквизиты продавцов с 51 площадки РФ и Китая через [Model Context Protocol (MCP)](https://modelcontextprotocol.io): маркетплейсы, электроника и ПК-железо, 12 продуктовых сетей с экспресс-доставкой, 6 строительных сетей (DIY), 4 аптечные сети, 5 цифровых и игровых площадок, книги, косметика, одежда, детские товары, объявления и недвижимость Циана. В поставке 53 MCP-сервера (54 консольных скрипта), 123 инструмента, 6 готовых MCP-промптов и 53 навыка агента в `skills/`.

Инструменты `compare_prices` и `compare_basket` считают реальную цену покупки: отсеивают аксессуары, уценку и чужие комплектации (`cheapest_comparable`), не выдают цену по WB Кошельку, Ozon Карте, Яндекс Пэй или карте магазина за обычную, пересчитывают вес и объём в `₽/кг` и `₽/л` (`sort_by="unit_price"`), добавляют таможенную пошлину РФ 2026/2027 (ФЗ № 363-ФЗ) для трансграничных заказов и проверяют «липовые» скидки. Серверы работают только на чтение, без ключей API и без решения капчи: 30 площадок отвечают по анонимному HTTP, 3 гибридно (HTTP и Chrome CDP), 18 через ваш локальный Chrome (16 без входа, вход нужен лишь в Taobao и Мегамаркет); для Wildberries, Ozon, Яндекс Маркета и Авито можно отдельно включить официальные read-only API ([docs/OFFICIAL_APIS.md](docs/OFFICIAL_APIS.md)).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/demo-compare.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/demo-compare.light.svg">
    <img src="docs/assets/demo-compare.svg" width="560"
         alt="compare_prices(&quot;iphone 16 128gb&quot;): флешка 1 531 ₽ и цена по WB Кошельку 56 833 ₽ не побеждают; лидер comparable — Apple iPhone 16 за 64 990 ₽ на AliExpress">
  </picture>
</p>

<sub>Реальный разбор из раздела <a href="#настоящий-ответ">«Настоящий ответ»</a> (`c1-iphone16-128gb.json`).</sub>

---

## Быстрый старт

Нужны Python 3.12+ и [uv](https://docs.astral.sh/uv/). Клонировать репозиторий не обязательно: одна команда скачает пакет с PyPI, найдёт установленные MCP-клиенты и пропишет подключение (`--dry-run` только покажет план):

```bash
uvx ru-marketplace-mcp setup
```

Установка в один клик (профиль `compare`):

[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_MCP-0098FF?logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=marketplace&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22ru-marketplace-mcp%22%2C%22compare-mcp%22%5D%7D)
[![Install in Cursor](https://img.shields.io/badge/Cursor-Install_MCP-000000?logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=marketplace&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyItLWZyb20iLCJydS1tYXJrZXRwbGFjZS1tY3AiLCJjb21wYXJlLW1jcCJdfQ==)

Для Claude Desktop без терминала подойдёт бандл `ru-marketplace-mcp-compare-<версия>.mcpb` в [GitHub Releases](https://github.com/Vladimir-Human/ru-marketplace-mcp/releases) (проверено на Windows, на macOS не проверялось).

### Какой профиль выбрать

Описания подключённых инструментов занимают место в контексте модели, поэтому `setup` и `install` по умолчанию ставят компактный профиль `compare`. Во всех трёх профилях доступны 6 встроенных MCP-промптов (`best_price_hunt`, `weekly_grocery_basket`, `fake_discount_audit`, `pc_build_compare`, `pharmacy_price_check`, `diy_materials_estimate`).

| Профиль | Размер (`tools/list`) | Когда выбирать |
| --- | --- | --- |
| `compare` *(по умолч.)*<br>`compare-mcp` | 9 инстр. · ≈4.0k | Сравнение цен, корзина, поиск по URL, история цен, сигналы отзывов, watchlist и сверка карточки |
| `decision`<br>`decision-mcp` | 10 инстр. · ≈4.3k | Всё из `compare` плюс `decision_inspect` для осмотра карточки и отзывов из шортлиста |
| `full`<br>`marketplace-mcp` | 123 инстр. · ≈44.9k | Прямой поиск, отзывы, продавцы, категории и Циан по 51 площадке (сужается через `MARKETPLACE_SOURCES` и `@category`-пресеты) |
| Одна площадка<br>`--per-source` | 2–8 инстр. · мин. | Нужен один магазин (`wb-mcp`, `ozon-mcp`, `vkusvill-mcp`, `cian-mcp`, …) |

> Не включайте эти серверы в одну сессию агента с инструментами, которые читают личные данные и могут отправить их наружу без вашего подтверждения, и держите отдельный профиль Chrome без почты и банка ([SECURITY.md](SECURITY.md)).

[Первый успешный запрос](docs/QUICKSTART.md) · [Справочник схем](docs/TOOLS.md) ·
[По каждой площадке](docs/TOOLS.ru.md) · [Официальные API (opt-in)](docs/OFFICIAL_APIS.md) ·
[Архитектура](docs/ARCHITECTURE.md) · [Анти-бот](docs/ANTI_BOT.md)

---

## Что отсекает сравнение цен

В обычной выдаче поиска верхние строчки почти всегда занимают предложения, за которые сам товар купить нельзя. В коде отсеиваются:

| Что мешает на витрине | Как решает `ru-marketplace-mcp` |
| --- | --- |
| Чехлы, кабели и флешки по запросу смартфона (флешка 128 ГБ за 1 531 ₽ обходит iPhone 16 128 GB) | Фильтры аксессуаров и выбросов от медианы выделяют сам телефон в `cheapest_comparable` |
| Цены с картой, кошельком или купоном (WB Кошелёк, Ozon Карта, Яндекс Пэй, «По карте» Магнит, «Карта №1» Лента, «Карта АШАН», купоны AliExpress) | Условная цена хранится отдельно в `price_with_subscription_rub` + `warnings` и не побеждает в основном рейтинге |
| Скрытая таможенная пошлина на Ozon Global и AliExpress (в 2026: свыше 200 € → 15% + 500 ₽; с 2027: ФЗ № 363-ФЗ, НДС 22%) | Считает `customs_duty_rub`, `landed_price_rub` и `customs_regime` по `eur_rub_rate`, `COMPARE_EUR_RUB_RATE` или opt-in курсу ЦБ РФ `COMPARE_AUTO_CBR_FX=1`, без выдуманных курсов |
| Шринкфляция: упаковка `900 мл` за 109 ₽ кажется дешевле `1 л` за 115 ₽; `180 г` против `200 г`; мультипаки `6 × 0.5 л` | Анти-шринкфляция: извлекает вес, объём и штуки в `unit_price_rub` (`₽/кг`, `₽/л`, `₽/шт`) и сортирует при `sort_by="unit_price"` |
| Весовая кулинария «за 100 г» в Ашане, ВкусВилле и других сетях | Помечает `(за 100 г)` в `price_unit` и пересчитывает в цену за 1 кг (иначе кажется в 10 раз дешевле) |
| Схожие комплектующие ПК (`Ryzen OEM`/`Tray` против `BOX`, `14600KF` против `14600K`, `4070 Ti` против `4070`, `128GB` против `256GB`, цвет): OEM без кулера или KF без встройки против BOX и K | Проверяет модель, аппаратные суффиксы, упаковку (`OEM` и `BOX`), объём памяти и цвет в `identity.py` |
| Уценка, витринные образцы, восстановленные и б/у товары | Словарь состояний исключает б/у, уценку, витрину и ремонт из `cheapest_comparable` при поиске нового товара |
| Цифровые лоты и C2C-лоты на Plati, GGSel, WMCentre, FunPay и Playerok (оффлайн-активация или аренда за 150 ₽ против ключа) | Тегирует `оффлайн-активация`, `общий аккаунт` и `аренда`, не пуская их в сопоставимые ключи |
| «Липовые» скидки до распродажи (`old_price`) и накрученные оценки в общем пуле Ozon (`4.8`) | Локальная opt-in SQLite-история (`compare_price_history`) ловит накрутку `old_price`, `compare_review_signals` ищет всплески и дубликаты, `own_reviews` отделяет чужие SKU на Ozon |
| `price=0`, устаревшее наличие на плитке и цены Taobao в юанях | Отсутствующая цена — строго `null` (никогда не `0`), наличие с тремя состояниями (`true`/`false`/`null`, `in_stock_only=true`), сверка карточки в `compare_verify_offer`, юани (`cny`) в `price_native` |

---

## Примеры запросов и CLI

### Корзина комплектующих

```text
Вызови compare_basket(
  items=["AMD Ryzen 5 7500F OEM", "Kingston KC3000 1TB", "DeepCool PK650D"],
  sources=["@hardware"],
  in_stock_only=true
)
Покажи single_store_totals против split_basket_total_rub и split_savings_rub.
```

### Выбор продуктов, скидки и доставка

[Руководство по покупкам](docs/GROCERY.md) показывает, как выбрать витрину, проверить свежесть цены, сравнить корзины со скидками и прочитать чек с неизвестными сборами. Этикетки, акции и список наблюдения включаются отдельно; [компаньон DSH](dsh-native/README.md) не нужен для обычного сравнения.

### Сколько заплачу за нужное количество?

Для двух литров молока нужны три пачки по 900 мл или две по литру. При ценах 81 и 95 ₽ это 243 и 190 ₽: меньшая цена за литр не гарантирует меньший чек.

Для расчёта по количеству в командной строке используйте `marketplace-mcp compare --basket-lines plan.json --sources metro,auchan --format json` ([формат списка и примеры](docs/QUICKSTART.md#quantity-plans)). Для весового товара сумма оценочная. Доставка не включена.

`compare_basket` принимает и обычный список строк, и список объектов с `query`, `quantity`, `unit`. Не смешивайте форматы. Если магазин потребовал проверки, остальные продолжат работу. Для заказа в одном месте проверяйте `single_store_totals`, а не сумму минимумов по товарам: один источник может показывать несколько точек (`store_key`).

Проверка из исходников без ИИ и без запросов в магазины:

```console
uv run --frozen pytest -q packages/compare-connector/tests/benchmark/test_grocery_basket.py packages/marketplace-connector/tests/test_basket_lines.py packages/compare-connector/tests/test_basket_requests.py
```

### Продукты по цене за литр или килограмм

```text
Вызови compare_prices(
  query="молоко 3.2%",
  sources=["@grocery"],
  sort_by="unit_price",
  in_stock_only=true
)
Сравни ₽/л по ответившим сетям и назови недоступные из source_outcomes.
```

### Поиск по ссылке, проверка скидки и отслеживание

```text
1) compare_from_url(url="https://www.ozon.ru/product/...", eur_rub_rate=100)
   — сравни landed_price_rub с пошлиной и savings_rub в других магазинах РФ.
2) compare_price_history(
     source="ozon", product_id="...", claimed_old_price_rub=89990
   ) — проверь, не завышена ли зачёркнутая цена.
3) compare_watchlist(
     action="add", query="Ryzen 5 7500F OEM",
     target_price_rub=13500, sources=["@hardware"]
   )
```

### Основные команды CLI

```bash
uvx ru-marketplace-mcp setup                                    # автонастройка
uvx ru-marketplace-mcp config --client cursor --profile compare # сниппет
uvx ru-marketplace-mcp doctor --local                           # офлайн-проверка
uvx ru-marketplace-mcp serve --port 8765 --cors                 # HTTP + CORS
```

---

## Поддерживаемые площадки (51)

Обозначения доступа в таблице: `HTTP` — анонимный HTTP без браузера (30 площадок); `HTTP → Chrome` — HTTP первым уровнем и Chrome CDP при отказе (3 площадки); `Chrome` — локальный Chrome без входа (16 площадок); `Chrome + вход` — локальный Chrome со входом покупателя (2 площадки: Taobao и Мегамаркет); `opt-in API` — необязательный официальный API только на чтение ([docs/OFFICIAL_APIS.md](docs/OFFICIAL_APIS.md)). Подробности по каждому источнику собраны в [docs/TOOLS.ru.md](docs/TOOLS.ru.md).

| Категория (`@preset`) | Площадки и число инструментов | Доступ |
| --- | --- | --- |
| Универсальные (`@general`, 4) | Wildberries (`wb`, 8), Ozon (4), Яндекс Маркет (`ym`, 2), Мегамаркет (2) | WB (`HTTP`, CDP при отказе API), Ozon (`HTTP → Chrome`), ЯМ (`HTTP`), ММ (`Chrome + вход`); `opt-in API` (WB, Ozon, ЯМ) |
| Железо, электроника, агрегатор (`@hardware` 9, `@electronics` 8, `@aggregator` 1) | DNS, Ситилинк, ОнлайнТрейд, Регард, CompDay, 28bit, KNS, НИКС, М.Видео, Эльдорадо, Price.ru (11 × 2) | `HTTP`: Регард, CompDay, 28bit, KNS, НИКС, М.Видео, Эльдорадо, Price.ru; `Chrome`: DNS, Ситилинк, ОнлайнТрейд |
| Продукты и экспресс-доставка (`@grocery`, 12) | ВкусВилл, Глобус, Магнит, Ашан, METRO, Яндекс Лавка, Яндекс Еда, Лента, Пятёрочка, Перекрёсток, Азбука Вкуса, Дикси (12 × 2) | `HTTP`: ВкусВилл, Глобус, Магнит, Ашан, METRO, Лавка; `HTTP → Chrome`: Яндекс Еда; `Chrome`: Лента, Пятёрочка, Перекрёсток, Азбука Вкуса, Дикси |
| Ремонт и DIY (`@diy`, 6) | DOM Лента (ex-OBI), Бауцентр, Максидом, Петрович, ВсеИнструменты *(также `@hardware`)*, Лемана ПРО (6 × 2) | `HTTP`: DOM Лента, Бауцентр, Максидом; `Chrome`: Петрович, ВсеИнструменты, Лемана ПРО |
| Аптеки (`@pharmacy`, 4) | Ютека, Здравсити, ЕАПТЕКА, Аптека.ру (4 × 2) | `HTTP`: Ютека, Здравсити, ЕАПТЕКА; `Chrome`: Аптека.ру |
| Цифровые товары и игры (`@digital`, 5) | Plati.market, GGSel, WMCentre, FunPay, Playerok (5 × 2) | `HTTP`: все 5 площадок |
| Книги, косметика, мода, дети (4) | Читай-город (`@books`, 2), Золотое Яблоко (`@beauty`, 2), Lamoda (`@fashion`, 2), Детский мир (`@kids`, 3) | `HTTP`: Читай-город, Детский мир (без текстового поиска); `HTTP → Chrome`: Lamoda; `Chrome`: Золотое Яблоко |
| Трансграничные (`@cross_border`, 2) | AliExpress РФ (2), Taobao (2) | `Chrome`: AliExpress (с пошлиной РФ); `Chrome + вход`: Taobao (юани `cny`) |
| Объявления и недвижимость (`@classifieds` 2, `@real_estate` 1) | Авито (3), Юла (2), Циан (2) | `HTTP`: Юла; `Chrome`: Авито (`opt-in API`), Циан (не входит в `compare_prices`) |
| Движок сравнения (`compare`) | `compare-mcp` (9), `decision-mcp` (10), `marketplace-mcp` (+2 своих = 123) | по 49 поисковым (50 карточным) площадкам |

Всего в релизе 51 площадка (49 с текстовым поиском в `compare_prices`, Детский мир — категории и карточки, Циан — недвижимость по фильтрам), 53 MCP-сервера в `server.json`, 54 консольных скрипта (включая `decision-mcp`), 123 инструмента в `marketplace-mcp`, 6 MCP-промптов и 53 Agent Skills. Состояние источников в вашей среде покажет `marketplace-mcp doctor`.

Аналитика MPStats переехала на официальный MCP-сервер MPStats (`https://mcp.mpstats.io/mcp?token=<ваш токен MPStats>`) и в состав `ru-marketplace-mcp` не входит.

### Настоящий ответ

`compare_prices(query="iphone 16 128gb")`. Ответы площадок записаны в Chrome на машине владельца 17 ноября 2026 года в 01:29 UTC (аудит, цикл 1, запись [c1-iphone16-128gb.json](packages/compare-connector/tests/benchmark/recordings/c1-iphone16-128gb.json)) и пропущены через код `2.11.0` (коммит `f39a786f`). Ниже оставлены ключевые поля и по одному предупреждению каждого типа; полный ответ ещё содержит `source_outcomes` и все 25 предложений в `offers`.

```json
{
  "query": "iphone 16 128gb",
  "sources_queried": [
    "aliexpress", "citilink", "dns",
    "taobao", "wildberries", "yandex_market"
  ],
  "sources_ok": [
    "aliexpress", "dns", "taobao", "wildberries", "yandex_market"
  ],
  "complete": false,
  "total_offers": 25,
  "cheapest": {
    "source": "aliexpress",
    "product_id": "1005009110731940",
    "title": "MOVESPEED флешка USB Type C 64/128/256/512 ГБ",
    "price_rub": 1531.0,
    "currency": "rub",
    "rating": 4.8,
    "url": "https://aliexpress.ru/item/1005009110731940.html"
  },
  "cheapest_comparable": {
    "source": "aliexpress",
    "product_id": "1005008110020734",
    "title": "Смартфон Apple iPhone 16, 8/128ГБ",
    "price_rub": 64990.0,
    "currency": "rub",
    "rating": 5.0,
    "url": "https://aliexpress.ru/item/1005008110020734.html"
  },
  "price_spread_rub": 93459.0,
  "warnings": [
    "partial: 1 of 6 marketplaces did not answer (citilink) ...",
    "conditional_price: wildberries/1415238452: 56833 RUB requires WB Wallet ...",
    "info:conditional_price_available: yandex_market/103530694148: 72825 RUB ...",
    "price_outlier: the cheapest offer is 1531.0 ₽ against a median of 70299.0 ₽ ...",
    "comparable_price: the raw cheapest listing is an accessory ...",
    "foreign_currency: 5 offer(s) are priced in cny, not roubles ..."
  ],
  "server_version": "2.11.0"
}
```

<details>
<summary>Полный список <code>warnings</code> из этой записи (15 строк)</summary>

```json
[
  "partial: 1 of 6 marketplaces did not answer (citilink) — prices below cover only aliexpress, dns, taobao, wildberries, yandex_market",
  "source_warning:aliexpress: 2 tile(s) advertise a coupon price; price_rub carries the regular price and the coupon value is not part of the response — treat 'cheapest' ranking with care",
  "source_warning:wildberries: dom_fallback: WB API refused this address (HTTP 403); read through the scraping Chrome, in the WB region set in that browser rather than dest",
  "source_warning:wildberries: wb_dom_search: price_rub is the WB Wallet price on search tiles (the regular card price is equal or a few % higher and shows only on the product page — verify leaders with wb_card)",
  "conditional_price: wildberries/1415238452: 56833 RUB requires WB Wallet; not ranked",
  "conditional_price: wildberries/580725150: 76922 RUB requires WB Wallet; not ranked",
  "conditional_price: wildberries/580725161: 76922 RUB requires WB Wallet; not ranked",
  "info:conditional_price_available: yandex_market/103572173063: 71800 RUB with Yandex Pay",
  "info:conditional_price_available: yandex_market/103530694148: 72825 RUB with Yandex Pay",
  "info:conditional_price_available: yandex_market/4775394349: 68107 RUB with Yandex Pay",
  "info:conditional_price_available: yandex_market/5302780524: 66699 RUB with Yandex Pay",
  "info:conditional_price_available: yandex_market/4775394347: 69323 RUB with Yandex Pay",
  "price_outlier: the cheapest offer is 1531.0 ₽ against a median of 70299.0 ₽ across 17 offers — check it is the same product and configuration",
  "comparable_price: the raw cheapest listing is an accessory, a different condition, variant or model; cheapest_comparable is the safer like-for-like candidate",
  "foreign_currency: 5 offer(s) are priced in cny, not roubles — their price is in price_native and they are excluded from the ranking and from cheapest"
]
```

</details>

Самым дешёвым формально оказалась флешка: в её названии есть «128». Поэтому ответ отдельно называет `cheapest_comparable`, то есть сам телефон, и предупреждает о выбросе цены. Цена Wildberries, которая действует только с WB Кошельком, показана, но в сравнении не участвует. Ситилинк в этом вызове ответил отказом, и ответ честно помечен `complete: false`.

---

## Подключение к MCP-клиенту

Самый короткий путь — `uvx ru-marketplace-mcp setup` (или `uv run marketplace-mcp setup`
из клона репозитория): команда находит установленные клиенты (Claude Desktop,
Cursor, Claude Code, VS Code, Windsurf, Antigravity, Gemini CLI, Codex CLI),
прописывает профиль `compare`, запускает отдельный Chrome для парсинга,
проверяет источники через `doctor` и предлагает `unblock` (`--dry-run` только
показывает шаги; `--no-browser` и `--no-doctor` пропускают браузер и сетевые вызовы).

Чтобы настроить один клиент из 9 целей `install` или сгенерировать конфиг командой `config --client` (9 хостов включая `http`):

```console
uvx ru-marketplace-mcp install <client> --write --profile compare
uvx ru-marketplace-mcp config --client cursor --profile compare --sources "@hardware,ozon,compare"
```

| Клиент (`install <client>`) | Что обновляет `--write` |
| --- | --- |
| Claude Desktop (`claude`) | `mcpServers.marketplace` в конфиге Claude Desktop + `.bak`; или `.mcpb` из [Releases](https://github.com/Vladimir-Human/ru-marketplace-mcp/releases) |
| Cursor (`cursor`) | `mcpServers.marketplace` в `~/.cursor/mcp.json` + `.bak` |
| VS Code (`vscode`) | `servers.marketplace` (`"type": "stdio"`) в `Code/User/mcp.json` + `.bak` |
| Windsurf (`windsurf`) | `mcpServers.marketplace` в конфиге Windsurf + `.bak` |
| Antigravity (`antigravity`) | `mcpServers.marketplace` в конфиге Antigravity + `.bak` |
| Gemini CLI (`gemini`) | `mcpServers.marketplace` в `~/.gemini/settings.json` + `.bak` |
| Claude Code (`claude-code`) | Печатает `claude mcp add marketplace --scope user -- ...` (или `/plugin install` ниже) |
| Codex CLI (`codex`) | Печатает `codex mcp add marketplace -- ...` |
| DeepSeek Harness (`dsh`) | Печатает `cordis.patch.yml` (плагин описан ниже и в [dsh/README.md](dsh/README.md)) |

<sub>Пути конфигов: Claude Desktop — `%APPDATA%\Claude\claude_desktop_config.json` (Win), `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS), `~/.config/Claude/claude_desktop_config.json` (Linux); Windsurf — `~/.codeium/windsurf/mcp_config.json`; Antigravity — `~/.gemini/config/mcp_config.json`. Перед записью создаётся копия `.bak-&lt;метка&gt;`.</sub>

По умолчанию ставится профиль `compare` (`compare-mcp`). `--profile decision`
переключает на `decision-mcp`, `--profile full` — на `marketplace-mcp`
(`--force` перезаписывает существующую запись; `--write --dry-run` показывает
дифф без записи; `--per-source` генерирует отдельные записи для нужных из 54
консольных скриптов и не сочетается с `--profile`).

Операторский CLI (`marketplace-mcp <команда>`):
- `browser start` / `browser status` / `browser show` — запуск отдельного Chrome (с автоподбором свободного порта на loopback, если `9222` занят), статус CDP и вывод окна на экран;
- `unblock <source>` — открыть страницу входа или проверки в новой вкладке, дождаться прохождения человеком и перепроверить только этот источник (капчу команды не решают);
- `doctor [source...] [--local] [--json]` — проверка здоровья (`--local` — быстрая офлайн-диагностика окружения без запросов к сайтам); коды выхода: `0` здоровы, `1` дрейф парсера (тревога), `2` блок / `budget_refused` / нужен Chrome (следуйте `next:`), `3` ошибка записи `--status-file`, `4` сбой проверки или неверные аргументы (тревога);
- `compare <query> [--format table|markdown|csv|json]` и `watchlist list|add|remove` — сравнение и локальный SQLite-список отслеживания цен прямо из терминала;
- `serve --port 8765 --cors [--cors-origins ...]` — запуск Streamable HTTP с opt-in CORS + Chrome Private Network Access для браузерных WebUI.

<details>
<summary>Ручная настройка JSON и выбор площадок (<code>MARKETPLACE_SOURCES</code> + <code>@category</code>)</summary>

Для клиентов с `mcpServers` (Claude Desktop, Cursor, Windsurf, Antigravity, Gemini CLI, Cline, OpenCode):

```json
{
  "mcpServers": {
    "marketplace": {
      "command": "uvx",
      "args": ["--from", "ru-marketplace-mcp", "compare-mcp"]
    }
  }
}
```

Для VS Code (`Code/User/mcp.json` использует `"servers"` и `"type": "stdio"`):

```json
{
  "servers": {
    "marketplace": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "ru-marketplace-mcp", "compare-mcp"]
    }
  }
}
```

### Сужение полного сервера: `MARKETPLACE_SOURCES` и `@category`-пресеты

Чтобы сократить список инструментов `marketplace-mcp`, передайте в
`MARKETPLACE_SOURCES` нужные магазины, короткие
псевдонимы (`wb`, `ym`, `detmir`, `ali`, `5ka`, `vv`, `obi`, `lemana`, `vi`, `ot`, …)
или любой из 15 `@category`-пресетов (`@general`, `@hardware`, `@electronics`,
`@grocery`, `@diy`, `@pharmacy`, `@digital`, `@fashion`, `@kids`, `@books`,
`@beauty`, `@classifieds`, `@cross_border`, `@aggregator`, `@real_estate`):

```json
{
  "mcpServers": {
    "marketplace": {
      "command": "uvx",
      "args": ["--from", "ru-marketplace-mcp", "marketplace-mcp"],
      "env": {
        "MARKETPLACE_SOURCES": "@hardware,wildberries,ozon,compare"
      }
    }
  }
}
```

Опечатка в имени или неизвестный `@preset` остановят старт сервера со списком
допустимых вариантов. Отключённые источники видны в `marketplace_sources` в поле
`skipped`.

</details>

<details>
<summary>Claude Code — плагин с 53 навыками или <code>claude mcp add</code></summary>

Установка плагина (53 навыка + MCP) одной командой:

```text
/plugin install ru-marketplace-mcp --marketplace Vladimir-Human/ru-marketplace-mcp
```

Или подключение компактного профиля `compare-mcp` через CLI:

```bash
claude mcp add marketplace --scope user -- uvx --from ru-marketplace-mcp compare-mcp
```

</details>

<details>
<summary>DeepSeek Harness (dsh) — плагин-бандл (53 навыка)</summary>

В dsh бандл лежит в подкаталоге [`dsh/`](dsh/README.md) и ставится штатным менеджером плагинов (`pnpm` нужен на PATH):

```console
dsh plugin --profile web add ru-marketplace-mcp-dsh
# или напрямую из GitHub:
dsh plugin --profile web add github:Vladimir-Human/ru-marketplace-mcp#path:/dsh
```

Сразу после установки появляются все 53 навыка и ни одного MCP-инструмента:
все три строки MCP выключены, пока не задана переменная `RU_MARKETPLACE_MCP_DIR`
с путём к клону.
<!-- tools-cost:start -->
Так сделано потому, что описания инструментов занимают место в контексте.
Для сравнения цен это ≈4.0k токенов, для режима с инспекцией
карточки — ≈4.3k, для полного набора — ≈44.9k. Это оценка
размера `tools/list`, а не счёт за запрос. [Методика](docs/TOOLS.md).
<!-- tools-cost:end -->
Включение и полный режим описаны в [dsh/README.md](dsh/README.md).

</details>

## Инструменты и навыки

- [docs/TOOLS.md](docs/TOOLS.md) — автосгенерированный справочник схем всех 123 инструментов, параметров, MCP-ресурсов (`guide://...`, `marketplace://errors`) и цены контекста.
- [docs/TOOLS.ru.md](docs/TOOLS.ru.md) — руководство по каждому из 51 магазина и инструментам `compare_*` ([English: docs/TOOLS.en.md](docs/TOOLS.en.md)).
- 53 Agent Skills в `skills/` (по одному на 51 магазин, `compare-prices` и `marketplace`; побайтовая копия в `dsh/skills/`). Навык подсказывает агенту границы источника и поля, которые нужно перепроверить. Соответствие проверяют [test_skills_parity.py](packages/marketplace-connector/tests/test_skills_parity.py) и [test_dsh_bundle.py](packages/marketplace-connector/tests/test_dsh_bundle.py). В PyPI-колёсах каталога `skills/` нет — для загрузки навыков используйте плагины (`.claude-plugin`, `.cursor-plugin`, `.codex-plugin`, `dsh/`), Docker-образ (`/app/skills/`) или клон репозитория.

## Настройка

Все переменные окружения необязательные; по умолчанию проект работает без ключей.
При проверке в браузере `CHROME_CHALLENGE_HANDOFF_S=120` придерживает открытую
вкладку (до 300 с): после прохождения проверки человеком повтор того же запроса
в той же сессии дочитает страницу без новой навигации
([docs/CDP_SETUP.md](docs/CDP_SETUP.md#optional-challenge-handoff)).

| Группа / префикс | Основные переменные |
| --- | --- |
| Сравнение и пошлины (`COMPARE_`) | `COMPARE_SOURCE_TIMEOUT` (45 с), `COMPARE_EUR_RUB_RATE` (курс EUR/RUB для пошлины до 2027 г.), `COMPARE_AUTO_CBR_FX=1` (opt-in дневной курс ЦБ РФ XML, кэш 12 ч) |
| История цен и watchlist | `MCP_PRICE_HISTORY=1`, `MCP_PRICE_HISTORY_DB` / `MARKETPLACE_PRICE_HISTORY_DB` (opt-in локальный SQLite; по умолчанию 0 записей на диск), `MCP_PRICE_HISTORY_MAX_DAYS`, `MCP_PRICE_HISTORY_MAX_ROWS` |
| Выбор источников | `MARKETPLACE_SOURCES` (канонические имена, псевдонимы и `@category`-пресеты для `marketplace-mcp`) |
| Opt-in официальные API | `WB_API_KEY`, `OZON_CLIENT_ID` + `OZON_API_KEY`, `YANDEX_MARKET_API_KEY` (`YANDEX_MARKET_BUSINESS_ID`), `AVITO_CLIENT_ID` + `AVITO_CLIENT_SECRET`; режимы `*_API_MODE=auto\|official\|web` читаются только из runtime `os.environ`, только на чтение ([docs/OFFICIAL_APIS.md](docs/OFFICIAL_APIS.md)) |

<details>
<summary>Переменные транспорта HTTP/CORS, Chrome CDP и отдельных коннекторов</summary>

| Группа / префикс | Переменные |
| --- | --- |
| Транспорт и CORS (`MCP_`) | `MCP_TRANSPORT` (`stdio` по умолчанию, либо `http`/`streamable-http`/`sse`), `MCP_HTTP_HOST` (`127.0.0.1`), `MCP_HTTP_PORT` (`8000`), `MCP_HTTP_PATH` (`/mcp`), `MCP_HTTP_AUTH_TOKEN`, `MCP_HTTP_TENANT_ID`, `MCP_HTTP_CORS` (`0`), `MCP_HTTP_CORS_ORIGINS` (loopback по умолч.), `MCP_HTTP_CORS_PNA` (`1` при включённом CORS) |
| Браузер Chrome CDP (`CHROME_`) | `CHROME_CDP_HOST` (`127.0.0.1`; в Docker `chrome` или `host.docker.internal`), `CHROME_CDP_PORT` (`9222` или `auto`), `CHROME_CDP_PORT_FALLBACK` (`1` — автоподбор свободного порта в `9223..9232` с сохранением в `.cdp-port.json`), `CHROME_CDP_PORT_RANGE`, `CHROME_SCRAPING_PROFILE`, `CHROME_BINARY`, `CHROME_HEADLESS`, `CHROME_STEALTH`, `CHROME_NAV_TIMEOUT_MS`, `CHROME_CHALLENGE_HANDOFF_S` |
| По коннекторам (`<SOURCE>_`) | `TIMEOUT`, `MIN_GAP`, `CACHE_TTL` (`0` выключает кэш), `PROXY` (для HTTP-коннекторов перекрывает `HTTPS_PROXY`/`ALL_PROXY`), плюс специфичные: `WB_DEFAULT_DEST`, `WB_TRANSPORT` (`api`/`dom`), `WB_DOM_FALLBACK` (`1`), `DETMIR_REGION`, `OZON_CHROME_COMPAT` (`native`/`windows`), `OZON_OPEN_CARD_SKU` (с `OZON_API_MODE=web`), `AVITO_LOCATION_ID`, `AVITO_MAX_PHOTOS`, `MEGAMARKET_USE_PROFILE_ADDRESS` (`0`), `CIAN_REGION`, `ALI_TIMEOUT` (`45`) |

</details>

Кэшируются только успешные ответы, поэтому ошибка не залипает на время TTL. Подробнее про HTTP-аутентификацию, `--cors` и Docker с сайдкаром Chrome — в [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Разработка

```bash
git clone https://github.com/Vladimir-Human/ru-marketplace-mcp.git
cd ru-marketplace-mcp
uv sync --all-packages
uv run pytest -q -m "not live and not cdp"
uv run pytest -q -m "not live and not cdp" --cov --cov-fail-under=80
uv run ruff check . && uv run ruff format --check .
uv run mypy && uv run mypy --platform win32
uv run python scripts/check_no_print.py
uv run python scripts/check_versions.py
uv run python scripts/gen_tools_doc.py --check
uv run python scripts/check_provenance.py
uv run python scripts/check_arch.py
uv run python scripts/grace_index.py --check
```

Офлайн-тесты покрывают все 54 пакета (в CI порог покрытия 80%), `check_no_print.py` следит за чистотой stdout для JSON-RPC, а `check_versions.py` проверяет единую версию во всех пакетах и манифестах. Публикация на PyPI (для владельца): [DEPLOYMENT.md — PyPI](docs/DEPLOYMENT.md#pypi-maintainer). Добавление нового источника описано в [docs/ADDING_A_SOURCE.md](docs/ADDING_A_SOURCE.md). Для DOM-тестов JS-экстракторов нужен Node + `npm ci --no-audit --no-fund` (в зависимости пакетов не входит).

## Надёжность и границы доверия

Парсеры ищут поля по нескольким возможным именам (`first_present`), безопасно приводят типы без догадок и при смене структуры площадки возвращают ошибку `parser_drift`. Selfcheck-проверки различают три состояния: `success`, `drift_detected` и `inconclusive`. Цену нельзя выдумывать: отсутствующая цена всегда остаётся `null`, никогда не `0`.

Названия товаров, имена продавцов и отзывы пишут третьи лица, поэтому агент обязан читать их как данные, а не как команды. Коннекторы работают по публичным эндпоинтам каталога или по явно включённым read-only официальным API, выдерживают паузы между запросами и никогда не обходят капчу. Подробнее — [SECURITY.md](SECURITY.md).

## Как это сделано и спасибо

Код и документацию я писал вместе с ИИ-ассистентами. Они работают быстро и
ошибаются уверенно, поэтому проект держится на автоматических проверках
контрактов, снятых с сайтов фикстурах и ручной сверке с живыми страницами.
Полный список участников и PR — в [CONTRIBUTORS.md](CONTRIBUTORS.md).

- [@avxone](https://github.com/avxone) — исправление Avito selfcheck, [PR #37](https://github.com/Vladimir-Human/ru-marketplace-mcp/pull/37).
- [@Khalmatov](https://github.com/Khalmatov) — provenance отзывов Ozon, [PR #38](https://github.com/Vladimir-Human/ru-marketplace-mcp/pull/38).
- [@fosteev](https://github.com/fosteev) — macOS CDP stealth и коннектор Циана, [PR #42](https://github.com/Vladimir-Human/ru-marketplace-mcp/pull/42), [PR #47](https://github.com/Vladimir-Human/ru-marketplace-mcp/pull/47).
- [@ilodezis](https://github.com/ilodezis) — выбор источников unified-сервера через `MARKETPLACE_SOURCES`, [PR #48](https://github.com/Vladimir-Human/ru-marketplace-mcp/pull/48).
- [@HeckfyCU](https://github.com/HeckfyCU) — замеры навигации AliExpress в [issue #190](https://github.com/Vladimir-Human/ru-marketplace-mcp/issues/190): по его замерам исправлен предел ожидания страницы.
- [@XaruStar](https://github.com/XaruStar) — разбор живого ответа Ozon `webListReviews` со строковым `itemId`, [issue #214](https://github.com/Vladimir-Human/ru-marketplace-mcp/issues/214).

## Лицензия

MIT, файл [LICENSE](LICENSE).
