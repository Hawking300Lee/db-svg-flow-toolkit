# -*- coding: utf-8 -*-
"""svgflow：db-svg-flow-toolkit 的共享几何/布线校验库。

公开 API 分为四组：
- 配置：load_config、find_config、deep_merge、DEFAULT_CONFIG；
- 几何与解析：parse_path_points、seg_intersection、collinear_overlap、
  segment_crosses_rect、is_orthogonal_segment、arrow_tail_length、distance；
- 校验：validate_svg（返回 FileReport）；
- 报告：build_json_payload、build_markdown、write_json、write_markdown。

库本身不修改输入 SVG；CLI 位于 scripts/svg_route_guard.py。
"""
from .version import __version__
from .config import (
    CONFIG_FILENAMES,
    DEFAULT_CONFIG,
    deep_merge,
    find_config,
    load_config,
)
from .model import Edge, FileReport, Issue, Segment
from .geometry import (
    arrow_tail_length,
    collinear_overlap,
    distance,
    is_orthogonal_segment,
    seg_intersection,
    segment_crosses_rect,
)
from .parsing import (
    SVG_NS,
    collect_edges,
    collect_node_rects,
    load_markers,
    parse_path_points,
    parse_svg,
)
from .checks import validate_svg
from .reporting import (
    TOOL_NAME,
    build_json_payload,
    build_markdown,
    write_json,
    write_markdown,
)

__all__ = [
    "__version__",
    "CONFIG_FILENAMES",
    "DEFAULT_CONFIG",
    "TOOL_NAME",
    "Edge",
    "FileReport",
    "Issue",
    "Segment",
    "arrow_tail_length",
    "build_json_payload",
    "build_markdown",
    "collinear_overlap",
    "collect_edges",
    "collect_node_rects",
    "deep_merge",
    "distance",
    "find_config",
    "is_orthogonal_segment",
    "load_config",
    "load_markers",
    "parse_path_points",
    "parse_svg",
    "seg_intersection",
    "segment_crosses_rect",
    "validate_svg",
    "write_json",
    "write_markdown",
]