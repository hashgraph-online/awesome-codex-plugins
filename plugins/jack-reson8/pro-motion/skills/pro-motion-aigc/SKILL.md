---
name: pro-motion-aigc
description: "Pro Motion · AIGC: make AI generated films, TVCs, shorts and trailer remakes that hold together as a story: tools first, story and beat sheet, a full shot list (hero / others / world, link in), a shot spec compiled into still and motion prompts with calculated light and lens, character, location and prop assets with locked faces, a self-built storyboard and animatic, a budget, then GPT Image keyframes and Seedance or Kling clips cut to the music, with stage gates before any paid generation. Covers cinematic 3D CG look, minifig, anime and toon-shaded styles. Use when the user asks for an AI video, AI film, AI TVC, AI animation, Seedance, Kling or TapNow work, CG-style frames, a restyled trailer, or says AI clips feel scattered, fake or cheap. Triggers: AI 生成电影, AI 视频, AI 广告, AIGC, CG 风, 三渲二, 白模, 分镜, 关键帧, 人物卡, 定脸, 提示词, Seedance, Kling, TapNow, GPT Image, 重制预告, 散片, 一看就是 AI."
---

# AI generated film（AI 生成的 TVC、短片、动画片）

When resuming work from another model or session, use the [handoff example](../pro-motion/references/handoff.md) to preserve approved decisions and verify available evidence.

For a new direction or a cross-media handoff, read the relevant row of [one brief across five media](core/references/studio-method.md). For a focused repair keep approved choices. Use `python3 core/scripts/doctor.py` to diagnose a partial install.

Pro Motion 合集里的 AI 生成电影路线。代码渲染的 MG 片用 `pro-motion-mg`，Blender 真实 3D 用 `pro-motion-3d`。共用的脚本和知识在 `core/`。每一阶段产出文件，闸门读文件，不靠自觉。

```bash
python3 <this skill's base directory>/scripts/ai_film_gate.py <项目> --stage board   # 过了才能生成分镜图
python3 <this skill's base directory>/scripts/ai_film_gate.py <项目> --stage video   # 过了才能调任何付费视频生成
python3 <this skill's base directory>/scripts/ai_film_gate.py <项目> --stage ship    # 过了才说“成片”
```

来历：2026-11-07 LEGO《关机》。13 条片段单看都好看，用户的评价是“很多零散的片段集合在一起，不是一个完整的剧情”。原因是我跳过了故事、镜头表、分镜和动态分镜，直接生成视频。

## 什么时候走这条路
- AI 擅长：材质、光影、质感、天马行空的场景。提示词和关键帧一起用，常比手写 3D 精彩。
- 模型不擅长：跨镜头的连贯、因果、卡拍。这些由人和本流程负责。
- 要精确文字、LOGO、数字：一律后期合成，提示词写明无文字。

**用户说“快点”“直接出”时：** 每一段做快，闸门一个都不省。最快的路是马上把缺的文件补齐，而不是跳过分镜和点头。

## 阶段

生成下一镜之前，把上一镜通过的尾帧作为状态依据。沿用主体、道具所在手和视线；只改变本镜需要变化的属性。先检查一对帧，再生成整段。 多镜头项目参见[连续性检查](core/references/continuity.md)，已标注状态时可运行 `python3 core/scripts/continuity.py shots.json`。

### 0 工具 `docs/tools.md`
开工前先选工具，读 `core/references/tool-scout.md`：出图、视频、配音、补帧、剪辑合成，每个需要至少 3 个候选，写明单价和限制（档位按用户说的）。`--stage board` 会检查它。

### 1 故事 `docs/ai-film/story.md`
先于一切画面。用 Skill 加载 `advertisement`，走它的第 0 步写 brief，再走它的 TVC 流程。店名、LOGO、卖点查不到时先标 `[假设]` 做下去，开工前一次问完：至少 3 个玩法不同的故事，再选一个。观众看完要想去参加或购买；问不出“他看完会做什么”的故事直接淘汰。先翻方案，方案里最具体的机制（如“未读换积木”）往往就是谜底。

