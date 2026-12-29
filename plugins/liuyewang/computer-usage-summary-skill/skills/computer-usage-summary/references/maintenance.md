# Maintaining this skill locally

The repository root contains the skill at `skills/computer-usage-summary/` (often symlinked into a client's skills directory, e.g. `~/.codex/skills/computer-usage-summary`). Private config lives at `~/.config/computer-usage-summary/` (`months.json`, `projects.json`, `feishu.json`). Keep real workbook links, term lists and credentials out of the repo.

## Checks before claiming done

- Run the suite from the repo root with the system interpreter: `python3 -m unittest discover -s tests` (pytest is not installed system-wide). Also run `python3 scripts/activitywatch_summary.py --review --date YYYY-MM-DD --format json | python3 scripts/feishu.py draft` and eyeball the 11-column rows.
- Every ledger change alters `rows_for()` output and therefore the Feishu preview confirm hash. Regenerate all day previews after the code change; never reuse a confirm token produced before it.
- Never run `git add`, `git commit`, `git push`, or any other repository write on the user's behalf unless the user explicitly asks for it in the current conversation; when asked, stage only the named files, show the diff, and report the resulting commit and sync state.
- The effective working span must subtract consecutive breaks >2400 s (≥40 min) before computing the active share; a raw first-to-last span puts overnight sleep in the denominator (same day reads 36% raw vs 88% effective).
- Period review titles: `cutoff` is the exclusive next-day midnight, so a full-range label must subtract one day (12-07..12-13 must not print 12-14) and only a mid-day cutoff adds 「（截至 HH:MM）」. Dogfood all four: `--review --period week|last-week|month|last-month` after touching periods.py.
- `--history` markdown uses short local timestamps (YYYY-MM-DD HH:MM); JSON keeps full ISO with offset. Do not print raw ISO+microseconds in human text.
- Feishu writes need `python3 scripts/feishu.py status` = enabled and a valid user identity (`lark-cli --profile <p> auth status` → `identities.user.tokenStatus: valid`). Token lifetime is short; when expired, start the device flow (see the feishu-lark-cli skill) rather than retrying the upload.

## Review config keys (`projects.json` / `--config`)

- Known keys: `timezone`, `project_terms`, `project_aliases`, `matter_summary`, `browser_topics`, `orca_tasks`, `deny_apps`, `deny_domains`. `review._policy()` raises a Chinese `配置里有未知字段：…` error listing the extra keys; `--doctor` reports the same before a review runs.
- A new key must be popped before `_policy()` in **both** `review.build_review` and `keywords.history` (history re-reads the config and calls `_policy`). Missing the second one breaks `--history --keyword` for any user whose config contains the new key.
- `matter_summary` is boolean-checked and opt-in. It adds `matter` (≤30 chars) and `matter_seconds` per block, derived locally from sanitized titles; never send raw titles through. Anything stored in `matter` must pass `ledger.label()`: allowed characters are `[\w\u4e00-\u9fff ()（）\-、·]`, the first char must be a letter/CJK/underscore, and the value must not start with `=+-@`, otherwise `rows_for()` raises "Use short plain project labels…". Strip leading parentheses/bullets in the gist generator.
- `matter` should be dropped for hidden (`[已隐藏]`), URL-like (`[URL omitted]`), generic page titles (新标签页, 登录, 简单问答, 小程序, 全局, 询问, 账号信息) and pure app names; otherwise the 事项 column degrades into noise. Two-character gists are dropped except the whitelist 热榜 (see `test_matter_gist_filters_noise`); never hard-code project names in shipped code. A project prefix (`项目：事项`) is added only when exactly one project matched the block — with two matched projects the prefix would misattribute the gist.

## 自检命令（`--doctor`）

- 实现在 `summary_core/doctor.py`，`cli.main()` 在日期/配置解析之前分流（`if args.doctor:`），不进入 `--review` 分支；默认 markdown，`--format json` 机器可读，任何 `fail` 项退出码 1。显示时区取私人配置 `timezone`（回退系统时区），不要写死系统时区。
- 新鲜度判定按秒比较（age > 600 s 即 fail），但渲染文案是分钟：`{age / 60:.1f} 分钟前`。把秒数直接填进「分钟前」不会让断言挂（fail 判定用的是秒），所以测试必须直接断言渲染出来的字符串（如 `0.7 分钟前`）。
- `tests/test_doctor.py` mock `doctor._get`、`doctor.platform.system`、`os.path.isdir`、`os.path.exists`、`os.access` 来隔离环境；`NOW` 由 `FRESH` 时间戳 +40 s 推出，不要写死 epoch。
- 新增检查项必须同时给出可执行的下一步命令（安装 / 启动 / 辅助功能授权 / 重启监测器），并保持只读：不自动安装、不自动重启、不改权限；Screen Time 数据库只做 `os.path.exists` + `os.access` 探测，绝不打开。

## Orca task attribution (1.6.0)

- `summary_core/orca.py` owns the optional read-only local task store: `parse_config` validates `orca_tasks` (`enabled` bool, `db` path expanded with `expanduser`, optional `show_tasks` bool default false), the sqlite URI is `file:<quoted abspath>?mode=ro` plus `PRAGMA query_only=ON`, and only `SELECT coalesce(task_title, display_name), created_at, completed_at FROM tasks` is read. Skip rows with a null `completed_at`, `end <= start` or unparseable timestamps; `created_at` is UTC text (`%Y-%m-%d %H:%M:%S`), `completed_at` goes through `intervals.parse_time`. Any sqlite error becomes `OrcaUnavailable` → `review.build_review` appends a Chinese `health_warnings` line and falls back to v1.5.0 title attribution (never raises). `day_tasks(path, start, end, safe)` returns the day's task log for the opt-in `show_tasks` report section (completed tasks overlapping the day plus tasks created that day without `completed_at`; `New messages` and empty titles skipped; `_safe` sanitizes titles); `review.build_review` stores it as `orca_tasks` and `render_review` prints `## Orca 任务`.
- Task→project mapping reuses `keywords.patterns(terms, safe)` on `normalize_title(title)`; the reserved bucket label `Orca（数字CEO）` is excluded from hits, and only a unique one-project hit maps (`0`/multi → `None`). Task titles must never be returned, logged or written into ledger/JSON/Feishu — assert with a canary in tests.
- Attribution only replaces ActivityWatch active seconds where `app.casefold() == "orca"` (`orca.foreground_spans` reuses `projects._foreground`). Inside `[created_at, completed_at]` windows: exactly one mapped project → that project; multiple projects or none → `Orca（数字CEO）` bucket. Uncovered Orca seconds (dashboard/waiting) stay in the `Orca（数字CEO）` bucket — never assigned to a project (v1.8.0; earlier versions gave them to the day's largest mapped project). `summary` keys: `total_seconds`, `covered_seconds`, `mapped_seconds`, `uncovered_seconds`, `unattributed_seconds`, `main_project`, `projects` (minutes per label incl. bucket).
- `keywords.attribute(..., orca_spans=None)`: when spans are given, Orca windows are excluded from title matching, `orca_spans` are appended to block counts, and `block["orca_seconds"]` marks Orca-attributed blocks. Bucket-labeled Orca spans stay out of `totals` (so `title_projects` / 归因覆盖 唯一匹配 never counts unattributed bucket minutes) but do fill block `匹配项目`.
- `ledger.groups` accumulates `orca_seconds`; `ledger.rows_for` marks a row `orca_row` when `orca_seconds` is non-empty and `top_app(block).casefold() == "orca"` → 判定 `任务匹配` when the block overlaps task-window seconds (`orca_covered_seconds` > 0), else `看板/等待` (checked before 标题匹配). Footer row `Orca 归因` prints 前台/任务窗内（已归项目）/看板等待不计项目/未映射任务 minutes (no `main_project` since v1.8.0); Orca rows show 事项 = dominant mapped project label (bucket excluded, falls back to `Orca`); `归因范围` appends the Orca clause when `report["orca_attribution"]` is a dict. Period JSON `days[]` carries `orca_attribution`; period markdown and Feishu week `归因范围` append the same clause only when a day has it (weekly sheet layout/rows otherwise unchanged).
- `orca_tasks` must be popped before `_policy()` in both `review.build_review` and `keywords.history`, and listed in `doctor.py`'s known-keys set. Doctor adds an `orca` check only when the config has the key: `ok` readable (+task count), `warn` unreadable (with next step), `info` when disabled.
- Tests live in `tests/test_orca.py` (temp sqlite + synthetic intervals; never use real task titles): unique mapping + waiting→bucket, parallel projects→bucket, no task coverage→bucket, no mapping→bucket, 事项=project classification, show_tasks day log, disabled old behavior, missing/changed db fallback + warning, parsing rules, config validation, doctor ok/warn.

## Screen Time trial (`--trial`)

- 实现在 `summary_core/trial.py`；`cli.main()` 在 `args.doctor` 分支之后、日期/配置解析之前分流（`if args.trial:`）。只接受 `--date YYYY-MM-DD|today`；时区先读私人配置 `timezone` 再回退系统时区。
- 数据源：`~/Library/Application Support/Knowledge/knowledgeC.db`，`sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)`；只查 `ZOBJECT` 中 `ZSTREAMNAME='/app/usage'` 的 `ZVALUESTRING, ZSTARTDATE, ZENDDATE`。Z* 时间是 Cocoa 秒（2001-01-01 UTC 起）。按本地日裁剪区间后按 App 求和；bundle id 用 `/Applications`、`/System/Applications`、`~/Applications` 的 Info.plist 映射成名字，查不到取 bundle id 最后一段。
- 数据库不可读（未授完全磁盘访问权限）必须抛带「完全磁盘访问权限」字样的 `ValueError`，不要返回空报告。
- 输出永远标注 trial 限制（仅 App 级、无窗口标题/AFK/切换/项目归因），不能和 ActivityWatch 总数相加，也不能当作完整复盘。
- `tests/test_trial.py` 用临时 sqlite 建三列 `ZOBJECT` 表（ZSTREAMNAME/ZVALUESTRING/ZSTARTDATE/ZENDDATE）、mock `trial._app_names`，验证日内裁剪、只读 `/app/usage` 流、render 保留试用说明、不可读报错。

## Test isolation

- `tests/test_review.py` `setUp` patches `pathlib.Path.home` to a temp folder. Without that, the real `~/.config/computer-usage-summary/projects.json` (timezone, project_terms, matter_summary) leaks into fixtures and privacy assertions break (e.g. a fixture title surfacing as `matter`). Any new test that may read private config needs the same isolation.
- `test_feishu.test_changed_report_or_destination` increments `patterns.switches` and expects the confirm hash to change. Keep the switch count referenced inside the ledger conclusions; dropping it makes stale-confirm protection look broken.
- When picking the second item for a conclusion, compare the gist core (`matter`, or the 事项 text without the `项目：` prefix) — otherwise the same task with a project prefix prints twice.

## Attribution tuning

- Coverage = `sum(title_projects[].foreground_seconds) / active_seconds`; the ledger prints it in the `归因覆盖` row (唯一匹配 / 未匹配) and range JSON has `title_projects` per day.
- Before adding a term, list unmatched minutes by app + title from the raw window events; terms match case-insensitively with ASCII word boundaries. Never add generic words (竞品, 公众号, 小红书) to a product project's terms — they match unrelated browsing. Platform or side lines can become their own labels when the user agrees (Upwork, Reddit 运营, 示例项目这类渠道/副线标签); a bare generic title like 「分析竞品」 stays unattributed rather than guessed into a product.
- A term the user names explicitly is evidence of user intent, not of the title: the window record only holds app + title (never conversation content), so a generic chat title (`分析竞品 - 豆包`) that repeats daily can cover a different target each day. When the user insists after that caveat, add the term as instructed, state plainly that the attribution rests on their confirmation, report the before/after minutes and the affected days, and keep the revert option open (neutral label vs product label) instead of defending the product assignment.
- Report matched and unmatched minutes together so coverage is not mistaken for full attribution.
- For "从何时开始做 X", use `--history --keyword "X"` (first_seen / first_active / first_5min_day) and corroborate with `git log --reverse` on the project folder; zero-minute hits are browsing, not work.

## Onboarding surfaces (`--welcome`)

- `summary_core/welcome.py`, dispatched in `cli.main()` after the `--doctor` and `--trial` branches and before date/config parsing (`if args.welcome:`). `tests/test_welcome.py` asserts the card keeps its key phrases (能做什么, 活动记录正常吗, an example question, 完全磁盘访问权限).
- The card is written for the person who will install the skill, not for the agent: use what the user can SAY to the assistant (「活动记录正常吗」「把 X 归到 Y 项目」), never internal `python3 scripts/…` lines; the only literal commands are the optional ActivityWatch install pointer (pinned release page `activitywatch/releases/tag/v0.14.4`). SKILL.md `## First-run onboarding / 首次使用引导` tells the agent to run `--welcome` when the user asks 怎么用 / 能干什么 / 第一次用 or right after install, then offer 2–3 suited questions and never claim unconfigured features are on.
- User-facing failure texts are Chinese with the next step: no-coverage error in `review.build_review` is 「没有可用的活动记录：先运行自检（--doctor）…」; `--trial` unreadable-database `ValueError` names 系统设置 → 隐私与安全性 → 完全磁盘访问权限 (not just the permission name); `--doctor` OK conclusion ends with 「现在说『总结今天』就能开始」 and a failed run adds a line to come back with 「活动记录正常吗」. `test_doctor` asserts `any(line.startswith("- 下一步：") ...)` rather than the last line — keep at least one such line.
- Attribution corrections: when the user says 「把 X 归到 Y 项目」, add the exact token to the private `projects.json` `project_terms` (never repo or SKILL.md), re-run that day's `--review --json` and report before/after matched minutes (SKILL.md `### User corrections to attribution / 归因纠偏`). After any `project_terms` edit, diff each day's `title_projects` before vs after and refresh every day whose numbers moved — do not pick days by grepping ledger rows for the keyword: a day whose block's top title is something else shows no such 事项 row yet its 项目归因 / 归因覆盖 lines still change.

## Browser rows (topic in 事项) and private phrase mapping (1.1.0 → 1.2.0)

- `browser_topics` lives only in the private `~/.config/computer-usage-summary/projects.json` (it can also be supplied via `--config` for tests). Schema: `[{"phrases":["a","b"],"label":"短主题","example":"可选示例标题"}]`; all `phrases` must occur case-insensitively in the normalized title; first match wins; `example` is documentation only. Never put real mappings/examples into the repo, tests or package — use synthetic strings in tests.
- Precedence: private mapping first, then mechanical shortening (`matter.mechanical_topic`: normalize → strip site suffix and generic tails → split on `|｜·・_` and spaced hyphens/dashes only, never unspaced brand hyphens (`AI-Powered`, `Foo-Bar`) → longest meaningful segment after shortening → ≤30 chars (truncation only above 30 chars; never cut inside an English word), preserve original case). Skip any segment that shortens to generic filler words only (`powered`/`ai`/`app`/`home`…); if all segments are filler, fall back to the whole title truncated. `matter.is_fragment` is the single predicate; `ledger._topic`/`_matter` also drop legacy filler-only topics/matters from 事项 and 复盘结论. Generic/unsafe titles return `''` from `matter.browser_topic`, and `ledger.rows_for` falls back to `网页浏览` so the 事项 cell is never blank.
- 事项上限固定 30 字（`matter.MAX_TOPIC` = `matter.MAX_MATTER` = 30）：中文只在超过 30 字时截断（13–29 字的真实事项不得再被 12 字上限截短），英文仍按词边界；白名单/泛词/PRIVATE 敏感词过滤不可放宽。隐私口径统一为「分析与输出都在本机完成，不上传任何服务器、无遥测、无第三方请求；唯一的联网是本机 127.0.0.1 的 ActivityWatch API，以及你本人开启后 lark-cli 写入你预览确认的飞书表；表内包含清洗后的标题摘要（≤30 字）、主应用名、派生活动标签与项目标签；含网址/令牌/登录等敏感词的标题显示为 [已隐藏]；原始窗口标题与完整 URL 不原样导出」；不要再写「窗口标题和 URL 仍不上表」「数据不出电脑」等旧口径。
- Browser rows (internal activity type `网页浏览`) never write 判定=`主题`: 事项=topic, 证据=`前台活跃 HH:MM:SS`. `keywords.attribute_topics` runs after `matter.annotate` and resets each browsing block's `projects`/`title_seconds` from its topic only (never from raw browser titles). `keywords.match_topic` attributes when one project wins: `project_terms` regex hit, project label overlap (casefold substring either way, len ≥2), or a mapping label naming the project; tied top scores count as ambiguous and stay unattributed. Matched rows write 判定=`标题匹配`, fill 匹配项目, and add `topic_seconds` to `title_projects`; unmatched rows write 判定=`事项已识别` (or `—` when the topic fell back to `网页浏览`) with blank 匹配项目. `ledger.groups()` keeps `topic_projects` separately so mixed-category merged groups never leak non-browser project matches into a browser row. Non-browser rows keep the old 判定/matter logic byte-for-byte; `desc()`/`block_core()` use the topic for browser blocks.
- Ledger 9th column `应用`: `analytics.activity_patterns` emits `app_seconds` per ≤30-minute block; `ledger.groups()` sums app seconds across merged blocks and `rows_for()` picks the highest (name tie-break), falling back to `top_apps[0]` only when `app_seconds` is absent (legacy snapshots). Internal activity type (`kind_of` / `TYPES`) still drives 事项/判定/证据; never relabel this column back to 活动类型. Feishu preview/upload uses the same `HEADERS` and `rows_for()` so the 11-column contract stays in sync.
- Project attribution for non-browser rows still runs `attribute()` once over all visible windows (so non-browser blocks keep identical `projects`/`title_seconds`/证据), then overwrites `title_projects` with a second `attribute(..., blocks=[], ...)` over non-browsing windows only, then merges `attribute_topics` rows. Never filter the first call — that changes non-browser 判定/证据/匹配项目 (caught by diffing a 12-18 replay against the old preview: 8 non-browser rows drifted before the fix, 0 after).
- Ledger bottom always appends a `归因范围` row (`非网页浏览行按标题匹配；网页浏览行「事项」命中项目名或关键词时计入对应项目，未命中不计`); period markdown appends the same scope note after 项目归因. JSON `title_projects` includes attributed browser rows.
- `browser_topics` must be popped before `_policy()` in `review.build_review` and `keywords.history`, and listed in `doctor.py`'s known-keys set; `doctor` validates it with `matter.parse_topics`. Invalid entries raise a Chinese ValueError naming the bad field.
- Tests: `test_browser_row_uses_topic_and_excludes_project_attribution`, `test_browser_topic_matches_project_name_or_term_else_unattributed`, `test_match_topic_name_term_and_ambiguity`, `test_browser_topic_fallback_never_empty_and_config_rejected` and the unit cases in `tests/test_review.py` (synthetic titles only). Replay check: `--review --date 2026-12-18` → 7 browser rows (1 标题匹配, 6 事项已识别), no `主题` value anywhere, browser-matched project added to 项目归因, 归因范围 present.
- Never split a browser title on an unspaced hyphen or accept a shortened topic that is only generic filler words (`powered`/`ai`/`app`/`home`…): skip that segment, keep original case, and fall back to the whole title truncated only when every segment is filler. Regression tests: `test_browser_topic_mechanical_mapping_and_fallback` (long-tail brand fixture), `test_ledger_ignores_generic_topic_fragment`.
- Screen Time trial permissions: Full Disk Access follows the process identity that opens the file. An agent launched by a background service is not covered by granting 「终端」/iTerm; add the python executable that actually runs the script (and, if needed, the system process that spawned it) to 完全磁盘访问权限, then confirm with `--doctor`'s screentime line. Steps and probe results are in [setup.md](setup.md).

## Period titles, i18n and SkillHub packaging

- Period review markdown title: `data["cutoff"]` is the exclusive next-day 00:00 for a completed range — subtract one day for the inclusive end date (otherwise `last-week` prints the following Monday); when the range includes today, print `YYYY-MM-DD（截至 HH:MM）` instead of a raw ISO timestamp.
- Keyword history markdown shortens timestamps to `stamp[:16].replace("T", " ")`; JSON keeps the full ISO stamps for machines.
- i18n: reply in the user's language; `--welcome --lang en` serves the English card (default zh); SkillHub README is English first then 中文 (SkillHub requires a Chinese body); `manifest.displayName` stays Chinese (SkillHub N3) while `code` is an English slug and `agents/openai.yaml` display_name is English.
- `references/skillhub.md` mirrors manifest metadata + README verbatim; `tests/test_skillhub_manifest.py` guards manifest fields, every `runEvents.key` marker in SKILL.md, all four references and no private paths/links in the record. A version under review is locked — later edits ship as a new version with `changelog`; README itself can still be updated during review via `skillhubUpdateReadme`.

## Ledger basis (判定) rule

- `标题匹配` requires project-matched title seconds to cover at least 20% of the block's active seconds (`sum(title_seconds)/block.seconds >= 0.2`). A block with a weak match (<20%) is marked `项目待确认` even when a project label is present, because otherwise a 0.4-minute match over 30 minutes reads like a confirmed attribution. Blocks with no project but a matter gist are `事项已识别`; everything else is `项目待确认`.
- On real data this reclassified about 24% of ledger rows (19/80 over 12-14..12-17) from `标题匹配` to `项目待确认`.
- 结论 1 与明日建议按单个 block 时长排名（`ledger.groups` kept blocks），不是把同一 事项 跨 block 合计：12-18 的「查找本地 daily-computer」单块 34 分钟排第一，跨块合计 131 分钟。用户问「为什么不是合计」时说明这是单时段口径，不要说成 bug；若真要改成按事项合计，需同步 `ranked`、`desc()`、明日建议与测试。

## Suggestions and observation order

- The first 明日建议 must reuse the ledger's ranking (`ledger.groups` kept blocks, sorted by seconds then earliest start) so it names the same top 事项 as 结论 1; picking `max(blocks, active_seconds)` diverged on ties (12-16 said 检查出海教程更新 in the ledger but 火山方舟 in the suggestion).
- 专注观察 category lines must be sorted by seconds descending; `category_totals` is insertion-ordered.

## Weak-match wording

- A weak project match (<20% share) must not prefix 事项 with `项目：` either: 12-17 had `示例项目：样片对接与排期（示例） | 项目待确认` (0.8 min of 13). The prefix is only added when `basis == "标题匹配"` (or `project_share(block) >= 0.2` in `desc()`), so 判定 and 事项 never contradict each other. Do not name a local helper `share` inside `rows_for` — a float variable of the same name is used later for the span share.

## Error message language

- Runtime errors that a Chinese user can hit through conversation (no coverage, future date, unreadable Screen Time) must be Chinese with the next step; keep argparse misuse messages (`--end is required with --start`, mutually exclusive flags) in English — they are developer-facing.

## Dogfood loop (iteration procedure)

When asked to keep optimizing without further prompting, cycle: pick a user-visible flow (`--welcome`, `--doctor`, `--trial`, `--review` day / week / last-week / month / last-month, `--history`, `feishu.py draft`, error paths), run it on real data, read the printed output the way a user would, and fix self-contradictions before adding features. Each fix: edit code/docs → run the suite → append one imperative rule here. Commit or push only when the user explicitly asks for it in the current conversation (see the rule above); the loop itself never writes git state. The loop ends when the printed text no longer contradicts itself or says the wrong thing, not when tests pass.

- 备注 column: `连续活跃` when span − active < 1 min, else `含约 N 分钟间歇`; never print one static phrase on every row.
- `区间要点` in period markdown: top project with share of active, peak/low day **excluding today** when today is unfinished (say so), untracked total when ≥30 min, missing days list. `data["cutoff"]` is exclusive, so today = `cutoff[:10]`.
- Clock edge: a working span ending at next-day midnight prints `24:00`, never `00:00`.
- Markdown renders category labels in Chinese via `ledger.TYPES` (`AI 工具`, `网页浏览`…); JSON `focus` / `category_totals` keys stay English codes for machines.
- After editing `periods.py`, run all four period modes and read the first line; after editing `ledger.py`, print 3–4 real rows and look for a 判定 that disagrees with its 事项 or 匹配项目.
- A concurrent agent may edit the same repo/SKILL.md: re-read the file before patching, and let a failed exact-string patch stop you instead of forcing it.

## Period & review markdown shape

- 区间复盘 markdown 在项目归因后输出 `## 区间要点`（最投入项目占已归因比例 + 归因覆盖 + 单日最高/最低、今天未结束不参与比较 + 未覆盖与缺记录日期）。
- 每日复盘账单前固定输出 `## 时间账单与复盘` 标题与空行，再贴 ledger markdown。

## Ledger span minutes

- 时长（分钟）must be `max(1, ceil((end-start).seconds/60))`, never floor of the minute-truncated clock labels: flooring produced 97/368 rows where 活跃（分钟）> 时长（分钟）(e.g. 时长 28, 活跃 28.64). Ceil guarantees 活跃 ≤ 时长 because active seconds never exceed the span. 备注 gap check reuses the same span.

## Path, privacy and packaging guardrails (SkillHub review-driven)

- No telemetry or phone-home script may ship in the package: no analytics, counters, update pings or third-party endpoints. The only network activity is the local ActivityWatch API (127.0.0.1) and, when the user enables it, lark-cli writing the user's Feishu sheet. Manifest/README/SKILL privacy statements must always match the code that ships.
- `--output` must go through `summary_core/output.py` (`write_output`): default authorized root is the current directory, extra roots only via `--output-root DIR`; parent must exist, symlinks are resolved, an existing file or symlink at the target is refused, and the final open uses mode `"x"`. cli, doctor, trial and welcome must all use this helper (no bare `open(..., "w")` on user paths).
- `--project` paths must resolve inside `--project-root DIR` directories (default: current directory) before any `git -C` or file read; `projects.collect_projects(..., roots=...)` enforces it. Tests that pass temp folders must also pass `--project-root`.
- Install instructions must be pinned and verifiable: setup.md gives ActivityWatch v0.14.4 dmg URLs with SHA256; feishu.md gives `npm install -g @larksuite/cli@1.0.101` plus `lark-cli config init` / `auth login` / `auth status`. Do not reintroduce unpinned package-manager installs (Homebrew casks or "download latest" links) in setup.md, the welcome card, doctor hints, or the README.
- Shipped docs must never tell the agent to commit, push, or write git state on its own; commits only when the user explicitly asks in the current conversation.
- Before re-submitting after a rejection: grep the package for author home paths, machine-specific process names, private workbook URLs, unpinned package-manager install commands and telemetry hostnames; run `tests/test_skillhub_manifest.py` (it enforces the same list); run tests; bump manifest.version and fill manifest.changelog.

## Orca worker identity (1.9.0)

- `orca.worker_log(path, start, end, terms, safe, show_titles=False)` reads `dispatch_contexts` (task_id, status, failure_count) and `worker_dispatches.start_options` JSON (`agent`, `launch.effective/requested.agent|model`, `worktree`) plus optional `worker_dock_facts.model`; when `dispatch_contexts`/`worker_dispatches` are missing it returns `None` so the `## AI 协作（Orca）` section disappears (older Orca builds). `--doctor` reports `含执行者信息` or `无执行者表` on the `orca` check.
- Project resolution order: unique non-bucket `project_terms` hit in the worktree path (`_worktree_path` strips `id:…::` / `path:`; skips `current`, `new-child`, `id:`/`folder:`), then unique hit in the task title, else `未映射`; `project_source` records `worktree` / `title` / `none`.
- Wall seconds are per-task durations clipped to the day and may overlap: always report `coverage_seconds` and `peak_parallel`, never present `wall_seconds` as worked time. Open tasks (`completed_at` empty, created inside the day) count as `open` with zero wall seconds. `active_overlap_seconds` / `away_seconds` intersect worker spans with ActivityWatch active/away intervals.
- Titles stay local: `orca_workers.tasks[].title` is filled only when `orca_tasks.show_tasks` is true; the Feishu sheet never receives worker rows. `spec` and `result` are never SELECTed.
- Tests: `test_worker_log_reports_agents_models_and_projects` (agent/model fallback, worktree-first project, peak parallel, markdown lines), plus range roll-up in `periods` (covered by existing weekly tests).

## Codex session log (1.10.0)

- `codex.thread_log(state_db, history_db, start, end, terms, safe, show_titles)` reads `threads` + `thread_turns` (read-only `mode=ro`), aggregates turns per thread (epoch-second timestamps), clips to the local day and computes wall = sum of turn durations, coverage = union of turn intervals, `peak_parallel` from turn intervals. A thread open all day therefore does not count as a full day of work.
- Exclusions: `source` containing `guardian` or title `Guardian review` → `excluded.guardian`; other `subagent` sources → `excluded.subagent`; cwd under `/orca/` / `/.orca/` or Orca worker titles → `excluded.orca` (already counted in Orca 协作, avoids double counting). They never enter the per-project numbers.
- Statuses: `thread_turns.status` is `completed` / `failed` / `interrupted` / `inProgress`; failed beats open beats completed for the thread status; `interrupted` is counted separately.
- Project fallback: when no `project_terms` hit matches the cwd, Codex's own `projects`/`project_roots` are consulted (longest root prefix; loose name match to a configured label, else the Codex project name, `project_source=codex_project`), then the title.
- Privacy: only `id`, `title`, `cwd`, `source` and the four turn columns are read; titles appear in JSON only with `codex_tasks.show_tasks: true`; cwd paths never enter the output (project labels only); missing history DB → section skipped, `--doctor` warns.
- Tests: `tests/test_codex.py` (config validation + history discovery, summary/exclusions/statuses, title gating, full review JSON + markdown).
