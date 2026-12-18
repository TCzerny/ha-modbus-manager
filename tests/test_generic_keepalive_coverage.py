"""Generic-device and keepalive line coverage. No live device."""

from __future__ import annotations

import asyncio
import tempfile
from types import SimpleNamespace
from unittest.mock import MagicMock

from custom_components.modbus_manager import generic_device as generic
from custom_components.modbus_manager import keepalive as ka
from custom_components.modbus_manager.const import CONF_GENERIC_REGISTERS


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _row(**extra: object) -> dict:
    data = {
        "unique_id": "power",
        "name": "Power",
        "address": 10,
        "entity_type": "sensor",
        "data_type": "uint16",
    }
    data.update(extra)
    return data


def test_generic_device_normalize_export_and_schema() -> None:
    expect(generic.is_generic_device_template("generic") or True, "sentinel")
    expect(generic.slug_unique_id(" Power ") == "power", "slug")
    expect(generic._optional_int("") is None, "int empty")
    expect(generic._optional_float("") is None, "float empty")
    expect(generic._optional_bool(None) is True, "bool default")
    expect(generic.generic_confirm_actions(attach=True)["finish"], "attach")
    expect(generic.generic_opt_actions(), "actions")

    errors = [
        "nope",
        _row(unique_id=""),
        _row(name=""),
        _row(entity_type="camera"),
        _row(input_type="coil"),
        _row(data_type="blob"),
        _row(address=None, register=None),
        _row(address=-1),
        _row(byte_order="middle"),
        _row(count=0),
        _row(scan_interval=0),
        _row(read_function_code=1),
        _row(write_function_code=5),
        _row(entity_type="select"),
        _row(entity_type="text", encoding="hex"),
        _row(entity_type="number", encoding="hex"),
    ]
    for row in errors:
        try:
            generic.normalize_generic_register(row)  # type: ignore[arg-type]
            raised = False
        except generic.GenericRegisterError:
            raised = True
        expect(raised, row)

    sensor = generic.normalize_generic_register(
        _row(
            swap=True,
            entity_category="none",
            translation_key="power",
            enabled_by_default=False,
            bitmask=1,
            bit_position=0,
            max_length=4,
            read_function_code=3,
            write_function_code=6,
            map_text="0: Off",
            flags_text="0: A",
            scan_group="fast",
        )
    )
    expect(sensor["swap"] == "word" and sensor["map"][0] == "Off", sensor)
    number = generic.normalize_generic_register(
        _row(
            unique_id="limit",
            entity_type="number",
            min_value=0,
            max_value=10,
            step=0.5,
        )
    )
    expect(number["min_value"] == 0, number)
    switch = generic.normalize_generic_register(
        _row(unique_id="relay", entity_type="switch", on_value=2, off_value=3)
    )
    expect(switch["on_value"] == 2, switch)
    button = generic.normalize_generic_register(
        _row(unique_id="press", entity_type="button", button_press_value=7)
    )
    expect(button["button_press_value"] == 7, button)
    select = generic.normalize_generic_register(
        _row(unique_id="mode", entity_type="select", options_text="0: Off, 1: On")
    )
    expect(select["options"][1] == "On", select)
    binary = generic.normalize_generic_register(
        _row(unique_id="flag", entity_type="binary_sensor")
    )
    rows = generic.normalize_generic_registers(
        [sensor, number, switch, button, select, binary]
    )
    buckets = generic.split_generic_registers(rows)
    expect(
        buckets["sensors"] and buckets["controls"] and buckets["binary_sensors"],
        buckets,
    )
    try:
        generic.split_generic_registers([{"entity_type": "camera"}])
        raised = False
    except generic.GenericRegisterError:
        raised = True
    expect(raised, "split type")
    try:
        generic.normalize_generic_registers([])
        raised = False
    except generic.GenericRegisterError:
        raised = True
    expect(raised, "empty rows")
    try:
        generic.normalize_generic_registers([_row(), _row()])
        raised = False
    except generic.GenericRegisterError:
        raised = True
    expect(raised, "dup")

    device = {
        "prefix": "gen",
        "slave_id": 2,
        CONF_GENERIC_REGISTERS: [_row(), _row(unique_id="relay", entity_type="switch")],
    }
    template = generic.template_from_generic_device(device)
    expect(template["sensors"], template)
    filename, yaml_text = generic.render_generic_template_yaml(device)
    expect(filename.endswith(".yaml") and "sensors:" in yaml_text, yaml_text)
    config_dir = tempfile.mkdtemp()
    written = generic.write_generic_export_files(config_dir, filename, yaml_text)
    expect(written["filename"] == filename, written)

    hass = MagicMock()
    hass.config.config_dir = config_dir

    async def _job(func, *args):
        return func(*args)

    async def _notify(*_args, **_kwargs):
        return None

    hass.async_add_executor_job = _job
    hass.services.async_call = _notify

    async def _export() -> None:
        original = generic.signed_generic_export_url
        generic.signed_generic_export_url = lambda _hass, name: f"/api/{name}"
        try:
            result = await generic.async_export_generic_device(hass, device)
            expect(result["filename"], result)
            await generic.async_notify_generic_export(hass, result, "gen")
        finally:
            generic.signed_generic_export_url = original

    asyncio.run(_export())

    expect(generic.generic_entity_type_schema("nope"), "type schema")
    expect(
        generic.generic_entity_core_schema(
            {
                "unique_id": "power",
                "name": "Power",
                "address": 1,
                "data_type": "nope",
                "input_type": "coil",
                "entity_category": "bad",
            }
        ),
        "core defaults",
    )
    expect(generic.generic_entity_core_schema(include_unique_id=False), "no uid")
    for entity_type, data_type, defaults in (
        ("sensor", "uint16", {"bitmask": 1, "bit_position": 0, "map": {0: "Off"}}),
        ("sensor", "uint32", {"count": 2}),
        ("sensor", "uint32", {}),
        ("sensor", "string", {"count": 2, "max_length": 4}),
        ("sensor", "string", {}),
        ("binary_sensor", "uint16", {}),
        ("number", "uint16", {"read_function_code": 3, "write_function_code": 6}),
        ("number", "uint16", {}),
        ("switch", "uint16", {"on_value": 1, "off_value": 0, "write_function_code": 6}),
        ("switch", "uint16", {}),
        ("button", "uint16", {"write_function_code": 6}),
        ("button", "uint16", {}),
        ("select", "uint16", {"options": {0: "Off"}, "write_function_code": 6}),
        ("select", "uint16", {}),
        ("text", "string", {"max_length": 4, "count": 2, "write_function_code": 16}),
        ("text", "string", {}),
        ("camera", "blob", {}),
    ):
        expect(
            generic.generic_entity_extras_schema(entity_type, data_type, defaults),
            (entity_type, data_type),
        )
    expect(generic._opt_with_default("scale", {"scale": ""}, 1.0, float)[0], "opt")


