#!/usr/bin/env python3
"""Fail when any modbus_manager module is at or below 95 percent coverage."""

from __future__ import annotations

import json
import sys
from pathlib import Path

THRESHOLD = 95.0
PREFIX = "custom_components/modbus_manager/"


def main(argv: list[str]) -> int:
    report = Path(argv[1] if len(argv) > 1 else "coverage.json")
    data = json.loads(report.read_text(encoding="utf-8"))
    failures: list[str] = []
    checked = 0
    for path, info in sorted(data.get("files", {}).items()):
        normalized = path.replace("\\", "/")
        if PREFIX not in normalized or not normalized.endswith(".py"):
            continue
        checked += 1
        summary = info["summary"]
        percent = float(summary["percent_covered"])
        if percent <= THRESHOLD:
            failures.append(
                f"{normalized}: {percent:.3f}% "
                f"({summary['num_statements']} statements, "
                f"{summary['missing_lines']} missed)"
            )
    if checked == 0:
        print("No modbus_manager modules found in the coverage report.")
        return 1
    if failures:
        print("Modules at or below 95 percent:")
        for line in failures:
            print(f"  {line}")
        return 1
    print(f"{checked} modules are above 95 percent.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
