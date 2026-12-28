# 生财 SkillHub 发布说明（与线上同步）

本文件是写入生财 SkillHub 的描述与 README 的源码留档。线上内容与这里不一致时，以「同步步骤」为准补齐。

## 包信息

- packageId：`skl_computer-usage-summary`
- code：`computer-usage-summary`
- 页面：https://scys.com/skillhub/skills/skl_computer-usage-summary
- 展示名：**电脑使用复盘**
- 版本与变更：只以本目录 `manifest.json` 的 `version`/`changelog` 与仓库 `docs/CHANGELOG.md` 为准；本文件不记录平台审核状态。
- v1.5.0 已包含：feishu.py 支持周复盘页（默认关闭、逐次确认）：自动识别 `--review --start … --end … --format json` 区间 JSON（有 days 且无顶层 date）；页名只允许同月「12月16-22」或跨月「12月29-1月4」（同时保留日期页名），同周已有页（含补零/重复月份写法）立即停止（Date/week sheet already exists）；版式为 A1 起宽 8 格：r0 周复盘｜起止～止｜截至｜截止、r1 周汇总（活跃/离开/未覆盖/日均，离开与未覆盖由 days 求和）、r2 主要应用 top5、r3 项目归因（标题匹配分钟，全列）、r4 归因覆盖、r5 归因范围、r6 备注（缺记录天数）、r8 每日汇总 7 列表头（日期/活跃/离开/未覆盖/主分类/切换次数/头号项目）、r9 起每日一行（主分类中文名、头号项目取 project_seconds 最大，无则无明确项目）；preview 返回 sheet/preview/confirm，upload 仍走 confirm 并逐格回读一致；目标月份按 start 取 months.json，开关与启用核对沿用日页；days[].ledger/证据/原始标题/URL 不上表。v1.4.0 已包含：事项上限放宽到 30 字（MAX_TOPIC / MAX_MATTER = 30；中文只在超过 30 字时截断，英文仍按词边界；白名单/泛词/敏感词过滤保留）；隐私口径统一为「分析与输出都在本机完成，不上传任何服务器、无遥测、无第三方请求；唯一的联网是本机 127.0.0.1 的 ActivityWatch API，以及你本人开启后 lark-cli 写入你预览确认的飞书表；表内包含清洗后的标题摘要（≤30 字）、主应用名、派生活动标签与项目标签；含网址/令牌/登录等敏感词的标题显示为 [已隐藏]；原始窗口标题与完整 URL 不原样导出」。v1.3.0 已包含：时间账单第 9 列「活动类型」改为「应用」，每行显示该时段前台秒数最高的应用名（合并多块按各应用累计秒数取最高；patterns.blocks 新增 app_seconds）；内部活动类型判定（kind_of / 网页浏览行事项、判定、证据）不变；飞书预览/表头/回读仍 11 列，主应用名写入工作表，窗口标题和 URL 仍不上表。v1.2.0：网页浏览行去掉判定「主题」——事项仍是精简标签页标题（机械精简 + 私人 browser_topics 映射）；精简主题唯一命中某项目（项目名重叠 / project_terms 关键词 / 映射 label 命中）时判定=标题匹配、匹配项目填该项目并按其标题活跃秒数计入项目归因；未命中时匹配项目留空、不计归因，判定写「事项已识别」（主题回退「网页浏览」时写「—」）；非网页浏览行不变，表尾与区间复盘的「归因范围」说明同步更新。v1.1.1：事项精简规则修正（不按无空格连字符切开品牌词、保留大小写、跳过只剩通用泛词 `powered/ai/app/home` 等的结果、全部泛词时回退整串截断，复盘结论忽略残片）。v1.1.0 基础：网页浏览行事项=精简标签页标题 ≤12 字、私人 browser_topics 映射优先、证据用前台活跃。v1.0.1 基础：英文优先双语元数据与 `--welcome --lang en`、`--doctor`、`--trial`、账单判定 20% 阈值、ceil 分钟、区间要点、单日 JSON 11 列 `ledger`、中文错误文案。下一版发版时更新本行与 changelog。
- 元数据源：技能目录根级 `manifest.json`（本文件与它保持一致）
- 标签 / 专题：未选

## 简介（manifest.description）

电脑使用复盘：读取本机屏幕活动，生成每日/每周时间账单与复盘建议（仅本机分析与输出、无遥测；仅你确认后才由 lark-cli 写入飞书表）。English: Computer Usage Summary — local daily & weekly activity reviews.

## 示例问法（examplePrompts）

- 总结一下我今天都做了什么
- 帮我生成本周的电脑使用复盘
- 看看这个月我的时间都花在哪些项目上
- 我是从什么时候开始做小红书的？
- 检查一下活动记录现在是否正常

