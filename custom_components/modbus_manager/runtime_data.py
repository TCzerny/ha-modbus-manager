"""Per-entry runtime objects for one loaded config entry.

Process-wide ``hass.data[DOMAIN]`` keys are not stored here. Those are
``_reload_in_progress`` and the shared hub cache ``global_hub_{host}_{port}``.
Template file stems stay in the ``template_loader`` module cache.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN


@dataclass
class ModbusRuntimeData:
    """Coordinator, transport, and performance monitor for one entry."""

    coordinator: Any
    transport: Any | None = None
    performance_monitor: Any | None = None
    platform_adders: dict[str, AddConfigEntryEntitiesCallback] = field(
        default_factory=dict
    )
    added_unique_ids: dict[str, set[str]] = field(default_factory=dict)


type ModbusManagerConfigEntry = ConfigEntry[ModbusRuntimeData]


def runtime_from_entry(entry: ConfigEntry) -> ModbusRuntimeData | None:
    """Return runtime data when this entry has it.

    During ``async_setup_entry`` the entry is not LOADED yet. Callers that
    must ignore an unloaded entry check ``entry.state`` themselves.
    """
    runtime = getattr(entry, "runtime_data", None)
    if isinstance(runtime, ModbusRuntimeData):
        return runtime
    return None


def loaded_modbus_entries(
    hass: HomeAssistant,
) -> list[tuple[ConfigEntry, ModbusRuntimeData]]:
    """Loaded entries and their runtime data. Skips process-wide hass.data keys."""
    found: list[tuple[ConfigEntry, ModbusRuntimeData]] = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is not ConfigEntryState.LOADED:
            continue
        runtime = runtime_from_entry(entry)
        if runtime is not None:
            found.append((entry, runtime))
    return found


def coordinator_for_entry_id(hass: HomeAssistant, entry_id: str | None) -> Any | None:
    """Return the coordinator when ``runtime_data`` is set for this entry id.

    Platforms load while the entry is still ``SETUP_IN_PROGRESS``. Calculated
    entities need the coordinator then to inject disabled-source register values.
    Callers that must ignore an unloading entry check ``entry.state`` themselves.
    """
    if not entry_id:
        return None
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        return None
    runtime = runtime_from_entry(entry)
    if runtime is None:
        return None
    return runtime.coordinator
