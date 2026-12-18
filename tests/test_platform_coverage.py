"""Line coverage for the seven platform modules. No device and no network."""

import asyncio
import importlib
import sys
from types import SimpleNamespace

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

import custom_components.modbus_manager.binary_sensor as binary_sensor_mod
import custom_components.modbus_manager.button as button_mod
import custom_components.modbus_manager.number as number_mod
import custom_components.modbus_manager.select as select_mod
import custom_components.modbus_manager.sensor as sensor_mod
import custom_components.modbus_manager.switch as switch_mod
import custom_components.modbus_manager.text as text_mod
from custom_components.modbus_manager.binary_sensor import ModbusCoordinatorBinarySensor
from custom_components.modbus_manager.binary_sensor import (
    async_setup_entry as setup_binary,
)
from custom_components.modbus_manager.button import ModbusCoordinatorButton
from custom_components.modbus_manager.button import async_setup_entry as setup_button
from custom_components.modbus_manager.const import (
    CONF_ENTRY_TYPE,
    ENTRY_TYPE_COMBINED_DEVICE,
)
from custom_components.modbus_manager.number import ModbusCoordinatorNumber
from custom_components.modbus_manager.number import async_setup_entry as setup_number
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData
from custom_components.modbus_manager.select import ModbusCoordinatorSelect
from custom_components.modbus_manager.select import async_setup_entry as setup_select
from custom_components.modbus_manager.sensor import (
    ModbusCoordinatorSensor,
    _handle_group_assignments,
)
from custom_components.modbus_manager.sensor import async_setup_entry as setup_sensor
from custom_components.modbus_manager.sensor import should_suppress_spurious_total_zero
from custom_components.modbus_manager.switch import ModbusCoordinatorSwitch
from custom_components.modbus_manager.switch import async_setup_entry as setup_switch
from custom_components.modbus_manager.text import ModbusCoordinatorText
from custom_components.modbus_manager.text import async_setup_entry as setup_text

DEVICE = {
    "identifiers": {("modbus_manager", "hub")},
    "name": "Hub",
    "manufacturer": "Test",
    "model": "Model",
}


def expect(condition, message):
    """Fail the test without a bare assert (bandit)."""
    if not condition:
        raise AssertionError(message)


def _calculated_module():
    """Fresh calculated import; earlier tests may leave stub modules in sys.modules."""
    for mod in (
        "custom_components.modbus_manager.calculated",
        "homeassistant.helpers.event",
    ):
        sys.modules.pop(mod, None)
    return importlib.import_module("custom_components.modbus_manager.calculated")


class _Registry:
    def __init__(self):
        self.rows = {}
        self.updates = []
        self.fail = False

    def async_get(self, entity_id):
        if self.fail:
            raise RuntimeError("registry")
        return self.rows.get(entity_id)

    def async_update_entity(self, entity_id, **kwargs):
        self.updates.append((entity_id, kwargs))


class _Coordinator:
    def __init__(self):
        self.data = {}
        self.register_data = {}
        self.last_update_success = True
        self.entry = SimpleNamespace(data={"slave_id": 1})
        self.hub = SimpleNamespace(uses_core_units=True)
        self.keepalive = None
        self.writes = []
        self.write_result = True
        self.script = None
        self.fail_lookup = False

    def get_register_data(self, key):
        if self.fail_lookup:
            raise RuntimeError("lookup")
        if self.script is not None:
            return self.script.pop(0)
        return self.data.get(key)

    async def async_pb_write(self, *args, **kwargs):
        self.writes.append((args, kwargs))
        result = self.write_result
        if isinstance(result, list):
            result = result.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def async_add_listener(self, callback, *args, **kwargs):
        return lambda: None


def _quiet(self):
    self._wrote = True


for _cls in (
    ModbusCoordinatorSensor,
    ModbusCoordinatorNumber,
    ModbusCoordinatorSelect,
    ModbusCoordinatorSwitch,
    ModbusCoordinatorButton,
    ModbusCoordinatorText,
    ModbusCoordinatorBinarySensor,
):
    _cls.async_write_ha_state = _quiet


def _row(**extra):
    config = {
        "name": "Power",
        "unique_id": "sg_power",
        "address": 10,
        "slave_id": 1,
        "data_type": "uint16",
        "input_type": "holding",
        "scan_interval": 30,
        "device_info": dict(DEVICE),
    }
    config.update(extra)
    return config


def _entry(data, coordinator):
    return SimpleNamespace(
        entry_id="entry-1",
        data=data,
        runtime_data=ModbusRuntimeData(coordinator=coordinator),
    )


