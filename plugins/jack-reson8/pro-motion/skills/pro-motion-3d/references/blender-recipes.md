# Blender 配方（2026-11-07—08 实测，M3 10 核 GPU，Blender 5.2.3）

## Cycles 设置（《The New Phone》build.py）
- 引擎与设备：engine `CYCLES`，device GPU，compute `METAL`，OIDN 降噪。
- 采样：adaptive_threshold `.02`；预览 8spp，正式 16spp。
- 光线：max_bounces 8（diffuse 3、glossy 5），sample_clamp_indirect 6，焦散关。
- 色彩：AgX，look `AgX - Punchy`。
- 运动模糊：shutter `.5`，position START。
- `use_persistent_data=True`。
- 微缩感：景深的 fstop 除以 26。
- 速度：1080×1920、16spp，每帧约 12–13 秒，432 帧约 1.5–2.5 小时（会话自述，各镜头不同）。
- MetalRT 设置是 AUTO，强制开启没测过。

## 积木材质
- Principled：Subsurface Weight `.25`，Radius `(.08,.04,.02)`，Scale `.25`。
- 倒角节点：samples 4，radius `.018`，用来抓边缘高光。这一项最耗时，远景关掉。
- ImportLDraw（TobyLobster）材质最真，但带 LEGO 字样的高精度凸点一帧要 16 分钟，只用在近景。

## 产品重建（手机）
- 外形：`bmesh.ops.bevel(offset=.17, segments=8, profile=.5)`。
- 细节：屏幕黑边、打孔前摄、电源和音量键、天线条、USB-C 口、12 个扬声器孔。
- 光：反光板 cardL、cardR、cardTop，只对反射可见。

## 关键帧
- 0.01 帧以内的关键帧会被合并，镜头结束的 key 用 `round(b*FPS)+1-.1`。
- 新插入的 key 设成 LINEAR。
- 物体隐藏或显示的 key 前后各多加一个 key，否则线性插值会让物体闪现（frame 229 的底板）。

## 2.5D 歌词 PV（《瞬》）
- 做法：照片、抠图物件、字做成薄片放进纵深，摄像机推、横移，加景深。Blender 只出两块墨的印版，再由同一个 Riso 着色器做网点、套印错位和纸纹。
- 速度：Blender 每帧 0.8 秒，Riso 每帧 0.5 秒。
- 频谱驱动：5 个频段加起音强度，驱动网点胀缩、镜头冲击和套印错位。
- 歌词对时：让用户贴歌词，用 mlx-whisper 取字级时间戳，句首再用人声检测校准。
- 抠图用 Apple Vision（`core/scripts/cutout.swift`）。

## 收尾（`scripts/finish.sh`）
- 滤镜：`format=gbrp → vignette=PI/6 → lutrgb 提黑 (val*0.96+9) → format=yuv420p → noise=alls=22:allf=t+u`。
- 母版编码：`libx264 -crf 14 -tune grain -preset slow`，15 秒约 480 MB。
- 手机版：`-b:v 13M -maxrate 15M -bufsize 26M -tune grain`，15 秒约 24 MB，颗粒会被压淡。
- 响度：`alimiter` 后约 −11.5 LUFS，峰值 −2.9 dB。

## AI 片段放慢（不在 Blender 里）
`minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none`，只在 speed < 0.97 时用。重复帧从约一半降到 3%。
