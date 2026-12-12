---
name: pro-motion-3d
description: "Pro Motion · 3D: make product films, LEGO / toy films and lyric PVs rendered for real in Blender (Cycles or EEVEE on Apple Metal): tools first, story the viewer gets in 3 seconds, official models (LDraw / OMR) or rebuilt product meshes, a one-frame speed test before any long render, per-shot samples, a proven finishing chain (vignette, lift, grain, grain-tuned encode), a desktop master plus a phone copy, loudness and voice checks by script and ASR. Also 2.5D Blender: cut-out cards in depth with a print shader. Use when the user asks for a Blender render, a real 3D or CG render without generative AI, a LEGO film, a product render, a 3D lyric video, or says a render is slow, blurry, flat, fake or cheap. Triggers: Blender, Cycles, EEVEE, 本地渲染, 真实渲染, 3D 渲染, 乐高动画, LDraw, 产品渲染, 歌词 PV, 2.5D, 渲染太慢, 光影不够好, 模型怪怪的."
---

# Pro Motion · 3D — real renders in Blender

When resuming work from another model or session, use the [handoff example](../pro-motion/references/handoff.md) to preserve approved decisions and verify available evidence.

For a new direction or a cross-media handoff, read the relevant row of [one brief across five media](core/references/studio-method.md). For a focused repair keep approved choices. Use `python3 core/scripts/doctor.py` to diagnose a partial install.

Pro Motion 合集里的真实 3D 路线：不用生成式模型，光、材质、镜头都在 Blender 里真算。代码 2D 片用 `pro-motion-mg`，AI 生成用 `pro-motion-aigc`。共用工具在 `core/`。配方和参数在 `references/blender-recipes.md`，踩坑表在 `references/pitfalls.md`。

来历：2026-11-07—08 LEGO《The New Phone》（用户：“我觉得不错啊，Blender 这个”）和歌词 PV《瞬》（v1–v6 被否：“全是文字效果”“好静态”“文字应该和那些 3D 的东西在一起”）。

**用户说“快点”“直接出”时：** 每一段做快，闸门一个都不省。最快的路是马上把缺的文件补齐，而不是跳过分镜和点头。

## 0 · 工具 `docs/tools.md`
读 `core/references/tool-scout.md`。每个需要至少 3 个候选：渲染器（Cycles / EEVEE / 代码渲染）、模型来源（官方 OMR / ImportLDraw / 自建）、HDRI、配音、ASR、补帧、分轨。先查本机：`blender --version`、`tools/asr`、`~/.config/tts-keys.env`。
`python3 <this skill's base directory>/core/scripts/tools_check.py <项目>` 打印 ✓ 才开工。

## 1 · 故事：前 3 秒人人看得懂
- 一句话故事，加节拍表，每拍用“所以 / 但是”接上。
- 前 3 秒只用人人认得的物件，不靠行话。用户看“2×4”：“没看懂前面是干嘛 有点一脸懵”。
- 镜头表要有一条事件线，环境也一直在动（浮尘、树影、秒针）。只让主角换状态，被说“无聊”。
- 运镜：推、偏转、变速、曲线、xyz 都要有，不只平移。用户：“镜头也只是简单平移”。
- 读 `<this skill's base directory>/../pro-motion-mg/SKILL.md` 第 2–5 步照做：音乐分析，用 `music_events.py` 取起音，参考抽真帧，3 个风格帧，再写镜头表。`core/scripts/film_gate.py` 打印 ✓ 才渲成片。

## 2 · 资产

在灰模中固定一个接触点，分别只动镜头、只动物体。检查正反打前后运动方向、影子和受力位置，避免用运镜掩盖滑步。 多镜头项目参见[连续性检查](core/references/continuity.md)，已标注状态时可运行 `python3 core/scripts/continuity.py shots.json`。

