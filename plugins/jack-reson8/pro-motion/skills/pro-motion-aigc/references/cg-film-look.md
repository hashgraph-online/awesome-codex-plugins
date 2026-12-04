# 电影感 CG 风（AI 生成人物和人仔）

写任何 AI 人物、人仔或角色的图和视频提示词前读。产出：提示词按下面的顺序写，并单独有一段 `LIGHT:`。出图后跑：

```bash
python3 <skill>/scripts/light_check.py 图1.png 图2.png
```

用户 2026-11-07 看到第 4 轮：“GPT Image 2 这个对位了……电影感 CG 风终于有了。”

## 核心
脸和身体是 CG 模型，光和镜头是真实电影。两者的反差就是这种风格。它还避开了 AI 真人的假感：观众本来就知道这是模型。

同一轮的两种失败，都是只做对了一半：
- 只写 CG 和渲染词：满屏霓虹、雨、光斑，用户说“一股 AI 味”。
- 只写真实光影：脸变真人，用户说“直接就是真人风了，很垃圾”。

## 提示词顺序
1. **身份放第一句：** `3D rendered CG characters, clearly high-poly Japanese game models, never photographs of humans, filmed like a real movie.`
2. **调度：** 谁在前景、谁在中景、各占画面多少、看向哪里、正在做什么。前景人物大而虚焦，约占 40%。人物不看镜头，不摆姿势。
3. **脸和材质：** `porcelain skin, large glossy eyes`。头发写成簇，衣服写具体面料。人仔写 `moulded ABS plastic, seam lines, faint scuffs`。
4. **`LIGHT:` 段，把光写成物理事件，不写形容词：**
   - 光源在哪：`the sun is out of frame, low behind camera right, nearly gone`
   - 打到哪：`rakes only one side of her face`
   - 什么挡住它：`her fringe casts a soft shadow across her eyes`
   - 明暗交界：`a warm reddish shadow terminator on the skin`
   - 暗面靠什么：`dim overcast skylight`，`negative fill from the dark sea wall`
   - 曝光：`expose for the highlights, faces one stop under normal, nothing close to white, sky never blown`
   - 色彩：`warm skin against desaturated steel-blue, shadows lean slightly green, printed Kodak 500T film stock, soft highlight shoulder`
5. **镜头：** `85mm, background melts into soft shapes with no bokeh circles. Plain, unposed.`
6. **排除：** `No neon, no rim light, no glow, no flare, no sun in frame, no text.`

地点和时段可以换，但光源、遮挡、暗面、曝光这几项每条都要重写，不能省。

## 通过的整条提示词
```
3D rendered CG characters, clearly high-poly Japanese game models, never photographs of humans, filmed like a real movie. Two-shot on a Hong Kong harbour promenade just after sunset. Foreground: a young man model's head and shoulder, large and softly out of focus, filling the left 40% of frame, looking away, messy fringe. Midground right, in focus: a young woman model with a dark short bob and navy coat, looking sideways at him, lips slightly parted mid-sentence, porcelain skin, large glossy eyes.
LIGHT: the sun is out of frame, low behind camera right, nearly gone. It rakes only one side of her face; her fringe casts a soft shadow across her eyes, a warm reddish shadow terminator on the skin. The rest of the face is lit by dim overcast skylight. Her jacket falls toward black, negative fill from the dark sea wall on the shadow side. Expose for the highlights: faces sit one stop under normal, nothing in the frame is close to white, sky is dull grey-peach and never blown. Warm skin against desaturated steel-blue water, shadows lean slightly green, like a printed Kodak 500T film stock with a soft highlight shoulder.
85mm, background melts into soft shapes with no bokeh circles. Plain, unposed, not looking at camera. No neon, no rim light, no glow, no flare, no sun in frame, no text.
```
模型 `gpt-image-2`，`quality=low`，`1K`，16:9。原图 p95=0.55。

## 模型（同一条提示词实测）
- **GPT Image 2，low，1K：** 用户点名“对位了”。默认用它，不升档。
- **Seedream 5 lite，2K：** 用户：“挺有日系电影风的，不像是我们的 CG 风”，虚化和调度好。这条的天空偏亮（p95=0.95）。
- **Nano Banana 2：** 用户说不要用。其他画风和省钱调教见 `style-prompts.md`。

## 数字依据
参考：B 站安吉-AnJ《亲证》12 帧（只看成片，没有他的提示词）。
- 特写最亮 5% 只有 0.41–0.60，几乎零过曝。亮部只占 3–19%，饱和低；暗部色相偏绿黄；中间调是暖肤色。
- 视频只有 852×480，真实感不靠高清。平均每镜 2.75 秒。
- 被否的前几轮亮部占 31–37%。

## 技术词的可信度
- 查到出处：FF16 用 FACS 表情绑定加姿势混合，主绑定管身体、次绑定管衣服和头发的摆动（Autodesk 博客）。Square Enix 影像部用动捕打底再夸张（Wikipedia 转述）。
- 其余（SSS、法线贴图、毛发簇、各向异性高光、布料模拟）是行业通用词。不要说成某款游戏的实际做法。

## 还没验证
- Seedance 视频能不能保持这种光。先用通过的图做参考，试一条。
- 人仔这张是同一写法，用户没有单独评价。