def _added():
    calls = []

    def add(entities, config_subentry_id=None):
        calls.append((list(entities), config_subentry_id))

    return add, calls


async def _collect(payload):
    return payload


def test_sensor_values_and_setup():
    """Sensor state branches and setup, including the combined path."""

    async def run():
        expect(should_suppress_spurious_total_zero("total", 0, 4) is True, "zero")
        expect(should_suppress_spurious_total_zero("total", 1, 4) is False, "keep")
        expect(should_suppress_spurious_total_zero("measurement", 0, 4) is False, "cls")
        expect(should_suppress_spurious_total_zero("total", 0, None) is False, "none")
        expect(should_suppress_spurious_total_zero("total", "x", 4) is False, "bad new")
        expect(should_suppress_spurious_total_zero("total", 0, "x") is False, "bad old")

        coordinator = _Coordinator()
        string_row = _row(
            unique_id="sg_text",
            data_type="string",
            device_class="enum",
            state_class="measurement",
            unit_of_measurement="x",
            map={"1": "one"},
            precision=2,
            mm_group="pv",
            default_entity_id="Power",
            entity_category="diagnostic",
        )
        sensor = ModbusCoordinatorSensor(coordinator, string_row, dict(DEVICE))
        expect(sensor._attr_device_class is None, "string class")
        expect(sensor.should_poll is False, "poll")
        expect(sensor.available is True, "up")
        coordinator.hub = None
        expect(sensor.available is False, "down")
        coordinator.hub = SimpleNamespace(uses_core_units=True)

        coordinator.data = {
            "sg_text_10": {
                "raw_value": 1,
                "processed_value": 1,
                "numeric_value": 1,
            }
        }
        sensor._handle_coordinator_update()
        expect(sensor._attr_native_value == "1", "map state")
        coordinator.data["sg_text_10"] = {"raw_value": None, "processed_value": "one"}
        sensor._handle_coordinator_update()
        expect(sensor._attr_native_value == "one", "map text")

        sensor.is_string_sensor = True
        sensor._has_map_or_options = False
        sensor._handle_coordinator_update()
        expect(sensor._attr_native_value == "one", "string state")
        precise = ModbusCoordinatorSensor(
            coordinator,
            _row(unique_id="sg_precise", precision=2, state_class="measurement"),
            dict(DEVICE),
        )
        expect(precise._attr_suggested_display_precision == 2, "precision")

        flags = _row(unique_id="sg_flags", flags={"0": "alarm"})
        flag_sensor = ModbusCoordinatorSensor(coordinator, flags, dict(DEVICE))
        coordinator.data["sg_flags_10"] = {
            "raw_value": 1,
            "processed_value": 1,
            "numeric_value": 1,
        }
        flag_sensor._handle_coordinator_update()
        expect(flag_sensor._attr_native_value is not None, "flags")

        total = _row(unique_id="sg_total", state_class="total")
        total_sensor = ModbusCoordinatorSensor(coordinator, total, dict(DEVICE))
        total_sensor._attr_native_value = 5
        coordinator.data["sg_total_10"] = {
            "raw_value": 0,
            "processed_value": 0,
            "numeric_value": 0,
        }
        total_sensor._handle_coordinator_update()
        expect(total_sensor._attr_native_value is None, "suppressed")
        coordinator.data["sg_total_10"]["processed_value"] = 8
        total_sensor._handle_coordinator_update()
        expect(total_sensor._attr_native_value == 8, "accepted")
        coordinator.data["sg_total_10"]["processed_value"] = None
        total_sensor._handle_coordinator_update()
        expect(total_sensor._attr_native_value is None, "empty")
        coordinator.data.pop("sg_total_10")
        total_sensor._handle_coordinator_update()
        coordinator.fail_lookup = True
        total_sensor._handle_coordinator_update()
        expect(total_sensor._attr_native_value is None, "error")

        sensor.hass = SimpleNamespace()
        sensor.async_on_remove = lambda callback: None
        await sensor.async_added_to_hass()

        registry = _Registry()
        sensor_mod.entity_registry.async_get = lambda hass: registry
        grouped = ModbusCoordinatorSensor(
            coordinator, _row(mm_group="pv"), dict(DEVICE)
        )
        grouped.entity_id = "bare"
        registry.rows["sensor.bare"] = SimpleNamespace()
        await _handle_group_assignments(None, [grouped, SimpleNamespace()])
        expect(registry.updates, "group")
        registry.fail = True
        await _handle_group_assignments(None, [grouped])

        class _StandIn:
            def __init__(self, *args, **kwargs):
                self.args = args

        sensor_mod.CombinedPairTypeSensor = _StandIn
        sensor_mod.CombinedSumSensor = _StandIn
        sensor_mod.combination_type_for_entry = lambda hass, entry: "demo"
        sensor_mod.COMBINED_SENSOR_METRIC_SPECS = {
            "demo": {
                "pv": {"aggregation": "sum", "name": "PV", "unit_of_measurement": "W"},
                "skip": {"aggregation": "nope"},
            }
        }
        add, calls = _added()
        combined = _entry({CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE}, coordinator)
        await setup_sensor(None, combined, add)
        expect(len(calls) == 1, "combined")

        empty = _entry({"devices": []}, coordinator)

        async def no_sensors():
            return {"sensors": [], "calculated": []}

        coordinator._collect_all_registers = no_sensors
        await setup_sensor(None, empty, add)
        coordinator._collect_all_registers = None
        await setup_sensor(None, _entry({}, None), add)
        await setup_sensor(None, _entry({}, coordinator), add)

        imported = {}

        class _Calc:
            def __init__(self, **kwargs):
                if kwargs.get("config", {}).get("name") == "broken":
                    raise RuntimeError("calc")
                imported.update(kwargs)
                self._mm_group = None

        calculated = _calculated_module()

        calculated.ModbusCalculatedSensor = _Calc

        def _keepalive(coord, callback, platform, **_kwargs):
            callback([SimpleNamespace()])
            return 0

        import custom_components.modbus_manager.keepalive_entities as keepalive_entities

        original_keepalive = keepalive_entities.add_keepalive_entities
        keepalive_entities.add_keepalive_entities = _keepalive
        registry.fail = False
        registry.rows["sensor.sg_power"] = SimpleNamespace(config_entry_id="other")
        registry.rows["sensor.sg_calc"] = SimpleNamespace(config_entry_id="other")
        payload = {
            "sensors": [
                _row(),
                _row(unique_id="sg_sub", config_subentry_id="sub-1"),
                _row(unique_id="sg_missing", device_info=None),
                {"name": "boom", "device_info": "bad"},
            ],
            "calculated": [
                {
                    "name": "Sum",
                    "unique_id": "sg_calc",
                    "device_info": {"model": "sungrow"},
                    "slave_id": 1,
                    "config_subentry_id": "sub-1",
                },
                {
                    "name": "Prefixed",
                    "unique_id": "sg_pref",
                    "device_prefix": "sg",
                    "device_info": {},
                },
                {"name": "noprefix", "unique_id": "solo", "device_info": {}},
                {"name": "broken"},
            ],
        }
        coordinator._collect_all_registers = lambda: _collect(payload)
        hub = _entry(
            {"devices": [{"name": "a"}], "hub": {"host": "10.0.0.5", "port": 502}},
            coordinator,
        )
        add, calls = _added()
        await setup_sensor(SimpleNamespace(), hub, add)
        expect(imported.get("device_prefix") == "unknown", "calculated")
        await setup_sensor(
            None,
            _entry({"devices": "nope"}, coordinator),
            add,
        )
        expect(any(sub == "sub-1" for _, sub in calls), "subentry")

        async def explode():
            raise RuntimeError("setup")

        coordinator._collect_all_registers = explode
        await setup_sensor(None, hub, add)
        keepalive_entities.add_keepalive_entities = original_keepalive

    asyncio.run(run())


