"""Template name→stem lookup stays off the event loop."""

from __future__ import annotations

import asyncio
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path


def _install_ha_stubs() -> None:
    if "homeassistant" in sys.modules and hasattr(
        sys.modules["homeassistant"], "const"
    ):
        return

    def _mod(name: str) -> types.ModuleType:
        module = sys.modules.get(name) or types.ModuleType(name)
        sys.modules[name] = module
        return module

    ha = _mod("homeassistant")
    const = _mod("homeassistant.const")
    const.Platform = types.SimpleNamespace(
        SENSOR="sensor",
        NUMBER="number",
        SWITCH="switch",
        SELECT="select",
        BUTTON="button",
        BINARY_SENSOR="binary_sensor",
        TEXT="text",
    )
    ha.const = const
    core = _mod("homeassistant.core")
    core.HomeAssistant = type("HomeAssistant", (), {})
    _mod("homeassistant.util")
    util_async = _mod("homeassistant.util.async_")
    util_async.run_callback_threadsafe = lambda *args, **kwargs: None
    entries = _mod("homeassistant.config_entries")
    entries.ConfigEntry = type("ConfigEntry", (), {})
    _mod("homeassistant.helpers")
    device_registry = _mod("homeassistant.helpers.device_registry")
    device_registry.DeviceRegistry = type("DeviceRegistry", (), {})
    device_registry.DeviceEntry = type("DeviceEntry", (), {})
    entity_registry = _mod("homeassistant.helpers.entity_registry")
    entity_registry.EntityRegistry = type("EntityRegistry", (), {})
    entity_registry.RegistryEntry = type("RegistryEntry", (), {})
    _mod("homeassistant.components")
    modbus = _mod("homeassistant.components.modbus")
    modbus_const = _mod("homeassistant.components.modbus.const")
    modbus_const.CALL_TYPE_REGISTER_HOLDING = "holding"
    modbus_const.CALL_TYPE_REGISTER_INPUT = "input"
    modbus_const.CALL_TYPE_WRITE_REGISTERS = "write_registers"
    modbus_const.CALL_TYPE_WRITE_REGISTER = "write_register"
    modbus.const = modbus_const


def _load_template_loader():
    _install_ha_stubs()
    root = Path(__file__).resolve().parents[1] / "custom_components" / "modbus_manager"
    pkg = sys.modules.get("modbus_manager") or types.ModuleType("modbus_manager")
    pkg.__path__ = [str(root)]
    sys.modules["modbus_manager"] = pkg
    from modbus_manager import template_loader  # type: ignore

    return template_loader


template_loader = _load_template_loader()


class TemplateStemCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        template_loader._invalidate_cache()

    def tearDown(self) -> None:
        template_loader._invalidate_cache()

    def test_resolve_reads_cache_without_listing_files(self) -> None:
        listed: list[str] = []

        def _listdir(path: str) -> list[str]:
            listed.append(path)
            raise AssertionError("resolve_template_key listed a directory")

        original = template_loader.os.listdir
        template_loader.os.listdir = _listdir
        try:
            self.assertEqual(
                template_loader.resolve_template_key("__generic_device__"),
                "__generic_device__",
            )
            template_loader._template_name_to_stem[
                "Sungrow SH Series Inverter"
            ] = "sungrow_shx_dynamic"
            self.assertEqual(
                template_loader.resolve_template_key("Sungrow SH Series Inverter"),
                "sungrow_shx_dynamic",
            )
        finally:
            template_loader.os.listdir = original
        self.assertEqual(listed, [])

    def test_directory_scan_maps_yaml_name_to_file_stem(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sungrow_shx_dynamic.yaml"
            path.write_text("name: Sungrow SH Series Inverter\n", encoding="utf-8")
            template_loader._scan_template_directory_for_name_stems(tmp)
        self.assertEqual(
            template_loader.resolve_template_key("Sungrow SH Series Inverter"),
            "sungrow_shx_dynamic",
        )

    def test_setup_scan_runs_off_the_calling_thread(self) -> None:
        caller = threading.get_ident()
        seen: list[int] = []

        def _scan(custom_dir: str | None) -> None:
            seen.append(threading.get_ident())

        original = template_loader._scan_template_name_stems
        template_loader._scan_template_name_stems = _scan
        try:
            asyncio.run(template_loader.async_ensure_template_name_stems(None))
        finally:
            template_loader._scan_template_name_stems = original
        self.assertEqual(len(seen), 1)
        self.assertNotEqual(seen[0], caller)
