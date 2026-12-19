"""Modbus Coordinator for centralized data management."""

from __future__ import annotations

import asyncio
import json
import re
import struct
from datetime import timedelta
from functools import partial
from typing import Any, Callable, Dict, List, Optional

from homeassistant.components.modbus.const import (
    CALL_TYPE_REGISTER_HOLDING,
    CALL_TYPE_REGISTER_INPUT,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DOMAIN,
    POST_WRITE_SETTLE_SECONDS,
    POST_WRITE_SETTLE_WINET_SECONDS,
    EntityIdStrategy,
)
from .device_utils import (
    apply_version_replacements,
    async_ensure_hub_connected,
    async_get_registry_device,
    build_device_entry_id,
    clean_firmware_version_string,
    collect_version_replacements,
    create_device_info_dict,
    entity_allowed_for_protocol,
    generate_unique_id,
    hub_device_identifier,
    hub_is_connected,
    replace_template_placeholders,
    resolve_device_role_type,
    resolve_entity_id_strategy,
    resolve_firmware_profile_version,
    template_enabled_by_default,
    via_device_tuple,
)
from .generic_device import (
    GenericRegisterError,
    is_generic_device_template,
    template_from_generic_device,
)
from .keepalive import KEEPALIVE_KEY, KeepaliveManager
from .logger import ModbusManagerLogger
from .modbus_utils import (
    decode_string_registers,
    is_valid_modbus_address,
    registers_to_bytes,
)
from .performance_monitor import PerformanceMonitor
from .poll_filter import registers_enabled_for_poll
from .register_optimizer import RegisterOptimizer

# Maps smaller than this stay on the loop. Larger optimize/decode steps
# run in the executor so a full inverter poll does not block Home Assistant.
_EXECUTOR_MIN_REGISTERS = 24
from .runtime_data import ModbusManagerConfigEntry
from .scan_groups import (
    SCAN_GROUPS,
    annotate_entity_buckets,
    annotate_register_scan_timing,
    device_option_lookup,
    scan_group_seconds_from_config,
    seconds_until_next_due,
    stored_entry_value,
)
from .sunspec_utils import (
    calculate_sunspec_register_address,
    detect_sunspec_model_addresses,
)
from .template_loader import _evaluate_condition, get_template_by_name
from .value_processor import matches_nan_value, process_register_value

_LOGGER = ModbusManagerLogger(__name__)


def filter_by_firmware_version(entities: list, firmware_version: str) -> list:
    """Filter entities based on firmware version requirements.

    This function filters entities based on firmware version requirements.
    Entities with firmware_min_version that is higher than the current firmware
    version will be excluded.

    Args:
        entities: List of entities to filter
        firmware_version: Current firmware version string

    Returns:
        Filtered list of entities
    """
    try:
        from packaging import version

        filtered_entities = []
        for entity in entities:
            firmware_min_version = entity.get("firmware_min_version")
            if firmware_min_version:
                try:
                    # Compare firmware versions
                    current_ver = version.parse(firmware_version)
                    min_ver = version.parse(firmware_min_version)
                    if current_ver < min_ver:
                        _LOGGER.debug(
                            "Excluding entity due to firmware version: %s (requires: %s, current: %s)",
                            entity.get("name", "unknown"),
                            firmware_min_version,
                            firmware_version,
                        )
                        continue
                except version.InvalidVersion:
                    # Fallback to string comparison for non-semantic versions
                    if firmware_version < firmware_min_version:
                        _LOGGER.debug(
                            "Excluding entity due to firmware version (string): %s (requires: %s, current: %s)",
                            entity.get("name", "unknown"),
                            firmware_min_version,
                            firmware_version,
                        )
                        continue

            filtered_entities.append(entity)

        return filtered_entities

    except Exception as e:
        _LOGGER.error("Error in firmware filtering: %s", str(e))
        return entities


class ModbusCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Central coordinator for all Modbus data."""

    def __init__(
        self,
        hass: HomeAssistant,
        hub: Any,
        device_config: dict[str, Any],
        entry: ModbusManagerConfigEntry,
    ) -> None:
        """Initialize the Modbus coordinator."""
        self.hub = hub
        self.device_config = device_config
        self.entry = entry
        self.register_data: dict[str, Any] = {}
        self.template_processor = None
        self.register_optimizer = RegisterOptimizer()
        self.performance_monitor = PerformanceMonitor()

        # Cache for processed entities (loaded once at startup, reused on every update)
        # Structured dict: {"sensors": [...], "controls": [...], "calculated": [...], "binary_sensors": [...]}
        self._cached_entities: dict[str, list[dict[str, Any]]] | None = None
        self._cached_registers_by_scan_group: dict[str, list[dict[str, Any]]] = {}
        self._poll_cache_ready = False
        self._unsub_registry = None
        self._cache_initialized = False
        self._cache_signature: str | None = None
        self._cache_generation = 0
        self._entity_cache_lock = asyncio.Lock()
        self._logged_dynamic_config_sources: set[str] = set()
        self._scan_group_seconds = scan_group_seconds_from_config(
            entry.data, getattr(entry, "options", None)
        )

        # Track when each Fast/Medium/Slow group was last updated
        self._last_update_time: dict[str, float] = {}

        # Connection retry state (avoid log spam)
        self._next_connect_attempt = 0.0
        self._connect_retry_interval = 60.0
        self._connect_failure_logged = False

        # Flag to indicate if coordinator is being unloaded
        self._is_unloading = False

        # Serialize Modbus reads/writes; writes hold through post-write settle delay
        self._modbus_io_lock = asyncio.Lock()

        # Cyclic writes for controls with a device-side timeout (opt-in per template)
        self.keepalive = KeepaliveManager(self)

        from .repairs import RangeFailureTracker

        self.range_failures = RangeFailureTracker()
        self._defer_listener_update = False
        self._listeners_pending = False

        # Registers are not grouped yet. Use the soonest configured cadence
        # (default Fast = 10s), then _reschedule_for_next_due after each poll.
        update_interval = timedelta(
            seconds=seconds_until_next_due(
                last_update_time={},
                scan_group_seconds=self._scan_group_seconds,
                populated_groups=(),
                now=0.0,
            )
        )

        super().__init__(
            hass,
            _LOGGER,
            name=f"Modbus Coordinator {entry.data.get('prefix', 'unknown')}",
            update_interval=update_interval,
        )

        _LOGGER.debug(
            "ModbusCoordinator initialized for %s with update interval %s",
            entry.data.get("prefix", "unknown"),
            update_interval,
        )
        registry_event = getattr(
            er, "EVENT_ENTITY_REGISTRY_UPDATED", "entity_registry_updated"
        )
        self._unsub_registry = self.hass.bus.async_listen(
            registry_event,
            self._async_entity_registry_updated,
        )

    @callback
    def async_update_listeners(self) -> None:
        """Notify listeners now, or defer that work until the refresh can yield."""
        if self._defer_listener_update:
            self._listeners_pending = True
            return
        super().async_update_listeners()

    async def async_update_listeners_yielding(self) -> None:
        """Notify listeners and give the event loop a turn after each one."""
        for update_callback, _ in list(self._listeners.values()):
            try:
                update_callback()
            except Exception:
                self.logger.exception(
                    "Unexpected error updating listener %s for %s",
                    id(update_callback),
                    self.name,
                )
            await asyncio.sleep(0)

    async def _async_refresh(self, *args: Any, **kwargs: Any) -> None:
        """Refresh data, then update entities without holding the event loop."""
        self._defer_listener_update = True
        self._listeners_pending = False
        try:
            await super()._async_refresh(*args, **kwargs)
        finally:
            self._defer_listener_update = False
        if self._listeners_pending:
            self._listeners_pending = False
            await self.async_update_listeners_yielding()

    def invalidate_poll_cache(self) -> None:
        """Rebuild Fast/Medium/Slow ranges on the next poll (no entry reload)."""
        self._cached_registers_by_scan_group = {}
        self._poll_cache_ready = False

    def invalidate_cache(self) -> None:
        """Invalidate the entity cache (e.g., when template is reloaded)."""
        _LOGGER.debug("Invalidating entity cache")
        self._cache_generation += 1
        self._cached_entities = None
        self.invalidate_poll_cache()
        self._last_update_time = {}
        self._cache_initialized = False
        self._cache_signature = None
        self._logged_dynamic_config_sources = set()

    def _build_cache_signature(self) -> str:
        """Build a lightweight signature for config that affects entity composition."""
        devices = self.entry.data.get("devices", [])
        signature_payload = {
            "devices": devices if isinstance(devices, list) else [],
            "selected_model": self.entry.data.get("selected_model"),
            "connection_type": self.entry.data.get("connection_type"),
            "meter_type": self.entry.data.get("meter_type"),
            "battery_config": stored_entry_value(
                self.entry.data, self.entry.options, "battery_config"
            ),
            "firmware_version": self.entry.data.get("firmware_version"),
            "phases": stored_entry_value(self.entry.data, self.entry.options, "phases"),
            "mppt_count": stored_entry_value(
                self.entry.data, self.entry.options, "mppt_count"
            ),
            "string_count": stored_entry_value(
                self.entry.data, self.entry.options, "string_count"
            ),
            "modules": stored_entry_value(
                self.entry.data, self.entry.options, "modules"
            ),
            "entity_ids_without_prefix": self.entry.data.get(
                "entity_ids_without_prefix"
            ),
            "entity_id_strategy_by_device": [
                (
                    d.get("device_entry_id"),
                    (
                        device_option_lookup(
                            d, self.entry.options, "entity_id_strategy"
                        )[1]
                        if device_option_lookup(
                            d, self.entry.options, "entity_id_strategy"
                        )[0]
                        else d.get("entity_id_strategy")
                    ),
                )
                for d in (devices if isinstance(devices, list) else [])
                if isinstance(d, dict)
            ],
            "device_tunables": dict(self.entry.options or {}).get("device_tunables"),
            "scan_group_fast": self.entry.data.get("scan_group_fast"),
            "scan_group_medium": self.entry.data.get("scan_group_medium"),
            "scan_group_slow": self.entry.data.get("scan_group_slow"),
        }
        return json.dumps(signature_payload, sort_keys=True, default=str)

    def _resolve_device_or_entry_value(
        self,
        device: Dict[str, Any],
        key: str,
        default: Any = None,
    ) -> tuple[Any, str]:
        """Resolve value with priority: options -> device -> entry data -> default."""
        found, opted = device_option_lookup(
            device, getattr(self.entry, "options", None), key
        )
        if found:
            return opted, "options"
        if key in device:
            return device.get(key), "device"
        if key in self.entry.data:
            return self.entry.data.get(key), "entry"
        return default, "default"

    def mark_as_unloading(self) -> None:
        """Mark coordinator as unloading to stop further updates."""
        _LOGGER.debug("Marking coordinator as unloading")
        self._is_unloading = True
        # Stop cyclic writes without a final write; the device falls back on its own
        self.keepalive.stop_all("unload")
        unsub = self._unsub_registry
        self._unsub_registry = None
        if unsub:
            unsub()
        self.invalidate_cache()

    def _resolve_post_write_settle_ms(self) -> int | None:
        """Return configured post-write settle in ms, or None for legacy auto mode."""
        value = stored_entry_value(
            self.entry.data,
            getattr(self.entry, "options", None),
            "post_write_settle_milliseconds",
            None,
        )
        if value is None:
            return None
        return int(value)

    def _post_write_settle_seconds(self) -> float:
        """Return post-write settle delay in seconds."""
        configured_ms = self._resolve_post_write_settle_ms()
        if configured_ms is not None:
            return max(0, configured_ms) / 1000.0

        connection_type = self.entry.data.get("connection_type", "LAN")
        devices = self.entry.data.get("devices", [])
        if isinstance(devices, list):
            for device in devices:
                if isinstance(device, dict) and device.get("connection_type"):
                    connection_type = device["connection_type"]
                    break
        if str(connection_type or "LAN").strip().upper() == "WINET":
            return POST_WRITE_SETTLE_WINET_SECONDS
        return POST_WRITE_SETTLE_SECONDS

    async def async_pb_write(
        self,
        slave_id: int,
        address: int,
        value: Any,
        call_type: str,
        *,
        refresh: bool = True,
        guard: Optional[Callable[[], bool]] = None,
    ) -> bool:
        """Write a Modbus register with IO lock and post-write settle delay.

        ``guard`` is evaluated after the IO lock is acquired, right before the
        request is sent; if it returns False nothing is written (used by
        keepalive so queued writes cannot run after a stop or unload).
        """
        settle_s = self._post_write_settle_seconds()
        success = False
        async with self._modbus_io_lock:
            if guard is not None and (self._is_unloading or not guard()):
                return False
            result = await self.hub.async_pb_call(
                slave_id,
                address,
                value,
                call_type,
            )
            if result:
                if settle_s > 0:
                    await asyncio.sleep(settle_s)
                success = True
                if refresh:
                    await self._async_read_written_register(slave_id, address)
        if success and refresh:
            await self.async_update_listeners_yielding()
        return success

    def _disabled_unique_ids(self) -> set[str]:
        """unique_id values disabled in the entity registry for this hub."""
        registry = er.async_get(self.hass)
        disabled: set[str] = set()
        for entity_entry in registry.entities.values():
            if entity_entry.config_entry_id != self.entry.entry_id:
                continue
            if not entity_entry.disabled:
                continue
            unique_id = str(entity_entry.unique_id or "").strip()
            if unique_id:
                disabled.add(unique_id)
        return disabled

    @callback
    def _async_entity_registry_updated(self, event: Event) -> None:
        """Rebuild poll ranges when the user enables or disables an entity."""
        if self._is_unloading:
            return
        data = event.data or {}
        action = data.get("action")
        entity_id = data.get("entity_id")
        if action == "update":
            changes = data.get("changes") or {}
            if "disabled_by" not in changes:
                return
        elif action != "create":
            return
        registry = er.async_get(self.hass)
        entity_entry = registry.async_get(entity_id) if entity_id else None
        if entity_entry is None or entity_entry.config_entry_id != self.entry.entry_id:
            return
        if action == "create" and not entity_entry.disabled:
            return
        self.invalidate_poll_cache()

    async def _ensure_register_interval_cache(self) -> None:
        """Build Fast/Medium/Slow register cache if not yet initialized."""
        if self._poll_cache_ready:
            return

        entities_dict = await self._collect_all_registers()
        sensors = entities_dict.get("sensors", [])
        controls = entities_dict.get("controls", [])
        binary_sensors = entities_dict.get("binary_sensors", [])
        binary_sensors_with_address = [
            b for b in binary_sensors if is_valid_modbus_address(b.get("address"))
        ]
        all_registers = sensors + controls + binary_sensors_with_address
        disabled_ids = self._disabled_unique_ids()
        poll_registers = registers_enabled_for_poll(all_registers, disabled_ids)
        skipped = len(all_registers) - len(poll_registers)
        if skipped:
            _LOGGER.debug(
                "Skipping %d HA-disabled entities in Modbus poll",
                skipped,
            )

        self._cached_registers_by_scan_group = self._group_registers_by_scan_group(
            poll_registers
        )
        self._poll_cache_ready = True
        self._reschedule_for_next_due()

    def _find_registers_for_io(
        self, slave_id: int, address: int
    ) -> List[Dict[str, Any]]:
        """Return cached register configs matching a Modbus slave/address."""
        matches: List[Dict[str, Any]] = []
        for registers in self._cached_registers_by_scan_group.values():
            for register in registers:
                if register.get("address") != address:
                    continue
                if int(register.get("slave_id", 1)) != int(slave_id):
                    continue
                matches.append(register)
        return matches

    async def _async_read_written_register(self, slave_id: int, address: int) -> None:
        """Read register(s) immediately after a control write (bypass scan_interval)."""
        if self._is_unloading or not hub_is_connected(self.hub):
            return

        await self._ensure_register_interval_cache()
        registers = self._find_registers_for_io(slave_id, address)
        if not registers:
            _LOGGER.debug(
                "No register entities cached for slave_id=%s address=%s after write",
                slave_id,
                address,
            )
            return

        optimized_ranges = await self._async_optimize_registers(registers)
        for range_obj in optimized_ranges:
            try:
                data = await self._read_register_range(range_obj)
                if data:
                    await self._async_distribute_data(data, range_obj)
            except Exception as e:
                _LOGGER.debug(
                    "Post-write read failed for slave_id=%s address=%s: %s",
                    slave_id,
                    address,
                    str(e),
                )

    async def _async_update_data(self) -> Dict[str, Any]:
        """Fetch register data with respect to individual scan intervals."""
        # Stop updates if coordinator is being unloaded
        if self._is_unloading:
            _LOGGER.debug("Coordinator is unloading, skipping update")
            return self.register_data

        operation_id = None
        try:
            # Ensure hub is connected (HA standard: UpdateFailed when offline)
            if not hub_is_connected(self.hub):
                now = asyncio.get_running_loop().time()
                if now >= self._next_connect_attempt:
                    self._next_connect_attempt = now + self._connect_retry_interval
                    connect_timeout = stored_entry_value(
                        self.entry.data,
                        getattr(self.entry, "options", None),
                        "timeout",
                        5,
                    )
                    if await async_ensure_hub_connected(self.hub, connect_timeout):
                        self._connect_failure_logged = False
                        _LOGGER.info("Modbus hub reconnected successfully")
                    else:
                        if not self._connect_failure_logged:
                            _LOGGER.info(
                                "Modbus hub not connected; entities will be unavailable until reconnected"
                            )
                            self._connect_failure_logged = True
                        raise UpdateFailed("Modbus hub not connected")
                else:
                    raise UpdateFailed("Modbus hub not connected")

            # Start performance monitoring
            operation_id = self.performance_monitor.start_operation(
                device_id=self.entry.data.get("prefix", "unknown"),
                operation_type="coordinator_update",
            )

            # 1. Group registers by scan_group if not cached
            self._refresh_scan_group_seconds()
            await self._ensure_register_interval_cache()

            # 2–3. Due Fast/Medium/Slow groups; optimize each group separately.
            # The grouping itself is CPU work and runs off the loop for large maps.
            due_groups = self._due_scan_groups()
            cycle_started = asyncio.get_running_loop().time()
            grouped = {
                group: list(self._cached_registers_by_scan_group.get(group) or [])
                for group in due_groups
            }
            registers_to_read, optimized_ranges = await self._async_optimize_due_groups(
                grouped
            )

            # Update operation with register count
            total_registers = len(registers_to_read) if registers_to_read else 0
            device_id = self.entry.data.get("prefix", "unknown")
            device_metrics = self.performance_monitor.devices.get(device_id)
            if device_metrics and device_metrics.operations:
                # Update the last operation (the one we just started)
                for op in reversed(device_metrics.operations):
                    if op.end_time is None:  # Still running
                        op.register_count = total_registers
                        break

            if not registers_to_read:
                _LOGGER.debug("No registers due for update at this time")
                self._reschedule_for_next_due()
                self.performance_monitor.end_operation(
                    device_id=self.entry.data.get("prefix", "unknown"),
                    operation_id=operation_id,
                    success=True,
                )
                return self.register_data

            # Calculate total bytes that will be transferred (2 bytes per register)
            total_bytes = sum(
                range_obj.register_count * 2 for range_obj in optimized_ranges
            )

            _LOGGER.debug(
                "Reading %d registers in %d optimized ranges",
                len(registers_to_read),
                len(optimized_ranges),
            )

            # 4. Read all data in minimal calls (queued behind in-flight writes)
            async with self._modbus_io_lock:
                for range_obj in optimized_ranges:
                    try:
                        data = await self._read_register_range(range_obj)
                        if data:
                            await self._async_distribute_data(data, range_obj)
                        self._note_range_read(range_obj, success=bool(data))
                    except Exception as e:
                        # Fallback log if _read_register_range raised (normally it catches all)
                        register_type = (
                            range_obj.registers[0].get("input_type", "holding")
                            if range_obj.registers
                            else "unknown"
                        )
                        entity_list = self._get_register_range_debug_info(range_obj)
                        _LOGGER.error(
                            "Error reading %s register range %d-%d: %s. "
                            "Entities affected: [%s]",
                            register_type,
                            range_obj.start_address,
                            range_obj.end_address,
                            str(e),
                            entity_list,
                        )
                        self._note_range_read(range_obj, success=False)

            # 5. Stamp due groups at cycle start so I/O time is not added
            # on top of the configured Fast/Medium/Slow interval.
            for group in due_groups:
                self._last_update_time[group] = cycle_started
            self._reschedule_for_next_due()

            # 5.5. Update device firmware from register if available
            await self._update_device_firmware_from_register()

            # 6. Update performance metrics with optimization stats
            # Update the operation with optimization metrics before ending
            device_metrics = self.performance_monitor.devices.get(device_id)
            if device_metrics and device_metrics.operations:
                # Find the last operation that's still running
                for op in reversed(device_metrics.operations):
                    if op.end_time is None:  # Still running
                        op.bytes_transferred = total_bytes
                        op.optimized_ranges_count = len(optimized_ranges)
                        break

            self.performance_monitor.end_operation(
                device_id=device_id,
                operation_id=operation_id,
                success=True,
            )

            #  _LOGGER.debug(
            #      "Coordinator update completed. Data keys: %s",
            #      list(self.register_data.keys()),
            #  )

            return self.register_data

        except UpdateFailed:
            # A lost hub must not keep the startup cadence. Next wake is the
            # next due group (or the soonest configured group when none is known).
            self._reschedule_for_next_due()
            # UpdateFailed is handled by DataUpdateCoordinator; avoid extra log spam here
            if operation_id is not None:
                self.performance_monitor.end_operation(
                    device_id=self.entry.data.get("prefix", "unknown"),
                    operation_id=operation_id,
                    success=False,
                    error_message="update_failed",
                )
            raise
        except Exception as e:
            _LOGGER.error("Error in coordinator update: %s", str(e))
            self._reschedule_for_next_due()
            if operation_id is not None:
                self.performance_monitor.end_operation(
                    device_id=self.entry.data.get("prefix", "unknown"),
                    operation_id=operation_id,
                    success=False,
                    error_message=str(e),
                )
            raise UpdateFailed(f"Error updating coordinator: {e}")

    def _empty_entity_buckets(self) -> Dict[str, List[Dict[str, Any]]]:
        """Entity buckets used when collection fails or the config has no devices."""
        return {
            "sensors": [],
            "controls": [],
            "calculated": [],
            "binary_sensors": [],
        }

    def _entity_cache_matches(self) -> bool:
        """True when the cached entity set still matches the config entry."""
        if not self._cache_initialized or self._cached_entities is None:
            return False
        if self._cache_signature is None:
            return False
        return self._cache_signature == self._build_cache_signature()

    async def _collect_all_registers(self) -> Dict[str, List[Dict[str, Any]]]:
        """Collect all entities using devices array structure.

        Concurrent callers share one build. The second waits on the lock and
        then uses the cache the first caller published.

        Returns a structured dict with entity categories:
        {
            "sensors": [...],           # type="sensor", address >= 0
            "controls": [...],          # type in ["number", "select", "switch", "button", "text"], address >= 0
            "calculated": [...],        # type="calculated", kein address
            "binary_sensors": [...]      # type="binary_sensor", kein address
        }
        """
        try:
            return await self._collect_all_registers_locked()
        except Exception as err:
            _LOGGER.error("Error collecting entities: %s", str(err))
            return self._empty_entity_buckets()

    async def _collect_all_registers_locked(self) -> Dict[str, List[Dict[str, Any]]]:
        """Build or reuse the entity cache. Callers use _collect_all_registers."""
        while True:
            if self._entity_cache_matches():
                entities = self._cached_entities or self._empty_entity_buckets()
                total_entities = (
                    len(entities.get("sensors", []))
                    + len(entities.get("controls", []))
                    + len(entities.get("calculated", []))
                    + len(entities.get("binary_sensors", []))
                )
                _LOGGER.debug(
                    "Using cached entities (%d total entities)", total_entities
                )
                return entities

            async with self._entity_cache_lock:
                if self._entity_cache_matches():
                    return self._cached_entities or self._empty_entity_buckets()

                current_signature = self._build_cache_signature()
                signature_changed = (
                    self._cache_signature is not None
                    and self._cache_signature != current_signature
                )
                if signature_changed:
                    _LOGGER.debug(
                        "Config signature changed for %s, rebuilding entity cache",
                        self.entry.entry_id,
                    )
                generation = self._cache_generation
                built = await self._build_entity_cache_unlocked()
                if generation != self._cache_generation:
                    continue
                if built is None:
                    return self._empty_entity_buckets()

                self._cached_entities = built
                entities = built
                self._cache_initialized = True
                self._cache_signature = current_signature
                if signature_changed:
                    self.invalidate_poll_cache()
                    self._last_update_time = {}
                total_entities = (
                    len(entities.get("sensors", []))
                    + len(entities.get("controls", []))
                    + len(entities.get("calculated", []))
                    + len(entities.get("binary_sensors", []))
                )
                _LOGGER.debug(
                    "Entity cache initialized with %d total entities (sensors: %d, controls: %d, calculated: %d, binary_sensors: %d)",
                    total_entities,
                    len(entities.get("sensors", [])),
                    len(entities.get("controls", [])),
                    len(entities.get("calculated", [])),
                    len(entities.get("binary_sensors", [])),
                )
                return entities

    async def _build_entity_cache_unlocked(
        self,
    ) -> Dict[str, List[Dict[str, Any]]] | None:
        """Load templates into entity buckets. None means do not cache the result."""
        try:
            devices = self.entry.data.get("devices")

            if not devices or not isinstance(devices, list):
                if not self._cache_initialized:
                    _LOGGER.debug(
                        "Converting legacy configuration to devices array format"
                    )
                devices = self._convert_legacy_to_devices_array()
                if not devices:
                    _LOGGER.error("Failed to convert legacy configuration")
                    return None

            if not self._cache_initialized:
                _LOGGER.debug("Initializing entity cache for %d devices", len(devices))
            entities = await self._collect_registers_from_devices(devices)
            annotate_entity_buckets(entities, self._scan_group_seconds)
            return entities

        except Exception as err:
            _LOGGER.error("Error collecting entities: %s", str(err))
            return None

    async def _collect_registers_from_devices(
        self, devices: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Collect registers from devices array structure.

        Returns a structured dict with entity categories:
        {
            "sensors": [...],           # type="sensor", address >= 0
            "controls": [...],          # type in ["number", "select", "switch", "button", "text"], address >= 0
            "calculated": [...],        # type="calculated", kein address
            "binary_sensors": [...]      # type="binary_sensor", kein address
        }
        """
        try:
            # Initialize structured entity collections
            all_sensors = []
            all_controls = []
            all_calculated = []
            all_binary_sensors = []
            keepalive_groups: Dict[str, Dict[str, Any]] = {}

            # Check if there's an SBR Battery device in the devices array
            # This is needed for backward compatibility with existing configurations
            has_sbr_battery = False
            for device in devices:
                template_name = device.get("template", "").lower()
                device_type = device.get("type", "").lower()
                if (
                    "sbr" in template_name
                    or "battery" in template_name
                    or device_type == "battery"
                ):
                    has_sbr_battery = True
                    _LOGGER.debug(
                        "Found SBR Battery device: %s (type: %s)",
                        template_name,
                        device_type,
                    )
                    break

            hub_config = self.entry.data.get("hub", {})
            host = hub_config.get("host") or self.entry.data.get("host", "unknown")
            port = hub_config.get("port") or self.entry.data.get("port", 502)

            device_count = len(devices)
            for device in devices:
                device_type = device.get("type", "inverter")
                template_name = device.get("template")
                prefix = device.get("prefix", "unknown")
                slave_id = device.get("slave_id", 1)
                selected_model = device.get("selected_model")
                if not selected_model and device_count == 1:
                    selected_model = self.entry.data.get("selected_model")
                    if selected_model:
                        _LOGGER.debug(
                            "Using selected_model from entry data for legacy device: %s",
                            selected_model,
                        )

                # Extract configuration from selected model if available
                model_config = await self._extract_config_from_model(
                    str(selected_model or ""), str(template_name or "")
                )

                if not template_name:
                    _LOGGER.warning(
                        "Device missing template name, skipping: %s", device
                    )
                    continue

                _LOGGER.debug(
                    "Processing device: %s (type: %s, prefix: %s, slave_id: %s, model: %s, fw: %s)",
                    template_name,
                    device_type,
                    prefix,
                    slave_id,
                    selected_model,
                    device.get("firmware_version", "unknown"),
                )

                template: dict[str, Any] | None
                if is_generic_device_template(template_name):
                    try:
                        template = template_from_generic_device(device)
                    except GenericRegisterError as err:
                        _LOGGER.error(
                            "Generic device %s has invalid registers: %s",
                            prefix,
                            err,
                        )
                        continue
                else:
                    template = await get_template_by_name(str(template_name))
                    if not template:
                        _LOGGER.error("Template %s not found for device", template_name)
                        continue

                # Build dynamic_config dict dynamically from template's dynamic_config section
                # This automatically includes ALL fields defined in the template (e.g., dual_channel_meter)
                template_dynamic_config = template.get("dynamic_config", {})
                dynamic_config: dict[str, Any] = {}
                dynamic_config_source = {}

                # 1. Load all available field names from template's dynamic_config section
                for field_name in template_dynamic_config.keys():
                    # Skip internal fields that are not user-configurable
                    if field_name in [
                        "valid_models",
                        "firmware_version",
                        "connection_type",
                        "battery_slave_id",
                    ]:
                        continue

                    # Options, then the device record, then legacy entry data, then the template default.
                    value, source = self._resolve_device_or_entry_value(
                        device, field_name, None
                    )
                    if source != "default":
                        dynamic_config[field_name] = value
                        dynamic_config_source[field_name] = source
                    elif isinstance(template_dynamic_config[field_name], dict):
                        default_value = template_dynamic_config[field_name].get(
                            "default"
                        )
                        if default_value is not None:
                            dynamic_config[field_name] = default_value
                            dynamic_config_source[field_name] = "default"

                # Add model_config values (from valid_models)
                dynamic_config.update(model_config)
                for key in model_config.keys():
                    dynamic_config_source[key] = "model"
                if selected_model:
                    dynamic_config["selected_model"] = selected_model
                    dynamic_config_source["selected_model"] = (
                        "device"
                        if "selected_model" in device
                        else (
                            "entry"
                            if selected_model == self.entry.data.get("selected_model")
                            else "model"
                        )
                    )

                # Add explicitly handled fields that might not be in template's dynamic_config
                for key in [
                    "battery_config",
                    "connection_type",
                    "firmware_version",
                    "entity_ids_without_prefix",
                    "entity_id_strategy",
                ]:
                    value, source = self._resolve_device_or_entry_value(
                        device, key, None
                    )
                    if value is not None:
                        dynamic_config[key] = value
                        dynamic_config_source[key] = source

                # Legacy iHomeManager: battery_enabled bool -> battery_config
                if (
                    isinstance(template_dynamic_config.get("battery_config"), dict)
                    and dynamic_config.get("battery_config", "none") == "none"
                ):
                    legacy_battery_enabled = device.get("battery_enabled")
                    if legacy_battery_enabled is True:
                        dynamic_config["battery_config"] = "battery"
                        dynamic_config_source[
                            "battery_config"
                        ] = "migrated_battery_enabled"

                # Calculate battery_enabled from battery_config for condition filtering
                battery_config = dynamic_config.get("battery_config", "none")
                # If battery_config is not set but we have an SBR Battery device, enable battery
                if battery_config == "none" and has_sbr_battery:
                    battery_config = "sbr_battery"
                    dynamic_config["battery_config"] = "sbr_battery"
                    dynamic_config_source["battery_config"] = "derived_sbr_detect"
                    _LOGGER.debug(
                        "Auto-detected SBR Battery - setting battery_enabled=True for device %s",
                        template_name,
                    )
                dynamic_config["battery_enabled"] = battery_config != "none"
                dynamic_config_source["battery_enabled"] = "derived"

                _LOGGER.debug(
                    "Built dynamic_config for %s: %s",
                    template_name,
                    {
                        k: v
                        for k, v in dynamic_config.items()
                        if k not in ["valid_models"]
                    },
                )

                # Log config source resolution once per device per cache lifecycle.
                device_log_id = device.get("device_entry_id") or (
                    f"{prefix}_{slave_id}_{template_name}"
                )
                if device_log_id not in self._logged_dynamic_config_sources:
                    _LOGGER.debug(
                        "Dynamic config source map for %s: %s",
                        device_log_id,
                        {
                            key: dynamic_config_source.get(key, "unknown")
                            for key in sorted(dynamic_config.keys())
                        },
                    )
                    self._logged_dynamic_config_sources.add(device_log_id)

                # Extract registers from template
                registers = template.get("sensors", [])
                controls = template.get("controls", [])
                calculated = template.get("calculated", [])
                binary_sensors = template.get("binary_sensors", [])
                original_counts = {
                    "sensors": len(registers),
                    "controls": len(controls),
                    "calculated": len(calculated),
                    "binary_sensors": len(binary_sensors),
                }

                # Apply firmware version filtering if specified (firmware_min_version parameter)
                firmware_version = device.get("firmware_version")
                firmware_version = resolve_firmware_profile_version(
                    firmware_version, template
                )
                if firmware_version:
                    registers = filter_by_firmware_version(registers, firmware_version)
                    controls = filter_by_firmware_version(controls, firmware_version)
                    calculated = filter_by_firmware_version(
                        calculated, firmware_version
                    )
                    binary_sensors = filter_by_firmware_version(
                        binary_sensors, firmware_version
                    )
                protocol_version = dynamic_config.get("protocol_version")
                if protocol_version:
                    registers = [
                        entity
                        for entity in registers
                        if entity_allowed_for_protocol(entity, protocol_version)
                    ]
                    controls = [
                        entity
                        for entity in controls
                        if entity_allowed_for_protocol(entity, protocol_version)
                    ]
                    calculated = [
                        entity
                        for entity in calculated
                        if entity_allowed_for_protocol(entity, protocol_version)
                    ]
                    binary_sensors = [
                        entity
                        for entity in binary_sensors
                        if entity_allowed_for_protocol(entity, protocol_version)
                    ]
                version_replacements = collect_version_replacements(
                    template_dynamic_config
                )
                if version_replacements:

                    def _apply_replacements(entities: list) -> list:
                        updated = []
                        for entity in entities:
                            entity = apply_version_replacements(
                                entity, firmware_version, version_replacements
                            )
                            entity = apply_version_replacements(
                                entity, protocol_version, version_replacements
                            )
                            updated.append(entity)
                        return updated

                    registers = _apply_replacements(registers)
                    controls = _apply_replacements(controls)
                    calculated = _apply_replacements(calculated)
                    binary_sensors = _apply_replacements(binary_sensors)
                firmware_counts = {
                    "sensors": len(registers),
                    "controls": len(controls),
                    "calculated": len(calculated),
                    "binary_sensors": len(binary_sensors),
                }

                # Apply generic model-based filtering (phases, mppt_count)
                if model_config:
                    _LOGGER.debug(
                        "Applying model-based filtering for %s with config: %s",
                        template_name,
                        {k: v for k, v in model_config.items() if v is not None},
                    )
                    registers = self._filter_by_model_config(registers, model_config)
                    controls = self._filter_by_model_config(controls, model_config)
                    calculated = self._filter_by_model_config(calculated, model_config)
                    binary_sensors = self._filter_by_model_config(
                        binary_sensors, model_config
                    )
                model_counts = {
                    "sensors": len(registers),
                    "controls": len(controls),
                    "calculated": len(calculated),
                    "binary_sensors": len(binary_sensors),
                }

                # Apply condition-based filtering (e.g., dual_channel_meter == true)
                # Filter using dynamic_config (automatically includes all template fields)
                registers = self._filter_by_conditions(registers, dynamic_config)
                controls = self._filter_by_conditions(controls, dynamic_config)
                calculated = self._filter_by_conditions(calculated, dynamic_config)
                binary_sensors = self._filter_by_conditions(
                    binary_sensors, dynamic_config
                )
                condition_counts = {
                    "sensors": len(registers),
                    "controls": len(controls),
                    "calculated": len(calculated),
                    "binary_sensors": len(binary_sensors),
                }

                _LOGGER.debug(
                    (
                        "Dynamic filtering summary for %s/%s (prefix=%s, slave=%s): "
                        "template=%s -> firmware=%s -> model=%s -> conditions=%s "
                        "(connection_type=%s, meter_type=%s, battery_config=%s)"
                    ),
                    template_name,
                    device_type,
                    prefix,
                    slave_id,
                    original_counts,
                    firmware_counts,
                    model_counts,
                    condition_counts,
                    dynamic_config.get("connection_type"),
                    dynamic_config.get("meter_type"),
                    dynamic_config.get("battery_config"),
                )

                # Calculate SunSpec addresses if template has SunSpec enabled
                sunspec_model_addresses = {}
                if template.get("sunspec_enabled"):
                    sunspec_models = template.get("sunspec_models", {})
                    if sunspec_models:
                        # Get user-provided SunSpec addresses from dynamic_config
                        user_sunspec_config = dynamic_config.get(
                            "sunspec_model_addresses", {}
                        )

                        # Determine input_type for SunSpec detection
                        # Check first register to determine if using input or holding registers
                        input_type = "holding"  # Default
                        if registers:
                            first_reg = registers[0]
                            reg_input_type = first_reg.get("input_type", "holding")
                            if reg_input_type == "input":
                                input_type = "input"

                        # Detect SunSpec model addresses
                        sunspec_model_addresses = await detect_sunspec_model_addresses(
                            hub=self.hub,
                            slave_id=slave_id,
                            sunspec_models=sunspec_models,
                            user_config=user_sunspec_config,
                            input_type=input_type,
                        )

                        _LOGGER.debug(
                            "Detected SunSpec model addresses for %s: %s",
                            template_name,
                            sunspec_model_addresses,
                        )

                        # Calculate SunSpec addresses for registers
                        for reg in registers:
                            sunspec_model = reg.get("sunspec_model")
                            sunspec_offset = reg.get("sunspec_offset")

                            if sunspec_model is not None and sunspec_offset is not None:
                                # Get model start address
                                model_start_address = sunspec_model_addresses.get(
                                    sunspec_model
                                )
                                if model_start_address:
                                    # Calculate actual address
                                    calculated_address = (
                                        calculate_sunspec_register_address(
                                            base_address=model_start_address,
                                            sunspec_offset=sunspec_offset,
                                            register_address=reg.get("address"),
                                        )
                                    )
                                    reg["address"] = calculated_address
                                    _LOGGER.debug(
                                        "Calculated SunSpec address for %s: Model %d, offset %d -> address %d",
                                        reg.get("name", "unknown"),
                                        sunspec_model,
                                        sunspec_offset,
                                        calculated_address,
                                    )
                                else:
                                    _LOGGER.warning(
                                        "SunSpec Model %d not found for register %s, using fallback address %d",
                                        sunspec_model,
                                        reg.get("name", "unknown"),
                                        reg.get("address"),
                                    )

                # Process entities with device-specific prefix
                entity_id_strategy = resolve_entity_id_strategy(dynamic_config)
                _LOGGER.info(
                    "Device %s: entity_id_strategy=%s (entity_ids_without_prefix raw=%s)",
                    template_name,
                    entity_id_strategy,
                    dynamic_config.get("entity_ids_without_prefix"),
                )
                processed_registers = self._process_entities_with_prefix(
                    registers, prefix, template_name, entity_id_strategy
                )
                processed_controls = self._process_entities_with_prefix(
                    controls, prefix, template_name, entity_id_strategy
                )
                processed_calculated = self._process_entities_with_prefix(
                    calculated, prefix, template_name, entity_id_strategy
                )
                processed_binary_sensors = self._process_entities_with_prefix(
                    binary_sensors, prefix, template_name, entity_id_strategy
                )

                # Create device info dict for this device
                device_entry_id = device.get(
                    "device_entry_id"
                ) or build_device_entry_id(device)
                config_subentry_id = None

                # Get firmware version from device config (fallback to template default)
                device_firmware_version = firmware_version or template.get(
                    "firmware_version", "1.0.0"
                )

                device_info = create_device_info_dict(
                    hass=self.hass,
                    host=host,
                    port=port,
                    slave_id=slave_id,
                    prefix=prefix,
                    template_name=template_name,
                    device_entry_id=device_entry_id,
                    firmware_version=device_firmware_version,
                    config_entry_id=self.entry.entry_id,
                    manufacturer=template.get("manufacturer"),
                    model=selected_model
                    or (
                        template.get("display_name")
                        if is_generic_device_template(template_name)
                        else None
                    ),
                    via_device=via_device_tuple(device, devices, host, port),
                )

                # Add type field, device info, and categorize entities
                # Sensors: registers with address >= 0, type="sensor"
                for register in processed_registers:
                    register["type"] = "sensor"
                    register["slave_id"] = slave_id
                    register["device_info"] = device_info
                    register["config_subentry_id"] = config_subentry_id
                    # Only add if it has a valid address (for Modbus reading)
                    if is_valid_modbus_address(register.get("address")):
                        all_sensors.append(register)

                # Controls: registers with address >= 0, type in ["number", "select", "switch", "button", "text"]
                for register in processed_controls:
                    register["slave_id"] = slave_id
                    register["device_info"] = device_info
                    register["config_subentry_id"] = config_subentry_id
                    # Type field should come from template and never be changed
                    if "type" not in register:
                        _LOGGER.error(
                            "Control %s (unique_id: %s) missing type field from template. This is a template error.",
                            register.get("name", "unknown"),
                            register.get("unique_id", "unknown"),
                        )
                        continue  # Skip this control as it's invalid

                    # Replace placeholders in max_value/min_value using both model_config and dynamic_config
                    # Supports: {{max_charge_power}}, {{max_discharge_power}}, {{max_ac_output_power}}
                    # Also supports dynamic_config values: {{max_current}}, {{phases}}, etc.
                    # Also supports calculations: {{max_charge_power * 0.5}} or {{max_current * 2}}
                    max_value = register.get("max_value")
                    min_value = register.get("min_value")

                    # Combine model_config and dynamic_config for placeholder replacement
                    # model_config contains values from valid_models (e.g., max_charge_power)
                    # dynamic_config contains all dynamic config values (e.g., max_current, phases)
                    placeholder_values = {}
                    if model_config:
                        placeholder_values.update(model_config)
                    if dynamic_config:
                        # Only add numeric values from dynamic_config (skip strings, booleans, etc.)
                        for key, value in dynamic_config.items():
                            if isinstance(value, (int, float)):
                                placeholder_values[key] = value

                    # Process max_value if it contains placeholders
                    if (
                        max_value
                        and isinstance(max_value, str)
                        and "{{" in max_value
                        and "}}" in max_value
                    ):
                        try:
                            # Extract expression inside {{ }}
                            pattern = r"\{\{([^}]+)\}\}"
                            match = re.search(pattern, max_value)

                            if match:
                                expression = match.group(1).strip()
                                unit = register.get("unit_of_measurement", "").lower()

                                # Replace placeholder keys in expression
                                # e.g., "max_charge_power * 0.5" -> "10600 * 0.5"
                                # e.g., "max_current" -> "16"
                                processed_expression = expression
                                for key, value in placeholder_values.items():
                                    if isinstance(value, (int, float)):
                                        # Replace whole word matches only (to avoid partial replacements)
                                        processed_expression = re.sub(
                                            r"\b" + re.escape(key) + r"\b",
                                            str(value),
                                            processed_expression,
                                        )

                                # Evaluate expression safely (only math operations allowed)
                                # Use a restricted eval environment for safety
                                allowed_names = {
                                    "__builtins__": {},
                                    "abs": abs,
                                    "round": round,
                                    "int": int,
                                    "float": float,
                                    "min": min,
                                    "max": max,
                                }
                                result = eval(  # nosec B307
                                    processed_expression, allowed_names
                                )

                                # Convert to appropriate unit if needed
                                # Power values in model_config are in W, but controls might be in kW
                                if unit == "kw" and any(
                                    k in expression
                                    for k in [
                                        "max_charge_power",
                                        "max_discharge_power",
                                        "max_ac_output_power",
                                    ]
                                ):
                                    # If original value was in W, convert to kW
                                    register["max_value"] = float(result) / 1000.0
                                else:
                                    register["max_value"] = float(result)

                                # Determine source for logging
                                source = "dynamic_config"
                                if model_config and any(
                                    k in expression for k in model_config.keys()
                                ):
                                    source = "model_config"

                                _LOGGER.debug(
                                    "Replaced placeholder {{%s}} with %.1f %s for %s (from %s)",
                                    expression,
                                    register["max_value"],
                                    unit,
                                    register.get("name", "unknown"),
                                    source,
                                )
                        except Exception as e:
                            _LOGGER.warning(
                                "Error replacing placeholder {{%s}} in max_value for %s: %s",
                                max_value,
                                register.get("name", "unknown"),
                                str(e),
                            )

                    # Process min_value if it contains placeholders
                    if (
                        min_value
                        and isinstance(min_value, str)
                        and "{{" in min_value
                        and "}}" in min_value
                    ):
                        try:
                            # Extract expression inside {{ }}
                            pattern = r"\{\{([^}]+)\}\}"
                            match = re.search(pattern, min_value)

                            if match:
                                expression = match.group(1).strip()

                                # Replace placeholder keys in expression
                                processed_expression = expression
                                for key, value in placeholder_values.items():
                                    if isinstance(value, (int, float)):
                                        processed_expression = re.sub(
                                            r"\b" + re.escape(key) + r"\b",
                                            str(value),
                                            processed_expression,
                                        )

                                # Evaluate expression safely
                                allowed_names = {
                                    "__builtins__": {},
                                    "abs": abs,
                                    "round": round,
                                    "int": int,
                                    "float": float,
                                    "min": min,
                                    "max": max,
                                }
                                result = eval(  # nosec B307
                                    processed_expression, allowed_names
                                )
                                register["min_value"] = float(result)

                                _LOGGER.debug(
                                    "Replaced placeholder {{%s}} in min_value with %.1f for %s",
                                    expression,
                                    register["min_value"],
                                    register.get("name", "unknown"),
                                )
                        except Exception as e:
                            _LOGGER.warning(
                                "Error replacing placeholder {{%s}} in min_value for %s: %s",
                                min_value,
                                register.get("name", "unknown"),
                                str(e),
                            )

                    # Replace {PREFIX} in max_value_from_register / min_value_from_register
                    for ref_field in [
                        "max_value_from_register",
                        "min_value_from_register",
                    ]:
                        ref_config = register.get(ref_field)
                        if (
                            ref_config
                            and isinstance(ref_config, str)
                            and "{PREFIX}" in ref_config
                        ):
                            register[ref_field] = replace_template_placeholders(
                                ref_config,
                                prefix,
                                slave_id,
                                0,
                                entity_id_strategy,
                                for_registry_unique_id=True,
                            )
                        elif ref_config and isinstance(ref_config, dict):
                            reg_uid = ref_config.get("register_unique_id")
                            if (
                                reg_uid
                                and isinstance(reg_uid, str)
                                and "{PREFIX}" in reg_uid
                            ):
                                ref_config = ref_config.copy()
                                ref_config[
                                    "register_unique_id"
                                ] = replace_template_placeholders(
                                    reg_uid,
                                    prefix,
                                    slave_id,
                                    0,
                                    entity_id_strategy,
                                    for_registry_unique_id=True,
                                )
                                register[ref_field] = ref_config

                    # Only add if it has a valid address (for Modbus reading)
                    if is_valid_modbus_address(register.get("address")):
                        if register.get(KEEPALIVE_KEY):
                            self._attach_keepalive_group(
                                register,
                                template.get("keepalive_groups") or {},
                                prefix,
                                device_info,
                                config_subentry_id,
                                keepalive_groups,
                            )
                        all_controls.append(register)

                # Calculated: entities without address, type="calculated"
                for register in processed_calculated:
                    register["type"] = "calculated"
                    register["slave_id"] = slave_id
                    register["device_info"] = device_info
                    register["device_prefix"] = prefix
                    register["config_subentry_id"] = config_subentry_id
                    # Replace placeholders in calculated entity templates (state, availability, icon, …)
                    for field in [
                        "state",
                        "availability",
                        "template",
                        "icon_template",
                        "source",
                    ]:
                        if field in register and isinstance(register[field], str):
                            register[field] = replace_template_placeholders(
                                register[field],
                                prefix,
                                slave_id,
                                0,
                                entity_id_strategy,
                                model_config,
                            )
                    all_calculated.append(register)

                # Binary sensors: entities without address, type="binary_sensor"
                for register in processed_binary_sensors:
                    register["type"] = "binary_sensor"
                    register["slave_id"] = slave_id
                    register["device_info"] = device_info
                    register["device_prefix"] = prefix
                    register["config_subentry_id"] = config_subentry_id
                    # Replace placeholders in binary sensor templates (state, availability, icon, …)
                    for field in [
                        "state",
                        "availability",
                        "template",
                        "icon_template",
                    ]:
                        if field in register and isinstance(register[field], str):
                            register[field] = replace_template_placeholders(
                                register[field],
                                prefix,
                                slave_id,
                                0,
                                entity_id_strategy,
                                model_config,
                            )
                    all_binary_sensors.append(register)

                _LOGGER.debug(
                    "Added %d entities for device %s (sensors: %d, controls: %d, calculated: %d, binary_sensors: %d)",
                    len(processed_registers)
                    + len(processed_controls)
                    + len(processed_calculated)
                    + len(processed_binary_sensors),
                    template_name,
                    len(processed_registers),
                    len(processed_controls),
                    len(processed_calculated),
                    len(processed_binary_sensors),
                )

            self.keepalive.register_groups(keepalive_groups)

            # Return structured dict with all entity categories
            return {
                "sensors": all_sensors,
                "controls": all_controls,
                "calculated": all_calculated,
                "binary_sensors": all_binary_sensors,
            }

        except Exception as e:
            _LOGGER.error("Error collecting registers from devices: %s", str(e))
            return {
                "sensors": [],
                "controls": [],
                "calculated": [],
                "binary_sensors": [],
            }

    def _convert_legacy_to_devices_array(self) -> List[Dict[str, Any]]:
        """Convert legacy configuration structure to devices array format.

        This allows us to use the same processing logic for both old and new configs.
        """
        try:
            devices = []

            # Extract main device configuration
            prefix = self.entry.data.get("prefix", "unknown")
            template = self.entry.data.get("template")
            slave_id = self.entry.data.get("slave_id", 1)
            battery_template = self.entry.data.get("battery_template")
            battery_prefix = self.entry.data.get("battery_prefix", "SBR")
            battery_slave_id = self.entry.data.get("battery_slave_id", 200)

            # Add main device (inverter)
            if template:
                main_device = {
                    "prefix": prefix,
                    "template": template,
                    "slave_id": slave_id,
                    "type": "inverter",
                }

                # Add dynamic config fields if present
                for field in [
                    "phases",
                    "mppt_count",
                    "string_count",
                    "modules",
                    "firmware_version",
                    "connection_type",
                    "selected_model",
                    "dual_channel_meter",
                    "battery_config",
                    "entity_ids_without_prefix",
                    "entity_id_strategy",
                    "meter_type",
                    "wallbox_connected",
                ]:
                    if field in self.entry.data:
                        main_device[field] = self.entry.data.get(field)

                devices.append(main_device)

            # Add battery device if configured
            if battery_template:
                battery_device = {
                    "prefix": battery_prefix,
                    "template": battery_template,
                    "slave_id": battery_slave_id,
                    "type": "battery",
                }

                # Add battery-specific config
                if "battery_modules" in self.entry.data:
                    battery_device["modules"] = self.entry.data.get("battery_modules")
                if "firmware_version" in self.entry.data:
                    battery_device["firmware_version"] = self.entry.data.get(
                        "firmware_version"
                    )

                devices.append(battery_device)

            if not devices:
                _LOGGER.error("No devices found in legacy configuration")
                return []

            _LOGGER.debug(
                "Converted legacy configuration to %d devices (main: %s, battery: %s)",
                len(devices),
                template or "none",
                battery_template or "none",
            )

            return devices

        except Exception as e:
            _LOGGER.error("Error converting legacy configuration: %s", str(e))
            return []

    async def _collect_calculated_registers(self) -> List[Dict[str, Any]]:
        """Collect calculated registers and binary sensors from cached entities.

        Returns combined list of calculated entities and binary sensors.
        """
        try:
            # Ensure cache is initialized by calling _collect_all_registers()
            entities_dict = await self._collect_all_registers()

            # Combine calculated and binary_sensors from cached entities
            calculated = entities_dict.get("calculated", [])
            binary_sensors = entities_dict.get("binary_sensors", [])
            combined = calculated + binary_sensors

            _LOGGER.debug(
                "Returning %d calculated entities (%d calculated, %d binary_sensors)",
                len(combined),
                len(calculated),
                len(binary_sensors),
            )

            return combined

        except Exception as e:
            _LOGGER.error("Error collecting calculated registers: %s", str(e))
            return []

    def _is_entity_for_selected_modules(
        self, entity: Dict[str, Any], module_count: int
    ) -> bool:
        """Keep a battery row when its module number is within the selected count."""
        entity_name = str(entity.get("name", "")).lower()
        entity_unique_id = str(entity.get("unique_id", "")).lower()
        for module_num in range(1, 9):
            if module_num > module_count and (
                f"module_{module_num}" in entity_name
                or f"module_{module_num}" in entity_unique_id
                or f"module {module_num}" in entity_name
            ):
                return False
        register = entity.get("register", entity.get("address"))
        if isinstance(register, int):
            module_register_ranges = {
                1: (10756, 10763),
                2: (10764, 10771),
                3: (10772, 10779),
                4: (10780, 10787),
                5: (10788, 10788),
                6: (10821, 10829),
                7: (10830, 10838),
                8: (10839, 10847),
            }
            for module_num, (start, end) in module_register_ranges.items():
                if module_num > module_count and start <= register <= end:
                    return False
        return True

    def _filter_battery_template_by_modules(
        self, entities: List[Dict[str, Any]], module_count: int
    ) -> List[Dict[str, Any]]:
        """Filter battery template entities based on module count."""
        try:
            filtered_entities = []
            filtered_count = 0

            for entity in entities:
                # Check if entity should be included based on module count
                if self._is_entity_for_selected_modules(entity, module_count):
                    filtered_entities.append(entity)
                else:
                    filtered_count += 1

            return filtered_entities

        except Exception as e:
            _LOGGER.error("Error filtering battery template by modules: %s", str(e))
            return entities

    async def _extract_config_from_model(
        self, selected_model: str, template_name: str
    ) -> dict:
        """Extract configuration from selected model (modules, mppt_count, string_count, phases, etc)."""
        try:
            if not selected_model or not template_name:
                return {}

            # Load template to get valid_models (use await instead of asyncio.run!)
            template = await get_template_by_name(template_name)
            if not template:
                _LOGGER.warning(
                    "Template %s not found for config extraction", template_name
                )
                return {}

            # Check if template has valid_models configuration
            dynamic_config = template.get("dynamic_config", {})
            valid_models = dynamic_config.get("valid_models", {})

            if not valid_models:
                _LOGGER.debug("No valid_models found in template %s", template_name)
                return {}

            # Look up the selected model
            if selected_model not in valid_models:
                _LOGGER.warning(
                    "Selected model %s not found in valid_models for template %s",
                    selected_model,
                    template_name,
                )
                return {}
            model_config = valid_models[selected_model]

            # GENERIC: Extract ALL configuration values from model_config
            # This automatically includes any new fields added to templates in the future:
            # - phases, mppt_count, string_count, modules, type_code (existing)
            # - max_charge_power, max_discharge_power, max_ac_output_power (power limits)
            # - any future fields added by template authors
            config = dict(model_config)

            _LOGGER.debug(
                "Extracted config from model %s: %s",
                selected_model,
                {k: v for k, v in config.items() if v is not None},
            )

            return config

        except Exception as e:
            _LOGGER.error(
                "Error extracting config from model %s: %s", selected_model, str(e)
            )
            return {}

    def _process_entities_with_prefix(
        self,
        entities: List[Dict[str, Any]],
        prefix: str,
        template_name: str,
        entity_id_strategy: str = EntityIdStrategy.LEGACY_PREFIXED,
    ) -> List[Dict[str, Any]]:
        """Process entities with a single prefix (for devices array structure).

        When strategy is :attr:`EntityIdStrategy.LEGACY_UNPREFIXED`, ``default_entity_id`` uses
        the template value without prefix while unique_id keeps the prefix. When
        :attr:`EntityIdStrategy.HA_GENERATED`, ``default_entity_id`` is not auto-injected so
        Home Assistant can assign entity_id from the UI while registry matching stays on unique_id.
        """
        try:
            processed_entities = []

            for entity in entities:
                processed_entity = entity.copy()

                # entity.copy() preserves all fields including "type"

                # Resolve placeholders in template_unique_id
                template_unique_id = entity.get("unique_id")
                name = entity.get("name", "unknown")
                # unique_id always keeps prefix for entity registry
                resolved_for_unique_id = replace_template_placeholders(
                    template_unique_id or "",
                    prefix,
                    0,
                    0,
                    EntityIdStrategy.LEGACY_PREFIXED,
                    for_registry_unique_id=True,
                )
                processed_entity["unique_id"] = generate_unique_id(
                    prefix, resolved_for_unique_id or template_unique_id, name
                )

                # Ensure default_entity_id is set (used to force entity_id), unless HA-generated
                if "default_entity_id" not in processed_entity:
                    if entity_id_strategy == EntityIdStrategy.HA_GENERATED:
                        pass
                    elif entity_id_strategy == EntityIdStrategy.LEGACY_UNPREFIXED:
                        resolved_for_entity_id = replace_template_placeholders(
                            template_unique_id or "",
                            prefix,
                            0,
                            0,
                            EntityIdStrategy.LEGACY_UNPREFIXED,
                        )
                        default_entity_id = (
                            resolved_for_entity_id or processed_entity["unique_id"]
                        )
                        processed_entity["default_entity_id"] = (
                            default_entity_id.lower()
                            if isinstance(default_entity_id, str)
                            else default_entity_id
                        )
                    else:
                        default_entity_id = processed_entity.get("unique_id")
                        processed_entity["default_entity_id"] = (
                            default_entity_id.lower()
                            if isinstance(default_entity_id, str)
                            else default_entity_id
                        )

                # Process name
                # With has_entity_name=True, entity.name should not include the prefix
                template_name_value = entity.get("name")
                if template_name_value:
                    if template_name_value.startswith(f"{prefix} "):
                        processed_entity["name"] = template_name_value[
                            len(f"{prefix} ") :
                        ]
                    else:
                        processed_entity["name"] = template_name_value

                processed_entities.append(processed_entity)

            return processed_entities

        except Exception as e:
            _LOGGER.error("Error processing entities with prefix: %s", str(e))
            return entities

    def _filter_by_model_config(
        self, entities: List[Dict[str, Any]], model_config: dict
    ) -> List[Dict[str, Any]]:
        """
        Generic filtering based on model configuration parameters.

        Filters entities based on ANY parameter from valid_models that ends with '_count' or matches patterns.
        Examples:
        - mppt_count: 2 → filters mppt1, mppt2 (not mppt3)
        - phases: 3 → filters phase_a, phase_b, phase_c (not phase_d)
        - connectors: 2 → filters connector1, connector2 (not connector3)
        - modules: 5 → filters module_1 to module_5 (not module_6+)

        Supports both numeric patterns (name_1, name_2) and letter patterns (name_a, name_b).
        """
        try:
            if not model_config:
                return entities  # No filtering needed

            filtered_entities = []

            for entity in entities:
                unique_id = entity.get("unique_id", "").lower()
                name = entity.get("name", "").lower()
                should_keep = True

                # Iterate through all config parameters
                for param_name, param_value in model_config.items():
                    if param_value is None:
                        continue

                    # Determine the base name for filtering
                    # e.g., "mppt_count" -> "mppt", "phases" -> "phase"
                    if param_name.endswith("_count"):
                        base_name = param_name.replace("_count", "")
                    elif param_name == "phases":
                        base_name = "phase"
                    elif param_name == "modules":
                        base_name = "module"
                    else:
                        # Skip parameters that don't represent countable entities
                        continue

                    # Check numeric pattern: base_name1, base_name2, base_name_1, base_name_2
                    # Also check patterns like "max_current_phase_1" where phase is in the middle
                    numeric_patterns = [
                        rf"{base_name}(\d+)",  # mppt1, mppt2
                        rf"{base_name}_(\d+)",  # mppt_1, mppt_2, module_1, phase_1
                        rf"_{base_name}_(\d+)",  # max_current_phase_1, connector_phase_2
                    ]

                    for pattern in numeric_patterns:
                        match = re.search(pattern, unique_id)
                        if match:
                            entity_num = int(match.group(1))
                            if entity_num > param_value:
                                _LOGGER.debug(
                                    "Filtering out %s%d (max %s: %d): %s",
                                    base_name,
                                    entity_num,
                                    param_name,
                                    param_value,
                                    unique_id,
                                )
                                should_keep = False
                                break

                    if not should_keep:
                        break

                    # Check letter pattern for phases: phase_a, phase_b, phase_c
                    if base_name == "phase":
                        letter_pattern = rf"{base_name}_([a-z])"
                        match = re.search(letter_pattern, unique_id)
                        if match:
                            letter = match.group(1)
                            letter_num = ord(letter) - ord("a") + 1
                            if letter_num > param_value:
                                _LOGGER.debug(
                                    "Filtering out %s_%s (max %s: %d): %s",
                                    base_name,
                                    letter.upper(),
                                    param_name,
                                    param_value,
                                    unique_id,
                                )
                                should_keep = False
                                break

                if should_keep:
                    filtered_entities.append(entity)

            _LOGGER.debug(
                "Filtered entities by model config: %d -> %d (config: %s)",
                len(entities),
                len(filtered_entities),
                {k: v for k, v in model_config.items() if v is not None},
            )

            return filtered_entities

        except Exception as e:
            _LOGGER.error("Error filtering by model config: %s", str(e))
            return entities

    def _filter_by_conditions(
        self, entities: List[Dict[str, Any]], dynamic_config: dict
    ) -> List[Dict[str, Any]]:
        """
        Filter entities based on condition statements (e.g., dual_channel_meter == true).

        This method dynamically handles ALL fields from the template's dynamic_config section.
        No code changes needed when new fields are added to the template.

        Args:
            entities: List of entities to filter
            dynamic_config: Dictionary containing all dynamic config values (automatically built from template)
            firmware_version: Firmware version for firmware_min_version filtering

        Returns:
            Filtered list of entities
        """
        try:
            filtered_entities = []

            for entity in entities:
                sensor_name = entity.get("name", "") or ""
                unique_id = entity.get("unique_id", "") or ""

                # Check condition filter first
                condition = entity.get("condition")
                if condition:
                    if not _evaluate_condition(condition, dynamic_config):
                        _LOGGER.debug(
                            "Excluding entity due to condition '%s': %s (unique_id: %s)",
                            condition,
                            entity.get("name", "unknown"),
                            entity.get("unique_id", "unknown"),
                        )
                        continue

                # Entity passed all filters
                filtered_entities.append(entity)

            if len(filtered_entities) != len(entities):
                _LOGGER.debug(
                    "Condition filtering: %d -> %d entities",
                    len(entities),
                    len(filtered_entities),
                )

            return filtered_entities

        except Exception as e:
            _LOGGER.error("Error filtering by conditions: %s", str(e))
            return entities  # Return unfiltered on error

    def _evaluate_single_condition(self, condition: str, dynamic_config: dict) -> bool:
        """Evaluate a single condition (no AND/OR).

        Supports:
        - "variable == value" (string, int, bool)
        - "variable != value" (string, int, bool)
        - "variable >= value" (int)
        - "variable in [value1, value2]" (string list)
        """
        condition = condition.strip()

        if " not in " in condition:
            try:
                parts = condition.split(" not in ")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_values_str = parts[1].strip()

                    actual_value = dynamic_config.get(variable_name)

                    if required_values_str.startswith(
                        "["
                    ) and required_values_str.endswith("]"):
                        required_values_str = required_values_str[1:-1]
                    required_values = [
                        value.strip().strip("'\"")
                        for value in required_values_str.split(",")
                        if value.strip()
                    ]

                    if isinstance(actual_value, (list, tuple, set)):
                        actual_values = {str(value) for value in actual_value}
                        result = not any(
                            value in actual_values for value in required_values
                        )
                    else:
                        result = str(actual_value) not in required_values

                    _LOGGER.debug(
                        "Evaluating condition '%s': variable=%s, required=%s, actual=%s, result=%s",
                        condition,
                        variable_name,
                        required_values,
                        actual_value,
                        result,
                    )
                    return result
            except (ValueError, IndexError) as e:
                _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
                return False
        elif " in " in condition:
            try:
                parts = condition.split(" in ")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_values_str = parts[1].strip()

                    actual_value = dynamic_config.get(variable_name)

                    if required_values_str.startswith(
                        "["
                    ) and required_values_str.endswith("]"):
                        required_values_str = required_values_str[1:-1]
                    required_values = [
                        value.strip().strip("'\"")
                        for value in required_values_str.split(",")
                        if value.strip()
                    ]

                    if isinstance(actual_value, (list, tuple, set)):
                        actual_values = {str(value) for value in actual_value}
                        result = any(
                            value in actual_values for value in required_values
                        )
                    else:
                        result = str(actual_value) in required_values

                    _LOGGER.debug(
                        "Evaluating condition '%s': variable=%s, required=%s, actual=%s, result=%s",
                        condition,
                        variable_name,
                        required_values,
                        actual_value,
                        result,
                    )
                    return result
            except (ValueError, IndexError) as e:
                _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
                return False
        elif "!=" in condition:
            try:
                parts = condition.split("!=")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_value_str = parts[1].strip().strip("'\"")

                    actual_value = dynamic_config.get(variable_name)

                    required_ne: Any
                    if required_value_str.lower() in ["true", "false"]:
                        required_ne = required_value_str.lower() == "true"
                        actual_value = (
                            bool(actual_value) if actual_value is not None else False
                        )
                    else:
                        try:
                            required_ne = int(required_value_str)
                            actual_value = (
                                int(actual_value) if actual_value is not None else 0
                            )
                        except (ValueError, TypeError):
                            required_ne = required_value_str
                            actual_value = (
                                str(actual_value) if actual_value is not None else ""
                            )

                    result = actual_value != required_ne
                    _LOGGER.debug(
                        "Evaluating condition '%s': variable=%s, required=%s, actual=%s, result=%s",
                        condition,
                        variable_name,
                        required_ne,
                        actual_value,
                        result,
                    )
                    return bool(result)
            except (ValueError, IndexError) as e:
                _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
                return False
        elif "==" in condition:
            try:
                parts = condition.split("==")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_value_str = parts[1].strip().strip("'\"")

                    actual_value = dynamic_config.get(variable_name)

                    required_eq: Any
                    if required_value_str.lower() in ["true", "false"]:
                        required_eq = required_value_str.lower() == "true"
                        actual_value = (
                            bool(actual_value) if actual_value is not None else False
                        )
                    else:
                        try:
                            required_eq = int(required_value_str)
                            actual_value = (
                                int(actual_value) if actual_value is not None else 0
                            )
                        except (ValueError, TypeError):
                            required_eq = required_value_str
                            actual_value = (
                                str(actual_value) if actual_value is not None else ""
                            )

                    result = actual_value == required_eq
                    _LOGGER.debug(
                        "Evaluating condition '%s': variable=%s, required=%s, actual=%s, result=%s",
                        condition,
                        variable_name,
                        required_eq,
                        actual_value,
                        result,
                    )
                    return bool(result)
            except (ValueError, IndexError) as e:
                _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
                return False
        elif ">=" in condition:
            try:
                parts = condition.split(">=")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_value_str = parts[1].strip()

                    try:
                        required_ge = int(required_value_str)
                        actual_ge: Any = dynamic_config.get(variable_name, 0)
                        if isinstance(actual_ge, str):
                            actual_ge = int(actual_ge)
                        return bool(actual_ge >= required_ge)
                    except ValueError:
                        return False
            except (ValueError, IndexError) as e:
                _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
                return False

        _LOGGER.warning("Unknown condition format '%s', including entity", condition)
        return True

    def _get_register_range_debug_info(self, range_obj: Any) -> str:
        """Build debug string with entity names/ids for a register range."""
        names = []
        for reg in range_obj.registers:
            uid = reg.get("unique_id") or reg.get("name") or "?"
            names.append(str(uid))
        return ", ".join(names) if names else "unknown"

    def _note_range_read(self, range_obj: Any, *, success: bool) -> None:
        """Count a range read. Exception 0x04 keeps the last value and stays quiet."""
        kept = bool(getattr(self.hub, "last_failure_keeps_last_value", False))
        if not success and kept:
            return
        self.range_failures.note(
            self.hass,
            self.entry,
            range_obj,
            success=success,
            hub_connected=hub_is_connected(self.hub),
            unloading=self._is_unloading,
        )

    def _classify_modbus_error(self, e: Exception) -> str:
        """Classify exception for clearer log messages."""
        msg = str(e).lower()
        exc_name = type(e).__name__
        if "timeout" in msg or "timed out" in msg:
            return "timeout (no response from device)"
        if "connection" in msg or "connect" in msg or "Connection" in exc_name:
            return "connection error"
        if "Modbus" in exc_name or "modbus" in msg:
            return f"Modbus error ({exc_name})"
        return f"{exc_name}: {str(e)}"

    async def _read_register_range(self, range_obj: Any) -> Optional[List[int]]:
        """Read a range of registers from Modbus."""
        register_type = "unknown"
        slave_id = 1
        try:
            # Ensure hub is connected (handled by coordinator update)
            if not hub_is_connected(self.hub):
                return None

            # Determine register type - check all registers in range
            # If mixed types, we need to handle them separately
            register_types = set()
            for register in range_obj.registers:
                register_types.add(register.get("input_type", "holding"))

            if len(register_types) > 1:
                _LOGGER.warning(
                    "Mixed register types in range %d-%d: %s. Using first type: %s",
                    range_obj.start_address,
                    range_obj.end_address,
                    register_types,
                    range_obj.registers[0].get("input_type", "holding"),
                )

            register_type = range_obj.registers[0].get("input_type", "holding")

            # Check for custom read function code
            read_function_code = range_obj.registers[0].get("read_function_code")
            if read_function_code:
                from .modbus_utils import get_read_call_type

                call_type = get_read_call_type(register_type, read_function_code)
                _LOGGER.debug(
                    "Using custom read function code %d for register range %d-%d",
                    read_function_code,
                    range_obj.start_address,
                    range_obj.end_address,
                )
            else:
                # Auto-detect based on input_type
                call_type = (
                    CALL_TYPE_REGISTER_INPUT
                    if register_type == "input"
                    else CALL_TYPE_REGISTER_HOLDING
                )

            # Get slave ID from first register
            slave_id = range_obj.registers[0].get("slave_id", 1)

            # Safety check: verify all registers in range have the same slave_id
            slave_ids = set(reg.get("slave_id", 1) for reg in range_obj.registers)
            if len(slave_ids) > 1:
                _LOGGER.warning(
                    "Mixed slave_ids in range %d-%d: %s. Using slave_id: %d from first register. "
                    "This should not happen - register optimizer should group by slave_id.",
                    range_obj.start_address,
                    range_obj.end_address,
                    slave_ids,
                    slave_id,
                )

            # Read registers
            result = await self.hub.async_pb_call(
                slave_id,
                range_obj.start_address,
                range_obj.register_count,
                call_type,
            )

            if not result or not hasattr(result, "registers"):
                # Check if coordinator is being unloaded/reloaded
                # If so, this is expected and we should log at debug level
                if (
                    self._is_unloading
                    or not self._cache_initialized
                    or not self._cached_registers_by_scan_group
                ):
                    # Coordinator is being reloaded/unloaded, suppress warning
                    _LOGGER.debug(
                        "Failed to read %s registers %d-%d (coordinator reloading/unloading)",
                        register_type,
                        range_obj.start_address,
                        range_obj.end_address,
                    )
                else:
                    entity_list = self._get_register_range_debug_info(range_obj)
                    _LOGGER.warning(
                        "Failed to read %s registers %d-%d (slave_id=%d): no/invalid response. "
                        "Entities affected: [%s]. Enable debug logging for more details.",
                        register_type,
                        range_obj.start_address,
                        range_obj.end_address,
                        slave_id,
                        entity_list,
                    )
                    _LOGGER.debug(
                        "Read returned None/empty for %s addr %d-%d slave_id=%d. "
                        "Possible causes: device does not support this register, "
                        "firmware/model mismatch, or invalid response.",
                        register_type,
                        range_obj.start_address,
                        range_obj.end_address,
                        slave_id,
                    )
                return None

            registers = result.registers
            if not isinstance(registers, list):
                return None
            return [int(value) for value in registers]

        except Exception as e:
            from .repairs import failure_keeps_last_value

            if failure_keeps_last_value(e):
                try:
                    self.hub.last_failure_keeps_last_value = True
                except (AttributeError, TypeError):
                    pass
            entity_list = self._get_register_range_debug_info(range_obj)
            error_class = self._classify_modbus_error(e)
            _LOGGER.error(
                "Error reading %s registers %d-%d (slave_id=%d): %s. "
                "Entities affected: [%s]",
                register_type,
                range_obj.start_address,
                range_obj.end_address,
                slave_id,
                error_class,
                entity_list,
            )
            _LOGGER.debug(
                "Full exception for %s addr %d-%d: %s: %s",
                register_type,
                range_obj.start_address,
                range_obj.end_address,
                type(e).__name__,
                str(e),
            )
            return None

    def _optimize_due_groups(
        self, grouped: Dict[str, List[Dict[str, Any]]]
    ) -> tuple[List[Dict[str, Any]], List[Any]]:
        """Group one scan group's registers at a time. Safe to run in an executor."""
        registers_to_read: List[Dict[str, Any]] = []
        optimized_ranges: List[Any] = []
        for group in SCAN_GROUPS:
            group_registers = grouped.get(group) or []
            if not group_registers:
                continue
            registers_to_read.extend(group_registers)
            optimized_ranges.extend(
                self.register_optimizer.optimize_registers(group_registers)
            )
        return registers_to_read, optimized_ranges

    async def _run_register_work(self, func: Callable[..., Any], *args: Any) -> Any:
        """Run pure register CPU work off the event loop.

        The callable must not touch Home Assistant state. The caller stores
        the returned value on the loop.
        """
        return await self.hass.async_add_executor_job(partial(func, *args))

    async def _async_optimize_due_groups(
        self, grouped: Dict[str, List[Dict[str, Any]]]
    ) -> tuple[List[Dict[str, Any]], List[Any]]:
        """Optimize due groups. Large maps leave the event loop."""
        total = sum(len(registers) for registers in grouped.values())
        if total < _EXECUTOR_MIN_REGISTERS:
            return self._optimize_due_groups(grouped)
        optimized = await self._run_register_work(self._optimize_due_groups, grouped)
        registers_to_read, optimized_ranges = optimized
        return registers_to_read, optimized_ranges

    async def _async_optimize_registers(
        self, registers: List[Dict[str, Any]]
    ) -> List[Any]:
        """Optimize one register list. Large lists leave the event loop."""
        if len(registers) < _EXECUTOR_MIN_REGISTERS:
            return self.register_optimizer.optimize_registers(registers)
        optimized = await self._run_register_work(
            self.register_optimizer.optimize_registers, registers
        )
        return list(optimized)

    def _register_updates_from_range(
        self, raw_data: List[int], range_obj: Any, timestamp: float
    ) -> Dict[str, Dict[str, Any]]:
        """Decode one Modbus frame into register_data rows. No coordinator writes."""
        updates: Dict[str, Dict[str, Any]] = {}
        try:
            for register in range_obj.registers:
                try:
                    processed_value = self.register_optimizer.get_register_value(
                        register, raw_data, range_obj.start_address
                    )
                    register_key = self._create_register_key(register)
                    mapped_value = self._process_register_value(
                        processed_value, register
                    )
                    has_mapping = bool(
                        register.get("map")
                        or register.get("options")
                        or register.get("flags")
                    )
                    numeric_value = None
                    if has_mapping:
                        from .value_processor import coerce_numeric_register_value

                        numeric_config = register.copy()
                        numeric_config.pop("map", None)
                        numeric_config.pop("flags", None)
                        numeric_config.pop("options", None)
                        # uint32/int32 values arrive as register lists from the optimizer;
                        # decode via coordinator (swap/byte_order) without flag/map labels
                        numeric_value = self._process_register_value(
                            processed_value, numeric_config
                        )
                        if not isinstance(numeric_value, (int, float)):
                            numeric_value = coerce_numeric_register_value(numeric_value)

                    register_data = {
                        "raw_value": processed_value,
                        "processed_value": mapped_value,
                        "register_config": register,
                        "timestamp": timestamp,
                    }
                    if numeric_value is not None:
                        register_data["numeric_value"] = numeric_value
                    updates[register_key] = register_data

                except Exception as err:
                    _LOGGER.error(
                        "Error processing register %s: %s",
                        register.get("name", "unknown"),
                        str(err),
                    )

        except Exception as err:
            _LOGGER.error("Error distributing data: %s", str(err))
        return updates

    def _distribute_data(self, raw_data: List[int], range_obj: Any) -> None:
        """Decode a frame and store it. Prefer _async_distribute_data on the poll path."""
        try:
            timestamp = asyncio.get_running_loop().time()
        except RuntimeError:
            timestamp = 0.0
        self.register_data.update(
            self._register_updates_from_range(raw_data, range_obj, timestamp)
        )

    async def _async_distribute_data(self, raw_data: List[int], range_obj: Any) -> None:
        """Decode a frame off the loop when it is large, then store it on the loop."""
        timestamp = asyncio.get_running_loop().time()
        count = len(getattr(range_obj, "registers", None) or [])
        if count < _EXECUTOR_MIN_REGISTERS:
            updates = self._register_updates_from_range(raw_data, range_obj, timestamp)
        else:
            updates = await self._run_register_work(
                self._register_updates_from_range, raw_data, range_obj, timestamp
            )
        if updates:
            self.register_data.update(updates)

    def _attach_keepalive_group(
        self,
        register: Dict[str, Any],
        template_groups: Dict[str, Dict[str, Any]],
        prefix: str,
        device_info: Dict[str, Any],
        config_subentry_id: Optional[str],
        keepalive_groups: Dict[str, Dict[str, Any]],
    ) -> None:
        """Resolve a control's keepalive block to a per-device group id."""
        keepalive = dict(register.get(KEEPALIVE_KEY) or {})
        group_key = str(keepalive.get("group") or "")
        group_cfg = template_groups.get(group_key)
        if not group_cfg:
            _LOGGER.error(
                "Control %s refers to unknown keepalive group %s; it stays write-once",
                register.get("unique_id"),
                group_key,
            )
            register.pop(KEEPALIVE_KEY, None)
            return
        group_id = generate_unique_id(prefix, f"{group_key}_keepalive", group_key)
        keepalive["group_id"] = group_id
        for clamp_key in ("clamp_max_to_register", "clamp_min_to_register"):
            source = keepalive.get(clamp_key)
            if isinstance(source, str) and source:
                stripped = (
                    source.replace("{PREFIX}_", "", 1)
                    if source.startswith("{PREFIX}_")
                    else source
                )
                keepalive[f"{clamp_key}_source"] = generate_unique_id(
                    prefix, stripped, stripped
                )
        floors = dict((keepalive_groups.get(group_id) or {}).get("floors") or {})
        floor_cfg = keepalive.get("clamp_floor")
        if isinstance(floor_cfg, dict):
            # unique_id already carries the device prefix here
            floor_id = f"{register.get('unique_id')}_floor"
            keepalive["clamp_floor_id"] = floor_id
            floors[floor_id] = {
                **floor_cfg,
                "name": floor_cfg.get("name")
                or f"{register.get('name', 'Control')} floor",
                "unit": register.get("unit_of_measurement"),
                # a floor without its control is meaningless; follow its default
                "enabled_default": template_enabled_by_default(register),
            }
        register[KEEPALIVE_KEY] = keepalive
        keepalive_groups[group_id] = {
            **group_cfg,
            "group_key": group_key,
            "prefix": prefix,
            "device_info": device_info,
            "config_subentry_id": config_subentry_id,
            "floors": floors,
        }

    def _create_register_key(self, register: Dict[str, Any]) -> str:
        """Create unique key for register."""
        return f"{register.get('unique_id', 'unknown')}_{register.get('address', 0)}"

    def _process_register_value(self, raw_value: Any, register: Dict[str, Any]) -> Any:
        """Process register value according to register configuration."""
        try:
            if raw_value is None:
                return None

            # Apply data type conversion
            data_type = register.get("data_type", "uint16")
            processed_value: Any = None

            # Handle all data types
            if isinstance(raw_value, list):
                # Multi-register values
                if data_type in ["uint32", "int32"]:
                    # 32-bit integer (2 registers)
                    if len(raw_value) >= 2:
                        bytes_data = registers_to_bytes(
                            raw_value[:2],
                            byte_order=register.get("byte_order", "big"),
                            swap=register.get("swap", "none"),
                        )
                        processed_value = int.from_bytes(
                            bytes_data,
                            byteorder="big",
                            signed=data_type == "int32",
                        )
                    else:
                        processed_value = raw_value[0] if raw_value else 0

                elif data_type in ["float", "float32"]:
                    # 32-bit float (2 registers)
                    if len(raw_value) >= 2:
                        bytes_data = registers_to_bytes(
                            raw_value[:2],
                            byte_order=register.get("byte_order", "big"),
                            swap=register.get("swap", "none"),
                        )
                        processed_value = struct.unpack(">f", bytes_data)[0]
                    else:
                        processed_value = float(raw_value[0]) if raw_value else 0.0

                elif data_type == "float64":
                    # 64-bit float (4 registers)
                    if len(raw_value) >= 4:
                        bytes_data = registers_to_bytes(
                            raw_value[:4],
                            byte_order=register.get("byte_order", "big"),
                            swap=register.get("swap", "none"),
                        )
                        processed_value = struct.unpack(">d", bytes_data)[0]
                    else:
                        processed_value = float(raw_value[0]) if raw_value else 0.0

                elif data_type == "string":
                    processed_value = decode_string_registers(
                        raw_value,
                        encoding=register.get("encoding", "utf-8"),
                        byte_order=register.get("byte_order", "big"),
                        swap=register.get("swap", "none"),
                    )

                else:
                    # Default: return first value for single-register types
                    processed_value = raw_value[0] if raw_value else 0

            else:
                # Single register values
                if data_type in ["int16"]:
                    # 16-bit signed integer
                    if raw_value >= 0x8000:
                        processed_value = raw_value - 0x10000
                    else:
                        processed_value = raw_value

                elif data_type in ["uint16", "uint32"]:
                    # Unsigned integers
                    processed_value = raw_value

                elif data_type in ["float", "float32", "float64"]:
                    # Float conversion
                    processed_value = float(raw_value)

                elif data_type == "string":
                    processed_value = decode_string_registers(
                        [raw_value],
                        encoding=register.get("encoding", "utf-8"),
                        byte_order=register.get("byte_order", "big"),
                        swap=register.get("swap", "none"),
                    )

                else:
                    # Default: return as-is
                    processed_value = raw_value

            # Core nan_value: decoded number, before scale/offset. None → sensor unknown.
            if matches_nan_value(processed_value, register.get("nan_value")):
                return None

            # Use centralized value processing (handles scale, offset, bit ops, precision, mapping)
            # Note: For select entities, skip mapping as they need raw numeric values
            apply_mapping = register.get("type") != "select"

            if apply_mapping:
                # Full processing: scale, offset, bit ops, precision, mapping
                processed_value = process_register_value(
                    processed_value, register, apply_precision=True
                )
            else:
                # For select: only scale, offset, precision (no mapping, no bit ops)
                scale = register.get("scale", 1.0)
                offset = register.get("offset", 0.0)
                if isinstance(processed_value, (int, float)):
                    processed_value = (processed_value * scale) + offset

                precision = register.get("precision")
                if precision is not None and isinstance(processed_value, (int, float)):
                    processed_value = round(processed_value, precision)

            return processed_value

        except Exception as e:
            _LOGGER.error(
                "Error processing value for register %s (data_type: %s, raw_value: %s): %s",
                register.get("name", "unknown"),
                data_type,
                raw_value,
                str(e),
            )
            return None

    def get_register_data(self, register_key: str) -> Optional[Dict[str, Any]]:
        """Get data for a specific register."""
        return self.register_data.get(register_key)

    def get_all_register_data(self) -> Dict[str, Any]:
        """Get all register data."""
        return self.register_data.copy()

    def _group_registers_by_scan_group(
        self, registers: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group registers by Fast / Medium / Slow without mixing cadences."""
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for register in registers:
            annotated = annotate_register_scan_timing(
                dict(register), self._scan_group_seconds
            )
            grouped.setdefault(annotated["scan_group"], []).append(annotated)
        return grouped

    def _due_scan_groups(self) -> set[str]:
        """Return scan groups whose hub interval has elapsed (or never read)."""
        due: set[str] = set()
        try:
            if not self._cached_registers_by_scan_group:
                return due
            current_time = asyncio.get_running_loop().time()
            for group, registers in self._cached_registers_by_scan_group.items():
                if not registers:
                    continue
                interval = int(self._scan_group_seconds.get(group, 30))
                last_update = self._last_update_time.get(group)
                if last_update is None or current_time - last_update >= interval:
                    due.add(group)
            return due
        except Exception as e:
            _LOGGER.error("Error determining scan groups due for update: %s", str(e))
            return set(self._cached_registers_by_scan_group.keys())

    def _get_registers_due_for_update(self) -> List[Dict[str, Any]]:
        """Get registers that are due for update based on their scan group."""
        try:
            due_groups = self._due_scan_groups()
            registers_to_read: List[Dict[str, Any]] = []
            for group in SCAN_GROUPS:
                if group not in due_groups:
                    continue
                registers_to_read.extend(
                    self._cached_registers_by_scan_group.get(group) or []
                )
            return registers_to_read
        except Exception as e:
            _LOGGER.error("Error determining registers due for update: %s", str(e))
            return [
                reg
                for regs in self._cached_registers_by_scan_group.values()
                for reg in regs
            ]

    def _refresh_scan_group_seconds(self) -> None:
        """Reload Fast/Medium/Slow seconds from the config entry."""
        self._scan_group_seconds = scan_group_seconds_from_config(
            self.entry.data, getattr(self.entry, "options", None)
        )

    def _reschedule_for_next_due(self) -> None:
        """Wait only until the next group is due, not a full interval after I/O."""
        populated = [
            group
            for group, registers in self._cached_registers_by_scan_group.items()
            if registers
        ]
        wait = seconds_until_next_due(
            last_update_time=self._last_update_time,
            scan_group_seconds=self._scan_group_seconds,
            populated_groups=populated,
            now=asyncio.get_running_loop().time(),
        )
        self._update_coordinator_interval(wait)

    def _update_coordinator_interval(self, interval: float) -> None:
        """Update the coordinator's update interval to match minimum scan_interval."""
        try:
            new_interval = timedelta(seconds=float(interval))
            current_interval = self.update_interval

            # Only update if the new interval is different
            if new_interval != current_interval:
                self.update_interval = new_interval
                _LOGGER.debug(
                    "Updated coordinator update interval to %s",
                    new_interval,
                )

        except Exception as e:
            _LOGGER.error("Error updating coordinator interval: %s", str(e))

    _FIRMWARE_REGISTER_ROLES = {
        "inverter_firmware_info": "inverter",
        "battery_firmware_info": "battery",
        "meter_firmware_info": "energy_meter",
    }

    def _extract_firmware_register_value(self, key_substring: str) -> Optional[str]:
        """Return the cleaned live string for a firmware register, if available."""
        firmware_key = None
        for key in self.register_data.keys():
            if key_substring in key.lower():
                firmware_key = key
                break

        if not firmware_key:
            return None

        firmware_value = self.register_data.get(firmware_key)
        if not firmware_value or firmware_value in ["unknown", "unavailable", None, ""]:
            return None

        # Extract processed_value if firmware_value is a dictionary
        if isinstance(firmware_value, dict):
            firmware_value = firmware_value.get("processed_value")
            if not firmware_value:
                return None

        # Clean up firmware string: treat as null-terminated, cut at the first \x00
        # instead of stripping all nulls (stray bytes can follow the terminator).
        if isinstance(firmware_value, str):
            firmware_value = firmware_value.split("\x00", 1)[0].strip()
            if not firmware_value:
                return None

        return firmware_value

    async def _update_device_firmware_from_register(self) -> None:
        """Stamp each device's live firmware register value onto its device_registry entry.

        Runs every poll but only writes when the value actually changed, so a
        firmware upgrade on the inverter/battery is picked up on the next read
        without requiring a Home Assistant restart or integration reload.
        """
        try:
            hub_config = self.entry.data.get("hub", {})
            host = hub_config.get("host") or self.entry.data.get("host", "unknown")
            port = hub_config.get("port") or self.entry.data.get("port", 502)

            devices = self.entry.data.get("devices", [])
            if not devices:
                return

            device_registry = dr.async_get(self.hass)

            for key_substring, role in self._FIRMWARE_REGISTER_ROLES.items():
                firmware_value = self._extract_firmware_register_value(key_substring)
                if not firmware_value:
                    continue

                matching_device = next(
                    (d for d in devices if resolve_device_role_type(d) == role),
                    None,
                )
                if not matching_device:
                    continue

                device_entry_id = matching_device.get(
                    "device_entry_id"
                ) or build_device_entry_id(matching_device)
                device_identifier = hub_device_identifier(host, port, device_entry_id)
                device_entry = async_get_registry_device(
                    device_registry, device_identifier, self.entry.entry_id
                )
                if not device_entry:
                    continue

                new_sw_version = clean_firmware_version_string(firmware_value)
                if device_entry.sw_version == new_sw_version:
                    continue

                device_registry.async_update_device(
                    device_entry.id,
                    sw_version=new_sw_version,
                )

        except Exception as e:
            _LOGGER.debug(
                "Could not update device firmware from register (this is normal if register is not available): %s",
                str(e),
            )

    async def async_shutdown(self) -> None:
        """Shutdown the coordinator."""
        _LOGGER.debug("Shutting down ModbusCoordinator")
        self.mark_as_unloading()
        # Cancel any pending updates
        if hasattr(self, "_update_task") and self._update_task:
            self._update_task.cancel()
        # Clear data
        self.register_data.clear()
