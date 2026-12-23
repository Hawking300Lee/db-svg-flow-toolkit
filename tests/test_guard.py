# -*- coding: utf-8 -*-
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "db-svg-flow-toolkit" / "scripts" / "svg_route_guard.py"

spec = importlib.util.spec_from_file_location("svg_route_guard", SCRIPT)
guard = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = guard
assert spec.loader is not None
spec.loader.exec_module(guard)


def svg_with_paths(paths: str, body: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="500" height="400">
  <defs>
    <marker id="arrow" markerWidth="11" markerHeight="11" refX="9.2" refY="5"
            orient="auto" markerUnits="strokeWidth">
      <path d="M0,0 L10,5 L0,10 Z"/>
    </marker>
  </defs>
  {body}
  {paths}
</svg>'''


def write_svg(text: str) -> Path:
    tmp = tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8")
    tmp.write(text)
    tmp.close()
    return Path(tmp.name)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.config = guard.load_config(None)

    def test_orthogonal_arrow_passes(self):
        path = write_svg(svg_with_paths(
            '<path d="M 20 100 L 180 100" stroke-width="3.2" marker-end="url(#arrow)"/>'
        ))
        report = guard.validate_svg(path, self.config)
        self.assertEqual(report.arrow_paths, 1)
        self.assertEqual(report.main_paths, 1)
        self.assertEqual(report.status, "pass", [i.message for i in report.issues])

    def test_diagonal_is_error(self):
        path = write_svg(svg_with_paths(
            '<path d="M 20 20 L 180 120" stroke-width="2" marker-end="url(#arrow)"/>'
        ))
        report = guard.validate_svg(path, self.config)
        self.assertEqual(report.status, "error")
        self.assertTrue(any(i.code == "diagonal_segment" for i in report.issues))

    def test_collinear_overlap_is_error(self):
        path = write_svg(svg_with_paths(
            '<path d="M 20 100 L 220 100" stroke-width="2" marker-end="url(#arrow)"/>'
            '<path d="M 80 100 L 300 100" stroke-width="2" marker-end="url(#arrow)"/>'
        ))
        report = guard.validate_svg(path, self.config)
        self.assertEqual(report.status, "error")
        self.assertTrue(any(i.code == "collinear_overlap" for i in report.issues))

    def test_marker_threshold_scales_with_stroke_width(self):
        edge = guard.Edge(
            path_index=0,
            element_index=0,
            d="M 0 0 L 100 0",
            stroke_width=3.2,
            is_main=True,
            marker_id="arrow",
            arrow_tail_len=9.2 * 3.2,
            points=[(0, 0), (100, 0)],
            segments=[((0, 0), (100, 0))],
            end=(100, 0),
        )
        self.assertAlmostEqual(edge.arrow_tail_len, 29.44, places=2)

    def test_path_crossing_node_card_is_error(self):
        card = '<rect x="150" y="80" width="200" height="100" rx="12" stroke="#334155" stroke-width="2"/>'
        path = write_svg(svg_with_paths(
            '<path d="M 80 130 L 420 130" stroke-width="2" marker-end="url(#arrow)"/>',
            body=card,
        ))
        report = guard.validate_svg(path, self.config)
        self.assertTrue(any(i.code == "edge_crosses_node" for i in report.issues))
        self.assertEqual(report.status, "error")

    def test_path_ending_at_card_boundary_does_not_cross_node(self):
        card = '<rect x="150" y="80" width="200" height="100" rx="12" stroke="#334155" stroke-width="2"/>'
        path = write_svg(svg_with_paths(
            '<path d="M 80 130 L 146 130" stroke-width="2" marker-end="url(#arrow)"/>',
            body=card,
        ))
        report = guard.validate_svg(path, self.config)
        self.assertFalse(any(i.code == "edge_crosses_node" for i in report.issues))

    def test_large_lane_background_is_not_treated_as_node(self):
        lane = '<rect x="20" y="20" width="460" height="360" rx="18" stroke="#DDE5EF" stroke-width="1.5"/>'
        path = write_svg(svg_with_paths(
            '<path d="M 40 100 L 430 100" stroke-width="2" marker-end="url(#arrow)"/>',
            body=lane,
        ))
        report = guard.validate_svg(path, self.config)
        self.assertFalse(any(i.code == "edge_crosses_node" for i in report.issues))

    def test_broken_xml_is_error(self):
        path = write_svg('<svg><path d="M 0 0"></svg>')
        report = guard.validate_svg(path, self.config)
        self.assertEqual(report.status, "error")
        self.assertTrue(any(i.code == "xml_parse" for i in report.issues))


if __name__ == "__main__":
    unittest.main()
