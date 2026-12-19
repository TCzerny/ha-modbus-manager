"""Add a device to a loaded hub without reloading the config entry."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_components.modbus_manager.button import async_setup_entry as setup_button
from custom_components.modbus_manager.const import (
    CONF_ENTRY_TYPE,
    ENTRY_TYPE_COMBINED_DEVICE,
)
from custom_components.modbus_manager.dynamic_devices import (
    async_attach_added_device,
    clear_platform_adders,
    entity_unique_id,
    remember_platform_adder,
    take_new_entities,
)
from custom_components.modbus_manager.keepalive_entities import add_keepalive_entities
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData


def expect(ok: object, detail: object = "") -> None:
    """Fail the test without a bare assert (bandit)."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _entry(data, coordinator):
    return SimpleNamespace(
        entry_id="entry-1",
        data=data,
        runtime_data=ModbusRuntimeData(coordinator=coordinator),
    )


class _Coordinator:
    def __init__(self) -> None:
        self.device_config = {}
        self._is_unloading = False
        self.invalidated = 0
        self.poll_invalidated = 0
        self.refreshed = 0
        self.collected = 0

    def invalidate_cache(self) -> None:
        self.invalidated += 1

    def invalidate_poll_cache(self) -> None:
        self.poll_invalidated += 1

    async def _collect_all_registers(self):
        self.collected += 1
        return {"controls": []}

    async def async_request_refresh(self) -> None:
        self.refreshed += 1


def test_unique_id_helpers_and_missing_runtime() -> None:
    expect(entity_unique_id(SimpleNamespace(unique_id="a")) == "a", "unique")
    expect(
        entity_unique_id(SimpleNamespace(unique_id=None, _attr_unique_id="b")) == "b",
        "attr",
    )
    expect(entity_unique_id(SimpleNamespace()) == "", "empty")

    bare = SimpleNamespace(entry_id="x", data={}, runtime_data=None)
    remember_platform_adder(bare, "sensor", lambda entities: None)
    kept = [SimpleNamespace(unique_id="keep")]
    expect(take_new_entities(bare, "sensor", kept, False) is kept, "no runtime")
    clear_platform_adders(bare)


def test_take_new_entities_keeps_existing_ids() -> None:
    coordinator = _Coordinator()
    entry = _entry({"devices": []}, coordinator)
    first = [SimpleNamespace(unique_id="one"), SimpleNamespace(unique_id="two")]
    expect(
        [item.unique_id for item in take_new_entities(entry, "sensor", first, False)]
        == ["one", "two"],
        "first setup",
    )
    later = [
        SimpleNamespace(unique_id="one"),
        SimpleNamespace(unique_id="three"),
        SimpleNamespace(),
    ]
    fresh = take_new_entities(entry, "sensor", later, True)
    expect([item.unique_id for item in fresh] == ["three"], fresh)
    expect("one" in entry.runtime_data.added_unique_ids["sensor"], "kept")
    expect("two" in entry.runtime_data.added_unique_ids["sensor"], "kept two")


def test_keepalive_only_missing_skips_known_groups() -> None:
    class Group:
        def __init__(self, group_id, subentry=None):
            self.group_id = group_id
            self.group_key = "custom"
            self.name = group_id
            self.config_subentry_id = subentry
            self.device_info = None

    class Manager:
        def __init__(self) -> None:
            self.groups = {"g1": Group("g1"), "g2": Group("g2", "sub-1")}

        def add_listener(self, group_id, callback):
            return lambda: None

        def is_active(self, group_id):
            return False

        def status(self, group_id):
            return {"state": "off"}

    coordinator = SimpleNamespace(keepalive=Manager())
    entry = _entry({"devices": []}, coordinator)
    added: list = []

    def add(entities, config_subentry_id=None):
        added.append([entity.unique_id for entity in entities])

    expect(
        add_keepalive_entities(
            coordinator, add, "switch", entry=entry, only_missing=False
        )
        == 2,
        "first",
    )
    added.clear()
    expect(
        add_keepalive_entities(
            coordinator, add, "switch", entry=entry, only_missing=True
        )
        == 0,
        "known",
    )
    expect(added == [], added)
    coordinator.keepalive.groups["g3"] = Group("g3")
    expect(
        add_keepalive_entities(
            coordinator, add, "switch", entry=entry, only_missing=True
        )
        == 1,
        "new group",
    )
    expect(added == [["g3"]], added)


