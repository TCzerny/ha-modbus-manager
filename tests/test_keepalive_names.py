"""Name and icon of the keepalive group switch and status sensor."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import yaml

from custom_components.modbus_manager.coordinator import ModbusCoordinator
from custom_components.modbus_manager.keepalive import KeepaliveManager
from custom_components.modbus_manager.keepalive_entities import (
    KeepaliveGroupStatusSensor,
    KeepaliveGroupSwitch,
)

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "modbus_manager"
TRANSLATIONS = {
    path.stem: json.loads(path.read_text(encoding="utf-8"))["entity"]
    for path in (COMPONENT / "translations").glob("*.json")
}


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _entities(template_groups: dict, group_key: str) -> dict:
    """Entities of one group, registered the way the coordinator does it."""
    groups: dict = {}
    ModbusCoordinator._attach_keepalive_group(
        SimpleNamespace(),
        {"unique_id": "inv_limit", "keepalive": {"group": group_key}},
        template_groups,
        "inv",
        {"identifiers": {("modbus_manager", "inv")}, "name": "inv"},
        None,
        groups,
    )
    manager = KeepaliveManager(SimpleNamespace())
    manager.register_groups(groups)
    (group,) = manager.groups.values()
    return {
        "switch": KeepaliveGroupSwitch(manager, group),
        "sensor": KeepaliveGroupStatusSensor(manager, group),
    }


def test_shipped_groups_use_existing_translations() -> None:
    checked = 0
    for path in sorted((COMPONENT / "device_templates").glob("*.yaml")):
        template = yaml.safe_load(path.read_text(encoding="utf-8"))
        groups = template.get("keepalive_groups") or {}
        for group_key in groups:
            for platform, entity in _entities(groups, group_key).items():
                key = getattr(entity, "_attr_translation_key", None)
                expect("_attr_name" not in vars(entity), f"{path.name} {platform}")
                expect("_attr_icon" not in vars(entity), f"{path.name} {platform}")
                for language, rows in TRANSLATIONS.items():
                    name = rows.get(platform, {}).get(key, {}).get("name")
                    expect(name, f"{path.name} {language} {platform}.{key}")
                checked += 1
    expect(checked, "no shipped template has a keepalive group")


def test_custom_group_keeps_its_yaml_name() -> None:
    groups = {
        "own_group": {
            "name": "My heater",
            "interval": 15,
            "min_write_spacing_ms": 0,
            "max_failures": 3,
        }
    }
    entities = _entities(groups, "own_group")
    switch, sensor = entities["switch"], entities["sensor"]
    expect(switch._attr_name == "My heater", switch._attr_name)
    expect(sensor._attr_name == "My heater status", sensor._attr_name)
    expect(switch._attr_icon == "mdi:repeat", switch._attr_icon)
    expect(sensor._attr_icon == "mdi:repeat-variant", sensor._attr_icon)
    expect(switch.unique_id == "inv_own_group_keepalive", switch.unique_id)
    expect(sensor.unique_id == "inv_own_group_keepalive_status", sensor.unique_id)
