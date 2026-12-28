# Optional Feishu daily export / 可选的飞书日报扩展

English first, 中文在后。

## Overview

Off by default. Daily, weekly and monthly reviews and project origin lookups
never call Feishu. Asking for a summary inside Feishu only asks for a reply; it
does not authorize writing to a sheet. Readers of an existing workbook will see
new date or week tabs. Turning the extension off does not delete tabs already
written or revoke previously granted Feishu permissions.

Analysis and output happen on your machine: nothing is uploaded to any server,
there is no telemetry and no third-party request. The only network calls are
the local 127.0.0.1 ActivityWatch API and, only after you enable it, lark-cli
writing the Feishu sheet you previewed and confirmed. The sheet contains the
cleaned title summary (≤30 characters), dominant app name, and derived
activity and project labels; titles with URLs, tokens or login words display as
[已隐藏]; raw window titles and full URLs are never exported verbatim.

## Prerequisite: lark-cli (external CLI)

Feishu export reuses the locally logged-in lark-cli (Feishu's official open-source
CLI, https://github.com/larksuite/cli). It is not needed while the extension is
off.

1. Install the pinned version (Node ≥16): `npm install -g @larksuite/cli@1.0.101`
2. Initialize a self-built app's credentials (the app needs spreadsheet
   read/write and cloud-doc permissions in the Feishu Open Platform):
   `lark-cli config init --app-id <YOUR_APP_ID> --app-secret-stdin --brand feishu`
   Enter the app secret via stdin when prompted; never write the secret to a
   file or chat.
3. Device-flow login and identity check:
   `lark-cli auth login --profile <PROFILE> --domain sheets`, then
   `lark-cli auth status --profile <PROFILE>` should show a valid user identity.
4. See `lark-cli --help` / `lark-cli sheets --help` for commands and flags. This
   skill only calls its sheets commands; the profile and workbook target come
   from private config.

Keep the private JSON config outside the repository (an existing monthly config
can be reused). Never commit configs, real workbook links or credentials. Replace
all example names and links:

```json
{"months":{"2026-01":{"lark_profile":"example","workbook_url":"https://example.feishu.cn/sheets/Example123","sheet_name_format":"auto"}}}
```

## The user enables or disables it

Run from the skill directory. Only the user may run `enable` in an interactive
terminal and type YES after reading the notice. The assistant must not type it
for the user, edit the switch file, or bypass the extension to write sheets.

```bash
python3 scripts/feishu.py status
python3 scripts/feishu.py enable --config "$HOME/.config/computer-usage-summary/months.json"
python3 scripts/feishu.py disable
```

The switch is per OS user and shared by assistants running as that user. Enabling
only stores the config path, file digest and a random value in
`~/.config/computer-usage-summary/feishu.json`. Re-enable after changing the
month or target config. Stops when the current month has no target. `auto` picks
Chinese or ISO date tab names from existing tabs; `cn` or `iso` can be forced.

## Per-write confirmation

1. After the user explicitly asks to upload one day's report, verify the date,
   account, workbook and visibility. Only accept this skill's single-day
   `--review --format json` (or, for one week tab, this skill's
   `--review --start YYYY-MM-DD --end YYYY-MM-DD --format json`; it is
   auto-detected by `days` without a top-level `date`). Pass the same in-memory
   snapshot via stdin to the two commands below. Save to disk only when the
   user explicitly asks; an already authorized private snapshot may be reused
   via input redirection.
2. `python3 scripts/feishu.py preview` reads workbook metadata without writing.
   Show the user the target, the tab and the full preview: an 11-column rich
   table with date, time ledger, each row's dominant foreground app,
   configured project labels and matched minutes, daily stats, three
   evidence-backed conclusions, long-gap tips and next-day plan; a week tab
   previews the short 8-column weekly summary instead. Project labels
   and app names may be sensitive: flag them and get fresh confirmation each
   time. Each time row writes its dominant foreground app name, and the sheet
   contains the cleaned title summary (≤30 characters), dominant app name, and
   derived activity and project labels; titles with URLs, tokens, login prompts
   or other sensitive words display as [已隐藏]; raw window titles and full URLs
   are never exported verbatim. Sessions, commit content and imported free text
   never go to the sheet. The preview must show the full 事项 column for
   confirmation.
