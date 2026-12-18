"""Combined metrics must tolerate a missing first source."""

from __future__ import annotations

import unittest

from custom_components.modbus_manager.combined_coordinator import (
    CombinedDeviceCoordinator,
)


def _record(unique_id: str, value: float, unit: str = "Hz") -> dict:
    return {
        "row": {
            "numeric_value": value,
            "register_config": {
                "unique_id": unique_id,
                "unit_of_measurement": unit,
                "device_class": "frequency",
                "state_class": "measurement",
                "precision": 1,
            },
        }
    }


class CombineMetricTests(unittest.TestCase):
    def setUp(self) -> None:
        self.coordinator = CombinedDeviceCoordinator.__new__(CombinedDeviceCoordinator)

    def test_any_uses_the_second_source_alone(self) -> None:
        value, meta = self.coordinator._combine_metric(
            {},
            _record("b_grid_frequency", 50.0),
            ["grid_frequency"],
            aggregation="avg",
            required_sources="any",
        )
        self.assertEqual(value, 50.0)
        self.assertEqual(meta["unit_of_measurement"], "Hz")
        self.assertIsNone(meta["source_a_unique_id"])
        self.assertEqual(meta["source_b_unique_id"], "b_grid_frequency")

    def test_any_uses_the_first_source_alone(self) -> None:
        value, meta = self.coordinator._combine_metric(
            _record("a_inverter_temperature", 42.0, "°C"),
            {},
            ["inverter_temperature"],
            aggregation="max",
            required_sources="any",
        )
        self.assertEqual(value, 42.0)
        self.assertEqual(meta["unit_of_measurement"], "°C")

    def test_both_still_requires_two_sources(self) -> None:
        value, meta = self.coordinator._combine_metric(
            {},
            _record("b_grid_frequency", 50.0),
            ["grid_frequency"],
            aggregation="sum",
            required_sources="both",
        )
        self.assertIsNone(value)
        self.assertIsNone(meta)


if __name__ == "__main__":
    unittest.main()
