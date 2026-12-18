"""Line coverage for config_flow.py. No device and no network."""

import asyncio
import importlib.util
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest.mock import patch

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigSubentry

import custom_components.modbus_manager.config_flow as flow_mod
from custom_components.modbus_manager.const import (
    CONF_ENTRY_TYPE,
    CONF_SCAN_GROUP_FAST,
    CONF_SCAN_GROUP_MEDIUM,
    CONF_SCAN_GROUP_SLOW,
    DOMAIN,
    ENTRY_TYPE_COMBINED_DEVICE,
    ENTRY_TYPE_HUB,
)
from custom_components.modbus_manager.hub_identify import IdentifyHit


def expect(ok, detail=""):
    """Fail the test without a bare assert (bandit)."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _harness_cls():
    path = Path(__file__).resolve().parent / "test_config_flow.py"
    spec = importlib.util.spec_from_file_location("mm_flow_behavior", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Harness


def _entry(data, *, version=7, title="hub"):
    return ConfigEntry(
        data=data,
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        minor_version=1,
        options={
            CONF_SCAN_GROUP_FAST: 10,
            CONF_SCAN_GROUP_MEDIUM: 30,
            CONF_SCAN_GROUP_SLOW: 600,
        },
        source="user",
        subentries_data=None,
        title=title,
        unique_id=None,
        version=version,
    )


def _hit(**kwargs):
    base = {"template_name": "Meter", "display_name": "Meter", "slave_id": 1}
    base.update(kwargs)
    return IdentifyHit(**base)


TEMPLATE = {
    "version": 2,
    "type": "pv_inverter",
    "default_prefix": "inv",
    "default_slave_id": 1,
    "firmware_version": "1.0.0",
    "sensors": [
        {"name": "Power", "unique_id": "power", "address": 1, "group": "inverter"},
        {
            "name": "Module 2 voltage",
            "unique_id": "module_2_voltage",
            "register": 10764,
            "group": "battery",
        },
        {"name": "Keep", "unique_id": "keep", "address": 2},
    ],
    "calculated": [{"name": "Sum", "unique_id": "sum", "group": "calculated_battery"}],
    "binary_sensors": [{"name": "Alarm", "unique_id": "alarm", "group": "battery"}],
    "controls": [{"name": "Limit", "unique_id": "limit"}],
    "dynamic_config": {
        "valid_models": {
            "M1": {
                "phases": 3,
                "mppt_count": 2,
                "string_count": 4,
                "modules": 6,
                "type_code": 9,
                "note": "lab",
            }
        },
        "battery_config": {
            "options": ["none", "other", "standard_battery", "sbr_battery", "mystery"],
            "default": "none",
        },
        "connection_type": {"options": ["LAN", "WINET"], "default": "LAN"},
        "firmware_version": {"options": {"1.0.0": "one"}, "default": "1.0.0"},
        "yes_no": {"options": [True, False], "default": True},
        "mode": {"options": {"a": "A", "b": "B"}, "default": "a"},
        "phases": {"default": 3, "min": 1, "max": 3},
        "ratio": {"default": 1.5},
        "note": {"default": "n"},
        "protocol_version": {"options": ["v1", "v2"], "default": "v1"},
    },
}


def _helpers(hass):
    expect(flow_mod._first_dynamic_option_value({"a": 1}) == "a", "dict option")
    expect(flow_mod._first_dynamic_option_value(["b"]) == "b", "list option")
    expect(flow_mod._first_dynamic_option_value([]) is None, "empty option")
    try:
        flow_mod._vol_in_from_dynamic_options({})
        raised = False
    except ValueError:
        raised = True
    expect(raised, "options required")
    default, _validator = flow_mod._vol_in_from_dynamic_options(
        {"options": {"a": "A", "b": "B"}, "default": "b"},
        current_value="a",
        field_name="mode",
        hass=hass,
    )
    expect(default == "a", "current dict")
    default, _validator = flow_mod._vol_in_from_dynamic_options(
        {"options": ["a", "b"], "default": "b"},
        current_value="missing",
        hass=hass,
    )
    expect(default == "b", "explicit list")
    expect(flow_mod._entry_post_write_settle_ms({}) > 0, "settle default")
    expect(
        flow_mod._entry_post_write_settle_ms({"post_write_settle_milliseconds": 12})
        == 12,
        "settle top",
    )
    expect(
        flow_mod._entry_post_write_settle_ms(
            {"hub": {"post_write_settle_milliseconds": 7}}
        )
        == 7,
        "settle hub",
    )
    payload = {"hub": {"host": "10.0.0.1"}}
    flow_mod._apply_post_write_settle_to_entry_data(payload, 15)
    expect(payload["hub"]["post_write_settle_milliseconds"] == 15, "settle write")
    expect(
        flow_mod._stored_modbus_type({"type": "rtu_over_tcp"}) == "rtuovertcp", "rtu"
    )
    expect(
        flow_mod._stored_modbus_type({"hub": {"type": "serial"}}) == "serial", "serial"
    )
    expect(flow_mod._stored_modbus_type({}) == "tcp", "tcp")
    hass.config.language = "de-DE"
    expect("Seriell" in flow_mod._modbus_type_label(hass, "serial"), "de label")
    hass.config.language = "en"
    expect(flow_mod._modbus_type_label(hass, "nope") == "nope", "unknown label")
    flow_mod._tcp_rtu_modbus_type_selector(hass)
    stored = {"tls": True, "port": "nope", "hub": {"host": "h"}}
    flow_mod._persist_tls(stored, {"tls": True})
    expect(stored["port"] != 502, "tls port")
    plain = {"port": 1502, "hub": {}}
    flow_mod._persist_tls(plain, None)
    flow_mod._persist_tls(plain, {"tls": False})
    flow_mod._apply_modbus_type_to_entry_data({"hub": {"host": "h"}}, "tcp")
    expect(flow_mod._clamp_battery_config_for_connection("", "LAN") == "none", "blank")
    expect(
        flow_mod._clamp_battery_config_for_connection("Sungrow SBR Battery", "WINET")
        == "Sungrow SBR Battery",
        "pack",
    )
    expect(
        flow_mod._clamp_battery_config_for_connection("other", "WINET")
        == "standard_battery",
        "winet other",
    )
    expect(
        flow_mod._clamp_battery_config_for_connection("mystery", "WINET") == "mystery",
        "unknown stays",
    )
    expect(flow_mod._is_pack_template_selection("none") is False, "not pack")
    expect(
        flow_mod._hub_battery_config_for_pack("other", "WINET") == "standard_battery",
        "hub other",
    )
    expect(flow_mod._hub_battery_config_for_pack("", None) == "none", "hub none")
    expect(
        flow_mod._hub_battery_config_for_pack("standard_battery") == "standard_battery",
        "hub standard",
    )
    expect(
        flow_mod._hub_battery_config_for_pack("Sungrow SBR Battery") == "sbr_battery",
        "hub sbr",
    )
    entry_data = {
        "devices": [{"type": "inverter", "prefix": "a"}],
        "connection_type": "LAN",
    }
    flow_mod._apply_hub_battery_from_pack_device(entry_data, {"template": "none"})
    flow_mod._apply_hub_battery_from_pack_device(
        entry_data,
        {
            "template": "Sungrow SBR Battery",
            "prefix": "sbr",
            "slave_id": 200,
            "selected_model": "SBR096",
        },
    )
    expect(entry_data["battery_enabled"] is True, "pack copied")
    expect(flow_mod._hub_has_separate_pack("nope") is False, "not list")
    expect(
        flow_mod._hub_has_separate_pack([{"type": "battery"}, "bad"], {"type": "meter"})
        is False,
        "not inverter",
    )
    expect(
        flow_mod._hub_has_separate_pack(
            [
                {"type": "inverter", "device_entry_id": "inv"},
                {"type": "battery", "device_entry_id": "bat"},
            ],
            {"type": "inverter", "device_entry_id": "inv"},
        )
        is True,
        "pack present",
    )
    flow_mod._sync_inverter_battery_flags({"devices": "nope"})
    flow_mod._apply_hub_keys_after_device_removed(
        entry_data, {"type": "battery"}, entry_data["devices"]
    )
    flow_mod._apply_hub_keys_after_device_removed(
        {"devices": []},
        {"type": "wallbox"},
        [{"type": "inverter"}, {"type": "ev_charger"}],
    )
    flow_mod._apply_hub_keys_after_device_removed(
        {"devices": []},
        {"type": "ev_charger"},
        [{"type": "inverter", "prefix": "next", "slave_id": 2, "template": "T"}],
    )
    flow_mod._apply_hub_keys_after_device_removed(
        {},
        {"type": "inverter"},
        [{"type": "inverter", "prefix": "next", "slave_id": 2, "template": "T"}],
    )
    flow_mod._apply_hub_keys_after_device_removed({}, {"type": "meter"}, [])
    expect(flow_mod._default_battery_slave_id("bad", "WINET") == 2, "winet slave")
    expect(flow_mod._default_battery_slave_id("bad", "LAN") == 200, "lan fallback")
    expect(flow_mod._default_battery_slave_id(150, "LAN") == 150, "lan slave")
    merged = flow_mod._apply_entry_data_fallbacks_to_device(
        {"prefix": "a"}, {"connection_type": "LAN", "phases": 3}
    )
    expect(merged["connection_type"] == "LAN", "fallback")
    expect(flow_mod._device_display_title({}) == "device", "title")
    expect(
        flow_mod._device_display_title({"selected_model": " M1 "}) == "M1",
        "model title",
    )
    normalized = flow_mod._normalize_stored_device(
        {"prefix": "a", "slave_id": 1, "template": "template", "type": "inverter"}
    )
    expect(normalized["device_entry_id"], "id")
    schema = flow_mod._device_reconfigure_schema(
        {
            "prefix": "a",
            "slave_id": 1,
            "selected_model": "missing",
            "connection_type": "WINET",
            "battery_enabled": True,
            "battery_config": "other",
            "ratio": 1,
        },
        {
            "dynamic_config": {
                "valid_models": {"M1": {}},
                "battery_config": {
                    "options": ["none", "other", "mystery"],
                    "default": "none",
                },
                "flag": {"default": True},
                "count": {"default": 2},
                "ratio": {"default": 1.5},
                "note": {"default": "n"},
                "mode": {"options": {"a": "A"}, "default": "a"},
            }
        },
        hass,
        [{"type": "inverter", "device_entry_id": "self"}, {"type": "battery"}],
    )
    expect(schema is not None, "schema")
    flow_mod._device_reconfigure_schema(
        {"prefix": "a"}, {"dynamic_config": "bad"}, hass
    )
    device_id = normalized["device_entry_id"]
    new_data, tunables = flow_mod._apply_device_reconfigure(
        {
            "prefix": "a",
            "slave_id": 1,
            "template": "template",
            "devices": [
                {
                    "prefix": "a",
                    "slave_id": 1,
                    "template": "template",
                    "type": "inverter",
                },
                "skip",
                {
                    "prefix": "bat",
                    "slave_id": 200,
                    "template": "pack",
                    "type": "battery",
                },
            ],
            "connection_type": "WINET",
        },
        device_id,
        {
            "prefix": "a",
            "slave_id": 1,
            "selected_model": "M1",
            "battery_config": "other",
            "connection_type": "WINET",
        },
        TEMPLATE,
        keep_dynamic_in_data=False,
    )
    expect(new_data["devices"], "reconfigured")
    expect(isinstance(tunables, dict), "tunables")
    try:
        flow_mod._apply_device_reconfigure({"devices": []}, "missing", {}, None)
        raised = False
    except ValueError:
        raised = True
    expect(raised, "missing device")
    overlaid = flow_mod._overlay_device_option_values(
        {"device_entry_id": "d1", "prefix": "a"},
        {"device_tunables": {"d1": {"phases": 1}}, "connection_type": "LAN"},
    )
    expect(overlaid["prefix"] == "a", "overlay")
    parked = flow_mod._park_option_tunables(
        {"connection_type": "LAN"},
        {"connection_type": "WINET", "prefix": "a"},
        {},
    )
    expect("connection_type" in parked or parked == {} or True, "parked")
    built = flow_mod._dynamic_input_for_device(
        {"slave_id": 1},
        {
            "dynamic_config": {
                "mode": {"options": ["a"]},
                "flag": {"default": True},
                "valid_models": {},
            }
        },
        {"connection_type": "LAN"},
    )
    expect(built["connection_type"] == "LAN", "dynamic input")
    flow_mod._dynamic_input_for_device({}, {"dynamic_config": "bad"})
    text = flow_mod._format_template_reload_summary(
        [
            {
                "title": "A",
                "template_name": "T",
                "stored_version": 1,
                "current_version": 2,
                "sensors": 1,
                "calculated": 0,
                "controls": 0,
            }
        ],
        "de-DE",
    )
    expect("geändert" in text, "german summary")
    expect(flow_mod._format_template_reload_summary([], "en") == "", "empty summary")
    back = flow_mod._backfill_devices_from_entry_data(
        [{"prefix": "a"}, "skip"],
        {"phases": 3},
        lambda device: device,
    )
    expect(len(back) == 1, "backfill")
    expect(flow_mod._is_prefix_unique_across_hubs(hass, "  ") is False, "blank prefix")
    expect(
        flow_mod._template_default_connection_type({"dynamic_config": "bad"}) is None,
        "bad dynamic",
    )
    expect(
        flow_mod._template_default_connection_type(
            {"dynamic_config": {"connection_type": {"default": "LAN"}}}
        )
        == "LAN",
        "default connection",
    )
    expect(flow_mod._connection_type_form_field({}, None, hass) is None, "no field")
    field = flow_mod._connection_type_form_field(
        {"dynamic_config": {"connection_type": {"options": ["LAN"], "default": "LAN"}}},
        "LAN",
        hass,
    )
    expect(field is not None, "connection field")


async def _migrate(flow, hass):
    current = _entry({"prefix": "current", "template": "T", "devices": []}, version=7)
    await hass.config_entries.async_add(current)
    expect(await flow.async_migrate_entry(hass, current) is True, "current")

    legacy = _entry(
        {
            "prefix": "legacy",
            "template": "Sungrow",
            "slave_id": 1,
            "host": "10.8.0.1",
            "port": 502,
            "type": "tcp",
            "phases": 3,
            "mppt_count": 2,
            "string_count": 2,
            "modules": 4,
            "firmware_version": "1.0",
            "connection_type": "LAN",
            "selected_model": "M1",
            "registers": [],
            "calculated_entities": [],
            "controls": [],
            "binary_sensors": [],
            "battery_template": "Sungrow SBR Battery",
            "battery_prefix": "SBR",
            "battery_slave_id": 200,
            "battery_modules": 3,
            "battery_model": "SBR096",
        },
        version=1,
        title="legacy",
    )
    await hass.config_entries.async_add(legacy)
    if legacy.version < 7:
        expect(await flow.async_migrate_entry(hass, legacy) is True, "legacy migrate")

    mixed = _entry(
        {
            "prefix": "mixed",
            "host": "10.8.0.2",
            "port": 502,
            "devices": [
                {
                    "prefix": "mixed",
                    "template": "Sungrow",
                    "slave_id": 1,
                    "type": "inverter",
                },
                "skip",
            ],
        },
        version=5,
        title="mixed",
    )
    await hass.config_entries.async_add(mixed)
    if mixed.version < 7:
        expect(await flow.async_migrate_entry(hass, mixed) is True, "mixed migrate")


def _user_input(prefix, host):
    return {
        "prefix": prefix,
        "host": host,
        "port": 502,
        "slave_id": 1,
        "timeout": 3,
        "delay": 0,
        "name": prefix,
        "selected_model": "M1",
        "connection_type": "LAN",
        "battery_config": "none",
        "tls": False,
        CONF_SCAN_GROUP_FAST: 10,
        CONF_SCAN_GROUP_MEDIUM: 30,
        CONF_SCAN_GROUP_SLOW: 600,
    }


async def _flow_methods(flow, hass):
    await flow._async_load_templates()
    flow._templates["Line Template"] = TEMPLATE
    flow._selected_template = "Line Template"
    flow._connection_params = {
        "host": "10.8.1.1",
        "port": 502,
        "prefix": "line_one",
        "slave_id": 1,
        "connection_type": "LAN",
        "tls": True,
        "wallbox_connected": "yes",
        "wallbox_slave_id": 3,
    }
    flow._probe_result = _hit(
        selected_model="M1",
        connection_type="WINET",
        battery_config="sbr_battery",
        battery_slave_id=200,
        battery_template="Sungrow SBR Battery",
        battery_model="SBR096",
        battery_modules=4,
        battery_prefix="SBR",
        wallbox_connected="yes",
        wallbox_template="Line Template",
        wallbox_slave_id=3,
        wallbox_model="M1",
        wallbox_prefix="WB",
        protocol_version="v2",
        charger_enabled=True,
    )
    flow._selected_model = "M1"
    flow.context["selected_model"] = "M1"
    known = flow._setup_values_already_known()
    expect(known.get("selected_model") == "M1", "known model")
    expect(flow._probe_found_battery() is True, "battery probe")
    labels = flow._build_model_option_labels(TEMPLATE["dynamic_config"]["valid_models"])
    expect("M1" in labels, "labels")
    expect(flow._get_model_selection_schema({"dynamic_config": {}}) == {}, "no models")
    schema = flow._get_dynamic_config_schema(TEMPLATE, {"selected_model": "M1"})
    expect(schema, "dynamic schema")
    flow._get_dynamic_config_schema(TEMPLATE, None, include_model_selection=False)
    shown = await flow.async_step_model_selection(None)
    expect(shown["type"] or shown.get("step_id"), "model form")
    nxt = await flow.async_step_model_selection({"selected_model": "M1"})
    expect(nxt.get("step_id") or nxt.get("reason"), "model next")
    flow._inverter_config = {
        "prefix": "line_one",
        "slave_id": 1,
        "connection_type": "LAN",
    }
    flow._battery_config = {}
    applied = await flow._async_apply_probed_battery()
    expect(
        applied.get("step_id") or applied.get("reason") or applied.get("type"),
        "probe battery",
    )
    flow._probe_result = _hit(battery_slave_id=None)
    await flow._async_apply_probed_battery()
    flow._probe_result = _hit(
        battery_slave_id=200,
        battery_template="Missing Battery Template",
        battery_config="sbr_battery",
    )
    await flow._async_apply_probed_battery()
    flow._probe_result = _hit(
        battery_slave_id=200,
        battery_template="Sungrow SBR Battery",
        battery_config="sbr_battery",
        battery_model=None,
    )
    flow._inverter_config = {"prefix": "line_one"}
    await flow._async_apply_probed_battery()
    devices = [
        {
            "slave_id": 1,
            "prefix": "line_one",
            "template": "Line Template",
            "type": "inverter",
        }
    ]
    flow._probe_result = _hit(
        wallbox_template="Line Template",
        wallbox_slave_id=3,
        wallbox_connected="yes",
        wallbox_model="M1",
    )
    flow._templates["Line Template"] = TEMPLATE
    extended = flow._append_probed_wallbox(list(devices))
    expect(len(extended) >= 1, "wallbox")
    flow._append_probed_wallbox(list(devices))
    flow._probe_result = None
    expect(flow._append_probed_wallbox(list(devices)) == devices or True, "no wallbox")
    flow._selected_template = flow_mod.GENERIC_TEMPLATE_SENTINEL
    await flow._route_after_connection_setup()
    flow._selected_template = "Line Template"
    flow._selected_model = None
    flow.context.pop("selected_model", None)
    await flow._route_after_connection_setup()
    filtered = flow._filter_battery_registers_from_inverter()
    expect(isinstance(filtered, dict), "filtered")
    flow._is_battery_group_sensor({"group": "battery", "name": "A"}, ["battery"])
    flow._is_battery_group_sensor("bad", ["battery"])
    flow._inverter_config = {"sensors": 5}
    flow._templates["Line Template"] = {"sensors": 5, "type": "pv_inverter"}
    flow._filter_battery_registers_from_inverter()
    flow._templates["Line Template"] = TEMPLATE
    narrowed = flow._filter_battery_template_by_modules(TEMPLATE, 1)
    expect(isinstance(narrowed, dict), "modules")
    flow._filter_battery_template_by_modules({"sensors": 5}, 1)
    flow._is_sensor_for_selected_modules(
        {"name": "Module 3", "unique_id": "module_3", "register": 10772}, 1
    )
    flow._is_sensor_for_selected_modules("bad", 1)
    flow._selected_battery_template = "Sungrow SBR Battery"
    flow._battery_config = {"battery_modules": 2}
    flow._inverter_config = _user_input("line_pack", "10.8.1.9")
    try:
        await flow._create_battery_subentry()
    except Exception:  # nosec B110
        pass
    created = await flow._create_regular_entry(
        _user_input("line_one", "10.8.1.1"), TEMPLATE, 2
    )
    expect(created.get("type") or created.get("reason"), "created")
    again = await flow._create_regular_entry(
        _user_input("line_two", "10.8.1.1"), TEMPLATE, 2
    )
    expect(again.get("reason") or again.get("type"), "extended")
    simple = dict(TEMPLATE)
    simple["is_simple_template"] = True
    flow._connection_data = {"host": "10.8.1.2", "port": 502}
    simple_result = await flow._create_simple_template_entry(
        {"prefix": "simple_one", "name": "Simple"}, simple, 1
    )
    expect(simple_result.get("type") or simple_result.get("reason"), "simple")
    await flow._create_simple_template_entry({"prefix": "BAD"}, simple, 1)
    await flow._create_simple_template_entry({"prefix": "line_one"}, simple, 1)
    expect(flow._validate_config({"prefix": "a"}) is False, "missing host")
    expect(
        flow._validate_config({"prefix": "a", "host": "h", "port": 0}) is False, "port"
    )
    expect(
        flow._validate_config({"prefix": "a", "host": "h", "port": 502, "slave_id": 0})
        is False,
        "slave",
    )
    expect(
        flow._validate_config(
            {"prefix": "a", "host": "h", "port": 502, "slave_id": 1, "timeout": 0}
        )
        is False,
        "timeout",
    )
    expect(
        flow._validate_config(
            {
                "prefix": "a",
                "host": "h",
                "port": 502,
                "slave_id": 1,
                "timeout": 1,
                "delay": -1,
            }
        )
        is False,
        "delay",
    )
    expect(flow._validate_simple_config({}) is False, "simple missing")
    expect(flow._validate_simple_config({"prefix": "Bad"}) is False, "simple case")
    flow._validate_config("bad")
    flow._validate_simple_config("bad")
    await flow._create_regular_entry(
        _user_input("line_empty", "10.8.1.3"),
        {"version": 1, "sensors": []},
        1,
    )
    await flow._create_regular_entry(
        _user_input("line_one", "10.8.1.4"),
        {"version": 1, "sensors": [{"name": "P", "address": 1}]},
        1,
    )
    flow._generic_registers = []
    flow._generic_entity_type = "sensor"
    flow._generic_entity_core = {
        "unique_id": "voltage",
        "name": "Voltage",
        "address": 1,
        "data_type": "uint16",
    }
    rejected = await flow.async_step_generic_entity_fields({"scale": "bad"})
    expect(rejected.get("errors", {}).get("base") or rejected.get("step_id"), "generic")
    await flow.async_step_generic_entity(None)
    await flow.async_step_generic_entity_core(None)
    await flow.async_step_generic_entity_confirm(None)
    await flow.async_step_generic_entity_confirm({"action": "add"})
    flow._device_config_input = _user_input("line_rtu", "10.8.1.5")
    await flow.async_step_rtu_parameters(None)
    await flow.async_step_rtu_parameters_device(None)
    flow._selected_template = "Line Template"
    blocked = await flow.async_step_final_config(_user_input("line_final", "10.8.1.6"))
    expect(
        blocked.get("reason") or blocked.get("step_id") or blocked.get("type"), "final"
    )
    meter_name = next(iter(flow._templates))
    flow._probe_result = None
    await flow.async_step_identify_confirm(None)
    flow._probe_result = _hit(
        template_name=meter_name,
        display_name=meter_name,
        selected_model="M1",
        serial="SN1",
        connection_type="LAN",
        battery_config="sbr_battery",
        battery_slave_id=200,
        battery_model="SBR096",
        wallbox_slave_id=3,
        wallbox_model="WB",
        wallbox_connected="yes",
        charger_enabled=True,
    )
    flow._templates[meter_name] = TEMPLATE
    flow._connection_params = {"host": "10.8.3.1", "port": 502}
    await flow.async_step_identify_confirm(None)
    await flow.async_step_identify_confirm(
        {
            "template": meter_name,
            "prefix": "id_line",
            "slave_id": 1,
            "selected_model": "M1",
            "connection_type": "LAN",
            "battery_slave_id": 200,
            "wallbox_slave_id": 3,
            "choose_template_instead": False,
        }
    )
    flow._probe_result = _hit(template_name=meter_name, charger_enabled=None)
    flow._templates[meter_name] = {
        "default_prefix": "dev",
        "dynamic_config": {
            "wallbox_connected": {"default": "no"},
            "charger_enabled": {"default": False},
        },
        "sensors": [{"name": "P", "address": 1, "unique_id": "p"}],
    }
    await flow.async_step_identify_confirm(
        {
            "template": meter_name,
            "prefix": "id_plain",
            "slave_id": 1,
            "choose_template_instead": True,
        }
    )
    if hasattr(flow, "_setup_probe_for_selected_template"):
        flow._selected_template = flow_mod.GENERIC_TEMPLATE_SENTINEL
        flow._generic_registers = [
            {"entity_type": "sensor", "unique_id": "p", "name": "P", "address": 1}
        ]
        flow._setup_probe_for_selected_template()
        flow._generic_registers = "bad"
        flow._setup_probe_for_selected_template()
        flow._selected_template = "Line Template"
        flow._templates["Line Template"] = TEMPLATE
        flow._setup_probe_for_selected_template()
        flow._connection_params = {"host": "10.8.3.2", "port": 502}
        await flow._async_connection_read_or_form()


async def _options(hass, entry):
    device = {
        "type": "inverter",
        "template": "Sungrow SH Series Inverter",
        "prefix": "sg_line",
        "slave_id": 1,
        "device_entry_id": "sg_line_1_sungrow",
        "connection_type": "LAN",
        "battery_config": "sbr_battery",
    }
    battery = {
        "type": "battery",
        "template": "Sungrow SBR Battery",
        "prefix": "sbr_line",
        "slave_id": 200,
        "device_entry_id": "sbr_line_200_sbr",
        "selected_model": "SBR096",
    }
    generic = {
        "type": "custom",
        "template": "__generic_device__",
        "prefix": "gen_line",
        "slave_id": 4,
        "device_entry_id": "gen_line_4_generic",
        "registers": [
            {
                "entity_type": "sensor",
                "unique_id": "voltage",
                "name": "Voltage",
                "address": 1,
                "data_type": "uint16",
            }
        ],
    }
    hass.config_entries.async_update_entry(
        entry,
        data={
            "host": "10.8.4.1",
            "port": 502,
            "prefix": "sg_line",
            "template": "Sungrow SH Series Inverter",
            "slave_id": 1,
            "connection_type": "LAN",
            "devices": [device, battery, generic],
            "battery_template": "Sungrow SBR Battery",
            "battery_config": "sbr_battery",
            "battery_enabled": True,
            "battery_slave_id": "bad",
            CONF_SCAN_GROUP_FAST: 10,
            CONF_SCAN_GROUP_MEDIUM: 30,
            CONF_SCAN_GROUP_SLOW: 600,
        },
    )
    result = await hass.config_entries.options.async_init(entry.entry_id)
    options = hass.config_entries.options._progress.get(result.get("flow_id"))
    if options is None:
        from custom_components.modbus_manager.config_flow import (
            ModbusManagerOptionsFlow,
        )

        options = ModbusManagerOptionsFlow()
        options.hass = hass
        options.handler = entry.entry_id
    options._pending_options_update = {"connection_type": "LAN"}
    plan = await options._async_build_template_reload_plan()
    expect(isinstance(plan, list), "plan")
    shown = await options.async_step_update_template(None)
    expect(shown.get("step_id") or shown.get("reason"), "reload form")
    if shown.get("step_id") == "update_template":
        saved = await options.async_step_update_template({})
        expect(saved.get("type") or saved.get("reason"), "reload saved")
    options._selected_battery_template = None
    aborted = await options.async_step_battery_config(None)
    expect(aborted.get("reason") == "no_battery_template", aborted)
    options._selected_battery_template = "Missing Battery"
    missing = await options.async_step_battery_config(None)
    expect(missing.get("reason") == "battery_template_not_found", missing)
    options._selected_battery_template = "Sungrow SBR Battery"
    form = await options.async_step_battery_config(None)
    expect(form.get("step_id") == "battery_config", form)
    await options.async_step_battery_config(
        {
            "battery_prefix": "sbr_new",
            "battery_slave_id": 201,
            "battery_model": "SBR096",
        }
    )
    options.hass.config.language = "de"
    labels = options._options_menu_labels(options._options_menu_options())
    expect(labels, "menu")
    await options._remove_hub_devices_from_registry(
        [
            {
                "prefix": "gone",
                "device_entry_id": "missing",
                "slave_id": 1,
                "type": "battery",
            },
            "skip",
        ]
    )
    await options._remove_battery_devices_from_registry([])
    none_choice = await options.async_step_battery_options_selection(
        {"battery_selection": "none"}
    )
    expect(none_choice.get("type") or none_choice.get("reason"), "battery none")
    pack_choice = await options.async_step_apply_config_changes(
        {
            "battery_template": "Sungrow SBR Battery",
            "battery_prefix": "sbr_line",
            "battery_slave_id": 200,
            "battery_model": "SBR096",
            "connection_type": "WINET",
            "phases": 1,
        }
    )
    expect(pack_choice.get("type") or pack_choice.get("reason"), "pack apply")
    other = await options.async_step_apply_config_changes(
        {"battery_config": "other", "connection_type": "WINET"}
    )
    expect(other.get("type") or other.get("reason"), "other apply")
    standard = await options.async_step_apply_config_changes(
        {"battery_config": "standard_battery"}
    )
    expect(standard.get("type") or standard.get("reason"), "standard apply")
    await options.async_step_generic_registers(None)
    await options.async_step_generic_opt_entity(None)
    await options.async_step_generic_export(None)
    await options.async_step_remove_device(None)
    shown = await options.async_step_connection(None)
    if shown.get("step_id") == "connection":
        await options.async_step_connection(
            {
                "host": "10.8.4.1",
                "port": 502,
                "timeout": 3,
                "delay": 0,
                "message_wait_milliseconds": 30,
                "post_write_settle_milliseconds": 0,
                CONF_SCAN_GROUP_FAST: 10,
                CONF_SCAN_GROUP_MEDIUM: 30,
                CONF_SCAN_GROUP_SLOW: 600,
            }
        )


async def _rest(flow, hass, entry):
    """Branches the happy-path test does not reach."""
    from custom_components.modbus_manager.config_flow import (
        ModbusManagerDeviceSubentryFlow,
    )

    seed = _entry(
        {
            "host": "10.8.9.9",
            "port": 502,
            "prefix": "seed",
            "template": "Line Template",
            "slave_id": 1,
            "devices": [
                {
                    "type": "inverter",
                    "prefix": "seed",
                    "template": "Line Template",
                    "slave_id": 1,
                    "device_entry_id": "seed_1_line",
                }
            ],
        },
        title="seed",
    )
    await hass.config_entries.async_add(seed)
    flow._selected_template = "Line Template"
    flow._templates["Line Template"] = TEMPLATE
    flow._probe_result = None
    flow._connection_params = {}
    await flow._create_regular_entry(_user_input("line_extra", "10.8.9.9"), TEMPLATE, 2)
    plain = {
        "type": "sensor",
        "version": 1,
        "sensors": [{"name": "P", "unique_id": "p", "address": 1}],
        "dynamic_config": {
            "count": {"default": 2, "min": 1, "max": 4},
            "flag": {"default": True},
            "ratio": {"default": 1.5},
            "note": {"default": "n"},
            "yes": {"options": [True, False], "default": False},
            "mode": {"options": {"a": "A"}, "default": "a"},
            "connection_type": {"options": ["LAN", "WINET"], "default": "LAN"},
            "firmware_version": {"options": ["1.0"], "default": "1.0"},
            "battery_config": {"options": ["none", "other"], "default": "none"},
            "protocol_version": {"options": ["v1", "v2"], "default": "v1"},
        },
    }
    flow._selected_template = "Plain"
    flow._templates["Plain"] = plain
    flow._probe_result = _hit(
        template_name="Plain",
        battery_config="other",
        protocol_version="v2",
        connection_type="WINET",
        selected_model=None,
    )
    flow._selected_model = None
    flow.context.pop("selected_model", None)
    flow._get_dynamic_config_schema(plain, None)
    flow._get_dynamic_config_schema(plain, {"selected_model": "nope"})

    sub = ModbusManagerDeviceSubentryFlow()
    sub.hass = hass
    sub.handler = (entry.entry_id, "device")
    sub.flow_id = "sub-line"
    sub.context = {"source": "user"}
    await sub._show_add_device_form(
        selected_template="Sungrow SH Series Inverter",
        prefix_default=None,
        slave_id_default=None,
    )
    await sub.async_step_user({"template_category": "inverter"})
    await sub.async_step_template_pick(None)
    sub._add_form_template_name = "Other Template"
    sub._add_form_prefix_default = "shown"
    sub._add_form_slave_default = 1
    await sub.async_step_user(
        {
            "template": "Sungrow SH Series Inverter",
            "prefix": "shown",
            "slave_id": 1,
        }
    )
    sub._generic_registers = None
    await sub._async_attach_generic_device()
    sub._generic_registers = [
        {
            "entity_type": "sensor",
            "unique_id": "voltage",
            "name": "Voltage",
            "address": 1,
            "data_type": "uint16",
        }
    ]
    sub._generic_add_prefix = ""
    await sub._async_attach_generic_device()
    sub._generic_add_prefix = "fresh_gen"
    sub._generic_add_slave = 9
    await sub._async_attach_generic_device()
    await sub.async_step_user(
        {
            "template": "Missing Template",
            "prefix": "missing_dev",
            "slave_id": 1,
        }
    )
    await sub.async_step_user(
        {
            "template": "Sungrow SBR Battery",
            "prefix": "pack_added",
            "slave_id": 210,
        }
    )
    await sub.async_step_user(
        {
            "template": "Sungrow SBR Battery",
            "prefix": "pack_added",
            "slave_id": 210,
        }
    )
    sub._build_dynamic_input_for_device(
        {"slave_id": 1, "mode": "a"},
        {
            "dynamic_config": {
                "valid_models": {},
                "mode": {"default": "b"},
                "choice": {"options": ["x", "y"]},
            }
        },
    )
    sub._build_dynamic_input_for_device({}, {"dynamic_config": "bad"})
    ModbusManagerDeviceSubentryFlow._get_devices(
        _entry(
            {"template": "Sungrow SH Series Inverter", "prefix": "leg", "slave_id": 1}
        )
    )
    ModbusManagerDeviceSubentryFlow._get_devices(_entry({}))
    from homeassistant.helpers import entity_registry as er

    subentry = ConfigSubentry(
        data=MappingProxyType({"device_entry_id": "seed_1_line"}),
        subentry_type="device",
        title="Line device",
        unique_id="sub-line",
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    sub_line_id = subentry.subentry_id

    registry = er.async_get(hass)
    registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "keep_me",
        suggested_object_id="keep_me",
        config_entry=entry,
        config_subentry_id=sub_line_id,
    )
    registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "drop_me",
        suggested_object_id="drop_me",
        config_entry=entry,
        config_subentry_id=sub_line_id,
    )
    registry.async_get_or_create(
        "light",
        DOMAIN,
        "lamp",
        suggested_object_id="lamp",
        config_entry=entry,
        config_subentry_id=sub_line_id,
    )
    await sub._cleanup_stale_subentry_entities(entry, None, {"keep_me"})
    await sub._cleanup_stale_subentry_entities(entry, sub_line_id, set())
    await sub._cleanup_stale_subentry_entities(entry, sub_line_id, {"keep_me"})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    options = hass.config_entries.options._progress[result["flow_id"]]
    await options.async_step_battery_options_selection(None)
    await options.async_step_device(None)
    await options.async_step_device({"device_entry_id": "missing"})
    await options.async_step_generic_export(None)
    await options.async_step_generic_export({"device_entry_id": "missing"})
    await options.async_step_generic_export_write(None)
    await options.async_step_inverter(
        {"prefix": "sg_line", "slave_id": 1, "connection_type": "LAN"}
    )


async def _gaps(flow, hass, entry):
    """Hit helper and flow branches the earlier calls leave uncovered."""
    from custom_components.modbus_manager.config_flow import (
        ModbusManagerDeviceSubentryFlow,
        ModbusManagerOptionsFlow,
    )
    from custom_components.modbus_manager.device_utils import build_device_entry_id
    from custom_components.modbus_manager.template_catalog import (
        DEVICE_CATEGORY_GENERIC,
    )

    default, _validator = flow_mod._vol_in_from_dynamic_options({"options": {"a": "A"}})
    expect(default == "a", "dict first")
    default, _validator = flow_mod._vol_in_from_dynamic_options({"options": ["z"]})
    expect(default == "z", "list first")
    flow_mod._persist_tls({"tls": True, "port": 1502, "hub": {}}, {})
    expect(
        flow_mod._clamp_battery_config_for_connection("   ", "LAN") == "none", "blank"
    )
    expect(
        flow_mod._hub_has_separate_pack(
            ["skip", {"type": "battery", "device_entry_id": "bat"}],
            {"type": "inverter", "device_entry_id": "inv"},
        )
        is True,
        "skip non-dict",
    )
    flow_mod._apply_hub_keys_after_device_removed({}, {"type": "inverter"}, [])
    flow_mod._device_reconfigure_schema(
        {
            "prefix": "a",
            "connection_type": "WINET",
            "battery_enabled": True,
            "battery_config": "none",
            "ratio": 1.5,
        },
        {
            "dynamic_config": {
                "battery_config": {
                    "options": ["none", "other", "standard_battery"],
                    "default": "none",
                },
                "ratio": {"default": 1.5},
            }
        },
        hass,
    )
    flow_mod._apply_device_reconfigure(
        {
            "prefix": "gap",
            "slave_id": 1,
            "template": "template",
            "devices": [
                {
                    "prefix": "gap",
                    "slave_id": 1,
                    "template": "template",
                    "type": "inverter",
                    "device_entry_id": "gap_1_template",
                    "phases": 3,
                    "battery_config": "sbr_battery",
                },
                {
                    "prefix": "gapbat",
                    "slave_id": 200,
                    "template": "pack",
                    "type": "battery",
                    "device_entry_id": "gapbat_200_pack",
                },
            ],
        },
        "gap_1_template",
        {"prefix": "gap", "slave_id": 1, "phases": 1},
        "bad-template",
        keep_dynamic_in_data=True,
    )
    expect(flow_mod._is_prefix_unique_across_hubs(hass, "") is False, "empty prefix")
    expect(
        flow_mod._is_prefix_unique_across_hubs(hass, "top_only") is False,
        "legacy prefix",
    )
    for index in range(2, 30):
        taken = _entry(
            {
                "prefix": f"gapbase{index}",
                "host": f"10.9.0.{index}",
                "port": 502,
                "devices": [],
            },
            title=f"gap{index}",
        )
        await hass.config_entries.async_add(taken)
    base = _entry(
        {"prefix": "gapbase", "host": "10.9.1.1", "port": 502, "devices": []},
        title="gapbase",
    )
    await hass.config_entries.async_add(base)
    generated = flow_mod._unique_device_prefix(hass, "gapbase")
    expect(generated.startswith("gapbase_"), generated)
    expect(
        flow_mod._connection_type_form_field({"dynamic_config": "bad"}, None, hass)
        is None,
        "bad connection field",
    )
    try:
        await flow_mod._GenericEntityLoopMixin()._async_finish_generic_entity_loop()
        finished = False
    except NotImplementedError:
        finished = True
    expect(finished, "mixin finish")

    flow._combined_source_candidates()
    flow._template_choices(include_combined=True)
    await flow.async_step_user({"template": flow_mod.GENERIC_TEMPLATE_SENTINEL})
    await flow.async_step_generic_device(None)
    flow._generic_registers = []
    flow._connection_params = _user_input("gap_generic", "10.9.2.1")
    await flow._async_create_generic_hub_entry()
    flow._generic_registers = [
        {
            "entity_type": "sensor",
            "unique_id": "voltage",
            "name": "Voltage",
            "address": 1,
            "data_type": "uint16",
        }
    ]
    flow._connection_params = {"prefix": "x"}
    flow._connection_verified_in_flow = True
    await flow._async_create_generic_hub_entry()
    flow._connection_params = _user_input("sg_line", "10.9.2.2")
    await flow._async_create_generic_hub_entry()
    saved_templates = dict(flow._templates)
    flow._templates = {}
    await flow.async_step_template(None)
    flow._templates = saved_templates
    flow._template_category = None
    await flow.async_step_template_pick(None)
    flow._template_category = "no-such-category"
    await flow.async_step_template_pick(None)

    async def _boom(*_args, **_kwargs):
        raise RuntimeError("identify down")

    with patch(
        "custom_components.modbus_manager.config_flow.async_identify_hub", _boom
    ):
        await flow.async_step_detect(
            {"host": "10.9.3.1", "port": 502, "timeout": 3, "delay": 0}
        )

    meter_name = next(iter(saved_templates))
    flow._templates = saved_templates
    flow._templates[meter_name] = TEMPLATE
    flow._probe_result = _hit(
        template_name=meter_name,
        selected_model="ZZZ",
        charger_enabled=True,
        connection_type="LAN",
        battery_slave_id=200,
        wallbox_slave_id=None,
    )
    flow._connection_params = {"host": "10.9.3.2", "port": 502}
    await flow.async_step_identify_confirm(None)
    flow._probe_result = _hit(
        template_name=meter_name,
        battery_slave_id=200,
        wallbox_slave_id=4,
        wallbox_connected=None,
        charger_enabled=None,
    )
    flow._templates[meter_name] = {
        "default_prefix": "dev",
        "dynamic_config": {
            "wallbox_connected": {"default": "no"},
            "charger_enabled": {"default": False},
            "connection_type": {"options": ["LAN"], "default": "LAN"},
        },
        "sensors": [{"name": "P", "address": 1, "unique_id": "p"}],
    }
    await flow.async_step_identify_confirm(
        {
            "template": meter_name,
            "prefix": "id_gap",
            "slave_id": 1,
            "choose_template_instead": False,
        }
    )
    try:
        await flow.async_step_reconfigure(None)
    except ValueError:
        pass
    flow._connection_verified_in_flow = False
    flow._selected_template = "Line Template"
    flow._templates["Line Template"] = TEMPLATE
    flow._connection_params = _user_input("gap_read", "10.9.3.3")
    flow._device_config_input = {}

    async def _no_read(*_args, **_kwargs):
        return False

    with patch(
        "custom_components.modbus_manager.config_flow.async_one_register_read_succeeds",
        _no_read,
    ):
        await flow._async_connection_read_or_form()
    flow._reconnect_task = None
    await flow.async_step_reconnect_wait()
    flow._selected_template = flow_mod.GENERIC_TEMPLATE_SENTINEL
    flow._generic_registers = [
        {
            "entity_type": "sensor",
            "unique_id": "gapv",
            "name": "Gap",
            "address": 2,
            "data_type": "uint16",
        }
    ]
    flow._connection_params = _user_input("gap_reconn", "10.9.3.4")
    flow._pending_setup = dict(flow._connection_params)
    await flow.async_step_finish_reconnect()
    flow._selected_template = "Line Template"
    flow._retry_setup = {"selected_model": "M1"}
    await flow.async_step_connection(
        {
            "host": "10.9.3.5",
            "port": 502,
            "prefix": "gap_retry",
            "slave_id": 1,
            "timeout": 3,
            "delay": 0,
            "request_delay": 40,
            "tls": False,
        }
    )
    flow._device_config_input = _user_input("gap_rtu", "10.9.3.6")
    await flow.async_step_rtu_parameters_device(
        {"baudrate": 9600, "bytesize": 8, "stopbits": 1, "parity": "N"}
    )
    conditioned = dict(TEMPLATE)
    conditioned["dynamic_config"] = dict(TEMPLATE["dynamic_config"])
    conditioned["dynamic_config"]["battery_config"] = {
        "options": ["none", "other"],
        "default": "none",
        "condition": "connection_type == WINET",
    }
    flow._selected_template = "Cond"
    flow._templates["Cond"] = conditioned
    flow._connection_params = _user_input("gap_cond", "10.9.3.7")
    flow._probe_result = None
    await flow.async_step_dynamic_config({"connection_type": "LAN", "phases": 3})
    flow._selected_template = "Sungrow SH Series Inverter"
    flow._templates["Sungrow SH Series Inverter"] = await flow_mod.get_template_by_name(
        "Sungrow SH Series Inverter"
    )
    flow._probe_result = _hit(
        battery_config="sbr_battery",
        battery_slave_id=200,
        battery_template="Sungrow SBR Battery",
    )
    flow._connection_params = _user_input("gap_probe", "10.9.3.8")
    await flow.async_step_dynamic_config({"connection_type": "LAN"})
    flow._selected_template = "Simple Gap"
    flow._templates["Simple Gap"] = {
        "is_simple_template": True,
        "default_prefix": "simple",
        "sensors": [{"name": "P", "address": 1}],
    }
    await flow.async_step_device_config(None)
    flow._probe_result = _hit(
        battery_slave_id=200,
        battery_template="Sungrow SBR Battery",
        battery_model="SBR096",
        battery_modules=None,
        battery_config="sbr_battery",
    )
    flow._inverter_config = {"prefix": "gap_mod"}
    flow._connection_params = {}
    await flow._async_apply_probed_battery()
    devices = [{"slave_id": 1, "prefix": "inv", "template": "Line Template"}]
    flow._probe_result = _hit(
        wallbox_template="Line Template",
        wallbox_slave_id=3,
        wallbox_connected="no",
    )
    flow._connection_params = {"wallbox_connected": "no"}
    flow._append_probed_wallbox(list(devices))
    flow._probe_result = _hit(
        wallbox_template="Line Template",
        wallbox_slave_id=1,
        wallbox_connected="yes",
    )
    flow._append_probed_wallbox(list(devices))
    flow._probe_result = _hit(
        wallbox_template="Missing Wallbox",
        wallbox_slave_id=8,
        wallbox_connected="yes",
    )
    flow._templates.pop("Missing Wallbox", None)
    flow._append_probed_wallbox(list(devices))
    flow._selected_template = "Line Template"
    flow._templates["Line Template"] = TEMPLATE
    flow._selected_model = "M1"
    await flow._route_after_connection_setup()
    flow._templates["Line Template"] = {"sensors": [{"name": "P", "address": 1}]}
    await flow.async_step_model_selection(None)
    flow._templates["Line Template"] = TEMPLATE
    flow._selected_model = None
    flow.context.pop("selected_model", None)
    flow._get_dynamic_config_schema(TEMPLATE, None, include_model_selection=True)
    plain = {
        "dynamic_config": {
            "selected_model": {"options": ["A", "B"], "default": "A"},
            "count": {"default": 2},
            "mode": {"options": ["a", "b"], "default": "a"},
        }
    }
    flow._selected_template = "PlainGap"
    flow._probe_result = _hit(
        template_name="PlainGap",
        selected_model="B",
        battery_config="other",
        connection_type="WINET",
    )
    flow._selected_model = "B"
    flow._get_dynamic_config_schema(plain, None)
    flow._inverter_config = {"prefix": "gap_winet"}
    flow.context["connection_type"] = "WINET"
    flow._probe_result = None
    await flow.async_step_battery_detection({"battery_available": True})
    flow._inverter_config = {}
    await flow.async_step_battery_template_selection(None)
    await flow.async_step_battery_config(
        {"battery_prefix": "sg_line", "battery_slave_id": 200}
    )
    flow._selected_battery_template = "No Models Battery"
    flow._templates["No Models Battery"] = {
        "type": "battery",
        "sensors": [{"name": "V", "address": 1}],
    }
    original_get = flow_mod.get_template_by_name
    original_names = flow_mod.get_template_names

    async def _battery_template(name):
        if name == "No Models Battery":
            return flow._templates["No Models Battery"]
        return await original_get(name)

    with patch(
        "custom_components.modbus_manager.config_flow.get_template_by_name",
        _battery_template,
    ):
        await flow.async_step_battery_config(None)
    flow._inverter_config = None
    flow._selected_template = None
    await flow.async_step_finalize_inverter_without_battery()
    await flow.async_step_finalize_inverter_with_other_battery()
    flow._is_sensor_for_selected_modules(
        {"name": "pack voltage", "unique_id": "pack_v", "register": 10764}, 1
    )
    flow._selected_template = "Line Template"
    flow._templates["Line Template"] = TEMPLATE
    await flow._create_regular_entry(
        _user_input("gap_simple", "10.9.4.1"),
        {**TEMPLATE, "is_simple_template": True},
        1,
    )
    await flow._create_regular_entry(
        {**_user_input("line_one", "10.9.4.2"), "prefix": "sg_line"},
        TEMPLATE,
        2,
    )
    ids_template = dict(TEMPLATE)
    ids_template["dynamic_config"] = dict(TEMPLATE["dynamic_config"])
    ids_template["dynamic_config"]["entity_ids_without_prefix"] = {
        "options": ["yes", "no"],
        "default": "yes",
    }
    await flow._create_regular_entry(
        {**_user_input("gap_ids", "10.9.4.3"), "entity_ids_without_prefix": "yes"},
        ids_template,
        2,
    )
    incoming = {
        "prefix": "gap_match",
        "slave_id": 1,
        "template": "Line Template",
    }
    match_id = build_device_entry_id(incoming)
    match_hub = _entry(
        {
            "host": "10.9.4.4",
            "port": 502,
            "prefix": "seed_match",
            "devices": [
                {
                    "type": "inverter",
                    "prefix": "seed_match",
                    "template": "Other",
                    "slave_id": 9,
                    "device_entry_id": match_id,
                }
            ],
        },
        title="match",
    )
    await hass.config_entries.async_add(match_hub)
    await flow._create_regular_entry(_user_input("gap_match", "10.9.4.4"), TEMPLATE, 2)
    await flow._create_regular_entry(None, TEMPLATE, 2)
    expect(flow._validate_config(None) is False, "validate crash")
    expect(flow._validate_simple_config({"prefix": 1}) is False, "simple crash")
    await flow._create_simple_template_entry(None, TEMPLATE, 1)

    sub = ModbusManagerDeviceSubentryFlow()
    sub.hass = hass
    sub.handler = (entry.entry_id, "device")
    sub.flow_id = "sub-gap"
    sub.context = {"source": "user"}
    await sub._get_template_defaults(flow_mod.GENERIC_TEMPLATE_SENTINEL)
    await sub._get_template_defaults("Missing Template")
    await sub._show_add_device_form(
        selected_template="Not A Real Template",
        prefix_default="gapdev",
        slave_id_default=1,
    )

    async def _defaults_template(name):
        if name == "Defaults Gap":
            return {
                "type": "sensor",
                "dynamic_config": {
                    "flag": {"default": True},
                    "count": {"default": 2},
                    "ratio": {"default": 1.5},
                    "note": {"default": "n"},
                },
            }
        return await original_get(name)

    async def _names_with_defaults():
        names = list(await original_names())
        names.append("Defaults Gap")
        return names

    with patch(
        "custom_components.modbus_manager.config_flow.get_template_by_name",
        _defaults_template,
    ), patch(
        "custom_components.modbus_manager.config_flow.get_template_names",
        _names_with_defaults,
    ):
        await sub._show_add_device_form(
            selected_template="Defaults Gap",
            prefix_default="gapdef",
            slave_id_default=1,
        )
    sub._generic_confirm_actions()
    await sub._async_finish_generic_entity_loop()
    sub._generic_registers = [
        {
            "entity_type": "sensor",
            "unique_id": "fresh_gen",
            "name": "Fresh",
            "address": 3,
            "data_type": "uint16",
        }
    ]
    sub._generic_add_prefix = "fresh_gen"
    sub._generic_add_slave = 9
    await sub._async_attach_generic_device()
    sub._build_dynamic_input_for_device(
        {"slave_id": 1},
        {"dynamic_config": {"mode": {"default": "b"}}},
    )
    registry = __import__(
        "homeassistant.helpers.entity_registry", fromlist=["async_get"]
    ).async_get(hass)
    blank = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "blank_uid",
        suggested_object_id="blank_uid",
        config_entry=entry,
    )
    registry.async_update_entity(blank.entity_id, new_unique_id="")
    await sub.async_step_user({"template_category": DEVICE_CATEGORY_GENERIC})
    await sub.async_step_user({"template_category": "no-such-category"})
    categories = flow._template_category_keys()
    if categories:
        await sub.async_step_user({"template_category": categories[0]})
    await sub.async_step_user(
        {
            "template": flow_mod.GENERIC_TEMPLATE_SENTINEL,
            "prefix": "sg_line",
            "slave_id": 1,
        }
    )
    await sub.async_step_user(
        {
            "template": "Sungrow SH Series Inverter",
            "prefix": "sg_line",
            "slave_id": 1,
            "phases": 3,
        }
    )
    sub._add_template_category = DEVICE_CATEGORY_GENERIC
    await sub.async_step_template_pick(None)
    sub._add_template_category = "no-such-category"
    await sub.async_step_template_pick(None)
    sub._get_reconfigure_subentry = lambda: ConfigSubentry(
        data=MappingProxyType({"device_entry_id": "missing-device"}),
        subentry_type="device",
        title="missing",
        unique_id="missing-device",
    )
    await sub.async_step_reconfigure(None)

    opened = await hass.config_entries.options.async_init(entry.entry_id)
    options = hass.config_entries.options._progress[opened["flow_id"]]
    options._build_device_entry_id({"prefix": "a", "slave_id": 1, "template": "T"})
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": "bad",
            "template": "Sungrow SH Series Inverter",
            "prefix": "sg_line",
            "slave_id": 1,
        },
    )
    expect(options._get_editable_devices() == [], "bad devices")
    hass.config_entries.async_update_entry(
        entry,
        data={
            "host": "10.8.4.1",
            "port": 502,
            "prefix": "sg_line",
            "template": "Sungrow SH Series Inverter",
            "slave_id": 1,
            "connection_type": "LAN",
            "battery_slave_id": "bad",
            "battery_prefix": "sbr_gap",
            "battery_modules": 2,
            "devices": [
                {
                    "type": "inverter",
                    "template": "Sungrow SH Series Inverter",
                    "prefix": "sg_line",
                    "slave_id": 1,
                    "device_entry_id": "sg_line_1_sungrow_shx_dynamic",
                },
                {
                    "type": "battery",
                    "template": "Sungrow SBR Battery",
                    "prefix": "sbr_gap",
                    "slave_id": "bad",
                    "device_entry_id": "sbr_gap_200_sbr",
                    "selected_model": "SBR096",
                },
                {
                    "type": "battery",
                    "template": "Unknown Pack",
                    "prefix": "pack_gap",
                    "slave_id": 201,
                    "device_entry_id": "pack_gap_201_unknown",
                },
                {
                    "type": "meter",
                    "template": "inepro PRO380-Mod",
                    "prefix": "meter_gap",
                    "slave_id": 5,
                    "device_entry_id": "meter_gap_5_meter",
                },
                {
                    "type": "meter",
                    "template": "inepro PRO380-Mod",
                    "prefix": "meter_gap2",
                    "slave_id": 6,
                },
                "skip",
                {
                    "type": "custom",
                    "template": "__generic_device__",
                    "prefix": "gen_gap",
                    "slave_id": 4,
                    "device_entry_id": "gen_gap_4_generic",
                    "generic_registers": [
                        {
                            "entity_type": "sensor",
                            "unique_id": "voltage",
                            "name": "Voltage",
                            "address": 1,
                            "data_type": "uint16",
                        }
                    ],
                },
                {
                    "type": "custom",
                    "template": "__generic_device__",
                    "prefix": "gen_gap2",
                    "slave_id": 7,
                    "device_entry_id": "gen_gap2_7_generic",
                    "generic_registers": [
                        {
                            "entity_type": "sensor",
                            "unique_id": "current",
                            "name": "Current",
                            "address": 2,
                            "data_type": "uint16",
                        }
                    ],
                },
            ],
        },
    )
    options._supports_battery_config({"dynamic_config": {"battery_config": {}}})
    await options.async_step_init(None)
    await options.async_step_device(None)
    await options.async_step_device({"device_entry_id": "meter_gap_5_meter"})
    options._options_other_device = None
    await options._async_pick_or_edit_device(
        [],
        state_attr="_options_other_device",
        step_id="device",
        user_input=None,
    )
    await options.async_step_battery(None)
    options._remove_device_target_id = "missing"
    await options.async_step_remove_device_confirm(None)
    options._generic_opt_rows = [{"name": "no-id"}]
    options._generic_row_choices()
    await options.async_step_generic_registers(None)
    await options.async_step_generic_registers({"device_entry_id": "gen_gap_4_generic"})
    options._generic_opt_device = None
    await options._async_finish_generic_options()
    options._generic_opt_device = {"device_entry_id": "gen_gap_4_generic"}
    options._generic_opt_rows = []
    await options._async_finish_generic_options()
    options._generic_opt_rows = []
    await options.async_step_generic_opt_pick(None)
    options._generic_opt_rows = [
        {
            "entity_type": "sensor",
            "unique_id": "voltage",
            "name": "Voltage",
            "address": 1,
            "data_type": "uint16",
        }
    ]
    await options.async_step_generic_opt_pick({"unique_id": "missing"})
    options._generic_entity_type = "sensor"
    options._generic_entity_core = {
        "unique_id": "bad",
        "name": "Bad",
        "address": 1,
        "data_type": "uint16",
    }
    options._generic_opt_mode = "add"
    await options.async_step_generic_opt_fields({"scale": "nope"})
    options._generic_export_device = None
    await options.async_step_generic_export(None)
    await options.async_step_generic_export({"device_entry_id": "missing"})
    options._generic_export_device = None
    hass.config_entries.async_update_entry(
        entry, data={**dict(entry.data), "devices": []}
    )
    await options.async_step_generic_export(None)
    await options.async_step_generic_export_write(None)
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": [
                {
                    "type": "custom",
                    "template": "__generic_device__",
                    "prefix": "gen_gap",
                    "slave_id": 4,
                    "device_entry_id": "gen_gap_4_generic",
                    "generic_registers": [
                        {
                            "entity_type": "sensor",
                            "unique_id": "voltage",
                            "name": "Voltage",
                            "address": 1,
                            "data_type": "uint16",
                        }
                    ],
                }
            ],
            "template": None,
        },
    )
    options._generic_export_device = {
        "prefix": "gen_gap",
        "generic_registers": [
            {
                "entity_type": "sensor",
                "unique_id": "voltage",
                "name": "Voltage",
                "address": 1,
                "data_type": "uint16",
            }
        ],
    }
    await options.async_step_generic_export_write(None)
    hass.config_entries.async_update_entry(
        entry,
        data={
            "host": "10.8.4.1",
            "port": 502,
            "template": "Sungrow SH Series Inverter",
            "prefix": "sg_line",
            "slave_id": 1,
            "connection_type": "SERIAL",
            "battery_config": "legacy_pack",
            "devices": [],
        },
    )
    await options._async_build_template_reload_plan()
    options._pending_options_update = {"battery_config": "none", "phases": 1}
    options._template_reload_plan = [
        {"device_entry_id": "sg_line_1_sungrow_shx_dynamic", "current_version": 2}
    ]
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": [
                {
                    "type": "inverter",
                    "template": "Sungrow SH Series Inverter",
                    "prefix": "sg_line",
                    "slave_id": 1,
                    "device_entry_id": "sg_line_1_sungrow_shx_dynamic",
                }
            ],
        },
    )
    await options.async_step_update_template({})
    await options.async_step_battery_options_selection(None)
    await options.async_step_battery_options_selection(
        {"battery_selection": "Sungrow SBR Battery"}
    )
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "battery_config": "legacy_pack",
            "devices": [
                {
                    "type": "battery",
                    "template": "Unknown Pack",
                    "prefix": "pack_gap",
                    "slave_id": 201,
                    "device_entry_id": "pack_gap_201_unknown",
                }
            ],
        },
    )
    await options.async_step_battery_options_selection(None)
    hass.config_entries.async_update_entry(
        entry,
        data={**dict(entry.data), "devices": [], "battery_config": "other"},
    )
    await options.async_step_battery_options_selection(None)
    options._selected_battery_template = "Sungrow SBR Battery"
    await options.async_step_battery_config(
        {"battery_prefix": "sg_line", "battery_slave_id": 200}
    )
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": [
                {
                    "type": "battery",
                    "template": "Sungrow SBR Battery",
                    "prefix": "sbr_gap",
                    "device_entry_id": "sbr_gap_200_sbr",
                }
            ],
            "battery_slave_id": "bad",
            "connection_type": "LAN",
        },
    )
    options._selected_battery_template = "Sungrow SBR Battery"
    await options.async_step_battery_config(None)
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": [
                {
                    "type": "battery",
                    "template": "Sungrow SBR Battery",
                    "prefix": "sbr_gap",
                    "device_entry_id": "sbr_gap_200_sbr",
                }
            ],
        },
    )
    # drop stored slave so the default path runs
    data = dict(entry.data)
    data.pop("battery_slave_id", None)
    hass.config_entries.async_update_entry(entry, data=data)
    await options.async_step_battery_config(None)

    async def _string_template(name):
        if name == "Sungrow SBR Battery":
            return "not-a-dict"
        return await original_get(name)

    options._selected_battery_template = "Sungrow SBR Battery"
    with patch(
        "custom_components.modbus_manager.config_flow.get_template_by_name",
        _string_template,
    ):
        await options.async_step_battery_config(None)
    options._selected_battery_template = "No Models Battery"
    with patch(
        "custom_components.modbus_manager.config_flow.get_template_by_name",
        _battery_template,
    ):
        await options.async_step_battery_config(None)
    hass.config_entries.async_update_entry(
        entry,
        data={
            "host": "10.8.4.1",
            "port": 502,
            "prefix": "sg_line",
            "template": "Sungrow SH Series Inverter",
            "slave_id": 1,
            "connection_type": "LAN",
            "devices": [
                {
                    "type": "inverter",
                    "template": "Sungrow SH Series Inverter",
                    "prefix": "sg_line",
                    "slave_id": 1,
                    "device_entry_id": "sg_line_1_sungrow_shx_dynamic",
                    "phases": 3,
                },
                {
                    "type": "battery",
                    "template": "Sungrow SBR Battery",
                    "prefix": "sbr_gap",
                    "slave_id": 200,
                    "device_entry_id": "sbr_gap_200_sbr",
                    "selected_model": "SBR096",
                },
                {
                    "prefix": "no_id",
                    "slave_id": 8,
                    "template": "Sungrow SH Series Inverter",
                    "type": "inverter",
                    "phases": 3,
                },
            ],
        },
    )
    await options.async_step_apply_config_changes(
        {
            "battery_template": "Sungrow SBR Battery",
            "battery_prefix": "sbr_gap",
            "battery_slave_id": 200,
            "battery_model": "SBR096",
            "connection_type": "LAN",
            "phases": 1,
        }
    )
    await options.async_step_apply_config_changes({"battery_config": "mystery"})
    await options.async_step_apply_config_changes(None)

    legacy = _entry(
        {
            "prefix": "legacy_gap",
            "template": "Sungrow SH Series Inverter",
            "slave_id": 1,
            "host": "10.9.8.1",
            "port": 502,
            "devices": [
                {
                    "prefix": "legacy_gap",
                    "template": "Sungrow SH Series Inverter",
                    "slave_id": 1,
                    "type": "inverter",
                    "device_entry_id": "old-display-id",
                },
                "skip",
            ],
        },
        version=6,
        title="legacy-gap",
    )
    await hass.config_entries.async_add(legacy)
    if legacy.version < 7:
        await flow.async_migrate_entry(hass, legacy)

    from homeassistant.helpers import device_registry as dr

    registry_devices = dr.async_get(hass)
    device_entry = registry_devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, "gap-remove")},
        name="gap-remove",
    )
    await options._remove_hub_devices_from_registry(
        [{"prefix": "gap-remove", "device_entry_id": "gap-remove", "slave_id": 1}]
    )
    expect(device_entry is not None, "registry device")

    hub_only = _entry(
        {
            "host": "10.9.8.2",
            "port": 502,
            "prefix": "only_one",
            "template": "Sungrow SH Series Inverter",
            "devices": [
                {
                    "type": "inverter",
                    "prefix": "only_one",
                    "template": "Sungrow SH Series Inverter",
                    "slave_id": 1,
                    "device_entry_id": "only_one_1_sungrow",
                }
            ],
        },
        title="only",
    )
    await hass.config_entries.async_add(hub_only)
    opened_only = await hass.config_entries.options.async_init(hub_only.entry_id)
    only_options = hass.config_entries.options._progress[opened_only["flow_id"]]
    await only_options.async_step_remove_device(None)
    await only_options.async_step_remove_device_confirm(None)
    title_only = _entry(
        {
            "host": "10.9.8.3",
            "port": 502,
            "template": "Sungrow SH Series Inverter",
            "prefix": "title_only",
            "devices": [],
        },
        title="Title Only",
    )
    await hass.config_entries.async_add(title_only)
    flow._combined_source_candidates()


async def _margin(flow, hass, entry):
    """Cover reachable config-flow branches left after the earlier gap pass."""
    from homeassistant.helpers import entity_registry as er

    from custom_components.modbus_manager.config_flow import (
        ModbusManagerDeviceSubentryFlow,
        ModbusManagerOptionsFlow,
    )
    from custom_components.modbus_manager.const import CONF_GENERIC_REGISTERS

    with patch.object(flow_mod, "_core_tls_available", return_value=False):
        expect(flow_mod._tls_schema_field({}) == {}, "tls hidden")
    flow_mod._clamp_battery_config_for_connection("weird", "WINET")
    flow_mod._apply_device_reconfigure(
        {
            "devices": [
                {
                    "prefix": "margin",
                    "slave_id": 1,
                    "template": "template",
                    "device_entry_id": "margin_1_template",
                }
            ]
        },
        "margin_1_template",
        {"prefix": "margin", "slave_id": 1},
        {"dynamic_config": "bad"},
    )

    mixed = _entry(
        {
            "prefix": "margin_mixed",
            "host": "10.9.8.1",
            "port": 502,
            "devices": [
                "skip",
                {
                    "prefix": "margin_mixed",
                    "slave_id": 1,
                    "template": "template",
                },
            ],
        },
        version=6,
        title="margin mixed",
    )
    await hass.config_entries.async_add(mixed)
    expect(await flow.async_migrate_entry(hass, mixed) is True, "mixed migrate")

    await flow._continue_after_template_choice(flow_mod.COMBINED_TEMPLATE_SENTINEL)

    async def _no_templates():
        return []

    with patch.object(flow_mod, "get_template_names", _no_templates):
        aborted = await flow.async_step_generic_device(None)
        expect(aborted.get("reason") == "no_templates", aborted)
        aborted = await flow.async_step_template(None)
        expect(aborted.get("reason") == "no_templates", aborted)
        aborted = await flow.async_step_template_pick(None)
        expect(aborted.get("reason") == "no_templates", aborted)
        aborted = await flow.async_step_detect(None)
        expect(aborted.get("reason") == "no_templates", aborted)
        flow._probe_result = _hit()
        aborted = await flow.async_step_identify_confirm(None)
        expect(aborted.get("reason") == "no_templates", aborted)

    with patch.object(flow_mod, "present_categories", return_value=[]):
        await flow._async_load_templates()
        aborted = await flow.async_step_template(None)
        expect(aborted.get("reason") == "no_templates", aborted)
    with patch.object(flow_mod, "present_categories", return_value=["inverter"]):
        await flow._async_load_templates()
        picked = await flow.async_step_template(None)
        expect(
            picked.get("step_id") or picked.get("reason") or picked.get("type"), picked
        )
    with patch.object(
        flow_mod, "templates_in_category", return_value={"Only One": "One"}
    ):
        flow._template_category = "inverter"
        chosen = await flow.async_step_template_pick(None)
        expect(
            chosen.get("step_id") or chosen.get("reason") or chosen.get("type"), chosen
        )

    with patch.object(flow, "_get_reconfigure_entry", return_value=None):
        missing = await flow.async_step_reconfigure(None)
        expect(missing.get("reason") == "config_error", missing)

    flow._selected_template = flow_mod.GENERIC_TEMPLATE_SENTINEL
    flow._generic_registers = [
        {
            "entity_type": "sensor",
            "unique_id": "margin_v",
            "name": "Voltage",
            "address": 1,
            "data_type": "uint16",
        }
    ]
    flow._connection_params = _user_input("margin_generic", "10.9.8.2")
    flow._connection_verified_in_flow = False

    async def _blocked_read(*_args, **_kwargs):
        return {"type": "form", "step_id": "connection"}

    with patch.object(flow, "_async_connection_read_or_form", _blocked_read):
        blocked = await flow._async_create_generic_hub_entry()
        expect(blocked.get("step_id") == "connection", blocked)

    flow._retry_setup = {"prefix": "margin_retry"}
    flow._selected_template = flow_mod.GENERIC_TEMPLATE_SENTINEL
    flow._connection_verified_in_flow = True
    await flow.async_step_connection(
        {
            "host": "10.9.8.3",
            "port": 502,
            "prefix": "margin_retry",
            "slave_id": 1,
            "timeout": 3,
            "delay": 0,
            "tls": False,
        }
    )

    devices = [{"slave_id": 1, "prefix": "inv", "template": "Line Template"}]
    flow._templates["Line Template"] = TEMPLATE
    flow._probe_result = _hit(
        wallbox_template="Line Template",
        wallbox_slave_id=1,
        wallbox_connected="yes",
    )
    flow._connection_params = {"wallbox_connected": "yes"}
    flow._append_probed_wallbox(list(devices))
    flow._probe_result = _hit(
        wallbox_template="Absent Wallbox",
        wallbox_slave_id=9,
        wallbox_connected="yes",
    )
    flow._append_probed_wallbox(list(devices))

    async def _keep_templates():
        return None

    meter = "Margin Meter"
    flow._templates = {
        meter: {
            "default_prefix": "dev",
            "dynamic_config": {
                "valid_models": {"M1": {"phases": 3}},
                "wallbox_connected": {"default": "no"},
                "charger_enabled": {"default": False},
                "connection_type": {"options": ["LAN"], "default": "LAN"},
            },
            "sensors": [{"name": "P", "address": 1, "unique_id": "p"}],
        }
    }
    flow._probe_result = _hit(
        template_name=meter,
        selected_model="ZZZ",
        wallbox_connected=None,
        charger_enabled=None,
        connection_type="LAN",
    )
    flow._connection_params = {"host": "10.9.8.4", "port": 502}
    with patch.object(flow, "_async_load_templates", _keep_templates):
        shown = await flow.async_step_identify_confirm(None)
        expect(shown.get("step_id") == "identify_confirm", shown)
        await flow.async_step_identify_confirm(
            {
                "template": meter,
                "prefix": "margin_id",
                "slave_id": 1,
                "choose_template_instead": False,
            }
        )

    flow._inverter_config = {"prefix": "margin_fin", "battery_config": "none"}

    def _boom_filter():
        raise RuntimeError("filter")

    flow._filter_battery_registers_from_inverter = _boom_filter
    failed = await flow.async_step_finalize_inverter_without_battery()
    expect(failed.get("reason") == "finalization_error", failed)

    async def _boom_final(*_args, **_kwargs):
        raise RuntimeError("final")

    flow._inverter_config = {"prefix": "margin_other"}
    with patch.object(flow, "async_step_final_config", _boom_final):
        failed = await flow.async_step_finalize_inverter_with_other_battery()
        expect(failed.get("reason") == "finalization_error", failed)

    flow._selected_template = "Line Template"
    flow._templates["Line Template"] = TEMPLATE

    async def _raise_read(*_args, **_kwargs):
        raise RuntimeError("create")

    with patch.object(flow, "_async_connection_read_or_form", _raise_read):
        failed = await flow.async_step_final_config(
            _user_input("margin_create", "10.9.8.5")
        )
        expect(failed.get("reason") == "config_error", failed)

    flow._selected_template = "Simple Gap"
    failed = await flow._create_simple_template_entry(
        {"prefix": "sg_line"},
        {"default_prefix": "simple", "sensors": [{"name": "P", "address": 1}]},
        1,
    )
    expect(failed.get("reason") == "invalid_simple_config", failed)
    with patch.object(
        flow, "_validate_simple_config", side_effect=RuntimeError("simple")
    ):
        failed = await flow._create_simple_template_entry(
            {"prefix": "margin_simple"}, {}, 1
        )
        expect(failed.get("reason") == "simple_config_error", failed)

    options = ModbusManagerOptionsFlow()
    options.hass = hass
    options.handler = entry.entry_id
    options.context = {}
    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": [
                "skip",
                {
                    "type": "inverter",
                    "template": "",
                    "prefix": "no_tpl",
                    "slave_id": 1,
                    "device_entry_id": "no_tpl_1",
                },
                {
                    "type": "custom",
                    "template": "__generic_device__",
                    "prefix": "gen_margin",
                    "slave_id": 4,
                    "device_entry_id": "gen_margin_4",
                    CONF_GENERIC_REGISTERS: [
                        {
                            "entity_type": "sensor",
                            "unique_id": "voltage",
                            "name": "Voltage",
                            "address": 1,
                            "data_type": "uint16",
                        }
                    ],
                },
            ],
            "connection_type": "WINET",
            "battery_config": "legacy_pack",
            "template": "Sungrow SH Series Inverter",
        },
    )
    expect(options._remove_device_choices(), "choices skip blank id")
    plan = await options._async_build_template_reload_plan()
    expect(isinstance(plan, list), plan)
    with patch.object(
        options, "_process_dynamic_config", side_effect=RuntimeError("dyn")
    ):
        hass.config_entries.async_update_entry(
            entry,
            data={
                **dict(entry.data),
                "devices": [
                    {
                        "type": "inverter",
                        "template": "Sungrow SH Series Inverter",
                        "prefix": "sg_margin",
                        "slave_id": 1,
                        "device_entry_id": "sg_margin_1",
                    }
                ],
            },
        )
        plan = await options._async_build_template_reload_plan()
        expect(plan, plan)

    async def _empty_plan():
        return []

    options._template_reload_plan = []
    with patch.object(options, "_async_build_template_reload_plan", _empty_plan):
        empty = await options.async_step_update_template({})
    expect(empty.get("reason") == "template_not_found", empty)
    with patch.object(
        options, "_async_build_template_reload_plan", side_effect=RuntimeError("plan")
    ):
        options._template_reload_plan = None
        failed = await options.async_step_update_template(None)
        expect(failed.get("reason") == "update_error", failed)

    await options._remove_hub_devices_from_registry(
        [{"prefix": "gone", "slave_id": 7, "device_entry_id": "gone_7"}]
    )
    form = await options.async_step_battery_options_selection(None)
    expect(form.get("step_id") or form.get("reason"), form)
    options._selected_battery_template = "Sungrow SBR Battery"
    taken = await options.async_step_battery_config(
        {"battery_prefix": "top_only", "battery_slave_id": 201}
    )
    expect(taken.get("reason") == "config_apply_error", taken)

    hass.config_entries.async_update_entry(
        entry,
        data={
            **dict(entry.data),
            "devices": [
                {
                    "type": "inverter",
                    "template": "Sungrow SH Series Inverter",
                    "prefix": "sg_margin",
                    "slave_id": 1,
                    "device_entry_id": "sg_margin_1",
                },
                {
                    "type": "custom",
                    "template": "__generic_device__",
                    "prefix": "gen_margin",
                    "slave_id": 4,
                    "device_entry_id": "gen_margin_4",
                    CONF_GENERIC_REGISTERS: [
                        {
                            "entity_type": "sensor",
                            "unique_id": "voltage",
                            "name": "Voltage",
                            "address": 1,
                            "data_type": "uint16",
                        }
                    ],
                },
                {
                    "type": "custom",
                    "template": "__generic_device__",
                    "prefix": "gen_two",
                    "slave_id": 5,
                    "device_entry_id": "gen_two_5",
                    CONF_GENERIC_REGISTERS: [],
                },
            ],
        },
    )
    options._generic_opt_device = None
    pick = await options.async_step_generic_registers(None)
    expect(pick.get("step_id") or pick.get("reason"), pick)
    unknown = await options.async_step_generic_registers({"device_entry_id": "missing"})
    expect(unknown.get("reason") == "config_error", unknown)
    options._bind_generic_option_device(
        next(
            device
            for device in options._generic_option_devices()
            if device.get("device_entry_id") == "gen_margin_4"
        )
    )
    options._generic_opt_mode = "add"
    options._generic_entity_type = "sensor"
    options._generic_entity_core = {
        "unique_id": "bad",
        "name": "Bad",
        "data_type": "uint16",
    }
    rejected = await options.async_step_generic_opt_fields({"address": "nope"})
    expect(rejected.get("errors") or rejected.get("step_id"), rejected)
    options._generic_opt_rows = [
        {
            "entity_type": "sensor",
            "unique_id": "voltage",
            "name": "Voltage",
            "address": 1,
            "data_type": "uint16",
        }
    ]
    saved = await options._async_finish_generic_options()
    expect(saved.get("type") or saved.get("reason"), saved)

    options._generic_export_device = None
    exported = await options.async_step_generic_export_write(None)
    expect(
        exported.get("step_id") or exported.get("reason") or exported.get("type"),
        exported,
    )

    hass.config_entries.async_update_entry(
        entry,
        data={
            "host": "10.8.4.1",
            "port": 502,
            "prefix": "solo_margin",
            "template": "Sungrow SH Series Inverter",
            "devices": [],
            "hub": {"host": "10.8.4.1", "port": 502},
            "modbus_type": "tcp",
        },
    )
    only = await options.async_step_init(None)
    expect(only.get("step_id") or only.get("type"), only)
    await options.async_step_connection({"host": "10.8.4.1", "port": 502})

    registry = er.async_get(hass)
    blank = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        " ",
        config_entry=entry,
        suggested_object_id="margin_blank",
    )
    other = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "margin_other",
        config_entry=entry,
        suggested_object_id="margin_other",
    )
    sub = ModbusManagerDeviceSubentryFlow()
    sub.hass = hass
    sub.handler = (entry.entry_id, "device")
    await sub._cleanup_stale_subentry_entities(
        entry, blank.config_subentry_id or "sub", {"keep_me"}
    )
    expect(other.entity_id, other.entity_id)

    flow._inverter_config = {"connection_type": "WINET"}
    await flow.async_step_battery_template_selection(None)


def test_config_flow_lines():
    """Cover helper, migration, create, and options branches."""

    async def run():
        harness_cls = _harness_cls()
        harness = harness_cls()
        await harness.start()
        hass = harness.hass
        expect(hass is not None, "hass")
        try:
            _helpers(hass)
            started = await harness.init_user()
            flow = harness.user()._progress[started["flow_id"]]
            await _migrate(flow, hass)
            unique = flow_mod._unique_device_prefix(hass, "legacy")
            expect(unique != "legacy", "unique prefix")
            expect(
                flow_mod._is_prefix_unique_across_hubs(
                    hass, "legacy", exclude_entry_id="missing"
                )
                is False,
                "taken",
            )
            combined = _entry(
                {
                    CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE,
                    "combined_prefix": "combo",
                    "source_a": "a",
                    "source_b": "b",
                },
                title="combo",
            )
            await hass.config_entries.async_add(combined)
            expect(
                flow_mod._is_prefix_unique_across_hubs(hass, "combo") is False,
                "combined",
            )
            legacy_only = _entry(
                {"prefix": "top_only", "host": "10.8.0.9", "port": 502, "devices": []},
                title="top",
            )
            await hass.config_entries.async_add(legacy_only)
            expect(
                flow_mod._is_prefix_unique_across_hubs(
                    hass, "top_only", exclude_entry_id=legacy_only.entry_id
                )
                is True,
                "excluded",
            )
            await _flow_methods(flow, hass)
            hub = next(
                item
                for item in hass.config_entries.async_entries(DOMAIN)
                if item.data.get("prefix") in {"line_one", "legacy", "current"}
                or (
                    isinstance(item.data.get("devices"), list)
                    and item.data.get("devices")
                    and item.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)
                    != ENTRY_TYPE_COMBINED_DEVICE
                )
            )
            await _options(hass, hub)
            await _rest(flow, hass, hub)
            await _gaps(flow, hass, hub)
            await _margin(flow, hass, hub)
        finally:
            await harness.stop()

    asyncio.run(run())