## 能帮你做什么（itCanHelpYou）

- 每天看清时间花在哪、值不值得
- 把低效时段和明天的优先事项写清楚
- 分析与输出都在本机、窗口标题自动清洗；飞书表需你每次确认才写入

## 运行上报（runEvents）

- `doctor_checked` · 完成环境自检：运行 `--doctor` 并得到自检结论后上报
- `review_generated` · 生成复盘报告：用 `--review` 生成单日、区间或项目复盘并返回报告后上报
- `feishu_uploaded` · 写入飞书表：`feishu.py upload` 完成并回读校验通过后上报

## README 正文（与线上一致，仅中文）

# 电脑使用复盘（Computer Usage Summary）

## 装完立刻能做什么

**装好、说一句「总结一下我今天做了什么」→ 拿到今天的 11 列时间账单 + 3 条复盘结论。**

![电脑使用复盘：2026-12-18 真实运行节选，应用名与项目名已脱敏](https://search01.shengcaiyoushu.com/skillhub/readme/u225977/skl_computer-usage-summary/744cc14493bd475aad1df80026d1405d.png)

三步出门：
1. 装 ActivityWatch v0.14.4（免费开源），只开 window 和 AFK 两个 watcher；
2. 跑一次自检：`python3 scripts/activitywatch_summary.py --doctor`，看到「结论：OK，正在记录」；
3. 对 Agent 说「总结一下我今天做了什么」。

产出长这样（真实运行、已脱敏）：

| 时段 | 事项 | 时长（分钟） | 判定 | 证据 | 活跃（分钟） | 切换次数 | 匹配项目 | 应用 | 数据来源 | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 09:18–09:26 | 样片对接与排期（示例） | 8 | 标题匹配 | 前台活跃 00:07:54 | 7.90 | 10 | 示例项目 | 浏览器 | ActivityWatch | 连续活跃 |
| 10:40–11:10 | 三款小游戏上线与宣传 | 30 | 事项已识别 | 前台活跃 00:30:00 | 30.00 | 24 |  | 飞书 | ActivityWatch | 连续活跃 |

数据只在本机（ActivityWatch → 本地脚本，127.0.0.1）；只有你本人确认时才写入你的飞书表。

**可选 Orca 任务归因**：本机有 Orca 时，配置 `orca_tasks`（只读 `orchestration.db`）可把 Orca 前台时间按任务窗口归到项目；`show_tasks: true` 时每日复盘多一段按时间排序的「Orca 任务」清单（时段｜状态｜标题），Orca 行的「事项」写归到的项目（示例项目等），看板/等待时间不摊给项目。还能读每个任务的执行者（agent / model / worktree）：每日复盘多一段「AI 协作（Orca）」——派活数、成功/失败、墙钟与覆盖、峰值并行、按执行者、按项目（项目优先按 worktree 路径归类），以及「你 vs AI」重叠分钟。另有可选 **Codex 会话统计**（`codex_tasks`，只读 `~/.codex/state_5.sqlite` 与 `thread_history`）：每日复盘多一段「AI 协作（Codex）」（会话/轮次、按项目（cwd 路径 → Codex 项目表 → 标题）、失败/中断），已自动排除计入 Orca 的会话、Guardian 复核和子代理，不读 prompt 或正文。任务标题只进本地报告，不上飞书表。

### 适合谁

- 每天在电脑前工作、想搞清楚「时间到底花在哪」的人：自由职业者、独立开发者、做内容或副业的人
- 想按项目 / 业务线看投入产出，而不只是看「用了哪个 App」的人
- 在意隐私、不希望活动数据上传云端的人

**不适合**：只想不安装任何采集工具就要完整复盘的人（文末有免安装的试用方案，但只有 App 级分钟）；需要跨设备合并统计的人。

### 实际产出示例（来自真实运行，已脱敏）

每日复盘给你一张 11 列的时间账单：

| 时段 | 事项 | 时长（分钟） | 判定 | 证据 | 活跃（分钟） | 切换次数 | 匹配项目 | 应用 | 数据来源 | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 09:18–09:26 | 样片对接与排期（示例） | 8 | 标题匹配 | 前台活跃 00:07:54 | 7.90 | 10 | 示例项目 | 浏览器 | ActivityWatch | 连续活跃 |
| 10:40–11:10 | 三款小游戏上线与宣传 | 30 | 事项已识别 | 前台活跃 00:30:00 | 30.00 | 24 |  | 飞书 | ActivityWatch | 连续活跃 |

账单后面自动跟着：

- **复盘结论 3 条**：今天主要时间投入是什么；有效在岗跨度里活跃占比、最长连续段、白天 ≥40 分钟的离开段；明天优先做什么
- **低效提示**：只列白天 ≥40 分钟的离开或未记录段；切换次数单独一行并注明「切换不等于低效」
- **次日改进计划**：绑定同一份证据，不是模板句
- **项目归因**：按你配置的关键词把分钟数归到项目（同时显示未匹配分钟）
- 周报 / 月报：按天汇总、缺记录天数、项目轨迹

### 使用前准备

1. **安装 ActivityWatch**（免费开源，本地记录前台窗口与是否离开）：推荐 v0.14.4（0.14.x 各版本均可，本机 v0.14.0b2 通过 `--doctor`），到官方 release 页 https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 下载对应系统安装包（macOS 选 activitywatch-v0.14.4-macos-arm64.dmg 或 x86_64.dmg，步骤与 SHA256 校验见 references/setup.md）；启动后确认 window 和 AFK 两个 watcher 在运行。只开这两个即可，不需要浏览器扩展或云同步。
2. **跑一次自检**：`python3 scripts/activitywatch_summary.py --doctor`，看到「结论：OK，正在记录」再开始复盘；未通过时会直接给出下一步命令（安装、启动、辅助功能授权）。
3. **可选：项目关键词** 写在 `~/.config/computer-usage-summary/projects.json`，用来把窗口标题里的词归到你的项目。
4. **可选：飞书日报导出** 默认关闭，需要飞书账号和外部 CLI lark-cli（安装、初始化与登录见 references/feishu.md），且只有你本人开启后才会写表。
5. **可选：免安装试用（macOS）** 用系统「屏幕使用时间」的记录给一个 App 级预览，需要在 系统设置 → 隐私与安全性 → 完全磁盘访问权限 里给运行 AI 客户端的进程授权。

### 推荐使用流程

1. 直接问：「总结一下我今天做了什么」「生成本周复盘」「看看这个月的时间花在哪些项目上」
2. 想做项目追踪：「这个月我在项目 A 上花了多少时间」
3. 想写进飞书：先看预览，确认后再写入一张日期页或周页（不会覆盖已有表页）
4. 怀疑没在记录时：「活动记录正常吗」——会跑自检告诉你哪里不对

### 已知局限

- 只统计 ActivityWatch 运行时段；未记录时间单独列出，不会当成摸鱼
- 记录的是前台窗口，不是后台标签页；不能识别两个同名窗口
- 「事项」由本地规则从窗口标题提炼（≤30 字），不调用外部模型；隐藏、网址类或过于宽泛的标题会被丢弃
- 项目归因靠关键词匹配，覆盖不完整（实测某月约 46%），未匹配分钟会同时展示，不建议当作 100% 准确；Orca 归因需自配 `orca_tasks` 与 `project_terms` 关键词
- 飞书表不会自动定时写入，每次都需要你确认（可以一次确认一批日期）
- 不读取浏览器历史、聊天记录；疑似含密码 / 链接的标题显示为 [已隐藏] 或 [URL omitted]
- 免安装试用模式仅支持 macOS 且只有 App 级数据；主体脚本跨平台，但安装引导按 macOS 写

### 隐私

分析与输出都在本机完成，不上传任何服务器、无遥测、无第三方请求；唯一的联网是本机 127.0.0.1 的 ActivityWatch API，以及你本人开启后 lark-cli 写入你预览确认的飞书表；表内包含清洗后的标题摘要（≤30 字）、主应用名、派生活动标签与项目标签；含网址/令牌/登录等敏感词的标题显示为 [已隐藏]；原始窗口标题与完整 URL 不原样导出。可用配置屏蔽指定应用或域名（deny_apps / deny_domains）。

## 同步步骤

- 改 README：先 `skillhubGetReadme(packageId=skl_computer-usage-summary)` 读现状 → 改本文档 → `skillhubUpdateReadme(packageId, contentJson)`，`contentJson` 是 Lark Blocks 根数组 JSON 字符串：`[{"block_type":5002,"sc_markdown":{"content":"<本文档 README 部分>"}}]`
- 审核中的版本已锁定。后续本地改动（--welcome、doctor 配置校验等）等 1.0.0 审核结束后发新版：更新 `manifest.json` 的 version + changelog，重新打包上传，`skillhubPublishUploadUrl → PUT zip → skillhubPublish(uploadKey, sha256, confirm=false) → 展示预览 → skillhubPublish(code, version, confirm=true)`
- 流程与驳回点以 `https://scys.com/skillhub/llms/skillhub-create-guide.md`、`skillhub-readme-guide.md`、`skillhub-review-standard.md` 为准
- 本文档只放公开说明；私人项目词、真实活动数据、飞书链接、凭据一律不进
