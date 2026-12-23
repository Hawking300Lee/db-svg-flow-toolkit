# -*- coding: utf-8 -*-
"""共享布线几何基元。

只处理二维正交坐标下的点、线段与矩形关系，不读写 SVG，也不依赖具体生成器。
生成器、校验器和后续自动布线模块都应复用这里的判定，避免多套阈值口径漂移。
"""
from __future__ import annotations

import math
from typing import Optional

Point = tuple[float, float]
Rect = tuple[float, float, float, float]  # (x, y, width, height)


def distance(a: Point, b: Point) -> float:
    """两点欧氏距离。"""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def is_orthogonal_segment(a: Point, b: Point, tolerance: float = 0.5) -> bool:
    """当线段同时存在超出容差的 x、y 变化时判为非正交（斜线）。"""
    return not (
        abs(b[0] - a[0]) > tolerance and abs(b[1] - a[1]) > tolerance
    )


def arrow_tail_length(ref_x: float, stroke_width: float, units: str = "strokeWidth") -> float:
    """按 marker 的 refX、markerUnits 与路径线宽计算箭头尾部长度（用户坐标）。"""
    scale = float(stroke_width) if units == "strokeWidth" else 1.0
    return float(ref_x) * scale


def seg_intersection(a: Point, b: Point, c: Point, d: Point, eps: float = 1e-7):
    """两条线段的严格内部交点；端点相接、平行或共线返回 None。

    返回 (x, y, t, u)，t、u 为交点在各自线段上的参数。
    """
    ax, ay = a
    bx, by = b
    cx, cy = c
    dx, dy = d
    rx, ry = bx - ax, by - ay
    sx, sy = dx - cx, dy - cy
    denom = rx * sy - ry * sx
    if abs(denom) < eps:
        return None
    qpx, qpy = cx - ax, cy - ay
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * ry - qpy * rx) / denom
    if eps < t < 1 - eps and eps < u < 1 - eps:
        return ax + t * rx, ay + t * ry, t, u
    return None


def collinear_overlap(a: Point, b: Point, c: Point, d: Point, eps: float = 1e-6):
    """两条共线线段的重叠区间；不共线或无正长度重叠返回 None。"""
    ax, ay = a
    bx, by = b
    cx, cy = c
    dx, dy = d
    cross1 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    cross2 = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
    if abs(cross1) > eps or abs(cross2) > eps:
        return None
    rx, ry = bx - ax, by - ay
    length2 = rx * rx + ry * ry
    if length2 < eps:
        return None
    t1 = ((cx - ax) * rx + (cy - ay) * ry) / length2
    t2 = ((dx - ax) * rx + (dy - ay) * ry) / length2
    lo = max(min(t1, t2), 0.0)
    hi = min(max(t1, t2), 1.0)
    if hi - lo <= eps:
        return None
    p1 = (ax + lo * rx, ay + lo * ry)
    p2 = (ax + hi * rx, ay + hi * ry)
    return p1, p2


def segment_crosses_rect(
    a: Point,
    b: Point,
    rect: Rect,
    min_length: float,
    tolerance: float,
) -> Optional[tuple[Point, float]]:
    """仅当线段从矩形一侧外部贯穿到另一侧外部时返回 (内部中点, 内部长度)。

    正常落在目标边界上的短箭头不会被当作穿框；终点位于矩形内部的异常箭头
    由其他端口/落点检查处理，避免与“横穿卡片”混为一谈。
    """
    x, y, w, h = rect
    x2, y2 = x + w, y + h
    ax, ay = a
    bx, by = b

    if abs(ay - by) <= 1e-6:
        yy = ay
        if not (y + 1 < yy < y2 - 1):
            return None
        left, right = sorted((ax, bx))
        if left >= x - tolerance or right <= x2 + tolerance:
            return None
        inside_left = max(left, x + 1)
        inside_right = min(right, x2 - 1)
        length = inside_right - inside_left
        if length >= min_length:
            return ((inside_left + inside_right) / 2, yy), length

    if abs(ax - bx) <= 1e-6:
        xx = ax
        if not (x + 1 < xx < x2 - 1):
            return None
        top, bottom = sorted((ay, by))
        if top >= y - tolerance or bottom <= y2 + tolerance:
            return None
        inside_top = max(top, y + 1)
        inside_bottom = min(bottom, y2 - 1)
        length = inside_bottom - inside_top
        if length >= min_length:
            return (xx, (inside_top + inside_bottom) / 2), length

    return None