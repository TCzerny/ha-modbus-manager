"""Unit tests for Discussion #118 template category catalog."""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path


def _load_catalog():
    root = Path(__file__).resolve().parents[1] / "custom_components" / "modbus_manager"
    pkg = types.ModuleType("modbus_manager")
    pkg.__path__ = [str(root)]
    sys.modules.setdefault("modbus_manager", pkg)
    from modbus_manager.template_catalog import (  # type: ignore
        DEVICE_CATEGORY_BATTERY,
        DEVICE_CATEGORY_EV_CHARGER,
        DEVICE_CATEGORY_INVERTER,
        DEVICE_CATEGORY_OTHER,
        present_categories,
        template_device_category,
        template_picker_label,
        templates_by_manufacturer,
        templates_in_category,
    )

    return (
        DEVICE_CATEGORY_BATTERY,
        DEVICE_CATEGORY_EV_CHARGER,
        DEVICE_CATEGORY_INVERTER,
        DEVICE_CATEGORY_OTHER,
        present_categories,
        template_device_category,
        template_picker_label,
        templates_by_manufacturer,
        templates_in_category,
    )


(
    DEVICE_CATEGORY_BATTERY,
    DEVICE_CATEGORY_EV_CHARGER,
    DEVICE_CATEGORY_INVERTER,
    DEVICE_CATEGORY_OTHER,
    present_categories,
    template_device_category,
    template_picker_label,
    templates_by_manufacturer,
    templates_in_category,
) = _load_catalog()


class TemplateCatalogTests(unittest.TestCase):
    def test_type_maps_to_category(self) -> None:
        self.assertEqual(
            template_device_category({"type": "PV_Hybrid_Inverter"}),
            DEVICE_CATEGORY_INVERTER,
        )
        self.assertEqual(
            template_device_category({"type": "battery"}),
            DEVICE_CATEGORY_BATTERY,
        )
        self.assertEqual(
            template_device_category({"type": "ev_charger"}),
            DEVICE_CATEGORY_EV_CHARGER,
        )
        self.assertEqual(
            template_device_category({"type": "mystery"}),
            DEVICE_CATEGORY_OTHER,
        )

    def test_picker_label_skips_duplicate_manufacturer(self) -> None:
        self.assertEqual(
            template_picker_label(
                {
                    "manufacturer": "Sungrow",
                    "model": "SHx Series Dynamic",
                    "display_name": "Sungrow SH Series Inverter",
                },
                "sungrow_shx_dynamic",
            ),
            "Sungrow — SHx Series Dynamic",
        )
        self.assertEqual(
            template_picker_label(
                {
                    "manufacturer": "Sungrow",
                    "model": "Sungrow SH Series Inverter",
                },
                "sungrow_shx_dynamic",
            ),
            "Sungrow SH Series Inverter",
        )

    def test_category_filters_and_future_manufacturer_group(self) -> None:
        templates = {
            "sungrow_shx_dynamic": {
                "type": "PV_Hybrid_Inverter",
                "manufacturer": "Sungrow",
                "model": "SHx Series Dynamic",
            },
            "sungrow_sg_dynamic": {
                "type": "PV_Inverter",
                "manufacturer": "Sungrow",
                "model": "SG Series Dynamic",
            },
            "sungrow_sbr_battery": {
                "type": "battery",
                "manufacturer": "Sungrow",
                "model": "SBR",
            },
        }
        self.assertEqual(
            present_categories(templates),
            [DEVICE_CATEGORY_INVERTER, DEVICE_CATEGORY_BATTERY],
        )
        inverters = templates_in_category(templates, DEVICE_CATEGORY_INVERTER)
        self.assertEqual(
            list(inverters.keys()),
            ["sungrow_sg_dynamic", "sungrow_shx_dynamic"],
        )
        grouped = templates_by_manufacturer(templates, DEVICE_CATEGORY_INVERTER)
        self.assertEqual(list(grouped.keys()), ["Sungrow"])
        self.assertEqual(len(grouped["Sungrow"]), 2)


if __name__ == "__main__":
    unittest.main()
