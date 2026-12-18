"""Daily accumulation from a lifetime total: small drops are noise."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from custom_components.modbus_manager.combined_daily_meter import _DailyEnergyMeter

_NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)


class DailyEnergyMeterTests(unittest.TestCase):
    def test_rise_adds_the_difference(self) -> None:
        meter = _DailyEnergyMeter("import")
        meter.update(210.0, _NOW)
        self.assertAlmostEqual(meter.update(210.4, _NOW), 0.4)

    def test_small_drop_keeps_the_higher_total(self) -> None:
        meter = _DailyEnergyMeter("import")
        meter.update(210.3, _NOW)
        self.assertEqual(meter.update(210.2, _NOW), 0.0)
        self.assertAlmostEqual(meter.update(210.4, _NOW), 0.1)

    def test_drop_of_ten_percent_is_noise(self) -> None:
        meter = _DailyEnergyMeter("import")
        meter.update(100.0, _NOW)
        self.assertEqual(meter.update(90.0, _NOW), 0.0)
        self.assertAlmostEqual(meter.update(100.2, _NOW), 0.2)

    def test_larger_drop_starts_a_new_cycle(self) -> None:
        meter = _DailyEnergyMeter("import")
        meter.update(210.0, _NOW)
        self.assertEqual(meter.update(0.4, _NOW), 0.4)
        self.assertEqual(meter.update(0.6, _NOW), 0.6)


if __name__ == "__main__":
    unittest.main()
