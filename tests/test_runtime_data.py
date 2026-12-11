"""runtime_data helpers. No device."""

from __future__ import annotations

from types import MappingProxyType
from unittest.mock import MagicMock

from homeassistant.config_entries import ConfigEntry, ConfigEntryState

from custom_components.modbus_manager.const import DOMAIN
from custom_components.modbus_manager.runtime_data import (
    ModbusRuntimeData,
    coordinator_for_entry_id,
)


def expect(ok: object, detail: object = "") -> None:
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _entry(hass) -> ConfigEntry:
    entry = ConfigEntry(
        data={"host": "10.0.0.1", "port": 502},
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        minor_version=1,
        options={},
        source="user",
        subentries_data=None,
        title="hub",
        unique_id=None,
        version=7,
    )
    hass.config_entries._entries[entry.entry_id] = entry
    return entry


def test_coordinator_for_entry_id_during_setup():
    """Calculated entities attach while the config entry is SETUP_IN_PROGRESS."""
    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries._entries = {}
    entry = _entry(hass)
    coordinator = object()
    entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)
    entry._async_set_state(hass, ConfigEntryState.SETUP_IN_PROGRESS, None)
    hass.config_entries.async_get_entry.side_effect = (
        lambda entry_id: hass.config_entries._entries.get(entry_id)
    )

    expect(
        coordinator_for_entry_id(hass, entry.entry_id) is coordinator,
        "coordinator missing during setup",
    )

    entry._async_set_state(hass, ConfigEntryState.LOADED, None)
    expect(
        coordinator_for_entry_id(hass, entry.entry_id) is coordinator,
        "coordinator missing when loaded",
    )

    entry.runtime_data = None
    expect(coordinator_for_entry_id(hass, entry.entry_id) is None, "stale runtime")


def test_coordinator_for_entry_id_missing_entry():
    hass = MagicMock()
    hass.config_entries.async_get_entry.return_value = None
    expect(coordinator_for_entry_id(hass, "missing") is None)
    expect(coordinator_for_entry_id(hass, None) is None)