def test_binary_sensor_states_and_setup():
    """Binary sensor states and both setup paths."""

    async def run():
        coordinator = _Coordinator()
        alarm = _row(
            unique_id="sg_alarm",
            unit_of_measurement="x",
            device_class="problem",
            state_class="measurement",
            mm_group="alarms",
            map={"1": "on"},
            flags={"0": "bit"},
            options={"1": "yes"},
            swap="word",
        )
        alarm.pop("slave_id")
        entity = ModbusCoordinatorBinarySensor(coordinator, alarm, dict(DEVICE))
        expect(entity.is_on is None, "no data")
        coordinator.data = {"sg_alarm_10": {}}
        expect(entity.is_on is None, "no value")
        coordinator.data["sg_alarm_10"]["processed_value"] = True
        expect(entity.is_on is True, "bool")
        coordinator.data["sg_alarm_10"]["processed_value"] = 0
        expect(entity.is_on is False, "zero")
        coordinator.data["sg_alarm_10"]["processed_value"] = " on "
        expect(entity.is_on is True, "text")
        coordinator.data["sg_alarm_10"]["processed_value"] = object()
        expect(entity.is_on is None, "object")
        expect(entity.available is True, "up")
        coordinator.last_update_success = False
        expect(entity.available is False, "down")
        entity.hass = SimpleNamespace()
        entity.async_on_remove = lambda callback: callback()
        await entity.async_added_to_hass()
        entity._handle_coordinator_update()
        expect(entity._wrote is True, "write")

        class _StandIn:
            def __init__(self, *args, **kwargs):
                pass

        binary_sensor_mod.CombinedAvailabilityBinarySensor = _StandIn
        binary_sensor_mod.CombinedComputedBinarySensor = _StandIn
        binary_sensor_mod.combination_type_for_entry = lambda hass, entry: "demo"
        binary_sensor_mod.COMBINED_BINARY_METRIC_SPECS = {
            "demo": {"online": {"name": "Online"}}
        }
        add, calls = _added()
        await setup_binary(
            None,
            _entry({CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE}, coordinator),
            add,
        )
        expect(calls, "combined")
        await setup_binary(None, _entry({}, None), add)

        class _Calc:
            def __init__(self, *args, **kwargs):
                self._mm_group = None

        calculated = _calculated_module()

        calculated.ModbusCalculatedBinarySensor = _Calc
        payload = {
            "binary_sensors": [
                {"name": "calc", "state": "{{ x }}", "address": -1, "device_info": {}},
                {
                    "name": "prefixed",
                    "state": "{{ y }}",
                    "unique_id": "sg_bin_calc",
                    "device_prefix": "sg",
                    "device_info": {"model": "sungrow"},
                    "config_subentry_id": "sub-2",
                },
                _row(unique_id="sg_bin", config_subentry_id="sub-1"),
                {"name": "missing", "address": 1},
                {"name": "neither"},
                {"name": "boom", "address": 1, "device_info": "bad"},
            ]
        }
        coordinator._collect_all_registers = lambda: _collect(payload)
        add, calls = _added()
        await setup_binary(None, _entry({"devices": [{"name": "a"}]}, coordinator), add)
        expect(any(sub == "sub-1" for _, sub in calls), "subentry")
        coordinator._collect_all_registers = lambda: _collect({"binary_sensors": []})
        await setup_binary(None, _entry({"devices": []}, coordinator), add)
        coordinator._collect_all_registers = lambda: _collect(
            {"binary_sensors": [{"name": "orphan", "address": 1}]}
        )
        await setup_binary(None, _entry({"devices": "nope"}, coordinator), add)
        coordinator._collect_all_registers = lambda: _collect(
            {
                "binary_sensors": [
                    {"name": "missing", "address": 1},
                    {"name": "neither"},
                ]
            }
        )
        await setup_binary(None, _entry({"devices": []}, coordinator), add)
        coordinator.data = {"other": {}}
        expect(entity.is_on is None, "other key")

        async def explode():
            raise RuntimeError("setup")

        coordinator._collect_all_registers = explode
        await setup_binary(None, _entry({"devices": []}, coordinator), add)

    asyncio.run(run())


