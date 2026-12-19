"""Modbus Manager Integration."""

import asyncio
import os
from datetime import datetime
from typing import Any

import voluptuous as vol
import yaml
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import (
    ConfigEntryError,
    ConfigEntryNotReady,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service import async_register_admin_service

from .combined_coordinator import CombinedDeviceCoordinator
from .const import (
    COMBINED_PLATFORMS,
    CONF_ENTRY_TYPE,
    CONF_GENERIC_REGISTERS,
    DEFAULT_PORT,
    DEFAULT_SLAVE,
    DEFAULT_TIMEOUT,
    DOMAIN,
    ENTRY_TYPE_COMBINED_DEVICE,
    ENTRY_TYPE_HUB,
    PLATFORMS,
    SERVICE_EXPORT_GENERIC_DEVICE,
    SERVICE_READ_DEVICE_IDENTIFICATION,
    EntityIdStrategy,
)
from .coordinator import ModbusCoordinator
from .device_identification import (
    DeviceIdentificationError,
    async_read_device_identification_probe,
    format_identification_message,
    log_identification,
    parse_identification_service_params,
)
from .device_utils import (
    apply_device_entry_id_remap,
    async_get_registry_device,
    async_load_icons_json_keys,
    async_move_device_to_subentry,
    async_register_entry_devices,
    build_device_entry_id,
    device_subentry_ids_for_entry,
    devices_for_config_entry,
    get_entity_mm_group,
    hub_config_unique_id,
    hub_device_identifier,
    logical_device_for_registry_entry,
    migrate_subentry_device_identifiers,
    resolve_device_role_type,
    resolve_entity_id_strategy,
)
from .entity import action_error
from .logger import ModbusManagerLogger
from .modbus_client import async_create_modbus_transport
from .performance_monitor import PerformanceMonitor
from .register_optimizer import RegisterOptimizer
from .runtime_data import (
    ModbusManagerConfigEntry,
    ModbusRuntimeData,
    loaded_modbus_entries,
)
from .template_loader import (
    async_ensure_template_name_stems,
    get_template_by_name,
    resolve_template_key,
    set_hass_instance,
)

_LOGGER = ModbusManagerLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _normalize_device_record(device: dict[str, Any]) -> dict[str, Any]:
    """Normalize device shape for subentry sync."""
    normalized = dict(device)
    normalized["type"] = resolve_device_role_type(normalized)
    template_key = normalized.get("template_key") or resolve_template_key(
        str(normalized.get("template", "template"))
    )
    normalized["template_key"] = template_key
    normalized["device_entry_id"] = normalized.get(
        "device_entry_id"
    ) or build_device_entry_id(normalized)
    return normalized


async def _detach_device_subentries(hass: HomeAssistant, entry: ConfigEntry) -> int:
    """Hang devices and entities on the hub entry; drop config-subentry rows.

    The Hubs UI otherwise inserts an extra group between the hub and the
    devices. unique_id / entity_id are unchanged.
    """
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)

    moved_entities = 0
    for reg_entry in list(entity_registry.entities.values()):
        if reg_entry.config_entry_id != entry.entry_id:
            continue
        if not reg_entry.config_subentry_id:
            continue
        try:
            entity_registry.async_update_entity(
                reg_entry.entity_id,
                config_entry_id=entry.entry_id,
                config_subentry_id=None,
            )
            moved_entities += 1
        except Exception as err:
            _LOGGER.warning(
                "Could not detach entity %s from subentry: %s",
                reg_entry.entity_id,
                err,
            )

    moved_devices = 0
    for device_entry in devices_for_config_entry(device_registry, entry.entry_id):
        sub_ids = device_subentry_ids_for_entry(device_entry, entry.entry_id)
        has_sub = bool(getattr(device_entry, "config_subentry_id", None)) or any(
            sid for sid in sub_ids if sid
        )
        if not has_sub:
            continue
        try:
            async_move_device_to_subentry(
                device_registry,
                device_entry.id,
                entry.entry_id,
                None,
            )
            moved_devices += 1
        except Exception as err:
            _LOGGER.warning(
                "Could not detach device %s from subentry: %s",
                device_entry.id,
                err,
            )

    leftover_by_subentry: dict[str, list[str]] = {}
    for reg_entry in entity_registry.entities.values():
        if reg_entry.config_entry_id != entry.entry_id:
            continue
        if not reg_entry.config_subentry_id:
            continue
        leftover_by_subentry.setdefault(reg_entry.config_subentry_id, []).append(
            reg_entry.entity_id
        )

    removed = 0
    for subentry in list(entry.subentries.values()):
        if subentry.subentry_type != "device":
            continue
        leftover = leftover_by_subentry.get(subentry.subentry_id, [])
        if leftover:
            _LOGGER.error(
                "Refusing to remove subentry %s; %d entities still attached: %s",
                subentry.unique_id,
                len(leftover),
                leftover[:8],
            )
            continue
        hass.config_entries.async_remove_subentry(
            entry=entry, subentry_id=subentry.subentry_id
        )
        removed += 1

    if moved_entities or moved_devices or removed:
        _LOGGER.info(
            "Detached hub subentries for %s (entities=%d, devices=%d, rows=%d)",
            entry.entry_id,
            moved_entities,
            moved_devices,
            removed,
        )

    if entry.data.get("pending_subentry_device_id"):
        new_data = dict(entry.data)
        new_data.pop("pending_subentry_device_id", None)
        hass.config_entries.async_update_entry(entry, data=new_data)

    return removed


