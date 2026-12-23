---
name: db-svg-flow-toolkit
description: SVG 流程图布线校验与生成工具包。用于检查流程图连线、箭头交叉、箭头附近压线、共线重叠、非正交线段、重复交叉、连线横穿节点卡片，生成 JSON/Markdown 批量报告，或在手工修改/脚本生成 SVG 后做交付前几何检查。工具直接解析最终 SVG 的 marker-end 路径，不依赖生成脚本内部路由表；不替代标签语义和美观的人工复核。
---

# DB SVG Flow Toolkit

对最终 SVG 做可复算的路由几何校验。不要声称几何报告通过就等于图面语义或美观通过。

当前版本 v0.4.0：校验能力在同目录的共享库 `svgflow/`，`scripts/svg_route_guard.py` 是命令行入口并兼容旧的按路径导入方式。共享库也可被生成脚本直接复用（见仓库 README 的“公开 API”）。

## 固定流程

1. 明确校验对象：单个 SVG、多个 SVG，或一个版本目录。用户手工修订稿必须直接校验最终文件，不得重新生成或覆盖。
2. 查找项目配置：优先使用 `--config`；未指定时从首个输入路径向上查找 `.db-svg-flow-toolkit.json`，并兼容旧名 `.svg-route-guard.json`。没有项目配置时使用内置默认阈值。
3. 运行 `scripts/svg_route_guard.py`，生成 JSON 和 Markdown 报告。批量任务保留报告路径。
4. 若存在 error，先报告问题位置和分级；修改整体布局、手工稿拓扑或覆盖版本前，先给方案并等待确认。
5. warning 结合渲染图判断。侧栏普通交叉不等于必须立刻改；靠近箭头、共线重叠、穿节点、重复交叉或影响标签归属时优先修。
6. 修改后重新校验同一最终 SVG。使用 Inkscape 渲染时，PNG 默认放系统临时目录，除非用户要求保留预览。
7. 交付时说明自动检查覆盖项、未覆盖项和仍需人工确认的视觉问题。

## 常用命令

单图校验：

```powershell
python "<skill_dir>\scripts\svg_route_guard.py" "C:\path\to\diagram.svg" `
  --json-out "report.json" `
  --md-out "report.md"
```

批量校验目录：

```powershell
python "<skill_dir>\scripts\svg_route_guard.py" "C:\path\to\svg-dir" `
  --pattern "**/*.svg" `
  --json-out "svg-batch-report.json" `
  --md-out "svg-batch-report.md"
```

只校验显式列出的当前版本，避免历史版本混入结论：

```powershell
python "<skill_dir>\scripts\svg_route_guard.py" `
  "fig1-v2.svg" "fig2-manual.svg" "fig3-v2.svg" `
  --md-out "current-report.md"
```

查看版本：`python "<skill_dir>\scripts\svg_route_guard.py" --version`。

退出码：`0` 表示无 error（可能仍有 warning）；`1` 表示存在 error；`2` 表示未找到输入或参数错误。

## 自动检查边界

已覆盖：XML 解析、箭头路径和主干数量、水平/垂直正交性、线段内部交叉、交叉点到箭头终点距离、按 `refX × stroke-width + 额外间隙` 计算的 marker 安全阈值、共线重叠、回流线横穿矩形节点卡片、同一对路径多次交叉提示。

路径命令：支持 `M/L/H/V/Z` 直线与闭合，以及 `C/S/Q/T` 贝塞尔曲线（等参数采样为折线后校验）；`A/a` 椭圆弧暂不支持。

尚未覆盖：标签居中和语义归属、标签/节点矩形碰撞、边数与业务边表一致性、箭头精确落点、颜色业务语义、手工路径的 `from → to` 反解、绕行必要性和美观。详细清单见 `references/checklist.md`。

## 文件纪律

- 不覆盖用户手工 SVG；需要修改时另存新版本。
- 临时 PNG 不放入正式 SVG 目录，除非用户明确要求。
- JSON/Markdown 报告放入项目约定目录并登记索引。
- 项目有自己的绘图规则时，以项目规则和配置为准；本技能只提供通用执行器和默认阈值。