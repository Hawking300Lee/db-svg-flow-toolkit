# -*- coding: utf-8 -*-
"""命令行入口：文件扫描、参数解析与退出码。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from .checks import validate_svg
from .config import find_config, load_config
from .reporting import write_json, write_markdown
from .version import __version__


def collect_svg_files(paths: list[Path], pattern: str) -> list[Path]:
    """展开输入路径为去重、排序后的绝对 SVG 文件列表；无效路径打印到 stderr。"""
    files: list[Path] = []
    for raw in paths:
        path = raw.resolve()
        if path.is_file() and path.suffix.lower() == ".svg":
            files.append(path)
        elif path.is_dir():
            files.extend(sorted(path.rglob(pattern)))
        else:
            print(f"[skip] 路径不存在或不是 SVG: {raw}", file=sys.stderr)
    return sorted(set(files))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="校验最终 SVG 流程图的箭头交叉、安全距离和共线重叠。"
    )
    parser.add_argument("paths", nargs="+", help="SVG 文件或包含 SVG 的目录")
    parser.add_argument("--pattern", default="**/*.svg", help="目录递归匹配模式，默认 **/*.svg")
    parser.add_argument(
        "--config",
        type=Path,
        help="JSON 规则配置；未指定时从首个输入向上查找 .db-svg-flow-toolkit.json（兼容旧名 .svg-route-guard.json）",
    )
    parser.add_argument("--json-out", type=Path, help="JSON 报告输出路径")
    parser.add_argument("--md-out", type=Path, help="Markdown 报告输出路径")
    parser.add_argument("--max-issues", type=int, default=200, help="Markdown 单文件最多展示问题数")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    first = Path(args.paths[0])
    config_path = args.config
    if config_path is None and first.exists():
        config_path = find_config(first)
    config = load_config(config_path)

    files = collect_svg_files([Path(p) for p in args.paths], args.pattern)
    if not files:
        print("未找到 SVG 文件", file=sys.stderr)
        return 2

    reports = [validate_svg(path, config) for path in files]

    for report in reports:
        errors = sum(i.severity == "error" for i in report.issues)
        warnings = sum(i.severity == "warning" for i in report.issues)
        print(f"{Path(report.path).name}: status={report.status}, "
              f"arrows={report.arrow_paths}, main={report.main_paths}, "
              f"errors={errors}, warnings={warnings}")

    if args.json_out:
        write_json(reports, config, args.json_out)
        print(f"json report: {args.json_out}")
    if args.md_out:
        write_markdown(reports, config, args.md_out, args.max_issues)
        print(f"markdown report: {args.md_out}")

    return 1 if any(r.status == "error" for r in reports) else 0