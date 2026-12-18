"""Button press payload is button_press_value, otherwise 1."""

from __future__ import annotations

import unittest

from custom_components.modbus_manager.button import button_write_value


class ButtonWriteValueTests(unittest.TestCase):
    def test_press_value_wins_including_zero(self) -> None:
        self.assertEqual(
            button_write_value({"button_press_value": 0, "write_value": 2}), 0
        )

    def test_write_value_is_ignored(self) -> None:
        self.assertEqual(button_write_value({"write_value": 2}), 1)

    def test_default_is_one(self) -> None:
        self.assertEqual(button_write_value({}), 1)


if __name__ == "__main__":
    unittest.main()
