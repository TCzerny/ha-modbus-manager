"""Calculated sensor class for Modbus Manager."""

import logging
import re
from collections.abc import Callable
from datetime import datetime
from typing import Any, Dict

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util

from .const import SCAN_GROUPS
from .device_utils import (
    create_base_extra_state_attributes,
    generate_entity_name,
    get_entity_mm_group,
    is_coordinator_connected,
    resolve_mm_registry_markers_ex,
)
from .entity import ModbusEntity

_LOGGER = logging.getLogger(__name__)

_FUNCTION_ENTITY_ID_PATTERN = re.compile(
    r"""(?:states|state_attr|is_state|is_state_attr|expand)\(\s*['"]([a-zA-Z_]+\.[a-zA-Z0-9_]+)['"]"""
)
_ATTRIBUTE_ENTITY_ID_PATTERN = re.compile(r"""states\.([a-zA-Z_]+)\.([a-zA-Z0-9_]+)""")


def _extract_template_entity_ids(*template_strings: str | None) -> set[str]:
    """Extract static entity IDs from Jinja template strings."""
    entity_ids: set[str] = set()
    for template_str in template_strings:
        if not template_str or not isinstance(template_str, str):
            continue

        for match in _FUNCTION_ENTITY_ID_PATTERN.findall(template_str):
            entity_ids.add(match.lower())

        for domain, object_id in _ATTRIBUTE_ENTITY_ID_PATTERN.findall(template_str):
            entity_ids.add(f"{domain.lower()}.{object_id.lower()}")

    return entity_ids


def _filter_placeholder_entity_deps(entity_ids: set[str]) -> set[str]:
    """Drop registry placeholders like ``sensor.unknown`` from dependency tracking."""
    return {e for e in entity_ids if e and not e.endswith(".unknown")}


def _coordinator_value_for_unique_id(data: dict | None, unique_id: str) -> Any:
    """Value stored as ``{unique_id}_{address}`` when the source entity is disabled."""
    if not data or not unique_id:
        return None
    prefix = f"{unique_id}_"
    for key, payload in data.items():
        if key != unique_id and not (isinstance(key, str) and key.startswith(prefix)):
            continue
        if not isinstance(payload, dict):
            return payload
        for field in ("processed_value", "numeric_value", "value"):
            if payload.get(field) is not None:
                return payload[field]
        # int32 raw_value is the word list. A NaN leaves processed_value None
        # and that list in raw_value. Injecting the list makes float(0) publish 0.
        raw_value = payload.get("raw_value")
        if isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool):
            return raw_value
        return None
    return None


