"""Line coverage for the smaller integration modules. No device."""

from __future__ import annotations

import logging
from types import SimpleNamespace

from homeassistant.helpers.entity import EntityCategory

from custom_components.modbus_manager import combined_specs
from custom_components.modbus_manager import device_registry_compat as registry_compat
from custom_components.modbus_manager import dynamic_config_i18n as i18n
from custom_components.modbus_manager import logger as logger_mod
from custom_components.modbus_manager import modbus_utils, poll_filter, scan_groups
from custom_components.modbus_manager.const import (
    CONF_SCAN_GROUP_FAST,
    SCAN_GROUP_MEDIUM,
)
from custom_components.modbus_manager.entity import ModbusEntity


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _entry(devices: list[dict]) -> SimpleNamespace:
    return SimpleNamespace(data={"devices": devices})


def test_small_modules_cover_remaining_branches() -> None:
    """Hit the branches the existing tests leave uncovered."""
    expect(i18n.localize_dynamic_options("mode", "LAN") == "LAN", "passthrough")

    expect(scan_groups.clamp_scan_group_seconds("nope", 10) == 10, "bad clamp")
    hub_only = scan_groups.scan_group_seconds_from_config(
        {"hub": {CONF_SCAN_GROUP_FAST: 12}}
    )
    expect(hub_only["fast"] == 12, hub_only)
    expect(
        scan_groups.stored_entry_value({"hub": {"timeout": 4}}, None, "timeout", 1)
        == 4,
        "hub lookup",
    )
    expect(
        scan_groups.normalize_scan_group({"scan_interval": True}) == SCAN_GROUP_MEDIUM,
        "bool interval",
    )
    expect(
        scan_groups.seconds_until_next_due(
            last_update_time={},
            scan_group_seconds={},
            populated_groups=(),
            now=0,
        )
        > 0,
        "empty cadence",
    )

    current = SimpleNamespace(config_entry_id="entry-a")
    expect(
        registry_compat.device_belongs_to_config_entry(current, "entry-a") is True,
        "current owner",
    )
    legacy = SimpleNamespace(config_entries={"entry-a"})
    expect(
        registry_compat.device_belongs_to_config_entry(legacy, "entry-a") is True,
        "legacy owner",
    )
    expect(
        registry_compat.device_belongs_to_config_entry(legacy, "other") is False,
        "legacy other",
    )

    entity = ModbusEntity()
    entity.apply_template_identity(
        {
            "unique_id": "power",
            "default_entity_id": "sensor.sg_power",
            "entity_category": "config",
        },
        domain="sensor",
        fallback_name="Power",
        set_category=True,
    )
    expect(entity.entity_id == "sensor.sg_power", entity.entity_id)
    entity._attr_name = "Stale"
    entity.assign_fixed_identity(
        unique_id="fixed",
        name="Fixed",
        translation_key="fixed_key",
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    expect(entity.unique_id == "fixed", entity.unique_id)
    expect(entity._attr_translation_key == "fixed_key", entity._attr_translation_key)
    expect(
        getattr(entity, "_attr_name", None) is None, getattr(entity, "_attr_name", None)
    )
    entity.assign_fixed_identity(unique_id="plain", name="Plain")
    expect(entity._attr_name == "Plain", entity._attr_name)
    expect(entity.unique_id == "plain", entity.unique_id)

    parent = logging.getLogger("custom_components.modbus_manager")
    handler = logging.NullHandler()
    parent.addHandler(handler)
    try:
        log = logger_mod.ModbusManagerLogger("coverage")
        log.setLevel(logging.DEBUG)
        log.logger.setLevel(logging.DEBUG)
        log.debug("plain")
        log.debug("value %s", "x", extra={"count": 2, "rows": [1]})
        log.info("info", extra={"flag": True})
        log.exception("boom", extra={"bad": object()})
        expect("ERROR FORMATTING" in log._format_message("%d", "x"), "format")
    finally:
        parent.removeHandler(handler)

    expect(combined_specs.resolve_combination_type(None, _entry([])) is None, "none")
    inverter = _entry([{"type": "pv_inverter"}])
    ihm = _entry([{"type": "energy_manager"}])
    meter = _entry([{"type": "meter"}])
    expect(
        combined_specs.resolve_combination_type(inverter, ihm) == "inverter_ihm",
        "ihm pair",
    )
    expect(
        combined_specs.resolve_combination_type(ihm, meter) is None,
        "ihm alone",
    )
    expect(
        combined_specs.resolve_combination_type(inverter, inverter)
        == "inverter_inverter",
        "two inverters",
    )
    expect(
        combined_specs.resolve_combination_type(inverter, meter) is None,
        "no pairing role",
    )

    expect(
        modbus_utils.get_read_call_type("holding", 3)
        == modbus_utils.CALL_TYPE_REGISTER_HOLDING,
        "fc3",
    )
    expect(
        modbus_utils.get_read_call_type("input")
        == modbus_utils.CALL_TYPE_REGISTER_INPUT,
        "input",
    )
    expect(
        modbus_utils.get_read_call_type("holding")
        == modbus_utils.CALL_TYPE_REGISTER_HOLDING,
        "holding",
    )
    expect(
        modbus_utils.get_write_call_type(1, 6) == modbus_utils.CALL_TYPE_WRITE_REGISTER,
        "fc6",
    )
    expect(modbus_utils._is_word_swap_enabled(True) is True, "swap bool")
    expect(modbus_utils.registers_to_bytes([]) == b"", "empty regs")
    expect(
        modbus_utils.registers_to_bytes([0x4142], byte_order="little") == b"BA",
        "little",
    )
    expect(
        modbus_utils.decode_string_registers([0x4142], encoding="hex") == "4142", "hex"
    )
    expect(modbus_utils.bytes_to_registers(b"") == [], "empty bytes")
    try:
        modbus_utils.bytes_to_registers(b"x")
        raised = False
    except ValueError:
        raised = True
    expect(raised, "odd bytes")
    expect(
        modbus_utils.bytes_to_registers(b"BA", byte_order="little") == [0x4142], "le"
    )
    regs, count = modbus_utils.encode_register_write_value(
        1.5, {"data_type": "float64"}
    )
    expect(count == 4 and len(regs) == 4, "float64")
    regs, count = modbus_utils.encode_register_write_value(-2, {"data_type": "int32"})
    expect(count == 2, "int32")
    regs, count = modbus_utils.encode_register_write_value(2, {"data_type": "uint32"})
    expect(count == 2, "uint32")
    regs, count = modbus_utils.encode_register_write_value(
        "abcd", {"data_type": "string", "max_length": 2, "count": 2}
    )
    expect(count == 2, "string count")
    regs, count = modbus_utils.encode_register_write_value(
        "abc", {"data_type": "string"}
    )
    expect(count >= 1, "odd string")

    expect(poll_filter.template_always_poll({"always_poll": "yes"}) is True, "always")