- 官方模型优先：LDraw OMR（`library.ldraw.org/omr`），1 stud = 1 Blender unit。
- 产品要重建到看得出细节：倒角、屏幕黑边、开孔、按键、接口，再加只出现在反射里的反光板。用户看早期手机：“模型怪怪的光影也不够好”。
- 用 HDRI（Poly Haven）给玻璃和金属可反射的东西。
- 加一道暖墙光，不留大块死黑。
- 字要做成场景里的实物，跟镜头一起动；另渲一层字遮罩保证清晰。后贴平面字被否：“你的镜头运动走的时候，它就不应该在那儿了呀”。

## 3 · 先测速，再渲
先在 Skill 目录运行 `blender -b scene.blend --python-exit-code 1 -P scripts/shot_probe.py -- Cup 1 24 48`。换成实际文件、物体名称与关键帧。输出左下原点、归一化包围框和投影高度。包围框只提示潜在裁切，不能检测遮挡。微距允许有意裁切。每个测试用临时进程，不回写场景。

1. **测一帧：** 用正式分辨率、正式采样、最重的镜头，各测一帧。不要拿半分辨率去外推：EEVEE 曾号称快 11 倍，全分辨率实测和 Cycles 差不多。
2. **算总时长：** 每帧秒数 × 帧数。超过 30 分钟就先省：
   - 远景关倒角节点和次表面；
   - 按镜头设采样；
   - 被网点盖住的层用半分辨率；
   - 只重渲改动的镜头；
   - 独立镜头并行。
   - 量每一步的耗时：渲染、读写图、后期分开算。2.5D 片的时间常常花在写图和读图上，这时改用网页实时渲染（three.js），见 `references/pitfalls.md` 末行。
   用户：“以后学聪明点 能省 能快”。
3. **告诉用户再开渲：** 先说预计时长，再后台渲染，如本机已有 `~/.claude/bin/heavy.sh` 可用它限制负载，否则直接用 Blender 后台模式。
4. **预览要标明是预览：** 低清预览叠 PREVIEW 水印。540 宽 8spp 的预览曾被当成精致版。
5. **帧率：** 30 帧全帧渲，不复制帧。用户：“帧率还有点低，卡卡的”。改帧率等于全片重渲，所以第一版就定好。

## 4 · 收尾和交付
用 `scripts/finish.sh <渲染序列或视频> <音频> <输出前缀>`。顺序已经验证：暗角 → 提黑 → 颗粒 22 → `-tune grain` 编码。它会同时出两版：
- 桌面母版：要过 `core/scripts/premium_check.py`。
- 手机版：按时长分配码率，最高 13 Mbps，默认小于 30 MB，输出后检查文件大小。音轨较短会补静音并提示，交付前试听结尾。
两版都发，并说明差别：手机版的颗粒会被压淡。

## 5 · 声音检查（不靠耳朵）
- 响度：`core/scripts/ship_check.py <mp4> --cuts … --music … --sfx …`。
- 卡点对齐用原曲的起音，不用滤波后的分轨。分轨和原曲差约 80 毫秒，《The New Phone》两处因此早了 2 帧。
- 人声：mlx-whisper 转写，和台词逐字比对，再断言每句的时长。混音脚本曾把每句截成 1 秒，靠转写才查出来。
- 电平：音乐和人声分轨，固定电平。说话时音乐的 900–4500 Hz 降 6 dB，不用会弹回来的 sidechain。

## 6 · 迭代
- 按时间点改，只重渲受影响的镜头。
- 嫌“廉价”“假”：先查光（HDRI、反光板、死黑）和模型细节，再查后期。
- 每条认可或否定，写进 `core/references/lessons.md` 和 `references/pitfalls.md`。


## Production review
The packaged Claude hook runs only when enabled by the host. Use the route checks directly on other hosts. For a production review, attach evidence and put the final verdict on its own line. Missing evidence stays pending. Code-only maintenance and research use the checks for their actual scope.
- **Independent Critic Subagent**: Before delivering any 3D still or shot, pass ONLY reference frames + our render + `core/references/aesthetic-checklist.md` to a fresh Critic subagent (no build history). Record ≥3 lighting/material/craft gaps + `VERDICT: PASS/FAIL` in `docs/critic-review.md`.
