"""First-run onboarding card: what this skill does, how to start, what to ask (zh / en)."""

import sys

TEXT = """电脑使用复盘 · 上手卡片

能做什么
- 总结今天 / 本周 / 本月：主要时间投入、活跃占比、长离开时段、明天优先事项
- 按项目看投入：用窗口标题里的关键词归到你的项目（可配词表）
- 隐私：活动数据只在本机处理；飞书写表可选，且每次都要你确认

第一次用，按这个顺序
1. 先问一句：「活动记录正常吗」——我会检查采集和权限，告诉你缺什么、怎么补
2. 还没装 ActivityWatch？用官方固定版本 v0.14.4 安装包（按系统选择 dmg/exe/zip）：
   https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4
   macOS 安装步骤（含 SHA256 校验）见 references/setup.md；启动后允许「辅助功能」权限
3. 可以开始了，直接问：
   「总结一下我今天做了什么」
   「帮我生成本周的电脑使用复盘」
   「看看这个月我的时间都花在哪些项目上」
   「我是从什么时候开始做 X 的？」

想更准（可选）
- 项目词表：告诉我「把 X 归到 Y 项目」，我会帮你记进配置
- 飞书日报：说「写到飞书表」，先给你看预览、你确认了才写
- 不想装 ActivityWatch（仅 macOS）：说「先用系统屏幕使用时间试试」，
  需要给运行 AI 客户端的程序开「完全磁盘访问权限」，结果是 App 级粗版

卡住了 / 结果不对
- 采集异常：说「活动记录正常吗」
- 结果不对：直接说哪里不对（例如「把 X 归到 Y 项目」），我会修正或重新生成
"""


def render():
    return TEXT


def run(args):
    text = run_card(getattr(args, "lang", None) or "zh")
    output = getattr(args, "output", None)
    if output:
        from .output import write_output

        try:
            write_output(output, text, getattr(args, "output_root", None))
        except (OSError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
    else:
        print(text, end="")
    return 0


TEXT_EN = """Computer Usage Summary · Quick start

What it does
- Daily / weekly / monthly reviews: main time investment, active share, long breaks, tomorrow's priority
- Project attribution: your own keyword terms map window titles to your projects
- Privacy: everything is processed on this machine; Feishu export is optional and asks you to confirm each write

First time? Follow this order
1. Ask: "is activity tracking working?" — I check capture and permissions and tell you what is missing
2. No ActivityWatch yet? Install the pinned v0.14.4 release:
   https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4
   (macOS dmg steps with SHA256 check: references/setup.md). Allow the Accessibility prompt on first launch
3. Then just ask:
   "Summarize what I did today"
   "Give me a weekly review of my computer usage"
   "How did I spend my time on projects this month?"
   "When did I start working on X?"

Optional
- Project terms: say "book X under project Y" and I will add it to your config
- Feishu daily sheet: say "write it to Feishu" — preview first, write only after you confirm
- No ActivityWatch (macOS only): say "try System Screen Time first" — needs Full Disk Access; app-level minutes only

Stuck or wrong result
- Tracking issue: say "is activity tracking working?"
- Wrong result: say what is wrong (e.g. "book X under Y"), I will fix or regenerate it
"""


def run_card(lang="zh"):
    return TEXT_EN if str(lang).lower().startswith("en") else TEXT
