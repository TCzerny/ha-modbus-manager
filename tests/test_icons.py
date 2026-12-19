"""Static entity icons live in icons.json, keyed by translation_key."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from types import SimpleNamespace

import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "modbus_manager"
TEMPLATES = COMPONENT / "device_templates"
ICONS = json.loads((COMPONENT / "icons.json").read_text(encoding="utf-8"))
SECTIONS = {
    "sensors": "sensor",
    "binary_sensors": "binary_sensor",
    "calculated": "sensor",
    "calculated_sensors": "sensor",
    "controls": None,
}
PLATFORM_FILES = (
    "sensor.py",
    "binary_sensor.py",
    "number.py",
    "switch.py",
    "select.py",
    "button.py",
    "text.py",
    "keepalive_entities.py",
)


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _platform(section: str, row: dict) -> str:
    if section == "controls":
        return str(row.get("type") or "").strip()
    return SECTIONS[section]


def _walk(obj: object, section: str | None = None):
    if isinstance(obj, dict):
        if obj.get("unique_id") and (obj.get("icon") or obj.get("icon_template")):
            yield section, obj
        for key, value in obj.items():
            next_section = key if key in SECTIONS else section
            yield from _walk(value, next_section)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk(item, section)


def _default_icon(platform: str, key: str) -> str | None:
    row = ICONS.get("entity", {}).get(platform, {}).get(key)
    if not isinstance(row, dict):
        return None
    icon = row.get("default")
    return str(icon) if icon else None


def test_template_icons_have_icons_json_entries() -> None:
    missing: list[str] = []
    mismatched: list[str] = []
    for path in sorted(TEMPLATES.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for section, row in _walk(data):
            if section not in SECTIONS:
                missing.append(f"{path.name} unknown section {section}")
                continue
            key = str(row.get("translation_key") or "").strip()
            platform = _platform(section, row)
            icon = str(row.get("icon") or "").strip()
            if not key:
                missing.append(f"{path.name} {row.get('unique_id')} has no key")
                continue
            default = _default_icon(platform, key)
            if default is None:
                missing.append(f"{path.name} {platform}.{key}")
                continue
            if icon and icon != default:
                mismatched.append(f"{path.name} {platform}.{key}: {icon} != {default}")
            if row.get("icon_template") and not icon:
                missing.append(
                    f"{path.name} {platform}.{key} icon_template without icon"
                )
    expect(not missing, missing)
    expect(not mismatched, mismatched)


def test_keepalive_icons_are_in_icons_json() -> None:
    expect(
        _default_icon("switch", "keepalive_battery_control") == "mdi:repeat",
        "keepalive switch",
    )
    expect(
        _default_icon("sensor", "keepalive_battery_control_status")
        == "mdi:repeat-variant",
        "keepalive status",
    )


def test_platforms_do_not_set_static_icons() -> None:
    leftover: list[str] = []
    for name in PLATFORM_FILES:
        tree = ast.parse((COMPONENT / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if (
                        isinstance(target, ast.Attribute)
                        and target.attr == "_attr_icon"
                    ):
                        leftover.append(f"{name}:{node.lineno}")
            if isinstance(node, ast.AnnAssign) and isinstance(
                node.target, ast.Attribute
            ):
                if node.target.attr == "_attr_icon":
                    leftover.append(f"{name}:{node.lineno}")
    expect(not leftover, leftover)
    calculated = (COMPONENT / "calculated.py").read_text(encoding="utf-8")
    expect(
        'self._attr_icon = config.get("icon")' not in calculated, "calculated static"
    )
    expect("self._attr_icon = self._static_icon" in calculated, "unkeyed fallback")


def test_icons_json_is_loaded_before_entities_on_the_loop() -> None:
    import asyncio
    from unittest.mock import patch

    from custom_components.modbus_manager.device_utils import (
        apply_template_icon,
        async_load_icons_json_keys,
        reset_icons_json_keys_cache,
    )

    source = (COMPONENT / "__init__.py").read_text(encoding="utf-8")
    expect("await async_load_icons_json_keys(hass)" in source, "setup preload")
    for name in PLATFORM_FILES:
        if name == "keepalive_entities.py":
            continue
        text = (COMPONENT / name).read_text(encoding="utf-8")
        expect("await async_load_icons_json_keys(hass)" in text, name)

    reset_icons_json_keys_cache()

    async def run() -> None:
        raised = False
        try:
            apply_template_icon(
                SimpleNamespace(),
                {"translation_key": "charging_power", "icon": "mdi:ev-station"},
                "sensor",
            )
        except RuntimeError as err:
            raised = "async_load_icons_json_keys" in str(err)
        expect(raised, "loop without preload")

        calls: list[object] = []

        async def executor(func, *args):
            calls.append(func)
            return func(*args)

        hass = SimpleNamespace(async_add_executor_job=executor)
        await async_load_icons_json_keys(hass)
        expect(len(calls) == 1, calls)
        await async_load_icons_json_keys(hass)
        expect(len(calls) == 1, "cached")

        keyed = SimpleNamespace()
        with patch.object(
            Path, "read_text", side_effect=AssertionError("icons.json read on the loop")
        ):
            apply_template_icon(
                keyed,
                {"translation_key": "charging_power", "icon": "mdi:ev-station"},
                "sensor",
            )
        expect("_attr_icon" not in vars(keyed), vars(keyed))

    asyncio.run(run())
    reset_icons_json_keys_cache()


def test_apply_template_icon_uses_icons_json_for_known_keys() -> None:
    from custom_components.modbus_manager.device_utils import apply_template_icon

    keyed = SimpleNamespace()
    apply_template_icon(
        keyed,
        {"translation_key": "charging_power", "icon": "mdi:ev-station"},
        "sensor",
    )
    expect("_attr_icon" not in vars(keyed), vars(keyed))

    generic = SimpleNamespace()
    apply_template_icon(
        generic,
        {"translation_key": "user_custom_icon", "icon": "mdi:flash"},
        "sensor",
    )
    expect(generic._attr_icon == "mdi:flash", generic._attr_icon)

    plain = SimpleNamespace()
    apply_template_icon(plain, {"icon": "mdi:gauge"}, "sensor")
    expect(plain._attr_icon == "mdi:gauge", plain._attr_icon)

    empty = SimpleNamespace()
    empty._attr_icon = "mdi:flash"
    apply_template_icon(empty, {}, "sensor")
    expect("_attr_icon" not in vars(empty), vars(empty))