def _number(coordinator, **extra):
    return ModbusCoordinatorNumber(coordinator, _row(**extra), dict(DEVICE))


def test_number_values_writes_and_setup():
    """Number display, write verification, and setup."""

    async def run():
        coordinator = _Coordinator()
        number = _number(
            coordinator,
            min_value="bad",
            max_value={"nope": 1},
            mode="slider",
            precision=1,
            max_value_from_register={"register_unique_id": "SG_Limit", "fallback": "x"},
            min_value_from_register={"fallback": "y"},
            depends_on_register={"register_unique_id": "mode", "required_value": 1},
        )
        expect(number._attr_native_min_value == 0, "min default")
        expect(number.should_poll is False, "poll")
        expect(number.available is True, "open")
        coordinator.data = {"mode_0": {"processed_value": 0, "numeric_value": 0}}
        expect(number.available is False, "dependency")
        number._register_value_missing = True
        expect(number.available is False, "missing")
        number._register_value_missing = False
        coordinator.hub = None
        expect(number.available is False, "down")
        coordinator.hub = SimpleNamespace(uses_core_units=True)

        number._register_value_missing = True
        number._stale_before_ts = 10
        coordinator.data["sg_power_10"] = {
            "raw_value": 4,
            "processed_value": 4,
            "numeric_value": 4,
            "timestamp": 5,
        }
        number._handle_coordinator_update()
        expect(number._attr_native_value is None, "stale")
        coordinator.data["sg_power_10"]["timestamp"] = 11
        number._handle_coordinator_update()
        expect(number._attr_native_value == 4, "fresh")
        coordinator.data["sg_power_10"]["processed_value"] = "nope"
        number._handle_coordinator_update()
        expect(number._attr_native_value is None, "bad float")
        coordinator.data["sg_power_10"]["processed_value"] = None
        number._handle_coordinator_update()
        coordinator.data.pop("sg_power_10")
        number._register_value_missing = False
        number._handle_coordinator_update()
        coordinator.fail_lookup = True
        number._handle_coordinator_update()
        coordinator.fail_lookup = False

        coordinator.register_data = {
            "SG_Limit_9": {"processed_value": 50},
            "other": {"processed_value": "nope"},
        }
        number._max_value_from_register = "sg_limit"
        number._min_value_from_register = "sg_limit"
        number._handle_coordinator_update()
        expect(number._attr_native_max_value == 50, "dynamic max")
        coordinator.register_data = {"SG_Limit_9": {"processed_value": 0}}
        number._attr_native_max_value = 1
        number._fallback_max_value = 100
        number._handle_coordinator_update()
        expect(number._attr_native_max_value == 100, "fallback")
        expect(number._get_value_from_referenced_register("") is None, "empty")
        expect(number._get_value_from_referenced_register(3) is None, "type")
        expect(number._get_value_from_referenced_register({}) is None, "dict")
        coordinator.register_data = None
        expect(
            number._get_value_from_referenced_register(
                {"register_unique_id": "missing", "fallback": 2}
            )
            == 2,
            "none",
        )
        number.hass = None
        await asyncio.to_thread(number._mark_register_unavailable)
        expect(number._stale_before_ts is None, "no loop")
        number.hass = SimpleNamespace()
        number._mark_register_unavailable()
        expect(number._wrote is True, "marked")

        number.register_config = _row(scale=1, offset=0)
        coordinator.script = [
            {"timestamp": 1},
            {"timestamp": 2, "processed_value": 10},
        ]
        await number.async_set_native_value(10)
        expect(coordinator.writes, "wrote")

        coordinator.script = [{"timestamp": 1}, {"timestamp": 1}]
        try:
            await number.async_set_native_value(10)
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "unread")

        coordinator.script = [
            {"timestamp": 1},
            {"timestamp": 2, "processed_value": "x"},
        ]
        try:
            await number.async_set_native_value(10)
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "unreadable")

        coordinator.script = [
            {"timestamp": 1},
            {"timestamp": 2, "processed_value": 1},
        ]
        try:
            await number.async_set_native_value(10)
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "mismatch")

        number.register_config = _row(
            scale=1,
            keepalive={"mismatch_direction": "above", "group_id": "soc"},
        )
        coordinator.keepalive = SimpleNamespace(
            clamp_value=lambda config, value: (value, None),
            set_setpoint=lambda *args: None,
        )
        coordinator.script = [
            {"timestamp": 1},
            {"timestamp": 2, "processed_value": 4},
        ]
        await number.async_set_native_value(10)

        number.register_config = _row(
            multiplier=2,
            write_function_code=16,
            keepalive={"clamp_max_to_register": "soc"},
        )
        coordinator.keepalive = SimpleNamespace(
            clamp_value=lambda config, value: (5, "cap")
        )
        coordinator.script = [
            {"timestamp": 1},
            {"timestamp": 2, "processed_value": 5},
        ]
        await number.async_set_native_value(10)

        coordinator.keepalive = SimpleNamespace(
            clamp_value=lambda config, value: (None, "blocked")
        )
        try:
            await number.async_set_native_value(10)
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "clamped")

        coordinator.write_result = False
        coordinator.keepalive = None
        coordinator.script = None
        number.register_config = _row()
        try:
            await number.async_set_native_value(10)
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "failed")

        coordinator.write_result = RuntimeError("bus")
        try:
            await number.async_set_native_value(10)
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "exception")
        expect(number._display_values_match("a", 1) is False, "compare")
        number._scale = 0
        number._attr_native_step = "bad"
        expect(number._display_values_match(1, 1) is True, "close")

        add, calls = _added()
        await setup_number(
            None,
            _entry({CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE}, coordinator),
            add,
        )
        await setup_number(None, _entry({}, None), add)
        coordinator._collect_all_registers = lambda: _collect({"controls": []})
        await setup_number(None, _entry({"firmware_version": "1.0"}, coordinator), add)
        payload = {
            "controls": [
                _row(type="number", firmware_min_version="9.0.0"),
                _row(type="number", unique_id="sg_keep"),
                _row(type="number", unique_id="sg_sub", config_subentry_id="sub-1"),
                {"type": "number", "name": "missing"},
                {"type": "number", "name": "boom", "device_info": "bad"},
                {"type": "switch"},
            ]
        }
        coordinator._collect_all_registers = lambda: _collect(payload)
        add, calls = _added()
        await setup_number(
            None, _entry({"firmware_version": "1.0.0"}, coordinator), add
        )
        expect(any(sub == "sub-1" for _, sub in calls), "subentry")

        async def explode():
            raise RuntimeError("setup")

        coordinator._collect_all_registers = explode
        await setup_number(None, _entry({}, coordinator), add)

    asyncio.run(run())


