# -*- coding: utf-8 -*-
"""单文件 SVG 路由几何校验。"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

from .config import load_config
from .geometry import (
    collinear_overlap,
    distance,
    is_orthogonal_segment,
    seg_intersection,
    segment_crosses_rect,
)
from .model import FileReport, Issue
from .parsing import collect_edges, collect_node_rects
import xml.etree.ElementTree as ET


def validate_svg(
    svg_path: Union[str, Path],
    config: Optional[dict] = None,
) -> FileReport:
    """校验单个 SVG 文件，返回 FileReport。

    config 为 None 时使用内置默认配置；传入 dict 时按传入值执行（调用方通常
    先用 load_config() 合并项目配置）。本函数只读输入文件，不修改 SVG。
    """
    svg_path = Path(svg_path)
    if config is None:
        config = load_config(None)

    report = FileReport(path=str(svg_path))
    checks = config["checks"]

    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
    except Exception as exc:  # XML 解析失败必须阻断
        severity = checks.get("xml_parse", "error")
        report.add(Issue(severity, "xml_parse", f"XML 解析失败: {exc}"))
        return report

    edges = collect_edges(root, config)
    node_rects = collect_node_rects(root, config)
    report.arrow_paths = len(edges)
    report.main_paths = sum(e.is_main for e in edges)

    ortho_tol = float(config["orthogonal_tolerance"])
    overlap_min = float(config["overlap_min_length"])
    extra_clearance = float(config["arrow_extra_clearance"])
    repeat_limit = int(config["crossing_pair_warn_count"])

    # 斜线检查
    diag_severity = checks.get("diagonal_segment", "error")
    if diag_severity != "off":
        for edge in edges:
            for si, (a, b) in enumerate(edge.segments):
                if not is_orthogonal_segment(a, b, ortho_tol):
                    report.add(Issue(
                        diag_severity,
                        "diagonal_segment",
                        f"路径 {edge.path_index} 第 {si + 1} 段不是水平/垂直线",
                        paths=[edge.path_index],
                        point=b,
                    ))

    node_cross_severity = checks.get("edge_crosses_node", "error")
    if node_cross_severity != "off":
        detection = config.get("node_detection", {})
        min_node_cross = float(detection.get("min_cross_length", 12))
        boundary_tol = float(detection.get("boundary_tolerance", 3))
        for edge in edges:
            for segment_index, (a, b) in enumerate(edge.segments):
                for rect in node_rects:
                    hit_node = segment_crosses_rect(
                        a, b, rect, min_node_cross, boundary_tol
                    )
                    if hit_node is None:
                        continue
                    point, inside_length = hit_node
                    x, y, w, h = rect
                    report.add(Issue(
                        node_cross_severity,
                        "edge_crosses_node",
                        f"路径 {edge.path_index} 第 {segment_index + 1} 段横穿节点卡片 "
                        f"({x:.0f},{y:.0f},{w:.0f}×{h:.0f})，内部长度 {inside_length:.0f}",
                        paths=[edge.path_index],
                        point=point,
                        length=inside_length,
                        node_rect=rect,
                    ))

    crossing_count: dict[tuple[int, int], int] = {}

    for i in range(len(edges)):
        for j in range(i + 1, len(edges)):
            e1, e2 = edges[i], edges[j]
            pair = (e1.path_index, e2.path_index)

            for si, (a, b) in enumerate(e1.segments):
                for sj, (c, d) in enumerate(e2.segments):
                    hit = seg_intersection(a, b, c, d)
                    if hit:
                        hx, hy, _, _ = hit
                        point = (hx, hy)
                        crossing_count[pair] = crossing_count.get(pair, 0) + 1

                        final1 = si == len(e1.segments) - 1
                        final2 = sj == len(e2.segments) - 1
                        dist1 = distance(point, e1.end) if final1 else None
                        dist2 = distance(point, e2.end) if final2 else None
                        main_involved = e1.is_main or e2.is_main

                        # 近箭头交叉：按被侵入箭头自身的线宽和 marker 计算。
                        for edge, dist_to_end, is_final in (
                            (e1, dist1, final1),
                            (e2, dist2, final2),
                        ):
                            if not is_final or dist_to_end is None:
                                continue
                            safe_distance = edge.arrow_tail_len + extra_clearance
                            if dist_to_end >= safe_distance:
                                continue
                            if edge.is_main:
                                severity = checks.get("main_near_arrow", "error")
                                code = "main_near_arrow"
                            else:
                                severity = checks.get("side_near_arrow", "warning")
                                code = "side_near_arrow"
                            if severity != "off":
                                report.add(Issue(
                                    severity,
                                    code,
                                    f"路径 {edge.path_index} 箭头安全距离不足："
                                    f"交叉点距终点 {dist_to_end:.1f}，阈值 {safe_distance:.1f}",
                                    paths=list(pair),
                                    point=point,
                                    distance=dist_to_end,
                                    safe_distance=safe_distance,
                                ))

                        # 普通交叉只作分级提示；近箭头问题已单独记录，避免重复刷屏。
                        near_any_arrow = any(
                            final and dist is not None
                            and dist < edge.arrow_tail_len + extra_clearance
                            for edge, dist, final in (
                                (e1, dist1, final1),
                                (e2, dist2, final2),
                            )
                        )
                        if not near_any_arrow:
                            if main_involved:
                                severity = checks.get("main_crossing", "warning")
                            else:
                                severity = checks.get("side_crossing", "warning")
                            if severity != "off":
                                level = "主干相关" if main_involved else "侧栏"
                                report.add(Issue(
                                    severity,
                                    "ordinary_crossing",
                                    f"{level}路径 {pair[0]} 与 {pair[1]} 在空白通道交叉",
                                    paths=list(pair),
                                    point=point,
                                ))

                    overlap = collinear_overlap(a, b, c, d)
                    if overlap:
                        p1, p2 = overlap
                        overlap_len = distance(p1, p2)
                        if overlap_len > overlap_min:
                            severity = checks.get("collinear_overlap", "error")
                            if severity != "off":
                                report.add(Issue(
                                    severity,
                                    "collinear_overlap",
                                    f"路径 {pair[0]} 与 {pair[1]} 存在 {overlap_len:.1f} 单位共线/重叠",
                                    paths=list(pair),
                                    point=p1,
                                    length=overlap_len,
                                ))

    repeat_severity = checks.get("repeated_pair_crossing", "warning")
    if repeat_severity != "off":
        for pair, count in crossing_count.items():
            if count > repeat_limit:
                report.add(Issue(
                    repeat_severity,
                    "repeated_pair_crossing",
                    f"同一对路径 {pair[0]}、{pair[1]} 交叉 {count} 次，应检查是否存在不必要重复跨越",
                    paths=list(pair),
                ))

    return report