写：
- 一句话：谁，想要什么，什么挡着他，他怎么选。
- 活动或产品的机制怎么成为转折。用户的反问是硬标准：“红日飞踢，和我们 campaign 有关系吗？”
- 节拍表：每拍一行，用“所以 / 但是”接上一拍。接不上就是散片。
- 一个主角、一件贯穿物（道具）、一段连续时间；地点变化必须有路径。
- 主角的情绪弧：每拍写表情和动作。

多个故事比较时，先把骨架写成一句话互相对照：骨架相同就算一个。用户否定过的例子：“手机是怪物 → 追逐 → 找到积木 → 静音抉择 → 关机”换两套皮，用户一眼说“类同”。每个故事的片型（advertisement 的手法和玩法编号）和动画手段都要不同。

动画片不受实拍限制（用户：“不限制于只是简单的平移运镜……你都是动画片了”）。镜头表每个故事至少用 3 种 `core/references/vfx-techniques.md` 的手段，且手段由故事决定：说明书的翻页、漫画分格、Droste 无限拉远、撕开 2D 进入 3D、物料变形（页变成鸟）。文案也是想象力的一半：先查标语和当地语言的双关（如粤语“砌”也解作打人）。

音乐不准自己切或插静音来配剧情（2026-11-07 用户：“中间音乐为什么断了一节？”）。想要停顿就用画面慢放或定格，音乐照走。

### 2 镜头表 `docs/ai-film/shotlist.md`
一镜一行，列必须齐全（闸门检查）：
`shot | time | music event | size | angle | lens | move | action | screen dir | expression | hero | others | world | link in`
- 其中三列：`hero`、`others`、`world`，逐镜写主角、配角和群众、环境各在做什么，都不能写“静止”。用户：“人物永远是静态的……镜头在那动，看着很假。”
- `link in` 写这一镜怎么接上一镜：动作匹配、视线匹配、声音桥、物体匹配、方向延续。这一列写不出，就是散片。
- 景别要有设计：建立空间，再进人物，情绪顶点最近；不连续 3 镜同景别。
- 一个镜头只做一种运镜，一条主要动作。多种运镜容易出错，要变化就切镜。

双镜练习 [Kiln](assets/kiln.json) 展示水滴如何交给下一镜。用 `python3 scripts/shot_compiler.py assets/kiln.json` 和 `python3 core/scripts/continuity.py assets/kiln.json` 离线检查。实际交付另存成片到 out/final.mp4。分镜图用 PNG、JPEG 或 WebP，视频时长用 ffprobe 读取。

### 3 资产 `docs/ai-film/bible.md`
- 先读 `references/film-system.md`：每镜写规格表，用 `scripts/shot_compiler.py` 编译提示词。
- 再读 `references/style-prompts.md` 选画风，用最便宜的档位调教，配方写进 bible。
- 写实 CG 或人仔：再读 `references/cg-film-look.md`，提示词按它的顺序写，出图跑 `scripts/light_check.py`。
- 人物卡（三视图和表情，同光、中性、手中无物、无字）、场景卡、道具卡，分开出图。
- 贯穿描述：每个人物 5–7 个固定属性，整段原样贴进每条提示词。
- 真实世界先做底：把真实地点的公开照片（查好许可并记署名）改成目标风格，比凭空写更可信。用户：“把现实世界变得更有趣。”

### 4 分镜本 `docs/ai-film/boards/`，用户点头才往下
- 分镜自己做，不用 AI 生成（用户：“不是什么都要 generate 的”）。用 three.js 方块搭机位和走位，一格一帧，同一份代码直接出动态分镜。
- 每格旁边写：镜号、时间、景别、运镜、动作、音乐点。做成一页给用户看。
- 用户认可后写 `docs/ai-film/APPROVED-board.md`：第一行 YYYY-MM-DD，第二行用「用户原话：」开头记录真实回复。核对的是用户对这一版的决定，脚本只检查格式。拒绝或未确认时不得视为同意。
- 改分镜几乎不花钱，改视频很贵。

