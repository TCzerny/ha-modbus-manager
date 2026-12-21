"""Repeated no-response repairs. One failed read does not raise."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

from custom_components.modbus_manager.const import DOMAIN
from custom_components.modbus_manager.repairs import (
    REPEATED_NO_RESPONSE_COUNT,
    RangeFailureTracker,
    failure_keeps_last_value,
    range_entity_names,
    range_is_always_poll_only,
    range_issue_id,
    range_scan_group,
    result_keeps_last_value,
)


def expect(ok: object, detail: object = "") -> None:
    """Fail the test without a bare assert (bandit)."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _range():
    return SimpleNamespace(
        start_address=13057,
        end_address=13058,
        registers=[
            {
                "unique_id": "SH_max_soc",
                "slave_id": 1,
                "input_type": "holding",
                "scan_group": "medium",
            }
        ],
    )


def test_range_helpers() -> None:
    span = _range()
    expect(
        range_issue_id("abc", span) == "repeated_no_response_abc_1_holding_13057_13058",
        "issue id",
    )
    expect(range_scan_group(span) == "medium", "group")
    expect(range_entity_names(span) == "SH_max_soc", "names")
    empty = SimpleNamespace(start_address=1, end_address=1, registers=[])
    expect(range_scan_group(empty) == "medium", "default group")
    expect(range_entity_names(empty) == "unknown", "unknown names")
    named = SimpleNamespace(
        start_address=2,
        end_address=2,
        registers=[{"name": "Power"}],
    )
    expect(range_entity_names(named) == "Power", "name fallback")
    expect(
        range_issue_id("abc", empty) == "repeated_no_response_abc_1_holding_1_1",
        "empty registers",
    )
    blank = SimpleNamespace(
        start_address=3,
        end_address=3,
        registers=[{"scan_group": ""}],
    )
    expect(range_scan_group(blank) == "medium", "blank group")
    expect(failure_keeps_last_value(RuntimeError("timeout")) is False, "timeout")
    coded = RuntimeError("device")
    coded.exception_code = 4
    expect(failure_keeps_last_value(coded), "exception code 4")
    named = type("ServerDeviceFailureError", (Exception,), {})("0x04")
    expect(failure_keeps_last_value(named), "tmodbus 0x04")
    bad = RuntimeError("bad")
    bad.exception_code = "nope"
    expect(failure_keeps_last_value(bad) is False, "bad code")
    expect(result_keeps_last_value(None) is False, "no result")
    expect(
        result_keeps_last_value(SimpleNamespace(exception_code=4)),
        "pdu 0x04",
    )
    expect(
        result_keeps_last_value(SimpleNamespace(exception_code=2)) is False,
        "other pdu",
    )


def test_repair_after_repeated_failures_and_clears_on_success() -> None:
    tracker = RangeFailureTracker()
    entry = SimpleNamespace(entry_id="hub-1", data={}, options={})
    span = _range()
    created: list[str] = []
    deleted: list[str] = []

    def create(*_args, **kwargs):
        created.append(kwargs.get("translation_key") or _args[2])

    def delete(_hass, _domain, issue_id):
        deleted.append(issue_id)

    with (
        patch(
            "custom_components.modbus_manager.repairs.ir.async_create_issue",
            side_effect=create,
        ),
        patch(
            "custom_components.modbus_manager.repairs.ir.async_delete_issue",
            side_effect=delete,
        ),
    ):
        tracker.note(
            None,
            entry,
            span,
            success=False,
            hub_connected=False,
            unloading=False,
        )
        tracker.note(
            None,
            entry,
            span,
            success=False,
            hub_connected=True,
            unloading=True,
        )
        expect(created == [], "disconnect and unload stay quiet")
        for _ in range(REPEATED_NO_RESPONSE_COUNT - 1):
            tracker.note(
                None,
                entry,
                span,
                success=False,
                hub_connected=True,
                unloading=False,
            )
        expect(created == [], "below threshold")
        tracker.note(
            None,
            entry,
            span,
            success=False,
            hub_connected=True,
            unloading=False,
        )
        expect(created == ["repeated_no_response"], created)
        tracker.note(
            None,
            entry,
            span,
            success=False,
            hub_connected=True,
            unloading=False,
        )
        expect(created == ["repeated_no_response"], "once")
        tracker.note(
            None,
            entry,
            span,
            success=True,
            hub_connected=True,
            unloading=False,
        )
        expect(
            deleted == ["repeated_no_response_hub-1_1_holding_13057_13058"],
            deleted,
        )
        tracker.note(
            None,
            entry,
            span,
            success=True,
            hub_connected=True,
            unloading=False,
        )
        expect(len(deleted) == 1, "second success stays quiet")
    expect(DOMAIN == "modbus_manager", DOMAIN)


def _always_poll_range():
    return SimpleNamespace(
        start_address=6257,
        end_address=6277,
        registers=[
            {
                "unique_id": "yearly_pv_generation_2019",
                "slave_id": 1,
                "input_type": "input",
                "scan_group": "slow",
                "always_poll": True,
            },
            {
                "unique_id": "yearly_pv_generation_2020",
                "slave_id": 1,
                "input_type": "input",
                "scan_group": "slow",
                "always_poll": "true",
            },
        ],
    )


def test_always_poll_range_does_not_raise_a_repair() -> None:
    """Helper reads stay in the poll list, so a repair cannot be acted on."""
    tracker = RangeFailureTracker()
    entry = SimpleNamespace(entry_id="hub-1", data={}, options={})
    span = _always_poll_range()
    mixed = SimpleNamespace(
        start_address=6257,
        end_address=6258,
        registers=[
            {"unique_id": "yearly_pv_generation_2019", "always_poll": True},
            {"unique_id": "daily_pv_generation"},
        ],
    )
    created: list[str] = []
    deleted: list[str] = []

    def create(*_args, **kwargs):
        created.append(kwargs.get("translation_key") or _args[2])

    def delete(_hass, _domain, issue_id):
        deleted.append(issue_id)

    expect(range_is_always_poll_only(span), "yearly helpers")
    expect(range_is_always_poll_only(mixed) is False, "mixed range")
    expect(range_is_always_poll_only(_range()) is False, "normal range")
    expect(
        range_is_always_poll_only(SimpleNamespace(registers=[])) is False,
        "empty",
    )

    with (
        patch(
            "custom_components.modbus_manager.repairs.ir.async_create_issue",
            side_effect=create,
        ),
        patch(
            "custom_components.modbus_manager.repairs.ir.async_delete_issue",
            side_effect=delete,
        ),
    ):
        for _ in range(REPEATED_NO_RESPONSE_COUNT + 1):
            tracker.note(
                None,
                entry,
                span,
                success=False,
                hub_connected=True,
                unloading=False,
            )
        expect(created == [], created)
        expect(
            deleted
            == ["repeated_no_response_hub-1_1_input_6257_6277"]
            * (REPEATED_NO_RESPONSE_COUNT + 1),
            deleted,
        )
        for _ in range(REPEATED_NO_RESPONSE_COUNT):
            tracker.note(
                None,
                entry,
                mixed,
                success=False,
                hub_connected=True,
                unloading=False,
            )
        expect(created == ["repeated_no_response"], created)
