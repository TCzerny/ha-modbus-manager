"""Sensor setup must not take over entities from other integrations."""

from __future__ import annotations

import unittest

from custom_components.modbus_manager.const import DOMAIN
from custom_components.modbus_manager.sensor import adopt_own_sensor_entity


class _Existing:
    def __init__(self, platform: str, config_entry_id: str) -> None:
        self.platform = platform
        self.config_entry_id = config_entry_id


class _Registry:
    def __init__(self, existing: _Existing | None) -> None:
        self._existing = existing
        self.updated: tuple[str, dict] | None = None

    def async_get(self, entity_id: str) -> _Existing | None:
        return self._existing

    def async_update_entity(self, entity_id: str, **kwargs) -> None:
        self.updated = (entity_id, kwargs)


class AdoptOwnSensorEntityTests(unittest.TestCase):
    def test_other_integration_is_left_alone(self) -> None:
        registry = _Registry(_Existing("sensor", "other-entry"))
        adopt_own_sensor_entity(registry, "sensor.power", "this-entry")
        self.assertIsNone(registry.updated)

    def test_own_sensor_on_another_entry_is_attached(self) -> None:
        registry = _Registry(_Existing(DOMAIN, "other-entry"))
        adopt_own_sensor_entity(registry, "sensor.power", "this-entry")
        self.assertEqual(
            registry.updated,
            ("sensor.power", {"config_entry_id": "this-entry"}),
        )

    def test_same_entry_is_not_rewritten(self) -> None:
        registry = _Registry(_Existing(DOMAIN, "this-entry"))
        adopt_own_sensor_entity(registry, "sensor.power", "this-entry")
        self.assertIsNone(registry.updated)

    def test_missing_entity_is_ignored(self) -> None:
        registry = _Registry(None)
        adopt_own_sensor_entity(registry, "sensor.power", "this-entry")
        self.assertIsNone(registry.updated)


if __name__ == "__main__":
    unittest.main()
