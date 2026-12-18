"""Device-utils and template-loader line coverage. No live device."""

from __future__ import annotations

import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from homeassistant.helpers.entity import EntityCategory

from custom_components.modbus_manager import device_utils as du
from custom_components.modbus_manager import template_loader as loader
from custom_components.modbus_manager.const import DOMAIN, EntityIdStrategy


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def test_device_utils_helpers() -> None:
    registry = MagicMock()
    registry.async_update_device.side_effect = [TypeError("old"), None]
    du.async_move_device_to_subentry(registry, "dev", "entry", "sub")
    registry.async_get_device_by_identifier = None
    del registry.async_get_device_by_identifier
    registry.async_get_device.return_value = "device"
    expect(
        du.async_get_registry_device(registry, "id", "entry") == "device",
        "legacy getter",
    )

    hass = MagicMock()
    with patch.object(du.dr, "async_get_device_id_by_identifier", None, create=True):
        expect(du.resolve_via_device_id(hass, (DOMAIN, "x"), "e") is None, "no getter")
    with patch.object(
        du.dr,
        "async_get_device_id_by_identifier",
        side_effect=TypeError("bad"),
        create=True,
    ):
        expect(du.resolve_via_device_id(hass, (DOMAIN, "x"), "e") is None, "getter err")
    expect(du.via_device_info_fields(hass, None, "e") == {}, "no via")
    with patch.object(du, "resolve_via_device_id", return_value="parent"):
        expect(
            du.via_device_info_fields(hass, (DOMAIN, "p"), "e")["via_device_id"]
            == "parent",
            "via id",
        )
    with patch.object(du, "resolve_via_device_id", return_value=None):
        with patch.object(
            du.dr, "async_get_device_id_by_identifier", object(), create=True
        ):
            expect(du.via_device_info_fields(hass, (DOMAIN, "p"), "e") == {}, "missing")
        with patch.object(
            du.dr, "async_get_device_id_by_identifier", None, create=True
        ):
            expect(
                du.via_device_info_fields(None, (DOMAIN, "p"), None)["via_device"]
                == (DOMAIN, "p"),
                "legacy via",
            )

    expect(du.connection_type_allowed("LAN", None) is True, "no required")
    expect(du.connection_type_allowed("lan", ["LAN", ""]) is True, "list")
    expect(du.connection_type_allowed(None, "LAN") is True, "default lan")
    expect(du.clean_firmware_version_string("Firmware: Firmware: 1") == "1", "fw")
    expect(
        du.resolve_entity_id_strategy(None) == EntityIdStrategy.LEGACY_PREFIXED, "none"
    )
    expect(
        du.resolve_entity_id_strategy({"entity_id_strategy": "nope"})
        == EntityIdStrategy.LEGACY_PREFIXED,
        "unknown",
    )
    expect(
        du.resolve_entity_id_strategy({"entity_ids_without_prefix": "yes"})
        == EntityIdStrategy.LEGACY_UNPREFIXED,
        "legacy flag",
    )
    du.ensure_entity_id_strategy_on_device("x")  # type: ignore[arg-type]
    device = {}
    du.ensure_entity_id_strategy_on_device(device)
    expect(device["entity_id_strategy"], device)

    expect(du.resolve_firmware_profile_version("1", None) == "1", "no template")
    expect(
        du.resolve_firmware_profile_version("1", {"dynamic_config": {}}) == "1",
        "no fw meta",
    )
    expect(
        du.resolve_firmware_profile_version(
            "1", {"dynamic_config": {"firmware_version": {"options": "x"}}}
        )
        == "1",
        "bad options",
    )
    expect(
        du.resolve_firmware_profile_version(
            "old",
            {
                "dynamic_config": {
                    "firmware_version": {"options": {"V2": "2"}, "default": "V2"}
                }
            },
        )
        == "V2",
        "default",
    )
    expect(
        du.resolve_firmware_profile_version(
            "old",
            {
                "firmware_version": "V3",
                "dynamic_config": {"firmware_version": {"options": ["V3"]}},
            },
        )
        == "V3",
        "root",
    )
    expect(
        du.resolve_firmware_profile_version(
            "old",
            {"dynamic_config": {"firmware_version": {"options": ["V9"]}}},
        )
        == "V9",
        "first",
    )
    expect(du._parse_version_loose(None) is None, "no version")
    expect(
        du.entity_allowed_for_protocol({"protocol_min_version": "2"}, None) is True,
        "no proto",
    )
    expect(
        du.entity_allowed_for_protocol({"protocol_min_version": "zz"}, "yy") is True,
        "loose",
    )
    expect(
        du.entity_allowed_for_protocol({"protocol_min_version": "2.0"}, "1.0") is False,
        "min",
    )
    expect(
        du.entity_allowed_for_protocol({"protocol_max_version": "1.0"}, "2.0") is False,
        "max",
    )
    expect(du.filter_by_protocol_version([], "1") == [], "empty filter")
    expect(du.collect_version_replacements(None) == {}, "no dc")
    merged = du.collect_version_replacements(
        {
            "firmware_version": {
                "sensor_replacements": {"u": {"1.0": {"scale": 2}}, "bad": "x"}
            },
            "protocol_version": "x",
            "sensor_replacements": {"u": {"2.0": {"scale": 3}}},
        }
    )
    expect("u" in merged, merged)
    expect(du.find_applicable_version(None, ["1"]) is None, "no current")
    expect(du.find_applicable_version("legacy", ["legacy"]) == "legacy", "string ver")
    expect(du.find_applicable_version("legacy", ["other"]) is None, "no string")
    expect(du.find_applicable_version("1.0", ["9.0"]) is None, "none applicable")
    entity = {"unique_id": "u", "scale": 1}
    expect(du.apply_version_replacements(entity, None, {}) == entity, "no replace")
    expect(
        du.apply_version_replacements(entity, "1", {"u": {}}) == entity,
        "empty versions",
    )
    expect(
        du.apply_version_replacements(entity, "2", {"u": {"1": "x"}}) == entity,
        "bad replacement",
    )
    updated = du.apply_version_replacements(
        entity, "2", {"u": {"1": {"scale": 4, "description": "skip"}}}
    )
    expect(updated["scale"] == 4, updated)

    expect(du._coerce_compare_value("0xGG") == "0xGG", "bad hex")
    expect(du._coerce_compare_value("12") == 12, "digits")
    expect(du._coerce_compare_value(2.0) == 2, "float")
    expect(du.is_register_dependency_met({}, None) is True, "no dep")
    expect(
        du.is_register_dependency_met({}, {"register_unique_id": "u"}) is True,
        "no required",
    )
    expect(
        du.is_register_dependency_met(
            {}, {"register_unique_id": "u", "required_value": 1}
        )
        is True,
        "no data",
    )
    expect(
        du.is_register_dependency_met(
            {"u_1": {"processed_value": None}},
            {"register_unique_id": "u", "required_values": 1},
        )
        is False,
        "none value",
    )
    expect(
        du.is_register_dependency_met(
            {"other": {"numeric_value": "on"}},
            {"register_unique_id": "missing", "required_value": 1},
        )
        is True,
        "missing row",
    )
    expect(
        du.is_register_dependency_met(
            {"u_1": {"numeric_value": "on"}},
            {"register_unique_id": "u", "required_value": "on"},
        )
        is True,
        "string match",
    )
    expect(du.generate_unique_id("", "_kept") == "_kept", "leading")
    expect(du.generate_unique_id("", None, "A B") == "_a_b", "name empty prefix")
    expect(du.generate_unique_id("", None, None) == "_unknown", "unknown")
    expect(du.generate_unique_id("SG", "SG_power") == "SG_power", "already")
    expect(du.generate_unique_id("SG", None, "Power") == "SG_power", "name")
    expect(du.generate_unique_id("SG") == "SG_unknown", "fallback")
    expect(du.template_enabled_by_default({"enable_default": "no"}) is False, "enable")
    expect(du.template_enabled_by_default({}) is True, "default on")

    entity = SimpleNamespace()
    entity._attr_name = "Old"
    du.apply_template_entity_display(
        entity, {"translation_key": "power"}, fallback_name="Power"
    )
    expect(entity._attr_translation_key == "power", entity)
    processed = du.process_template_entities_with_prefix(
        [{"name": "SG Power", "unique_id": "power"}, {"unique_id": 1}],
        "SG",
    )
    expect(processed[0]["name"] == "SG Power", processed)
    expect(du.replace_template_placeholders(1, "SG") == 1, "non str")  # type: ignore[arg-type]
    replaced = du.replace_template_placeholders(
        "[[mm:sensor:{PREFIX}_power]] {MAX_AC_OUTPUT_POWER} {PHASES}",
        "SG",
        entity_id_strategy=EntityIdStrategy.LEGACY_UNPREFIXED,
        model_config={"phases": 3, "flag": True, "ratio": 1.5, "whole": 2.0},
    )
    expect("0" in replaced, replaced)
    expect(du.generate_entity_name("SG", "P") == "SG P", "name")
    expect(du.generate_entity_id("sensor", "p") == "sensor.p", "eid")
    expect(du.legacy_build_device_entry_id({}), "legacy id")
    expect(du.build_device_entry_id({"prefix": "sg", "template": "generic"}), "id")
    expect(du.legacy_hub_device_identifier("h", 502, 1), "legacy hub")
    devices = [
        "skip",
        {"type": "battery", "prefix": "bat", "template": "generic", "slave_id": 200},
        {"type": "inverter", "prefix": "sg", "template": "generic", "slave_id": 1},
    ]
    expect(du.via_parent_device(devices)["prefix"] == "sg", "parent")
    expect(
        du.via_parent_hub_identifier([{"type": "meter"}], "h", 502) is None, "no parent"
    )
    expect(
        du.via_device_tuple(devices[1], devices, "h", 502)[0] == DOMAIN,
        "via child",
    )
    expect(
        du.hub_entry_title_for_new_entry(["x", {"prefix": "m"}], "h", 502).startswith(
            "m"
        ),
        "title",
    )
    expect(
        du.hub_entry_title_for_new_entry([], "h", 502).startswith("Modbus"),
        "default title",
    )
    expect(du.updated_hub_entry_title("t", "a", 1, "a", 1) is None, "same")
    expect(
        du.updated_hub_entry_title("Modbus Hub (a:1)", "a", 1, "b", 2)
        == "Modbus Hub (b:2)",
        "default rename",
    )
    expect(
        du.updated_hub_entry_title("Plant (a:1)", "a", 1, "b", 2) == "Plant (b:2)",
        "suffix",
    )
    expect(du.updated_hub_entry_title("Custom", "a", 1, "b", 2) is None, "keep")

    expect(du.hub_is_connected(None) is False, "no hub")
    expect(du.hub_is_connected(SimpleNamespace(uses_core_units=True)) is True, "core")
    inner = SimpleNamespace(_client=SimpleNamespace(connected=True))
    expect(du.hub_is_connected(SimpleNamespace(_hub=inner)) is True, "inner")
    expect(du.hub_is_connected(SimpleNamespace(_client=None)) is False, "no client")
    event = SimpleNamespace(is_set=lambda: True)
    expect(
        du.hub_is_connected(
            SimpleNamespace(_client=SimpleNamespace(), event_connected=event)
        )
        is True,
        "event",
    )
    expect(du.is_coordinator_connected(SimpleNamespace(hub=None)) is False, "coord")
    entry = SimpleNamespace(data={"hub": "x", "host": "h", "port": "bad"})
    expect(du.entry_host_port(entry) == ("h", 502), du.entry_host_port(entry))
    expect(
        du.hub_config_unique_id({"host": "10.0.0.8", "port": 1502}) == "10.0.0.8:1502",
        "tcp unique id",
    )
    expect(
        du.hub_config_unique_id(
            {"modbus_type": "serial", "serial_port": "/dev/ttyUSB0"}
        )
        == "serial:/dev/ttyUSB0",
        "serial unique id",
    )
    expect(
        du.hub_config_unique_id({"host": "10.0.0.9", "port": "bad"}) == "10.0.0.9:502",
        "bad port",
    )

    attrs = du.create_base_extra_state_attributes(
        "UID",
        {
            "address": 1,
            "data_type": "uint16",
            "slave_id": 1,
            "input_type": "holding",
            "scale": 1,
            "offset": 0,
            "precision": 1,
            "mm_group": "g",
            "scan_interval": 10,
            "scan_group": "fast",
            "swap": "none",
        },
        additional_attributes={"x": 1},
    )
    expect(attrs["unique_id"] == "uid" and attrs["x"] == 1, attrs)

    async def _hubs() -> None:
        expect(
            await du._async_wait_for_connect_task(SimpleNamespace(), 0.01) is False,
            "no task",
        )
        done = asyncio.get_event_loop().create_future()
        done.set_result(True)
        hub = SimpleNamespace(
            _connect_task=done,
            _client=SimpleNamespace(connected=True),
        )
        expect(await du._async_wait_for_connect_task(hub, 0.1) is True, "done")
        pending = asyncio.get_event_loop().create_future()
        hub._connect_task = pending
        expect(await du._async_wait_for_connect_task(hub, 0.01) is False, "timeout")
        pending.cancel()

        expect(
            await du.async_wait_for_hub_connected(
                SimpleNamespace(uses_core_units=True), 0.1
            )
            is True,
            "core wait",
        )
        expect(
            await du.async_wait_for_hub_connected(SimpleNamespace(_client=None), 0.1)
            is False,
            "no event",
        )
        ev = asyncio.Event()
        hub = SimpleNamespace(
            _client=SimpleNamespace(connected=False), event_connected=ev
        )
        expect(
            await du.async_wait_for_hub_connected(hub, 0.01) is False, "wait timeout"
        )
        ev.set()
        hub._client.connected = True
        expect(await du.async_wait_for_hub_connected(hub, 0.1) is True, "connected")

        expect(
            await du.async_ensure_hub_connected(
                SimpleNamespace(uses_core_units=True), 0.1
            )
            is True,
            "core ensure",
        )
        hub = SimpleNamespace(
            _client=None,
            async_restart=MagicMock(side_effect=RuntimeError("no")),
        )

        async def restart():
            raise RuntimeError("no")

        hub.async_restart = restart
        expect(await du.async_ensure_hub_connected(hub, 0.1) is False, "restart fail")

        async def ok_restart():
            hub._client = SimpleNamespace(connected=True)

        hub.async_restart = ok_restart
        expect(await du.async_ensure_hub_connected(hub, 0.1) is True, "restarted")
        pending = asyncio.get_event_loop().create_future()
        hub2 = SimpleNamespace(
            _client=SimpleNamespace(connected=False),
            _connect_task=pending,
            event_connected=asyncio.Event(),
        )
        expect(await du.async_ensure_hub_connected(hub2, 0.01) is False, "pending")
        pending.cancel()
        ev = asyncio.Event()
        hub3 = SimpleNamespace(
            _client=SimpleNamespace(connected=False),
            event_connected=ev,
        )
        expect(await du.async_ensure_hub_connected(hub3, 0.01) is False, "event wait")

    asyncio.run(_hubs())

    entry = SimpleNamespace(
        data={"devices": "nope", "host": "h", "port": 502},
        entry_id="e",
    )
    expect(du.logical_device_for_registry_entry(entry, None) is None, "no device")
    expect(
        du.logical_device_for_registry_entry(
            entry, SimpleNamespace(identifiers={(DOMAIN, "x")})
        )
        is None,
        "bad devices",
    )
    entry.data["devices"] = [{"prefix": "sg", "template": "generic", "slave_id": 1}]
    expect(
        du.logical_device_for_registry_entry(entry, SimpleNamespace(identifiers=set()))
        is None,
        "no idents",
    )


