---
name: autocad-mcp-pro
description: "AutoCAD 制图自动化技能（2026/2027 已验证，2023–2025 预期可用）。当任务涉及绘制或修改 DWG/DXF 图纸、机械制图（尺寸标注/图框/标题栏/明细表/紧固件/齿轮/键槽）、建筑平面图（墙/门/窗/面积）、P&ID 工艺图、读取分析现有图纸（算量/提取明细表/版本比对）、或导出 PDF/PNG 时使用。通过 autocad MCP 工具按需检索执行，所有交付必须复核。触发词：AutoCAD、DWG、DXF、CAD、画图、出图、图层、标注、图框、标题栏、明细表、机械制图、批量改图。"
metadata: { "os": ["win32"], "requires": { "anyBins": ["python", "py"], "pythonPackages": ["pywin32", "ezdxf"] } }
---

# AutoCAD 自动化技能（autocad-mcp-pro）

通过 MCP 工具操控本机 AutoCAD（2026/2027 已验证，2023–2025 预期可用）。工具不预加载：服务器处于 **discovery 模式**，会话中常驻 6 个入口工具——`search_tools`、`describe_tool`、`call_tool` 加 3 个固定高频工具 `cad_batch`、`drawing_info`、`entity_list`（实测空闲约 1,267 token），完整 260 工具目录按需检索。

## Codex 插件中的 CLI 调用

本技能随 Codex 插件安装时，`dsh-sw-cad` 不一定在 PATH 中。命令示例里的 `dsh-sw-cad` 有两种等价调用：

1. 已装 npm 全局包时，直接运行 `dsh-sw-cad`。
2. 仅装 Codex 插件时，从本 `SKILL.md` 的绝对路径向上两级得到插件根目录，再运行：

```powershell
node "<插件根目录>\bin\dsh-sw-cad.mjs" <子命令>
```

例如交付检查用 `node "<插件根目录>\bin\dsh-sw-cad.mjs" deliver <目录> --require drawing,pdf`。

## 环境预检（每次任务开始）

1. **AutoCAD 是否已运行**：COM 实控需要。没开就提示用户启动，或降级 ezdxf 无头引擎（仅 DXF，无渲染）并在结果中注明。
2. **权限一致**：dsh/Codex 必须与 AutoCAD 同用户、同完整性级别启动。
3. **工作目录**：输出放在 `D:\AutoCad`（ALLOWED_PATHS 白名单）内。
4. 可用 `system_about` 确认运行时后端与版本；`system_capabilities` 查当前工具集。

## 交付模式（只在开工前问一次）

只有 `normal`（普通）和 `half`（半交付）两档，**没有 `full` 档**。

触发规则（不要每张图重问，按任务定一次）：

1. **提示词已经给了材料、配合/公差或表面粗糙度要求** → 推荐（或默认）按 `half` 执行，不要留在 `normal` 跳过取值检查。
2. **明确说明是内部打样、方案验证或内部结构稿** → 留在 `normal`。
3. **出图/交付任务里既没说明用途、也没提材料/公差/表面要求** → 开工前只问一次：

> 这张图是内部用，还是要按可核查的取值出？A 普通（`normal`，只核文件站不站得住）／B 半交付（`half`，材料与 Ra 必填、配合若写则必须在标准表内；审签、尺寸链和选型对不对仍然要人看）

**优先用目录级绑定，避免全局粘性**：在交付目录写入 `.dsh-sw-cad-mode`（单行 `half` 或 `normal`，优先级高于全局配置）：

```powershell
Set-Content -Path "<输出目录>\.dsh-sw-cad-mode" -Value half
```

优先级：`--profile` > 交付目录内 `.dsh-sw-cad-mode` > `~/.dsh/sw-cad.json` > `normal`。只有确实要改全局默认值时才运行 `dsh-sw-cad mode half` / `dsh-sw-cad mode normal`（无参 `dsh-sw-cad mode` 会显示生效值、来源与设置时间）。

半交付模式下取值来自上游 `cad-deliver-mcp`（PyPI，pin `1.7.1`）随包分发的标准取值表（本仓库不再持有副本）。**必填与可选声明**：材料牌号（按 `材料` 字段抽取）和至少一个 `Ra` 为**必填**（缺席判失败）；配合（含 `H7/g6` 与 `φ40H7`）、热处理、表面处理、未注公差为**可选声明**（缺席告警不罚，出现则必须在标准表内）。**表里没有的值不要自创**——要么换成表内的，要么告诉用户需要上游扩展标准表。`half` 只核取值是否在表内，不核选得对不对。

