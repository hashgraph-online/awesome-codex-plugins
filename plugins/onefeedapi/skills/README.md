# Claude Code 社媒研究技能与小红书评论分析 · Social research skills for Claude Code and RedNote comment analysis

[Download the offline skill finder · 下载离线检索器](https://github.com/onefeedapi/skills/releases/download/skill-finder-v1/choose.html) · [Inspect the source](choose.py)

Open the downloaded HTML in a browser. Search by task, review a skill and copy just its install command. The file has no analytics or auto-install. 先用以下样例试跑，不联网查询。

| Real question | Install one skill | Check with a fictional example, offline only |
|---|---|---|
| How do I timestamp a WeChat Channels transcript? 视频号转文字 | `npx skills add onefeedapi/skills --skill wechat-channels-transcript` | Convert 59800–61250 ms. The clip lasts 1.45 seconds even though it crosses a minute boundary. |
| Which Douyin Xingtu quote fits? 抖音星图报价 | `npx skills add onefeedapi/skills --skill xingtu-rate-card` | A CNY 4,000 photo offer cannot replace a 30-second video. Compare the 5,800 and 6,500 video offers against 6,000. Only the first fits. |
| Is one viral RedNote post skewing expectations? 小红书蒲公英 | `npx skills add onefeedapi/skills --skill pgy-case-median` | For 100, 120, 140 and 9,640 reads, compare a median of 130 with a mean of 2,500. |

[30 questions with individual install commands · 按问题选技能并复制单项安装命令](QUESTIONS.md)

[按任务挑选一项技能 / Choose a skill by task](FIELD-GUIDE.md) · [Dify sample workflows](https://github.com/onefeedapi/dify-plugin-onefeedapi/releases/tag/research-workflows-v1)

## Work with a saved export

Import the JSON file into n8n and run the sample first. The tutorial uses local data. Starting a separate Apify run or fetching live data can incur charges. Use the linked skill to interpret the results.

| Task / 任务 | Saved dataset | n8n JSON | Agent skill |
|---|---|---|---|
| WeChat · article IDs | [Apify](https://apify.com/onefeedapi/wechat-official-account-articles) | [Tutorial](https://github.com/onefeedapi/n8n-nodes-onefeedapi/blob/main/examples/tutorials/wechat.json) | [wechat-brief](https://github.com/onefeedapi/skills/tree/main/wechat-brief) |
| RedNote · buying questions | [Apify](https://apify.com/onefeedapi/xiaohongshu-comment-export) | [Tutorial](https://github.com/onefeedapi/n8n-nodes-onefeedapi/blob/main/examples/tutorials/rednote.json) | [comment-themes](https://github.com/onefeedapi/skills/tree/main/comment-themes) |
| Douyin · ranked topics | [Apify](https://apify.com/onefeedapi/douyin-trends) | [Tutorial](https://github.com/onefeedapi/n8n-nodes-onefeedapi/blob/main/examples/tutorials/douyin.json) | [douyin-trend-brief](https://github.com/onefeedapi/skills/tree/main/douyin-trend-brief) |
| Douyin · FAQ | Manual JSON | [Tutorial](https://github.com/onefeedapi/n8n-nodes-onefeedapi/blob/main/examples/tutorials/douyin-faq.json) | [douyin-comment-faq](https://github.com/onefeedapi/skills/tree/main/douyin-comment-faq) |

[Try a 2-minute offline task · 按场景试用](QUICKSTART.md) · [Search locally · 本地查找](find_skill.py) · [All commands](INSTALL.md)


## 按任务选择技能 · Choose a workflow

下面的离线示例无需 API Key。 Each offline check works without an API key.

- [公众号文章归档 · WeChat article archive](skills/wechat-article-archive/SKILL.md) — `npx skills add onefeedapi/skills --skill wechat-article-archive`
- [视频号转文字 · WeChat Channels transcript](skills/wechat-channels-transcript/SKILL.md) — `npx skills add onefeedapi/skills --skill wechat-channels-transcript`
- [小红书笔记搜索 · RedNote note search](skills/rednote-note-research/SKILL.md) — `npx skills add onefeedapi/skills --skill rednote-note-research`
- [星图达人报价 · Xingtu rate cards](skills/xingtu-rate-card/SKILL.md) — `npx skills add onefeedapi/skills --skill xingtu-rate-card`
- [蒲公英成本趋势 · Pugongying cost trend](skills/pgy-cost-trend/SKILL.md) — `npx skills add onefeedapi/skills --skill pgy-cost-trend`


不知道该装哪个？在项目目录运行 `npx skills add onefeedapi/skills --list` 查看完整清单。先阅读目标技能，只安装需要的一项。

Run `npx skills add onefeedapi/skills --list` in your project to browse without installing. Review the instructions before choosing one skill. [Skills.sh](https://skills.sh/onefeedapi/skills)

[视频号逐字稿剪辑单 · Check cut points offline](skills/channels-cut-sheet/SKILL.md) · `npx skills add onefeedapi/skills --skill channels-cut-sheet`

[中文教程](README.zh-CN.md) · [English guide](README.en.md)

[四个离线练习 · Four offline examples](START.md) · [71 个分项安装命令 · All 71 install commands](INSTALL.md) · [编辑工作流 · Creator Desk](https://github.com/onefeedapi/creator-desk)

## 用一条样例试装技能 · Try one skill with saved data

在项目目录运行对应命令，然后把引文发给助手。仅用样例，不联网，不需要 API Key。 · Run one command in your project, then give your assistant the quoted prompt. These examples require no API key.

### [视频号转文字 · WeChat Channels transcripts](https://github.com/onefeedapi/skills/blob/main/wechat-channels-transcript/SKILL.md)

```sh
npx skills add onefeedapi/skills --skill wechat-channels-transcript
```

> 离线处理，不发起请求。只用以下片段，单位为毫秒。1250 到 3850「先关火」，4200 到 6400「再加水」。生成带起止时间的逐字稿，保留两句之间的停顿。

> Work offline without API calls. Use saved cues in milliseconds. “Heat off” runs from 1250 to 3850 and “Add water” from 4200 to 6400. Keep both boundaries and the gap.

两句间隔 350 毫秒，不能合并时间轴。 · The gap is 350 ms. Keep the two time spans separate.

### [抖音星图达人报价 · Douyin Xingtu creator quotes](https://github.com/onefeedapi/skills/blob/main/xingtu-rate-card/SKILL.md)

```sh
npx skills add onefeedapi/skills --skill xingtu-rate-card
```

> 离线处理，不发起请求。预算 5000 元。甲报价 4500 元，另收授权费 800 元。乙按销售额收取 12%，成交额未知。哪份报价能确认在预算内？

> Work offline without API calls. My budget is CNY 5,000. Creator A asks for 4,500 plus 800 for usage rights. B asks for 12% of unknown sales. Which deal is definitely within budget?

甲合计 5300 元，超支 300 元。乙缺少成交额，无法确认。 · A exceeds the budget by CNY 300. B needs a sales figure.

### [小红书蒲公英达人案例 · RedNote Pugongying case review](https://github.com/onefeedapi/skills/blob/main/pgy-case-median/SKILL.md)

```sh
npx skills add onefeedapi/skills --skill pgy-case-median
```

> 离线处理，不发起请求。同类笔记的编号和阅读量为 A 0、B 100、B 100、C 140、D 9600、E 缺失。去重后分别计算均值和中位数，说明缺失值如何处理。

> Work offline without API calls. Note views are A 0, B 100, B 100, C 140, D 9600 and E missing. Deduplicate by ID and report mean and median with your missing-value rule.

保留零值，排除缺失，4 条有效样本的均值为 2460，中位数为 120。 · Keep zero, omit missing E and count B once. Four notes give a mean of 2,460 and a median of 120.

[71 个研究技能 · 71 research skills](https://github.com/onefeedapi/skills/blob/main/INSTALL.md) · [5 个离线编辑技能 · 5 offline editing skills](https://github.com/onefeedapi/creator-desk)

## 按需安装 · Install one skill

在项目目录选择下表中的一个技能名。安装不会发起数据查询。使用已有数据可离线分析，实时查询须另行确认费用。

Choose one skill name below and run the command in your project. Installation does not query social platforms. Use saved data offline or approve a separate budget for a live query.

```sh
npx skills add onefeedapi/skills --skill wechat-article-archive
```

| 任务 | --skill | 接口 |
|---|---|---|
| [公众号文章批量导出 Markdown 和 CSV · Archive WeChat articles to Markdown and CSV](skills/wechat-article-archive/SKILL.md) | `wechat-article-archive` | [中文](https://onefeedapi.com/zh/apis/wechat_mp/articles/export/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-article-archive) [EN](https://onefeedapi.com/apis/wechat_mp/articles/export/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-article-archive) |
| [公众号文章阅读与分享表现 · Measure WeChat article engagement](skills/wechat-article-engagement/SKILL.md) | `wechat-article-engagement` | [中文](https://onefeedapi.com/zh/apis/wechat_mp/articles/metrics/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-article-engagement) [EN](https://onefeedapi.com/apis/wechat_mp/articles/metrics/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-article-engagement) |
| [视频号评论购买咨询分类 · Identify buying questions in WeChat Channels comments](skills/wechat-channels-buying-questions/SKILL.md) | `wechat-channels-buying-questions` | [中文](https://onefeedapi.com/zh/apis/wechat_channels/videos/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-channels-buying-questions) [EN](https://onefeedapi.com/apis/wechat_channels/videos/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-channels-buying-questions) |
| [抖音账号作品清单与发布频率 · Audit a Douyin account’s posting cadence](skills/douyin-posting-cadence/SKILL.md) | `douyin-posting-cadence` | [中文](https://onefeedapi.com/zh/apis/douyin/users/videos/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-posting-cadence) [EN](https://onefeedapi.com/apis/douyin/users/videos/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-posting-cadence) |
| [抖音星图达人粉丝画像匹配 · Check Douyin Xingtu audience fit](skills/xingtu-audience-fit/SKILL.md) | `xingtu-audience-fit` | [中文](https://onefeedapi.com/zh/apis/douyin/xingtu/creators/audience/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-audience-fit) [EN](https://onefeedapi.com/apis/douyin/xingtu/creators/audience/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-audience-fit) |
| [小红书蒲公英涨粉趋势复盘 · Review RedNote creator follower growth](skills/pgy-follower-growth/SKILL.md) | `pgy-follower-growth` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/creators/followers/history/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-follower-growth) [EN](https://onefeedapi.com/apis/xiaohongshu/pgy/creators/followers/history/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-follower-growth) |
| [小红书蒲公英种草热门笔记选题 · Explore RedNote product seeding trends](skills/rednote-seeding-board/SKILL.md) | `rednote-seeding-board` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/notes/trending/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-seeding-board) [EN](https://onefeedapi.com/apis/xiaohongshu/pgy/notes/trending/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-seeding-board) |
| [抖音巨量算数关联词选题 · Separate Douyin search and content associations](skills/douyin-related-keywords/SKILL.md) | `douyin-related-keywords` | [中文](https://onefeedapi.com/zh/apis/douyin/index/keywords/related/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-related-keywords) [EN](https://onefeedapi.com/apis/douyin/index/keywords/related/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-related-keywords) |
| [B站视频评论勘误清单 · Extract correction requests from Bilibili comments](skills/bilibili-comment-errata/SKILL.md) | `bilibili-comment-errata` | [中文](https://onefeedapi.com/zh/apis/bilibili/videos/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=bilibili-comment-errata) [EN](https://onefeedapi.com/apis/bilibili/videos/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=bilibili-comment-errata) |
| [YouTube 评论字幕与语言需求 · Prioritize YouTube subtitle requests](skills/youtube-comment-localization/SKILL.md) | `youtube-comment-localization` | [中文](https://onefeedapi.com/zh/apis/youtube/videos/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=youtube-comment-localization) [EN](https://onefeedapi.com/apis/youtube/videos/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=youtube-comment-localization) |
| [微信指数热点异常日分析 · Find spikes in the WeChat Index](skills/wechat-index-spikes/SKILL.md) | `wechat-index-spikes` | [中文](https://onefeedapi.com/zh/apis/wechat/index/keywords/history/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-index-spikes) [EN](https://onefeedapi.com/apis/wechat/index/keywords/history/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-index-spikes) |
| [小红书蒲公英搜索趋势与笔记供给 · Compare RedNote search trends with publishing activity](skills/pgy-demand-trend/SKILL.md) | `pgy-demand-trend` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/keywords/history/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-demand-trend) [EN](https://onefeedapi.com/apis/xiaohongshu/pgy/keywords/history/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-demand-trend) |
| [蒲公英前后序搜索词分析 · Map RedNote searches before and after a product query](skills/pgy-search-journey/SKILL.md) | `pgy-search-journey` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/keywords/related/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-search-journey) [EN](https://onefeedapi.com/apis/xiaohongshu/pgy/keywords/related/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-search-journey) |
| [蒲公英相似达人候选清单 · Build a shortlist of similar RedNote creators](skills/pgy-creator-alternatives/SKILL.md) | `pgy-creator-alternatives` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/creators/related/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-creator-alternatives) [EN](https://onefeedapi.com/apis/xiaohongshu/pgy/creators/related/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=pgy-creator-alternatives) |
| [小红书商品分规格差评分析 · Compare RedNote product complaints by variant](skills/rednote-review-variants/SKILL.md) | `rednote-review-variants` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/shop/products/reviews/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-review-variants) [EN](https://onefeedapi.com/apis/xiaohongshu/shop/products/reviews/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-review-variants) |
| [小红书图文笔记逐图文字提取 · Extract text from RedNote note images in order](skills/rednote-image-ocr/SKILL.md) | `rednote-image-ocr` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/notes/text/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-image-ocr) [EN](https://onefeedapi.com/apis/xiaohongshu/notes/text/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-image-ocr) |
| [小红书主页置顶笔记复盘 · Audit pinned RedNote posts against recent notes](skills/rednote-pinned-audit/SKILL.md) | `rednote-pinned-audit` | [中文](https://onefeedapi.com/zh/apis/xiaohongshu/users/notes/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-pinned-audit) [EN](https://onefeedapi.com/apis/xiaohongshu/users/notes/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=rednote-pinned-audit) |
| [星图达人合作报价对比 · Compare Douyin Xingtu collaboration rate cards](skills/xingtu-rate-card/SKILL.md) | `xingtu-rate-card` | [中文](https://onefeedapi.com/zh/apis/douyin/xingtu/creators/rates/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-rate-card) [EN](https://onefeedapi.com/apis/douyin/xingtu/creators/rates/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-rate-card) |
| [抖音星图带货表现解读 · Interpret Xingtu commerce performance ranges](skills/xingtu-commerce-report/SKILL.md) | `xingtu-commerce-report` | [中文](https://onefeedapi.com/zh/apis/douyin/xingtu/creators/conversion/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-commerce-report) [EN](https://onefeedapi.com/apis/douyin/xingtu/creators/conversion/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-commerce-report) |
| [抖音星图视频完播率复盘 · Assess completion of a sponsored Douyin video](skills/xingtu-completion-audit/SKILL.md) | `xingtu-completion-audit` | [中文](https://onefeedapi.com/zh/apis/douyin/xingtu/videos/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-completion-audit) [EN](https://onefeedapi.com/apis/douyin/xingtu/videos/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=xingtu-completion-audit) |
| [巨量算数关键词人群 TGI · Interpret Douyin keyword audience affinity](skills/douyin-keyword-tgi/SKILL.md) | `douyin-keyword-tgi` | [中文](https://onefeedapi.com/zh/apis/douyin/index/keywords/audience/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-keyword-tgi) [EN](https://onefeedapi.com/apis/douyin/index/keywords/audience/get/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-keyword-tgi) |
| [抖音视频批量播放量核对 · Reconcile bulk Douyin video metrics](skills/douyin-batch-metrics/SKILL.md) | `douyin-batch-metrics` | [中文](https://onefeedapi.com/zh/apis/douyin/videos/metrics/batch/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-batch-metrics) [EN](https://onefeedapi.com/apis/douyin/videos/metrics/batch/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-batch-metrics) |
| [抖音直播间开播状态核对 · Check which Douyin creators are currently live](skills/douyin-live-check/SKILL.md) | `douyin-live-check` | [中文](https://onefeedapi.com/zh/apis/douyin/lives/search/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-live-check) [EN](https://onefeedapi.com/apis/douyin/lives/search/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=douyin-live-check) |
| [公众号近三日热门文章选题 · Analyze recent trending WeChat articles](skills/wechat-trending-brief/SKILL.md) | `wechat-trending-brief` | [中文](https://onefeedapi.com/zh/apis/wechat_mp/articles/trending/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-trending-brief) [EN](https://onefeedapi.com/apis/wechat_mp/articles/trending/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-trending-brief) |
| [公众号精选留言追问整理 · Extract follow-up questions from curated WeChat comments](skills/wechat-editorial-questions/SKILL.md) | `wechat-editorial-questions` | [中文](https://onefeedapi.com/zh/apis/wechat_mp/articles/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-editorial-questions) [EN](https://onefeedapi.com/apis/wechat_mp/articles/comments/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-editorial-questions) |
| [视频号直播回放排期复盘 · Review a WeChat Channels replay schedule](skills/wechat-replay-schedule/SKILL.md) | `wechat-replay-schedule` | [中文](https://onefeedapi.com/zh/apis/wechat_channels/users/live_replays/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-replay-schedule) [EN](https://onefeedapi.com/apis/wechat_channels/users/live_replays/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-replay-schedule) |
| [视频号合集课程目录 · Build a WeChat Channels series index](skills/wechat-series-index/SKILL.md) | `wechat-series-index` | [中文](https://onefeedapi.com/zh/apis/wechat_channels/collections/videos/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-series-index) [EN](https://onefeedapi.com/apis/wechat_channels/collections/videos/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-series-index) |
| [视频号互动数据快照对账 · Compare WeChat Channels engagement snapshots](skills/wechat-channels-snapshot/SKILL.md) | `wechat-channels-snapshot` | [中文](https://onefeedapi.com/zh/apis/wechat_channels/videos/metrics/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-channels-snapshot) [EN](https://onefeedapi.com/apis/wechat_channels/videos/metrics/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=wechat-channels-snapshot) |
| [微博转发观点分析 · Distinguish Weibo repost commentary from quoted text](skills/weibo-repost-context/SKILL.md) | `weibo-repost-context` | [中文](https://onefeedapi.com/zh/apis/weibo/posts/reposts/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=weibo-repost-context) [EN](https://onefeedapi.com/apis/weibo/posts/reposts/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=weibo-repost-context) |
| [B站热门视频收藏与投币对比 · Compare saves and coins across trending Bilibili videos](skills/bilibili-save-signals/SKILL.md) | `bilibili-save-signals` | [中文](https://onefeedapi.com/zh/apis/bilibili/videos/trending/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=bilibili-save-signals) [EN](https://onefeedapi.com/apis/bilibili/videos/trending/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=bilibili-save-signals) |
| [YouTube 社区帖子互动形式分析 · Audit formats in YouTube community posts](skills/youtube-community-poll/SKILL.md) | `youtube-community-poll` | [中文](https://onefeedapi.com/zh/apis/youtube/channels/posts/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=youtube-community-poll) [EN](https://onefeedapi.com/apis/youtube/channels/posts/list/?utm_source=github&utm_medium=readme&utm_campaign=skills&utm_content=youtube-community-poll) |

其他常用技能

- [`wechat-channels-transcript`](skills/wechat-channels-transcript/SKILL.md)
- [`xingtu-content-fit`](skills/xingtu-content-fit/SKILL.md)
- [`pgy-cost-trend`](skills/pgy-cost-trend/SKILL.md)
- [`douyin-keyword-index`](skills/douyin-keyword-index/SKILL.md)
- [`bilibili-danmaku-review`](skills/bilibili-danmaku-review/SKILL.md)

[免费注册并领取试用额度](https://onefeedapi.com/console/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=readme_zh&capability=wechat.posts.search) · [查看定价](https://onefeedapi.com/zh/pricing/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=readme_zh) · [Sign up for trial credit](https://onefeedapi.com/en/console/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=readme_en&capability=wechat.posts.search) · [Pricing](https://onefeedapi.com/pricing/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=readme_en)

评论分析从一篇笔记开始。让助手列出样本数和未能分类的评论，再挑出有证据支持的问题。需要比较两组笔记时，先固定时间范围和每篇取样页数。

Start with one note. Ask for the sample count and unmatched comments before choosing questions to answer. When comparing two groups, keep the time window and page limit per note the same.

<details>
<summary>按功能查看接口文档 · Endpoint reference</summary>

| 中文接口文档 | API reference |
|---|---|
| [抖音巨量算数关键词热度趋势 · douyin-keyword-index](https://onefeedapi.com/zh/apis/douyin/index/keywords/history/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin trend-index keyword trends · douyin-keyword-index](https://onefeedapi.com/apis/douyin/index/keywords/history/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [抖音热榜 · douyin-trend-brief](https://onefeedapi.com/zh/apis/douyin/trends/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin hot search board · douyin-trend-brief](https://onefeedapi.com/apis/douyin/trends/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [抖音视频评论 · douyin-comment-faq](https://onefeedapi.com/zh/apis/douyin/videos/comments/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin video comments · douyin-comment-faq](https://onefeedapi.com/apis/douyin/videos/comments/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [抖音视频详情 · douyin-video-review](https://onefeedapi.com/zh/apis/douyin/videos/get/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin video detail · douyin-video-review](https://onefeedapi.com/apis/douyin/videos/get/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [抖音视频搜索 · competitor-monitor](https://onefeedapi.com/zh/apis/douyin/videos/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin video search · competitor-monitor](https://onefeedapi.com/apis/douyin/videos/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [抖音星图达人内容分布 · xingtu-content-fit](https://onefeedapi.com/zh/apis/douyin/xingtu/creators/content_mix/get/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin Xingtu creator content mix · xingtu-content-fit](https://onefeedapi.com/apis/douyin/xingtu/creators/content_mix/get/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [抖音星图达人搜索 · creator-shortlist](https://onefeedapi.com/zh/apis/douyin/xingtu/creators/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Douyin Xingtu creator search · creator-shortlist](https://onefeedapi.com/apis/douyin/xingtu/creators/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [微信搜一搜视频号视频搜索 · wechat-channels-scan](https://onefeedapi.com/zh/apis/wechat_channels/videos/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [WeChat Channels video search · wechat-channels-scan](https://onefeedapi.com/apis/wechat_channels/videos/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [视频号视频转文字（逐字稿） · wechat-channels-transcript](https://onefeedapi.com/zh/apis/wechat_channels/videos/transcript/get/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [WeChat Channels video transcript · wechat-channels-transcript](https://onefeedapi.com/apis/wechat_channels/videos/transcript/get/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [微信公众号文章列表 · wechat-brief](https://onefeedapi.com/zh/apis/wechat_mp/accounts/articles/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [WeChat Official Account articles · wechat-brief](https://onefeedapi.com/apis/wechat_mp/accounts/articles/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [微信公众号账号搜索 · wechat-account-finder](https://onefeedapi.com/zh/apis/wechat_mp/accounts/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [WeChat Official Account name search · wechat-account-finder](https://onefeedapi.com/apis/wechat_mp/accounts/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [小红书笔记评论 · comment-themes](https://onefeedapi.com/zh/apis/xiaohongshu/notes/comments/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Xiaohongshu note comments · comment-themes](https://onefeedapi.com/apis/xiaohongshu/notes/comments/list/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [小红书笔记搜索 · competitor-monitor, rednote-note-research](https://onefeedapi.com/zh/apis/xiaohongshu/notes/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Xiaohongshu note search · competitor-monitor, rednote-note-research](https://onefeedapi.com/apis/xiaohongshu/notes/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [小红书蒲公英博主核心数据趋势 · pgy-cost-trend](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/creators/costs/history/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Xiaohongshu PGY creator core figures history · pgy-cost-trend](https://onefeedapi.com/apis/xiaohongshu/pgy/creators/costs/history/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |
| [小红书蒲公英博主搜索 · rednote-creator-budget](https://onefeedapi.com/zh/apis/xiaohongshu/pgy/creators/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_zh) | [Xiaohongshu PGY creator search · rednote-creator-budget](https://onefeedapi.com/apis/xiaohongshu/pgy/creators/search/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=reference_en) |

</details>

[MCP setup](https://onefeedapi.com/mcp/?utm_source=github&utm_medium=referral&utm_campaign=skills) · [中文配置](https://onefeedapi.com/zh/mcp/?utm_source=github&utm_medium=referral&utm_campaign=skills)

Try this first: “Find the Xiaohongshu note search operation and explain its parameters. Stop before calling it.” This checks discovery without spending credits.

## Claude Code · 安装 71 个技能

Run these commands in Claude Code to add the OneFeedAPI community marketplace and install all 71 workflows. Connect [OneFeedAPI MCP](https://onefeedapi.com/mcp/?utm_source=github&utm_medium=referral&utm_campaign=skills) separately before using the tools.

在 Claude Code 中依次执行以下命令。插件安装 71 个技能，使用前请另行[连接 MCP](https://onefeedapi.com/zh/mcp/?utm_source=github&utm_medium=referral&utm_campaign=skills)。

```text
/plugin marketplace add onefeedapi/skills
/plugin install onefeedapi@onefeedapi
/reload-plugins
```

Try `/onefeedapi:competitor-monitor` with the prompt below to preview a comparison without making paid queries.

> 对比比亚迪和特斯拉在抖音的讨论。只用 find 和 describe 列出查询计划和费用上限，停下来等我确认。

## Install in Cursor · 安装到当前项目

From your project directory, preview the 71 skills and install the competitor monitor. Review the instructions before enabling it.

```sh
npx skills add onefeedapi/skills --list
npx skills add onefeedapi/skills --skill competitor-monitor -a cursor --copy
```

也可[下载竞品监测 ZIP](https://github.com/onefeedapi/skills/releases/download/competitor-monitor-v1.0.0/onefeedapi-competitor-monitor.zip)。压缩包只包含 SKILL.md，适合支持手动导入的客户端。安装后先连接 OneFeedAPI MCP，再试用下面的指令。

> 对比两家新能源汽车品牌在抖音和小红书上的公开讨论。只用 find 和 describe 列出查询关键词、请求次数和最高费用，等我确认后再查。

The preview should propose at most four first-page queries for two brands on two platforms. Check the quoted USD limit for each query. Never share your API key in chat.

## Available workflows · 可选任务

71 research workflows for MCP-enabled assistants. Configure https://onefeedapi.com/mcp first. Copy a selected directory into your client's skills directory or use its SKILL.md as a manual workflow. Review permissions and spending caps before use.

- [视频号转文字与时间戳](skills/wechat-channels-transcript/SKILL.md) · Turn a public WeChat Channels link into a timestamped transcript or resume an existing job.
- [抖音星图达人内容匹配](skills/xingtu-content-fit/SKILL.md) · Evaluate a Douyin Xingtu creator’s topic mix against a campaign brief before committing spend.
- [小红书蒲公英成本趋势](skills/pgy-cost-trend/SKILL.md) · Check whether creator collaboration costs changed across comparable RedNote Pugongying periods.
- [抖音巨量算数关键词趋势](skills/douyin-keyword-index/SKILL.md) · Compare the search and composite indices of Douyin keywords over a fixed date range.
- [B站弹幕反馈复盘](skills/bilibili-danmaku-review/SKILL.md) · Review a Bilibili video’s public danmaku for recurring questions and confusing sections.

- [Build a Douyin creator shortlist](skills/creator-shortlist/SKILL.md)
- [Compare brand mentions across platforms](skills/competitor-monitor/SKILL.md)
- [Summarize recent WeChat articles](skills/wechat-brief/SKILL.md)
- [Analyze Xiaohongshu comment themes](skills/comment-themes/SKILL.md)

- [小红书选题 · Research Xiaohongshu notes by topic](skills/rednote-note-research/SKILL.md)
- [小红书达人预算 · Compare Xiaohongshu creator quotes against a campaign budget](skills/rednote-creator-budget/SKILL.md)
- [抖音热点简报 · Turn a Douyin trend board into an editorial brief](skills/douyin-trend-brief/SKILL.md)
- [抖音视频复盘 · Review engagement on one public Douyin video](skills/douyin-video-review/SKILL.md)
- [视频号内容调研 · Find relevant WeChat Channels videos for a topic](skills/wechat-channels-scan/SKILL.md)
- [TikTok 内容形式分析 · Compare TikTok video formats for a keyword](skills/tiktok-format-scan/SKILL.md)
- [X 品牌舆情 · Review recent public X posts mentioning a brand](skills/x-mentions-brief/SKILL.md)
- [B站教程路线 · Map Bilibili tutorials to a learning path](skills/bilibili-tutorial-map/SKILL.md)

- [YouTube 频道筛选 · Find YouTube channels for a research topic](skills/youtube-channel-discovery/SKILL.md)
- [Reddit 用户痛点 · Map user problems in public Reddit discussions](skills/reddit-problem-map/SKILL.md)
- [知乎问题调研 · Discover questions and content gaps on Zhihu](skills/zhihu-question-discovery/SKILL.md)
- [微博事件时间线 · Build a timeline of public Weibo mentions](skills/weibo-event-timeline/SKILL.md)
- [快手视频标题分析 · Compare Kuaishou title hooks by topic](skills/kuaishou-video-hooks/SKILL.md)
- [抖音评论 FAQ · Turn public Douyin video comments into a product FAQ](skills/douyin-comment-faq/SKILL.md)
- [Instagram 评论分拣 · Triage Instagram post comments into support queues](skills/instagram-feedback-triage/SKILL.md)
- [LinkedIn 行业观察 · Compare LinkedIn industry announcements](skills/linkedin-topic-brief/SKILL.md)
- [Pinterest 灵感板 · Organize Pinterest pins into a design reference board](skills/pinterest-moodboard/SKILL.md)
- [Threads 讨论脉络 · Group public Threads posts by viewpoint](skills/threads-conversation-map/SKILL.md)
- [TikTok Shop 商品比价 · Compare TikTok Shop listing prices for one product](skills/tiktok-product-scan/SKILL.md)
- [公众号同名账号核对 · Disambiguate WeChat Official Accounts by name](skills/wechat-account-finder/SKILL.md)

中文示例：请帮我找做新能源汽车测评的达人。先列出查询方式和单页费用，等我确认后再查询。

Each workflow requires a budget check. Discovery is free. Live data queries may incur fees for successful empty responses. Failed requests are free.

[Docs](https://onefeedapi.com/docs/?utm_source=github&utm_medium=referral&utm_campaign=skills) · [中文文档](https://onefeedapi.com/zh/docs/?utm_source=github&utm_medium=referral&utm_campaign=skills) · [Pricing](https://onefeedapi.com/pricing/?utm_source=github&utm_medium=referral&utm_campaign=skills)

Contact: support@onefeedapi.com

**[选题调研还是用户反馈](https://onefeedapi.com/zh/integrations/workbuddy/?utm_source=github&utm_medium=referral&utm_campaign=skills&utm_content=field_note)**

不知道该写什么时用 rednote-note-research 找主题。有具体抖音视频时用 douyin-comment-faq 整理用户提问。

Start with a topic for RedNote research or a video ID for a Douyin FAQ.

## 10 个专题工作流 · Research workflows

- [微信公众号报道溯源](skills/wechat-coverage-ledger/SKILL.md) · `npx skills add onefeedapi/skills --skill wechat-coverage-ledger`
- [微信公众号原文核查](skills/wechat-claim-check/SKILL.md) · `npx skills add onefeedapi/skills --skill wechat-claim-check`
- [公众号精选留言勘误](skills/wechat-reader-corrections/SKILL.md) · `npx skills add onefeedapi/skills --skill wechat-reader-corrections`
- [视频号评论答疑缺口](skills/channels-answer-gaps/SKILL.md) · `npx skills add onefeedapi/skills --skill channels-answer-gaps`
- [抖音售后对话复盘](skills/douyin-support-thread/SKILL.md) · `npx skills add onefeedapi/skills --skill douyin-support-thread`
- [B站教程版本兼容表](skills/bilibili-version-notes/SKILL.md) · `npx skills add onefeedapi/skills --skill bilibili-version-notes`
- [抖音连载缺集检查](skills/douyin-series-gaps/SKILL.md) · `npx skills add onefeedapi/skills --skill douyin-series-gaps`
- [星图达人关键词与商单匹配](skills/xingtu-brief-vocabulary/SKILL.md) · `npx skills add onefeedapi/skills --skill xingtu-brief-vocabulary`
- [蒲公英达人案例中位数](skills/pgy-case-median/SKILL.md) · `npx skills add onefeedapi/skills --skill pgy-case-median`
- [小红书与抖音搜索联想对照](skills/rednote-douyin-intent/SKILL.md) · `npx skills add onefeedapi/skills --skill rednote-douyin-intent`

本仓库的技能及配套文档采用 [MIT 许可证](LICENSE)。API 服务和返回数据另有使用条件。

The skills and documentation in this repository use the [MIT License](LICENSE). API access and returned data have separate terms.
