# -*- coding: utf-8 -*-
"""JSON / Markdown 报告输出。报告结构对 v0.3.0 保持兼容，仅版本号随包升级。"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .model import FileReport
from .version import __version__

TOOL_NAME = "db-svg-flow-toolkit/svg-flow-guard"


def build_json_payload(reports: list[FileReport], config: dict) -> dict:
    """构造 JSON 报告对象（不落盘，便于库调用方复用）。"""
    error_count = sum(r.to_dict()["error_count"] for r in reports)
    warning_count = sum(r.to_dict()["warning_count"] for r in reports)
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tool": TOOL_NAME,
        "version": __version__,
        "config": config,
        "summary": {
            "files": len(reports),
            "errors": error_count,
            "warnings": warning_count,
            "status": "error" if error_count else ("warning" if warning_count else "pass"),
        },
        "files": [r.to_dict() for r in reports],
    }


def write_json(reports: list[FileReport], config: dict, output: Path):
    payload = build_json_payload(reports, config)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def build_markdown(reports: list[FileReport], config: dict, max_issues: int = 200) -> str:
    """构造 Markdown 报告文本（不落盘）。"""
    total_errors = sum(sum(i.severity == "error" for i in r.issues) for r in reports)
    total_warnings = sum(sum(i.severity == "warning" for i in r.issues) for r in reports)
    lines = [
        "# SVG 路由批量校验报告",
        "",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 文件数：{len(reports)}",
        f"- 阻断问题：{total_errors}",
        f"- 警告问题：{total_warnings}",
        f"- 主干阈值：stroke-width ≥ {config['main_stroke_width']}；箭头额外间隙 {config['arrow_extra_clearance']}",
        "",
        "| 文件 | 状态 | 箭头数 | 主干数 | 错误 | 警告 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for report in reports:
        errors = sum(i.severity == "error" for i in report.issues)
        warnings = sum(i.severity == "warning" for i in report.issues)
        name = Path(report.path).name
        lines.append(f"| `{name}` | {report.status} | {report.arrow_paths} | {report.main_paths} | {errors} | {warnings} |")

    lines.extend(["", "## 问题明细", ""])
    for report in reports:
        name = Path(report.path).name
        lines.append(f"### {name}")
        if not report.issues:
            lines.append("- 未发现当前规则覆盖的几何问题。")
            lines.append("")
            continue
        shown = report.issues[:max_issues]
        for issue in shown:
            point = ""
            if issue.point is not None:
                point = f" @ ({issue.point[0]:.1f}, {issue.point[1]:.1f})"
            paths = f" paths={issue.paths}" if issue.paths is not None else ""
            lines.append(f"- **[{issue.severity}]** `{issue.code}`{paths}{point}：{issue.message}")
        if len(report.issues) > max_issues:
            lines.append(f"- ……其余 {len(report.issues) - max_issues} 条见 JSON 报告。")
        lines.append("")

    lines.extend([
        "## 未覆盖项",
        "",
        "- 标签是否居中、是否归属正确边，以及标签与文字的碰撞；",
        "- 菱形、图片、泳道背景和非矩形自定义节点的穿框识别；",
        "- 箭头是否精确落在目标端口，以及颜色业务语义、绕行是否符合设计意图；",
        "- 边数量与业务边表一致性；",
        "- 手工拖动后的 from→to 语义反解。",
        "",
        "这些项目仍需结合渲染图和源边表人工复核。",
        "",
    ])
    return "\n".join(lines)


def write_markdown(reports: list[FileReport], config: dict, output: Path, max_issues: int = 200):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_markdown(reports, config, max_issues), encoding="utf-8")