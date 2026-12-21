"""Repair issues for register ranges that keep returning no response.

A single failed read, a dropped hub link, a WiNet exception 0x04 that
keeps the last value, a range that recovers, and a range whose rows are
all ``always_poll`` stay without a repair. Those helper reads stay in
the poll list when the entity is disabled, so the repair would ask for
an action the user cannot take. After several failed reads in a row the
issue names the scan group and its current seconds and points at
Configure. A later successful read deletes the issue. Unload does not
delete it.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN, SCAN_GROUP_MEDIUM
from .logger import ModbusManagerLogger
from .scan_groups import scan_group_seconds_from_config

_LOGGER = ModbusManagerLogger(__name__)

REPEATED_NO_RESPONSE_COUNT = 3
ISSUE_PREFIX = "repeated_no_response"
SERVER_DEVICE_FAILURE = 4


def failure_keeps_last_value(error: BaseException) -> bool:
    """True for Modbus exception 0x04, which leaves the last value in place."""
    if type(error).__name__ == "ServerDeviceFailureError":
        return True
    return _exception_code_is_device_failure(error)


def result_keeps_last_value(result: Any) -> bool:
    """True when a backend still returns the 0x04 exception PDU."""
    if result is None:
        return False
    return _exception_code_is_device_failure(result)


def _exception_code_is_device_failure(payload: Any) -> bool:
    code = getattr(payload, "exception_code", None)
    if isinstance(code, bool) or not isinstance(code, int):
        return False
    return code == SERVER_DEVICE_FAILURE


def range_issue_id(entry_id: str, range_obj: Any) -> str:
    """Stable issue id for one hub range."""
    slave_id = 1
    input_type = "holding"
    registers = getattr(range_obj, "registers", None) or []
    if registers:
        slave_id = registers[0].get("slave_id", 1)
        input_type = registers[0].get("input_type", "holding")
    return (
        f"{ISSUE_PREFIX}_{entry_id}_{slave_id}_{input_type}_"
        f"{range_obj.start_address}_{range_obj.end_address}"
    )


def range_scan_group(range_obj: Any) -> str:
    """Scan group of the first register in the range."""
    registers = getattr(range_obj, "registers", None) or []
    if not registers:
        return SCAN_GROUP_MEDIUM
    group = str(registers[0].get("scan_group") or SCAN_GROUP_MEDIUM)
    return group or SCAN_GROUP_MEDIUM


def range_is_always_poll_only(range_obj: Any) -> bool:
    """True when every register in the range is an always_poll helper."""
    from .poll_filter import template_always_poll

    registers = getattr(range_obj, "registers", None) or []
    if not registers:
        return False
    return all(template_always_poll(register) for register in registers)


def range_entity_names(range_obj: Any) -> str:
    """Comma-separated unique ids or names for the repair text."""
    names: list[str] = []
    for register in getattr(range_obj, "registers", None) or []:
        label = register.get("unique_id") or register.get("name")
        if label:
            names.append(str(label))
    return ", ".join(names) if names else "unknown"


class RangeFailureTracker:
    """Count consecutive failed reads of one range and raise one repair."""

    def __init__(self) -> None:
        self._failures: dict[str, int] = {}
        self._raised: set[str] = set()

    def note(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        range_obj: Any,
        *,
        success: bool,
        hub_connected: bool,
        unloading: bool,
    ) -> None:
        """Record one range read. Hub disconnects do not count."""
        if unloading or not hub_connected:
            return
        issue_id = range_issue_id(entry.entry_id, range_obj)
        if success:
            self._failures.pop(issue_id, None)
            if issue_id in self._raised:
                ir.async_delete_issue(hass, DOMAIN, issue_id)
                self._raised.discard(issue_id)
            return
        if range_is_always_poll_only(range_obj):
            self._failures.pop(issue_id, None)
            ir.async_delete_issue(hass, DOMAIN, issue_id)
            self._raised.discard(issue_id)
            return
        count = self._failures.get(issue_id, 0) + 1
        self._failures[issue_id] = count
        if count < REPEATED_NO_RESPONSE_COUNT or issue_id in self._raised:
            return
        group = range_scan_group(range_obj)
        seconds = scan_group_seconds_from_config(
            entry.data, getattr(entry, "options", None)
        ).get(group, 30)
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="repeated_no_response",
            translation_placeholders={
                "group": group,
                "seconds": str(seconds),
                "start": str(range_obj.start_address),
                "end": str(range_obj.end_address),
                "entities": range_entity_names(range_obj),
            },
        )
        self._raised.add(issue_id)
        _LOGGER.debug("Raised repeated no-response repair %s", issue_id)
