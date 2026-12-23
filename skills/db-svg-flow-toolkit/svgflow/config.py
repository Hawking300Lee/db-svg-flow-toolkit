# -*- coding: utf-8 -*-
"""规则配置的默认值、深度合并与向上查找。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Union

DEFAULT_CONFIG = {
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
        "repeated_pair_crossing": "warning",
    },
    "node_detection": {
        "enabled": True,
        "min_width": 120.0,
        "min_height": 44.0,
        "max_width": 1200.0,
        "max_height": 420.0,
        "min_stroke_width": 1.0,
        "min_cross_length": 12.0,
        "boundary_tolerance": 3.0,
    },
    "layout": {
        "center_gap": 88,
        "note": "布局参数供共享布局库/后续校验扩展使用；当前 CLI 不强制所有图使用同一三栏坐标。",
    },
}

CONFIG_FILENAMES = (".db-svg-flow-toolkit.json", ".svg-route-guard.json")


def deep_merge(base: dict, override: dict) -> dict:
    """递归合并配置；override 中的标量与列表覆盖 base，不修改入参。"""
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(path: Optional[Union[str, Path]]) -> dict:
    """加载配置并与默认值深度合并；path 为 None 时返回默认配置副本。"""
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    if path:
        user_config = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        config = deep_merge(config, user_config)
    return config


def find_config(start: Union[str, Path]) -> Optional[Path]:
    """从输入文件/目录所在位置向上查找首个项目级配置文件。"""
    current = Path(start)
    current = current if current.is_dir() else current.parent
    for directory in [current, *current.parents]:
        for filename in CONFIG_FILENAMES:
            candidate = directory / filename
            if candidate.exists():
                return candidate
    return None