## 工具调用方式（按需检索）

不要凭记忆猜工具名。先 `search_tools` 用关键词检索，需要完整参数说明时用 `describe_tool`，再 `call_tool` 调用（`cad_batch`、`drawing_info`、`entity_list` 已固定常驻，可直接调用）。

- 语料库覆盖 **206 个 AutoCAD 命令名 + 1439 个同义词**：`FILLET`（倒角/圆角）、`EXTRUDE`（拉伸）、`TRIM`（修剪）、`BPOLY`（边界）、`WBLOCK`（写块）、`QSELECT`（快速选择）、`OVERKILL`（删除重复）、`CHSPACE`（空间转换）等均排第 1。
- 坐标系统一 **WCS**（唯一例外：TEXT 的 rotation 在实体坐标系，镜像文字无法用标量角度表达）。
- 每个工具有 `_meta.cad` 锚点（cost/acad 命令/synonyms），检索时优先用 AutoCAD 命令名。
- 工具目录为**全量 260 个**（服务器 env: `TOOL_PROFILE=full` + `TOOL_PACKS=all`；其中 255 个启用、5 个隐藏）：机械、建筑、工艺、算量各包工具全部可检索；discovery 模式下空闲只广告 6 个入口工具，目录大小不占常驻 token。

## 核心工具速查（按工作流，检索锚点）

| 阶段 | 工具 |
|---|---|
| 文档 | `drawing_new`（自动建工程图层+线型）、`drawing_open/save/save_as`、`document_list/activate`、`drawing_audit/purge` |
| 几何 | `entity_create_line/circle/arc/polyline/rectangle/text/mtext/table/hatch/spline/block_ref`、`entity_edit_geometry`、`selection_window/polygon/filter` |
| 编辑 | `entity_move/copy/rotate/scale/mirror/offset/trim/extend/fillet/chamfer`、`entity_array_rectangular/polar`、`entity_batch_create/modify`、`cad_batch` |
| 标注 | `dimension_linear/aligned/angular/radius/diameter`、`dimension_auto`、`dimstyle_*`、`textstyle_*`、`mleaderstyle_*`、`gd_frame`（几何公差框）、`datum_feature`、`surface_texture`、`weld_symbol`、`centre_marks` |
| 机械 | `mech_part_draw/from_spec/inspect`、`mech_view_add`、`mech_dimension_part`、`mech_hole_pattern`、`gear_draw_spur_front_view`、`gear_draw_helical_front_view`、`gear_draw_section_aa`、`keyway_draw_keyed_bore`、`keyway_draw_section`、`std_part_list/insert`（ISO 紧固件/轴承）、`std_feature_draw` |
| 图纸完备 | `sheet_frame`、`titleblock_apply_iso_a3`、`titleblock_apply`、`revision_add`、`bom_extract`、`bom_table`、`balloon_add`、`xref_attach/manage`、`image_attach` |
| 建筑 | `arch_wall/opening/stair/room/rooms_detect/schedule`、`arch_plan_from_spec`（一句规划全图）、`arch_dimension_chains`、`arch_catalogue_*`、`arch_grid/symbol` |
| P&ID | `pid_symbol_insert/list`、`pid_line_draw`、`pid_from_spec`、`pid_graph`、`pid_instrument_index/line_list/equipment_list` |
| 布局出图 | `layout_*`、`viewport_*`、`page_setup_apply`、`batch_plot`、`drawing_export_pdf/dxf/dwg` |
| 分析理解 | `drawing_understand`（读懂他人图纸）、`drawing_scale_check`、`drawing_diff`、`drawing_topology_check`、`analysis_measure_*`、`pipe/cable_takeoff`、`data_extract` |
| 事务与系统 | `transaction_begin/commit/rollback`（带 undo）、`system_run_command`、`system_run_lisp`、`system_launch` |

## 服务器内置工作流纪律（来自 server instructions，必须遵守）