def test_button_setup_adds_only_missing_entities() -> None:
    async def run() -> None:
        class Coord(_Coordinator):
            def __init__(self) -> None:
                super().__init__()
                self.entry = SimpleNamespace(entry_id="entry-1", data={}, options={})
                self.rows = [
                    {
                        "type": "button",
                        "name": "Start",
                        "unique_id": "btn_one",
                        "address": 1,
                        "device_info": {
                            "identifiers": {("modbus_manager", "hub")},
                            "name": "Hub",
                        },
                    }
                ]

            async def _collect_all_registers(self):
                return {"controls": list(self.rows)}

        coordinator = Coord()
        entry = _entry({"devices": [{"prefix": "hub"}]}, coordinator)
        calls: list = []

        def add(entities, config_subentry_id=None):
            calls.append([entity.unique_id for entity in entities])

        await setup_button(SimpleNamespace(), entry, add)
        expect(calls == [["btn_one"]], calls)
        expect("button" in entry.runtime_data.platform_adders, "adder stored")
        coordinator.rows.append(
            {
                "type": "button",
                "name": "Stop",
                "unique_id": "btn_two",
                "address": 2,
                "device_info": {
                    "identifiers": {("modbus_manager", "hub")},
                    "name": "Hub",
                },
            }
        )
        calls.clear()
        await setup_button(SimpleNamespace(), entry, add, only_missing=True)
        expect(calls == [["btn_two"]], calls)

    asyncio.run(run())


def test_attach_skips_unloaded_combined_and_unloading() -> None:
    async def run() -> None:
        hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_get_entry=lambda _entry_id: None)
        )
        combined = _entry({CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE}, _Coordinator())
        await async_attach_added_device(hass, combined)

        unloaded = SimpleNamespace(
            entry_id="entry-2",
            data={"devices": []},
            runtime_data=None,
        )
        await async_attach_added_device(hass, unloaded)

        coordinator = _Coordinator()
        coordinator._is_unloading = True
        unloading = _entry({"devices": []}, coordinator)
        await async_attach_added_device(hass, unloading)
        expect(coordinator.invalidated == 0, "unloading")

        empty = _entry({"devices": []}, None)
        empty.runtime_data = ModbusRuntimeData(coordinator=None)
        await async_attach_added_device(hass, empty)

    asyncio.run(run())


def test_attach_adds_entities_without_reload() -> None:
    async def run() -> None:
        coordinator = _Coordinator()
        entry = _entry(
            {"devices": [{"prefix": "meter"}], "host": "10.0.0.1"}, coordinator
        )
        seen: list[str] = []

        def adder(entities, config_subentry_id=None):
            return None

        remember_platform_adder(entry, "sensor", adder)
        hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_get_entry=lambda _entry_id: None)
        )

        async def fake_setup(hass, current, async_add_entities, only_missing=False):
            seen.append(f"sensor:{only_missing}")
            expect(async_add_entities is adder, "stored adder")

        with (
            patch(
                "custom_components.modbus_manager.dynamic_devices.async_register_entry_devices",
                new=AsyncMock(),
            ) as register,
            patch(
                "custom_components.modbus_manager.sensor.async_setup_entry",
                new=fake_setup,
            ),
            patch(
                "custom_components.modbus_manager._normalize_binary_sensor_entity_ids",
                new=AsyncMock(),
            ) as normalize,
        ):
            await async_attach_added_device(hass, entry)

        expect(register.await_count == 1, "device registered")
        expect(coordinator.invalidated == 1, "cache")
        expect(coordinator.collected == 1, "collect")
        expect(coordinator.poll_invalidated == 1, "poll")
        expect(coordinator.refreshed == 1, "refresh")
        expect(seen == ["sensor:True"], seen)
        expect(normalize.await_count == 1, "binary ids")
        expect(coordinator.device_config["devices"][0]["prefix"] == "meter", "config")

        async def boom() -> None:
            raise RuntimeError("refresh")

        coordinator.async_request_refresh = boom
        with (
            patch(
                "custom_components.modbus_manager.dynamic_devices.async_register_entry_devices",
                new=AsyncMock(),
            ),
            patch(
                "custom_components.modbus_manager.sensor.async_setup_entry",
                new=fake_setup,
            ),
            patch(
                "custom_components.modbus_manager._normalize_binary_sensor_entity_ids",
                new=AsyncMock(),
            ),
        ):
            await async_attach_added_device(hass, entry)

        clear_platform_adders(entry)
        expect(entry.runtime_data.platform_adders == {}, "cleared")
        expect(entry.runtime_data.added_unique_ids == {}, "ids cleared")

        no_refresh = _Coordinator()
        no_refresh.async_request_refresh = None
        quiet = _entry({"devices": []}, no_refresh)
        with (
            patch(
                "custom_components.modbus_manager.dynamic_devices.async_register_entry_devices",
                new=AsyncMock(),
            ),
            patch(
                "custom_components.modbus_manager._normalize_binary_sensor_entity_ids",
                new=AsyncMock(),
            ),
        ):
            await async_attach_added_device(hass, quiet)
        expect(no_refresh.collected == 1, "no refresh method")

    asyncio.run(run())
