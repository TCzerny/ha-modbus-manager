"""Add a device to a loaded hub without reloading the config entry.

Add device and a second setup on the same endpoint write ``devices[]``.
The coordinator rebuilds registers, the new device is registered, and each
platform adds only entities whose unique id is not already present.
Connection changes, template reload, device edit, and generic register
edits still reload.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_ENTRY_TYPE, ENTRY_TYPE_COMBINED_DEVICE, PLATFORMS
from .device_utils import async_register_entry_devices
from .logger import ModbusManagerLogger
from .runtime_data import runtime_from_entry

_LOGGER = ModbusManagerLogger(__name__)


def remember_platform_adder(
    entry: ConfigEntry,
    platform: str,
    adder: AddConfigEntryEntitiesCallback,
) -> None:
    """Keep the platform callback so a later device can add entities."""
    runtime = runtime_from_entry(entry)
    if runtime is None:
        return
    runtime.platform_adders[platform] = adder


def entity_unique_id(entity: Any) -> str:
    """Return the unique id already stored on the entity."""
    value = getattr(entity, "unique_id", None)
    if value:
        return str(value)
    value = getattr(entity, "_attr_unique_id", None)
    return str(value) if value else ""


def take_new_entities(
    entry: ConfigEntry,
    platform: str,
    entities: list[Any],
    only_missing: bool,
) -> list[Any]:
    """Record unique ids on first setup. Later, keep only unseen ids.

    Existing unique ids stay. This path never drops an entity.
    """
    runtime = runtime_from_entry(entry)
    if runtime is None:
        return entities
    known = runtime.added_unique_ids.setdefault(platform, set())
    if not only_missing:
        for entity in entities:
            unique_id = entity_unique_id(entity)
            if unique_id:
                known.add(unique_id)
        return entities
    fresh: list[Any] = []
    for entity in entities:
        unique_id = entity_unique_id(entity)
        if not unique_id or unique_id in known:
            continue
        known.add(unique_id)
        fresh.append(entity)
    return fresh


def clear_platform_adders(entry: ConfigEntry) -> None:
    """Drop stored callbacks when the entry unloads."""
    runtime = runtime_from_entry(entry)
    if runtime is None:
        return
    runtime.platform_adders.clear()
    runtime.added_unique_ids.clear()


async def async_attach_added_device(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Register the new device and add its entities on a loaded hub.

    Does nothing when the entry is a Combined Device or is not loaded.
    The next setup then reads the updated ``devices[]``.
    """
    current = hass.config_entries.async_get_entry(entry.entry_id) or entry
    if current.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE:
        return
    runtime = runtime_from_entry(current)
    if runtime is None or runtime.coordinator is None:
        return
    coordinator = runtime.coordinator
    if getattr(coordinator, "_is_unloading", False):
        return

    coordinator.device_config = dict(current.data)
    coordinator.invalidate_cache()
    await async_register_entry_devices(hass, current)
    await coordinator._collect_all_registers()

    for platform in PLATFORMS:
        platform_name = str(platform)
        adder = runtime.platform_adders.get(platform_name)
        if adder is None:
            continue
        module = __import__(
            f"custom_components.modbus_manager.{platform_name}",
            fromlist=["async_setup_entry"],
        )
        await module.async_setup_entry(hass, current, adder, only_missing=True)

    coordinator.invalidate_poll_cache()
    refresh = getattr(coordinator, "async_request_refresh", None)
    if refresh is not None:
        try:
            await refresh()
        except Exception as err:
            _LOGGER.debug(
                "Refresh after adding a device finished with error: %s",
                str(err),
            )

    from . import _normalize_binary_sensor_entity_ids

    await _normalize_binary_sensor_entity_ids(hass, current)