### 5 动态分镜 `out/animatic.mp4`
分镜格按镜头表时长切到定稿音乐上。几十秒就能出。这一步检查故事读不读得懂、节奏对不对，也是卡音乐的真正位置。

### 6 生成 `docs/ai-film/budget.md`、`prompts.md`
先写预算表：镜头数、模型、档位、单价（查不到写“未知”）。档位按用户说的，不自己升。
- 先用一个最难的镜头试，再跑全部。
- 能用一条连续生成，就不要拆成很多条：Seedance 2.0 全能参考可到 15 秒，一条内多镜头，比 13 条单镜省钱，也更连贯。先试一条。
- 优先级：同一连续动作跨切点，用上一条尾帧或分镜格当首帧；一条里有明确起止，用首尾帧；纯建立镜头才只用首帧。只用首帧最容易散。
- 提示词顺序：保持关键帧的画风 → 这一镜的镜头语言（景别、机位、一种运镜）→ 动作的起止 → 表情 → 音效 → 无文字。电影级质感写具体技术词（路径追踪、物理材质、镜头、体积光），不写“非常精彩”。
- 不用的动作不写。一条 4–6 秒的片子里动作太多会很赶，结构也会乱。

### 7 剪辑和音乐
- 垫底只用干净原曲，不用带旧片音效的混音。交付前确认片段真的有音效，也听得见。
- 音乐先定稿。AI 不负责卡拍，每镜多生成约 1 秒，由剪辑卡。
- 关键撞击用音效峰值自动对齐音乐点（见本项目做法：`np.diff` 求包络峰，再算入点）。
- 片段只要音效：提示词写 `SFX only, no music, no speech`。混音时音乐为主，音效压低 10–18 dB。
- 第一版快出：单帧 PNG 字幕按时间显示，`-preset veryfast`。全片应在 1 分钟内合成。慢预设只给定稿。
- 超过 30 MB 另压一个小文件，否则手机端可能收不到。

### 8 复盘
交付后在 `core/references/lessons.md` 写一行：哪一步浪费了钱或时间，哪里不连贯，下次怎么改。反复出现的改成闸门检查。

## TapNow 实操（2026-11-07 LEGO《走佬》《放手》）
- **参考图：** 一条 15 秒的全能参考喂 4–5 张：带标注的分镜板、人物卡、道具卡、场景卡。用户：“就是要有标注才行啊。全能参考就是看到你标注，甚至看到你文字都可以。”
- **分镜板用黑白：** 彩色板的色块会被当成物体，渗进视频。
- **视频参数：** `seedance-2.0`，`480p`，15 秒，`mode=reference`，提示词里用 `{{Image N}}` 指参考图，≤2000 字符。提交前先确认是 480p 和 low 1K。用户：“谁让你用 1080P 了？让你用的是480P”。
- **余额不够：** `insufficient_balance` 不扣费。`seedance-2.0-mini` 480p 能过，换用前告诉用户。
- **本地文件上传：** `upload_image` 只收公开 HTTPS 图片。用 cloudflared 临时隧道加 `python3 -m http.server`，路径里放随机 token；传完立刻关掉，并确认链接已失效。
- **声音：** 模型自带的音轨一律丢掉（可能含音乐），用真实音效。音乐用整首，从 0 秒开始。
- **放慢：** 用插帧，不用重复帧，不抽帧，不叠颗粒。参数见 `pro-motion-3d/references/blender-recipes.md` 末节。成片前算重复帧占比，超过 10% 不发。
- **480p 放大：** 只增加尺寸，不增加细节，要对用户说清楚。