def _literal_for_template(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return repr(value)
    text = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{text}'"


def _inject_coordinator_states(
    template_str: str,
    *,
    hass: HomeAssistant,
    entity_ids: set[str],
    coordinator_data: dict | None,
) -> str:
    """Replace states('entity_id') with coordinator values when HA has no state."""
    if not template_str or not entity_ids or not coordinator_data:
        return template_str
    registry = er.async_get(hass)
    result = template_str
    for entity_id in entity_ids:
        state = hass.states.get(entity_id)
        if state is not None:
            try:
                float(state.state)
                continue
            except (TypeError, ValueError):
                pass
        entry = registry.async_get(entity_id)
        if entry is None or not entry.unique_id:
            continue
        value = _coordinator_value_for_unique_id(coordinator_data, str(entry.unique_id))
        if value is None:
            continue
        lit = _literal_for_template(value)
        for quote in ("'", '"'):
            result = result.replace(f"states({quote}{entity_id}{quote})", lit)
            result = result.replace(
                f"is_state({quote}{entity_id}{quote}, {quote}unavailable{quote})",
                "false",
            )
            result = result.replace(
                f"is_state({quote}{entity_id}{quote}, {quote}unknown{quote})",
                "false",
            )
    return result


def _plain_entity_id(text: str | None) -> str | None:
    """Return a resolved entity id, ignoring an unresolved registry marker."""
    if not text:
        return None
    entity_id = text.strip().lower()
    if "." not in entity_id or " " in entity_id or entity_id.endswith(".unknown"):
        return None
    if "[[" in entity_id:
        return None
    return entity_id


def _mm_template_fields_have_markers(
    *parts: str | None,
) -> bool:
    return any(p and "[[mm:" in p for p in parts if p is not None)


# Written only by increasing_time, so an older ratio on the same entity is not restored.
INCREASING_TIME_MODE = "increasing_time"
INCREASING_TIME_VALUE = "increasing_time_value"
INCREASING_TIME_AT = "increasing_time_at"
_INCREASING_TIME_EPSILON = 1e-6


def register_row_for_unique_id(
    register_data: dict | None, unique_id: str | None
) -> dict | None:
    """Return the coordinator row for one source entity.

    The row is written when that register's frame is decoded. A later cycle
    that does not include the register leaves the row and its timestamp.
    """
    if not unique_id or not isinstance(register_data, dict):
        return None
    for row in register_data.values():
        if not isinstance(row, dict):
            continue
        config = row.get("register_config")
        if isinstance(config, dict) and config.get("unique_id") == unique_id:
            return row
    prefix = f"{unique_id}_"
    for key, row in register_data.items():
        if isinstance(row, dict) and str(key).startswith(prefix):
            return row
    return None


def register_read_kind(
    last_stamp: float | None, stamp: float | None, seen_in_process: bool
) -> str:
    """Classify a register decode stamp.

    ``unchanged`` means this cycle did not decode the register.
    ``baseline`` is the first decode in this process: set the clock, add no time.
    ``sample`` is a later decode and may credit a rise.
    """
    if isinstance(stamp, bool) or not isinstance(stamp, (int, float)):
        return "unchanged"
    if stamp == last_stamp:
        return "unchanged"
    if not seen_in_process:
        return "baseline"
    return "sample"


def apply_increasing_time(
    accumulated_hours: float,
    last_value: float | None,
    last_read_at: datetime | None,
    current_value: float,
    current_read_at: datetime,
) -> tuple[float, float, datetime]:
    """Add time since the previous read when the source value rose on this read.

    One coordinator refresh is one read. Reads with no rise advance the read
    clock only. A drop in the day counter starts the count at 0.
    """
    if last_read_at is None or last_value is None:
        return accumulated_hours, current_value, current_read_at
    if current_value < last_value - _INCREASING_TIME_EPSILON:
        return 0.0, current_value, current_read_at
    hours = accumulated_hours
    if current_value > last_value + _INCREASING_TIME_EPSILON:
        gap = (current_read_at - last_read_at).total_seconds()
        if gap > 0:
            hours += gap / 3600.0
    return hours, current_value, current_read_at


def restored_increasing_time(
    state: str | None,
    attributes: dict | None,
) -> tuple[float, float | None, datetime | None]:
    """Restore a count only when this mode wrote its marker attribute."""
    attrs = attributes or {}
    if INCREASING_TIME_VALUE not in attrs:
        return 0.0, None, None
    hours = 0.0
    if state not in (None, "", "unknown", "unavailable", "none"):
        try:
            hours = float(state)
        except (TypeError, ValueError):
            hours = 0.0
        if hours < 0:
            hours = 0.0
    try:
        last_value = float(attrs[INCREASING_TIME_VALUE])
    except (TypeError, ValueError):
        return 0.0, None, None
    raw_at = attrs.get(INCREASING_TIME_AT)
    if not isinstance(raw_at, str):
        return 0.0, None, None
    try:
        last_at = datetime.fromisoformat(raw_at)
    except ValueError:
        return 0.0, None, None
    return hours, last_value, last_at


class _CalculatedCoordinatorTemplates:
    """Render Jinja from coordinator data when a source entity has no HA state."""

    hass: HomeAssistant
    _dependency_entity_ids: set[str]
    _mm_hass_add_done: bool
    _unsubscribe_coordinator_listener: Callable[[], None] | None

    def _get_coordinator(self) -> Any:
        """Get the coordinator for this entity's loaded config entry."""
        raise NotImplementedError

    def _handle_dependency_state_change(self, event: Any) -> None:
        """Refresh when a source entity changes."""
        raise NotImplementedError

    def _coordinator_store(self) -> dict | None:
        coordinator = self._get_coordinator()
        if not coordinator:
            return None
        data = getattr(coordinator, "data", None)
        if isinstance(data, dict):
            return data
        register_data = getattr(coordinator, "register_data", None)
        return register_data if isinstance(register_data, dict) else None

    def _dependency_needs_coordinator(self) -> bool:
        """True when a Jinja source has no live HA state (disabled / not loaded)."""
        if not self._dependency_entity_ids:
            return False
        registry = er.async_get(self.hass)
        for entity_id in self._dependency_entity_ids:
            entry = registry.async_get(entity_id)
            if entry is None or entry.disabled:
                return True
            state = self.hass.states.get(entity_id)
            if state is None:
                return True
            try:
                float(state.state)
            except (TypeError, ValueError):
                return True
        return False

    def _mm_sync_coordinator_listener(self) -> None:
        """Refresh on each coordinator read when a source is not a live number."""
        if not self._mm_hass_add_done:
            return
        need = bool(getattr(self, "_increasing_time", False)) or (
            self._dependency_needs_coordinator()
        )
        if need and self._unsubscribe_coordinator_listener is None:
            coordinator = self._get_coordinator()
            if coordinator is not None:
                self._unsubscribe_coordinator_listener = coordinator.async_add_listener(
                    self._handle_dependency_state_change
                )
        elif not need and self._unsubscribe_coordinator_listener is not None:
            self._unsubscribe_coordinator_listener()
            self._unsubscribe_coordinator_listener = None

    def _render_template_source(
        self, compiled: Template | None, raw: str | None
    ) -> Template | None:
        source = raw or ""
        if self._dependency_needs_coordinator():
            source = _inject_coordinator_states(
                source,
                hass=self.hass,
                entity_ids=self._dependency_entity_ids,
                coordinator_data=self._coordinator_store(),
            )
            if source != raw:
                return Template(source, self.hass)
        return compiled


class ModbusCalculatedSensor(
    _CalculatedCoordinatorTemplates, ModbusEntity, RestoreEntity, SensorEntity
):
    """Representation of a calculated sensor."""

    def __init__(
        self,
        hass: HomeAssistant,
        config: Dict[str, Any],
        template_name: str | None = None,
        host: str | None = None,
        port: int = 502,
        slave_id: int = 1,
        config_entry_id: str | None = None,
        device_prefix: str | None = None,
    ) -> None:
        """Initialize the calculated sensor."""
        self.hass = hass
        self._config = config
        self._template_name = template_name
        self._host = host
        self._port = port
        self._slave_id = slave_id
        self._config_entry_id = config_entry_id
        self._template_error_logged = False
        # A translated entity deliberately has no instance ``_attr_name``:
        # Home Assistant uses the absent attribute to reach its translation
        # lookup. Keep an independent label for diagnostics instead.
        self._log_label = str(
            config.get("name") or config.get("unique_id") or "Unknown Calculated Sensor"
        )

        # Name is already processed by coordinator with prefix via _process_entities_with_prefix
        self.apply_template_identity(
            config,
            domain="sensor",
            fallback_name=config.get("name", "Unknown Calculated Sensor"),
            set_category=True,
        )

        # Store prefix for entity_id construction if needed (e.g., for protocol_version sensors)
        self._prefix = config.get("device_prefix") or device_prefix or "unknown"

        # increasing_time credits poll-to-poll time when the source rises. Other rows keep Jinja.
        self._increasing_time = config.get("mode") == INCREASING_TIME_MODE
        self._increasing_hours = 0.0
        self._increasing_last_value: float | None = None
        self._increasing_last_at: datetime | None = None
        self._increasing_last_register_stamp: float | None = None
        self._increasing_seen_register_read = False
        self._increasing_entity_id: str | None = None
        self._raw_source: str | None = None
        self._increasing_interval: str | None = None
        if self._increasing_time:
            source = config.get("source")
            interval = config.get("interval")
            if not isinstance(source, str) or not source.strip():
                raise ValueError(
                    f"Calculated entity {self._log_label} mode increasing_time "
                    "requires source"
                )
            if interval not in SCAN_GROUPS:
                raise ValueError(
                    f"Calculated entity {self._log_label} interval must be "
                    "fast, medium, or slow"
                )
            self._raw_source = source
            self._increasing_interval = str(interval)
            template_str = ""
        else:
            template_str = config.get("template", config.get("state", ""))
            if not template_str:
                raise ValueError(
                    f"Calculated entity {config.get('name', 'unknown')} has no template or state defined"
                )

        # Raw strings (coordinator has applied Step A: [[mm:domain:sg_*]]; Step B in entity)
        self._raw_state = template_str
        self._raw_availability = config.get("availability")
        self._raw_icon = config.get("icon_template")
        self._template: Template | None = None
        self._availability_template: Template | None = None
        # Required before _mm_rebuild_registry_templates (uses _static_icon / _raw_icon)
        self._static_icon = config.get("icon")
        self._unsubscribe_dependency_listener: Callable[[], None] | None = None
        self._unsubscribe_coordinator_listener = None
        if self._raw_icon:
            _LOGGER.debug(
                "Dynamic icon template set for calculated sensor %s", self._log_label
            )

        self._mm_registry_frozen = False
        self._mm_any_markers = _mm_template_fields_have_markers(
            self._raw_state, self._raw_availability, self._raw_icon, self._raw_source
        )
        self._mm_hass_add_done = False
        self._mm_state_res: str | None = None
        self._mm_avail_res: str | None = None
        self._mm_icon_res: str | None = None
        self._mm_icon_jinja: Template | None = None
        # Step B + build Jinja: repeat until all [[mm:…]] match, then freeze (no more registry I/O)
        self._mm_rebuild_registry_templates()

        # Entity attributes
        self._attr_native_unit_of_measurement = config.get("unit_of_measurement")
        self._attr_device_class = config.get("device_class")
        self._attr_state_class = config.get("state_class")

        # Template organization tag (exposed as extra_state_attributes mm_group only;
        # do not use Entity.group — reserved for HA core Group instances.)
        self._mm_group = get_entity_mm_group(config) or "calculated"

        # Set precision for display formatting
        # This ensures small values are displayed with decimal places (e.g., 0.00234 V instead of 0 V)
        # Only set precision if not explicitly disabled (will be removed if sensor returns string)
        precision = config.get("precision")
        if precision is not None and isinstance(precision, int) and precision > 0:
            self._attr_suggested_display_precision = precision
        elif precision is None:
            # Default to 5 decimal places for calculated entities if not specified
            # Will be removed in async_update if sensor returns a string value
            self._attr_suggested_display_precision = 5
        # If precision is explicitly set to 0 or False, don't set suggested_display_precision

        # Use device_info from config (already attached by coordinator)
        device_info_from_config = config.get("device_info")
        if device_info_from_config:
            self.set_device_info_from_mapping(device_info_from_config)
        else:
            _LOGGER.error(
                "Calculated entity %s missing device_info. Coordinator should provide this.",
                self._log_label,
            )
            raise ValueError("device_info missing from coordinator")

        # State
        self._attr_native_value = None

        _LOGGER.debug(
            "Created calculated sensor: %s (unique_id: %s, mm_group: %s)",
            self._log_label,
            self._attr_unique_id,
            self._mm_group,
        )

    # device_info is now handled via _attr_device_info (DeviceInfo object)
    # Home Assistant will automatically use _attr_device_info for device membership

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        if not self._is_data_available():
            return False
        if self._availability_template is None:
            return True

        try:
            # Use executor_job to avoid event loop issues
            if not hasattr(self, "_availability_result"):
                # Initialize with default value
                self._availability_result = True

            # We can't do async operations in a property, so we return the cached result
            # The actual update happens in async_update
            return bool(self._availability_result)
        except Exception as e:
            _LOGGER.error(
                "Error checking availability for %s: %s", self._log_label, str(e)
            )
            return True  # Default to available if check fails

    def _get_coordinator(self) -> Any:
        """Get the coordinator for this entity's loaded config entry."""
        from .runtime_data import coordinator_for_entry_id

        return coordinator_for_entry_id(
            self.hass, getattr(self, "_config_entry_id", None)
        )

    def _is_data_available(self) -> bool:
        """Return False if the hub is offline or last update failed."""
        coordinator = self._get_coordinator()
        if not coordinator:
            return True
        if not is_coordinator_connected(coordinator):
            return False
        return bool(getattr(coordinator, "last_update_success", True))

    def _mm_rebuild_registry_templates(self) -> None:
        """Resolve [[mm:…]] to entity_id; once all markers match, freeze (no more registry I/O)."""
        if self._mm_registry_frozen:
            return

        def resolve_one(raw: str | None) -> tuple[str, bool]:
            if not raw:
                return "", True
            out, ok = resolve_mm_registry_markers_ex(self.hass, raw)
            return out, ok

        def field_ok(raw: str | None, ok: bool) -> bool:
            if not raw or "[[mm:" not in raw:
                return True
            return ok

        state_s, s_ok = resolve_one(self._raw_state)
        source_s, source_ok = "", True
        if self._increasing_time:
            source_s, source_ok = resolve_one(self._raw_source)
            self._increasing_entity_id = _plain_entity_id(source_s)
        if self._raw_availability:
            avail_s, a_ok = resolve_one(self._raw_availability)
        else:
            avail_s, a_ok = "", True
        if self._raw_icon:
            icon_s, i_ok = resolve_one(self._raw_icon)
        else:
            icon_s, i_ok = "", True

        if self._increasing_time:
            self._template = None
        else:
            try:
                self._template = Template(state_s, self.hass)
            except Exception as e:
                _LOGGER.error(
                    "Error creating template for %s: %s", self._log_label, str(e)
                )
                raise

        if self._raw_availability:
            try:
                self._availability_template = Template(avail_s, self.hass)
            except Exception as e:
                _LOGGER.error(
                    "Error creating availability template for %s: %s",
                    self._log_label,
                    str(e),
                )
                raise
        else:
            self._availability_template = None

        self._mm_icon_jinja = None
        if not self._static_icon and self._raw_icon:
            try:
                self._mm_icon_jinja = Template(icon_s, self.hass)
            except Exception as e:
                _LOGGER.error(
                    "Error creating icon template for %s: %s", self._log_label, str(e)
                )
                raise

        self._mm_state_res = state_s
        self._mm_avail_res = avail_s if self._raw_availability else None
        self._mm_icon_res = icon_s if self._raw_icon else None

        fully = (
            field_ok(self._raw_state, s_ok)
            and field_ok(self._raw_source, source_ok)
            and field_ok(self._raw_availability, a_ok)
            and field_ok(self._raw_icon, i_ok)
        )
        if fully:
            self._mm_registry_frozen = True
            _LOGGER.debug(
                "MM registry markers frozen for %s (no further registry lookups)",
                self._log_label,
            )

        dependency_ids = _extract_template_entity_ids(
            state_s,
            avail_s if self._raw_availability else None,
            icon_s if self._raw_icon else None,
        )
        if self._increasing_entity_id:
            dependency_ids.add(self._increasing_entity_id)
        self._dependency_entity_ids = _filter_placeholder_entity_deps(dependency_ids)

    def _mm_sync_dependency_listeners(self) -> None:
        """(Re)subscribe when dependency entity_ids change (e.g. after MM resolution)."""
        if not self._mm_hass_add_done:
            return
        new_ids = frozenset(self._dependency_entity_ids)
        if self._increasing_time and self._increasing_entity_id:
            new_ids = frozenset(
                entity_id
                for entity_id in new_ids
                if entity_id != self._increasing_entity_id
            )
        if new_ids == getattr(self, "_mm_listener_ids", None):
            return
        self._mm_listener_ids = new_ids
        if self._unsubscribe_dependency_listener is not None:
            self._unsubscribe_dependency_listener()
            self._unsubscribe_dependency_listener = None
        if new_ids:
            self._unsubscribe_dependency_listener = async_track_state_change_event(
                self.hass,
                list(new_ids),
                self._handle_dependency_state_change,
            )
        self._mm_sync_coordinator_listener()

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        """Return entity specific state attributes."""
        # Create a register_config-like dict for the central function
        # Calculated entities don't have register addresses, so we use None/0
        register_config_like = {
            "address": self._config.get("address", 0),  # May not exist for calculated
            "data_type": self._config.get("data_type"),  # May not exist
            "slave_id": self._slave_id,
            "input_type": self._config.get("input_type"),  # May not exist
            "scale": self._config.get("scale"),
            "offset": self._config.get("offset"),
            "precision": self._config.get("precision"),
            "mm_group": self._mm_group,
            "scan_interval": self._config.get("scan_interval"),
            "swap": self._config.get("swap"),
        }

        # Use central function and add calculated-specific attributes
        additional = {
            "template": self._template_name,
            "prefix": self._prefix,
            "calculation_type": (
                INCREASING_TIME_MODE if self._increasing_time else "state"
            ),
        }
        if self._increasing_time and self._increasing_last_value is not None:
            additional[INCREASING_TIME_VALUE] = self._increasing_last_value
            if self._increasing_last_at is not None:
                additional[INCREASING_TIME_AT] = self._increasing_last_at.isoformat()
        return create_base_extra_state_attributes(
            unique_id=self._attr_unique_id,
            register_config=register_config_like,
            scan_interval=self._config.get("scan_interval"),
            additional_attributes=additional,
        )

    @property
    def should_poll(self) -> bool:
        """Use event-driven updates when dependencies are known, fallback to polling."""
        if (not self._mm_registry_frozen) and self._mm_any_markers:
            return True
        return not bool(self._dependency_entity_ids)

    async def async_added_to_hass(self) -> None:
        """Register dependency listener for targeted recalculation."""
        await super().async_added_to_hass()
        if self._increasing_time:
            await self._restore_increasing_time()
        self._mm_hass_add_done = True
        self._mm_rebuild_registry_templates()
        self._mm_sync_dependency_listeners()
        self._mm_sync_coordinator_listener()
        self.async_schedule_update_ha_state(True)

    async def _restore_increasing_time(self) -> None:
        """Continue today's count. A stored ratio without the marker starts at 0."""
        last = await self.async_get_last_state()
        if last is None:
            return
        hours, last_value, last_at = restored_increasing_time(
            last.state, last.attributes
        )
        self._increasing_hours = hours
        self._increasing_last_value = last_value
        self._increasing_last_at = last_at

    def _source_register_row(self) -> dict | None:
        """Coordinator row for the increasing_time source, any scan group."""
        if not self._increasing_entity_id:
            return None
        registry = er.async_get(self.hass)
        entry = registry.async_get(self._increasing_entity_id)
        unique_id = entry.unique_id if entry is not None else None
        coordinator = self._get_coordinator()
        register_data = (
            getattr(coordinator, "register_data", None) if coordinator else None
        )
        return register_row_for_unique_id(register_data, unique_id)

    async def _async_update_increasing_time(self) -> None:
        """Add time since the previous decode when this register's value rose."""
        availability_template = self._availability_template
        if self._availability_template is not None:
            availability_template = self._render_template_source(
                self._availability_template, self._mm_avail_res
            )
        if availability_template is not None:
            try:
                availability_result = await self.hass.async_add_executor_job(
                    availability_template.render
                )
                self._availability_result = bool(availability_result)
            except Exception as err:
                _LOGGER.debug(
                    "Error checking availability for %s: %s", self._log_label, err
                )
                self._availability_result = True
        if hasattr(self, "_availability_result") and not self._availability_result:
            self._attr_native_value = None
            return
        if not self._increasing_entity_id:
            self._attr_native_value = None
            return
        source = self.hass.states.get(self._increasing_entity_id)
        if source is None or source.state in ("unknown", "unavailable", "none", ""):
            self._attr_native_value = None
            return
        try:
            current_value = float(source.state)
        except (TypeError, ValueError):
            self._attr_native_value = None
            return
        row = self._source_register_row()
        if row is None:
            self._attr_native_value = self._increasing_hours
            return
        try:
            processed = row.get("processed_value")
            if processed is None:
                self._attr_native_value = self._increasing_hours
                return
            current_value = float(processed)
        except (TypeError, ValueError):
            self._attr_native_value = self._increasing_hours
            return
        kind = register_read_kind(
            self._increasing_last_register_stamp,
            row.get("timestamp"),
            self._increasing_seen_register_read,
        )
        if kind == "unchanged":
            self._attr_native_value = self._increasing_hours
            return
        current_read_at = dt_util.utcnow()
        self._increasing_last_register_stamp = row.get("timestamp")
        self._increasing_seen_register_read = True
        if kind == "baseline":
            self._increasing_last_value = current_value
            self._increasing_last_at = current_read_at
            self._attr_native_value = self._increasing_hours
            return
        hours, last_value, last_at = apply_increasing_time(
            self._increasing_hours,
            self._increasing_last_value,
            self._increasing_last_at,
            current_value,
            current_read_at,
        )
        self._increasing_hours = hours
        self._increasing_last_value = last_value
        self._increasing_last_at = last_at
        self._attr_native_value = hours

    async def async_will_remove_from_hass(self) -> None:
        """Remove dependency listener when entity is unloaded."""
        if self._unsubscribe_dependency_listener is not None:
            self._unsubscribe_dependency_listener()
            self._unsubscribe_dependency_listener = None
        if self._unsubscribe_coordinator_listener is not None:
            self._unsubscribe_coordinator_listener()
            self._unsubscribe_coordinator_listener = None
        await super().async_will_remove_from_hass()

    @callback
    def _handle_dependency_state_change(self, _event: Any = None) -> None:
        """Recalculate only when a referenced source entity changes."""
        self.async_schedule_update_ha_state(True)

    async def async_update(self) -> None:
        """Update the calculated sensor value."""
        if not self._is_data_available():
            self._attr_native_value = None
            return

        if not self._mm_registry_frozen:
            self._mm_rebuild_registry_templates()
            self._mm_sync_dependency_listeners()
        self._mm_sync_coordinator_listener()

        if self._increasing_time:
            await self._async_update_increasing_time()
            return

        state_template = self._render_template_source(
            self._template, self._mm_state_res
        )
        availability_template = self._availability_template
        if self._availability_template is not None:
            availability_template = self._render_template_source(
                self._availability_template, self._mm_avail_res
            )

        # Update availability first if template exists
        if availability_template is not None:
            try:
                # Use executor_job to safely run the sync render method
                availability_result = await self.hass.async_add_executor_job(
                    availability_template.render
                )
                self._availability_result = bool(availability_result)
            except Exception as e:
                _LOGGER.debug(
                    "Error checking availability for %s: %s", self._log_label, str(e)
                )
                self._availability_result = True  # Default to available if check fails

        # If not available, don't update the state
        if hasattr(self, "_availability_result") and not self._availability_result:
            self._attr_native_value = None
            return

        if state_template is None:
            self._attr_native_value = None
            return

        try:
            # Handle template rendering with proper async/sync detection
            try:
                # Use executor_job to safely run the sync render method
                rendered_value = await self.hass.async_add_executor_job(
                    state_template.render
                )
            except Exception as e:
                if "Cannot be called from within the event loop" in str(e):
                    _LOGGER.debug(
                        "Template rendering issue for %s, trying alternative method",
                        self._log_label,
                    )
                    # Try to get the value directly
                    try:
                        state_template = self._template
                        if state_template is None:
                            rendered_value = None
                        else:
                            rendered_value = state_template.template
                            if hasattr(rendered_value, "result"):
                                rendered_value = rendered_value.result()
                            else:
                                # If all else fails, set to None
                                rendered_value = None
                    except Exception:
                        rendered_value = None
                else:
                    raise

            if rendered_value is None:
                self._attr_native_value = None
                return
            if self._template_error_logged:
                self._template_error_logged = False

            # Handle 'unknown' and 'unavailable' values gracefully
            if isinstance(rendered_value, str):
                if rendered_value.lower() in ["unknown", "unavailable", "none"]:
                    self._attr_native_value = None
                    return
                # Try to convert string to float/int
                try:
                    if "." in rendered_value:
                        self._attr_native_value = float(rendered_value)
                    else:
                        self._attr_native_value = int(rendered_value)
                except (ValueError, TypeError):
                    # If conversion fails, keep as string
                    # Remove suggested_display_precision for string values
                    self._attr_native_value = str(rendered_value)
                    if hasattr(self, "_attr_suggested_display_precision"):
                        self._attr_suggested_display_precision = None
            else:
                # Direct numeric value
                self._attr_native_value = rendered_value
                # Ensure precision is set for numeric values if not already set
                if (
                    not hasattr(self, "_attr_suggested_display_precision")
                    or self._attr_suggested_display_precision is None
                ):
                    precision = self._config.get("precision")
                    if (
                        precision is not None
                        and isinstance(precision, int)
                        and precision > 0
                    ):
                        self._attr_suggested_display_precision = precision
                    else:
                        self._attr_suggested_display_precision = 5

            # Update dynamic icon if template is configured
            if self._mm_icon_jinja and self._attr_native_value is not None:
                try:
                    rendered_icon = await self.hass.async_add_executor_job(
                        self._mm_icon_jinja.render
                    )
                    if rendered_icon and isinstance(rendered_icon, str):
                        self._attr_icon = rendered_icon.strip()
                    #  _LOGGER.debug(
                    #      "Dynamic icon updated for %s: %s",
                    #      self._log_label,
                    #      self._attr_icon,
                    #  )
                except Exception as icon_error:
                    _LOGGER.debug(
                        "Error updating dynamic icon for %s: %s",
                        self._log_label,
                        str(icon_error),
                    )
                    # Keep a rendered icon. A keyed default comes from icons.json.
                    if self._static_icon and not getattr(
                        self, "_attr_translation_key", None
                    ):
                        self._attr_icon = self._static_icon
                    elif "_attr_icon" in vars(self):
                        del self._attr_icon

        except Exception as e:
            message = str(e)
            if (
                "float got invalid input 'unknown'" in message
                or "float got invalid input 'unavailable'" in message
            ):
                _LOGGER.debug(
                    "Sensor %s has unavailable source value, setting to None",
                    self._log_label,
                )
                self._attr_native_value = None
            elif "Cannot be called from within the event loop" in message:
                _LOGGER.debug(
                    "Template rendering issue for %s, setting to None", self._log_label
                )
                self._attr_native_value = None
            else:
                if not self._template_error_logged:
                    _LOGGER.info(
                        "Calculated sensor %s template unavailable; waiting for source entities",
                        self._log_label,
                    )
                    self._template_error_logged = True
                self._attr_native_value = None


class ModbusCalculatedBinarySensor(
    _CalculatedCoordinatorTemplates, ModbusEntity, BinarySensorEntity
):
    """Representation of a calculated binary sensor."""

    def __init__(
        self,
        hass: HomeAssistant,
        config: Dict[str, Any],
        template_name: str | None = None,
        host: str | None = None,
        port: int = 502,
        slave_id: int = 1,
        config_entry_id: str | None = None,
        device_prefix: str
        | None = None,  # Used for display: extracted from unique_id (e.g., "SG_protocol_version" -> "sg")
    ) -> None:
        """Initialize the calculated binary sensor.

        Args:
            device_prefix: Device prefix extracted from unique_id (e.g., "sg" from "SG_protocol_version").
                          Used for entity name display and entity_id construction.
        """
        self.hass = hass
        self._config = config
        self._template_name = template_name
        self._host = host
        self._port = port
        self._slave_id = slave_id
        self._config_entry_id = config_entry_id
        self._template_error_logged = False
        # A translated entity deliberately has no instance ``_attr_name``:
        # Home Assistant uses the absent attribute to reach its translation
        # lookup. Keep an independent label for diagnostics instead.
        self._log_label = str(
            config.get("name") or config.get("unique_id") or "Unknown Binary Sensor"
        )

        # Name is already processed by coordinator with prefix via _process_entities_with_prefix
        self.apply_template_identity(
            config,
            domain="binary_sensor",
            fallback_name=config.get("name", "Unknown Binary Sensor"),
        )

        # Store prefix for entity_id construction if needed
        self._prefix = config.get("device_prefix") or device_prefix or "unknown"

        # Template processing - support 'state' parameter
        template_str = config.get("state", "")
        if not template_str:
            raise ValueError(
                f"Calculated binary sensor {config.get('name', 'unknown')} has no state template defined"
            )

        self._raw_state = template_str
        self._raw_availability = config.get("availability")
        self._template: Template | None = None
        self._availability_template: Template | None = None
        self._mm_state_res: str | None = None
        self._mm_avail_res: str | None = None
        self._mm_registry_frozen = False
        self._mm_any_markers = _mm_template_fields_have_markers(
            self._raw_state, self._raw_availability
        )
        self._mm_hass_add_done = False
        self._mm_rebuild_registry_templates_binary()

        self._unsubscribe_dependency_listener: Callable[[], None] | None = None
        self._unsubscribe_coordinator_listener = None

        # Entity attributes
        self._attr_device_class = config.get("device_class")
        self._attr_is_on = None

        self._mm_group = get_entity_mm_group(config) or "calculated"

        # Use device_info from config (already attached by coordinator)
        device_info_from_config = config.get("device_info")
        if device_info_from_config:
            self.set_device_info_from_mapping(device_info_from_config)
        else:
            _LOGGER.error(
                "Calculated binary sensor %s missing device_info. Coordinator should provide this.",
                self._log_label,
            )
            raise ValueError("device_info missing from coordinator")

        _LOGGER.debug(
            "Created calculated binary sensor: %s (unique_id: %s, mm_group: %s)",
            self._log_label,
            self._attr_unique_id,
            self._mm_group,
        )

    # device_info is now handled via _attr_device_info (DeviceInfo object)
    # Home Assistant will automatically use _attr_device_info for device membership

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        if not self._is_data_available():
            return False
        if self._availability_template is None:
            return True

        try:
            # Use cached result
            if not hasattr(self, "_availability_result"):
                self._availability_result = True
            return bool(self._availability_result)
        except Exception as e:
            _LOGGER.error(
                "Error checking availability for %s: %s", self._log_label, str(e)
            )
            return True

    def _get_coordinator(self) -> Any:
        """Get the coordinator for this entity's loaded config entry."""
        from .runtime_data import coordinator_for_entry_id

        return coordinator_for_entry_id(self.hass, self._config_entry_id)

    def _is_data_available(self) -> bool:
        """Return False if the hub is offline or last update failed."""
        coordinator = self._get_coordinator()
        if not coordinator:
            return True
        if not is_coordinator_connected(coordinator):
            return False
        return bool(getattr(coordinator, "last_update_success", True))

    def _mm_rebuild_registry_templates_binary(self) -> None:
        """Resolve [[mm:…]] for binary calculated; freeze when all markers match."""
        if self._mm_registry_frozen:
            return

        def resolve_one(raw: str | None) -> tuple[str, bool]:
            if not raw:
                return "", True
            out, ok = resolve_mm_registry_markers_ex(self.hass, raw)
            return out, ok

        def field_ok(raw: str | None, ok: bool) -> bool:
            if not raw or "[[mm:" not in raw:
                return True
            return ok

        state_s, s_ok = resolve_one(self._raw_state)
        if self._raw_availability:
            avail_s, a_ok = resolve_one(self._raw_availability)
        else:
            avail_s, a_ok = "", True

        self._mm_state_res = state_s
        try:
            self._template = Template(state_s, self.hass)
        except Exception as e:
            _LOGGER.error("Error creating template for %s: %s", self._log_label, str(e))
            raise

        if self._raw_availability:
            self._mm_avail_res = avail_s
            try:
                self._availability_template = Template(avail_s, self.hass)
            except Exception as e:
                _LOGGER.error(
                    "Error creating availability template for %s: %s",
                    self._log_label,
                    str(e),
                )
                raise
        else:
            self._mm_avail_res = None
            self._availability_template = None

        fully = field_ok(self._raw_state, s_ok) and field_ok(
            self._raw_availability, a_ok
        )
        if fully:
            self._mm_registry_frozen = True
            _LOGGER.debug(
                "MM registry markers frozen for %s (no further registry lookups)",
                self._log_label,
            )

        self._dependency_entity_ids = _filter_placeholder_entity_deps(
            _extract_template_entity_ids(
                state_s,
                avail_s if self._raw_availability else None,
            )
        )

    def _mm_sync_dependency_listeners_binary(self) -> None:
        """(Re)subscribe when dependency entity_ids change."""
        if not self._mm_hass_add_done:
            return
        new_ids = frozenset(self._dependency_entity_ids)
        if new_ids == getattr(self, "_mm_listener_ids", None):
            return
        self._mm_listener_ids = new_ids
        if self._unsubscribe_dependency_listener is not None:
            self._unsubscribe_dependency_listener()
            self._unsubscribe_dependency_listener = None
        if new_ids:
            self._unsubscribe_dependency_listener = async_track_state_change_event(
                self.hass,
                list(new_ids),
                self._handle_dependency_state_change,
            )
        self._mm_sync_coordinator_listener()

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        """Return entity specific state attributes."""
        # Create a register_config-like dict for the central function
        # Calculated entities don't have register addresses, so we use None/0
        register_config_like = {
            "address": self._config.get("address", 0),  # May not exist for calculated
            "data_type": self._config.get("data_type"),  # May not exist
            "slave_id": self._slave_id,
            "input_type": self._config.get("input_type"),  # May not exist
            "scale": self._config.get("scale"),
            "offset": self._config.get("offset"),
            "precision": self._config.get("precision"),
            "mm_group": self._mm_group,
            "scan_interval": self._config.get("scan_interval"),
            "swap": self._config.get("swap"),
        }

        # Use central function and add calculated-specific attributes
        return create_base_extra_state_attributes(
            unique_id=self._attr_unique_id,
            register_config=register_config_like,
            scan_interval=self._config.get("scan_interval"),
            additional_attributes={
                "template": self._template_name,
                "prefix": self._prefix,
                "calculation_type": "binary_state",
            },
        )

    @property
    def should_poll(self) -> bool:
        """Use event-driven updates when dependencies are known, fallback to polling."""
        if (not self._mm_registry_frozen) and self._mm_any_markers:
            return True
        return not bool(self._dependency_entity_ids)

    async def async_added_to_hass(self) -> None:
        """Register dependency listener for targeted recalculation."""
        await super().async_added_to_hass()
        self._mm_hass_add_done = True
        self._mm_rebuild_registry_templates_binary()
        self._mm_sync_dependency_listeners_binary()
        self.async_schedule_update_ha_state(True)

    async def async_will_remove_from_hass(self) -> None:
        """Remove dependency listener when entity is unloaded."""
        if self._unsubscribe_dependency_listener is not None:
            self._unsubscribe_dependency_listener()
            self._unsubscribe_dependency_listener = None
        if self._unsubscribe_coordinator_listener is not None:
            self._unsubscribe_coordinator_listener()
            self._unsubscribe_coordinator_listener = None
        await super().async_will_remove_from_hass()

    @callback
    def _handle_dependency_state_change(self, _event: Any = None) -> None:
        """Recalculate only when a referenced source entity changes."""
        self.async_schedule_update_ha_state(True)

    async def async_update(self) -> None:
        """Update the calculated binary sensor value."""
        if not self._is_data_available():
            self._attr_is_on = None
            return

        if not self._mm_registry_frozen:
            self._mm_rebuild_registry_templates_binary()
            self._mm_sync_dependency_listeners_binary()
        self._mm_sync_coordinator_listener()

        state_template = self._render_template_source(
            self._template, self._mm_state_res
        )
        availability_template = self._availability_template
        if self._availability_template is not None:
            availability_template = self._render_template_source(
                self._availability_template, self._mm_avail_res
            )

        # Update availability first if template exists
        if availability_template is not None:
            try:
                availability_result = await self.hass.async_add_executor_job(
                    availability_template.render
                )
                self._availability_result = bool(availability_result)
            except Exception as e:
                _LOGGER.debug(
                    "Error checking availability for %s: %s", self._log_label, str(e)
                )
                self._availability_result = True

        # If not available, don't update the state
        if hasattr(self, "_availability_result") and not self._availability_result:
            self._attr_is_on = None
            return

        if state_template is None:
            self._attr_is_on = None
            return

        try:
            # Handle template rendering
            try:
                rendered_value = await self.hass.async_add_executor_job(
                    state_template.render
                )
            except Exception as e:
                if "Cannot be called from within the event loop" in str(e):
                    _LOGGER.debug(
                        "Template rendering issue for %s, trying alternative method",
                        self._log_label,
                    )
                    try:
                        current_template = self._template
                        if current_template is None:
                            rendered_value = None
                        else:
                            rendered_value = current_template.template
                        if hasattr(rendered_value, "result"):
                            rendered_value = rendered_value.result()
                        else:
                            rendered_value = None
                    except Exception:
                        rendered_value = None
                else:
                    if not self._template_error_logged:
                        _LOGGER.info(
                            "Calculated binary sensor %s template unavailable; waiting for source entities",
                            self._log_label,
                        )
                        self._template_error_logged = True
                    self._attr_is_on = None
                    return

            if rendered_value is None:
                self._attr_is_on = None
                return
            if self._template_error_logged:
                self._template_error_logged = False

            # Convert rendered value to boolean
            if isinstance(rendered_value, bool):
                self._attr_is_on = rendered_value
            elif isinstance(rendered_value, (int, float)):
                # For numeric values, 0 is False, anything else is True
                self._attr_is_on = bool(rendered_value) and rendered_value != 0
            elif isinstance(rendered_value, str):
                # For strings, check for special values first
                rendered_lower = rendered_value.lower().strip()
                if rendered_lower in ["unknown", "unavailable", "none", ""]:
                    self._attr_is_on = None
                elif rendered_lower in ["on", "true", "1", "yes"]:
                    self._attr_is_on = True
                elif rendered_lower in ["off", "false", "0", "no"]:
                    self._attr_is_on = False
                else:
                    # Try to convert to boolean/int
                    try:
                        self._attr_is_on = bool(int(rendered_value))
                    except (ValueError, TypeError):
                        # If conversion fails, log warning and treat as False
                        _LOGGER.warning(
                            "Binary sensor %s received unrecognized string value: '%s', treating as False",
                            self._log_label,
                            rendered_value,
                        )
                        self._attr_is_on = False
            else:
                # Fallback: convert to bool
                self._attr_is_on = (
                    bool(rendered_value) if rendered_value is not None else None
                )

        #  _LOGGER.debug(
        #      "Binary sensor %s updated: state=%s (rendered=%s)",
        #      self._log_label,
        #      self._attr_is_on,
        #      rendered_value,
        #  )

        except Exception as e:
            _LOGGER.error(
                "Error updating calculated binary sensor %s: %s",
                self._log_label,
                str(e),
            )
            self._attr_is_on = None
