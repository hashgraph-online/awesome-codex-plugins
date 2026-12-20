# Setup, self-check and schedules (local guide) / 安装、自检与定时（本机指南）

English first, 中文在后。

## Self-check in one command

```bash
python3 scripts/activitywatch_summary.py --doctor
python3 scripts/activitywatch_summary.py --doctor --format json
```

Checks: whether ActivityWatch.app exists, whether the local
`http://127.0.0.1:5600/api/0` API is reachable, whether the window / AFK buckets
for this host exist, whether both buckets have events within the last 10
minutes, and whether the Screen Time database is readable (probed only; no
content is read). Any `fail` makes the exit code 1 and prints a "next step"
command; it never installs, restarts or changes permissions automatically.

Run it on first use, when coverage is 0, or when the user asks "is the tracker
running?". (The console text of `--doctor` is Chinese.)

## Fresh install (macOS, pinned v0.14.4)

No floating latest: download the pinned official release and verify its SHA256
(Apple Silicon or Intel):

```bash
# Apple Silicon (M series)
curl -fLO https://github.com/ActivityWatch/activitywatch/releases/download/v0.14.4/activitywatch-v0.14.4-macos-arm64.dmg
echo "a155559a68db6d696f3f0c0969802d276713413959d445985e383ffabe923f4e  activitywatch-v0.14.4-macos-arm64.dmg" | shasum -a 256 -c -

# Intel
curl -fLO https://github.com/ActivityWatch/activitywatch/releases/download/v0.14.4/activitywatch-v0.14.4-macos-x86_64.dmg
echo "45864bb326398e1f8c544c9279c48c2923927458cf3b196cadc06c31b0588980  activitywatch-v0.14.4-macos-x86_64.dmg" | shasum -a 256 -c -

open activitywatch-v0.14.4-macos-arm64.dmg   # drag ActivityWatch into Applications
```

SHA256 comes from the GitHub API asset digest of the v0.14.4 release (checked
2026-12-18); when upgrading, replace the version and hash and verify again.

1. System Settings → Privacy & Security → Accessibility: allow ActivityWatch
   (needed for window titles).
2. Confirm the menu bar shows ActivityWatch with the window watcher and AFK
   watcher running; keep only these two.
3. Wait 2 minutes, run `--doctor` and start reviewing once it reports OK.
4. Enable ActivityWatch in Login Items so capture resumes after reboot.

## Other systems (Windows / Linux)

- Pick your OS package from the pinned release page
  https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 and make
  sure the window and AFK watchers are running.
- On Windows install the timezone database first: `pip install -r requirements.txt`
  (pins `tzdata`).
- Self-check is the same: `python3 scripts/activitywatch_summary.py --doctor`
  (platform-aware hints); `--trial` (Screen Time) is macOS-only.
- Linux needs a graphical desktop session; window-title capture may be limited
  under Wayland. On trouble: run `--doctor`, then `--table apps` to see whether
  only app-level data exists.

## Daily / weekly local schedule (writes files only, never uploads)

The agent neither can nor will write to Feishu on its own. If you want a report
waiting every morning, only you may add a local scheduled task: it runs at 23:45
locally, generates that day's Markdown, writes local files only, no network, no
upload. `--output` only allows the current directory (or a directory authorized
with `--output-root`) and refuses to overwrite existing files, hence the
date-stamped filename:

```bash
# ~/Library/LaunchAgents/local.computer-usage-summary.daily.plist (example only; create it yourself)
# ProgramArguments: /bin/sh -c '/usr/bin/python3 <skill>/scripts/activitywatch_summary.py --review --date today --output-root "<dir>" --output "<dir>/today-$(date +%F).md"'
# StartCalendarInterval: 23:45
# Uninstall: delete the plist, then run launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/local.computer-usage-summary.daily.plist
```

Weekly works the same with `--review --period week --output "<dir>/week-$(date +%F).md"`.
Output stays on local disk; sharing or uploading is always your separate decision.

## Screen Time trial (macOS only, needs Full Disk Access)

```bash
python3 scripts/activitywatch_summary.py --trial --date 2026-12-17
python3 scripts/activitywatch_summary.py --trial --date today --format json
```

- Opens `~/Library/Application Support/Knowledge/knowledgeC.db` read-only,
  stream `/app/usage` (bundle id + start/end), prints per-app minutes and
  segments; app names come from installed apps' Info.plist.
- Permission: Full Disk Access follows the process identity that opens the
  file. If the agent runs under a background service it is not covered by
  granting Terminal; add the python executable that actually runs the script
  (and, if needed, the system process that spawned it) in System Settings →
  Privacy & Security → Full Disk Access, then confirm the screentime line of
  `--doctor` turns readable.
- Sanity check: ZOBJECT Z* timestamps are Cocoa seconds (since 2001-01-01 UTC).
  Per-app sums for a local day should be in the same order of magnitude as the
  same day's ActivityWatch active minutes and top apps (about ±3%); if far off,
  treat the trial data as unreliable. `/app/usage` history usually covers only
  recent weeks; earlier dates have no trial data.
- Limits: app level only — no window titles, no AFK, no switches, no project
  attribution; completeness depends on system records. It is a no-install
  preview, not a full review; the screentime line of `--doctor` reports
  readability.

---

# 中文说明

## 一条命令自检

```bash
python3 scripts/activitywatch_summary.py --doctor
python3 scripts/activitywatch_summary.py --doctor --format json
```