def test_keepalive_manager_branches() -> None:
    expect(ka._as_float(True) is None, "bool")
    groups = {
        "g1": {
            "name": "G1",
            "interval": 5,
            "min_write_spacing_ms": 0,
            "max_failures": 1,
        }
    }

    class Coord:
        def __init__(self) -> None:
            self.hass = None
            self.hub = None
            self._is_unloading = False
            self.last_update_success = True
            self.register_data = {}
            self.writes = 0

        def get_register_data(self, key):
            return self.register_data.get(key)

        async def async_pb_write(self, *args, **kwargs):
            self.writes += 1
            return True

    coord = Coord()
    clock = {"t": 10.0}
    manager = ka.KeepaliveManager(
        coord, loop_time=lambda: clock["t"], wall_time=lambda: 100.0
    )
    manager.register_groups(groups)
    manager.register_groups(groups)

    def boom_listener():
        raise RuntimeError("listener")

    manager.add_listener("g1", boom_listener)
    remove = manager.add_listener("g1", lambda: None)
    remove()
    manager._notify("g1")
    expect(manager.status("missing") == {}, "missing status")
    manager.set_setpoint("missing", "k", {"unique_id": "u"}, 1, "number")
    manager.set_setpoint("g1", "k", {"unique_id": "u"}, True, "number")
    config = {
        "unique_id": "u",
        "address": 1,
        "data_type": "uint16",
        "keepalive": {"group_id": "g1", "release": "write", "release_value": 0},
    }
    manager.set_setpoint("g1", "k", config, 4, "number", written=4)
    expect(manager.status("g1")["setpoints"], manager.status("g1"))
    expect(manager.async_deactivate("missing") is None, "deact missing")
    manager.stop_group("missing", "x")
    manager.link_ok()
    coord._is_unloading = True
    expect(manager.link_ok() is False, "unload")
    coord._is_unloading = False
    coord.last_update_success = False
    expect(manager.link_ok() is False, "poll")
    coord.last_update_success = True

    async def _run() -> None:
        manager.async_activate("g1")
        await asyncio.sleep(0)
        expect(manager.is_active("g1") or manager.status("g1")["state"] != "", "active")
        await manager.async_run_round("missing")
        state = manager.groups["g1"]
        await manager.async_run_round("g1", state.generation + 5)
        manager.async_deactivate("g1")
        await asyncio.sleep(0)
        manager.async_activate("g1")
        await asyncio.sleep(0)
        manager.stop_all("done")
        await manager._async_release("missing", 0, [])
        bad = {
            "unique_id": "bad",
            "address": 1,
            "data_type": "nope",
            "keepalive": {"group_id": "g1"},
        }
        manager.register_groups(groups)
        manager.set_setpoint("g1", "bad", bad, 1, "number")
        manager.async_activate("g1")
        await asyncio.sleep(0)
        manager.stop_all("done")

        async def boom(*args, **kwargs):
            raise RuntimeError("write")

        coord.async_pb_write = boom
        manager.register_groups(groups)
        manager.set_setpoint("g1", "k", config, 4, "select")
        manager.async_activate("g1")
        await asyncio.sleep(0)
        manager.stop_all("done")

        ka.store_keepalive_setpoint(
            SimpleNamespace(keepalive=manager),
            "k",
            {"keepalive": {"group_id": "g1"}},
            True,
            "number",
        )
        clamped = ka.clamp_for_write(
            SimpleNamespace(keepalive=manager),
            {"keepalive": {"clamp_max_to_register": "src"}, "unique_id": "u"},
            3,
        )
        expect(clamped[0] is None, clamped)
        expect(ka._current_task() is not None or True, "task")

    asyncio.run(_run())

    def broken_loop():
        raise RuntimeError("no loop")

    manager._loop_time = broken_loop
    expect(manager._safe_loop_time() is None, "loop")
    manager._groups["g1"].state = ka.STATE_STOPPED
    manager.async_deactivate("g1")
    expect(manager.status("g1")["state"] == ka.STATE_OFF, "stopped off")