3. Wait for explicit confirmation of this preview, then pass the returned confirm
   value to `python3 scripts/feishu.py upload --confirm VALUE`. The token binds
   content and target; it is not user consent. Re-preview when content changes,
   after re-enabling, or when the target changes. Never upload on a schedule.
4. Only add a new date tab or week tab: no overwrite, append or delete. Stop if
   a tab for that date or week already exists (`Date sheet already exists` /
   `Date/week sheet already exists`). Success means the same identity read
   back the rows verbatim. When spot-checking a written tab with `lark-cli sheets
   +table-get`, pass `--no-header`: without it the first row is treated as the
   table header and output starts at row 2, so a header row written by the script
   looks missing. On partial success, timeout or read-back mismatch,
   inspect the actual workbook first and never auto-retry. Backfill across days
   needs confirmation per day; each week tab needs its own preview confirmation.
5. Rewriting an existing date tab is allowed only after the user picks it in an
   explicit option, via the outer flow: first
   `lark-cli --profile PROFILE --as user sheets +sheet-delete --url URL --sheet-name '12月5' --dry-run`
   to verify the target, then `--yes` to delete and `+workbook-info` to confirm
   the tab is gone, then re-preview → confirm → upload as in steps 2–3;
   `feishu.py` itself never deletes or overwrites.
6. The confirm value hashes state, profile, url and the whole sheet including
   rows; any change to skill code (ledger text, gist rules) or private config
   invalidates old confirm values — preview again and get fresh confirmation.
7. Today's tab: uploading before the day ends freezes it at generation time
   (header shows 「截止 HH:MM」); completing the day later requires the delete +
   rewrite flow of step 5. Unless the user explicitly wants a partial day, wait
   until the day is over. If the request arrives in the last minutes before local
   midnight, sleep past midnight instead of asking (compute the seconds to
   midnight and loop foreground `sleep` in ≤600 s chunks), then run
   `--review --date <that day>`: its cutoff is the full day, so no partial tab or
   delete+rewrite is needed and the reply names the reviewed date. For a written
   partial day, state the cutoff time in the
   reply and offer “refresh today after you finish” as the next step.

Feishu is off by default. Only the user may enable it interactively. Never treat a summary, a configured workbook, or past consent as permission to upload. Preview the exact daily or weekly projection and destination and obtain fresh approval before each write. Never use a fallback writer.

## Weekly tab rules / 周页规则

- A week tab is built only from this skill's range JSON
  (`--review --start YYYY-MM-DD --end YYYY-MM-DD --format json`, detected by
  `days` without a top-level `date`). No other range format or hand-edited
  input is accepted.
- Tab name is the covered week only: same month `12月16-22`, across months
  `12月29-1月4` (date tab names remain allowed; nothing else). Stop when a tab
  for the same week already exists, in padded or repeated-month spelling; no
  overwrite, append or delete — rewrite only via the outer delete flow of step 5.
- Layout starts at A1 with 8 cells wide: r0 周复盘 | start～end | 截至 | cutoff;
  r1 周汇总 | 活跃 | 离开 | 未覆盖 | 日均 (away and uncovered are summed from
  `days[]`); r2 主要应用 (top 5 from `apps`); r3 项目归因（标题匹配分钟）(all
  matched projects); r4 归因覆盖 | 已归因 X（占活跃 N%）；最投入项目 Y;
  r5 归因范围; r6 备注 | 未覆盖=未记录，不算摸鱼；缺记录 N 天; r8 每日汇总 |
  日期 | 活跃 | 离开 | 未覆盖 | 主分类 | 切换次数 | 头号项目; r9.. one row per
  day (focus as its Chinese label, top project = max of `project_seconds`, or
  无明确项目 when none; a day without coverage shows 无监测覆盖).