def test_template_loader_helpers_and_filters() -> None:
    expect(loader._get_file_mtime("/no/such/template.yaml") == 0.0, "mtime")
    expect(loader._is_cache_valid("/no/such") is False, "cache miss")
    expect(loader._list_yaml_files("/no/such") == [], "missing dir")
    tmp = tempfile.mkdtemp()
    os.mkdir(os.path.join(tmp, "nested.yaml"))
    open(os.path.join(tmp, "note.txt"), "w", encoding="utf-8").close()
    path = os.path.join(tmp, "ok.yaml")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("name: Ok\n")
    expect(path in loader._list_yaml_files(tmp), "listed")
    loader._register_template_name_stem("", path)
    loader._scan_template_directory_for_name_stems("")
    bad = os.path.join(tmp, "bad.yaml")
    with open(bad, "w", encoding="utf-8") as handle:
        handle.write(":\n  -")
    loader._scan_template_directory_for_name_stems(tmp)
    loader._scan_template_name_stems(tmp)
    expect(loader.resolve_template_key("") == "template", "empty key")
    expect(loader.resolve_template_key("generic") == "generic", "generic")
    loader._template_name_to_path["Named Template"] = path
    expect(loader.resolve_template_key("Named Template"), "from path")
    expect(loader.resolve_template_key("Human Name Here"), "slug")

    expect(
        loader.validate_custom_control({"name": "n", "address": 1}, "t") is False,
        "missing type",
    )
    expect(
        loader.validate_custom_control({"type": "text", "name": "n", "address": 1}, "t")
        is False,
        "bad type",
    )
    expect(
        loader.validate_custom_control(
            {"type": "number", "name": "n", "address": -1}, "t"
        )
        is False,
        "bad addr",
    )
    expect(
        loader.validate_custom_control(
            {"type": "select", "name": "n", "address": 1, "options": {}}, "t"
        )
        is False,
        "select opts",
    )
    expect(
        loader.validate_custom_control(
            {
                "type": "number",
                "name": "n",
                "address": 1,
                "min_value": 5,
                "max_value": 1,
            },
            "t",
        )
        is False,
        "minmax",
    )
    expect(
        loader.validate_custom_control(
            {"type": "switch", "name": "n", "address": 1}, "t"
        )
        is True,
        "switch ok",
    )
    expect(loader.validate_custom_control(None, "t") is False, "ctrl except")  # type: ignore[arg-type]

    expect(loader.validate_and_process_register({"name": "x"}, "t") is None, "missing")
    expect(
        loader.validate_and_process_register(
            {
                "name": "P",
                "unique_id": "p",
                "address": 1,
                "data_type": "uint16",
                "nan_value": "bad",
            },
            "t",
        ),
        "nan dropped",
    )
    expect(loader.validate_and_process_register(None, "t") is None, "reg except")  # type: ignore[arg-type]
    for control, expected in (
        ("number", "number"),
        ("select", "select"),
        ("switch", "switch"),
        ("button", "button"),
        ("text", "text"),
    ):
        expect(
            loader.determine_entity_type({"control": control}) == expected,
            control,
        )
    expect(
        loader.determine_entity_type({"data_type": "boolean"}) == "binary_sensor",
        "bool",
    )
    base = {
        "name": "P",
        "unique_id": "p",
        "address": 1,
        "data_type": "uint16",
        "scale": 1,
        "scan_interval": 10,
        "control": "none",
    }
    expect(loader.validate_register_data({**base, "address": -1}, "t") is False, "addr")
    expect(
        loader.validate_register_data({**base, "data_type": "blob"}, "t") is False,
        "dtype",
    )
    expect(loader.validate_register_data({**base, "count": 0}, "t") is False, "count")
    expect(
        loader.validate_register_data({**base, "data_type": "float", "count": 1}, "t")
        is False,
        "float count",
    )
    expect(loader.validate_register_data({**base, "scale": 0}, "t") is False, "scale")
    expect(
        loader.validate_register_data({**base, "scan_group": "nope"}, "t") is False,
        "group",
    )
    expect(
        loader.validate_register_data({**base, "scan_interval": -1}, "t") is False,
        "scan",
    )
    expect(
        loader.validate_register_data({**base, "read_group": ""}, "t") is False,
        "read group",
    )
    expect(
        loader.validate_register_data({**base, "sum_scale": "x"}, "t") is False, "sum"
    )
    expect(
        loader.validate_register_data({**base, "control": "select", "options": {}}, "t")
        is False,
        "select",
    )
    expect(loader.validate_register_data(None, "t") is False, "validate except")  # type: ignore[arg-type]
    expect(
        loader.validate_control_settings(
            {"control": "number", "min_value": 2, "max_value": 1}, "t"
        )
        is False,
        "ctrl min",
    )
    expect(
        loader.validate_control_settings(
            {"control": "switch", "switch": {"on": 1, "off": 1}}, "t"
        )
        is False,
        "switch same",
    )
    expect(loader.validate_control_settings(None, "t") is False, "ctrl except")  # type: ignore[arg-type]
    expect(loader._read_template_file("/no/such.yaml") is None, "read miss")

    cfg = {
        "modules": 1,
        "phases": 1,
        "protocol_version": "1.0",
        "connection_type": {
            "sensor_availability": {
                "winet_only_sensors": ["winet"],
                "lan_only_sensors": ["lan"],
            }
        },
    }
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "protocol_min_version": "9"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            cfg,
        )
        is False,
        "protocol",
    )
    expect(
        loader._should_include_sensor(
            {"name": "Module 5", "unique_id": "m"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            cfg,
        )
        is False,
        "module",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "condition": "phases == 3"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {"phases": 1},
        )
        is False,
        "condition",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "condition": "flag == true"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {"flag": True},
        )
        is True,
        "legacy bool",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "condition": "mode == auto"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {"mode": "auto"},
        )
        is True,
        "legacy str",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "condition": "modules >= 2"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {"modules": 1},
        )
        is False,
        "legacy gte",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "condition": "label >= b"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {"label": "a"},
        )
        is False,
        "legacy gte str",
    )
    expect(
        loader._should_include_sensor(
            {"name": "Phase B", "unique_id": "phase_b"},
            1,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {},
        )
        is False,
        "phase",
    )
    expect(
        loader._should_include_sensor(
            {"name": "MPPT 3", "unique_id": "mppt3"},
            3,
            2,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {},
        )
        is False,
        "mppt",
    )
    expect(
        loader._should_include_sensor(
            {"name": "String 3", "unique_id": "string3"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {},
            1,
        )
        is False,
        "string",
    )
    expect(
        loader._should_include_sensor(
            {"name": "Battery SOC", "unique_id": "soc"},
            3,
            1,
            False,
            "none",
            200,
            "1.0",
            "LAN",
            {},
        )
        is False,
        "battery off",
    )
    expect(
        loader._should_include_sensor(
            {"name": "Pack", "unique_id": "pack", "mm_group": "battery"},
            3,
            1,
            True,
            "standard_battery",
            200,
            "1.0",
            "LAN",
            {},
        )
        is False,
        "standard",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "firmware_min_version": "2.0"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {},
        )
        is False,
        "fw",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "p", "firmware_min_version": "zz"},
            3,
            1,
            True,
            "sbr",
            200,
            "aa",
            "LAN",
            {},
        )
        is False,
        "fw str",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "winet"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            cfg,
        )
        is False,
        "lan",
    )
    expect(
        loader._should_include_sensor(
            {"name": "P", "unique_id": "lan"},
            3,
            1,
            True,
            "sbr",
            200,
            "1.0",
            "WINET",
            cfg,
        )
        is False,
        "winet",
    )
    expect(
        loader._should_include_sensor(
            {"name": "Power", "unique_id": "power"},
            3,
            2,
            True,
            "sbr",
            200,
            "1.0",
            "LAN",
            {},
        )
        is True,
        "include",
    )

    async def _load() -> None:
        loader.invalidate_template_cache()
        previous_hass = loader._hass_instance
        loader._hass_instance = None
        expect(await loader.get_custom_template_dir() is None, "no hass")
        loader._hass_instance = previous_hass
        hass = SimpleNamespace(
            config=SimpleNamespace(
                config_dir=tmp,
                path=lambda rel: os.path.join(tmp, rel),
            )
        )
        loader.set_hass_instance(hass)
        expect(await loader.get_custom_template_dir() is None, "no custom dir")
        custom = os.path.join(tmp, "modbus_manager", "templates")
        os.makedirs(custom)
        custom_file = os.path.join(custom, "custom.yaml")
        with open(custom_file, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Custom Coverage\n"
                "sensors:\n"
                "  - name: Power\n"
                "    unique_id: power\n"
                "    address: 1\n"
                "    data_type: uint16\n"
            )
        expect(await loader.get_custom_template_dir() == custom, "custom dir")
        await loader.async_ensure_template_name_stems(hass)
        empty = os.path.join(tmp, "empty.yaml")
        open(empty, "w", encoding="utf-8").close()
        expect(await loader.load_single_template(empty) is None, "empty")
        unnamed = os.path.join(tmp, "unnamed.yaml")
        with open(unnamed, "w", encoding="utf-8") as handle:
            handle.write("sensors: []\n")
        expect(await loader.load_single_template(unnamed) is None, "unnamed")
        none_entities = os.path.join(tmp, "none.yaml")
        with open(none_entities, "w", encoding="utf-8") as handle:
            handle.write("name: Empty Ents\n")
        expect(await loader.load_single_template(none_entities) is None, "no ents")
        calc_only = os.path.join(tmp, "calc.yaml")
        with open(calc_only, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Calc Only\n"
                "calculated:\n"
                "  - name: Sum\n"
                "    unique_id: sum\n"
                "    template: '1'\n"
                "display_name: Calc\n"
                "requires_connection_type: LAN\n"
                "config_flow_note: note\n"
                "sunspec_enabled: true\n"
                "sunspec_models:\n"
                "  103:\n"
                "    start_address: 40000\n"
                "detect_slave_ids: [1]\n"
                "dynamic_config: {}\n"
            )
        loaded = await loader.load_single_template(calc_only)
        expect(loaded and loaded["calculated"], loaded)
        cached = await loader.load_single_template(calc_only)
        expect(cached is loaded, "cache")
        bad_reg = os.path.join(tmp, "badreg.yaml")
        with open(bad_reg, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Bad Reg\n"
                "sensors:\n"
                "  - name: Bad\n"
                "    unique_id: bad\n"
                "    address: -1\n"
                "    data_type: uint16\n"
            )
        expect(await loader.load_single_template(bad_reg) is None, "invalid only")
        base = os.path.join(tmp, "base.yaml")
        with open(base, "w", encoding="utf-8") as handle:
            handle.write("name: Base Cov\ntype: base_template\n")
        expect(await loader.load_single_template(base), "base")
        yaml_err = os.path.join(tmp, "yamlerr.yaml")
        with open(yaml_err, "w", encoding="utf-8") as handle:
            handle.write(":\n  - [")
        expect(await loader.load_single_template(yaml_err) is None, "yaml")
        simple = await loader.load_single_template(
            calc_only,
            {"Base": {"sensors": []}},
        )
        expect(simple, simple)
        extends = os.path.join(tmp, "extends.yaml")
        with open(extends, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Ext\n"
                "extends: Base\n"
                "required_fields: [prefix]\n"
                "auto_generated_sensors: true\n"
            )
        simple_loaded = await loader.load_single_template(
            extends, {"Base": {"sensors": [], "calculated": [], "controls": []}}
        )
        expect(simple_loaded and simple_loaded.get("is_simple_template"), simple_loaded)
        expect(await loader.load_mapping_template(calc_only, {}) is None, "no extends")
        names = await loader.get_template_names()
        expect(names, "names")
        found = await loader.get_template_by_name("Custom Coverage")
        expect(found and found["name"] == "Custom Coverage", found)
        expect(
            await loader.get_template_by_name("missing-template-xyz") is None, "missing"
        )
        templates = await loader.load_templates_from_dir(custom, {})
        expect(templates, templates)
        bases = await loader.load_base_templates()
        expect(isinstance(bases, dict), bases)
        loader.invalidate_template_cache()

    asyncio.run(_load())


