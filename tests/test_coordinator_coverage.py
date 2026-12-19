"""Coordinator behavior without a device: collect, poll, write, and failures."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.modbus_manager import coordinator as coordinator_module
from custom_components.modbus_manager.const import (
    GENERIC_TEMPLATE_SENTINEL,
    POST_WRITE_SETTLE_SECONDS,
    POST_WRITE_SETTLE_WINET_SECONDS,
    EntityIdStrategy,
)
from custom_components.modbus_manager.coordinator import (
    ModbusCoordinator,
    filter_by_firmware_version,
)
from custom_components.modbus_manager.register_optimizer import RegisterRange


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


class _Bus:
    def __init__(self) -> None:
        self.listeners: list[tuple] = []

    def async_listen(self, event, callback):
        self.listeners.append((event, callback))
        return lambda: None


class _Hub:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.result = SimpleNamespace(registers=[10, 20, 30, 40, 0x4142, 0x4200])
        self.fail: Exception | None = None

    async def async_pb_call(self, slave_id, address, value, call_type):
        self.calls.append((slave_id, address, value, call_type))
        if self.fail:
            raise self.fail
        return self.result


class _Entity:
    def __init__(self, entity_id, unique_id, disabled, entry_id) -> None:
        self.entity_id = entity_id
        self.unique_id = unique_id
        self.disabled = disabled
        self.disabled_by = "user" if disabled else None
        self.config_entry_id = entry_id


class _Registry:
    def __init__(self, entities: list[_Entity]) -> None:
        self.entities = {item.entity_id: item for item in entities}

    def async_get(self, entity_id):
        return self.entities.get(entity_id)


class _Device:
    def __init__(self, sw_version: str) -> None:
        self.id = "dev-1"
        self.sw_version = sw_version


class _DeviceRegistry:
    def __init__(self, device: _Device | None) -> None:
        self.device = device
        self.updated = None

    def async_get_device_by_identifier(self, ident, entry_id):
        return self.device

    def async_get_device(self, identifiers=None):
        return self.device

    def async_update_device(self, device_id, sw_version=None):
        self.updated = (device_id, sw_version)
        if self.device is not None:
            self.device.sw_version = sw_version


def _entry(data: dict, options: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        data=data,
        options=options or {},
        entry_id="entry-1",
        title="Hub",
    )


def _template() -> dict:
    return {
        "manufacturer": "Sungrow",
        "display_name": "SH",
        "firmware_version": "1.0.0",
        "sunspec_enabled": True,
        "sunspec_models": {103: 40000},
        "keepalive_groups": {
            "power": {
                "name": "Power",
                "interval": 30,
                "min_write_spacing_ms": 100,
                "max_failures": 3,
            }
        },
        "dynamic_config": {
            "valid_models": {
                "SH10": {
                    "phases": 1,
                    "mppt_count": 1,
                    "modules": 1,
                    "connectors": 1,
                    "max_charge_power": 5000,
                    "type_code": 10,
                }
            },
            "firmware_version": {
                "default": "1.0.0",
                "options": {"1.0.0": "current"},
                "sensor_replacements": {"power": {"1.0.0": {"scale": 0.1}}},
            },
            "protocol_version": {
                "default": "1.0.0",
                "options": {"1.0.0": "a"},
                "sensor_replacements": {"power": {"1.0.0": {"precision": 1}}},
            },
            "phases": {"default": 3},
            "dual_channel": {"default": False},
            "battery_config": {"default": "none"},
            "note": "skip-me",
        },
        "sensors": [
            {
                "unique_id": "power",
                "name": "SG Power",
                "address": 10,
                "input_type": "input",
                "data_type": "uint16",
                "scan_group": "fast",
                "scale": 1,
                "map": {"10": "ten"},
                "firmware_min_version": "0.1.0",
            },
            {
                "unique_id": "future",
                "name": "Future",
                "address": 11,
                "firmware_min_version": "9.0.0",
            },
            {
                "unique_id": "weird_fw",
                "name": "Weird",
                "address": 12,
                "firmware_min_version": "zzz",
            },
            {
                "unique_id": "mppt_2",
                "name": "MPPT 2",
                "address": 13,
            },
            {
                "unique_id": "phase_b",
                "name": "Phase B",
                "address": 14,
            },
            {
                "unique_id": "module_2",
                "name": "Module 2",
                "address": 15,
            },
            {
                "unique_id": "connector_2",
                "name": "Connector 2",
                "address": 16,
            },
            {
                "unique_id": "sun_power",
                "name": "Sun",
                "address": 20,
                "input_type": "input",
                "sunspec_model": 103,
                "sunspec_offset": 4,
            },
            {
                "unique_id": "sun_missing",
                "name": "Sun miss",
                "address": 21,
                "sunspec_model": 999,
                "sunspec_offset": 1,
            },
            {
                "unique_id": "gated",
                "name": "Gated",
                "address": 22,
                "condition": "dual_channel == true",
            },
            {
                "unique_id": "kept",
                "name": "Kept",
                "address": 23,
                "condition": "phases == 1",
            },
            {
                "unique_id": "proto_high",
                "name": "Proto",
                "address": 24,
                "protocol_min_version": "5.0.0",
            },
            {
                "unique_id": "inverter_firmware_info",
                "name": "FW",
                "address": 30,
                "data_type": "string",
                "count": 2,
            },
            {"unique_id": "no_addr", "name": "Skip"},
            {
                "unique_id": "always",
                "name": "Always",
                "address": 31,
                "always_poll": True,
            },
        ],
        "controls": [
            {
                "unique_id": "limit",
                "name": "Limit",
                "address": 40,
                "type": "number",
                "unit_of_measurement": "kW",
                "max_value": "{{max_charge_power * 0.5}}",
                "min_value": "{{phases}}",
                "keepalive": {
                    "group": "power",
                    "clamp_max_to_register": "{PREFIX}_power",
                    "clamp_min_to_register": "power",
                },
            },
            {
                "unique_id": "badmax",
                "name": "Bad max",
                "address": 41,
                "type": "number",
                "max_value": "{{not_python}}",
            },
            {
                "unique_id": "badmin",
                "name": "Bad min",
                "address": 42,
                "type": "number",
                "min_value": "{{not_python}}",
            },
            {
                "unique_id": "ref",
                "name": "Ref",
                "address": 43,
                "type": "number",
                "max_value_from_register": "{PREFIX}_power",
                "min_value_from_register": {"register_unique_id": "{PREFIX}_power"},
            },
            {
                "unique_id": "orphan",
                "name": "Orphan",
                "address": 44,
                "type": "switch",
                "keepalive": {"group": "missing"},
            },
            {
                "unique_id": "kw_limit",
                "name": "kW limit",
                "address": 45,
                "type": "number",
                "unit_of_measurement": "kW",
                "max_value": "{{phases}}",
            },
            {"unique_id": "notyped", "name": "No type", "address": 47},
            {
                "unique_id": "mode",
                "name": "Mode",
                "address": 46,
                "type": "select",
                "options": {"1": "On"},
                "map": {"1": "On"},
            },
        ],
        "calculated": [
            {
                "unique_id": "sum",
                "name": "Sum",
                "state": "sensor.{PREFIX}_power",
                "availability": "1",
            }
        ],
        "binary_sensors": [
            {
                "unique_id": "flag",
                "name": "Flag",
                "address": 50,
                "input_type": "holding",
                "state": "on",
            },
            {"unique_id": "calc_bin", "name": "Calc", "state": "off"},
        ],
    }


def _devices() -> list[dict]:
    return [
        {
            "type": "inverter",
            "template": "sungrow_sh",
            "prefix": "SG",
            "slave_id": 1,
            "selected_model": "SH10",
            "firmware_version": "1.0.0",
            "protocol_version": "1.0.0",
            "connection_type": "LAN",
            "battery_enabled": True,
            "device_entry_id": "sg-1",
        },
        {
            "type": "battery",
            "template": "missing_template",
            "prefix": "SBR",
            "slave_id": 200,
        },
        {"type": "meter", "prefix": "NO"},
        {
            "type": "generic",
            "template": GENERIC_TEMPLATE_SENTINEL,
            "prefix": "GEN",
            "slave_id": 3,
            "generic_registers": [
                {
                    "type": "sensor",
                    "unique_id": "gen_power",
                    "name": "Gen",
                    "address": 1,
                    "input_type": "holding",
                    "data_type": "uint16",
                }
            ],
        },
        {
            "type": "generic",
            "template": GENERIC_TEMPLATE_SENTINEL,
            "prefix": "BAD",
            "slave_id": 4,
            "generic_registers": [{"unique_id": "1bad", "address": 1}],
        },
    ]


def _coordinator(data: dict | None = None, options: dict | None = None):
    hass = SimpleNamespace(bus=_Bus(), data={}, is_stopping=False)
    payload = data or {
        "prefix": "SG",
        "host": "10.0.0.8",
        "port": 502,
        "devices": _devices(),
        "selected_model": "SH10",
        "post_write_settle_milliseconds": 0,
        "scan_group_fast": 10,
        "scan_group_medium": 30,
        "scan_group_slow": 600,
    }
    entry = _entry(payload, options)
    hub = _Hub()
    with patch("homeassistant.helpers.frame.report_usage"):
        coord = ModbusCoordinator(hass, hub, payload, entry)
    return coord, hub


def test_entity_cache_single_flight() -> None:
    """A second collect waits for the in-flight build instead of starting another."""

    async def _run() -> None:
        coord, _hub = _coordinator()
        started = asyncio.Event()
        release = asyncio.Event()
        calls = {"n": 0}

        async def _build():
            calls["n"] += 1
            started.set()
            await release.wait()
            return {
                "sensors": [{"unique_id": "one"}],
                "controls": [],
                "calculated": [],
                "binary_sensors": [],
            }

        coord._build_entity_cache_unlocked = _build
        first = asyncio.create_task(coord._collect_all_registers())
        await started.wait()
        second = asyncio.create_task(coord._collect_all_registers())
        await asyncio.sleep(0)
        expect(calls["n"] == 1)
        release.set()
        one = await first
        two = await second
        expect(two is one)
        expect(calls["n"] == 1)

    asyncio.run(_run())


def test_firmware_filter_and_conditions() -> None:
    """Firmware gates and condition syntax follow the template rules."""
    kept = filter_by_firmware_version(
        [
            {"name": "new", "firmware_min_version": "2.0.0"},
            {"name": "old", "firmware_min_version": "1.0.0"},
            {"name": "plain"},
            {"name": "text", "firmware_min_version": "m"},
        ],
        "1.5.0",
    )
    names = [item["name"] for item in kept]
    expect("new" not in names and "old" in names and "plain" in names)
    expect("text" not in names)
    expect(filter_by_firmware_version([{"name": "x"}], "1") == [{"name": "x"}])
    expect(filter_by_firmware_version([None], "1") == [None])

    coord, _hub = _coordinator()
    expect(coord._evaluate_single_condition("mode not in ['a', 'b']", {"mode": "c"}))
    expect(
        not coord._evaluate_single_condition("mode not in ['a']", {"mode": ["a", "z"]})
    )
    expect(coord._evaluate_single_condition("mode in ['a', 'b']", {"mode": "a"}))
    expect(coord._evaluate_single_condition("flags in ['a']", {"flags": ["a"]}))
    expect(not coord._evaluate_single_condition("mode in ['a']", {"mode": "z"}))
    expect(coord._evaluate_single_condition("flag != true", {"flag": False}))
    expect(coord._evaluate_single_condition("count != 2", {"count": 1}))
    expect(coord._evaluate_single_condition("name != sg", {"name": "other"}))
    expect(coord._evaluate_single_condition("count != bad", {}))
    expect(coord._evaluate_single_condition("flag == true", {"flag": 1}))
    expect(coord._evaluate_single_condition("count == 2", {"count": "2"}))
    expect(coord._evaluate_single_condition("name == sg", {"name": "sg"}))
    expect(not coord._evaluate_single_condition("count == bad", {}))
    expect(coord._evaluate_single_condition("count >= 2", {"count": "3"}))
    expect(not coord._evaluate_single_condition("count >= no", {"count": 3}))
    expect(coord._evaluate_single_condition("just text", {}))
    expect(
        coord._filter_by_conditions(
            [{"name": "a", "condition": "count == 1"}, {"name": "b"}],
            {"count": 1},
        )[0]["name"]
        == "a"
    )
    expect(len(coord._filter_by_conditions([{"name": "a"}], {"count": 1})) == 1)
    expect(coord._filter_by_conditions([None], {}) == [None])
    expect(
        coord._filter_by_model_config([{"unique_id": "mppt_1"}], {})[0]["unique_id"]
        == "mppt_1"
    )
    filtered = coord._filter_by_model_config(
        [
            {"unique_id": "mppt_1", "name": "A"},
            {"unique_id": "mppt2", "name": "B"},
            {"unique_id": "phase_a", "name": "C"},
            {"unique_id": "phase_c", "name": "D"},
            {"unique_id": "max_current_phase_2", "name": "E"},
            {"unique_id": "other", "name": "F"},
        ],
        {"mppt_count": 1, "phases": 1, "ignored": None, "note": "x"},
    )
    ids = [item["unique_id"] for item in filtered]
    expect("mppt2" not in ids and "phase_c" not in ids)
    expect("other" in ids and "mppt_1" in ids)
    expect(coord._filter_by_model_config([None], {"mppt_count": 1}) == [None])
    expect(
        coord._filter_battery_template_by_modules([{"unique_id": "m"}], 2)
        == [{"unique_id": "m"}]
    )
    kept = coord._filter_battery_template_by_modules(
        [
            {"unique_id": "module_1_soc", "name": "Module 1 SoC", "register": 10756},
            {"unique_id": "module_2_soc", "name": "Module 2 SoC", "register": 10764},
            {"unique_id": "pack_soc", "name": "Pack SoC", "register": 13022},
        ],
        1,
    )
    kept_ids = [item["unique_id"] for item in kept]
    expect("module_1_soc" in kept_ids and "pack_soc" in kept_ids)
    expect("module_2_soc" not in kept_ids)


def test_value_decode_and_small_helpers() -> None:
    """Each stored data type decodes, and the small helpers stay stable."""
    coord, _hub = _coordinator()
    expect(coord._process_register_value(None, {"data_type": "uint16"}) is None)
    expect(coord._process_register_value(0x9000, {"data_type": "int16"}) < 0)
    expect(coord._process_register_value(4, {"data_type": "int16"}) == 4)
    expect(coord._process_register_value(7, {"data_type": "custom"}) == 7)
    expect(coord._process_register_value(4, {"data_type": "uint16"}) == 4)
    expect(coord._process_register_value(1.5, {"data_type": "float"}) == 1.5)
    expect(
        coord._process_register_value([1], {"data_type": "uint32", "byte_order": "big"})
        == 1
    )
    wide = coord._process_register_value(
        [0, 2], {"data_type": "int32", "byte_order": "big", "swap": "none"}
    )
    expect(isinstance(wide, int))
    expect(
        isinstance(
            coord._process_register_value([0x3F80, 0], {"data_type": "float32"}),
            float,
        )
    )
    expect(coord._process_register_value([1], {"data_type": "float32"}) == 1.0)
    expect(coord._process_register_value([1], {"data_type": "float64"}) == 1.0)
    expect(
        isinstance(
            coord._process_register_value([0x3FF0, 0, 0, 0], {"data_type": "float64"}),
            float,
        )
    )
    expect(coord._process_register_value([0x4142], {"data_type": "string"}) == "AB")
    expect(coord._process_register_value(0x4142, {"data_type": "string"}) == "AB")
    expect(coord._process_register_value([], {"data_type": "uint16"}) == 0)
    expect(coord._process_register_value([], {"data_type": "float32"}) == 0.0)
    expect(coord._process_register_value([], {"data_type": "float64"}) == 0.0)
    expect(
        coord._process_register_value(
            65535, {"data_type": "uint16", "nan_value": 65535}
        )
        is None
    )
    scaled = coord._process_register_value(
        2,
        {
            "data_type": "uint16",
            "type": "select",
            "scale": 2,
            "offset": 1,
            "precision": 0,
        },
    )
    expect(scaled == 5)
    expect(
        coord._process_register_value(object(), {"data_type": "int16", "name": "bad"})
        is None
    )
    expect(coord._create_register_key({"unique_id": "a", "address": 3}) == "a_3")
    expect(coord._create_register_key({}) == "unknown_0")
    coord.register_data["a_3"] = {"processed_value": 1}
    expect(coord.get_register_data("a_3")["processed_value"] == 1)
    expect(coord.get_register_data("missing") is None)
    expect(coord.get_all_register_data()["a_3"]["processed_value"] == 1)

    grouped = coord._group_registers_by_scan_group(
        [{"unique_id": "a", "address": 1, "scan_group": "slow"}]
    )
    expect("slow" in grouped)
    expect(
        coord._classify_modbus_error(TimeoutError("timed out")).startswith("timeout")
    )
    expect("connection" in coord._classify_modbus_error(ConnectionError("connect")))
    expect(
        "Modbus"
        in coord._classify_modbus_error(type("ModbusException", (Exception,), {})("x"))
    )
    expect("RuntimeError" in coord._classify_modbus_error(RuntimeError("other")))

    span = SimpleNamespace(registers=[{"unique_id": "p"}, {"name": "q"}, {}])
    expect(coord._get_register_range_debug_info(span) == "p, q, ?")
    expect(
        coord._get_register_range_debug_info(SimpleNamespace(registers=[])) == "unknown"
    )

    prefixed = coord._process_entities_with_prefix(
        [{"unique_id": "power", "name": "SG Power"}],
        "SG",
        "sungrow_sh",
        EntityIdStrategy.HA_GENERATED,
    )
    expect("default_entity_id" not in prefixed[0])
    expect(prefixed[0]["name"] == "Power")
    unprefixed = coord._process_entities_with_prefix(
        [{"unique_id": "power", "name": "Power"}],
        "SG",
        "sungrow_sh",
        EntityIdStrategy.LEGACY_UNPREFIXED,
    )
    expect("default_entity_id" in unprefixed[0])
    expect(coord._process_entities_with_prefix([None], "SG", "t") == [None])

    coord.entry.data["post_write_settle_milliseconds"] = -5
    expect(coord._post_write_settle_seconds() == 0)
    del coord.entry.data["post_write_settle_milliseconds"]
    coord.entry.data["devices"] = []
    coord.entry.data["connection_type"] = "WINET"
    expect(coord._post_write_settle_seconds() == POST_WRITE_SETTLE_WINET_SECONDS)
    coord.entry.data["devices"] = [{"connection_type": "LAN"}]
    expect(coord._post_write_settle_seconds() == POST_WRITE_SETTLE_SECONDS)
    coord.entry.data["devices"] = "nope"
    expect(coord._post_write_settle_seconds() == POST_WRITE_SETTLE_WINET_SECONDS)

    found, source = coord._resolve_device_or_entry_value({"phases": 3}, "phases", 1)
    expect(found == 3 and source == "device")
    found, source = coord._resolve_device_or_entry_value({}, "host", "x")
    expect(source == "entry" and found == "10.0.0.8")
    found, source = coord._resolve_device_or_entry_value({}, "missing", "d")
    expect(source == "default" and found == "d")
    expect("devices" in coord._build_cache_signature())
    coord.invalidate_cache()
    expect(coord._cache_initialized is False)


def test_collect_poll_and_write() -> None:
    """A scripted template is collected, polled, and written without a device."""

    async def _run() -> None:
        templates = {"sungrow_sh": _template()}

        async def _load(name):
            return templates.get(name)

        async def _sunspec(**_kwargs):
            return {103: 40000}

        registry = _Registry([])
        with (
            patch.object(coordinator_module, "get_template_by_name", side_effect=_load),
            patch.object(
                coordinator_module,
                "detect_sunspec_model_addresses",
                side_effect=_sunspec,
            ),
            patch.object(coordinator_module.er, "async_get", return_value=registry),
            patch.object(coordinator_module, "hub_is_connected", return_value=True),
        ):
            coord, hub = _coordinator()
            entities = await coord._collect_all_registers()
            expect(entities["sensors"])
            expect(
                any(
                    item.get("unique_id", "").endswith("gen_power")
                    or "gen_power" in item.get("unique_id", "")
                    for item in entities["sensors"]
                )
            )
            expect(entities["calculated"])
            expect(entities["binary_sensors"])
            cached = await coord._collect_all_registers()
            expect(cached is entities)
            combined = await coord._collect_calculated_registers()
            expect(combined)

            coord.entry.data = dict(coord.entry.data)
            coord.entry.data["selected_model"] = "OTHER"
            refreshed = await coord._collect_all_registers()
            expect(refreshed["sensors"])

            disabled_id = refreshed["sensors"][0]["unique_id"]
            registry.entities["sensor.one"] = _Entity(
                "sensor.one", disabled_id, True, coord.entry.entry_id
            )
            registry.entities["sensor.other"] = _Entity(
                "sensor.other", "nope", True, "other-entry"
            )
            registry.entities["sensor.on"] = _Entity(
                "sensor.on", "kept", False, coord.entry.entry_id
            )
            registry.entities["sensor.blank"] = _Entity(
                "sensor.blank", "  ", True, coord.entry.entry_id
            )
            expect(disabled_id in coord._disabled_unique_ids())
            coord.invalidate_poll_cache()
            await coord._ensure_register_interval_cache()
            expect(coord._poll_cache_ready is True)
            await coord._ensure_register_interval_cache()

            data = await coord._async_update_data()
            expect(data is coord.register_data)
            expect(hub.calls)

            wrote = await coord.async_pb_write(
                1, 10, 5, "write_register", refresh=False
            )
            expect(wrote is True)
            coord.entry.data["post_write_settle_milliseconds"] = 1
            with patch.object(coordinator_module.asyncio, "sleep", new=AsyncMock()):
                wrote_refresh = await coord.async_pb_write(1, 10, 6, "write_register")
            expect(wrote_refresh is True)
            hub.result = None
            expect(await coord.async_pb_write(1, 10, 7, "write_register") is False)
            hub.result = SimpleNamespace(registers=[1])
            expect(
                await coord.async_pb_write(
                    1, 10, 8, "write_register", guard=lambda: False
                )
                is False
            )
            coord._is_unloading = True
            expect(
                await coord.async_pb_write(
                    1, 10, 9, "write_register", guard=lambda: True
                )
                is False
            )
            coord._is_unloading = False

            coord.invalidate_poll_cache()
            await coord._async_read_written_register(1, 10)
            coord._is_unloading = True
            await coord._async_read_written_register(1, 10)
            coord._is_unloading = False
            await coord._async_read_written_register(99, 999)

            device_registry = _DeviceRegistry(_Device("old"))
            coord.register_data = {
                "sg_inverter_firmware_info_30": {
                    "processed_value": "SAPPHIRE-H\x00junk"
                }
            }
            with patch.object(
                coordinator_module.dr, "async_get", return_value=device_registry
            ):
                await coord._update_device_firmware_from_register()
            expect(device_registry.updated is not None)
            await coord._update_device_firmware_from_register()

            coord._is_unloading = True
            expect(await coord._async_update_data() is coord.register_data)
            coord._is_unloading = False

            listener = coord.hass.bus.listeners[0][1]
            event = SimpleNamespace(
                data={"action": "update", "entity_id": "sensor.one", "changes": {}}
            )
            listener(event)
            event.data["changes"] = {"disabled_by": "user"}
            listener(event)
            listener(
                SimpleNamespace(data={"action": "remove", "entity_id": "sensor.one"})
            )
            listener(
                SimpleNamespace(data={"action": "create", "entity_id": "sensor.on"})
            )
            registry.entities["sensor.off"] = _Entity(
                "sensor.off", "x", True, coord.entry.entry_id
            )
            listener(
                SimpleNamespace(data={"action": "create", "entity_id": "sensor.off"})
            )
            listener(
                SimpleNamespace(
                    data={
                        "action": "update",
                        "entity_id": "missing",
                        "changes": {"disabled_by": "user"},
                    }
                )
            )
            coord._is_unloading = True
            listener(event)
            coord._is_unloading = False

            task = asyncio.get_running_loop().create_task(asyncio.sleep(0))
            coord._update_task = task
            await coord.async_shutdown()
            expect(coord._is_unloading is True)
            expect(coord.register_data == {})

    asyncio.run(_run())


def test_legacy_conversion_and_failures() -> None:
    """Legacy entries, offline hubs, and bad reads stay inside the coordinator."""

    async def _run() -> None:
        async def _load(name):
            if name == "boom":
                raise RuntimeError("template")
            if name == "sungrow_sh":
                return {
                    "dynamic_config": {"valid_models": {"SH10": {"phases": 3}}},
                    "sensors": [{"unique_id": "p", "name": "P", "address": 1}],
                }
            return None

        with (
            patch.object(coordinator_module, "get_template_by_name", side_effect=_load),
            patch.object(coordinator_module, "hub_is_connected", return_value=True),
            patch.object(
                coordinator_module.er, "async_get", return_value=_Registry([])
            ),
        ):
            coord, hub = _coordinator(
                {
                    "prefix": "SG",
                    "template": "sungrow_sh",
                    "slave_id": 1,
                    "host": "10.0.0.9",
                    "battery_template": "sbr_battery",
                    "battery_prefix": "SBR",
                    "battery_slave_id": 200,
                    "battery_modules": 4,
                    "firmware_version": "1.0.0",
                    "phases": 3,
                    "selected_model": "SH10",
                    "post_write_settle_milliseconds": 0,
                }
            )
            devices = coord._convert_legacy_to_devices_array()
            expect(len(devices) == 2)
            expect(devices[1]["modules"] == 4)
            entities = await coord._collect_registers_from_devices(devices)
            expect(entities["sensors"])
            empty = await coord._collect_registers_from_devices(5)
            expect(empty["sensors"] == [])
            missing = await coord._extract_config_from_model("", "sungrow_sh")
            expect(missing == {})
            expect(await coord._extract_config_from_model("NOPE", "sungrow_sh") == {})
            expect(await coord._extract_config_from_model("SH10", "absent") == {})
            expect(await coord._extract_config_from_model("SH10", "boom") == {})
            plain = await coord._extract_config_from_model("SH10", "sungrow_sh")
            expect(plain.get("phases") == 3)

            bare = _coordinator({"prefix": "X", "host": "h"})
            expect(bare[0]._convert_legacy_to_devices_array() == [])
            bare[0].entry.data = SimpleNamespace()
            expect(bare[0]._convert_legacy_to_devices_array() == [])

            def _boom_signature():
                raise RuntimeError("sig")

            coord._build_cache_signature = _boom_signature
            failed = await coord._collect_all_registers()
            expect(failed["sensors"] == [])

            async def _raise():
                raise RuntimeError("collect")

            coord._collect_all_registers = _raise
            expect(await coord._collect_calculated_registers() == [])

        state = {"up": False, "ensure": True}

        def _connected(_hub):
            return state["up"]

        async def _ensure(_hub, _timeout):
            if state["ensure"]:
                state["up"] = True
                return True
            return False

        with (
            patch.object(coordinator_module, "get_template_by_name", side_effect=_load),
            patch.object(
                coordinator_module, "hub_is_connected", side_effect=_connected
            ),
            patch.object(
                coordinator_module, "async_ensure_hub_connected", side_effect=_ensure
            ),
            patch.object(
                coordinator_module.er, "async_get", return_value=_Registry([])
            ),
        ):
            offline, _hub = _coordinator(
                {
                    "prefix": "SG",
                    "host": "h",
                    "devices": [
                        {
                            "template": "sungrow_sh",
                            "prefix": "SG",
                            "slave_id": 1,
                            "type": "inverter",
                        }
                    ],
                    "post_write_settle_milliseconds": 0,
                }
            )
            await offline._async_update_data()
            expect(state["up"] is True)

            state["up"] = False
            state["ensure"] = False
            try:
                await offline._async_update_data()
                raised = False
            except UpdateFailed:
                raised = True
            expect(raised)
            try:
                await offline._async_update_data()
                raised_again = False
            except UpdateFailed:
                raised_again = True
            expect(raised_again)

            state["up"] = True

            async def _explode():
                raise RuntimeError("poll")

            offline._collect_all_registers = _explode
            offline._poll_cache_ready = False
            try:
                await offline._async_update_data()
                exploded = False
            except UpdateFailed:
                exploded = True
            expect(exploded)

            class _BrokenGroups:
                def __bool__(self) -> bool:
                    return True

                def items(self):
                    raise RuntimeError("items")

                def keys(self):
                    return ["fast"]

            offline._cached_registers_by_scan_group = _BrokenGroups()
            expect(offline._due_scan_groups() == {"fast"})

            def _boom_due():
                raise RuntimeError("due")

            offline._due_scan_groups = _boom_due
            offline._cached_registers_by_scan_group = {"fast": [{"unique_id": "a"}]}
            expect(offline._get_registers_due_for_update() == [{"unique_id": "a"}])
            offline._update_coordinator_interval(object())

            span = RegisterRange(
                start_address=1,
                end_address=2,
                registers=[
                    {
                        "input_type": "holding",
                        "address": 1,
                        "slave_id": 1,
                        "unique_id": "a",
                        "read_function_code": 4,
                    },
                    {
                        "input_type": "input",
                        "address": 2,
                        "slave_id": 2,
                        "unique_id": "b",
                    },
                ],
            )
            offline._cache_initialized = True
            offline._cached_registers_by_scan_group = {"fast": span.registers}
            words = await offline._read_register_range(span)
            expect(words == [10, 20, 30, 40, 0x4142, 0x4200])
            offline.hub.result = None
            expect(await offline._read_register_range(span) is None)
            offline._is_unloading = True
            expect(await offline._read_register_range(span) is None)
            offline._is_unloading = False
            offline._cache_initialized = False
            offline._cached_registers_by_scan_group = {}
            expect(await offline._read_register_range(span) is None)
            offline.hub.fail = TimeoutError("timed out")
            expect(await offline._read_register_range(span) is None)
            offline.hub.fail = ConnectionError("connect")
            expect(await offline._read_register_range(span) is None)
            offline.hub.fail = type("ModbusException", (Exception,), {})("bus")
            expect(await offline._read_register_range(span) is None)
            with patch.object(
                coordinator_module, "hub_is_connected", return_value=False
            ):
                expect(await offline._read_register_range(span) is None)

            good = RegisterRange(
                start_address=1,
                end_address=1,
                registers=[
                    {
                        "unique_id": "mode",
                        "address": 1,
                        "slave_id": 1,
                        "data_type": "uint16",
                        "type": "select",
                        "map": {"10": "ten"},
                        "scale": 1,
                    },
                    {
                        "unique_id": "label",
                        "address": 1,
                        "slave_id": 1,
                        "data_type": "string",
                        "type": "select",
                        "map": {"A": "alpha"},
                    },
                    None,
                ],
            )
            offline.hub.fail = None
            offline.hub.result = SimpleNamespace(registers=[10])
            offline._distribute_data([10], good)
            expect(any("mode" in key for key in offline.register_data))
            offline._distribute_data([10], SimpleNamespace(registers=None))

            offline.register_data = {
                "x_inverter_firmware_info_1": {"processed_value": ""},
                "skip": "unknown",
                "meter": None,
            }
            expect(offline._extract_firmware_register_value("missing") is None)
            expect(offline._extract_firmware_register_value("skip") is None)
            expect(
                offline._extract_firmware_register_value("inverter_firmware") is None
            )
            offline.register_data["fw"] = "\x00"
            expect(offline._extract_firmware_register_value("fw") is None)
            offline.register_data["fw"] = "  SAP\x00rest"
            expect(offline._extract_firmware_register_value("fw") == "SAP")
            offline.entry.data["devices"] = []
            await offline._update_device_firmware_from_register()
            offline.entry.data["devices"] = [
                {"type": "meter", "prefix": "M", "slave_id": 1}
            ]
            with patch.object(
                coordinator_module.dr, "async_get", side_effect=RuntimeError("reg")
            ):
                await offline._update_device_firmware_from_register()

            sbr, _hub = _coordinator(
                {
                    "prefix": "SG",
                    "host": "h",
                    "devices": [
                        {
                            "template": "sungrow_sh",
                            "prefix": "SG",
                            "slave_id": 1,
                            "type": "inverter",
                        },
                        {
                            "template": "sbr_pack",
                            "prefix": "SBR",
                            "slave_id": 200,
                            "type": "battery",
                        },
                    ],
                }
            )
            await sbr._collect_registers_from_devices(sbr.entry.data["devices"])

            coord.entry.options = {"phases": 2, "device_tunables": {"a": 1}}
            found, source = coord._resolve_device_or_entry_value({}, "phases", 1)
            expect(source == "options" and found == 2)

    asyncio.run(_run())


def test_coordinator_edge_paths() -> None:
    """Reconnect, empty polls, and the branches the happy path never takes."""

    async def _run() -> None:
        async def _load(name):
            if name == "plain":
                return {
                    "sensors": [
                        {
                            "unique_id": "p",
                            "name": "P",
                            "address": 1,
                            "input_type": "input",
                        }
                    ]
                }
            if name == "sungrow_sh":
                return _template()
            return None

        empty, _hub = _coordinator(
            {"prefix": "SG", "host": "h", "port": 502, "devices": []}
        )
        buckets = await empty._collect_all_registers()
        expect(buckets["sensors"] == [])

        one, hub = _coordinator(
            {
                "prefix": "SG",
                "host": "h",
                "port": 502,
                "selected_model": "SH10",
                "devices": [
                    {
                        "template": "sungrow_sh",
                        "prefix": "SG",
                        "slave_id": 1,
                        "type": "inverter",
                        "device_entry_id": "sg-1",
                    }
                ],
            }
        )
        with (
            patch.object(coordinator_module, "get_template_by_name", side_effect=_load),
            patch.object(
                coordinator_module,
                "detect_sunspec_model_addresses",
                new=AsyncMock(return_value={}),
            ),
        ):
            await one._collect_registers_from_devices(one.entry.data["devices"])
            expect(await one._extract_config_from_model("SH10", "plain") == {})

        expect(
            one._filter_by_model_config([{"unique_id": "a"}], {})
            == [{"unique_id": "a"}]
        )
        kept = one._filter_by_model_config(
            [{"unique_id": "phase_1"}, {"unique_id": "module_9"}],
            {"phases": None, "modules": 1, "note": "x"},
        )
        expect(len(kept) == 1)
        expect(one._filter_by_model_config([None], {"phases": 1}) == [None])
        expect(one._filter_by_conditions([None], {}) == [None])

        one._cached_registers_by_scan_group = {
            "fast": [{"address": 5, "slave_id": 2, "unique_id": "x"}],
            "medium": [],
        }
        expect(one._find_registers_for_io(1, 5) == [])
        expect(one._find_registers_for_io(2, 9) == [])
        expect(one._find_registers_for_io(2, 5)[0]["unique_id"] == "x")
        expect("fast" in one._due_scan_groups())
        one._cached_registers_by_scan_group = {}
        expect(one._due_scan_groups() == set())
        one._cached_registers_by_scan_group = {
            "fast": [{"unique_id": "a", "address": 1, "slave_id": 1}]
        }
        expect(one._get_registers_due_for_update()[0]["unique_id"] == "a")

        async def _down(_hub, _timeout):
            return False

        with (
            patch.object(coordinator_module, "hub_is_connected", return_value=False),
            patch.object(
                coordinator_module, "async_ensure_hub_connected", side_effect=_down
            ),
        ):
            try:
                await one._async_update_data()
                refused = False
            except UpdateFailed:
                refused = True
            expect(refused)

        one._poll_cache_ready = True
        one._cached_registers_by_scan_group = {
            "fast": [
                {
                    "address": 1,
                    "unique_id": "a",
                    "slave_id": 1,
                    "input_type": "holding",
                }
            ]
        }
        now = asyncio.get_running_loop().time()
        one._last_update_time = {"fast": now, "medium": now, "slow": now}
        one._scan_group_seconds = {"fast": 600, "medium": 600, "slow": 600}
        with patch.object(coordinator_module, "hub_is_connected", return_value=True):
            await one._async_update_data()

            one._last_update_time = {}

            async def _boom_read(_range):
                raise RuntimeError("read")

            one._read_register_range = _boom_read
            await one._async_update_data()

            async def _late():
                raise UpdateFailed("late")

            one._poll_cache_ready = False
            one._ensure_register_interval_cache = _late
            try:
                await one._async_update_data()
                late = False
            except UpdateFailed:
                late = True
            expect(late)

            one._ensure_register_interval_cache = (
                ModbusCoordinator._ensure_register_interval_cache.__get__(
                    one, ModbusCoordinator
                )
            )
            one._poll_cache_ready = True
            one._is_unloading = False
            one._cached_registers_by_scan_group = {
                "fast": [{"address": 1, "slave_id": 1, "unique_id": "a"}]
            }

            async def _boom_post(_range):
                raise RuntimeError("post")

            one._read_register_range = _boom_post
            await one._async_read_written_register(1, 1)
            await one._async_read_written_register(1, 99)

        def _split(*_args, **_kwargs):
            raise RuntimeError("split")

        one.register_optimizer.get_register_value = _split
        one._distribute_data(
            [1],
            RegisterRange(
                start_address=1,
                end_address=1,
                registers=[{"name": "broken", "unique_id": "b"}],
            ),
        )

        one.entry.data["devices"] = []
        await one._update_device_firmware_from_register()
        one.entry.data["devices"] = [
            {"type": "meter", "prefix": "M", "slave_id": 1, "device_entry_id": "m"}
        ]
        one.register_data = {"inverter_firmware_info_1": "ABC"}
        await one._update_device_firmware_from_register()

        class _EmptyRegistry:
            def async_get_device_by_identifier(self, ident, entry_id):
                return None

            def async_update_device(self, device_id, sw_version=None):
                return None

        one.entry.data["devices"] = [
            {
                "type": "inverter",
                "prefix": "SG",
                "slave_id": 1,
                "device_entry_id": "sg-1",
            }
        ]
        with patch.object(
            coordinator_module.dr, "async_get", return_value=_EmptyRegistry()
        ):
            await one._update_device_firmware_from_register()

        same = _Device("ABC")
        registry = _DeviceRegistry(same)
        with patch.object(coordinator_module.dr, "async_get", return_value=registry):
            await one._update_device_firmware_from_register()
        expect(registry.updated is None)

    asyncio.run(_run())


def test_device_failure_does_not_count_as_repeated_no_response() -> None:
    """Exception 0x04 keeps the last value and does not raise a repair."""

    async def _run() -> None:
        coord, hub = _coordinator()
        span = RegisterRange(
            start_address=13057,
            end_address=13058,
            registers=[
                {
                    "unique_id": "SH_max_soc",
                    "slave_id": 1,
                    "input_type": "holding",
                    "scan_group": "medium",
                    "address": 13057,
                }
            ],
        )
        noted: list[bool] = []

        def _note(*_args, **kwargs):
            noted.append(bool(kwargs.get("success")))

        coord.range_failures.note = _note
        hub.last_failure_keeps_last_value = True
        with patch.object(coordinator_module, "hub_is_connected", return_value=True):
            coord._note_range_read(span, success=False)
        expect(noted == [], "0x04 stays quiet")
        hub.last_failure_keeps_last_value = False
        with patch.object(coordinator_module, "hub_is_connected", return_value=True):
            coord._note_range_read(span, success=False)
        expect(noted == [False], noted)

        hub.fail = type("ServerDeviceFailureError", (Exception,), {})("0x04")
        with patch.object(coordinator_module, "hub_is_connected", return_value=True):
            expect(await coord._read_register_range(span) is None)
        expect(hub.last_failure_keeps_last_value is True, "read marks 0x04")

        class _Frozen:
            __slots__ = ("async_pb_call",)

        frozen = _Frozen()
        frozen.async_pb_call = hub.async_pb_call
        coord.hub = frozen
        hub.fail = type("ServerDeviceFailureError", (Exception,), {})("0x04")
        with patch.object(coordinator_module, "hub_is_connected", return_value=True):
            expect(await coord._read_register_range(span) is None)

    asyncio.run(_run())


def test_refresh_yields_between_listener_updates() -> None:
    """A refresh notifies every listener and lets the loop run between them."""

    async def _run() -> None:
        coord, _hub = _coordinator()
        order: list[str] = []

        def _first() -> None:
            order.append("first")

        def _boom() -> None:
            order.append("boom")
            raise RuntimeError("listener")

        def _second() -> None:
            order.append("second")

        coord._listeners = {
            1: (_first, None),
            2: (_boom, None),
            3: (_second, None),
        }

        await coord.async_update_listeners_yielding()
        expect(order == ["first", "boom", "second"], order)

        order.clear()
        marker_ran = asyncio.Event()

        async def _marker() -> None:
            order.append("marker")
            marker_ran.set()

        def _mark_and_schedule() -> None:
            order.append("listener")
            asyncio.get_running_loop().create_task(_marker())

        coord2, _hub2 = _coordinator()
        coord2._listeners = {
            1: (_mark_and_schedule, None),
            2: (lambda: order.append("after"), None),
        }
        await coord2.async_update_listeners_yielding()
        await marker_ran.wait()
        expect(order == ["listener", "marker", "after"], order)

        coord3, _hub3 = _coordinator()
        seen: list[str] = []
        coord3._listeners = {1: (lambda: seen.append("refresh"), None)}

        async def _fake_refresh(*_args, **_kwargs) -> None:
            coord3.async_update_listeners()

        with patch(
            "homeassistant.helpers.update_coordinator.DataUpdateCoordinator._async_refresh",
            side_effect=_fake_refresh,
        ):
            await coord3._async_refresh(log_failures=False)
        expect(seen == ["refresh"], seen)
        expect(coord3._listeners_pending is False, "cleared")
        expect(coord3._defer_listener_update is False, "defer off")

    asyncio.run(_run())
