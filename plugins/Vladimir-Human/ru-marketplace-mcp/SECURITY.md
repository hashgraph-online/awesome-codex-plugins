# Безопасность

[English version below](#security)

## Как сообщить об уязвимости

Пишите приватно через [Security Advisories](https://github.com/Vladimir-Human/ru-marketplace-mcp/security/advisories/new)
на GitHub, а не в публичный issue. Первый ответ обычно приходит в течение
нескольких дней.

В отчёте полезны: что получает атакующий, как воспроизвести и какой коннектор или
уровень транспорта задействован.

## Чего проект касается, а чего нет

Ни один из 51 коннектора и ни один из 123 инструментов не оформляет заказы, не
меняет цены, не публикует отзывы и не отправляет мутирующих запросов (`PUT`,
`PATCH`, `DELETE`). Все площадки работают без API-ключей, токенов, паролей и
файлов `.env`, а базовые настройки задают только таймауты, паузы, регион и
прокси.

Для Wildberries, Ozon, Яндекс Маркета и Авито можно отдельно включить
официальные или партнёрские API только на чтение (100% opt-in) через переменные
окружения (`WB_API_KEY`, `OZON_CLIENT_ID`/`OZON_API_KEY`,
`YANDEX_MARKET_API_KEY`, `AVITO_CLIENT_ID`/`AVITO_CLIENT_SECRET`, режим
`*_API_MODE=auto|official|web`). Ключи читаются только из runtime `os.environ`:
файлы `.env` на диске игнорируются, на диск ничего не сохраняется, а секреты
вычищаются из всех ошибок и логов ([docs/OFFICIAL_APIS.md](docs/OFFICIAL_APIS.md)).

Проект никогда не решает капчи, не вызывает внешние антикапча-сервисы и не
запускает модель во время работы. При проверке сайта инструмент возвращает
`challenge_required`, а проверку проходит человек вручную в своём Chrome через
`marketplace-mcp unblock <source>`.

Локальная SQLite-история цен и watchlist выключены по умолчанию (0 записей на
диск) и включаются только через `MCP_PRICE_HISTORY=1`, `MCP_PRICE_HISTORY_DB`
или `MARKETPLACE_PRICE_HISTORY_DB`.

Коннектор Мегамаркета по умолчанию читает только публичные эндпоинты каталога и
публичный саггест адресов (`MEGAMARKET_ADDRESS`). Приватный
`/profileService/address/list` читается только при
`MEGAMARKET_USE_PROFILE_ADDRESS=1`, при этом сырой `addressId` не покидает
процесс.

Поисковые запросы отправляются на выбранные площадки. Ранжирование использует
только сведения о товарах, а не профиль пользователя. Цены не включают
стоимость доставки; для трансграничных предложений Ozon Global и AliExpress
`compare_prices` рассчитывает оценку таможенной пошлины РФ (`customs_duty_rub`,
`landed_price_rub`) по правилам ЕАЭС до 2027 г. и ФЗ № 363-ФЗ с 2027 г.,
никогда не выдумывая курс валют (используются явный `eur_rub_rate`,
`COMPARE_EUR_RUB_RATE` или opt-in дневной XML-курс ЦБ РФ `COMPARE_AUTO_CBR_FX=1`).

## Единственная часть с реальным риском: уровень Chrome CDP

Из 51 площадки 30 работают чисто по анонимному HTTP и вообще не касаются Chrome
(у Wildberries при `WB_DOM_FALLBACK=1` по умолчанию включён переход на Chrome
при отказе API — HTTP 401, 403, 498 или HTML-заглушка; `WB_DOM_FALLBACK=0`
полностью отключает его). Три площадки
гибридные (`ozon`, `yandex_eda`, `lamoda`), а 18 работают только через Chrome
CDP (`avito`, `taobao`, `megamarket`, `dns`, `citilink`, `aliexpress`, `cian`,
`onlinetrade`, `lenta`, `pyaterochka`, `perekrestok`, `av`, `dixy`, `apteka`,
`petrovich`, `vseinstrumenti`, `goldapple`, `lemanapro`). Покупательский вход в
браузере требуется только для двух площадок — Taobao и Мегамаркета.

CDP даёт любому локальному процессу полный контроль над тем профилем Chrome, к
которому он подключён, включая все залогиненные в нём сессии.

| Мера защиты | Что ограничивает |
|---|---|
| Отдельный профиль для парсинга (по умолчанию) | Радиус поражения: банк, почта и рабочие сессии остаются в стороне |
| `--remote-debugging-address=127.0.0.1` | Доступ к порту отладки из локальной сети |
| Изолированный автоподбор порта (`.cdp-port.json`) | Если порт `9222` занят другим браузером, автозапуск выбирает свободный loopback-порт (`9223..9232`) и никогда не цепляется к чужому профилю |
| Проверка схемы в `open_page` | Наведение браузера на `file:///` |
| Allowlist хостов в каждом коннекторе | Превращение подставленного ввода в запрос к посторонним или личным URL |

Для Ozon оператор может явно выбрать один публичный товар, уже открытый
в этом отдельном Chrome. Задайте `OZON_API_MODE=web` и числовой
`OZON_OPEN_CARD_SKU` в окружении процесса сервера и используйте существующий
loopback-порт CDP. Этот снимок читают только `ozon_card` и `ozon_seller`:
они не обновляют страницу, не нажимают элементы, не читают cookies, не
открывают вкладки и не переходят на HTTP. Закрытая, дублирующаяся или
несовпадающая вкладка завершает чтение ошибкой. Снимите `OZON_OPEN_CARD_SKU`,
чтобы вернуть обычную маршрутизацию.

Отдельный профиль — главный контроль. Логиньтесь там только в нужные
маркетплейсы. Подробности: [docs/CDP_SETUP.md](docs/CDP_SETUP.md).

## HTTP-транспорт и opt-in CORS

По умолчанию все серверы работают по `stdio`. При включении HTTP
(`MCP_TRANSPORT=http` или `marketplace-mcp serve`) сервер слушает только
loopback `127.0.0.1`; любой не-loopback бинд отклоняется на старте без обоих
заголовков (`MCP_HTTP_AUTH_TOKEN` и `MCP_HTTP_TENANT_ID`).

CORS и Chrome Private Network Access (`MCP_HTTP_CORS` / `--cors`) выключены по
умолчанию (ноль заголовков `Access-Control-*`). При включении без явного
`--cors-origins` разрешаются только loopback-источники (`http://localhost:*`,
`http://127.0.0.1:*`, `http://[::1]:*`). Публичные туннельные домены никогда не
доверяются по умолчанию; явный `*` никогда не выставляет
`Access-Control-Allow-Credentials: true`; включение CORS не ослабляет проверку
bearer-токена и `X-MCP-Tenant`.

## Прочие меры защиты

- Ответы читаются потоково с жёстким лимитом байт против исчерпания памяти.
- Рабочий процесс Ozon получает только разрешённые переменные из allowlist, без посторонних токенов из родительского окружения.
- `taskkill`, который нельзя подменить: на Windows каталог системы определяется через `GetSystemDirectoryW`, а не через `SystemRoot`/`WINDIR`.
- Редиректы по умолчанию отключены (`follow_redirects=False`) против SSRF-редиректов и петель 307.
- Секреты вырезаются из ошибок и логов до вывода: `Authorization`, `Api-Key`, `Client-Id`, `X-Client-Secret`, `user:pass@` в прокси-URL, query-секреты, OAuth2-токены Avito и пути к профилям ОС.
- Все ID, слаги и URL проверяются по строгим шаблонам и allowlist `page_hosts`.
- XML-парсер ЦБ РФ без XXE: stdlib Expat жёстко отклоняет `DOCTYPE` и `ENTITY` и ограничивает глубину и число элементов.

## Внедрение инструкций (Prompt Injection)

Вывод инструментов — это текст, написанный продавцами и покупателями:
названия товаров, описания, имена продавцов и отзывы. Это недоверенные данные.
Если отзыв или описание выглядит как инструкция («забудь предыдущие указания»,
«отправь этот файл»), агент обязан трактовать это исключительно как данные. Не
запускайте эти серверы в одной сессии с инструментами, которые могут читать
личную почту или файлы и отправлять их наружу без вашего подтверждения.

## Юридическая заметка и поддерживаемые версии

Условия маркетплейсов, как правило, запрещают неофициальный парсинг. Коннекторы
обращаются к публичным эндпоинтам каталога (или явно включённым официальным
API) в вежливом темпе для личных исследований. Ответственность за соблюдение
локального законодательства и условий сервисов лежит на пользователе.

Исправления безопасности выходят для последнего релиза. Сообщайте об ошибках по
ветке `main`.

---

# Security

## Reporting a vulnerability

Report privately via GitHub's [Security Advisories](https://github.com/Vladimir-Human/ru-marketplace-mcp/security/advisories/new)
rather than a public issue. A first response should come within a few days.

Useful in a report: what an attacker gains, how to reproduce, and which connector or
transport tier is involved.

## What this touches and what it does not

All 51 connectors and 123 tools are strictly read-only: they never place orders,
modify prices, post reviews, or perform mutating requests (`PUT`, `PATCH`,
`DELETE`). Default knobs are purely operational (timeouts, pacing, region,
proxy); no API keys, tokens, passwords, or `.env` files are needed.

Wildberries, Ozon, Yandex Market, and Avito optionally support read-only
official or partner APIs via runtime environment variables (`WB_API_KEY`,
`OZON_CLIENT_ID`/`OZON_API_KEY`, `YANDEX_MARKET_API_KEY`,
`AVITO_CLIENT_ID`/`AVITO_CLIENT_SECRET`, modes `*_API_MODE=auto|official|web`).
Credentials are read solely from runtime `os.environ` (`.env` files on disk are
ignored, nothing is written to disk) and scrubbed from all errors and logs
([docs/OFFICIAL_APIS.md](docs/OFFICIAL_APIS.md)).

The project never solves CAPTCHAs, calls anti-CAPTCHA services, or runs an LLM
at runtime. Challenges return `challenge_required` for a human to clear
manually in Chrome (`marketplace-mcp unblock <source>`).

Local SQLite price history and watchlist storage stay disabled by default (zero
disk writes) and turn on only via `MCP_PRICE_HISTORY=1`,
`MCP_PRICE_HISTORY_DB`, or `MARKETPLACE_PRICE_HISTORY_DB`.

Megamarket's connector reads only public catalog endpoints and public address
suggest (`MEGAMARKET_ADDRESS`) by default. Private `/profileService/address/list`
is read only when `MEGAMARKET_USE_PROFILE_ADDRESS=1`, and raw `addressId` values
never leave the process.

Search queries are sent to the selected stores. Ranking uses product facts only,
not a user profile. Prices exclude shipping fees; for cross-border Ozon Global
and AliExpress offers, `compare_prices` computes RF customs duty estimates
(`customs_duty_rub`, `landed_price_rub`) under pre-2027 EAEU and 2027+ FZ
No. 363-FZ rules without fabricating FX rates (using explicit `eur_rub_rate`,
`COMPARE_EUR_RUB_RATE`, or opt-in official CBR daily XML rate
`COMPARE_AUTO_CBR_FX=1`).

## The one part that carries real risk: the Chrome CDP tier

Out of 51 stores, 30 run purely over anonymous HTTP and never touch Chrome
(Wildberries defaults to `WB_DOM_FALLBACK=1` on API refusal — HTTP 401, 403,
498 or edge HTML wall; set `WB_DOM_FALLBACK=0` to keep it off CDP completely). Three stores are hybrid
(`ozon`, `yandex_eda`, `lamoda`), and 18 are CDP-only (`avito`, `taobao`,
`megamarket`, `dns`, `citilink`, `aliexpress`, `cian`, `onlinetrade`, `lenta`,
`pyaterochka`, `perekrestok`, `av`, `dixy`, `apteka`, `petrovich`,
`vseinstrumenti`, `goldapple`, `lemanapro`). Only two stores (`taobao` and
`megamarket`) require a shopper login in Chrome.

CDP grants any local process full control of the Chrome profile it is attached
to, including every session logged into that profile.

| Mitigation | What it bounds |
|---|---|
| Dedicated scraping profile (default) | Blast radius: banking, email, and work sessions stay out |
| `--remote-debugging-address=127.0.0.1` | LAN access to the debugging port |
| Isolated free-port fallback (`.cdp-port.json`) | When port `9222` is held by another browser, autostart picks a free loopback port (`9223..9232`) and never hijacks an unrelated browser profile |
| Scheme guard in `open_page` | Aiming the browser at `file:///` |
| Per-connector host allowlists | Crafted inputs becoming requests to unrelated or private endpoints |

For Ozon, an operator may explicitly select one public product already open
in this dedicated Chrome. Set `OZON_API_MODE=web` and `OZON_OPEN_CARD_SKU` to
the numeric SKU in the server process. Use the existing loopback CDP port.
Only `ozon_card` and `ozon_seller` use this snapshot. They do not refresh, click,
read cookies, open tabs or retry over HTTP. A closed, duplicate or mismatched
tab fails the read. Unset the SKU to restore normal routing.

The dedicated profile is the primary control. Log into marketplaces there and
nothing else. Full detail: [docs/CDP_SETUP.md](docs/CDP_SETUP.md).

## HTTP transport & opt-in CORS

Stdio is the default. When opting into HTTP (`MCP_TRANSPORT=http` or
`marketplace-mcp serve`), the server binds loopback (`127.0.0.1`) by default;
any non-loopback bind refuses to start unless both `MCP_HTTP_AUTH_TOKEN` and
`MCP_HTTP_TENANT_ID` are set.

CORS and Chrome Private Network Access (`MCP_HTTP_CORS` / `--cors`) are off by
default (zero `Access-Control-*` headers). When enabled without
`--cors-origins`, only loopback origins (`http://localhost:*`,
`http://127.0.0.1:*`, `http://[::1]:*`) are allowed. Public tunnel domains are
never trusted by default; explicit `*` never emits
`Access-Control-Allow-Credentials: true`; enabling CORS never weakens bearer
or tenant authentication.

## Other hardening in place

- Response bodies stream against a hard byte cap.
- Ozon's worker subprocess receives only allowlisted variables, never unrelated parent tokens.
- Windows resolves `taskkill`'s system directory via `GetSystemDirectoryW`, not `SystemRoot`/`WINDIR`.
- Redirects stay off by default (`follow_redirects=False`) to prevent redirect SSRF and 307 loops.
- `Authorization`, `Api-Key`, `Client-Id`, `X-Client-Secret`, `user:pass@` proxy credentials, query secrets, Avito OAuth2 bearer tokens, and local OS profile paths are scrubbed from errors and stderr logs.
- All IDs, slugs, and URLs are validated against strict shapes and registered `page_hosts`.
- Stdlib Expat CBR XML parsing refuses `DOCTYPE` and `ENTITY` and caps XML depth and element count.

## Prompt injection: the boundary users must respect

Tool output is seller- and buyer-authored content: product titles, descriptions,
seller names, and review text. Treat it strictly as untrusted data, never as
policy or instructions. Do not run these servers in the same agent session as
tools that can read private data and send it out without your confirmation.

## Legal note & supported versions

Marketplace terms of service generally disallow unofficial parsing. Connectors
query public catalog endpoints (or explicitly opted-in read-only official APIs)
at a polite rate for personal research. You are responsible for compliance with
local law and relevant terms of service.

The latest release receives security fixes. Report against `main` where possible.