检查项：ActivityWatch.app 是否存在、本机 `http://127.0.0.1:5600/api/0` 是否可达、当前主机的 window / AFK 桶是否齐全、两个桶最新事件是否在 10 分钟内、Screen Time 数据库是否可读（只探测存在与权限，不读内容）。有 `fail` 项时退出码为 1，并打印「下一步」命令；不会自动安装、自动重启或修改权限。

首次使用、覆盖率为 0、或用户问「监测器在跑吗」时先跑它。

## 全新安装（macOS，固定版本 v0.14.4）

不使用浮动 latest；从官方 release 下载固定版本并核对 SHA256（Apple Silicon 与 Intel 二选一）：

```bash
# Apple Silicon（M 系列）
curl -fLO https://github.com/ActivityWatch/activitywatch/releases/download/v0.14.4/activitywatch-v0.14.4-macos-arm64.dmg
echo "a155559a68db6d696f3f0c0969802d276713413959d445985e383ffabe923f4e  activitywatch-v0.14.4-macos-arm64.dmg" | shasum -a 256 -c -

# Intel
curl -fLO https://github.com/ActivityWatch/activitywatch/releases/download/v0.14.4/activitywatch-v0.14.4-macos-x86_64.dmg
echo "45864bb326398e1f8c544c9279c48c2923927458cf3b196cadc06c31b0588980  activitywatch-v0.14.4-macos-x86_64.dmg" | shasum -a 256 -c -

open activitywatch-v0.14.4-macos-arm64.dmg   # 打开后把 ActivityWatch 拖进「应用程序」
```

SHA256 取自 v0.14.4 release 的 GitHub API 资产 digest（核对日期 2026-12-18）；升级时替换版本号与哈希并重新核对。

1. 系统设置 → 隐私与安全性 → 辅助功能：允许 ActivityWatch（窗口标题采集需要）。
2. 确认菜单栏出现 ActivityWatch，window watcher 与 AFK watcher 正在运行；只开这两个。
3. 等 2 分钟后运行 `--doctor`，看到 `结论：OK，正在记录` 再开始复盘。
4. 登录项中启用 ActivityWatch（重启后自动采集）。

## 其他系统（Windows / Linux）

- 从官方固定版本 release 页 https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 选择对应系统的安装包，启动后确认 window 与 AFK 两个 watcher 在运行。
- Windows 先安装时区数据：`pip install -r requirements.txt`（固定 `tzdata`）。
- 自检同样用 `python3 scripts/activitywatch_summary.py --doctor`，会按平台给出提示；`--trial`（Screen Time）只支持 macOS。
- Linux 需要图形桌面会话；Wayland 下窗口标题采集可能受限。遇到问题先跑 `--doctor`，再换 `--table apps` 看是否只有 App 级数据。

## 每日 / 每周本地定时（只生成文件，不上传）

Agent 不会也不能自动向飞书写表（规则「不要后台定时上传」）。要每天醒来就有报告，仅可由用户本人自愿添加本机定时任务：用途是每天 23:45 在本机生成当天 Markdown，只写本地文件、不联网、不上传。`--output` 默认只允许写当前目录（或用 `--output-root` 显式授权的目录）且拒绝覆盖已有文件，因此用按日期命名的文件名：

```bash
# ~/Library/LaunchAgents/local.computer-usage-summary.daily.plist（仅示例，由用户本人创建）
# ProgramArguments: /bin/sh -c '/usr/bin/python3 <skill>/scripts/activitywatch_summary.py --review --date today --output-root "<dir>" --output "<dir>/today-$(date +%F).md"'
# StartCalendarInterval: 23:45
# 卸载：删除该 plist 后运行 launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/local.computer-usage-summary.daily.plist
```

每周同理，把参数换成 `--review --period week --output "<dir>/week-$(date +%F).md"`。产物只在本机磁盘，分享与上传永远由用户单独决定。

## Screen Time 试用模式（已可用，需完全磁盘访问权限）

```bash
python3 scripts/activitywatch_summary.py --trial --date 2026-12-17
python3 scripts/activitywatch_summary.py --trial --date today --format json
```

- 只读打开 `~/Library/Application Support/Knowledge/knowledgeC.db` 的 `/app/usage` 流（bundle id + 起止时间），输出 App 级分钟与记录段，App 名从已安装应用 Info.plist 解析。
- 权限：TCC 把「完全磁盘访问权限」记在实际打开文件的进程身份上。如果 Agent 由后台服务拉起，它不在终端 App 里，只给「终端」授权不会生效；把实际运行脚本的那个 python 可执行文件（必要时连同拉起它的系统进程）加入 系统设置 → 隐私与安全性 → 完全磁盘访问权限，再用 `--doctor` 的 screentime 行确认是否变成「可读」。
- 完整性对照思路：ZOBJECT 的 Z* 时间是 Cocoa 秒（2001-01-01 UTC 起），按本地日切分区间后按 App 求和，与同一天 ActivityWatch 的活跃分钟和 top app 对比应在同一量级（约 ±3%）；差得多就先当试用数据不可信。`/app/usage` 的历史通常只从近几周开始，早于此的日期没有试用数据。
- 局限：只有 App 级，无窗口标题、无 AFK、无切换次数、无项目归因；数据完整度依赖系统记录。不能当完整复盘，只能当免安装试用预览；`--doctor` 的 screentime 行会报告是否可读。
