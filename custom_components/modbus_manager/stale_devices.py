"""Device-page removal for registry devices that are no longer on the hub.

A configured device stays until Configure → Remove device, or until the
hub is deleted. A failed Modbus read does not make a device stale.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry

from .const import CONF_ENTRY_TYPE, DOMAIN, ENTRY_TYPE_COMBINED_DEVICE
from .device_utils import (
    entry_host_port,
    hub_device_identifier,
    legacy_hub_device_identifier,
    logical_device_for_registry_entry,
)


def combined_device_identifier(entry: ConfigEntry) -> str:
    """Registry identifier of the Combined Device row."""
    return f"combined_{entry.entry_id}"


def registry_device_is_configured(entry: ConfigEntry, device_entry: Any) -> bool:
    """True when this registry device still belongs to the stored config."""
    idents = {
        ident[1] for ident in device_entry.identifiers if ident and ident[0] == DOMAIN
    }
    if not idents:
        return False
    if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE:
        return combined_device_identifier(entry) in idents
    if logical_device_for_registry_entry(entry, device_entry) is not None:
        return True
    devices = entry.data.get("devices", [])
    if not isinstance(devices, list):
        return False
    host, port = entry_host_port(entry)
    for device in devices:
        if not isinstance(device, dict):
            continue
        device_id = device.get("device_entry_id")
        if device_id and hub_device_identifier(host, port, str(device_id)) in idents:
            return True
        slave_id = device.get("slave_id", 1)
        if legacy_hub_device_identifier(host, port, slave_id) in idents:
            return True
    return False


def can_remove_config_entry_device(entry: ConfigEntry, device_entry: Any) -> bool:
    """Allow the device page to delete only an orphan registry device."""
    return not registry_device_is_configured(entry, device_entry)
