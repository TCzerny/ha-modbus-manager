"""Shared pytest fixtures. Tests may read icons.json off the Home Assistant loop."""

from __future__ import annotations

import sys

import pytest


@pytest.fixture(autouse=True)
def _preload_icons_json_keys() -> None:
    """Keep entity constructors off a file read during tests.

    Import only when the integration module is already loaded. Some tests
    install Home Assistant stubs and must not pull in the real package.
    """
    module = sys.modules.get("custom_components.modbus_manager.device_utils")
    if module is None:
        module = sys.modules.get("modbus_manager.device_utils")
    if module is not None:
        module.load_icons_json_keys()
