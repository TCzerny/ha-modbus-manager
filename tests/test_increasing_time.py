"""increasing_time poll-to-poll credit. No device."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from custom_components.modbus_manager.calculated import (
    apply_increasing_time,
    register_read_kind,
    register_row_for_unique_id,
    restored_increasing_time,
)


def expect(ok: object, detail: object = "") -> None:
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _t(minutes: float) -> datetime:
    return datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc) + timedelta(
        minutes=minutes
    )


def test_baseline_read_adds_no_hours() -> None:
    hours, value, at = apply_increasing_time(0.0, None, None, 1.0, _t(0))
    expect(hours == 0.0 and value == 1.0 and at == _t(0))


def test_flat_read_moves_clock_only() -> None:
    hours, value, at = apply_increasing_time(0.0, 1.0, _t(0), 1.0, _t(10))
    expect(hours == 0.0 and value == 1.0 and at == _t(10))


def test_rise_credits_time_since_last_read() -> None:
    hours, value, at = apply_increasing_time(0.0, 1.0, _t(0), 1.1, _t(10))
    expect(abs(hours - 10 / 60) < 1e-9)
    expect(value == 1.1 and at == _t(10))
    # Flat poll, then rise: only the last interval counts.
    hours, value, at = apply_increasing_time(hours, value, at, 1.1, _t(20))
    expect(hours == 10 / 60 and value == 1.1)
    hours, value, at = apply_increasing_time(hours, value, at, 1.2, _t(30))
    expect(abs(hours - 20 / 60) < 1e-9 and value == 1.2)


def test_rise_after_many_flat_reads_credits_one_interval() -> None:
    hours, value, at = apply_increasing_time(0.0, 0.5, _t(0), 0.5, _t(10))
    hours, value, at = apply_increasing_time(hours, value, at, 0.5, _t(20))
    hours, value, at = apply_increasing_time(hours, value, at, 0.6, _t(30))
    expect(abs(hours - 10 / 60) < 1e-9)


def test_counter_drop_resets() -> None:
    hours, value, _at = apply_increasing_time(4.0, 8.0, _t(0), 0.0, _t(600))
    expect(hours == 0.0 and value == 0.0)


def test_register_row_matches_unique_id() -> None:
    row = {
        "processed_value": 1.2,
        "timestamp": 10.0,
        "register_config": {"unique_id": "SG_daily_pv_generation"},
    }
    found = register_row_for_unique_id(
        {"SG_daily_pv_generation_13001": row, "other": {"timestamp": 1}},
        "SG_daily_pv_generation",
    )
    expect(found is row)
    expect(register_row_for_unique_id({}, "SG_daily_pv_generation") is None)


def test_same_register_stamp_is_not_a_new_read() -> None:
    expect(register_read_kind(10.0, 10.0, True) == "unchanged")
    expect(register_read_kind(None, None, False) == "unchanged")


def test_first_stamp_in_process_is_baseline() -> None:
    expect(register_read_kind(None, 10.0, False) == "baseline")


def test_later_stamp_is_a_sample() -> None:
    expect(register_read_kind(10.0, 610.0, True) == "sample")


def test_old_ratio_not_restored() -> None:
    hours, value, at = restored_increasing_time("161.54", {})
    expect((hours, value, at) == (0.0, None, None))