- Same preview → confirm → upload and verbatim cell read-back as a date tab.
  The month destination is looked up from the start date's month in
  `months.json`. `days[].ledger`, evidence, raw titles and URLs are never
  written to the tab.

## Monthly targets and backfill

- Default private config: `~/.config/computer-usage-summary/months.json`. Add only
  verified months, identities and workbooks; never copy last month's link as a
  new target. Content changes require the user to re-enable. Sheet1 is an
  independent summary: never select or modify it. Only create new date or week tabs.
- If a profile lives in an isolated config directory (e.g. the host sets a
  separate config-root environment variable for lark-cli), login, status,
  preview and upload must run with that same environment variable. Check the app
  and user identity with `lark-cli auth status --profile PROFILE` first. If the
  profile is missing, check the environment first; never switch default accounts
  or recreate it automatically.
- Before planned writes the user runs
  `lark-cli auth login --profile PROFILE --domain sheets` themselves, with
  PROFILE from that month's lark_profile. Confirm the real account and
  permissions. Authorization and preview confirmation are not interchangeable.
- Batch **local** drafts with
  `python3 scripts/activitywatch_summary.py --review --start YYYY-MM-DD --end YYYY-MM-DD --format json`
  and inspect each `days[].ledger`. Same-format offline check for one day:
  `python3 scripts/activitywatch_summary.py --review --date YYYY-MM-DD --format json | python3 scripts/feishu.py draft`
  — needs no switch and makes no Feishu network call.
- Real backfill regenerates each day's single-day JSON, previews that same input,
  then uploads after explicit confirmation of the current preview. Skip existing
  date tabs; inspect any uncertain receipt first. No scheduled tasks, loops or
  legacy writers may batch-write.
- When asked to upload a range (e.g. 本周每一天/每一天的复盘), inventory the
  workbook first: run
  `lark-cli --profile PROFILE --as user sheets +workbook-info --url URL` and
  parse `data.sheets[].sheet_name`; for date tabs already present, confirm they
  have content read-only with
  `+table-get --url URL --sheet-name '12月14' --range A1:K40` (count non-empty
  rows). Reply with a present/missing map before any preview. Existing full-day
  tabs are skipped, never overwritten or appended; only missing completed days
  go through preview → confirmation → upload. If the only missing day is today
  and the day is not over, do not run preview or write a partial tab — report
  the cutoff/active time and offer waiting until day end or an explicit
  partial-day request.
- For batches keep each day's `{sheet: {file, confirm}}` in a private temp file
  and ask the user for one confirmation; each upload still receives that same
  day's JSON. Any code or config change after preview invalidates all confirms.
- Single-day preview+upload (write plus read-back) takes about 15–30 seconds, so
  a dozen days exceed the 600-second foreground limit: run the batch in a
  background process with a log file and wait on it; never re-run after a
  timeout (already written tabs stop a re-run with “Date sheet already exists”).
- When the user explicitly authorizes rewriting several days and waives per-day
  confirmation, still run preview and upload with confirm tokens but do not stop
  for confirmation: ① `+sheet-delete --dry-run` then `--yes` for each target tab
  and confirm with `+workbook-info` that the date tabs are gone; ② regenerate
  each day's `--review --format json` with the current code; ③ preview each day
  and record confirm values in a private file; ④ upload day by day, every receipt
  must be `verified: true`; ⑤ finally list tabs with `+workbook-info` and spot
  check the header and conclusion area via `+table-get`. Any ledger code or
  config change mid-way restarts from ②.
- Before promising a write or running preview, check
  `python3 scripts/feishu.py status`: if `disabled`, stop, hand the enable
  command to the user verbatim, do not preview, ask for confirmation or edit the
  switch file; same when `lark-cli auth status` shows an empty user identity or
  `ok=false` — the user first completes the device-flow authorization.

---

# 中文说明

## 概述

默认关闭。普通日报、周报、月报和项目追溯都不调用飞书。飞书对话里的“总结今日”只要求回复，不代表同意写表。使用现有工作簿的读者会看到新表页。关闭扩展不会删除已写入的表页或撤销飞书账号的原有权限。

