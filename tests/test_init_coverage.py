"""Setup, unload, and services for the integration entry point. No device."""

from __future__ import annotations

import asyncio
import os
import tempfile
from datetime import datetime
from types import MappingProxyType, SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries, loader
from homeassistant.bootstrap import (
    async_load_base_functionality,
    async_process_ha_core_config,
)
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConfigEntryError,
    ConfigEntryNotReady,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

import custom_components.modbus_manager as init_module
from custom_components.modbus_manager import (
    GenericExportDownloadView,
    _cleanup_stale_registry_entities,
    _detach_device_subentries,
    _normalize_binary_sensor_entity_ids,
    _normalize_device_record,
    _safe_generic_export_path,
    async_migrate_entry,
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.modbus_manager.const import (
    DOMAIN,
    ENTRY_TYPE_COMBINED_DEVICE,
    GENERIC_TEMPLATE_SENTINEL,
    SERVICE_EXPORT_GENERIC_DEVICE,
    SERVICE_READ_DEVICE_IDENTIFICATION,
    EntityIdStrategy,
)
from custom_components.modbus_manager.device_identification import (
    DeviceIdentificationError,
)
from custom_components.modbus_manager.performance_monitor import (
    DeviceMetrics,
    OperationMetrics,
    PerformanceMonitor,
)
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


class _Hub:
    def __init__(self) -> None:
        self.uses_core_units = False
        self.fail_close = False
        self.probe = True
        self.closed = False

    async def async_setup_probe(self, probe=None, slave_id=None) -> bool:
        return self.probe

    async def async_close(self) -> None:
        if self.fail_close:
            raise RuntimeError("close")
        self.closed = True


class _Coordinator:
    def __init__(self, hass, hub, device_config, entry) -> None:
        self.hass = hass
        self.hub = hub
        self.entry = entry
        self.performance_monitor = PerformanceMonitor()
        self.keepalive = SimpleNamespace(
            groups={"grp": object()}, stop_all=lambda _reason: None
        )
        self.entities = {
            "sensors": [
                {"unique_id": "sg_power"},
                {"unique_id": ""},
                {"name": "blank"},
            ],
            "controls": [],
            "calculated": [],
            "binary_sensors": [],
        }
        self.fail_collect = bool(device_config.get("fail_collect"))
        self.fail_refresh = bool(device_config.get("fail_refresh"))
        self.invalidated = False
        self.unloading = False

    async def async_config_entry_first_refresh(self) -> None:
        if self.fail_refresh:
            raise RuntimeError("refresh")

    async def _collect_all_registers(self) -> dict:
        if self.fail_collect:
            raise RuntimeError("collect")
        return self.entities

    def invalidate_poll_cache(self) -> None:
        self.invalidated = True

    def mark_as_unloading(self) -> None:
        self.unloading = True


def _entry(
    data: dict, *, version: int = 7, subentries: list | None = None
) -> ConfigEntry:
    return ConfigEntry(
        data=data,
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        minor_version=1,
        options={},
        source="user",
        subentries_data=subentries,
        title=str(data.get("prefix") or data.get("combined_prefix") or "Hub"),
        unique_id=None,
        version=version,
    )


def _store(hass: HomeAssistant, entry: ConfigEntry) -> ConfigEntry:
    hass.config_entries._entries[entry.entry_id] = entry
    entry._async_set_state(hass, ConfigEntryState.LOADED, None)
    return entry


def _device(**extra: object) -> dict:
    data = {
        "type": "inverter",
        "template": GENERIC_TEMPLATE_SENTINEL,
        "prefix": "sg",
        "slave_id": 1,
        "device_entry_id": "sg-1",
        "template_key": "generic",
        "entity_id_strategy": EntityIdStrategy.LEGACY_PREFIXED,
        "generic_registers": [
            {
                "name": "Probe",
                "unique_id": "probe",
                "address": 1,
                "input_type": "holding",
                "data_type": "uint16",
                "entity_type": "sensor",
            }
        ],
    }
    data.update(extra)
    return data


async def _hass() -> HomeAssistant:
    config_dir = tempfile.mkdtemp()
    hass = HomeAssistant(config_dir)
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

    async def _note(_call) -> None:
        return None

    if not hass.services.has_service("persistent_notification", "create"):
        hass.services.async_register("persistent_notification", "create", _note)
    if hass.http is None:
        hass.http = SimpleNamespace(views=[], register_view=lambda view: None)
        hass.http.register_view = lambda view: hass.http.views.append(view)
    return hass


def _seed_metrics(monitor: PerformanceMonitor) -> None:
    metrics = DeviceMetrics(
        device_id="sg",
        total_operations=2,
        successful_operations=2,
        total_duration=1.0,
        total_bytes=20,
        last_operation=datetime(2026, 12, 3, 8, 0, 0),
    )
    metrics.operations.append(
        OperationMetrics(
            operation_type="read",
            start_time=1.0,
            end_time=2.0,
            success=True,
            register_count=4,
            bytes_transferred=8,
            optimized_ranges_count=1,
        )
    )
    monitor.devices["sg"] = metrics


def test_small_helpers() -> None:
    """Record normalization and the export path check do not need a hub."""
    record = _normalize_device_record(
        {"template": "sungrow_sh", "prefix": "SG", "slave_id": 1}
    )
    expect(record["template_key"])
    expect(record["device_entry_id"])
    expect(record["type"])
    kept = _normalize_device_record(
        {
            "template": "sungrow_sh",
            "template_key": "kept",
            "device_entry_id": "already",
            "prefix": "SG",
            "type": "inverter",
        }
    )
    expect(kept["template_key"] == "kept" and kept["device_entry_id"] == "already")

    root = tempfile.mkdtemp()
    folder = os.path.join(root, "modbus_manager", "templates")
    os.makedirs(folder)
    name = "generic_gen_20260101_010101.yaml"
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        handle.write("name: gen\n")
    expect(_safe_generic_export_path(root, name) is not None)
    expect(_safe_generic_export_path(root, "missing.yaml") is None)
    expect(_safe_generic_export_path(root, "../secret.yaml") is None)


def test_init_setup_unload_and_services() -> None:
    """Drive the entry point with a live core and a stand-in transport."""

    async def _run() -> None:
        hass = await _hass()

        async def _transport(_hass, entry):
            mode = entry.data.get("transport")
            if mode == "not_ready":
                raise ConfigEntryNotReady("down")
            if mode == "boom":
                raise RuntimeError("socket")
            hub = _Hub()
            hub.uses_core_units = bool(entry.data.get("core_units"))
            hub.fail_close = bool(entry.data.get("fail_close"))
            hub.probe = entry.data.get("probe", True)
            return hub

        templates = {"mode": "plain"}

        async def _template(name):
            if templates["mode"] == "missing":
                return None
            if templates["mode"] == "boom":
                raise RuntimeError("yaml")
            if templates["mode"] == "dynamic":
                return {"version": 2, "dynamic_config": {"phases": {"default": 3}}}
            return {
                "version": 3,
                "manufacturer": "Generic",
                "sensors": [{"unique_id": "power", "group": "pv"}, {"name": "skip"}],
                "calculated": [],
                "controls": [{"unique_id": "limit", "mm_group": "ctrl"}],
            }

        def _process(_self, _user_input, _template_data):
            return {
                "sensors": [{"unique_id": "power", "mm_group": "pv"}],
                "calculated": [{"unique_id": "sum", "group": "calc"}],
                "controls": [{"unique_id": "limit"}],
            }

        fail_platforms: set[str] = set()

        async def _forward(entry, _platforms):
            if entry.entry_id in fail_platforms:
                raise RuntimeError("platforms")
            return None

        unload_mode = {"value": "ok"}

        async def _unload(_entry, _platforms):
            if unload_mode["value"] == "raise":
                raise RuntimeError("unload")
            return unload_mode["value"] == "ok"

        async def _migrate(_self, _hass, entry):
            return not entry.data.get("fail_migrate")

        async def _combined_refresh(_self):
            raise RuntimeError("combined-refresh")

        identified = {"error": None}

        async def _probe(_hass, params):
            if identified["error"] == "device":
                raise DeviceIdentificationError("no reply")
            if identified["error"] == "boom":
                raise RuntimeError("probe")
            return {0: "Sungrow", 1: "SH10"}

        async def _export(_hass, device):
            if device.get("prefix") == "boom":
                raise RuntimeError("export")
            if device.get("prefix") == "invalid":
                raise ServiceValidationError("bad")
            return {"filename": "generic_gen_20260101_010101.yaml"}

        async def _notify(_hass, _result, _prefix):
            return None

        hass.config_entries.async_forward_entry_setups = _forward
        hass.config_entries.async_unload_platforms = _unload
        hass.config_entries.async_reload = AsyncMock()

        patches = [
            patch.object(
                init_module, "async_create_modbus_transport", side_effect=_transport
            ),
            patch.object(init_module, "ModbusCoordinator", _Coordinator),
            patch.object(init_module, "get_template_by_name", side_effect=_template),
            patch(
                "custom_components.modbus_manager.template_loader.get_template_by_name",
                side_effect=_template,
            ),
            patch(
                "custom_components.modbus_manager.config_flow.ModbusManagerConfigFlow.async_migrate_entry",
                new=_migrate,
            ),
            patch(
                "custom_components.modbus_manager.config_flow.ModbusManagerConfigFlow._process_dynamic_config",
                new=_process,
            ),
            patch(
                "custom_components.modbus_manager.combined_coordinator.CombinedDeviceCoordinator.async_config_entry_first_refresh",
                new=_combined_refresh,
            ),
            patch.object(
                init_module,
                "async_read_device_identification_probe",
                side_effect=_probe,
            ),
            patch(
                "custom_components.modbus_manager.generic_device.async_export_generic_device",
                side_effect=_export,
            ),
            patch(
                "custom_components.modbus_manager.generic_device.async_notify_generic_export",
                side_effect=_notify,
            ),
        ]
        for item in patches:
            item.start()
        try:
            expect(await async_setup(hass, {}))
            view = GenericExportDownloadView(hass)
            bad = await view.get(None, "nope")
            expect(bad.status == 400)
            missing = await view.get(None, "generic_missing_20260101_010101.yaml")
            expect(missing.status == 404)
            folder = os.path.join(hass.config.config_dir, "modbus_manager", "templates")
            os.makedirs(folder, exist_ok=True)
            filename = "generic_gen_20260101_010101.yaml"
            with open(os.path.join(folder, filename), "w", encoding="utf-8") as handle:
                handle.write("name: gen\n")
            found = await view.get(None, filename)
            expect(found.status == 200)

            migrated = _store(
                hass,
                _entry({"prefix": "old", "template": "sungrow_sh"}, version=6),
            )
            expect(await async_migrate_entry(hass, migrated))
            with patch(
                "custom_components.modbus_manager.config_flow.ModbusManagerConfigFlow",
                side_effect=RuntimeError("flow"),
            ):
                expect(not await async_migrate_entry(hass, migrated))

            devices = [
                _device(),
                _device(
                    type="meter",
                    prefix="em",
                    slave_id=2,
                    device_entry_id="em-1",
                    entity_id_strategy=EntityIdStrategy.LEGACY_UNPREFIXED,
                ),
                "skip-me",
            ]
            hub = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "host": "10.0.0.8",
                        "port": 502,
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": devices,
                        "device_entry_id_remap": {"old-id": "sg-1"},
                        "pending_subentry_device_id": "pending",
                        "fail_refresh": True,
                    },
                    subentries=[
                        {
                            "subentry_type": "device",
                            "title": "Inverter",
                            "unique_id": "sg-1",
                            "data": {},
                        },
                        {
                            "subentry_type": "other",
                            "title": "Note",
                            "unique_id": "note",
                            "data": {},
                        },
                    ],
                ),
            )
            device_sub = next(
                sub for sub in hub.subentries.values() if sub.subentry_type == "device"
            )
            registry = er.async_get(hass)
            devices_reg = dr.async_get(hass)
            legacy = devices_reg.async_get_or_create(
                config_entry_id=hub.entry_id,
                config_subentry_id=device_sub.subentry_id,
                identifiers={(DOMAIN, "modbus_manager_10.0.0.8_502_slave_1")},
                name="Legacy",
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "sg_power",
                suggested_object_id="power",
                config_entry=hub,
                config_subentry_id=device_sub.subentry_id,
                device_id=legacy.id,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "sg_alarm",
                suggested_object_id="sg_alarm",
                config_entry=hub,
                device_id=legacy.id,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "alarm",
                suggested_object_id="alarm",
                config_entry=hub,
                device_id=legacy.id,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "sg_ok",
                suggested_object_id="sg_ok",
                config_entry=hub,
                device_id=legacy.id,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "stale",
                suggested_object_id="stale",
                config_entry=hub,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "sg_power",
                suggested_object_id="sg_power",
                config_entry=hub,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "grp",
                suggested_object_id="grp",
                config_entry=hub,
            )
            registry.async_get_or_create(
                "light",
                "light",
                "lamp",
                suggested_object_id="lamp",
                config_entry=hub,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "loose",
                suggested_object_id="loose",
                config_entry=hub,
            )

            expect(await async_setup_entry(hass, hub))
            expect(hub.unique_id == "10.0.0.8:502")
            await asyncio.sleep(0)
            runtime = hub.runtime_data
            expect(isinstance(runtime, ModbusRuntimeData))
            expect(runtime.coordinator.invalidated)
            expect(runtime.coordinator.unloading is False)
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "   ",
                suggested_object_id="blankid",
                config_entry=hub,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "nodevice",
                suggested_object_id="nodevice",
                config_entry=hub,
            )
            other_device = devices_reg.async_get_or_create(
                config_entry_id=hub.entry_id,
                identifiers={(DOMAIN, "modbus_manager_other")},
                name="Other",
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "unmatched",
                suggested_object_id="unmatched",
                config_entry=hub,
                device_id=other_device.id,
            )
            em_device = devices_reg.async_get_or_create(
                config_entry_id=hub.entry_id,
                identifiers={(DOMAIN, "modbus_manager_10.0.0.8_502_em-1")},
                name="Meter",
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "em_flag",
                suggested_object_id="meterflag",
                config_entry=hub,
                device_id=em_device.id,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "already",
                suggested_object_id="sg_already",
                config_entry=hub,
                device_id=legacy.id,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "clash_target",
                suggested_object_id="sg_clash",
                config_entry=hub,
                device_id=legacy.id,
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "clash",
                suggested_object_id="clash",
                config_entry=hub,
                device_id=legacy.id,
            )
            await _normalize_binary_sensor_entity_ids(hass, hub)
            await _cleanup_stale_registry_entities(hass, hub, runtime.coordinator)
            blank_hub = _store(
                hass,
                _entry(
                    {
                        "host": "10.0.0.7",
                        "port": 502,
                        "devices": [
                            {
                                "type": "meter",
                                "template": GENERIC_TEMPLATE_SENTINEL,
                                "prefix": "",
                                "slave_id": 1,
                                "device_entry_id": "blank-1",
                                "template_key": "generic",
                            }
                        ],
                    }
                ),
            )
            blank_reg = devices_reg.async_get_or_create(
                config_entry_id=blank_hub.entry_id,
                identifiers={(DOMAIN, "modbus_manager_10.0.0.7_502_blank-1")},
                name="Blank",
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "blank_flag",
                suggested_object_id="flag",
                config_entry=blank_hub,
                device_id=blank_reg.id,
            )
            await _normalize_binary_sensor_entity_ids(hass, blank_hub)
            no_prefix = _store(
                hass,
                _entry(
                    {
                        "host": "10.0.0.6",
                        "port": 502,
                        "devices": [
                            {
                                "type": "meter",
                                "template": GENERIC_TEMPLATE_SENTINEL,
                                "prefix": "",
                                "slave_id": 1,
                                "device_entry_id": "none-1",
                                "template_key": "generic",
                            }
                        ],
                    }
                ),
            )
            none_reg = devices_reg.async_get_or_create(
                config_entry_id=no_prefix.entry_id,
                identifiers={(DOMAIN, "modbus_manager_10.0.0.6_502_none-1")},
                name="NonePrefix",
            )
            registry.async_get_or_create(
                "binary_sensor",
                "binary_sensor",
                "none_flag",
                suggested_object_id="noneflag",
                config_entry=no_prefix,
                device_id=none_reg.id,
            )
            await _normalize_binary_sensor_entity_ids(hass, no_prefix)
            remapped = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device()],
                        "device_entry_id_remap": {"old-id": "new-id"},
                    },
                    version=6,
                    subentries=[
                        {
                            "subentry_type": "device",
                            "title": "Old",
                            "unique_id": "old-id",
                            "data": {},
                        }
                    ],
                ),
            )
            expect(await async_setup_entry(hass, remapped))
            expect(registry.async_get("sensor.stale") is None)
            expect(registry.async_get("binary_sensor.sg_power") is not None)

            runtime.coordinator.fail_collect = True
            await _cleanup_stale_registry_entities(hass, hub, runtime.coordinator)
            runtime.coordinator.entities = {
                "sensors": [],
                "controls": [],
                "calculated": [],
                "binary_sensors": [],
            }
            runtime.coordinator.fail_collect = False
            await _cleanup_stale_registry_entities(hass, hub, runtime.coordinator)

            bare = _store(
                hass,
                _entry(
                    {
                        "host": "10.0.0.9",
                        "port": 502,
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [
                            {"type": "meter", "template": GENERIC_TEMPLATE_SENTINEL}
                        ],
                    }
                ),
            )
            await _normalize_binary_sensor_entity_ids(hass, bare)
            with patch.object(
                init_module.er, "async_get", side_effect=RuntimeError("reg")
            ):
                await _normalize_binary_sensor_entity_ids(hass, hub)

            sticky = _store(
                hass,
                _entry(
                    {"prefix": "sg", "pending_subentry_device_id": "pending"},
                    subentries=[
                        {
                            "subentry_type": "device",
                            "title": "Sticky",
                            "unique_id": "sticky",
                            "data": {},
                        }
                    ],
                ),
            )
            sticky_sub = next(iter(sticky.subentries.values()))
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "sticky",
                suggested_object_id="sticky",
                config_entry=sticky,
                config_subentry_id=sticky_sub.subentry_id,
            )
            stuck = devices_reg.async_get_or_create(
                config_entry_id=sticky.entry_id,
                config_subentry_id=sticky_sub.subentry_id,
                identifiers={(DOMAIN, "modbus_manager_sticky")},
                name="Sticky",
            )
            with patch.object(
                er.EntityRegistry,
                "async_update_entity",
                side_effect=RuntimeError("update"),
            ):
                with patch.object(
                    init_module,
                    "async_move_device_to_subentry",
                    side_effect=RuntimeError("move"),
                ):
                    refused = await _detach_device_subentries(hass, sticky)
            expect(refused == 0)
            expect(await _detach_device_subentries(hass, sticky) == 1)
            expect(stuck.id)

            blocked = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "template": "missing_template",
                        "devices": [_device(template="missing_template")],
                    },
                ),
            )
            templates["mode"] = "missing"
            with pytest.raises(ConfigEntryError):
                await async_setup_entry(hass, blocked)
            templates["mode"] = "plain"

            no_template = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "devices": [_device(template="")],
                    }
                ),
            )
            with pytest.raises(ConfigEntryError):
                await async_setup_entry(hass, no_template)

            not_ready = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device()],
                        "transport": "not_ready",
                    }
                ),
            )
            with pytest.raises(ConfigEntryNotReady):
                await async_setup_entry(hass, not_ready)

            boom = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device()],
                        "transport": "boom",
                    }
                ),
            )
            with pytest.raises(ConfigEntryNotReady):
                await async_setup_entry(hass, boom)

            silent = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device()],
                        "probe": False,
                    }
                ),
            )
            with pytest.raises(ConfigEntryNotReady):
                await async_setup_entry(hass, silent)

            fail_platforms.add(hub.entry_id)
            with pytest.raises(ConfigEntryError):
                await async_setup_entry(hass, hub)
            fail_platforms.clear()

            with patch.object(
                init_module,
                "async_register_entry_devices",
                side_effect=RuntimeError("devices"),
            ):
                with pytest.raises(ConfigEntryError):
                    await async_setup_entry(hass, hub)

            old = _store(
                hass,
                _entry(
                    {
                        "prefix": "sg",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device()],
                        "fail_migrate": True,
                    },
                    version=6,
                ),
            )
            with pytest.raises(ConfigEntryError):
                await async_setup_entry(hass, old)

            combined = _store(
                hass,
                _entry(
                    {
                        "entry_type": ENTRY_TYPE_COMBINED_DEVICE,
                        "combined_prefix": "both",
                        "combination_type": "other",
                        "source_entry_id_a": hub.entry_id,
                        "source_entry_id_b": hub.entry_id,
                    }
                ),
            )
            expect(await async_setup_entry(hass, combined))
            await asyncio.sleep(0)
            expect(await async_unload_entry(hass, combined))
            combined.runtime_data = ModbusRuntimeData(coordinator=SimpleNamespace())
            expect(await async_unload_entry(hass, combined))
            combined.runtime_data = ModbusRuntimeData(coordinator=None)
            expect(await async_unload_entry(hass, combined))

            hass.data[DOMAIN]["_reload_in_progress"] = True
            expect(await async_unload_entry(hass, hub))
            live = hub.runtime_data
            expect(live.coordinator.unloading)
            expect(live.transport.closed is False)
            runtime = live
            hass.data[DOMAIN]["_reload_in_progress"] = False

            host = "10.0.0.8"
            port = 502
            hass.data[DOMAIN][f"modbus_manager_{host}_{port}"] = runtime.transport
            hass.data[DOMAIN][f"global_hub_{host}_{port}"] = runtime.transport
            unload_mode["value"] = "no"
            expect(await async_unload_entry(hass, hub))
            unload_mode["value"] = "raise"
            expect(await async_unload_entry(hass, hub))
            unload_mode["value"] = "ok"
            runtime.transport.uses_core_units = True
            expect(await async_unload_entry(hass, hub))
            expect(f"modbus_manager_{host}_{port}" not in hass.data[DOMAIN])
            runtime.transport.uses_core_units = False
            runtime.transport.fail_close = True
            hass.data[DOMAIN][f"modbus_manager_{host}_{port}"] = runtime.transport
            expect(await async_unload_entry(hass, hub))
            hub.runtime_data = "not-runtime"
            expect(await async_unload_entry(hass, hub))

            class _BoomData(dict):
                def get(self, *_args, **_kwargs):
                    raise RuntimeError("data")

            object.__setattr__(hub, "data", _BoomData())
            expect(not await async_unload_entry(hass, hub))

            hub.runtime_data = runtime
            object.__setattr__(
                hub,
                "data",
                MappingProxyType(
                    {
                        "prefix": "sg",
                        "host": "10.0.0.8",
                        "port": 502,
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device()],
                    }
                ),
            )
            hub._async_set_state(hass, ConfigEntryState.LOADED, None)
            _seed_metrics(runtime.coordinator.performance_monitor)
            await hass.services.async_call(
                DOMAIN,
                "performance_monitor",
                {"device_id": "modbus_manager_sg"},
                blocking=True,
            )
            quiet = _store(
                hass,
                _entry(
                    {
                        "prefix": "quiet",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device(prefix="quiet", device_entry_id="quiet-1")],
                    }
                ),
            )
            quiet.runtime_data = ModbusRuntimeData(
                coordinator=_Coordinator(hass, _Hub(), {}, quiet)
            )
            await hass.services.async_call(
                DOMAIN,
                "performance_monitor",
                {"device_id": "quiet"},
                blocking=True,
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    "performance_monitor",
                    {"device_id": "modbus_manager_missing"},
                    blocking=True,
                )
            empty_monitor = _store(
                hass,
                _entry(
                    {
                        "prefix": "empty",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device(prefix="empty", device_entry_id="empty-1")],
                    }
                ),
            )
            empty_monitor.runtime_data = ModbusRuntimeData(
                coordinator=_Coordinator(hass, _Hub(), {}, empty_monitor)
            )
            hidden = []
            for _entry_item, runtime_item in init_module.loaded_modbus_entries(hass):
                monitor = getattr(runtime_item.coordinator, "performance_monitor", None)
                if monitor is not None:
                    hidden.append((runtime_item.coordinator, monitor))
                    runtime_item.coordinator.performance_monitor = None
            await hass.services.async_call(
                DOMAIN, "performance_monitor", {}, blocking=True
            )
            for coordinator, monitor in hidden:
                coordinator.performance_monitor = monitor
            await hass.services.async_call(
                DOMAIN, "performance_monitor", {}, blocking=True
            )

            await hass.services.async_call(
                DOMAIN, "performance_reset", {"device_id": "sg"}, blocking=True
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    "performance_reset",
                    {"device_id": "missing"},
                    blocking=True,
                )
            await hass.services.async_call(
                DOMAIN, "performance_reset", {}, blocking=True
            )
            empty_monitor.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace()
            )
            await hass.services.async_call(
                DOMAIN, "performance_reset", {}, blocking=True
            )

            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN, "add_entity_prefix", {"entry_id": "missing"}, blocking=True
                )
            saved = dict(hub.data) if not isinstance(hub.data, _BoomData) else {}
            if saved:
                hass.config_entries.async_update_entry(
                    hub, data={**saved, "devices": "nope"}
                )
                with pytest.raises(ServiceValidationError):
                    await hass.services.async_call(
                        DOMAIN,
                        "add_entity_prefix",
                        {"entry_id": hub.entry_id},
                        blocking=True,
                    )
                hass.config_entries.async_update_entry(hub, data=saved)

            prefix_entry = _store(
                hass,
                _entry(
                    {
                        "prefix": "em",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [
                            _device(
                                prefix="em",
                                device_entry_id="em-1",
                                entity_id_strategy=EntityIdStrategy.LEGACY_UNPREFIXED,
                            ),
                            _device(
                                prefix="",
                                device_entry_id="blank",
                                entity_id_strategy=EntityIdStrategy.LEGACY_UNPREFIXED,
                            ),
                            "nope",
                        ],
                    }
                ),
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "em_level",
                suggested_object_id="level",
                config_entry=prefix_entry,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "em_taken",
                suggested_object_id="taken",
                config_entry=prefix_entry,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "em_taken_target",
                suggested_object_id="em_taken",
                config_entry=prefix_entry,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "other",
                suggested_object_id="other",
                config_entry=prefix_entry,
            )
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "em_ready",
                suggested_object_id="em_ready",
                config_entry=prefix_entry,
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    "add_entity_prefix",
                    {"entry_id": prefix_entry.entry_id, "device_entry_id": "missing"},
                    blocking=True,
                )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    "add_entity_prefix",
                    {"entry_id": prefix_entry.entry_id},
                    blocking=True,
                )
            registry.async_remove("sensor.em_taken")
            await hass.services.async_call(
                DOMAIN,
                "add_entity_prefix",
                {"entry_id": prefix_entry.entry_id, "device_entry_id": "em-1"},
                blocking=True,
            )

            templates["mode"] = "plain"
            registry.async_get_or_create(
                "sensor",
                "sensor",
                "reload_power",
                suggested_object_id="sg_power",
                config_entry=hub,
            )
            object.__setattr__(
                hub,
                "data",
                MappingProxyType(
                    {
                        "prefix": "sg",
                        "template": "sungrow_sh",
                        "devices": [_device()],
                        "phases": 1,
                    }
                ),
            )
            hub._async_set_state(hass, ConfigEntryState.LOADED, None)
            await hass.services.async_call(
                DOMAIN, "reload_templates", {}, blocking=True
            )
            templates["mode"] = "dynamic"
            await hass.services.async_call(
                DOMAIN,
                "reload_templates",
                {"entry_id": hub.entry_id},
                blocking=True,
            )
            templates["mode"] = "missing"
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    DOMAIN,
                    "reload_templates",
                    {"entry_id": hub.entry_id},
                    blocking=True,
                )
            templates["mode"] = "boom"
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    DOMAIN,
                    "reload_templates",
                    {"entry_id": hub.entry_id},
                    blocking=True,
                )
            templates["mode"] = "plain"
            hass.config_entries.async_reload = AsyncMock(
                side_effect=RuntimeError("reload")
            )
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    DOMAIN,
                    "reload_templates",
                    {"entry_id": hub.entry_id},
                    blocking=True,
                )
            generic_only = _store(
                hass,
                _entry(
                    {
                        "prefix": "gen",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device(prefix="gen")],
                    }
                ),
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    "reload_templates",
                    {"entry_id": generic_only.entry_id},
                    blocking=True,
                )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    "reload_templates",
                    {"entry_id": "missing"},
                    blocking=True,
                )

            identified["error"] = None
            await hass.services.async_call(
                DOMAIN,
                SERVICE_READ_DEVICE_IDENTIFICATION,
                {"connection_type": "tcp", "host": "10.0.0.8", "notify": False},
                blocking=True,
            )
            await hass.services.async_call(
                DOMAIN,
                SERVICE_READ_DEVICE_IDENTIFICATION,
                {"connection_type": "serial", "serial_port": "/dev/ttyUSB0"},
                blocking=True,
            )
            identified["error"] = "device"
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_READ_DEVICE_IDENTIFICATION,
                    {"connection_type": "tcp", "host": "10.0.0.8"},
                    blocking=True,
                )
            identified["error"] = "boom"
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_READ_DEVICE_IDENTIFICATION,
                    {"connection_type": "tcp", "host": "10.0.0.8"},
                    blocking=True,
                )

            await hass.services.async_call(
                DOMAIN,
                SERVICE_EXPORT_GENERIC_DEVICE,
                {"entry_id": prefix_entry.entry_id, "prefix": "em"},
                blocking=True,
            )
            _store(
                hass,
                _entry(
                    {
                        "prefix": "em2",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device(prefix="em", device_entry_id="em-2")],
                    }
                ),
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_EXPORT_GENERIC_DEVICE,
                    {"prefix": "em"},
                    blocking=True,
                )
            boom_entry = _store(
                hass,
                _entry(
                    {
                        "prefix": "boom",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device(prefix="boom", device_entry_id="boom-1")],
                    }
                ),
            )
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_EXPORT_GENERIC_DEVICE,
                    {"entry_id": boom_entry.entry_id},
                    blocking=True,
                )
            invalid_entry = _store(
                hass,
                _entry(
                    {
                        "prefix": "invalid",
                        "template": GENERIC_TEMPLATE_SENTINEL,
                        "devices": [_device(prefix="invalid", device_entry_id="bad-1")],
                    }
                ),
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_EXPORT_GENERIC_DEVICE,
                    {"entry_id": invalid_entry.entry_id, "device_entry_id": "bad-1"},
                    blocking=True,
                )
            plain = _store(
                hass,
                _entry(
                    {
                        "prefix": "plain",
                        "template": "sungrow_sh",
                        "devices": [_device(template="sungrow_sh", prefix="plain")],
                    }
                ),
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_EXPORT_GENERIC_DEVICE,
                    {"entry_id": plain.entry_id},
                    blocking=True,
                )

            saved_domain = hass.data.pop(DOMAIN)
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN, "performance_monitor", {}, blocking=True
                )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN, "performance_reset", {}, blocking=True
                )
            hass.data[DOMAIN] = saved_domain
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN, "add_entity_prefix", {}, blocking=True
                )
            current_devices = list(prefix_entry.data.get("devices") or [])
            current_devices.append(
                _device(
                    prefix="keep",
                    device_entry_id="keep-1",
                    entity_id_strategy=EntityIdStrategy.LEGACY_PREFIXED,
                )
            )
            hass.config_entries.async_update_entry(
                prefix_entry, data={**prefix_entry.data, "devices": current_devices}
            )
            await hass.services.async_call(
                DOMAIN,
                "add_entity_prefix",
                {"entry_id": prefix_entry.entry_id, "device_entry_id": "em-1"},
                blocking=True,
            )
            with patch.object(init_module, "loaded_modbus_entries", return_value=[]):
                await hass.services.async_call(
                    DOMAIN, "reload_templates", {}, blocking=True
                )
                await hass.services.async_call(
                    DOMAIN, "performance_reset", {}, blocking=True
                )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_READ_DEVICE_IDENTIFICATION,
                    {"connection_type": "nope"},
                    blocking=True,
                )
            identified["error"] = "validation"

            async def _invalid(_hass, _params):
                raise ServiceValidationError("bad")

            with patch.object(
                init_module,
                "async_read_device_identification_probe",
                side_effect=_invalid,
            ):
                with pytest.raises(ServiceValidationError):
                    await hass.services.async_call(
                        DOMAIN,
                        SERVICE_READ_DEVICE_IDENTIFICATION,
                        {"connection_type": "tcp", "host": "10.0.0.8"},
                        blocking=True,
                    )
            hass.config_entries.async_update_entry(
                plain, data={**plain.data, "devices": "nope"}
            )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_EXPORT_GENERIC_DEVICE,
                    {"entry_id": plain.entry_id},
                    blocking=True,
                )
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN,
                    SERVICE_EXPORT_GENERIC_DEVICE,
                    {"entry_id": prefix_entry.entry_id, "device_entry_id": "missing"},
                    blocking=True,
                )
            with patch.object(
                init_module,
                "loaded_modbus_entries",
                side_effect=RuntimeError("entries"),
            ):
                with pytest.raises(HomeAssistantError):
                    await hass.services.async_call(
                        DOMAIN, "performance_monitor", {}, blocking=True
                    )
                with pytest.raises(HomeAssistantError):
                    await hass.services.async_call(
                        DOMAIN, "performance_reset", {}, blocking=True
                    )
            with patch.object(
                init_module.er, "async_get", side_effect=RuntimeError("registry")
            ):
                with pytest.raises(HomeAssistantError):
                    await hass.services.async_call(
                        DOMAIN,
                        "add_entity_prefix",
                        {"entry_id": prefix_entry.entry_id},
                        blocking=True,
                    )
        finally:
            for item in patches:
                item.stop()
            await hass.async_stop()

    asyncio.run(_run())
