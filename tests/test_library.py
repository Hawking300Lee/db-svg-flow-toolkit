# -*- coding: utf-8 -*-
"""共享库 svgflow 的单元测试：几何基元、配置、校验与报告构建。"""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "db-svg-flow-toolkit"
SCRIPT = SKILL_ROOT / "scripts" / "svg_route_guard.py"
EXAMPLE = ROOT / "examples" / "minimal-flow.svg"

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

import svgflow  # noqa: E402


def make_svg(paths: str = "", body: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="500" height="400">
  <defs>
    <marker id="arrow" markerWidth="11" markerHeight="11" refX="9.2" refY="5"
            orient="auto" markerUnits="strokeWidth">
      <path d="M0,0 L10,5 L0,10 Z"/>
    </marker>
    <marker id="arrow-user" markerWidth="11" markerHeight="11" refX="10" refY="5"
            orient="auto" markerUnits="userSpaceOnUse">
      <path d="M0,0 L10,5 L0,10 Z"/>
    </marker>
  </defs>
  {body}
  {paths}
</svg>'''


class TempSvgMixin:
    def write_temp(self, text: str, suffix: str = ".svg") -> Path:
        tmp = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8")
        tmp.write(text)
        tmp.close()
        path = Path(tmp.name)
        self.addCleanup(path.unlink, missing_ok=True)
        return path


class PublicApiTests(TempSvgMixin, unittest.TestCase):
    def test_version_is_0_4_0(self):
        self.assertEqual(svgflow.__version__, "0.4.0")

    def test_public_exports_exist(self):
        for name in (
            "validate_svg", "load_config", "parse_path_points",
            "seg_intersection", "collinear_overlap", "segment_crosses_rect",
            "is_orthogonal_segment", "arrow_tail_length",
            "build_json_payload", "build_markdown",
        ):
            self.assertIn(name, svgflow.__all__)
            self.assertTrue(hasattr(svgflow, name), name)

    def test_legacy_script_reexports_same_objects(self):
        spec = importlib.util.spec_from_file_location("legacy_guard_check", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        assert spec.loader is not None
        spec.loader.exec_module(module)
        try:
            self.assertEqual(module.__version__, svgflow.__version__)
            self.assertIs(module.validate_svg, svgflow.validate_svg)
            self.assertIs(module.Edge, svgflow.Edge)
            self.assertIs(module.load_config, svgflow.load_config)
            self.assertTrue(hasattr(module, "main"))
            self.assertTrue(hasattr(module, "collect_svg_files"))
        finally:
            sys.modules.pop(spec.name, None)


class GeometryTests(unittest.TestCase):
    def test_parse_path_points_absolute_and_relative(self):
        points = svgflow.parse_path_points("M 10 20 L 30 20 h 10 v 15 l -5 0 z")
        self.assertEqual(points, [(10, 20), (30, 20), (40, 20), (40, 35), (35, 35)])

    def test_parse_path_points_supports_scientific_notation(self):
        points = svgflow.parse_path_points("M1e1,2e1 L 3e1 2e1")
        self.assertEqual(points, [(10.0, 20.0), (30.0, 20.0)])

    def test_parse_path_points_flattens_cubic_curve_to_endpoint(self):
        points = svgflow.parse_path_points(
            "M 0 0 C 10 0 20 0 30 0", curve_steps=4
        )
        # 起点 + 4 个采样点，最后一点与三次贝塞尔终点重合
        self.assertEqual(len(points), 5)
        self.assertAlmostEqual(points[-1][0], 30.0)
        self.assertAlmostEqual(points[-1][1], 0.0)

    def test_parse_path_points_rejects_unsupported_arc(self):
        with self.assertRaises(ValueError):
            svgflow.parse_path_points("M 0 0 A 10 10 0 0 1 20 20")

    def test_seg_intersection_interior_and_parallel(self):
        hit = svgflow.seg_intersection((0, 0), (100, 0), (50, -10), (50, 10))
        self.assertIsNotNone(hit)
        self.assertAlmostEqual(hit[0], 50.0)
        self.assertAlmostEqual(hit[1], 0.0)
        self.assertIsNone(svgflow.seg_intersection((0, 0), (100, 0), (0, 5), (100, 5)))
        # 端点相接不算内部交叉
        self.assertIsNone(svgflow.seg_intersection((0, 0), (100, 0), (100, 0), (100, 50)))

    def test_collinear_overlap_interval(self):
        overlap = svgflow.collinear_overlap((0, 0), (100, 0), (40, 0), (160, 0))
        self.assertIsNotNone(overlap)
        self.assertAlmostEqual(overlap[0][0], 40.0)
        self.assertAlmostEqual(overlap[1][0], 100.0)
        self.assertIsNone(svgflow.collinear_overlap((0, 0), (100, 0), (120, 0), (160, 0)))

    def test_segment_crosses_rect_and_boundary_cases(self):
        rect = (150, 80, 200, 100)
        crossed = svgflow.segment_crosses_rect((80, 130), (420, 130), rect, 12, 3)
        self.assertIsNotNone(crossed)
        point, inside = crossed
        self.assertAlmostEqual(point[0], 250.0)
        self.assertGreaterEqual(inside, 190)
        # 在卡片边界结束的箭头不算穿框
        self.assertIsNone(svgflow.segment_crosses_rect((80, 130), (146, 130), rect, 12, 3))
        # 从卡片内部出发的线不算“贯穿”
        self.assertIsNone(svgflow.segment_crosses_rect((200, 130), (500, 130), rect, 12, 3))

    def test_is_orthogonal_segment_tolerance(self):
        self.assertTrue(svgflow.is_orthogonal_segment((0, 0), (100, 0)))
        self.assertTrue(svgflow.is_orthogonal_segment((0, 0), (100, 0.4), tolerance=0.5))
        self.assertFalse(svgflow.is_orthogonal_segment((0, 0), (100, 5), tolerance=0.5))

    def test_arrow_tail_length_respects_units(self):
        self.assertAlmostEqual(svgflow.arrow_tail_length(9.2, 3.2, "strokeWidth"), 29.44)
        self.assertAlmostEqual(svgflow.arrow_tail_length(10.0, 3.2, "userSpaceOnUse"), 10.0)


class ConfigAndCheckTests(TempSvgMixin, unittest.TestCase):
    def test_load_config_deep_merge_does_not_mutate_defaults(self):
        tmp_dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [p.unlink(missing_ok=True) for p in tmp_dir.glob("*")] + [tmp_dir.rmdir()])
        cfg_path = tmp_dir / "custom.json"
        cfg_path.write_text(json.dumps({"checks": {"diagonal_segment": "warning"}}), encoding="utf-8")
        merged = svgflow.load_config(cfg_path)
        self.assertEqual(merged["checks"]["diagonal_segment"], "warning")
        self.assertEqual(merged["checks"]["xml_parse"], "error")
        self.assertEqual(svgflow.DEFAULT_CONFIG["checks"]["diagonal_segment"], "error")

    def test_find_config_walks_up_from_nested_dir(self):
        root = Path(tempfile.mkdtemp())
        nested = root / "a" / "b"
        nested.mkdir(parents=True)
        cfg = root / ".db-svg-flow-toolkit.json"
        cfg.write_text("{}", encoding="utf-8")
        self.addCleanup(lambda: (cfg.unlink(missing_ok=True), nested.rmdir(),
                                 nested.parent.rmdir(), root.rmdir()))
        svg = nested / "figure.svg"
        svg.write_text(make_svg(), encoding="utf-8")
        self.addCleanup(svg.unlink, missing_ok=True)
        self.assertEqual(svgflow.find_config(svg), cfg)

    def test_validate_svg_accepts_default_config_and_str_path(self):
        report = svgflow.validate_svg(str(EXAMPLE))
        self.assertEqual(report.status, "pass", [i.message for i in report.issues])
        self.assertEqual(report.arrow_paths, 1)
        self.assertEqual(report.main_paths, 1)

    def test_user_space_marker_does_not_scale_with_stroke_width(self):
        svg = make_svg(
            '<path d="M 20 100 L 180 100" stroke-width="3.2" marker-end="url(#arrow-user)"/>'
        )
        path = self.write_temp(svg)
        report = svgflow.validate_svg(path)
        self.assertEqual(report.status, "pass")
        # 用带 marker-end 的路径直接确认箭头尾部长度为 refX=10，而非 10×3.2
        import xml.etree.ElementTree as ET
        root = ET.parse(path).getroot()
        edges = svgflow.collect_edges(root, svgflow.load_config(None))
        self.assertAlmostEqual(edges[0].arrow_tail_len, 10.0)

    def test_build_json_payload_and_markdown(self):
        config = svgflow.load_config(None)
        report = svgflow.validate_svg(EXAMPLE, config)
        payload = svgflow.build_json_payload([report], config)
        self.assertEqual(payload["tool"], "db-svg-flow-toolkit/svg-flow-guard")
        self.assertEqual(payload["version"], "0.4.0")
        self.assertEqual(payload["summary"], {"files": 1, "errors": 0, "warnings": 0, "status": "pass"})
        markdown = svgflow.build_markdown([report], config)
        self.assertIn("minimal-flow.svg", markdown)
        self.assertIn("未覆盖项", markdown)


if __name__ == "__main__":
    unittest.main()