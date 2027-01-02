---
name: solidworks-automation
description: "SolidWorks 建模与出图自动化。当任务涉及 SolidWorks 零件、装配、草图、拉伸/旋转/切除、工程图、导出 SLDPRT/SLDASM/STEP，或通过 solidworks MCP 工具执行建模与检查时使用。触发词：SolidWorks、SW、零件、装配、草图、拉伸、切除、工程图、SLDPRT、SLDASM、STEP。"
metadata: { "os": ["win32"], "requires": { "anyBins": ["python", "py"], "pythonPackages": ["pywin32"] } }
---

# SolidWorks 自动化技能

本技能是 Codex 插件里的入口。完整的上游技能、72 个 MCP 工具 / 97 个 Python 脚本和 `mcp-server/server.py` 由
`dsh-sw-cad serve solidworks` 在首次使用时安装到本机，不随插件重复分发。

## 定位上游技能

1. 若 `dsh-sw-cad` 在 PATH 中，运行 `dsh-sw-cad where`。
2. 否则找到本 `SKILL.md` 的绝对路径，插件根目录是它向上两级，再运行：

```powershell
node "<插件根目录>\bin\dsh-sw-cad.mjs" where
```

输出里的 `solidworks server` 是 `<baseDir>\dsh-skills\solidworks-automation\mcp-server\server.py`。
完整技能根目录是它向上两级。先读其中的 `SKILL.md`，再按任务需要读对应模块和参考文件。

如果路径不存在，先运行 `install`：

```powershell
node "<插件根目录>\bin\dsh-sw-cad.mjs" install
```

## MCP 工具

SolidWorks MCP 使用 discovery 模式，只常驻三个入口工具：

1. `sw_search_tools`：按关键词搜索目录。
2. `sw_describe_tool`：查看选中工具的完整参数说明。
3. `sw_call_tool`：调用工具。

不要凭记忆猜工具名。SolidWorks 的调用载荷要放在 `params` 下，例如：

```json
{
  "name": "solidworks_sketch_and_extrude",
  "arguments": {
    "params": {
      "shape": "rectangle",
      "width": 100,
      "height": 60,
      "depth": 10
    }
  }
}
```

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

半交付模式下取值来自上游 `cad-deliver-mcp`（PyPI，pin `1.7.1`）随包分发的标准取值表（本仓库不再持有副本）。**必填与可选声明**：材料牌号（按 `材料` 字段抽取）和至少一个 `Ra` 为**必填**（缺席判失败）；配合（含 `H7/g6` 与 `φ40H7`）、热处理、表面处理、未注公差为**可选声明**（缺席告警不罚，出现则必须在标准表内）。`half` 只核取值是否在表内，不核选得对不对。

## 工作纪律

1. SolidWorks 必须由同一 Windows 用户启动，agent 与应用的完整性级别也要一致。
2. 复杂任务先给建模步骤和关键尺寸，确认后再批量调用。
3. **写后必须读回（未读回不算完成）**：每次建模、修改、保存或导出后，必须通过 SolidWorks 查询工具读回活动文档、单位、实体/特征数和关键尺寸，并在交付前读回四视图预览；读不回或预览空白一律视为 **未判定（UNKNOWN）**，不得宣称完成。
4. 交付前导出 STEP 和四视图/审阅报告，再运行交付门禁（上游 CAD Studio 的 reviewer gate / `reviewer_gate.py` 不由本插件调用，交付判定以 `dsh-sw-cad deliver` 为准）：

```powershell
node "<插件根目录>\bin\dsh-sw-cad.mjs" deliver <输出目录> --require step
```

交付模式选择与 `.dsh-sw-cad-mode` 约定见上节「交付模式」。

5. **标准件/通用件优先用外部来源**（用户已有的大国工匠、SolidWorks Toolbox 或自建库）：用户只给了规格（如“M16 螺栓”）而本机没有现成件时，**先问用户，不要从头画**；已有外部落盘件时，用 `solidworks_add_component` 装进装配体并加配合；`dsh-sw-cad deliver` 对 `.sldprt`/`.sldasm` 只验签名并标 `model.unchecked`（warning），交付里不得声称外部标准件几何或国标身份已验证。
6. **改前检查点（checkpoint）**：修改既有零件/装配体或目标交付目录前，先把原文件复制到 `<job>\.dsh-sw-cad-checkpoints\<UTC时间戳>\`，并写入 `manifest.json`（含 `created_at`、`cad: "solidworks"`、`files` 相对路径→`{ sha256, bytes }` 及读回的实体/特征基线 `baseline`）。随后 `dsh-sw-cad deliver` 会自动对比并写入 `mutations[]`（配合 `--mutations warn|strict|off`，默认 `warn`；git 仓库也可直接用上游 `--new-from-rev <REV>`）。
