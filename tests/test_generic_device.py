"""Unit tests for generic-device register normalization."""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path


def _ha_runtime_available() -> bool:
    """True when the real Home Assistant package is importable (devcontainer / HA pytest)."""
    import importlib.util

    return importlib.util.find_spec("homeassistant.components.http.auth") is not None


def _install_ha_stubs() -> None:
    """Allow importing MM modules without a Home Assistant install."""
    if _ha_runtime_available():
        return
    if "homeassistant" in sys.modules:
        return

    def _mod(name: str) -> types.ModuleType:
        module = types.ModuleType(name)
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
    _mod("homeassistant.core")
    _mod("homeassistant.components")
    modbus = _mod("homeassistant.components.modbus")
    modbus_const = _mod("homeassistant.components.modbus.const")
    modbus_const.CALL_TYPE_REGISTER_HOLDING = "holding"
    modbus_const.CALL_TYPE_REGISTER_INPUT = "input"
    modbus_const.CALL_TYPE_WRITE_REGISTERS = "write_registers"
    modbus.const = modbus_const
    http = _mod("homeassistant.components.http")
    http_auth = _mod("homeassistant.components.http.auth")
    http_auth.async_sign_path = lambda _hass, path: path
    http.auth = http_auth
    components.http = http


def _load_generic_device():
    if _ha_runtime_available():
        from custom_components.modbus_manager.generic_device import (
            GenericRegisterError,
            normalize_generic_register,
            normalize_generic_registers,
            parse_value_map,
            template_from_generic_device,
        )

        return (
            GenericRegisterError,
            normalize_generic_register,
            normalize_generic_registers,
            parse_value_map,
            template_from_generic_device,
        )

    _install_ha_stubs()
    root = Path(__file__).resolve().parents[1] / "custom_components" / "modbus_manager"
    pkg = types.ModuleType("modbus_manager")
    pkg.__path__ = [str(root)]
    sys.modules.setdefault("modbus_manager", pkg)
    from modbus_manager.generic_device import (  # type: ignore
        GenericRegisterError,
        normalize_generic_register,
        normalize_generic_registers,
        parse_value_map,
        template_from_generic_device,
    )

    return (
        GenericRegisterError,
        normalize_generic_register,
        normalize_generic_registers,
        parse_value_map,
        template_from_generic_device,
    )


(
    GenericRegisterError,
    normalize_generic_register,
    normalize_generic_registers,
    parse_value_map,
    template_from_generic_device,
) = _load_generic_device()


class GenericDeviceNormalizeTests(unittest.TestCase):
    def test_register_field_is_yaml_address(self) -> None:
        """register is an alias for address (no protocol-minus-one offset)."""
        row = normalize_generic_register(
            {
                "unique_id": "total_dc_power",
                "name": "Total DC power",
                "register": 5016,
                "entity_type": "sensor",
                "input_type": "input",
                "data_type": "uint32",
            }
        )
        self.assertEqual(row["address"], 5016)
        self.assertEqual(row["count"], 2)
        self.assertEqual(row["unique_id"], "total_dc_power")

    def test_rejects_coil_and_hex_on_number(self) -> None:
        with self.assertRaises(GenericRegisterError):
            normalize_generic_register(
                {
                    "unique_id": "coil_a",
                    "name": "Coil",
                    "register": 1,
                    "input_type": "coil",
                }
            )
        with self.assertRaises(GenericRegisterError):
            normalize_generic_register(
                {
                    "unique_id": "limit",
                    "name": "Limit",
                    "register": 91,
                    "entity_type": "number",
                    "encoding": "hex",
                }
            )

    def test_duplicate_unique_id(self) -> None:
        row = {
            "unique_id": "power",
            "name": "Power",
            "register": 10,
        }
        with self.assertRaises(GenericRegisterError):
            normalize_generic_registers([row, dict(row, name="Other")])

    def test_template_buckets_sensor(self) -> None:
        template = template_from_generic_device(
            {
                "generic_registers": [
                    {
                        "unique_id": "power",
                        "name": "Power",
                        "register": 10,
                        "entity_type": "sensor",
                    }
                ]
            }
        )
        self.assertEqual(len(template["sensors"]), 1)
        self.assertEqual(template["sensors"][0]["type"], "sensor")
        self.assertEqual(template["controls"], [])

    def test_select_options_and_switch_payloads(self) -> None:
        self.assertEqual(parse_value_map("0: Off\n1: On"), {0: "Off", 1: "On"})
        select = normalize_generic_register(
            {
                "unique_id": "mode",
                "name": "Mode",
                "register": 13049,
                "entity_type": "select",
                "options_text": "0: Self-consumption\n2: External EMS",
            }
        )
        self.assertEqual(select["type"], "select")
        self.assertEqual(select["options"][2], "External EMS")
        switch = normalize_generic_register(
            {
                "unique_id": "enable",
                "name": "Enable",
                "register": 20,
                "entity_type": "switch",
                "write_value": 170,
                "write_value_off": 85,
            }
        )
        self.assertEqual(switch["write_value"], 170)
        self.assertEqual(switch["write_value_off"], 85)
        stop = normalize_generic_register(
            {
                "unique_id": "stop_charge",
                "name": "Stop",
                "register": 95,
                "entity_type": "button",
                "write_value": 2,
            }
        )
        self.assertNotIn("button_press_value", stop)
        self.assertEqual(stop["write_value"], 2)
        start = normalize_generic_register(
            {
                "unique_id": "start_charge",
                "name": "Start",
                "register": 95,
                "entity_type": "button",
                "button_press_value": 0,
            }
        )
        self.assertEqual(start["button_press_value"], 0)


if __name__ == "__main__":
    unittest.main()
