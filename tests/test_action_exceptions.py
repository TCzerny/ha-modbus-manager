"""Action failures raise translated exceptions. No device is required."""

from __future__ import annotations

import asyncio
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant import config_entries, loader
from homeassistant.bootstrap import (
    async_load_base_functionality,
    async_process_ha_core_config,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.modbus_manager import async_setup_services
from custom_components.modbus_manager.button import ModbusCoordinatorButton
from custom_components.modbus_manager.const import (
    DOMAIN,
    SERVICE_EXPORT_GENERIC_DEVICE,
    SERVICE_READ_DEVICE_IDENTIFICATION,
)
from custom_components.modbus_manager.keepalive import FloorSetting, GroupState
from custom_components.modbus_manager.keepalive_entities import (
    KeepaliveFloorNumber,
    KeepaliveGroupSwitch,
)
from custom_components.modbus_manager.select import ModbusCoordinatorSelect
from custom_components.modbus_manager.switch import ModbusCoordinatorSwitch
from custom_components.modbus_manager.text import ModbusCoordinatorText

DEVICE_INFO = {
    "identifiers": {("modbus_manager", "hub")},
    "name": "Hub",
    "manufacturer": "Test",
    "model": "Test",
}


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _key(err: HomeAssistantError) -> str:
    return err.translation_key or ""


async def _hass() -> HomeAssistant:
    config_dir = tempfile.mkdtemp()
    hass = HomeAssistant(config_dir)
    core = {
        "latitude": 52.5,
        "longitude": 13.4,
        "elevation": 30,
        "unit_system": "metric",
        "name": "Home",
        "time_zone": "Europe/Berlin",
        "internal_url": "http://127.0.0.1:8123",
        "currency": "EUR",
        "country": "DE",
    }
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {"homeassistant": core})
    await loader.async_get_custom_components(hass)
    expect(await async_load_base_functionality(hass))
    await async_process_ha_core_config(hass, core)
    await hass.async_start()
    await async_setup_services(hass)
    return hass


def _coordinator() -> SimpleNamespace:
    return SimpleNamespace(
        entry=SimpleNamespace(data={"slave_id": 1}),
        async_pb_write=AsyncMock(return_value=False),
    )


def _register(**extra: object) -> dict:
    data = {
        "name": "Limit",
        "unique_id": "limit",
        "address": 1,
        "device_info": DEVICE_INFO,
        "input_type": "holding",
    }
    data.update(extra)
    return data


async def _service_bad_input_raises_validation_error() -> None:
    """Missing fields and unknown targets are validation errors."""
    hass = await _hass()
    try:
        with pytest.raises(ServiceValidationError) as missing:
            await hass.services.async_call(
                DOMAIN, "add_entity_prefix", {}, blocking=True
            )
        expect(_key(missing.value) == "missing_field", _key(missing.value))

        with pytest.raises(ServiceValidationError) as unknown:
            await hass.services.async_call(
                DOMAIN, SERVICE_EXPORT_GENERIC_DEVICE, {}, blocking=True
            )
        expect(_key(unknown.value) == "unknown_device", _key(unknown.value))

        with pytest.raises(ServiceValidationError) as invalid:
            await hass.services.async_call(
                DOMAIN,
                SERVICE_READ_DEVICE_IDENTIFICATION,
                {"connection_type": "nope"},
                blocking=True,
            )
        expect(_key(invalid.value) == "invalid_parameters", _key(invalid.value))

        with pytest.raises(ServiceValidationError) as empty:
            await hass.services.async_call(
                DOMAIN, "performance_monitor", {}, blocking=True
            )
        expect(_key(empty.value) == "no_entries", _key(empty.value))
    finally:
        await hass.async_stop()


async def _entity_writes_raise_translated_errors() -> None:
    """A failed write is a device error. A bad option or a read-only row is input."""
    coordinator = _coordinator()
    switch = ModbusCoordinatorSwitch(coordinator, _register())
    with pytest.raises(HomeAssistantError) as failed:
        await switch.async_turn_on()
    expect(_key(failed.value) == "write_failed", _key(failed.value))

    select = ModbusCoordinatorSelect(
        coordinator, _register(options={"1": "On"}), DEVICE_INFO
    )
    with pytest.raises(ServiceValidationError) as option:
        await select.async_select_option("Missing")
    expect(_key(option.value) == "invalid_option", _key(option.value))

    button = ModbusCoordinatorButton(coordinator, _register(input_type="input"))
    with pytest.raises(ServiceValidationError) as read_only:
        await button.async_press()
    expect(_key(read_only.value) == "read_only", _key(read_only.value))

    text = ModbusCoordinatorText(coordinator, _register(input_type="input"))
    with pytest.raises(ServiceValidationError) as text_read_only:
        await text.async_set_value("abc")
    expect(_key(text_read_only.value) == "read_only", _key(text_read_only.value))

    group = GroupState(
        group_id="group",
        name="Group",
        interval=15,
        min_write_spacing_ms=0,
        max_failures=1,
    )
    manager = Mock()
    manager.groups = {}
    keepalive = KeepaliveGroupSwitch(manager, group)
    with pytest.raises(ServiceValidationError) as missing_group:
        await keepalive.async_turn_on()
    expect(
        _key(missing_group.value) == "keepalive_group_missing",
        _key(missing_group.value),
    )

    manager.set_floor = Mock(return_value=None)
    setting = FloorSetting("floor", "Floor", min=5, max=100, step=1, default=5)
    floor = KeepaliveFloorNumber(manager, group, setting)
    with pytest.raises(ServiceValidationError) as invalid_floor:
        await floor.async_set_native_value(float("nan"))
    expect(
        _key(invalid_floor.value) == "keepalive_floor_invalid",
        _key(invalid_floor.value),
    )
    expect(not manager.set_floor.called, "invalid value reached the manager")
    with pytest.raises(ServiceValidationError) as missing_floor:
        await floor.async_set_native_value(12)
    expect(
        _key(missing_floor.value) == "keepalive_floor_missing",
        _key(missing_floor.value),
    )


def test_action_exceptions() -> None:
    """Run both checks on one event loop. The container has no pytest-asyncio."""
    asyncio.run(_service_bad_input_raises_validation_error())
    asyncio.run(_entity_writes_raise_translated_errors())
