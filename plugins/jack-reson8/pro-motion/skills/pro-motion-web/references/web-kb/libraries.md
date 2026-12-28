# 从真实库里选动作 · Source reading map

2026-12-12 · 通过下方固定提交链接读取原文件。每一行的最后两列是原创改写与实验建议。先说清输入和输出，再决定是否引入依赖。直接使用第三方实现前核对具体版本的许可与归属要求。此处只收录分析和链接。

**查找**　排版与触觉 → VariableProximity、TextPressure、FlowingMenu。空间连续性 → CircularGallery、InfiniteMenu、View。页面章节 → Motion offsets 或 ScrollControls。过场 → PixelTransition。材料 → Threads、FluidGlass、Transmission。漂移与节奏 → Lenis、maath、seeded noise。用一个进度源。不要同时给页面挂两个滚动控制器。

**先开三个小实验**　用一个纯色物体试运动，用真实标题试阅读，用真实内容试操作。每次只改变一个参数，保留能解释产品变化的版本。读源码时沿事件、状态、坐标、输出、回收的顺序定位。不要下载组件合集进项目。


## DavidHDev/react-bits · [MIT + Commons Clause License Condition v1.0](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/LICENSE.md)

| 源码入口 | 实现要点 | 换一个产品问题 | 检查 |
|---|---|---|---|
| [FlyingPosters](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Components/FlyingPosters/FlyingPosters.jsx#L476) | 滚动差分得到速度，两级指数跟随系数为 8 和 6，倾斜限制在 ±0.5。 | 邮票沿邮路掠过。速度只决定纸面挠度，地址按绝对进度显示。 | 关掉惯性后，寄件人和终点不变。 |
| [CircularGallery](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Components/CircularGallery/CircularGallery.jsx#L451) | 用弓高与半弦求半径，局部斜率给出倾角。限制取样范围，零弯曲走直线。 | 把产地沿地平线排开，选中的那一张落在地图坐标。 | 屏幕变窄时降低弓高，标题不跟着翻转。 |
| [InfiniteMenu](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Components/InfiniteMenu/InfiniteMenu.jsx#L439) | 把球面点旋到当前朝向，以 z 最大者为前景。指针命中另按投影距离。 | 把材料样本排成色球，键盘可直接指定同一项。 | 转到两项交界，检查选中项与详情内容一致。 |
| [FlowingMenu](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Components/FlowingMenu/FlowingMenu.jsx#L354) | 基于列表局部坐标判断进入半区，越出列表按边界退出，横向速度单独滤波。 | 借书卡从靠近手的方向抽出，焦点也能打开摘要。 | 快速跨行不残留，触屏点击仍能导航。 |
| [VariableProximity](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/TextAnimations/VariableProximity/VariableProximity.jsx#L90) | 重用字形锚点，用指针距离算目标强度，随后逐字平滑。 | 阅读器用朗读时间代替光标，强调当前音节。 | 暂停时不换行，读屏只读一次完整文本。 |
| [TextPressure](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/TextAnimations/TextPressure/TextPressure.jsx#L275) | 把压力映射到字重等字体轴，缓存变化过的样式。 | 海报排字跟随活字印刷压力，落印后保持可读。 | 按字体真实轴范围裁剪，用最长多语言标题验宽。 |
| [PixelTransition](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Animations/PixelTransition/PixelTransition.jsx#L141) | 覆盖临界处缩小格子间隙、扩大圆点，先封住底图再换内容。 | 陶瓷样片由釉面结晶遮挡，切换另一道烧制工序。 | 用高反差底图检查切换帧是否漏出旧图。 |
| [Threads](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Backgrounds/Threads/Threads.jsx#L71) | 局部场把线从交互点推开。鼠标、跟随和存在感分别平滑。 | 把布料经纬作为产品目录，让选中的线穿过下一章。 | 停手后能回到原网格，静态版保留选中路径。 |
| [FluidGlass](https://github.com/DavidHDev/react-bits/blob/c58b18c20c0ef0e22a22b01fec3ae2ff59f5d5e3/src/content/Components/FluidGlass/FluidGlass.jsx#L347) | 表面法线决定入射折射，再求内部出口。媒体可见性控制播放。 | 用透明测量尺对照修复前后的同一照片。 | 镜外文字始终清楚，离开视口后停止视频。 |

## motiondivision/motion · [The MIT License (MIT)](https://github.com/motiondivision/motion/blob/e8b778f696cc243e930c4030bce1367a9849ed44/LICENSE.md)

| 源码入口 | 实现要点 | 换一个产品问题 | 检查 |
|---|---|---|---|
| [stagger](https://github.com/motiondivision/motion/blob/e8b778f696cc243e930c4030bce1367a9849ed44/packages/motion-dom/src/utils/stagger.ts#L60) | 先计算格点离边缘或原点的距离，再将归一化延迟映射到缓动曲线。 | 让队列从被选中的订单向外更新。 | 不要让随机排序在滚动或重渲染时重抽。 |
| [offsets/index](https://github.com/motiondivision/motion/blob/e8b778f696cc243e930c4030bce1367a9849ed44/packages/framer-motion/src/render/dom/scroll/offsets/index.ts#L35) | 按容器、目标尺寸和偏移量把锚点转为像素区间，再求分段进度。 | 章节长度由展品和说明真实高度决定。 | 字体加载或换语言后重测，深链打开应是同一件展品。 |

## pmndrs/drei · [MIT License](https://github.com/pmndrs/drei/blob/cde4f6aedb2a8a2cc22ea6b6b5209ce4dca3d823/LICENSE)

| 源码入口 | 实现要点 | 换一个产品问题 | 检查 |
|---|---|---|---|
| [ScrollControls](https://github.com/pmndrs/drei/blob/cde4f6aedb2a8a2cc22ea6b6b5209ce4dca3d823/src/web/ScrollControls.tsx#L210) | 平滑绝对位置与变化量。range 提取局部进度，curve 产生中段峰值。 | 展品转台用绝对位置，扫光只在中段出现。 | 不要把无符号 delta 当作滚动方向。 |
| [View](https://github.com/pmndrs/drei/blob/cde4f6aedb2a8a2cc22ea6b6b5209ce4dca3d823/src/web/View.tsx#L97) | DOM 区域转到画布底部原点，设置 viewport 和裁剪框，用后恢复。 | 杂志多个图窗共用一台渲染器。 | 交换窗口顺序，用色块检查前一块是否污染下一块。 |
| [MeshTransmissionMaterial](https://github.com/pmndrs/drei/blob/cde4f6aedb2a8a2cc22ea6b6b5209ce4dca3d823/src/core/MeshTransmissionMaterial.tsx#L451) | 在采样背景前隔离物体，背面路径可增加渲染目标，结束后还原材质。 | 玻璃器皿展示产地，先用半分辨率的局部透射。 | 关掉背面通道做盲测，无区别则省去额外绘制。 |

## darkroomengineering/lenis · [The MIT License](https://github.com/darkroomengineering/lenis/blob/5d74a656fb5519089dd6346edc8e5595e94f91d1/LICENSE)

| 源码入口 | 实现要点 | 换一个产品问题 | 检查 |
|---|---|---|---|
| [animate](https://github.com/darkroomengineering/lenis/blob/5d74a656fb5519089dd6346edc8e5595e94f91d1/packages/core/src/animate.ts#L50) | 时长曲线和指数追随是不同运行路径，缺少参数时可直达目标。 | 目录点击需要明确落点，拖动需要随时接管。 | 点击途中用触控接管，检查焦点和选项不回弹。 |

## pmndrs/maath · [The MIT License](https://github.com/pmndrs/maath/blob/14f51529bf39e177c7664bd188caa6fba7ea542b/LICENSE)

| 源码入口 | 实现要点 | 换一个产品问题 | 检查 |
|---|---|---|---|
| [easing](https://github.com/pmndrs/maath/blob/14f51529bf39e177c7664bd188caa6fba7ea542b/src/time/easing.ts#L15) | 五次曲线起止平缓，中段速度集中。 | 让印章落下，接触后保持，不把阅读也压进高速区。 | 比较匀速与曲线版的可读帧数。 |

## mattdesl/canvas-sketch-util · [The MIT License (MIT)](https://github.com/mattdesl/canvas-sketch-util/blob/852fee9564c85d535ef82cc59f9b857b1bf08a3d/LICENSE.md)

| 源码入口 | 实现要点 | 换一个产品问题 | 检查 |
|---|---|---|---|
| [random](https://github.com/mattdesl/canvas-sketch-util/blob/852fee9564c85d535ef82cc59f9b857b1bf08a3d/random.js#L48) | 种子控制随机流，创建噪声发生器。取样次序仍会影响输出。 | 给每个声音片段独立种子，改动其中一段不扰动其余颗粒。 | 逆序渲染后按 ID 比对位置。 |
