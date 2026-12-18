"""Downloadable diagnostics for a hub, a combined device, or one device."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import CONF_ENTRY_TYPE, ENTRY_TYPE_HUB
from .runtime_data import ModbusManagerConfigEntry, runtime_from_entry
from .scan_groups import scan_group_seconds_from_config

TO_REDACT = {
    "host",
    "hostname",
    "serial",
    "serial_number",
    "serial_port",
}


def _plain(value: Any) -> Any:
    """Copy mappings and sequences so redaction can rewrite nested values."""
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def _identity_key(key: str) -> bool:
    lowered = key.lower()
    return (
        lowered in TO_REDACT
        or "serial" in lowered
        or "hostname" in lowered
        or lowered in {"host", "mac", "mac_address"}
    )


def _collect_secrets(value: Any, secrets: set[str], key: str = "") -> None:
    """Remember host, serial, and similar identity strings before redaction."""
    if isinstance(value, Mapping):
        unique_id = str(value.get("unique_id") or "")
        name = str(value.get("name") or "")
        identity = _identity_key(key) or _identity_key(unique_id) or _identity_key(name)
        for child_key, child in value.items():
            child_name = str(child_key)
            if identity and child_name in {
                "processed_value",
                "raw_value",
                "numeric_value",
                "state",
            }:
                text = str(child).strip()
                if text:
                    secrets.add(text)
            _collect_secrets(child, secrets, child_name)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _collect_secrets(item, secrets, key)
        return
    if _identity_key(key) and value is not None:
        text = str(value).strip()
        if text:
            secrets.add(text)


def _scrub(value: Any, secrets: set[str]) -> Any:
    """Replace identity strings that redaction by key name would leave behind."""
    if isinstance(value, Mapping):
        scrubbed = {}
        for key, item in value.items():
            if _identity_key(str(key)):
                scrubbed[key] = "**REDACTED**"
            else:
                scrubbed[key] = _scrub(item, secrets)
        return scrubbed
    if isinstance(value, list):
        return [_scrub(item, secrets) for item in value]
    if isinstance(value, str):
        text = value
        for secret in secrets:
            if secret and secret in text:
                text = text.replace(secret, "**REDACTED**")
        return text
    return value


def _entity_counts(
    hass: HomeAssistant, entry_id: str, device_id: str | None = None
) -> dict[str, int]:
    registry = er.async_get(hass)
    counts: dict[str, int] = {}
    for entity in registry.entities.values():
        if entity.config_entry_id != entry_id:
            continue
        if device_id is not None and entity.device_id != device_id:
            continue
        domain = entity.entity_id.split(".", 1)[0]
        counts[domain] = counts.get(domain, 0) + 1
    counts["total"] = sum(counts.values())
    return counts


def _register_states(coordinator: Any) -> dict[str, Any]:
    register_data = getattr(coordinator, "register_data", None)
    if not isinstance(register_data, Mapping):
        return {}
    states: dict[str, Any] = {}
    for key, row in register_data.items():
        if not isinstance(row, Mapping):
            continue
        config = row.get("register_config")
        unique_id = ""
        name = ""
        if isinstance(config, Mapping):
            unique_id = str(config.get("unique_id") or "")
            name = str(config.get("name") or "")
        states[str(key)] = {
            "unique_id": unique_id,
            "name": name,
            "processed_value": row.get("processed_value"),
            "raw_value": row.get("raw_value"),
        }
    return states


def _entry_payload(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry
) -> dict[str, Any]:
    data = _plain(entry.data)
    options = _plain(entry.options)
    runtime = runtime_from_entry(entry)
    coordinator = None if runtime is None else runtime.coordinator
    devices = data.get("devices") if isinstance(data, dict) else None
    templates = []
    if isinstance(devices, list):
        for device in devices:
            if isinstance(device, dict) and device.get("template"):
                templates.append(device.get("template"))
    payload = {
        "entry_type": (
            data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)
            if isinstance(data, dict)
            else ENTRY_TYPE_HUB
        ),
        "title": entry.title,
        "template": data.get("template") if isinstance(data, dict) else None,
        "templates": templates,
        "scan_groups": scan_group_seconds_from_config(
            data if isinstance(data, dict) else {},
            options if isinstance(options, dict) else {},
        ),
        "entity_counts": _entity_counts(hass, entry.entry_id),
        "entry_data": data,
        "entry_options": options,
        "last_update_success": getattr(coordinator, "last_update_success", None),
        "registers": _register_states(coordinator),
    }
    return payload


def _redact_payload(payload: dict[str, Any]) -> dict[str, Any]:
    secrets: set[str] = set()
    _collect_secrets(payload, secrets)
    redacted = async_redact_data(payload, TO_REDACT)
    scrubbed = _scrub(redacted, secrets)
    return scrubbed if isinstance(scrubbed, dict) else {}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    return _redact_payload(_entry_payload(hass, entry))


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry, device: dr.DeviceEntry
) -> dict[str, Any]:
    """Return diagnostics for one device on a config entry."""
    payload = _entry_payload(hass, entry)
    payload["device"] = {
        "id": device.id,
        "name": device.name_by_user or device.name,
        "model": device.model,
        "manufacturer": device.manufacturer,
        "sw_version": device.sw_version,
        "identifiers": [list(item) for item in device.identifiers],
        "entity_counts": _entity_counts(hass, entry.entry_id, device.id),
    }
    return _redact_payload(payload)
