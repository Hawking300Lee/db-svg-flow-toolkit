# db-svg-flow-toolkit

一个零第三方运行依赖的 SVG 流程图几何校验工具包，面向由脚本生成或人工在 Inkscape 中维护的正交流程图。

自 **v0.4.0** 起，工具分为两层：

- **共享库 `svgflow`**：路径解析、正交/共线/穿节点等几何基元、校验与报告构建，可被生成器、校验脚本或其他工具复用；
- **CLI `svg-flow-guard`**：直接解析最终 SVG 中带 `marker-end` 的路径，输出终端摘要、JSON 和 Markdown 报告，不依赖生成器内部路由表，因此也可以检查手工修改后的 SVG。

## 仓库结构

```text
db-svg-flow-toolkit/
├─ skills/db-svg-flow-toolkit/
│  ├─ svgflow/                 # 共享库（零第三方依赖）
│  │  ├─ geometry.py           # 点/线段/矩形几何基元
│  │  ├─ parsing.py            # SVG 路径解析、边与节点矩形采集
│  │  ├─ checks.py             # 单文件校验
│  │  ├─ reporting.py          # JSON / Markdown 报告
│  │  ├─ config.py             # 默认配置、合并与查找
│  │  └─ cli.py                # 命令行入口
│  ├─ scripts/svg_route_guard.py  # CLI 入口脚本（兼容旧导入）
│  ├─ references/checklist.md  # 人工复核清单
│  └─ SKILL.md                 # Agent 技能说明
├─ tests/                      # unittest 测试
├─ examples/                   # 示例 SVG 与库调用示例
├─ CHANGELOG.md
├─ RELEASE_CHECK.md            # 发布前检查清单与当前结果
└─ LICENSE
```

## 功能

- XML 可解析性检查；
- 箭头路径和主干路径数量统计；
- 非水平/垂直线段检查；
- 线段内部交叉及坐标报告；
- 交叉点到箭头终点的距离计算；
- 按 `refX × stroke-width + 额外间隙` 动态计算箭头安全阈值；
- 共线、反向重叠线段检查；
- 回流线横穿节点卡片检查（`edge_crosses_node`）；
- 同一对路径多次交叉提示；
- 单文件、多文件和目录批量扫描；
- JSON / Markdown 报告输出；
- 项目级 JSON 配置。

## 快速开始（CLI）

需要 Python 3.10+，运行时不依赖第三方包；当前不提供 pip 打包配置，直接以脚本或源码路径使用。

```powershell
python skills/db-svg-flow-toolkit/scripts/svg_route_guard.py `
  examples/minimal-flow.svg `
  --md-out report.md `
  --json-out report.json
```

批量检查目录：

```powershell
python skills/db-svg-flow-toolkit/scripts/svg_route_guard.py `
  path/to/svg-dir `
  --pattern "**/*.svg" `
  --md-out batch-report.md `
  --json-out batch-report.json
```

只校验显式列出的当前版本，避免历史版本混入结论：

```powershell
python skills/db-svg-flow-toolkit/scripts/svg_route_guard.py `
  fig1-v2.svg fig2-manual.svg fig3-v2.svg `
  --md-out current-report.md
```

查看版本：`python .../svg_route_guard.py --version`。

退出码：

- `0`：没有 error，可能仍有 warning；
- `1`：存在 error；
- `2`：输入或参数错误。

## 作为共享库使用

把 `skills/db-svg-flow-toolkit` 加入 `sys.path` 后即可导入 `svgflow`，无需安装：

```python
import sys
sys.path.insert(0, r"path/to/db-svg-flow-toolkit/skills/db-svg-flow-toolkit")

import svgflow

config = svgflow.load_config(None)          # 或传项目配置文件路径
report = svgflow.validate_svg("diagram.svg", config)

print(svgflow.__version__)
print(report.status, report.arrow_paths, report.main_paths)
for issue in report.issues:
    print(issue.severity, issue.code, issue.message)

