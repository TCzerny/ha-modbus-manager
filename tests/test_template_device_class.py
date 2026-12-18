"""Template rows use a device class wherever one fits."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import yaml

from custom_components.modbus_manager.binary_sensor import ModbusCoordinatorBinarySensor
from custom_components.modbus_manager.sensor import ModbusCoordinatorSensor

TEMPLATE_DIR = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "modbus_manager"
    / "device_templates"
)

UNIT_CLASS = {
    "W": "power",
    "kW": "power",
    "Wh": "energy",
    "kWh": "energy",
    "V": "voltage",
    "A": "current",
    "°C": "temperature",
    "°F": "temperature",
    "Hz": "frequency",
    "VA": "apparent_power",
    "var": "reactive_power",
    "varh": "reactive_energy",
    "L/min": "volume_flow_rate",
    "m³/h": "volume_flow_rate",
}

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


class _Coordinator:
    def __init__(self):
        self.data = {}
        self.register_data = {}
        self.last_update_success = True
        self.entry = SimpleNamespace(data={"slave_id": 1})
        self.hub = SimpleNamespace(uses_core_units=True)
        self.keepalive = None

    def get_register_data(self, key):
        return self.data.get(key)

    def async_add_listener(self, callback, *args, **kwargs):
        return lambda: None


def _walk(obj, section=""):
    if isinstance(obj, dict):
        if "unique_id" in obj:
            yield section, obj
        for key, value in obj.items():
            yield from _walk(value, key if isinstance(value, list) else section)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk(item, section)


def _class_of(row):
    device_class = row.get("device_class")
    if device_class in (None, "", "None"):
        return None
    return device_class


def _is_mapped(row):
    return bool(
        row.get("data_type") == "string"
        or row.get("map")
        or row.get("options")
        or row.get("flags")
    )


def _is_binary(row, section):
    kind = row.get("type") or section
    return kind in ("binary_sensor", "binary_sensors") or section == "binary_sensors"


def _is_battery_percent(row):
    if row.get("unit_of_measurement") != "%":
        return False
    blob = f"{row.get('unique_id', '')} {row.get('name', '')}".lower()
    if "efficiency" in blob or "imbalance" in blob:
        return False
    return any(token in blob for token in ("soc", "soh", "battery"))


def _rows():
    found = []
    for path in sorted(TEMPLATE_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for section, row in _walk(data):
            found.append((path.name, section, row))
    return found


def test_template_rows_use_fitting_device_classes():
    """Watt, energy, voltage, current, temperature, hertz, and battery percent."""
    listed = []
    checked = 0
    for filename, section, row in _rows():
        unique_id = row.get("unique_id")
        expect(
            isinstance(unique_id, str) and unique_id, f"{filename} missing unique_id"
        )
        if _is_mapped(row) or _is_binary(row, section):
            continue
        device_class = _class_of(row)
        unit = row.get("unit_of_measurement")
        if device_class == "energy_storage":
            expect(
                unit in ("Wh", "kWh"),
                f"{filename} {unique_id} energy_storage unit {unit}",
            )
            checked += 1
            continue
        if _is_battery_percent(row):
            expect(
                device_class == "battery",
                f"{filename} {unique_id} battery percent class {device_class}",
            )
            checked += 1
            continue
        wanted = UNIT_CLASS.get(unit)
        if wanted:
            expect(
                device_class == wanted,
                f"{filename} {unique_id} {unit} class {device_class} != {wanted}",
            )
            checked += 1
            continue
        if unit and device_class is None:
            listed.append(f"{filename}:{unique_id}:{unit}")
    expect(checked > 0, "no classified rows")
    expect(listed, "expected rows with a unit and no fitting class")
    # Rows whose unit has no Home Assistant class stay listed here.
    expect(
        "kostal_smart_energy_meter.yaml:apparent_energy_import:VAh" in listed,
        listed,
    )
    expect(
        "sungrow_sbr_battery.yaml:battery_1_voltage_imbalance_percentage:%" in listed,
        listed,
    )


def test_string_and_mapped_sensors_have_no_numeric_class():
    """String and mapped sensors stay without a numeric device class."""
    coordinator = _Coordinator()
    checked = 0
    for filename, section, row in _rows():
        if _is_binary(row, section) or not _is_mapped(row):
            continue
        if (row.get("type") or section) in ("number", "controls", "select", "switch"):
            continue
        config = dict(row)
        config.setdefault("address", 1)
        config.setdefault("name", row.get("unique_id", "mapped"))
        sensor = ModbusCoordinatorSensor(coordinator, config, dict(DEVICE))
        expect(
            sensor._attr_device_class is None,
            f"{filename} {row.get('unique_id')} kept {sensor._attr_device_class}",
        )
        expect(
            sensor._attr_unique_id == row["unique_id"],
            f"{filename} unique_id {sensor._attr_unique_id}",
        )
        checked += 1
    expect(checked > 0, "no mapped sensors")

    string_row = {
        "name": "Text",
        "unique_id": "sg_text",
        "address": 10,
        "data_type": "string",
        "device_class": "enum",
        "unit_of_measurement": "x",
        "state_class": "measurement",
    }
    sensor = ModbusCoordinatorSensor(coordinator, string_row, dict(DEVICE))
    expect(sensor._attr_device_class is None, "string class")
    expect(sensor._attr_unique_id == "sg_text", sensor._attr_unique_id)


def test_binary_sensor_sets_device_class_from_template():
    """binary_sensor.py sets the template device class on the entity."""
    coordinator = _Coordinator()
    entity = ModbusCoordinatorBinarySensor(
        coordinator,
        {
            "name": "Alarm",
            "unique_id": "sg_alarm",
            "address": 10,
            "device_class": "problem",
        },
        dict(DEVICE),
    )
    expect(entity._attr_device_class == "problem", entity._attr_device_class)
    expect(entity._attr_unique_id == "sg_alarm", entity._attr_unique_id)

    bare = ModbusCoordinatorBinarySensor(
        coordinator,
        {
            "name": "Mixer closed",
            "unique_id": "hkr1_mischer_heizkreis_zu_a9",
            "address": 33288,
            "device_class": None,
        },
        dict(DEVICE),
    )
    expect(bare._attr_device_class is None, bare._attr_device_class)
