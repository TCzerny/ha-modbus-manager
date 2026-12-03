"""Each platform sets PARALLEL_UPDATES. No device is required."""

from __future__ import annotations

import importlib

from custom_components.modbus_manager.const import PLATFORMS


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def test_platform_parallel_updates_is_int() -> None:
    """Every forwarded platform exposes an int. Current I/O uses the coordinator lock, so the value is 0."""
    expect(len(PLATFORMS) > 0, "no platforms")
    for platform in PLATFORMS:
        module = importlib.import_module(
            f"custom_components.modbus_manager.{platform.value}"
        )
        value = getattr(module, "PARALLEL_UPDATES", None)
        expect(type(value) is int, f"{platform.value} PARALLEL_UPDATES is {value!r}")
        expect(value == 0, f"{platform.value} still uses the coordinator lock")