payload = svgflow.build_json_payload([report], config)
markdown = svgflow.build_markdown([report], config)
```

完整可运行示例见 `examples/validate_example.py`。

### 公开 API

| 分组 | 名称 | 说明 |
|---|---|---|
| 版本 | `__version__` | 当前库版本号（与报告 `version` 字段一致）。 |
| 配置 | `DEFAULT_CONFIG`、`deep_merge`、`load_config`、`find_config` | 默认规则、深度合并、加载与向上查找项目配置。 |
| 几何 | `distance`、`is_orthogonal_segment`、`arrow_tail_length`、`seg_intersection`、`collinear_overlap`、`segment_crosses_rect` | 共享布线几何基元，纯函数、不读写文件。 |
| 解析 | `parse_path_points`、`load_markers`、`collect_edges`、`collect_node_rects`、`parse_svg` | 从 SVG 根元素或路径字符串提取几何对象。 |
| 校验 | `validate_svg(svg_path, config=None)` | 校验单个 SVG，返回 `FileReport`；`config=None` 用默认配置。 |
| 数据模型 | `Edge`、`Issue`、`FileReport`、`Segment` | `to_dict()` 即稳定报告结构。 |
| 报告 | `build_json_payload`、`build_markdown`、`write_json`、`write_markdown` | 构造或写出 JSON / Markdown 报告。 |

`scripts/svg_route_guard.py` 仍导出 v0.3.0 的模块级名称（如 `validate_svg`、`load_config`、`Edge`、`main`），旧的“按脚本路径 import”用法保持兼容。

### 路径命令支持

- 支持 `M/m`、`L/l`、`H/h`、`V/v`、`Z/z` 直线与闭合命令，坐标为精确值；
- 支持 `C/c`、`S/s`、`Q/q`、`T/t` 贝塞尔曲线，按等参数采样为折线（默认 8 段，可通过 `parse_path_points(d, curve_steps=N)` 调整）再参与校验；
- `A/a` 椭圆弧暂不支持；含不支持命令的路径会抛出 `ValueError`，`collect_edges` 会跳过该路径。

## 配置

工具会从第一个输入文件或目录向上查找：

1. `.db-svg-flow-toolkit.json`
2. 旧名称 `.svg-route-guard.json`

也可以通过 `--config path/to/config.json` 显式指定。

默认配置：

```json
{
  "main_stroke_width": 3.0,
  "arrow_extra_clearance": 8.0,
  "default_marker_ref_x": 9.2,
  "default_marker_width": 11.0,
  "default_marker_units": "strokeWidth",
  "orthogonal_tolerance": 0.5,
  "overlap_min_length": 2.0,
  "crossing_pair_warn_count": 2,
  "checks": {
    "xml_parse": "error",
    "diagonal_segment": "error",
    "main_near_arrow": "error",
    "collinear_overlap": "error",
    "edge_crosses_node": "error",
    "side_near_arrow": "warning",
    "side_crossing": "warning",
    "repeated_pair_crossing": "warning"
  },
  "node_detection": {
    "enabled": true,
    "min_width": 120,
    "min_height": 44,
    "max_width": 1200,
    "max_height": 420,
    "min_stroke_width": 1.0,
    "min_cross_length": 12,
    "boundary_tolerance": 3
  }
}
```

`checks` 中各项可设置为 `error`、`warning`、`info` 或 `off`。

## 检查边界

本工具只判断可几何化的问题，不能替代人工审阅。以下内容仍需结合渲染图、源边表和业务规则确认：

- 标签是否居中、是否属于正确的边，以及标签与文字的碰撞；
- 菱形、图片、泳道背景和非矩形自定义节点的穿框识别；
- 边数、标签数与业务边表是否一致；
- 箭头是否精确落在节点边界；
- 颜色是否符合业务语义；
- 手工路径对应的 source/target 是否正确；
- 绕行是否必要、轨道顺序是否美观。

侧栏稀疏支线的普通交叉默认是 warning，而不是硬失败。端点顺序反序时，一次远离箭头、节点和标签的空白通道交叉可能是可接受的拓扑结果。

## 作为 AI Agent 技能使用

技能目录位于 `skills/db-svg-flow-toolkit/`，共享库 `svgflow/` 就在技能目录内，复制或联接整个技能目录即可独立运行。Agent 按 `SKILL.md` 的流程执行校验；CLI 也可独立用于脚本、CI 或批处理。

## 测试

```powershell
python -m unittest discover -s tests -v
```

## 路线图

- 正交布线自动生成、轨道分配和标签布局模块（当前已抽取几何基元与校验，不等同于自动布线器）；
- 标签包围盒与标签—路径距离检查；
- 节点端口重复检查；
- 边数量、标签数量与 manifest/边表一致性检查；
- `A/a` 椭圆弧与更多 SVG 路径命令支持；
- `svg-flow-build` 生成辅助 CLI。

## 许可证

[MIT](LICENSE)