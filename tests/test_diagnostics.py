"""Diagnostics download redacts host and serial. No live device."""

from __future__ import annotations

import asyncio
import json
import tempfile
from types import MappingProxyType, SimpleNamespace

from homeassistant import config_entries, loader
from homeassistant.bootstrap import (
    async_load_base_functionality,
    async_process_ha_core_config,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.modbus_manager import diagnostics
from custom_components.modbus_manager.const import DOMAIN, ENTRY_TYPE_HUB
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData

HOST = "192.0.2.10"
SERIAL = "SN-TEST-001"
POWER = 1234


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


async def _hass() -> HomeAssistant:
    hass = HomeAssistant(tempfile.mkdtemp())
    core = {
        "latitude": 52.5,
        "longitude": 13.4,
        "elevation": 30,
        "unit_system": "metric",
        "name": "Home",
        "time_zone": "Europe/Berlin",
        "internal_url": "http://127.0.0.1:8123",
        "currency": "EUR",
        "country": "DE",
    }
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {"homeassistant": core})
    await loader.async_get_custom_components(hass)
    expect(await async_load_base_functionality(hass))
    await async_process_ha_core_config(hass, core)
    await hass.async_start()
    return hass


def _entry() -> ConfigEntry:
    return ConfigEntry(
        data={
            "entry_type": ENTRY_TYPE_HUB,
            "host": HOST,
            "hostname": "inverter.example",
            "port": 502,
            "template": "Sungrow SH Series Inverter",
            "prefix": "sg",
            "serial_port": "/dev/ttyUSB0",
            "hub": {"host": HOST, "port": 502},
            "devices": [
                {
                    "type": "inverter",
                    "template": "Sungrow SH Series Inverter",
                    "prefix": "sg",
                    "slave_id": 1,
                    "device_entry_id": "sg_1_sungrow",
                }
            ],
            "scan_group_fast": 10,
            "scan_group_medium": 30,
            "scan_group_slow": 600,
        },
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        minor_version=1,
        options={"scan_group_fast": 10},
        source="user",
        subentries_data=None,
        title=f"SH10 ({HOST}:502)",
        unique_id=None,
        version=7,
    )


def test_diagnostics_redact_host_and_serial() -> None:
    async def _run() -> None:
        hass = await _hass()
        try:
            entry = _entry()
            hass.config_entries._entries[entry.entry_id] = entry
            coordinator = SimpleNamespace(
                last_update_success=True,
                register_data={
                    "inverter_serial_4989": {
                        "processed_value": SERIAL,
                        "raw_value": SERIAL,
                        "register_config": {
                            "unique_id": "inverter_serial",
                            "name": "Inverter Serial",
                        },
                    },
                    "pv_power_5016": {
                        "processed_value": POWER,
                        "raw_value": POWER,
                        "register_config": {
                            "unique_id": "pv_power",
                            "name": "PV Power",
                        },
                    },
                    "daily_energy_5002": {
                        "processed_value": 8.5,
                        "raw_value": 85,
                        "register_config": {
                            "unique_id": "daily_energy",
                            "name": "Daily Energy",
                        },
                    },
                    "broken": "skip",
                },
            )
            entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)
            device_registry = dr.async_get(hass)
            device = device_registry.async_get_or_create(
                config_entry_id=entry.entry_id,
                identifiers={(DOMAIN, f"modbus_manager_{HOST}_502_sg_1_sungrow")},
                name="SH10",
                manufacturer="Sungrow",
                model="SH10",
            )
            entity_registry = er.async_get(hass)
            entity_registry.async_get_or_create(
                "sensor",
                DOMAIN,
                "sg_pv_power",
                config_entry=entry,
                device_id=device.id,
                suggested_object_id="sg_pv_power",
            )

            entry_diag = await diagnostics.async_get_config_entry_diagnostics(
                hass, entry
            )
            device_diag = await diagnostics.async_get_device_diagnostics(
                hass, entry, device
            )
            blob = json.dumps({"entry": entry_diag, "device": device_diag})
            expect(HOST not in blob, blob)
            expect(SERIAL not in blob, blob)
            expect("inverter.example" not in blob, blob)
            expect(entry_diag["entry_type"] == ENTRY_TYPE_HUB, entry_diag)
            expect(entry_diag["template"] == "Sungrow SH Series Inverter", entry_diag)
            expect(entry_diag["scan_groups"]["fast"] == 10, entry_diag["scan_groups"])
            expect(entry_diag["entity_counts"]["sensor"] == 1, entry_diag)
            expect(
                entry_diag["registers"]["pv_power_5016"]["processed_value"] == POWER,
                entry_diag["registers"],
            )
            expect(
                entry_diag["registers"]["daily_energy_5002"]["processed_value"] == 8.5,
                entry_diag["registers"],
            )
            expect(
                entry_diag["registers"]["inverter_serial_4989"] == "**REDACTED**",
                entry_diag["registers"],
            )
            expect(device_diag["device"]["entity_counts"]["sensor"] == 1, device_diag)
            expect("broken" not in entry_diag["registers"], entry_diag["registers"])

            other = _entry()
            hass.config_entries._entries[other.entry_id] = other
            entity_registry.async_get_or_create(
                "sensor",
                DOMAIN,
                "other_power",
                config_entry=other,
                suggested_object_id="other_power",
            )
            entity_registry.async_get_or_create(
                "sensor",
                DOMAIN,
                "sg_other_device",
                config_entry=entry,
                suggested_object_id="sg_other_device",
            )
            device_diag = await diagnostics.async_get_device_diagnostics(
                hass, entry, device
            )
            expect(device_diag["device"]["entity_counts"]["sensor"] == 1, device_diag)

            bare = _entry()
            bare.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(register_data=["not", "a", "map"])
            )
            bare_diag = await diagnostics.async_get_config_entry_diagnostics(hass, bare)
            expect(bare_diag["registers"] == {}, bare_diag)
            expect(bare_diag["last_update_success"] is None, bare_diag)

            expect(diagnostics._plain(("a",)) == ["a"], "tuple")
            secrets: set[str] = set()
            diagnostics._collect_secrets(["x", {"host": ""}], secrets)
            expect(secrets == set(), secrets)
            expect(diagnostics._scrub(7, {"7"}) == 7, "number stays")
        finally:
            await hass.async_stop()

    asyncio.run(_run())
