# 更新记录

## v0.4.0 — 2026-12-23

**结构重构**

- 将原单文件脚本中的公共能力抽取为技能内共享库 `skills/db-svg-flow-toolkit/svgflow/`：
  `config`、`model`、`geometry`、`parsing`、`checks`、`reporting`、`cli`、`version`。
- `scripts/svg_route_guard.py` 改为薄 CLI 入口，并继续导出 v0.3.0 的模块级名称，兼容旧的按路径 import 用法。
- 共享库公开配置、几何基元、SVG 解析、校验、数据模型与报告 API，见 `svgflow/__init__.py` 与 README。
- 新增 `build_json_payload`、`build_markdown` 等不落盘的报告构造函数。
- 新增 `is_orthogonal_segment`、`arrow_tail_length`、`parse_svg` 公共函数。

**行为与修复**

- 新增 `C/c`、`S/s`、`Q/q`、`T/t` 贝塞尔曲线解析：按等参数采样为折线后参与校验。
  修复 v0.3.0 将 `C` 命令后的坐标误当作直线段解析的问题；对已归档的 8 张项目 SVG，
  校验结果（状态、箭头数、主干数、error/warning 数及问题列表）与 v0.3.0 一致。
- 路径中不支持的 `A/a` 等命令现在抛出 `ValueError`；`collect_edges` 会跳过该路径。
- CLI 新增 `--version`；`--config` 帮助文本补充新配置文件名。

**兼容性**

- CLI 参数、退出码（0/1/2）、JSON 字段与 Markdown 结构保持不变；JSON 报告 `version` 字段随包变为 `0.4.0`。
- 默认配置内容与 v0.3.0 完全一致，不修改输入 SVG。

**测试与文档**

- 测试由 8 个扩展到 30 个，新增共享库 API、几何基元、曲线采样、配置发现、CLI 回归测试。
- README、SKILL.md、references/checklist.md 同步新结构与使用方式；新增 `examples/validate_example.py`。

## v0.3.0 — 2026-12-22 基线

- 单文件 `scripts/svg_route_guard.py`，支持箭头路径交叉、近箭头安全距离、共线重叠、
  重复交叉、非正交线段与回穿节点卡片检查（`edge_crosses_node`）；
- 8 个单元测试通过；JSON / Markdown 批量报告与项目级 JSON 配置；
- MIT 许可证。

## 归档说明

- v0.3.0 改前副本由维护者在本机 `_备份/` 目录另行保存，不随公开仓库发布。