async def _cleanup_stale_registry_entities(
    hass: HomeAssistant, entry: ConfigEntry, coordinator: ModbusCoordinator
) -> None:
    """Remove stale entities no longer present in current coordinator entity set."""
    try:
        entity_registry = er.async_get(hass)
        managed_domains = {
            "sensor",
            "number",
            "select",
            "switch",
            "button",
            "text",
            "binary_sensor",
        }

        entities_dict = await coordinator._collect_all_registers()
        expected_unique_ids = {
            entity.get("unique_id")
            for category in ["sensors", "controls", "calculated", "binary_sensors"]
            for entity in entities_dict.get(category, [])
            if entity.get("unique_id")
        }
        normalized_expected = {
            str(unique_id).strip().lower()
            for unique_id in expected_unique_ids
            if unique_id
        }

        # Empty register buckets mean the collection failed: remove nothing.
        if not normalized_expected:
            return

        # Keepalive group switches and status sensors have no register entry.
        keepalive = getattr(coordinator, "keepalive", None)
        for group_id, group in (getattr(keepalive, "groups", None) or {}).items():
            normalized_expected.update({group_id.lower(), f"{group_id}_status".lower()})
            # and neither have the floor numbers of clamped controls
            normalized_expected.update(
                floor_id.lower() for floor_id in getattr(group, "floors", None) or {}
            )

        def _matches_expected(registry_unique_id: str) -> bool:
            normalized_registry = str(registry_unique_id).strip().lower()
            if not normalized_registry:
                return False
            return normalized_registry in normalized_expected

        removed = 0
        for reg_entry in list(entity_registry.entities.values()):
            if reg_entry.config_entry_id != entry.entry_id:
                continue
            domain = reg_entry.entity_id.split(".", 1)[0]
            if domain not in managed_domains:
                continue
            unique_id = reg_entry.unique_id or ""
            if _matches_expected(unique_id):
                continue
            entity_registry.async_remove(reg_entry.entity_id)
            removed += 1

        if removed:
            _LOGGER.info(
                "Removed %d stale registry entities for entry %s after dynamic filtering",
                removed,
                entry.entry_id,
            )
    except Exception as e:
        _LOGGER.warning("Could not cleanup stale registry entities: %s", str(e))


async def async_migrate_entry(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry
) -> bool:
    """Migrate a config entry to the latest version.

    Home Assistant calls this function during setup when entry.version is older.
    """
    try:
        from .config_flow import ModbusManagerConfigFlow

        flow = ModbusManagerConfigFlow()
        _LOGGER.info(
            "Running integration migration handler for entry %s (version %d -> %d)",
            entry.entry_id,
            entry.version,
            flow.VERSION,
        )
        migrated = await flow.async_migrate_entry(hass, entry)
        return bool(migrated)
    except Exception as e:
        _LOGGER.error(
            "Integration migration failed for entry %s: %s", entry.entry_id, str(e)
        )
        return False


class GenericExportDownloadView(HomeAssistantView):
    """Serve a Generic Device YAML export.

    ``requires_auth`` stays True. Notification links carry a short-lived
    ``authSig`` from ``async_sign_path`` so the browser does not need a
    stored token. An unsigned ``/api/...`` click is a failed login.
    """

    url = "/api/modbus_manager/generic_export/{filename}"
    name = "api:modbus_manager:generic_export"
    requires_auth = True

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request, filename: str) -> web.StreamResponse:
        from .generic_device import GENERIC_EXPORT_FILENAME_RE

        if not GENERIC_EXPORT_FILENAME_RE.match(filename):
            return web.Response(status=400, text="Invalid filename")
        real_path = await self.hass.async_add_executor_job(
            _safe_generic_export_path, self.hass.config.config_dir, filename
        )
        if not real_path:
            return web.Response(status=404, text="Export not found")
        return web.FileResponse(
            real_path,
            headers={
                "Content-Type": "text/yaml; charset=utf-8",
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )


def _safe_generic_export_path(config_dir: str, filename: str) -> str | None:
    """Return the export file path, or None. Blocking; call from the executor."""
    path = os.path.join(config_dir, "modbus_manager", "templates", filename)
    real_path = os.path.realpath(path)
    root = os.path.realpath(os.path.join(config_dir, "modbus_manager", "templates"))
    if not real_path.startswith(root + os.sep) or not os.path.isfile(real_path):
        return None
    return real_path


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up the Modbus Manager component."""
    # Process-wide keys only. Per-entry coordinator, transport, and the
    # performance monitor live on ConfigEntry.runtime_data.
    # _reload_in_progress: a template reload must not close the shared hub.
    # global_hub_{host}_{port}: shared ModbusHub cache, written in modbus_client.py.
    # Template file stems stay in the template_loader module cache.
    hass.data.setdefault(DOMAIN, {})

    # Set Home Assistant instance for custom template loading
    set_hass_instance(hass)
    await async_ensure_template_name_stems(hass)

    # Set up services
    await async_setup_services(hass)
    hass.http.register_view(GenericExportDownloadView(hass))

    # Note: get_performance, reset_performance, and get_devices removed
    # - Use performance_monitor instead of get_performance
    # - Use performance_reset instead of reset_performance
    # - get_devices removed - devices are visible in Settings → Devices & Services

    return True


async def _setup_coordinator_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Modbus Manager using coordinator pattern (experimental)."""
    _LOGGER.info(
        "Setting up Modbus Manager with coordinator for %s",
        entry.data.get("prefix", "unknown"),
    )
    from .hub_identify import async_collect_entry_setup_probes

    setup_probes = await async_collect_entry_setup_probes(entry)

    try:
        hub = await async_create_modbus_transport(hass, entry)
    except (ConfigEntryNotReady, ConfigEntryError):
        raise
    except Exception as err:
        raise action_error(ConfigEntryNotReady, "transport_not_ready") from err

    for item in setup_probes:
        if await hub.async_setup_probe(item.probe, slave_id=item.slave_id):
            continue
        kinds = " or ".join(item.probe.input_types)
        label = item.template_name
        if item.device_prefix:
            label = f"{item.device_prefix} ({label})"
        raise action_error(
            ConfigEntryNotReady,
            "setup_read_failed",
            kinds=kinds,
            address=item.probe.address,
            slave_id=item.slave_id,
            label=label,
        )

    # Create coordinator
    coordinator = ModbusCoordinator(
        hass=hass,
        hub=hub,
        device_config=dict(entry.data),
        entry=entry,
    )

    # Store coordinator on the config entry. Unload drops the entry.
    entry.runtime_data = ModbusRuntimeData(
        coordinator=coordinator,
        transport=hub,
        performance_monitor=coordinator.performance_monitor,
    )

    # Registry devices before platforms so the config-flow finish screen
    # can offer name and area for inverter, battery, and wallbox.
    await async_register_entry_devices(hass, entry)

    # Start coordinator refresh fully in background (Option A).
    # Do not block entry setup on initial Modbus roundtrips.
    initial_refresh_task = asyncio.create_task(
        coordinator.async_config_entry_first_refresh()
    )

    def _log_initial_refresh_result(task: asyncio.Task) -> None:
        try:
            task.result()
        except Exception as err:
            _LOGGER.debug(
                "Coordinator initial background refresh finished with error: %s",
                str(err),
            )

    initial_refresh_task.add_done_callback(_log_initial_refresh_result)

    # Keep registry consistent with current dynamic filtering output.
    await _cleanup_stale_registry_entities(hass, entry, coordinator)

    # Load platforms for coordinator-based entities
    try:
        await async_load_icons_json_keys(hass)
        platform_task = asyncio.create_task(
            hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        )
        await platform_task
        coordinator.invalidate_poll_cache()
        _LOGGER.debug("Coordinator platforms loaded successfully: %s", PLATFORMS)
    except Exception as err:
        raise action_error(ConfigEntryError, "platforms_failed") from err

    # Normalize binary_sensor entity_ids to include device prefix (case-insensitive)
    await _normalize_binary_sensor_entity_ids(hass, entry)

    _LOGGER.info(
        "Modbus Manager coordinator setup completed for %s",
        entry.data.get("prefix", "unknown"),
    )

    return True


async def _normalize_binary_sensor_entity_ids(
    hass: HomeAssistant, entry: ConfigEntry
) -> None:
    """Ensure binary_sensor entity_ids include the device prefix.

    Skips entities from devices with entity_id_strategy=legacy_unprefixed (entity_ids stay unprefixed).
    Resolves the logical device from the device registry so nested battery
    entities are not renamed with the inverter prefix.
    """
    try:
        entity_registry = er.async_get(hass)
        device_registry = dr.async_get(hass)
        updated = 0

        for entity_entry in list(entity_registry.entities.values()):
            if entity_entry.config_entry_id != entry.entry_id:
                continue
            if entity_entry.platform != "binary_sensor":
                continue
            if not entity_entry.device_id:
                continue

            registry_device = device_registry.async_get(entity_entry.device_id)
            matching = logical_device_for_registry_entry(entry, registry_device)
            if matching is None:
                continue
            if (
                resolve_entity_id_strategy(matching)
                == EntityIdStrategy.LEGACY_UNPREFIXED
            ):
                continue
            prefix = matching.get("prefix")
            if not prefix:
                prefix = entry.data.get("prefix")
            if not prefix:
                continue

            prefix_lower = prefix.lower()
            current_entity_id = entity_entry.entity_id
            if current_entity_id.startswith(f"binary_sensor.{prefix_lower}_"):
                continue

            object_id = current_entity_id.split(".", 1)[1]
            if object_id.startswith(f"{prefix_lower}_"):
                continue

            new_entity_id = f"binary_sensor.{prefix_lower}_{object_id}"
            if entity_registry.async_get(new_entity_id):
                _LOGGER.warning(
                    "Skipping binary_sensor rename due to conflict: %s -> %s",
                    current_entity_id,
                    new_entity_id,
                )
                continue

            entity_registry.async_update_entity(
                current_entity_id, new_entity_id=new_entity_id
            )
            updated += 1

        if updated:
            _LOGGER.debug(
                "Normalized %d binary_sensor entity_id(s) to include prefix", updated
            )
    except Exception as e:
        _LOGGER.warning("Failed to normalize binary_sensor entity_ids: %s", str(e))


def _assign_missing_hub_unique_id(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry
) -> None:
    """Give an existing hub the connection unique id when it has none."""
    if entry.unique_id:
        return
    unique_id = hub_config_unique_id(entry.data)
    if unique_id in {"", ":502", "serial:"}:
        return
    other = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, unique_id)
    if other is not None and other.entry_id != entry.entry_id:
        _LOGGER.warning(
            "Hub %s keeps no unique id because %s already uses %s",
            entry.entry_id,
            other.entry_id,
            unique_id,
        )
        return
    hass.config_entries.async_update_entry(entry, unique_id=unique_id)


