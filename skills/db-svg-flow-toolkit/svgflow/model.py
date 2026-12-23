# -*- coding: utf-8 -*-
"""校验用的数据结构；to_dict() 输出即稳定的 JSON 报告结构。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Segment:
    a: tuple[float, float]
    b: tuple[float, float]

    @property
    def is_final(self) -> bool:
        return False


@dataclass
class Edge:
    path_index: int
    element_index: int
    d: str
    stroke_width: float
    is_main: bool
    marker_id: str
    arrow_tail_len: float
    points: list[tuple[float, float]]
    segments: list[tuple[tuple[float, float], tuple[float, float]]]
    end: tuple[float, float]
    data_from: str = ""
    data_to: str = ""


@dataclass
class Issue:
    severity: str
    code: str
    message: str
    paths: Optional[list[int]] = None
    point: Optional[tuple[float, float]] = None
    distance: Optional[float] = None
    safe_distance: Optional[float] = None
    length: Optional[float] = None
    node_rect: Optional[tuple[float, float, float, float]] = None

    def to_dict(self):
        data = {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
        }
        if self.paths is not None:
            data["paths"] = self.paths
        if self.point is not None:
            data["point"] = [round(self.point[0], 1), round(self.point[1], 1)]
        if self.distance is not None:
            data["distance"] = round(self.distance, 1)
        if self.safe_distance is not None:
            data["safe_distance"] = round(self.safe_distance, 1)
        if self.length is not None:
            data["length"] = round(self.length, 1)
        if self.node_rect is not None:
            data["node_rect"] = [round(v, 1) for v in self.node_rect]
        return data


@dataclass
class FileReport:
    path: str
    status: str = "pass"
    arrow_paths: int = 0
    main_paths: int = 0
    issues: list[Issue] = field(default_factory=list)

    def add(self, issue: Issue):
        if issue.severity == "off":
            return
        self.issues.append(issue)
        if issue.severity == "error":
            self.status = "error"
        elif issue.severity == "warning" and self.status != "error":
            self.status = "warning"

    def to_dict(self):
        errors = sum(i.severity == "error" for i in self.issues)
        warnings = sum(i.severity == "warning" for i in self.issues)
        return {
            "path": self.path,
            "status": self.status,
            "arrow_paths": self.arrow_paths,
            "main_paths": self.main_paths,
            "error_count": errors,
            "warning_count": warnings,
            "issues": [i.to_dict() for i in self.issues],
        }