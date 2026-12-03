"""Unit tests for DeviceEntry subentry lookup (HA 2026.8 vs older cores)."""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace


def _load_helper():
    root = Path(__file__).resolve().parents[1] / "custom_components" / "modbus_manager"
    pkg = types.ModuleType("modbus_manager")
    pkg.__path__ = [str(root)]
    sys.modules.setdefault("modbus_manager", pkg)
    from modbus_manager.device_registry_compat import (  # type: ignore
        device_subentry_ids_for_entry,
    )

    return device_subentry_ids_for_entry


device_subentry_ids_for_entry = _load_helper()


class DeviceSubentryIdsTests(unittest.TestCase):
    def test_new_api_matching_entry(self) -> None:
        device = SimpleNamespace(
            config_entry_id="hub-1",
            config_subentry_id="sub-a",
        )
        self.assertEqual(
            device_subentry_ids_for_entry(device, "hub-1"),
            {"sub-a"},
        )

    def test_new_api_other_entry_empty(self) -> None:
        device = SimpleNamespace(
            config_entry_id="hub-1",
            config_subentry_id="sub-a",
        )
        self.assertEqual(device_subentry_ids_for_entry(device, "hub-2"), set())

    def test_new_api_does_not_read_deprecated_map(self) -> None:
        class Boom(dict):
            def get(self, *_args, **_kwargs):
                raise AssertionError("must not read config_entries_subentries")

        device = SimpleNamespace(
            config_entry_id="hub-1",
            config_subentry_id=None,
            config_entries_subentries=Boom(),
        )
        self.assertEqual(device_subentry_ids_for_entry(device, "hub-1"), {None})

    def test_old_api_map_fallback(self) -> None:
        device = SimpleNamespace(
            config_entries_subentries={"hub-1": {"sub-a", "sub-b"}},
        )
        self.assertEqual(
            device_subentry_ids_for_entry(device, "hub-1"),
            {"sub-a", "sub-b"},
        )
        self.assertEqual(device_subentry_ids_for_entry(device, "hub-2"), set())


if __name__ == "__main__":
    unittest.main()