async def async_setup_entry(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry
) -> bool:
    """Set up Modbus Manager from a config entry - Coordinator-Only."""
    try:
        entry_type = entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)
        if entry_type == ENTRY_TYPE_COMBINED_DEVICE:
            from .combined_specs import combination_type_for_entry

            combination_type_for_entry(hass, entry)
            coordinator = CombinedDeviceCoordinator(hass=hass, entry=entry)
            await coordinator.async_load_daily_meters()
            entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)
            await async_register_entry_devices(hass, entry)
            initial_refresh_task = asyncio.create_task(
                coordinator.async_config_entry_first_refresh()
            )

            def _log_combined_initial_refresh(task: asyncio.Task) -> None:
                try:
                    task.result()
                except Exception as err:
                    _LOGGER.debug(
                        "Combined coordinator initial refresh ended with error: %s",
                        str(err),
                    )

            initial_refresh_task.add_done_callback(_log_combined_initial_refresh)
            await async_load_icons_json_keys(hass)
            await hass.config_entries.async_forward_entry_setups(
                entry, COMBINED_PLATFORMS
            )
            _LOGGER.info(
                "Set up combined device placeholder for %s",
                entry.data.get("combined_prefix", entry.entry_id),
            )
            return True

        _LOGGER.info(
            "🚀 Setting up Modbus Manager (Coordinator-Only) for %s",
            entry.data.get("prefix", "unknown"),
        )

        # Fallback migration check (Home Assistant should call migration automatically,
        # but this ensures migration happens even if automatic migration fails)
        from .config_flow import ModbusManagerConfigFlow

        flow = ModbusManagerConfigFlow()
        if entry.version < flow.VERSION or not entry.data.get("devices"):
            _LOGGER.info(
                "Config entry needs migration from version %d to %d (fallback migration)",
                entry.version,
                flow.VERSION,
            )
            migration_result = await flow.async_migrate_entry(hass, entry)
            if not migration_result:
                raise action_error(
                    ConfigEntryError, "migration_failed", entry_id=entry.entry_id
                )
            _LOGGER.info("Fallback migration completed successfully")

        _assign_missing_hub_unique_id(hass, entry)
        entry = hass.config_entries.async_get_entry(entry.entry_id) or entry

        # Keep true config subentries in sync with current devices[] records.
        id_remap = entry.data.get("device_entry_id_remap")
        if isinstance(id_remap, dict) and id_remap:
            remap_updates = apply_device_entry_id_remap(hass, entry, id_remap)
            if remap_updates:
                _LOGGER.info(
                    "Applied %d device_entry_id remap(s) for entry %s",
                    remap_updates,
                    entry.entry_id,
                )
            remap_data = dict(entry.data)
            remap_data.pop("device_entry_id_remap", None)
            remap_data.pop("device_registry_relink_completed", None)
            remap_data["pending_registry_relink"] = True
            hass.config_entries.async_update_entry(entry, data=remap_data)
            entry = hass.config_entries.async_get_entry(entry.entry_id) or entry

        await _detach_device_subentries(hass, entry)
        entry = hass.config_entries.async_get_entry(entry.entry_id) or entry

        identifier_migrations = migrate_subentry_device_identifiers(hass, entry)
        if identifier_migrations:
            _LOGGER.info(
                "Migrated %d device registry identifier(s) to subentry keys for %s",
                identifier_migrations,
                entry.entry_id,
            )

        relink_completed = bool(entry.data.get("device_registry_relink_completed"))
        pending_relink = bool(entry.data.get("pending_registry_relink"))
        if identifier_migrations or pending_relink or not relink_completed:
            new_data = dict(entry.data)
            new_data["device_registry_relink_completed"] = True
            new_data.pop("pending_registry_relink", None)
            hass.config_entries.async_update_entry(entry, data=new_data)
            entry = hass.config_entries.async_get_entry(entry.entry_id) or entry

        # Always use coordinator mode
        return await _setup_coordinator_entry(hass, entry)

    except (ConfigEntryNotReady, ConfigEntryError):
        raise
    except Exception as err:
        raise action_error(ConfigEntryError, "setup_failed") from err


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    device_entry: dr.DeviceEntry,
) -> bool:
    """Allow the device page to delete a registry device that left the hub.

    A device that is still in ``devices[]`` stays. Configure → Remove device
    drops a configured device. A failed read does not.
    """
    from .stale_devices import can_remove_config_entry_device

    return can_remove_config_entry_device(config_entry, device_entry)