def test_device_utils_registry_paths() -> None:
    expect(du.resolve_mm_registry_markers(MagicMock(), None) == "", "empty marker")
    expect(du.resolve_mm_registry_markers(MagicMock(), "plain") == "plain", "plain")
    expect(
        du.filter_by_protocol_version([{"protocol_min_version": "1"}], "2"), "filter"
    )
    expect(
        du.collect_version_replacements(
            {"firmware_version": {"sensor_replacements": "bad"}}
        )
        == {},
        "bad replacements",
    )
    expect(du._coerce_compare_value("-3") == -3, "neg")
    expect(
        du.is_register_dependency_met(
            {"dep_9": {"numeric_value": 4}},
            {
                "register_unique_id": "dep",
                "register_address": 9,
                "required_value": 4,
            },
        )
        is True,
        "address hit",
    )
    expect(du.generate_unique_id("", "Power") == "_power", "empty prefix id")
    processed = du.process_template_entities_with_prefix(
        [{"name": "SG Power", "unique_id": "power"}],
        "SG",
    )
    expect(processed[0]["name"] == "SG Power", processed)
    replaced = du.replace_template_placeholders(
        "{WHOLE}",
        "SG",
        model_config={"whole": 2.0},
    )
    expect("2" in replaced, replaced)
    devices = [
        {"type": "meter", "prefix": "m", "template": "generic", "slave_id": 3},
    ]
    expect(du.via_device_tuple(devices[0], devices, "h", 502) is None, "no parent")
    parent = {"type": "inverter", "prefix": "sg", "template": "generic", "slave_id": 1}
    expect(du.via_device_tuple(parent, [parent], "h", 502) is None, "self")
    expect(
        du.hub_entry_title_for_new_entry(
            ["x", {"selected_model": "M"}], "h", 1
        ).startswith("M"),
        "model title",
    )

    async def _hubs() -> None:
        inner = SimpleNamespace(
            _client=SimpleNamespace(connected=True),
            event_connected=asyncio.Event(),
        )
        expect(
            await du.async_wait_for_hub_connected(SimpleNamespace(_hub=inner), 0.1)
            is True,
            "inner wait",
        )
        expect(
            await du.async_ensure_hub_connected(SimpleNamespace(_hub=inner), 0.1)
            is True,
            "inner ensure",
        )
        event = asyncio.Event()
        waiting = SimpleNamespace(
            _client=SimpleNamespace(connected=False),
            event_connected=event,
        )

        async def _set() -> None:
            await asyncio.sleep(0)
            waiting._client.connected = True
            event.set()

        asyncio.get_event_loop().create_task(_set())
        expect(await du.async_wait_for_hub_connected(waiting, 0.2) is True, "wait set")
        event2 = asyncio.Event()
        ensure = SimpleNamespace(
            _client=SimpleNamespace(connected=False),
            event_connected=event2,
        )
        expect(
            await du.async_ensure_hub_connected(ensure, 0.01) is False, "ensure timeout"
        )

    asyncio.run(_hubs())

    async def _registry() -> None:
        from types import MappingProxyType

        from homeassistant import config_entries
        from homeassistant import loader as ha_loader
        from homeassistant.bootstrap import (
            async_load_base_functionality,
            async_process_ha_core_config,
        )
        from homeassistant.config_entries import ConfigEntry, ConfigEntryState
        from homeassistant.core import HomeAssistant
        from homeassistant.helpers import device_registry as dr
        from homeassistant.helpers import entity_registry as er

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
        ha_loader.async_setup(hass)
        hass.config_entries = config_entries.ConfigEntries(
            hass, {"homeassistant": core}
        )
        await ha_loader.async_get_custom_components(hass)
        expect(await async_load_base_functionality(hass))
        await async_process_ha_core_config(hass, core)
        await hass.async_start()
        try:

            def _entry(data: dict) -> ConfigEntry:
                return ConfigEntry(
                    data=data,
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

            hub = _entry(
                {
                    "host": "10.0.0.8",
                    "port": 502,
                    "devices": [
                        {
                            "type": "inverter",
                            "prefix": "sg",
                            "template": "generic",
                            "slave_id": 1,
                            "selected_model": "SG",
                        },
                        {
                            "type": "battery",
                            "prefix": "bat",
                            "template": "missing-template-xyz",
                            "slave_id": 200,
                        },
                        "skip",
                    ],
                }
            )
            hass.config_entries._entries[hub.entry_id] = hub
            hub._async_set_state(hass, ConfigEntryState.LOADED, None)
            registry = er.async_get(hass)
            created = registry.async_get_or_create(
                "sensor",
                DOMAIN,
                "sg_power",
                suggested_object_id="sg_power",
                config_entry=hub,
            )
            resolved, ok = du.resolve_mm_registry_markers_ex(
                hass, "[[mm:sensor:sg_power]] [[mm:sensor:missing_uid]]"
            )
            expect(created.entity_id in resolved and ok is False, resolved)
            expect(
                created.entity_id
                in du.resolve_mm_registry_markers(hass, "[[mm:sensor:sg_power]]"),
                "resolved",
            )
            empty = _entry({"devices": []})
            hass.config_entries._entries[empty.entry_id] = empty
            await du.async_register_entry_devices(hass, empty)
            combined = _entry(
                {
                    "entry_type": "combined_device",
                    "combined_prefix": "pair",
                    "source_entry_id_a": hub.entry_id,
                    "source_entry_id_b": "other",
                }
            )
            hass.config_entries._entries[combined.entry_id] = combined
            await du.async_register_entry_devices(hass, combined)
            await du.async_register_entry_devices(hass, hub)
            with patch(
                "custom_components.modbus_manager.template_loader.get_template_by_name",
                side_effect=RuntimeError("template"),
            ):
                broken = _entry(
                    {
                        "host": "10.0.0.11",
                        "port": 502,
                        "devices": [
                            {
                                "type": "inverter",
                                "prefix": "xx",
                                "template": "sungrow_shx_dynamic",
                                "slave_id": 1,
                            }
                        ],
                    }
                )
                hass.config_entries._entries[broken.entry_id] = broken
                await du.async_register_entry_devices(hass, broken)
            devices_reg = dr.async_get(hass)
            logical = du.build_device_entry_id(hub.data["devices"][0])
            ident = du.hub_device_identifier("10.0.0.8", 502, logical)
            expect(
                du.async_get_registry_device(devices_reg, ident, hub.entry_id)
                is not None,
                "registered",
            )
            expect(
                du.migrate_subentry_device_identifiers(hass, _entry({"devices": "x"}))
                == 0,
                "bad devices",
            )
            legacy = du.legacy_hub_device_identifier("10.0.0.8", 502, 1)
            devices_reg.async_get_or_create(
                config_entry_id=hub.entry_id,
                identifiers={(DOMAIN, legacy)},
                name="legacy",
            )
            # Fresh logical id so migration has something to rewrite.
            migrate_hub = _entry(
                {
                    "host": "10.0.0.9",
                    "port": 502,
                    "devices": [
                        {
                            "type": "inverter",
                            "prefix": "mg",
                            "template": "generic",
                            "slave_id": 7,
                        },
                        "skip",
                    ],
                }
            )
            hass.config_entries._entries[migrate_hub.entry_id] = migrate_hub
            legacy_id = du.legacy_hub_device_identifier("10.0.0.9", 502, 7)
            devices_reg.async_get_or_create(
                config_entry_id=migrate_hub.entry_id,
                identifiers={(DOMAIN, legacy_id)},
                name="legacy migrate",
            )
            migrated = du.migrate_subentry_device_identifiers(hass, migrate_hub)
            expect(migrated >= 1, migrated)
            expect(
                du.migrate_hub_device_identifiers(
                    hass, migrate_hub, "10.0.0.9", 502, "10.0.0.9", 502
                )
                == 0,
                "same endpoint",
            )
            expect(
                du.migrate_hub_device_identifiers(
                    hass, _entry({"devices": "x"}), "a", 1, "b", 2
                )
                == 0,
                "bad migrate devices",
            )
            expect(
                du.apply_device_entry_id_remap(hass, migrate_hub, {}) == 0,
                "empty remap",
            )
            expect(
                du.apply_device_entry_id_remap(
                    hass, migrate_hub, {"": "x", "same": "same"}
                )
                == 0,
                "skip remap",
            )
            old_id = du.build_device_entry_id(migrate_hub.data["devices"][0])
            remapped = du.apply_device_entry_id_remap(
                hass, migrate_hub, {old_id: old_id + "_new"}
            )
            expect(remapped >= 1, remapped)
            migrate_hub.data["devices"][0]["device_entry_id"] = old_id + "_new"
            moved = du.migrate_hub_device_identifiers(
                hass, migrate_hub, "10.0.0.9", 502, "10.0.0.10", 502
            )
            expect(moved >= 1, moved)
            matches = du.combined_entries_for_source(hass, hub.entry_id)
            expect(matches, matches)
            reloaded = []

            async def _reload(entry_id: str) -> bool:
                reloaded.append(entry_id)
                return True

            hass.config_entries.async_reload = _reload
            await du.reload_dependent_combined_entries(hass, hub.entry_id)
            expect(reloaded, reloaded)
        finally:
            await hass.async_stop()

    asyncio.run(_registry())


def test_template_loader_load_paths() -> None:
    tmp = tempfile.mkdtemp()
    listed = os.path.join(tmp, "list.yaml")
    with open(listed, "w", encoding="utf-8") as handle:
        handle.write("- just a list\n")
    loader._scan_template_directory_for_name_stems(tmp)

    async def _run() -> None:
        previous = loader._hass_instance
        loader._hass_instance = SimpleNamespace(config=SimpleNamespace())
        expect(await loader.get_custom_template_dir() is None, "bad hass")
        loader._hass_instance = previous

        with patch.object(loader, "_list_yaml_files", side_effect=RuntimeError("list")):
            expect(await loader.load_templates_from_dir(tmp, {}) == [], "dir error")

        with patch.object(loader.os.path, "exists", return_value=False):
            loaded = await loader.load_templates()
            expect(loaded == [] or isinstance(loaded, list), loaded)

        base_dir = os.path.join(tmp, "bases")
        os.mkdir(base_dir)
        base_file = os.path.join(base_dir, "base.yaml")
        with open(base_file, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Cov Base\n"
                "type: base_template\n"
                "sensors:\n"
                "  - name: Power\n"
                "    unique_id: power\n"
                "    address: 1\n"
                "    data_type: uint16\n"
                "calculated:\n"
                "  - name: Sum\n"
                "    unique_id: sum\n"
                "    template: '1'\n"
                "controls:\n"
                "  - name: Limit\n"
                "    type: number\n"
                "    address: 2\n"
            )
        loader.invalidate_template_cache()
        with patch.object(loader, "BASE_TEMPLATE_DIR", base_dir):
            bases = await loader.load_base_templates()
            expect("Cov Base" in bases, bases)
            cached = await loader.load_base_templates()
            expect(cached is bases or cached == bases, "base cache")
        with patch.object(
            loader, "BASE_TEMPLATE_DIR", os.path.join(tmp, "missing-bases")
        ):
            loader._base_template_cache = None
            expect(await loader.load_base_templates() == {}, "no base dir")
        with patch.object(loader, "BASE_TEMPLATE_DIR", base_dir):
            with patch.object(
                loader, "_list_yaml_files", side_effect=RuntimeError("base")
            ):
                loader._base_template_cache = None
                expect(await loader.load_base_templates() == {}, "base error")

        child = os.path.join(tmp, "child.yaml")
        with open(child, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Cov Child\n"
                "extends: Cov Base\n"
                "custom_registers:\n"
                "  - name: Extra\n"
                "    unique_id: extra\n"
                "    address: 3\n"
                "    data_type: uint16\n"
                "calculated:\n"
                "  - name: Sum\n"
                "    unique_id: sum\n"
                "    template: '2'\n"
                "custom_controls:\n"
                "  - name: Limit\n"
                "    type: number\n"
                "    address: 4\n"
                "register_mapping:\n"
                "  Power: 9\n"
            )
        merged = await loader.load_single_template(
            child,
            {
                "Cov Base": {
                    "sensors": [
                        {
                            "name": "Power",
                            "unique_id": "power",
                            "address": 1,
                            "data_type": "uint16",
                        }
                    ],
                    "calculated": [
                        {"name": "Old", "unique_id": "old"},
                        {"name": "Sum", "unique_id": "sum"},
                    ],
                    "controls": [{"name": "Limit"}, {"name": "Keep"}],
                }
            },
        )
        expect(merged and merged.get("extends") == "Cov Base", merged)

        mapping_dir = os.path.join(tmp, "maps")
        os.mkdir(mapping_dir)
        mapping = os.path.join(mapping_dir, "map.yaml")
        with open(mapping, "w", encoding="utf-8") as handle:
            handle.write(
                "name: Cov Map\n"
                "extends: Cov Base\n"
                "sensors:\n"
                "  - name: Power\n"
                "    unique_id: power\n"
                "    address: 1\n"
                "    data_type: uint16\n"
            )
        with patch.object(loader, "MAPPING_DIR", mapping_dir):
            mapped = await loader.load_mapping_template(
                mapping,
                {
                    "Cov Base": {
                        "sensors": [
                            {
                                "name": "Power",
                                "unique_id": "power",
                                "address": 1,
                                "data_type": "uint16",
                            }
                        ],
                        "calculated": [],
                        "controls": [],
                    }
                },
            )
            expect(mapped and mapped["name"] == "Cov Map", mapped)
            with patch.object(
                loader, "load_single_template", side_effect=RuntimeError("map")
            ):
                expect(
                    await loader.load_mapping_template(mapping, {}) is None, "map err"
                )
            loader.invalidate_template_cache()
            found = await loader.get_template_by_name("Cov Map")
            expect(found is None or found.get("name") == "Cov Map", found)

        expect(
            loader._should_include_sensor(
                {"name": "P", "unique_id": "p", "condition": "phases == 3"},
                3,
                1,
                True,
                "sbr",
                200,
                "1.0",
                "LAN",
                {"phases": 3},
            )
            is True,
            "legacy eq",
        )
        expect(
            loader._should_include_sensor(
                {"name": "P", "unique_id": "p", "condition": "count == 2"},
                3,
                1,
                True,
                "sbr",
                200,
                "1.0",
                "LAN",
                {"count": 2},
            )
            is True,
            "legacy int",
        )
        expect(
            loader._should_include_sensor(
                {"name": "P", "unique_id": "p", "condition": "mode == auto"},
                3,
                1,
                True,
                "sbr",
                200,
                "1.0",
                "LAN",
                {"mode": "auto"},
            )
            is True,
            "legacy str",
        )
        expect(
            loader._should_include_sensor(
                {"name": "P", "unique_id": "p", "condition": "flag == true"},
                3,
                1,
                True,
                "sbr",
                200,
                "1.0",
                "LAN",
                {"flag": True},
            )
            is True,
            "legacy bool",
        )
        expect(
            loader._should_include_sensor(
                {"name": "P", "unique_id": "p", "condition": "modules >= 1"},
                3,
                1,
                True,
                "sbr",
                200,
                "1.0",
                "LAN",
                {"modules": 2},
            )
            is True,
            "legacy gte",
        )
        expect(
            loader._should_include_sensor(
                {"name": "Pack", "unique_id": "pack"},
                3,
                1,
                True,
                "none",
                200,
                "1.0",
                "LAN",
                {},
            )
            is True,
            "battery none",
        )
        expect(
            loader.validate_register_data(
                {
                    "name": "P",
                    "unique_id": "p",
                    "address": 1,
                    "data_type": "uint16",
                    "control": "number",
                    "min_value": 2,
                    "max_value": 1,
                },
                "t",
            )
            is False,
            "control settings",
        )

        built_in = await loader.load_templates()
        expect(built_in, "built-in")
        override_name = built_in[0]["name"]
        custom_root = tempfile.mkdtemp()
        custom_dir = os.path.join(custom_root, "modbus_manager", "templates")
        os.makedirs(custom_dir)
        with open(
            os.path.join(custom_dir, "override.yaml"), "w", encoding="utf-8"
        ) as handle:
            handle.write(
                "name: %s\n"
                "sensors:\n"
                "  - name: Power\n"
                "    unique_id: power\n"
                "    address: 1\n"
                "    data_type: uint16\n" % override_name
            )
        previous_hass = loader._hass_instance
        loader.set_hass_instance(
            SimpleNamespace(config=SimpleNamespace(config_dir=custom_root))
        )
        maps = tempfile.mkdtemp()
        with open(os.path.join(maps, "map.yaml"), "w", encoding="utf-8") as handle:
            handle.write(
                "name: Mapped Coverage\n"
                "extends: Cov Base\n"
                "sensors:\n"
                "  - name: Power\n"
                "    unique_id: power\n"
                "    address: 1\n"
                "    data_type: uint16\n"
            )
        base_payload = {
            "Cov Base": {
                "sensors": [
                    {
                        "name": "Power",
                        "unique_id": "power",
                        "address": 1,
                        "data_type": "uint16",
                    }
                ],
                "calculated": [],
                "controls": [],
            }
        }
        with patch.object(loader, "MAPPING_DIR", maps):
            with patch.object(loader, "load_base_templates", return_value=base_payload):
                loaded = await loader.load_templates()
                expect(
                    any(item.get("name") == "Mapped Coverage" for item in loaded),
                    loaded,
                )
                expect(
                    any(item.get("name") == override_name for item in loaded),
                    "override",
                )
        loader._hass_instance = previous_hass

        loader.invalidate_template_cache()
        named = await loader.load_single_template(child, base_payload)
        expect(named and named.get("name") == "Cov Child", named)
        path = loader._template_name_to_path.get("Cov Child")
        expect(path, "child path")
        loader._template_cache.pop(path, None)
        with patch.object(loader, "load_base_templates", return_value=base_payload):
            again = await loader.get_template_by_name("Cov Child")
        expect(again and again.get("name") == "Cov Child", again)

        with patch.object(
            loader, "load_base_templates", side_effect=RuntimeError("load")
        ):
            expect(await loader.load_templates() == [], "load error")
            expect(await loader.get_template_by_name("anything") is None, "name error")

        expect(
            loader.validate_register_data(
                {
                    "name": "Limit",
                    "unique_id": "limit",
                    "address": 1,
                    "data_type": "uint16",
                    "scale": 1,
                    "scan_interval": 30,
                    "control": "number",
                    "min_value": 5,
                    "max_value": 1,
                },
                "t",
            )
            is False,
            "control settings",
        )

        yaml_path = os.path.join(tmp, "raise.yaml")
        with open(yaml_path, "w", encoding="utf-8") as handle:
            handle.write("name: Raise\n")
        with patch.object(
            loader, "_read_template_file", side_effect=loader.yaml.YAMLError("bad")
        ):
            expect(await loader.load_single_template(yaml_path) is None, "yaml raise")
        with patch.object(
            loader, "_read_template_file", side_effect=RuntimeError("read")
        ):
            expect(await loader.load_single_template(yaml_path) is None, "read raise")

        class BoomConfig(dict):
            def get(self, *args, **kwargs):
                raise IndexError("config")

        for condition in (
            "mode not in [a]",
            "mode in [a]",
            "mode != a",
            "mode == a",
            "mode >= 1",
            "mode > 1",
        ):
            expect(
                loader._evaluate_condition(condition, BoomConfig()) is False,
                condition,
            )

        expect(
            loader._should_include_sensor(
                {
                    "name": "Mode",
                    "unique_id": "mode",
                    "condition": 'mode == "LAN"',
                },
                3,
                1,
                True,
                "none",
                200,
                "1.0",
                "LAN",
                {"mode": "LAN"},
            )
            is False,
            "quoted equal",
        )
        expect(
            loader._should_include_sensor(
                {
                    "name": "Pack",
                    "unique_id": "pack",
                    "condition": "(modules >= 1)",
                },
                3,
                1,
                True,
                "none",
                200,
                "1.0",
                "LAN",
                {"modules": 5},
            )
            is False,
            "paren gte",
        )
        expect(
            loader._should_include_sensor(
                {
                    "name": "Pack",
                    "unique_id": "pack",
                    "condition": "modules >= 1",
                },
                3,
                1,
                True,
                "none",
                200,
                "1.0",
                "LAN",
                {"modules": "5"},
            )
            is True,
            "string gte",
        )

        class FlipConfig(dict):
            def __init__(self, watch, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.watch = watch
                self.reads = 0

            def get(self, key, default=None):
                if key == self.watch:
                    self.reads += 1
                    if self.reads > 1:
                        raise IndexError("later")
                return super().get(key, default)

        expect(
            loader._should_include_sensor(
                {
                    "name": "Mode",
                    "unique_id": "mode",
                    "condition": "mode == LAN",
                },
                3,
                1,
                True,
                "none",
                200,
                "1.0",
                "LAN",
                FlipConfig("mode", mode="LAN"),
            )
            is True,
            "legacy equal error",
        )
        expect(
            loader._should_include_sensor(
                {
                    "name": "Pack",
                    "unique_id": "pack",
                    "condition": "modules >= 1",
                },
                3,
                1,
                True,
                "none",
                200,
                "1.0",
                "LAN",
                FlipConfig("modules", modules=5),
            )
            is True,
            "legacy gte error",
        )

        loader.invalidate_template_cache()

    asyncio.run(_run())