1. **工程图**：`drawing_new` 会自动引导出工程图层和线型，不要手工从零建层。
2. **图框/标题栏**：用 `titleblock_apply_iso_a3`（ISO 7200），**绝不手画**；标题文字原样传入，不要发明变体。
3. **齿轮/键槽/剖面线**：用参数化工具 `gear_draw_*` / `keyway_draw_*`，**禁止**用基本图元手画齿形。
4. **标注**：用 `dimension_*` 生成真实 DIMENSION 实体，**禁止**用 text+leader 冒充尺寸。
5. **写后必须读回（未读回不算完成）**：每次写入、编辑或导出后，必须用 `drawing_info` / `entity_list`（或重开文件）读回确认实体数、图层变化与目标几何；读回失败、结果为空或预览空白，一律视为 **未判定（UNKNOWN）**，不得宣称完成。
6. **收尾**：`drawing_finalize` 是 8 步验证器 + 保存 + 截图，**不过它不能宣称完成**（验证失败会抛错）；随后 `drawing_critique` 应返回 0 issues，并重开 DXF 复核几何、核对 PDF `/MediaBox` 幅面。上游 1.7.0+ 还提供可选的 `drawing_deliver`（上游自己的验收与哈希打包工具，≠ `dsh-sw-cad deliver`）。**工具返回成功 ≠ 任务完成，只跑 `drawing_deliver` 也不能宣称交付完成。**
7. **交付门禁**：最后**必须**跑 `dsh-sw-cad deliver <输出目录> --require drawing,pdf`（最终交付判定）。它读回落盘的文件（DIMENSION 实体、`$INSUNITS`、图纸空间是否有内容、PDF 幅面与文字层），并对声明生成的预览图做像素级空白检测，判定不是 `pass` 就不算交付，把失败项原样报给用户，不要自行绕过。用户选了半交付模式就加 `--profile half`（或用 `dsh-sw-cad mode half` 设一次，之后自动沿用）。配合 `--mutations warn|strict|off`（默认 `warn`）核对改前检查点差异。公差配合与材料/热处理仍要人工确认——这条命令只核它们是否取自标准表，不核选得对不对。**退出码 2 = 判不了**（缺 ezdxf / PyMuPDF、DWG 没有转换器、或预览图空白/`--mutations strict` 缺检查点），它不是通过：装上依赖、补齐证据或重出非空白预览后重跑，绝不能把它当 pass 汇报。

## 已验证能力要点

- 机械：渐开线齿轮（模数/齿数/压力角驱动）、DIN 6885 键槽、ISO 4014/4017/4032/7089/4762 紧固件、ISO 15 轴承（真实块+属性）。
- 理解/算量：`drawing_understand` 一键读懂他人图纸；`drawing_diff` 版本比对；`pipe_takeoff`/`cable_takeoff` 管/电缆算量（输出多语言工作簿）。
- 无头：ezdxf 后端可多文档并行、图层状态、图案填充、边界追踪；**无渲染、读不了 ACIS（3DSOLID/REGION 面积）**。

## 已知坑（来自项目真机回归，务必遵守）

1. ActiveX 拒绝在缺失图层上设 `entity.Layer`（ezdxf 会静默创建）→ **先建图层**。
2. ActiveX 中块引用叫 `BLOCKREFERENCE` 不是 `INSERT`。
3. pywin32 类型库缓存会导致所有实体返回裸 `IAcadEntity`（无线端点）→ 重启 MCP 服务器。
4. WIPEOUT、MTEXT 背景色在 AutoCAD 2026 实测缺失 → 此类需求走无头引擎。
5. 无头 CHSPACE 仅限顶视未扭曲视口；尺寸/ACIS/代理实体/表格会被拒绝。
6. `autocad-mcp-pro >= 1.8.0` 起 `LISP_POLICY` 默认为 `read`（写类 LISP 表单会被拒，返回 `policy_refused`）；这是上游默认收紧，不是故障。
7. 版本说明：COM 路径在 **AutoCAD 2026 真机验证**，2027 的 ActiveX API 兼容；2025/2024/2023 走同一套 ActiveX 接口，预期可用但未验证——首次使用先跑服务器仓库的 `scripts\smoke_*_com.py` 确认。ezdxf 无头后端与 CAD 版本无关（不需要 AutoCAD）。

## 边界

- 不用于：纯效果图渲染、BIM/Revit、STEP-first 三维建模、CAM 刀路。
- **改前检查点（checkpoint）**：修改既有 DWG/DXF 或交付目录前，先把目标文件复制到 `<job>\.dsh-sw-cad-checkpoints\<UTC时间戳>\`，并写入 `manifest.json`（含 `created_at`、`cad: "autocad"`、`files` 相对路径→`{ sha256, bytes }`，以及 `drawing_info` / `entity_list` 读回的实体数与图层表 `baseline`）。随后 `dsh-sw-cad deliver` 会对比最新检查点写入 `mutations[]`（可用 `--mutations warn|strict|off` 控制缺检查点行为；git 仓库也可直接用上游 `--new-from-rev <REV>`）。
- 无人值守交付前，机械图纸至少人工目视一遍 `view_screenshot` 预览图。