async def async_unload_entry(
    hass: HomeAssistant, entry: ModbusManagerConfigEntry
) -> bool:
    """Unload a config entry."""
    try:
        entry_type = entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)
        if entry_type == ENTRY_TYPE_COMBINED_DEVICE:
            # Unload every platform. Older versions also forwarded controls.
            await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
            runtime = getattr(entry, "runtime_data", None)
            coordinator = (
                runtime.coordinator if isinstance(runtime, ModbusRuntimeData) else None
            )
            if coordinator and hasattr(coordinator, "mark_as_unloading"):
                coordinator.mark_as_unloading()
            if coordinator and hasattr(coordinator, "async_remove_daily_meters"):
                await coordinator.async_remove_daily_meters()
            _LOGGER.debug(
                "Unloaded combined device placeholder for %s",
                entry.data.get("combined_prefix", entry.entry_id),
            )
            return True

        _LOGGER.debug(
            "Unloading Modbus Manager for %s", entry.data.get("prefix", "unknown")
        )

        # Check if this is a reload operation (not a full removal)
        # During reload, we want to keep the Modbus connection alive
        is_reload = hass.data[DOMAIN].get("_reload_in_progress", False)

        if is_reload:
            _LOGGER.debug("🔄 Reload detected - keeping Modbus connection alive")

        # Stop cyclic keepalive writes before the platforms go away.
        hub_runtime = getattr(entry, "runtime_data", None)
        if isinstance(hub_runtime, ModbusRuntimeData):
            from .dynamic_devices import clear_platform_adders

            clear_platform_adders(entry)
            keepalive = getattr(hub_runtime.coordinator, "keepalive", None)
            if keepalive is not None:
                keepalive.stop_all("unload")

        # Unload all platforms
        try:
            unload_ok = await hass.config_entries.async_unload_platforms(
                entry, PLATFORMS
            )
            if unload_ok:
                _LOGGER.debug("All platforms successfully unloaded: %s", PLATFORMS)
            else:
                _LOGGER.warning("Not all platforms could be unloaded")
        except Exception as e:
            _LOGGER.error("Error unloading platforms: %s", str(e))

        # Close Modbus hub on unload unless a template reload is in progress.
        hub_runtime = getattr(entry, "runtime_data", None)
        if isinstance(hub_runtime, ModbusRuntimeData):
            coordinator = hub_runtime.coordinator
            if coordinator is not None and hasattr(coordinator, "mark_as_unloading"):
                coordinator.mark_as_unloading()
                _LOGGER.debug("Coordinator marked as unloading and cache invalidated")

            hub = hub_runtime.transport
            if hub is not None:
                host = entry.data.get("host", "unknown")
                port = entry.data.get("port", 502)
                hub_name = f"modbus_manager_{host}_{port}"
                global_hub_key = f"global_hub_{host}_{port}"

                if is_reload:
                    _LOGGER.debug(
                        "Keeping Modbus connection %s alive during reload",
                        hub_name,
                    )
                else:
                    try:
                        if getattr(hub, "uses_core_units", False):
                            _LOGGER.info(
                                "Releasing Core Modbus units for %s",
                                hub_name,
                            )
                        else:
                            _LOGGER.info(
                                "Closing Modbus connection %s",
                                hub_name,
                            )
                        await hub.async_close()
                        _LOGGER.debug("Modbus transport successfully closed")

                        domain_data = hass.data.get(DOMAIN, {})
                        if hub_name in domain_data:
                            del domain_data[hub_name]
                        if global_hub_key in domain_data:
                            del domain_data[global_hub_key]
                    except Exception as e:
                        _LOGGER.warning("Error closing Modbus hub: %s", str(e))

        _LOGGER.debug(
            "Modbus Manager successfully unloaded for %s",
            entry.data.get("prefix", "unknown"),
        )
        return True

    except Exception as e:
        _LOGGER.error("Error unloading Modbus Manager: %s", str(e))
        return False


