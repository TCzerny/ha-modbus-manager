"""Tests for scan-group scheduling in the coordinator."""

from __future__ import annotations

import asyncio
import types
import unittest
from datetime import timedelta
from unittest import mock

from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.modbus_manager import coordinator as coordinator_module
from custom_components.modbus_manager.const import (
    DEFAULT_SCAN_GROUP_SECONDS,
    SCAN_GROUP_FAST,
    SCAN_GROUP_SLOW,
)
from custom_components.modbus_manager.coordinator import ModbusCoordinator
from custom_components.modbus_manager.scan_groups import seconds_until_next_due


def _bind_scan_scheduler(fake: types.SimpleNamespace) -> None:
    """Attach coordinator scheduling helpers to a lightweight fake."""
    fake._due_scan_groups = types.MethodType(ModbusCoordinator._due_scan_groups, fake)
    fake._reschedule_for_next_due = types.MethodType(
        ModbusCoordinator._reschedule_for_next_due, fake
    )
    fake._update_coordinator_interval = types.MethodType(
        ModbusCoordinator._update_coordinator_interval, fake
    )
    fake._refresh_scan_group_seconds = types.MethodType(
        ModbusCoordinator._refresh_scan_group_seconds, fake
    )


def due_registers(now, last_update_time, registers_by_group, seconds=None):
    """Run the scheduler against a fake coordinator at monotonic time ``now``."""
    fake = types.SimpleNamespace(
        _cached_registers_by_scan_group=registers_by_group,
        _last_update_time=last_update_time,
        _scan_group_seconds=seconds or dict(DEFAULT_SCAN_GROUP_SECONDS),
    )
    _bind_scan_scheduler(fake)
    loop = mock.Mock()
    loop.time.return_value = now
    with mock.patch.object(
        coordinator_module.asyncio, "get_running_loop", return_value=loop
    ):
        return ModbusCoordinator._get_registers_due_for_update(fake)


class ScanIntervalScheduleTest(unittest.TestCase):
    def setUp(self):
        self.fast = {"unique_id": "fast", "scan_group": SCAN_GROUP_FAST}
        self.slow = {"unique_id": "slow", "scan_group": SCAN_GROUP_SLOW}
        self.groups = {SCAN_GROUP_FAST: [self.fast], SCAN_GROUP_SLOW: [self.slow]}
        self.seconds = {SCAN_GROUP_FAST: 30, SCAN_GROUP_SLOW: 3600, "medium": 30}

    def test_every_group_is_read_on_first_refresh(self):
        due = due_registers(120.0, {}, self.groups, self.seconds)
        self.assertEqual(due, [self.fast, self.slow])

    def test_groups_wait_for_their_interval_after_first_read(self):
        last = {SCAN_GROUP_FAST: 120.0, SCAN_GROUP_SLOW: 120.0}
        self.assertEqual(
            due_registers(150.0, last, self.groups, self.seconds), [self.fast]
        )
        self.assertEqual(
            due_registers(3720.0, last, self.groups, self.seconds),
            [self.fast, self.slow],
        )

    def test_startup_interval_is_the_soonest_configured_group(self):
        wait = seconds_until_next_due(
            last_update_time={},
            scan_group_seconds=dict(DEFAULT_SCAN_GROUP_SECONDS),
            populated_groups=(),
            now=0.0,
        )
        self.assertEqual(wait, DEFAULT_SCAN_GROUP_SECONDS[SCAN_GROUP_FAST])
        self.assertEqual(DEFAULT_SCAN_GROUP_SECONDS[SCAN_GROUP_FAST], 10)
        self.assertEqual(DEFAULT_SCAN_GROUP_SECONDS["medium"], 30)
        self.assertEqual(DEFAULT_SCAN_GROUP_SECONDS[SCAN_GROUP_SLOW], 600)
        self.assertNotEqual(wait, 5)

    def test_slow_only_hub_does_not_read_on_a_five_second_tick(self):
        slow = {"unique_id": "slow", "scan_group": SCAN_GROUP_SLOW}
        groups = {SCAN_GROUP_SLOW: [slow]}
        seconds = dict(DEFAULT_SCAN_GROUP_SECONDS)
        last = {SCAN_GROUP_SLOW: 100.0}
        self.assertEqual(due_registers(105.0, last, groups, seconds), [])
        fake = types.SimpleNamespace(
            _cached_registers_by_scan_group=groups,
            _last_update_time=last,
            _scan_group_seconds=seconds,
            update_interval=timedelta(seconds=5),
        )
        _bind_scan_scheduler(fake)
        loop = mock.Mock()
        loop.time.return_value = 105.0
        with mock.patch.object(
            coordinator_module.asyncio, "get_running_loop", return_value=loop
        ):
            ModbusCoordinator._reschedule_for_next_due(fake)
        self.assertEqual(fake.update_interval, timedelta(seconds=595))

    def test_empty_cache_does_not_fall_back_to_five_seconds(self):
        fake = types.SimpleNamespace(
            _cached_registers_by_scan_group={},
            _last_update_time={},
            _scan_group_seconds=dict(DEFAULT_SCAN_GROUP_SECONDS),
            update_interval=timedelta(seconds=5),
        )
        _bind_scan_scheduler(fake)
        loop = mock.Mock()
        loop.time.return_value = 50.0
        with mock.patch.object(
            coordinator_module.asyncio, "get_running_loop", return_value=loop
        ):
            ModbusCoordinator._reschedule_for_next_due(fake)
        self.assertEqual(fake.update_interval, timedelta(seconds=10))

    def test_failed_update_adopts_the_next_due_group(self):
        slow = {"unique_id": "slow", "scan_group": SCAN_GROUP_SLOW}
        fake = types.SimpleNamespace(
            _is_unloading=False,
            hub=object(),
            _next_connect_attempt=10_000.0,
            _connect_retry_interval=60.0,
            _connect_failure_logged=True,
            _cached_registers_by_scan_group={SCAN_GROUP_SLOW: [slow]},
            _last_update_time={SCAN_GROUP_SLOW: 1_000.0},
            _scan_group_seconds=dict(DEFAULT_SCAN_GROUP_SECONDS),
            update_interval=timedelta(seconds=5),
            entry=types.SimpleNamespace(data={}, options=None),
            performance_monitor=mock.Mock(),
            register_data={},
        )
        _bind_scan_scheduler(fake)

        async def _ensure_cache() -> None:
            return None

        fake._ensure_register_interval_cache = _ensure_cache
        loop = mock.Mock()
        loop.time.return_value = 1_005.0
        read_register_range = mock.Mock()
        fake._read_register_range = read_register_range

        async def run():
            with (
                mock.patch.object(
                    coordinator_module, "hub_is_connected", return_value=False
                ),
                mock.patch.object(
                    coordinator_module.asyncio, "get_running_loop", return_value=loop
                ),
            ):
                with self.assertRaises(UpdateFailed):
                    await ModbusCoordinator._async_update_data(fake)

        asyncio.run(run())
        read_register_range.assert_not_called()
        self.assertEqual(fake.update_interval, timedelta(seconds=595))


if __name__ == "__main__":
    unittest.main()