## 电影基础（写镜头表时逐条对照）
下列是公认的连续性剪辑规则（Wikipedia、CUNY 开放教材已核）：
- 180 度线：摄影机留在轴线一侧，人物左右关系不变。
- 运动方向：一段追逐或行进里，主体在画面中的方向保持一致。
- 动作匹配：动作在上一镜开始，在下一镜接着完成。切点藏在动作里。
- 视线匹配：先看人看，再切他看到的东西。
- 30 度规则：同主体切镜，机位变化要够大，否则像跳切。
- 建立镜头：先让观众知道在哪，再进细节。
- 破规则要有理由：可以用来制造不安，但要写在镜头表里。

以下来自电影教学的常用原则（凭记忆，未逐字核对原著，只作判断依据，不引用原文）：
- 剪辑优先级：情感先于叙事，叙事先于节奏，都先于空间连贯（Walter Murch《眨眼之间》）。
- 物体在画面中的大小，等于它此刻的重要程度（希区柯克常被引用的说法）。
- 能用画面说的不用字；人物动作要从“想要”出发。

好莱坞没有一个统一标准，顺序各家不同。稳定的成本阶梯是：剧本 → 分镜 → 动态分镜 → 2D 或 AI 预演 → 3D 预演 → 正式制作；越靠后越贵，所以问题要在前面解决。3D 预演只给复杂动作镜头。

## 白模
- 白模只负责空间、运镜路径和时间，不负责美感。主体颜色可能渗进成片，主体不要太小，否则会被模型丢掉。
- TapNow 官方 MCP（2026-11）的 `create_video` 只接受图片输入，不接受参考视频，所以连接器里用不上白模视频；要用只能在 TapNow 画布手动传。
- 视频模型理解语言描述的运镜通常够用。复杂动作才值得做白模，或把白模帧当首帧。

## 工具和档位（TapNow）
- 连接：Claude 设置 → Connectors → Add custom connector，填 `https://mcp.tapnow.ai/api/agent-gateway/mcp/general/mcp`。开工先 `tapnow_status`，再 `list_visual_projects`。
- `upload_image` 只收可公开下载的 HTTPS 地址。本地文件让用户传素材库，再用 `find_library_assets`。不要把用户素材传到公共图床。
- 上传的图会落在默认项目，`project_id` 用返回值，生成时跟同一个项目。
- 一次连发多个生成会撞限流，每批最多 3 个。撞了不是失败，分批重发。
- 已完成的图想跨项目用：把它的 `media_url` 再 `upload_image` 一次。
- 模型：见 `style-prompts.md`。Nano Banana 2 不用。
- 默认档（`--stage video` 会查 budget.md 和 prompts.md，更高档那一行要写“用户原话：…”）：GPT Image 2 用 `quality=low`、`1K`；视频 Seedance 2.0、`480p`、4–6 秒。用户明说才升档。2 张以上的 high 会明显花积分（2026-11-07：3 张 2K high 花掉 78 积分，用户当场不满）。“不用省”不等于可以升档。
- 480p 放大到 1080p 只是预览。定稿前告诉用户，让他决定是否重出。

## 交付时必须说的
第一版就给，有瑕疵也给。同时列：看到的问题、花了多少次生成、哪些镜头连不上、下一版要改什么。不要反复打磨后才让用户看。


## Production review
The packaged Claude hook runs only when enabled by the host. Use the route checks directly on other hosts. For a production review, attach evidence and put the final verdict on its own line. Missing evidence stays pending. Code-only maintenance and research use the checks for their actual scope.
- **Independent Critic Subagent**: Before final delivery, pass ONLY reference frames + generated frames + `core/references/aesthetic-checklist.md` to a fresh Critic subagent (no generation chat history) and log ≥3 continuity/lighting gaps + `VERDICT: PASS/FAIL` in `docs/critic-review.md`.
