"""Calculated sensors and coordinator injection for disabled sources. No device."""

from __future__ import annotations

from types import MappingProxyType
from unittest.mock import MagicMock, patch

from homeassistant.config_entries import ConfigEntry, ConfigEntryState

from custom_components.modbus_manager.calculated import ModbusCalculatedSensor
from custom_components.modbus_manager.const import DOMAIN
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData


def expect(ok: object, detail: object = "") -> None:
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def test_coordinator_listener_during_entry_setup():
    """A disabled dependency registers a coordinator listener before LOADED."""
    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries._entries = {}
    entry = ConfigEntry(
        data={"host": "10.0.0.2", "port": 502},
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
    entry._async_set_state(hass, ConfigEntryState.SETUP_IN_PROGRESS, None)
    hass.config_entries.async_get_entry.side_effect = (
        lambda entry_id: hass.config_entries._entries.get(entry_id)
    )

    listener_calls: list[object] = []

    class _Coordinator:
        data: dict = {}

        def async_add_listener(self, callback):
            listener_calls.append(callback)
            return lambda: None

    entry.runtime_data = ModbusRuntimeData(coordinator=_Coordinator())

    raw_entity = MagicMock()
    raw_entity.disabled = True
    raw_entity.unique_id = "sg_export_power_raw"

    entity = ModbusCalculatedSensor.__new__(ModbusCalculatedSensor)
    entity.hass = hass
    entity._config_entry_id = entry.entry_id
    entity._increasing_time = False
    entity._dependency_entity_ids = {"sensor.sg_export_power_raw"}
    entity._mm_hass_add_done = True
    entity._unsubscribe_coordinator_listener = None
    entity._log_label = "Net power"

    with patch(
        "custom_components.modbus_manager.calculated.er.async_get",
        return_value=MagicMock(async_get=lambda _eid: raw_entity),
    ):
        with patch.object(hass.states, "get", return_value=None):
            entity._mm_sync_coordinator_listener()

    expect(listener_calls, "coordinator listener not registered during setup")