分析与输出都在本机完成，不上传任何服务器、无遥测、无第三方请求；唯一的联网是本机 127.0.0.1 的 ActivityWatch API，以及你本人开启后 lark-cli 写入你预览确认的飞书表；表内包含清洗后的标题摘要（≤30 字）、主应用名、派生活动标签与项目标签；含网址/令牌/登录等敏感词的标题显示为 [已隐藏]；原始窗口标题与完整 URL 不原样导出。

## 准备：lark-cli（外部 CLI）

飞书写表复用本机已登录的 lark-cli（飞书官方开源 CLI，仓库 https://github.com/larksuite/cli）。扩展默认关闭，不用飞书时不需要它。

1. 安装固定版本（Node ≥16）：`npm install -g @larksuite/cli@1.0.101`
2. 初始化自建应用凭据（应用需在飞书开放平台开通电子表格读写与云文档权限）：
   `lark-cli config init --app-id <你的飞书应用 app_id> --app-secret-stdin --brand feishu`
   按提示从 stdin 输入 app secret；不要把 secret 写进文件或聊天。
3. 设备流登录并核对身份：`lark-cli auth login --profile <PROFILE> --domain sheets`，再运行 `lark-cli auth status --profile <PROFILE>` 看到 user 身份有效。
4. 命令与参数以 `lark-cli --help` / `lark-cli sheets --help` 为准；本 Skill 只调用其 sheets 相关命令，profile 与工作簿目标来自私人配置。

同时先确认本机已有 lark-cli、已登录的用户身份和对应工作簿的读写权限。使用仓库外的私人 JSON 配置，可沿用旧的按月配置。不要把配置、真实表格链接或凭据提交到代码库。示例中的名称和链接均需替换。

```json
{"months":{"2026-01":{"lark_profile":"example","workbook_url":"https://example.feishu.cn/sheets/Example123","sheet_name_format":"auto"}}}
```

## 用户本人开启或关闭

从本 Skill 目录运行下列命令。仅用户本人可以运行 enable，在交互终端阅读说明并输入 YES。助手不得代为输入、修改开关文件或绕过扩展写表。

```bash
python3 scripts/feishu.py status
python3 scripts/feishu.py enable --config "$HOME/.config/computer-usage-summary/months.json"
python3 scripts/feishu.py disable
```

开关按本机操作系统用户生效，使用同一用户的不同助手共享。开启仅在 ~/.config/computer-usage-summary/feishu.json 记录配置路径、文件摘要和随机值。更改月份或目标配置后需要重新开启。缺少当月目标时停止。auto 根据已有页选择中文或 ISO 日期，也允许指定 cn 或 iso。

## 每次写入单独确认

