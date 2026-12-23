# -*- coding: utf-8 -*-
"""
db-svg-flow-toolkit / svg-flow-guard：流程图 SVG 成品几何校验 CLI。

v0.4.0 起实现已抽取到同目录上层的 svgflow 共享库；本脚本仅保留命令行入口，
并继续导出旧模块级名称，保证旧调用方式（import 本脚本或直接运行）兼容。

直接解析最终 SVG 中带 marker-end 的路径，不依赖生成脚本内部路由表。
可几何判定的问题自动检查；标签语义、颜色业务含义和美观仍需人工复核。
"""
from __future__ import annotations

import sys
from pathlib import Path

_SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(_SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(_SKILL_ROOT))

from svgflow import (  # noqa: E402,F401  （兼容旧导入路径）
    CONFIG_FILENAMES,
    DEFAULT_CONFIG,
    TOOL_NAME,
    Edge,
    FileReport,
    Issue,
    Segment,
    __version__,
    arrow_tail_length,
    build_json_payload,
    build_markdown,
    collinear_overlap,
    collect_edges,
    collect_node_rects,
    deep_merge,
    distance,
    find_config,
    is_orthogonal_segment,
    load_config,
    load_markers,
    parse_path_points,
    parse_svg,
    seg_intersection,
    segment_crosses_rect,
    validate_svg,
    write_json,
    write_markdown,
)
from svgflow.cli import collect_svg_files, main  # noqa: E402,F401

# v0.3.0 模块中存在的正则常量，保留以兼容可能的旧引用。
from svgflow.parsing import PATH_NUMBER_RE, TOKEN_RE, SVG_NS  # noqa: E402,F401

if __name__ == "__main__":
    raise SystemExit(main())