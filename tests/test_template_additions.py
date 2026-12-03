"""SHx fault words and wallbox app settings added in the working tree."""

from __future__ import annotations

import ast
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "modbus_manager"
SHX = COMPONENT / "device_templates" / "sungrow_shx_dynamic.yaml"
WALLBOX = COMPONENT / "device_templates" / "sungrow_ac011e_wallbox.yaml"

FAULT_IDS = (
    "inverter_alarm_raw",
    "grid_side_fault_raw",
    "system_fault_1_raw",
    "system_fault_2_raw",
    "dc_side_fault_raw",
    "permanent_fault_raw",
    "bdc_side_fault_raw",
    "bdc_side_permanent_fault_raw",
)
WALLBOX_IDS = ("plug_and_play", "offline_charging_current", "power_limit")


def _by_uid(path: Path) -> dict:
    data = yaml.safe_load(path.read_text())
    rows = data.get("sensors", []) + data.get("controls", [])
    return {row.get("unique_id"): row for row in rows}


class TemplateAdditionTest(unittest.TestCase):
    def test_shx_fault_words_are_off_by_default(self) -> None:
        rows = _by_uid(SHX)
        for unique_id in FAULT_IDS:
            row = rows[unique_id]
            self.assertFalse(row.get("enabled_by_default", True), unique_id)
            self.assertEqual(row.get("input_type"), "input", unique_id)
            self.assertEqual(row.get("data_type"), "uint32", unique_id)
            self.assertTrue(row.get("flags"), unique_id)
        self.assertNotIn("bms_fault_2_raw", rows)

    def test_wallbox_app_settings_stay_off_the_winet_path(self) -> None:
        rows = _by_uid(WALLBOX)
        for unique_id in WALLBOX_IDS:
            row = rows[unique_id]
            self.assertFalse(row.get("enabled_by_default", True), unique_id)
            self.assertEqual(row.get("input_type"), "holding", unique_id)
            self.assertEqual(row.get("condition"), "connection_type != 'WINET'")

    def test_fault_names_exist_in_every_translation(self) -> None:
        keys = {f"shx_{unique_id}" for unique_id in FAULT_IDS}
        for language in ("en", "de", "it"):
            payload = json.loads(
                (COMPONENT / "translations" / f"{language}.json").read_text()
            )
            names = payload["entity"]["sensor"]
            missing = keys - set(names)
            self.assertFalse(missing, f"{language} missing {missing}")

    def test_pv_generation_hours_count_rises_on_the_slow_group(self) -> None:
        data = yaml.safe_load(SHX.read_text())
        row = next(
            item
            for item in data["calculated"]
            if item.get("unique_id") == "pv_generation_hours_today"
        )
        self.assertEqual(row.get("mode"), "increasing_time")
        self.assertEqual(row.get("interval"), "slow")
        self.assertIn("daily_pv_generation", row.get("source", ""))
        self.assertNotIn("state", row)


def _load_increasing_time():
    source = (COMPONENT / "calculated.py").read_text(encoding="utf-8")
    module = ast.parse(source)
    names = {
        "apply_increasing_time",
        "restored_increasing_time",
        "INCREASING_TIME_VALUE",
        "INCREASING_TIME_AT",
        "_INCREASING_TIME_EPSILON",
    }
    picked = [
        node
        for node in module.body
        if isinstance(node, (ast.FunctionDef, ast.Assign))
        and (
            (isinstance(node, ast.FunctionDef) and node.name in names)
            or (
                isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id in names for t in node.targets)
            )
        )
    ]
    namespace = {"datetime": datetime}
    exec(  # nosec B102
        compile(ast.Module(body=picked, type_ignores=[]), "increasing_time", "exec"),
        namespace,
    )
    return namespace


class IncreasingTimeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.fn = _load_increasing_time()
        self.start = datetime(2026, 12, 2, 8, 0, tzinfo=timezone.utc)

    def _at(self, minutes: float) -> datetime:
        return self.start + timedelta(minutes=minutes)

    def test_long_gap_adds_one_interval(self) -> None:
        hours, value, at = self.fn["apply_increasing_time"](
            2.0, 3.0, self._at(0), 3.1, self._at(180), 600
        )
        self.assertAlmostEqual(hours, 2.0 + 10 / 60)
        self.assertEqual(value, 3.1)
        self.assertEqual(at, self._at(180))

    def test_drop_starts_at_zero(self) -> None:
        hours, value, _at = self.fn["apply_increasing_time"](
            6.5, 8.4, self._at(0), 0.0, self._at(600), 600
        )
        self.assertEqual(hours, 0.0)
        self.assertEqual(value, 0.0)

    def test_old_ratio_is_not_restored(self) -> None:
        hours, value, at = self.fn["restored_increasing_time"]("161.54", {})
        self.assertEqual((hours, value, at), (0.0, None, None))


if __name__ == "__main__":
    unittest.main()