1. 用户明确提出上传某天的日报后，核对日期、账号、工作簿和可见范围。只接受本 Skill 的单日 `--review --format json`（或写一张周页时接受本 Skill 的 `--review --start YYYY-MM-DD --end YYYY-MM-DD --format json`，按「有 days 且无顶层 date」自动识别）。使用同一份内存快照分别通过 stdin 传给下方两条命令。只有用户明确要求保存时才落盘。已有经授权的私人快照可以通过输入重定向使用。
2. `python3 scripts/feishu.py preview` 读取工作簿元数据，不写入。向用户展示目标、表页和完整预览。内容为 11 列富表，包含日期、时间账单、应用（每行前台秒数最高的主应用）、配置的项目标签与匹配分钟、当日统计、三条带证据结论、低效提示和次日计划。项目标签与应用名可能敏感，须明确提示并逐次确认。主应用名会写入工作表；表内包含清洗后的标题摘要（≤30 字）、主应用名、派生活动标签与项目标签；含网址/令牌/登录等敏感词的标题显示为 [已隐藏]；原始窗口标题与完整 URL 不原样导出；会话、提交内容和导入的自由文本不上表。事项列须在预览中完整展示并一并确认。
3. 等用户明确确认这一次预览，再将返回的 confirm 值传给 `python3 scripts/feishu.py upload --confirm VALUE`。确认值校验内容和目标，不能代替用户同意。内容变化、关闭后重新开启或目标变化时重新预览。不要后台定时上传。
4. 只新增当天表页或周页，不覆盖、不追加、不删除。已有同日期页或同周页时停止（`Date sheet already exists` / `Date/week sheet already exists`）。成功以同一身份逐行回读一致为准。用 `lark-cli sheets +table-get` 抽查已写入页时加 `--no-header`：不加会把首行当表头吞掉、输出从第 2 行起，脚本写的表头会看起来缺失。部分成功、超时或读回失败时先核对实际工作簿，不自动重试。跨日补录按天分别确认；每张周页同样单独预览确认。
5. 重写已有日期页只能由用户在明确选项里选定后走外层：先用 `lark-cli --profile PROFILE --as user sheets +sheet-delete --url URL --sheet-name '12月5' --dry-run` 核对目标，再带 `--yes` 删除并用 `+workbook-info` 确认该页已不存在，然后按第 2–3 步重新 preview → 确认 → upload；`feishu.py` 本身永远不删、不覆盖。
6. confirm 值是 state、profile、url 与含 rows 的整张 sheet 的哈希；改动 skill 代码（例如账单文案、事项规则）或私人配置后旧 confirm 全部失效，必须重新 preview 并让用户确认新预览。
7. 当天页：当天还没结束就上传会冻结在生成时刻（表头带「截止 HH:MM」），之后补全天只能走第 5 步删页重写；除非用户明确要部分日，等当天结束再写。请求落在本地午夜前几分钟时，直接睡到过零点再跑（用 `date -j -f` 算秒数，前台 `sleep` 每段 ≤600 秒循环），`--review --date <那天>` 的截止就是完整一天，不必写部分日或删页重写，回复里写明复盘的是哪一天。已写入的部分日要在回复里说明截止时刻，并给出「收工后刷新今天」的下一步。

## 周页规则

- 周页只接受本 Skill 的区间 JSON（`--review --start YYYY-MM-DD --end YYYY-MM-DD --format json`，按「有 days 且无顶层 date」自动识别）；不接受其他区间格式或手工改写输入。
- 页名只取覆盖到的周范围：同月「12月16-22」、跨月「12月29-1月4」（同时保留日期页名 12月16 / 2026-12-16，其他名称一律拒绝）。同周已有页（含补零或重复月份写法）立即停止，不覆盖、不追加、不删除；重写只走第 5 步的外层删页流程。
- 版式从 A1 起、宽 8 格：r0 周复盘 | 起始～结束 | 截至 | 截止时刻；r1 周汇总 | 活跃 | 离开 | 未覆盖 | 日均（离开、未覆盖由 days[] 求和）；r2 主要应用（apps 前 5）；r3 项目归因（标题匹配分钟）（全部命中项目）；r4 归因覆盖 | 已归因 X（占活跃 N%）；最投入项目 Y；r5 归因范围；r6 备注 | 未覆盖=未记录，不算摸鱼；缺记录 N 天；r8 每日汇总 | 日期 | 活跃 | 离开 | 未覆盖 | 主分类 | 切换次数 | 头号项目；r9 起每天一行（主分类写中文名，头号项目取当天 project_seconds 最大值，无则「无明确项目」，无覆盖日写「无监测覆盖」）。
- preview → confirm → upload 与逐格回读校验同日页；目标月份按 start 的月份查 months.json；days[].ledger、证据、原始标题与 URL 不上表。

## 月度目标与补录

