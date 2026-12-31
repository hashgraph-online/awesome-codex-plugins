# User-only setup

Installation, watcher start or restart, login persistence and each OS permission require separate explicit confirmation and manual action by the user. Never install, start services or change permissions for them.

安装、启动或重启监测器、开机自启、每项权限都须单独确认并由用户本人操作。安装可能立即采集窗口标题及离开时间。不接受采集就停止。助手不得启动服务或更改权限。

Use python3 scripts/activitywatch_summary.py --doctor for read-only checks. Installation may immediately capture titles and idle time. The user may choose https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 and verify the installer locally. Historical macOS SHA256 values from the 2026-12-18 release check follow.

- a155559a68db6d696f3f0c0969802d276713413959d445985e383ffabe923f4e  activitywatch-v0.14.4-macos-arm64.dmg
- 45864bb326398e1f8c544c9279c48c2923927458cf3b196cadc06c31b0588980  activitywatch-v0.14.4-macos-x86_64.dmg

Only window and AFK watchers are needed. Screen Time trial is optional, macOS only, app totals only. Full Disk Access is broad. Prefer supplied totals.
