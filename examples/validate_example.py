# -*- coding: utf-8 -*-
"""共享库调用示例：校验 examples/minimal-flow.svg 并输出摘要。

运行：
    python examples/validate_example.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "db-svg-flow-toolkit"
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

import svgflow  # noqa: E402


def main() -> int:
    example = ROOT / "examples" / "minimal-flow.svg"
    config = svgflow.load_config(None)
    report = svgflow.validate_svg(example, config)

    print(f"svgflow {svgflow.__version__}")
    print(f"{example.name}: status={report.status}, arrows={report.arrow_paths}, main={report.main_paths}")
    for issue in report.issues:
        print(f"  [{issue.severity}] {issue.code}: {issue.message}")

    payload = svgflow.build_json_payload([report], config)
    print(f"json summary: {payload['summary']}")
    return 1 if report.status == "error" else 0


if __name__ == "__main__":
    raise SystemExit(main())