- 私人配置默认为 `~/.config/computer-usage-summary/months.json`。每月只追加已核实的月份、身份及工作簿，不复制上月链接充当新目标。内容改变后由用户重新启用。Sheet1 为独立汇总，禁止选择或修改。只允许新建日期页或周页。
- 若 profile 位于隔离的配置目录（例如某个宿主环境为 lark-cli 单独指定了配置根环境变量），登录、查询状态、preview 和 upload 必须在同一个指定该环境变量的环境中运行。先用 `lark-cli auth status --profile PROFILE` 核对应用和用户身份。找不到 profile 时先检查环境，不切换默认账号或自动重建。
- 计划写入前，由用户本人运行 `lark-cli auth login --profile PROFILE --domain sheets` 完成授权，PROFILE 取对应月份的 lark_profile。确认实际账号和权限。若需要保留其他业务域，先核对现有范围再选择授权命令。授权与预览确认不能互相替代。
- 批量 **本地** 草稿用 `python3 scripts/activitywatch_summary.py --review --start YYYY-MM-DD --end YYYY-MM-DD --format json`，查看每个 `days[].ledger`。单日同版式离线检查可用 `python3 scripts/activitywatch_summary.py --review --date YYYY-MM-DD --format json | python3 scripts/feishu.py draft`；周页离线预览用同一区间 JSON 接 `python3 scripts/feishu.py draft`，都不开启也不联网访问飞书。
- 正式补录按天重新生成单日 JSON，同一份输入先 preview，获得当前预览的明确确认后再 upload。遇到已有表页跳过，任何不确定回执先核查。禁止以定时任务、循环或旧仓库脚本批量写入。
- 用户要求上传一段日期（如「本周每一天」「每一天的复盘」）时，先盘点工作簿再决定：跑 `lark-cli --profile PROFILE --as user sheets +workbook-info --url URL`，读 `data.sheets[].sheet_name`；已有日期页用 `+table-get --url URL --sheet-name '12月14' --range A1:K40` 只读核对非空行数。先用「已存在/缺失」清单回复，再对缺失日 preview。已有完整日页一律跳过，不覆盖不追加；只有缺失的已结束日期才走 preview → 确认 → upload。若唯一缺失的是当天且当天未结束，不跑 preview、不写部分日——报告截止时刻与活跃时长，给出「等当天结束」或「明确要求按当前截止写部分日」两个选择。
- 批量时把每天的 `{sheet: {file, confirm}}` 记在私人临时文件里，只向用户要一次确认；逐日 upload 仍喂同一份日 JSON。每天的两条固定命令：`activitywatch_summary.py --review --date $d --format json > rv-$d.json` → `feishu.py preview < rv-$d.json > pv-$d.json`（pv 里有 `sheet` / `confirm` / `preview`，`len(preview)` 是行数）。补录回复用一行一天的表（活跃 / 离开 / 未记录 / 主分类 / 切换 / 头号事项 / 归因覆盖）配「已存在 / 缺失」清单即可，不必把多天预览的每一行都贴进聊天。preview 之后如果改了 skill 代码或私人配置，旧 confirm 全部作废，重新 preview 并再次确认。
- 连续多天补录时，单日 preview+upload（写入加回读）约 15–30 秒，十几张会超过前台 600 秒上限：把整批脚本放到后台进程并落日志文件，用后台等待工具收尾，不要因为超时重跑（已写入的日期页会让重跑停在「Date sheet already exists」）。
- 用户明确授权改写多天并声明无需逐日确认时，仍按同一流程跑 preview 并用 confirm 值上传，只是不再停下来等确认：① 对每个目标日期页先 `+sheet-delete --dry-run` 核对再 `--yes` 删除，用 `+workbook-info` 确认整段日期页已不存在；② 用当前代码重新生成每天的单日 `--review --format json`；③ 逐个 preview 并把 confirm 记入私人文件；④ 逐日 upload，每个回执必须 `verified: true`；⑤ 最后 `+workbook-info` 列页签并 `+table-get` 抽查表头首行与结论区。中途改了账单代码或配置，回到 ② 重来。
- 开口承诺写表或跑 preview 之前先运行 `python3 scripts/feishu.py status`：返回 `disabled` 时停止，把 enable 命令原样交给用户本人执行，不预览、不问确认、不替用户改开关文件；`lark-cli auth status` 里 user 身份为空或 ok=false 时同理，先让用户本人完成设备流授权。