# Service Handlers
async def async_setup_services(hass: HomeAssistant) -> None:
    """Set up services for Modbus Manager."""

    async def performance_monitor_service(call: ServiceCall) -> dict[str, Any] | None:
        """Handle performance monitor service."""
        try:
            device_id = call.data.get("device_id") if call.data else None

            if DOMAIN not in hass.data:
                raise action_error(ServiceValidationError, "no_entries")

            if device_id:
                # Get metrics for specific device
                found = False
                for config_entry, runtime in loaded_modbus_entries(hass):
                    prefix = config_entry.data.get("prefix")
                    if prefix and prefix == device_id.replace("modbus_manager_", ""):
                        coordinator = runtime.coordinator
                        if coordinator and hasattr(coordinator, "performance_monitor"):
                            performance_monitor = coordinator.performance_monitor
                            if performance_monitor:
                                summary = performance_monitor.get_performance_summary()
                                _LOGGER.debug(
                                    "Performance metrics for %s: %s", device_id, summary
                                )

                                # Create notification with metrics
                                # Use device-specific metrics, not global
                                device_metrics = summary.get("devices", {}).get(
                                    prefix, {}
                                )

                                if device_metrics:
                                    message = f"Performance Metrics for {device_id}\n\n"
                                    message += f"Total Operations: {device_metrics.get('total_operations', 0)}\n"
                                    message += f"Success Rate: {device_metrics.get('success_rate', 0)}%\n"
                                    message += f"Avg Duration: {device_metrics.get('average_duration', 0):.3f}s\n"
                                    message += f"Avg Throughput: {device_metrics.get('average_throughput', 0):.2f} bytes/s\n"

                                    # Add optimization metrics if available
                                    recent_ops = (
                                        performance_monitor.get_recent_operations(
                                            device_id=prefix, limit=10
                                        )
                                    )
                                    if recent_ops:
                                        total_regs = sum(
                                            op.get("register_count", 0)
                                            for op in recent_ops
                                        )
                                        total_ranges = sum(
                                            op.get("optimized_ranges_count", 0)
                                            for op in recent_ops
                                        )
                                        if total_regs > 0 and total_ranges > 0:
                                            avg_regs_per_batch = (
                                                total_regs / total_ranges
                                            )
                                            optimization_ratio = (
                                                (total_regs / total_ranges)
                                                if total_ranges > 0
                                                else 0
                                            )
                                            message += f"\n📊 Optimization Stats:\n"
                                            message += f"  Avg Registers per Batch: {avg_regs_per_batch:.1f}\n"
                                            message += (
                                                f"  Total Batch Reads: {total_ranges}\n"
                                            )
                                            message += f"  Total Registers Read: {total_regs}\n"
                                            if optimization_ratio > 1:
                                                savings = (
                                                    (total_regs - total_ranges)
                                                    / total_regs
                                                ) * 100
                                                message += f"  Efficiency: {savings:.1f}% fewer reads"

                                    if device_metrics.get("last_operation"):
                                        message += f"\n\nLast Operation: {device_metrics.get('last_operation')}"
                                else:
                                    message = f"Performance Metrics for {device_id}\n\n"
                                    message += "No metrics available yet. Wait a few minutes for data to accumulate."

                                await hass.services.async_call(
                                    "persistent_notification",
                                    "create",
                                    {
                                        "title": f"Modbus Manager Performance - {device_id}",
                                        "message": message,
                                        "notification_id": f"modbus_performance_{device_id}",
                                    },
                                )

                                # Return data for UI display
                                return {"device_id": device_id, "metrics": summary}
                if not found:
                    raise action_error(
                        ServiceValidationError, "unknown_device", device_id=device_id
                    )
            else:
                # Get global metrics from all coordinators
                global_summary = {}
                for config_entry, runtime in loaded_modbus_entries(hass):
                    entry_id = config_entry.entry_id
                    coordinator = runtime.coordinator
                    if coordinator and hasattr(coordinator, "performance_monitor"):
                        performance_monitor = coordinator.performance_monitor
                        if performance_monitor:
                            global_summary[
                                entry_id
                            ] = performance_monitor.get_performance_summary()
                if global_summary:
                    _LOGGER.debug("Global performance metrics: %s", global_summary)

                    # Create notification with global metrics
                    message = "Global Performance Metrics\n\n"
                    for entry_id, metrics in global_summary.items():
                        prefix = "unknown"
                        coordinator = None
                        for candidate, candidate_runtime in loaded_modbus_entries(hass):
                            if candidate.entry_id == entry_id:
                                prefix = candidate.data.get("prefix", "unknown")
                                coordinator = candidate_runtime.coordinator
                                break

                        # Use device-specific metrics, not global (global is always 0)
                        device_metrics = metrics.get("devices", {}).get(prefix, {})

                        if device_metrics:
                            message += f"Device: {prefix} (Entry: {entry_id[:8]}...)\n"
                            message += f"  Total Operations: {device_metrics.get('total_operations', 0)}\n"
                            message += f"  Success Rate: {device_metrics.get('success_rate', 0)}%\n"
                            message += f"  Avg Duration: {device_metrics.get('average_duration', 0):.3f}s\n"
                            message += f"  Avg Throughput: {device_metrics.get('average_throughput', 0):.2f} bytes/s\n"

                            # Add optimization stats
                            if coordinator and hasattr(
                                coordinator, "performance_monitor"
                            ):
                                pm = coordinator.performance_monitor
                                recent_ops = pm.get_recent_operations(
                                    device_id=prefix, limit=10
                                )
                                if recent_ops:
                                    total_regs = sum(
                                        op.get("register_count", 0) for op in recent_ops
                                    )
                                    total_ranges = sum(
                                        op.get("optimized_ranges_count", 0)
                                        for op in recent_ops
                                    )
                                    if total_regs > 0 and total_ranges > 0:
                                        avg_regs_per_batch = total_regs / total_ranges
                                        message += f"  📊 Avg {avg_regs_per_batch:.1f} regs/batch ({total_ranges} batches)\n"

                            message += "\n"
                        else:
                            message += f"Device: {prefix} (Entry: {entry_id[:8]}...)\n"
                            message += f"  No metrics available yet\n\n"

                    message += "\n💡 Tip: Use device prefix (e.g., 'SH10RT') as device_id for device-specific metrics"

                    await hass.services.async_call(
                        "persistent_notification",
                        "create",
                        {
                            "title": "Modbus Manager - Global Performance Metrics",
                            "message": message,
                            "notification_id": "modbus_performance_global",
                        },
                    )

                    return {"metrics": global_summary}
                else:
                    _LOGGER.debug("No performance metrics available")
                    await hass.services.async_call(
                        "persistent_notification",
                        "create",
                        {
                            "title": "Modbus Manager Performance",
                            "message": "No performance metrics available yet. Wait a few minutes for data to accumulate.",
                            "notification_id": "modbus_performance_none",
                        },
                    )
                    return {"message": "No performance metrics available"}
            return None
        except (ServiceValidationError, HomeAssistantError):
            raise
        except Exception as err:
            raise action_error(HomeAssistantError, "service_failed") from err

    async def performance_reset_service(call: ServiceCall) -> None:
        """Handle performance reset service."""
        try:
            device_id = call.data.get("device_id") if call.data else None

            if DOMAIN not in hass.data:
                raise action_error(ServiceValidationError, "no_entries")

            if device_id:
                # Reset metrics for specific device
                found = False
                for config_entry, runtime in loaded_modbus_entries(hass):
                    prefix = config_entry.data.get("prefix")
                    if prefix and prefix == device_id.replace("modbus_manager_", ""):
                        coordinator = runtime.coordinator
                        if coordinator and hasattr(coordinator, "performance_monitor"):
                            performance_monitor = coordinator.performance_monitor
                            if performance_monitor:
                                performance_monitor.reset_metrics(device_id=prefix)
                                _LOGGER.debug(
                                    "Reset performance metrics for %s", device_id
                                )
                                found = True
                                break
                if not found:
                    raise action_error(
                        ServiceValidationError, "unknown_device", device_id=device_id
                    )
            else:
                # Reset global metrics for all coordinators
                reset_count = 0
                for config_entry, runtime in loaded_modbus_entries(hass):
                    entry_id = config_entry.entry_id
                    coordinator = runtime.coordinator
                    if coordinator and hasattr(coordinator, "performance_monitor"):
                        performance_monitor = coordinator.performance_monitor
                        if performance_monitor:
                            performance_monitor.reset_metrics()
                            reset_count += 1
                if reset_count > 0:
                    _LOGGER.debug(
                        "Reset performance metrics for %d device(s)", reset_count
                    )
                else:
                    _LOGGER.debug("No performance monitors found to reset")
        except (ServiceValidationError, HomeAssistantError):
            raise
        except Exception as err:
            raise action_error(HomeAssistantError, "service_failed") from err

    # register_optimize service removed - register optimization is automatic and handled by the coordinator

    async def add_entity_prefix_service(call: ServiceCall) -> None:
        """Add prefix to entity_ids (after migration from unprefixed entity_ids).

        Use after running with entity_id_strategy=legacy_unprefixed to add prefix to entity_ids.
        entity_id: sensor.battery_level -> sensor.sg_battery_level)
        Home Assistant migrates history when entity_id is renamed.

        Service data:
        - entry_id: Config entry ID (required)
        - device_entry_id: Device subentry unique_id (optional, for multi-device hubs)
        """
        try:
            entry_id = call.data.get("entry_id") if call.data else None
            device_entry_id = call.data.get("device_entry_id") if call.data else None

            if not entry_id:
                raise action_error(
                    ServiceValidationError, "missing_field", field="entry_id"
                )

            config_entry = None
            for entry in hass.config_entries.async_entries(DOMAIN):
                if entry.entry_id == entry_id:
                    config_entry = entry
                    break

            if not config_entry:
                raise action_error(
                    ServiceValidationError, "unknown_entry", entry_id=entry_id
                )

            entity_registry = er.async_get(hass)
            devices = config_entry.data.get("devices", [])
            if not isinstance(devices, list):
                raise action_error(
                    ServiceValidationError, "unknown_device", device_id=entry_id
                )

            # Map device_entry_id -> prefix for unprefixed devices.
            targets = {}
            for device in devices:
                if not isinstance(device, dict):
                    continue
                if (
                    resolve_entity_id_strategy(device)
                    != EntityIdStrategy.LEGACY_UNPREFIXED
                ):
                    continue
                dev_id = device.get("device_entry_id")
                prefix = device.get("prefix")
                if not dev_id or not prefix:
                    continue
                if device_entry_id and dev_id != device_entry_id:
                    continue
                targets[dev_id] = prefix.lower()

            if not targets:
                raise action_error(ServiceValidationError, "no_unprefixed_devices")

            updated = 0
            for reg_entry in list(entity_registry.entities.values()):
                if reg_entry.config_entry_id != entry_id:
                    continue
                unique_id = (reg_entry.unique_id or "").lower()
                prefix_lower = None
                for _dev_id, candidate in targets.items():
                    if unique_id.startswith(f"{candidate}_") or unique_id == candidate:
                        prefix_lower = candidate
                        break
                if not prefix_lower:
                    continue
                domain, object_id = reg_entry.entity_id.split(".", 1)
                if object_id.startswith(f"{prefix_lower}_"):
                    continue
                new_entity_id = f"{domain}.{prefix_lower}_{object_id}"
                if entity_registry.async_get(new_entity_id):
                    raise action_error(
                        ServiceValidationError,
                        "entity_id_conflict",
                        entity_id=reg_entry.entity_id,
                        new_entity_id=new_entity_id,
                    )
                entity_registry.async_update_entity(
                    reg_entry.entity_id, new_entity_id=new_entity_id
                )
                updated += 1

            _LOGGER.info(
                "add_entity_prefix: renamed %d entity(ies) for entry %s",
                updated,
                entry_id,
            )
        except (ServiceValidationError, HomeAssistantError):
            raise
        except Exception as err:
            raise action_error(HomeAssistantError, "service_failed") from err

    async def reload_templates_service(call: ServiceCall) -> None:
        """Handle template reload service - reload templates and update entity attributes without restart.

        This service is useful when:
        - You've updated a template file and want to apply changes without restarting Home Assistant
        - You want to refresh entity attributes (name, icon, etc.) after template modifications
        - You're developing templates and need to test changes quickly

        Note: This does NOT reload the integration or change entity states, only updates attributes.
        """
        from homeassistant.helpers.entity_registry import (
            async_get as async_get_entity_registry,
        )

        entry_id_filter = call.data.get("entry_id")

        _LOGGER.info("🔄 Starting template reload service...")

        # Get entity registry
        entity_registry = async_get_entity_registry(hass)

        # Track updates
        updated_entries = 0
        updated_entities = 0

        # Iterate through all config entries
        for config_entry, _runtime in loaded_modbus_entries(hass):
            entry_id = config_entry.entry_id
            if "template" not in config_entry.data:
                continue
            if entry_id_filter and entry_id != entry_id_filter:
                continue

            template_name = str(config_entry.data.get("template") or "")
            prefix = config_entry.data.get("prefix", "unknown")

            from .generic_device import is_generic_device_template

            if is_generic_device_template(template_name):
                _LOGGER.debug(
                    "Skipping YAML template reload for generic device prefix '%s'",
                    prefix,
                )
                continue

            _LOGGER.info(
                "🔄 Reloading template '%s' for prefix '%s'", template_name, prefix
            )

            # Reload template
            try:
                template_data = await get_template_by_name(template_name)

                if not template_data:
                    raise action_error(
                        HomeAssistantError,
                        "template_load_failed",
                        template=template_name,
                    )

                # Process template to get fresh entity definitions
                if isinstance(template_data, dict):
                    # Handle dynamic config if present
                    dynamic_config = template_data.get("dynamic_config", {})
                    if dynamic_config:
                        from .config_flow import ModbusManagerConfigFlow

                        config_flow = ModbusManagerConfigFlow()

                        mock_user_input = {
                            "phases": config_entry.data.get("phases", 3),
                            "mppt_count": config_entry.data.get("mppt_count", 2),
                            "battery_config": config_entry.data.get(
                                "battery_config", "none"
                            ),
                            "battery_slave_id": config_entry.data.get(
                                "battery_slave_id", 200
                            ),
                            "firmware_version": config_entry.data.get(
                                "firmware_version", "1.0.0"
                            ),
                            "connection_type": config_entry.data.get(
                                "connection_type", "LAN"
                            ),
                        }

                        processed_data = config_flow._process_dynamic_config(
                            mock_user_input, template_data
                        )
                        template_registers = processed_data["sensors"]
                        template_calculated = processed_data["calculated"]
                        template_controls = processed_data["controls"]
                    else:
                        template_registers = template_data.get("sensors", [])
                        template_calculated = template_data.get("calculated", [])
                        template_controls = template_data.get("controls", [])

                    # Update entity registry for all entities from this template
                    all_template_entities = (
                        template_registers + template_calculated + template_controls
                    )

                    for entity_def in all_template_entities:
                        unique_id = entity_def.get("unique_id")
                        if not unique_id:
                            continue

                        # Construct entity_id (try all platforms)
                        entity_id_candidates = [
                            f"sensor.{prefix}_{unique_id}",
                            f"number.{prefix}_{unique_id}",
                            f"select.{prefix}_{unique_id}",
                            f"switch.{prefix}_{unique_id}",
                            f"button.{prefix}_{unique_id}",
                            f"text.{prefix}_{unique_id}",
                            f"binary_sensor.{prefix}_{unique_id}",
                        ]

                        entity_entry = None
                        for candidate in entity_id_candidates:
                            entity_entry = entity_registry.async_get(candidate)
                            if entity_entry:
                                break

                        if not entity_entry:
                            continue

                        # Get new attributes from template
                        new_group = get_entity_mm_group(entity_def)
                        new_template = entity_def.get("template")

                        # Get current attributes
                        current_capabilities = entity_entry.capabilities or {}
                        current_extra = entity_entry.original_device_class

                        # Build updated attributes
                        updates: dict[str, Any] = {}

                        # Update capabilities with new group/template if changed
                        needs_update = False

                        # Check if group changed
                        if new_group:
                            # Group is stored in the entity's state attributes, not in registry
                            # We need to update it in a different way
                            needs_update = True

                        if needs_update:
                            # Update the entity in registry
                            # Note: mm_group is set at entity creation time in extra_state_attributes
                            # We can't directly update them in the registry
                            # Instead, we need to trigger entity re-creation

                            _LOGGER.debug(
                                "📝 Entity %s needs attribute update (mm_group: %s, template: %s)",
                                entity_entry.entity_id,
                                new_group,
                                new_template,
                            )
                            updated_entities += 1

                    # Update the config entry data with new template data
                    new_data = dict(config_entry.data)
                    new_data["registers"] = template_registers
                    new_data["calculated_entities"] = template_calculated
                    new_data["controls"] = template_controls
                    new_data["template_version"] = template_data.get("version", 1)

                    hass.config_entries.async_update_entry(config_entry, data=new_data)

                    updated_entries += 1

                    _LOGGER.info(
                        "✅ Template '%s' reloaded: %d registers, %d calculated, %d controls",
                        template_name,
                        len(template_registers),
                        len(template_calculated),
                        len(template_controls),
                    )

            except (ServiceValidationError, HomeAssistantError):
                raise
            except Exception as err:
                raise action_error(
                    HomeAssistantError,
                    "template_load_failed",
                    template=template_name,
                ) from err

        # Reload the integration to apply changes
        if updated_entries > 0:
            _LOGGER.info(
                "🔄 Reloading integration to apply changes (%d entries, %d entities updated)",
                updated_entries,
                updated_entities,
            )

            # Set reload flag to prevent Modbus connection from being closed
            hass.data[DOMAIN]["_reload_in_progress"] = True

            try:
                # Reload all config entries that were updated
                for entry in hass.config_entries.async_entries(DOMAIN):
                    if entry_id_filter and entry.entry_id != entry_id_filter:
                        continue

                    try:
                        _LOGGER.info(
                            "🔄 Reloading entry %s (Modbus connection stays alive)",
                            entry.entry_id,
                        )
                        await hass.config_entries.async_reload(entry.entry_id)
                        _LOGGER.info(
                            "✅ Config entry %s reloaded successfully - no connection interruption",
                            entry.entry_id,
                        )
                    except Exception as err:
                        raise action_error(
                            HomeAssistantError, "service_failed"
                        ) from err
            finally:
                # Clear reload flag
                hass.data[DOMAIN]["_reload_in_progress"] = False
                _LOGGER.info(
                    "✅ Template reload completed - Modbus connection was maintained throughout"
                )

                # Create notification with results
                message = f"Template reload completed successfully!\n\n"
                message += f"Updated entries: {updated_entries}\n"
                message += f"Updated entities: {updated_entities}\n\n"
                message += "Entity attributes (name, icon, etc.) have been refreshed."

                await hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {
                        "title": "Modbus Manager - Template Reload",
                        "message": message,
                        "notification_id": "modbus_reload_templates",
                    },
                )
        elif entry_id_filter:
            known = any(
                entry.entry_id == entry_id_filter
                for entry in hass.config_entries.async_entries(DOMAIN)
            )
            if not known:
                raise action_error(
                    ServiceValidationError, "unknown_entry", entry_id=entry_id_filter
                )
            raise action_error(
                ServiceValidationError, "no_template", entry_id=entry_id_filter
            )
        else:
            _LOGGER.debug("No templates were updated")

    async def read_device_identification_service(
        call: ServiceCall,
    ) -> dict[str, Any] | None:
        """Read Modbus FC43 via a short-lived connection (TCP/RTU diagnostic)."""
        data: dict[str, Any] = dict(call.data or {})
        notify = bool(data.get("notify", True))

        try:
            params, error = parse_identification_service_params(
                data,
                default_port=DEFAULT_PORT,
                default_slave=DEFAULT_SLAVE,
                default_timeout=DEFAULT_TIMEOUT,
            )
            if error or params is None:
                raise action_error(
                    ServiceValidationError,
                    "invalid_parameters",
                    error=error or "Invalid service parameters",
                )

            target = params["target"]
            slave_id = params["slave_id"]
            read_code_name = params["read_code_name"]
            objects = await async_read_device_identification_probe(hass, params)
            log_identification(target, slave_id, read_code_name, objects)

            message = format_identification_message(
                target, slave_id, read_code_name, objects
            )
            if notify:
                safe_target = (
                    target.replace(".", "_")
                    .replace(":", "_")
                    .replace("/", "_")
                    .replace(" ", "_")
                )
                await hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {
                        "title": "Modbus Manager — Device identification",
                        "message": message,
                        "notification_id": f"modbus_fc43_{safe_target}_{slave_id}",
                    },
                )

            response: dict[str, Any] = {
                "connection_type": params["connection_type"],
                "slave_id": slave_id,
                "read_code": read_code_name,
                "message_wait_milliseconds": params["message_wait_milliseconds"],
                "message": message,
                "objects": {f"0x{oid:02X}": value for oid, value in objects.items()},
            }
            if params["connection_type"] == "serial":
                response.update(
                    {
                        "serial_port": params["serial_port"],
                        "baudrate": params["baudrate"],
                        "data_bits": params["data_bits"],
                        "stop_bits": params["stop_bits"],
                        "parity": params["parity_name"],
                    }
                )
            else:
                response.update(
                    {
                        "host": params["host"],
                        "port": params["port"],
                    }
                )
            return response
        except DeviceIdentificationError as exc:
            raise action_error(
                HomeAssistantError,
                "device_identification_failed",
                error=str(exc),
            ) from exc
        except (ServiceValidationError, HomeAssistantError):
            raise
        except Exception as exc:
            raise action_error(HomeAssistantError, "service_failed") from exc

    async def export_generic_device_service(
        call: ServiceCall,
    ) -> dict[str, Any] | None:
        """Write a Generic Device as a YAML template (custom dir + signed download)."""
        from .device_utils import build_device_entry_id
        from .generic_device import (
            async_export_generic_device,
            async_notify_generic_export,
            is_generic_device_template,
        )

        entry_id = call.data.get("entry_id")
        device_entry_id = call.data.get("device_entry_id")
        prefix_filter = str(call.data.get("prefix") or "").strip()

        matches: list[tuple[Any, dict[str, Any]]] = []
        for entry in hass.config_entries.async_entries(DOMAIN):
            if entry_id and entry.entry_id != entry_id:
                continue
            devices = entry.data.get("devices") or []
            if not isinstance(devices, list):
                continue
            for device in devices:
                if not isinstance(device, dict):
                    continue
                if not is_generic_device_template(device.get("template")):
                    continue
                if (
                    prefix_filter
                    and str(device.get("prefix") or "").strip() != prefix_filter
                ):
                    continue
                did = device.get("device_entry_id") or build_device_entry_id(device)
                if device_entry_id and did != device_entry_id:
                    continue
                matches.append((entry, device))

        if not matches:
            raise action_error(
                ServiceValidationError,
                "unknown_device",
                device_id=prefix_filter or entry_id or "generic",
            )
        if len(matches) > 1:
            raise action_error(ServiceValidationError, "ambiguous_device")
        _entry, device = matches[0]
        try:
            result = await async_export_generic_device(hass, device)
            await async_notify_generic_export(
                hass, result, str(device.get("prefix") or "generic")
            )
            return result
        except (ServiceValidationError, HomeAssistantError):
            raise
        except Exception as exc:
            raise action_error(HomeAssistantError, "service_failed") from exc

    # services.yaml lists the fields. The helper's default schema rejects them.
    admin_schema = vol.Schema({}, extra=vol.ALLOW_EXTRA)
    async_register_admin_service(
        hass, DOMAIN, "performance_monitor", performance_monitor_service, admin_schema
    )
    async_register_admin_service(
        hass, DOMAIN, "performance_reset", performance_reset_service, admin_schema
    )
    async_register_admin_service(
        hass, DOMAIN, "add_entity_prefix", add_entity_prefix_service, admin_schema
    )
    async_register_admin_service(
        hass, DOMAIN, "reload_templates", reload_templates_service, admin_schema
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_READ_DEVICE_IDENTIFICATION,
        read_device_identification_service,
        admin_schema,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_EXPORT_GENERIC_DEVICE,
        export_generic_device_service,
        admin_schema,
    )

    _LOGGER.debug("Modbus Manager services registered successfully")
