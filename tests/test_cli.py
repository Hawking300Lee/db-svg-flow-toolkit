# -*- coding: utf-8 -*-
"""CLI 回归测试：退出码、报告字段、配置自动发现与目录扫描。"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "db-svg-flow-toolkit"
EXAMPLE = ROOT / "examples" / "minimal-flow.svg"

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from svgflow.cli import main  # noqa: E402


def run_cli(argv):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for p in sorted(self.tmp.rglob("*"), key=lambda x: len(x.parts), reverse=True):
            if p.is_file():
                p.unlink(missing_ok=True)
            elif p.is_dir():
                p.rmdir()
        self.tmp.rmdir()

    def test_example_passes_and_writes_reports(self):
        json_out = self.tmp / "out" / "report.json"
        md_out = self.tmp / "out" / "report.md"
        code, stdout, _ = run_cli([str(EXAMPLE), "--json-out", str(json_out), "--md-out", str(md_out)])
        self.assertEqual(code, 0)
        self.assertIn("status=pass", stdout)
        payload = json.loads(json_out.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], "0.4.0")
        self.assertEqual(payload["summary"]["status"], "pass")
        self.assertEqual(payload["summary"]["files"], 1)
        self.assertIn("minimal-flow.svg", md_out.read_text(encoding="utf-8"))

    def test_missing_input_returns_2(self):
        code, _, stderr = run_cli([str(self.tmp / "nope.svg")])
        self.assertEqual(code, 2)
        self.assertIn("未找到 SVG 文件", stderr)

    def test_broken_xml_returns_1(self):
        bad = self.tmp / "bad.svg"
        bad.write_text("<svg><path d='M 0 0'></svg>", encoding="utf-8")
        code, stdout, _ = run_cli([str(bad)])
        self.assertEqual(code, 1)
        self.assertIn("status=error", stdout)

    def test_discovers_project_config_upward(self):
        nested = self.tmp / "figures" / "v1"
        nested.mkdir(parents=True)
        (self.tmp / ".db-svg-flow-toolkit.json").write_text(
            json.dumps({"checks": {"diagonal_segment": "off"}}), encoding="utf-8"
        )
        diagonal = nested / "diag.svg"
        diagonal.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200">'
            '<defs><marker id="a" markerWidth="11" refX="9.2" markerUnits="strokeWidth">'
            '<path d="M0,0 L1,1"/></marker></defs>'
            '<path d="M 20 20 L 180 120" stroke-width="2" marker-end="url(#a)"/></svg>',
            encoding="utf-8",
        )
        code_off, stdout_off, _ = run_cli([str(diagonal)])
        self.assertEqual(code_off, 0, stdout_off)

        (self.tmp / ".db-svg-flow-toolkit.json").unlink()
        code_default, stdout_default, _ = run_cli([str(diagonal)])
        self.assertEqual(code_default, 1, stdout_default)

    def test_directory_scan_and_explicit_config(self):
        nested = self.tmp / "figs" / "sub"
        nested.mkdir(parents=True)
        (nested / "a.svg").write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
        cfg = self.tmp / "cfg.json"
        cfg.write_text(json.dumps({"checks": {"diagonal_segment": "off"}}), encoding="utf-8")
        json_out = self.tmp / "batch.json"
        code, stdout, _ = run_cli([str(self.tmp / "figs"), "--config", str(cfg), "--json-out", str(json_out)])
        self.assertEqual(code, 0, stdout)
        payload = json.loads(json_out.read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["files"], 1)
        self.assertEqual(payload["config"]["checks"]["diagonal_segment"], "off")


if __name__ == "__main__":
    unittest.main()