def test_select_mapping_and_setup():
    """Select mapping, writes, and setup."""

    async def run():
        coordinator = _Coordinator()
        select = ModbusCoordinatorSelect(
            coordinator,
            _row(
                options={"1": "On", "2": "Off"},
                map={1: "On"},
                flags={"0": "bit"},
                depends_on_register={"register_unique_id": "mode", "required_value": 1},
            ),
            dict(DEVICE),
        )
        expect(select.should_poll is False, "poll")
        expect(select.available is True, "up")
        coordinator.hub = None
        expect(select.available is False, "down")
        coordinator.hub = SimpleNamespace(uses_core_units=True)
        expect(select._apply_value_mapping(None) is None, "none")
        expect(select._apply_value_mapping(1) == "On", "map")
        select._map = {"1": "On"}
        expect(select._apply_value_mapping(1) == "On", "string map")
        select._map = {9: "other"}
        select._flags = {}
        select._options = {1: "On"}
        expect(select._apply_value_mapping(1) == "On", "option")
        select._options = {"1": "On"}
        expect(select._apply_value_mapping(1) == "On", "option text")
        select._options = {"1": "On"}
        expect(select._apply_value_mapping(3) is None, "unknown")
        select._options = {}
        select._flags = {"0": "alarm"}
        expect(select._apply_value_mapping(1) == "alarm", "flag")
        expect(select._apply_value_mapping("text") is None, "text")
        select._map = None
        select._flags = {"x": "bad"}
        expect(select._apply_value_mapping(1) == 1, "map error")

        select._map = {"0x10": "Hex", "nope": "Bad"}
        expect(select._find_numeric_value_for_option("Hex") == 16, "hex")
        expect(select._find_numeric_value_for_option("Bad") is None, "bad key")
        select._map = {}
        select._flags = {"1": "Bit"}
        expect(select._find_numeric_value_for_option("Bit") == 2, "bit")
        select._flags = {}
        select._options = {"0xzz": "Broken", "2": "Two"}
        expect(select._find_numeric_value_for_option("Broken") is None, "option hex")
        expect(select._find_numeric_value_for_option("Two") == 2, "option")
        expect(select._find_numeric_value_for_option("Missing") is None, "missing")

        coordinator.data["sg_power_10"] = {"processed_value": 1}
        select._map = {1: "On"}
        select._handle_coordinator_update()
        expect(select._attr_current_option == "On", "current")
        select._map = {}
        select._options = {}
        select._flags = {}
        select._handle_coordinator_update()
        expect(select._attr_current_option is None, "unmapped")
        coordinator.data["sg_power_10"] = {"processed_value": None}
        select._handle_coordinator_update()
        coordinator.data.pop("sg_power_10")
        select._handle_coordinator_update()
        coordinator.fail_lookup = True
        select._handle_coordinator_update()
        coordinator.fail_lookup = False
        select.hass = SimpleNamespace()
        await select.async_added_to_hass()

        select._map = {1: "On"}
        select.register_config = _row(options={"1": "On"}, write_function_code=16)
        await select.async_select_option("On")
        expect(coordinator.writes, "wrote")
        try:
            await select.async_select_option("Missing")
            raised = False
        except ServiceValidationError:
            raised = True
        expect(raised, "invalid")
        coordinator.write_result = False
        try:
            await select.async_select_option("On")
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "failed")
        coordinator.write_result = RuntimeError("bus")
        try:
            await select.async_select_option("On")
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "exception")

        add, _calls = _added()
        await setup_select(
            None,
            _entry({CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE}, coordinator),
            add,
        )
        await setup_select(None, _entry({}, None), add)
        coordinator._collect_all_registers = lambda: _collect({"controls": []})
        await setup_select(None, _entry({"firmware_version": "1.0"}, coordinator), add)
        payload = {
            "controls": [
                _row(type="select", options={"1": "On"}),
                _row(
                    type="select",
                    unique_id="sg_sub",
                    options={"1": "On"},
                    config_subentry_id="sub-1",
                    firmware_min_version="9.0.0",
                ),
                {"type": "select", "name": "no-options", "device_info": dict(DEVICE)},
                {"type": "select", "name": "missing", "options": {"1": "On"}},
                {
                    "type": "select",
                    "name": "boom",
                    "options": {"1": "On"},
                    "device_info": "bad",
                },
            ]
        }
        coordinator._collect_all_registers = lambda: _collect(payload)
        add, calls = _added()
        await setup_select(
            None, _entry({"firmware_version": "1.0.0"}, coordinator), add
        )
        expect(calls, "created")

        async def explode():
            raise RuntimeError("setup")

        coordinator._collect_all_registers = explode
        await setup_select(None, _entry({}, coordinator), add)

    asyncio.run(run())


