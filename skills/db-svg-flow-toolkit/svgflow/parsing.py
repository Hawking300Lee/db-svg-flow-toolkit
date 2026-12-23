# -*- coding: utf-8 -*-
"""SVG 路径解析与边/节点矩形采集。"""
from __future__ import annotations

import re
from typing import Union
from pathlib import Path
import xml.etree.ElementTree as ET

from .geometry import arrow_tail_length, Rect
from .model import Edge

SVG_NS = "{http://www.w3.org/2000/svg}"
PATH_NUMBER_RE = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
TOKEN_RE = re.compile(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


SUPPORTED_COMMANDS = set("MmLlHhVvZzCcSsQqTt")
DEFAULT_CURVE_STEPS = 8


def _flatten_cubic(p0, c1, c2, p3, steps):
    """把三次贝塞尔曲线等参数采样为折线点（含终点，不含起点）。"""
    points = []
    x0, y0 = p0
    x1, y1 = c1
    x2, y2 = c2
    x3, y3 = p3
    for step in range(1, steps + 1):
        t = step / steps
        mt = 1 - t
        x = (mt ** 3) * x0 + 3 * (mt ** 2) * t * x1 + 3 * mt * (t ** 2) * x2 + (t ** 3) * x3
        y = (mt ** 3) * y0 + 3 * (mt ** 2) * t * y1 + 3 * mt * (t ** 2) * y2 + (t ** 3) * y3
        points.append((x, y))
    return points


def _flatten_quadratic(p0, c, p2, steps):
    """把二次贝塞尔曲线等参数采样为折线点（含终点，不含起点）。"""
    points = []
    x0, y0 = p0
    x1, y1 = c
    x2, y2 = p2
    for step in range(1, steps + 1):
        t = step / steps
        mt = 1 - t
        x = (mt ** 2) * x0 + 2 * mt * t * x1 + (t ** 2) * x2
        y = (mt ** 2) * y0 + 2 * mt * t * y1 + (t ** 2) * y2
        points.append((x, y))
    return points


def parse_path_points(d: str, curve_steps: int = DEFAULT_CURVE_STEPS) -> list[tuple[float, float]]:
    """解析 M/L/H/V/Z 与 C/S/Q/T 贝塞尔曲线路径；Z 闭合不产生新的箭头末段。

    曲线按 curve_steps 等参数采样为折线后再交给几何校验；直线命令保持精确坐标。
    不支持的 A（椭圆弧）等命令抛出 ValueError。
    """
    steps = max(1, int(curve_steps))
    tokens = TOKEN_RE.findall(d)
    points: list[tuple[float, float]] = []
    i = 0
    cmd = ""
    x = y = 0.0
    start_x = start_y = 0.0
    # 记录上一段曲线类型与最后一个控制点，用于 S/T 的镜像控制点规则。
    last_cmd = ""
    last_cubic_ctrl: tuple[float, float] | None = None
    last_quad_ctrl: tuple[float, float] | None = None

    def number() -> float:
        nonlocal i
        value = float(tokens[i])
        i += 1
        return value

    while i < len(tokens):
        token = tokens[i]
        if token.isalpha():
            if token not in SUPPORTED_COMMANDS:
                raise ValueError(f"暂不支持的路径命令: {token}")
            cmd = token
            i += 1
            if cmd in {"Z", "z"}:
                x, y = start_x, start_y
                last_cmd = cmd
                continue

        if cmd in {"M", "m"}:
            nx, ny = number(), number()
            if cmd == "m" and points:
                nx += x
                ny += y
            x, y = nx, ny
            start_x, start_y = x, y
            points.append((x, y))
            last_cmd = cmd
            cmd = "L" if cmd == "M" else "l"
        elif cmd in {"L", "l"}:
            nx, ny = number(), number()
            if cmd == "l":
                nx += x
                ny += y
            x, y = nx, ny
            points.append((x, y))
            last_cmd = cmd
        elif cmd in {"H", "h"}:
            nx = number()
            if cmd == "h":
                nx += x
            x = nx
            points.append((x, y))
            last_cmd = cmd
        elif cmd in {"V", "v"}:
            ny = number()
            if cmd == "v":
                ny += y
            y = ny
            points.append((x, y))
            last_cmd = cmd
        elif cmd in {"C", "c"}:
            c1 = (number(), number())
            c2 = (number(), number())
            end = (number(), number())
            if cmd == "c":
                c1 = (x + c1[0], y + c1[1])
                c2 = (x + c2[0], y + c2[1])
                end = (x + end[0], y + end[1])
            points.extend(_flatten_cubic((x, y), c1, c2, end, steps))
            x, y = end
            last_cubic_ctrl = c2
            last_cmd = cmd
        elif cmd in {"S", "s"}:
            if last_cmd in {"C", "c", "S", "s"} and last_cubic_ctrl is not None:
                c1 = (2 * x - last_cubic_ctrl[0], 2 * y - last_cubic_ctrl[1])
            else:
                c1 = (x, y)
            c2 = (number(), number())
            end = (number(), number())
            if cmd == "s":
                c2 = (x + c2[0], y + c2[1])
                end = (x + end[0], y + end[1])
            points.extend(_flatten_cubic((x, y), c1, c2, end, steps))
            x, y = end
            last_cubic_ctrl = c2
            last_cmd = cmd
        elif cmd in {"Q", "q"}:
            c = (number(), number())
            end = (number(), number())
            if cmd == "q":
                c = (x + c[0], y + c[1])
                end = (x + end[0], y + end[1])
            points.extend(_flatten_quadratic((x, y), c, end, steps))
            x, y = end
            last_quad_ctrl = c
            last_cmd = cmd
        elif cmd in {"T", "t"}:
            if last_cmd in {"Q", "q", "T", "t"} and last_quad_ctrl is not None:
                c = (2 * x - last_quad_ctrl[0], 2 * y - last_quad_ctrl[1])
            else:
                c = (x, y)
            end = (number(), number())
            if cmd == "t":
                end = (x + end[0], y + end[1])
            points.extend(_flatten_quadratic((x, y), c, end, steps))
            x, y = end
            last_quad_ctrl = c
            last_cmd = cmd
        else:
            # 走到这里说明路径缺少起始 M/m 命令。
            raise ValueError(f"路径缺少有效命令: {cmd!r}")

    return points


def load_markers(root) -> dict:
    """读取 SVG <marker> 的 refX、markerWidth 与 markerUnits。"""
    markers = {}
    for el in root.iter(f"{SVG_NS}marker"):
        mid = el.attrib.get("id")
        if not mid:
            continue
        try:
            markers[mid] = {
                "ref_x": float(el.attrib.get("refX", 9.2)),
                "width": float(el.attrib.get("markerWidth", 11)),
                "units": el.attrib.get("markerUnits", "strokeWidth"),
            }
        except ValueError:
            markers[mid] = {
                "ref_x": 9.2,
                "width": 11.0,
                "units": "strokeWidth",
            }
    return markers


def collect_node_rects(root, config: dict) -> list[Rect]:
    """收集叶子节点卡片矩形。

    当前许多生成器把节点拍平成 rect/text，没有稳定的 g.node/data-node-id。
    因此先用尺寸、描边和填充排除画布、泳道背景和小徽标；后续若生成器补了
    语义分组，应优先使用 g.node > rect。
    """
    nd = config.get("node_detection", {})
    if not nd.get("enabled", True):
        return []

    min_w = float(nd.get("min_width", 120))
    min_h = float(nd.get("min_height", 44))
    max_w = float(nd.get("max_width", 1200))
    max_h = float(nd.get("max_height", 420))
    min_stroke = float(nd.get("min_stroke_width", 1.0))
    rects: list[Rect] = []

    for el in root.iter(f"{SVG_NS}rect"):
        try:
            x = float(el.attrib.get("x", 0))
            y = float(el.attrib.get("y", 0))
            w = float(el.attrib.get("width", 0))
            h = float(el.attrib.get("height", 0))
            stroke_width = float(el.attrib.get("stroke-width", 0))
        except (TypeError, ValueError):
            continue

        fill = (el.attrib.get("fill") or "").strip().lower()
        stroke = (el.attrib.get("stroke") or "").strip().lower()
        if fill == "none" or stroke == "none":
            continue
        if not (min_w <= w <= max_w and min_h <= h <= max_h):
            continue
        if stroke_width < min_stroke:
            continue
        rects.append((x, y, w, h))

    # 去掉完全重复的背景/描边层，保留唯一几何卡片。
    return sorted(set(rects))


def collect_edges(root, config: dict) -> list[Edge]:
    """采集所有带 marker-end 的路径并计算线宽、主干归属和箭头尾部长度。"""
    markers = load_markers(root)
    edges: list[Edge] = []
    main_width = float(config["main_stroke_width"])
    default_ref_x = float(config["default_marker_ref_x"])
    default_units = config["default_marker_units"]

    for element_index, el in enumerate(root.iter(f"{SVG_NS}path")):
        d = el.attrib.get("d", "")
        marker = el.attrib.get("marker-end", "")
        if not d or "url(#" not in marker:
            continue
        match = re.search(r"url\(#([^)]+)\)", marker)
        marker_id = match.group(1) if match else ""
        try:
            stroke_width = float(el.attrib.get("stroke-width", 1.0))
        except ValueError:
            stroke_width = 1.0

        try:
            points = parse_path_points(d)
        except ValueError:
            continue
        if len(points) < 2:
            continue

        segments = list(zip(points, points[1:]))
        marker_info = markers.get(marker_id, {})
        ref_x = float(marker_info.get("ref_x", default_ref_x))
        units = marker_info.get("units", default_units)

        data_from = el.attrib.get("data-from", "")
        data_to = el.attrib.get("data-to", "")
        # ElementTree 没有 parent 指针；data-* 通常直接在 path 或同组 g 上。
        if not data_from:
            for group in root.iter(f"{SVG_NS}g"):
                if el in list(group):
                    data_from = group.attrib.get("data-from", "")
                    data_to = group.attrib.get("data-to", "")
                    if data_from:
                        break

        edges.append(Edge(
            path_index=element_index,
            element_index=element_index,
            d=d,
            stroke_width=stroke_width,
            is_main=stroke_width >= main_width,
            marker_id=marker_id,
            arrow_tail_len=arrow_tail_length(ref_x, stroke_width, units),
            points=points,
            segments=segments,
            end=points[-1],
            data_from=data_from,
            data_to=data_to,
        ))
    return edges


def parse_svg(svg_path: Union[str, Path]):
    """解析 SVG 并返回根元素；解析失败抛出原始异常，由校验层转成 Issue。"""
    return ET.parse(Path(svg_path)).getroot()