def _control(cls, coordinator, **extra):
    return cls(coordinator, _row(**extra))


def test_switch_button_and_text():
    """Switch, button, and text state plus writes."""

    async def run():
        coordinator = _Coordinator()
        switch_row = _row(
            map={"1": "on"},
            flags={"0": "bit"},
            options={"1": "yes"},
            depends_on_register={"register_unique_id": "mode", "required_value": 1},
        )
        switch_row.pop("slave_id")
        switch = ModbusCoordinatorSwitch(coordinator, switch_row)
        expect(switch.is_on is None, "empty")
        coordinator.data = {"other": {}}
        expect(switch.is_on is None, "other key")
        coordinator.data = {"sg_power_10": {}}
        expect(switch.is_on is None, "no value")
        coordinator.data["sg_power_10"]["processed_value"] = 1
        expect(switch.is_on is True, "on")
        coordinator.data["sg_power_10"]["processed_value"] = 0
        expect(switch.is_on is False, "off")
        coordinator.data["sg_power_10"]["processed_value"] = 5
        expect(switch.is_on is None, "unexpected")
        coordinator.data["sg_power_10"]["processed_value"] = "1"
        expect(switch.is_on is True, "string")
        coordinator.data["sg_power_10"]["processed_value"] = "0"
        expect(switch.is_on is False, "string off")
        coordinator.data["sg_power_10"]["processed_value"] = "5"
        expect(switch.is_on is None, "string other")
        coordinator.data["sg_power_10"]["processed_value"] = "nope"
        expect(switch.is_on is None, "bad string")
        coordinator.data["sg_power_10"]["processed_value"] = object()
        expect(switch.is_on is None, "object")
        switch._on_value = None
        coordinator.data["sg_power_10"]["processed_value"] = True
        expect(switch.is_on is True, "bool")
        coordinator.data["sg_power_10"]["processed_value"] = 2
        expect(switch.is_on is True, "numeric")
        coordinator.data["sg_power_10"]["processed_value"] = " on "
        expect(switch.is_on is True, "text")
        coordinator.data["sg_power_10"]["processed_value"] = object()
        expect(switch.is_on is None, "other")
        expect(switch.available is True, "up")
        coordinator.hub = None
        expect(switch.available is False, "down")
        coordinator.hub = SimpleNamespace(uses_core_units=True)
        coordinator.data["sg_power_10"]["numeric_value"] = 1
        switch._handle_coordinator_update()
        switch._attr_extra_state_attributes = None
        switch._handle_coordinator_update()
        switch.hass = SimpleNamespace()
        switch.async_on_remove = lambda callback: None
        await switch.async_added_to_hass()

        switch._register_config = _row(
            write_function_code=16, keepalive={"group_id": "g"}
        )
        coordinator.keepalive = SimpleNamespace(set_setpoint=lambda *args: None)
        await switch.async_turn_on()
        await switch.async_turn_off()
        coordinator.write_result = False
        try:
            await switch.async_turn_on()
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "switch failed")
        coordinator.write_result = RuntimeError("bus")
        try:
            await switch.async_turn_on()
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "switch exception")

        button_row = _row(
            unique_id="sg_button",
            map={"1": "go"},
            flags={"0": "bit"},
            options={"1": "go"},
            button_press_duration=0,
        )
        button_row.pop("slave_id")
        button = ModbusCoordinatorButton(coordinator, button_row)
        expect(button.available is True, "button up")
        coordinator.last_update_success = False
        expect(button.available is False, "button down")
        coordinator.last_update_success = True
        coordinator.write_result = True
        button._register_config = _row(write_function_code=16)
        await button.async_press()
        button._button_press_duration = 0.01
        real_sleep = asyncio.sleep

        async def _fast(_seconds):
            return None

        asyncio.sleep = _fast
        coordinator.write_result = [True, True]
        try:
            await button.async_press()
            coordinator.write_result = [True, False]
            try:
                await button.async_press()
                raised = False
            except HomeAssistantError:
                raised = True
            expect(raised, "reset failed")
            coordinator.write_result = [False]
            try:
                await button.async_press()
                raised = False
            except HomeAssistantError:
                raised = True
            expect(raised, "press failed")
        finally:
            asyncio.sleep = real_sleep
        button._input_type = "input"
        try:
            await button.async_press()
            raised = False
        except ServiceValidationError:
            raised = True
        expect(raised, "read only")
        button._input_type = "holding"
        coordinator.write_result = RuntimeError("bus")
        try:
            await button.async_press()
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "button exception")
        coordinator.write_result = True
        coordinator.data["sg_button_10"] = {
            "raw_value": 1,
            "processed_value": 1,
            "numeric_value": 1,
        }
        button._handle_coordinator_update()
        button._attr_extra_state_attributes = None
        button._handle_coordinator_update()
        button.hass = SimpleNamespace()
        button.async_on_remove = lambda callback: None
        await button.async_added_to_hass()

        coordinator.data = {"other": {}}
        text = _control(
            ModbusCoordinatorText,
            coordinator,
            min_length=1,
            max_length=8,
            pattern=".*",
            mode="text",
            map={"1": "a"},
            flags={"0": "b"},
            options={"1": "c"},
        )
        text_row = text._register_config
        text_row.pop("slave_id", None)
        expect(text.native_value is None, "empty")
        coordinator.data["sg_power_10"] = {"processed_value": None}
        expect(text.native_value is None, "none")
        coordinator.data["sg_power_10"]["processed_value"] = "hi"
        expect(text.native_value == "hi", "text")
        coordinator.data["sg_power_10"]["processed_value"] = 3
        expect(text.native_value == "3", "number")
        expect(text.available is True, "text up")
        text._register_config = _row(write_function_code=16, data_type="string")
        await text.async_set_value("hi")
        coordinator.write_result = False
        try:
            await text.async_set_value("hi")
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "text failed")

        def _encode(*_args, **_kwargs):
            raise ValueError("bad")

        import custom_components.modbus_manager.modbus_utils as modbus_utils

        original = modbus_utils.encode_register_write_value
        modbus_utils.encode_register_write_value = _encode
        try:
            await text.async_set_value("hi")
            raised = False
        except ServiceValidationError:
            raised = True
        finally:
            modbus_utils.encode_register_write_value = original
        expect(raised, "invalid value")
        coordinator.write_result = RuntimeError("bus")
        try:
            await text.async_set_value("hi")
            raised = False
        except HomeAssistantError:
            raised = True
        expect(raised, "text exception")
        text._input_type = "input"
        try:
            await text.async_set_value("hi")
            raised = False
        except ServiceValidationError:
            raised = True
        expect(raised, "read only")
        coordinator.data["sg_power_10"]["numeric_value"] = 1
        text._handle_coordinator_update()
        text._attr_extra_state_attributes = None
        text._handle_coordinator_update()
        text.hass = SimpleNamespace()
        text.async_on_remove = lambda callback: None
        await text.async_added_to_hass()

        import custom_components.modbus_manager.keepalive_entities as keepalive_entities

        original_keepalive = keepalive_entities.add_keepalive_entities

        def _keepalive(coord, callback, platform, **_kwargs):
            callback([])
            return 0

        keepalive_entities.add_keepalive_entities = _keepalive
        add, _calls = _added()
        for setup in (setup_switch, setup_button, setup_text):
            await setup(
                None,
                _entry({CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE}, coordinator),
                add,
            )
            await setup(None, _entry({}, None), add)
        coordinator._collect_all_registers = lambda: _collect({"controls": []})
        await setup_switch(None, _entry({}, coordinator), add)
        await setup_button(None, _entry({}, coordinator), add)
        await setup_text(None, _entry({}, coordinator), add)
        payload = {
            "controls": [
                _row(type="switch"),
                _row(type="switch", unique_id="sg_sub", config_subentry_id="sub-1"),
                {"type": "switch", "name": "missing"},
                _row(type="button", config_subentry_id="sub-1"),
                {"type": "button", "name": "missing"},
                _row(type="text", config_subentry_id="sub-1"),
                {"type": "text", "name": "hex", "encoding": "hex"},
                {"type": "text", "name": "missing"},
            ]
        }
        coordinator._collect_all_registers = lambda: _collect(payload)
        add, calls = _added()
        await setup_switch(None, _entry({}, coordinator), add)
        await setup_button(None, _entry({}, coordinator), add)
        await setup_text(None, _entry({}, coordinator), add)
        expect(any(sub == "sub-1" for _, sub in calls), "subentry")

        def _keepalive_present(coord, callback, platform, **_kwargs):
            return 1

        keepalive_entities.add_keepalive_entities = _keepalive_present
        coordinator._collect_all_registers = lambda: _collect({"controls": []})
        await setup_switch(None, _entry({}, coordinator), add)
        keepalive_entities.add_keepalive_entities = original_keepalive

    asyncio.run(run())
