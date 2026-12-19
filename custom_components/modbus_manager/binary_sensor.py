"""Modbus Manager Coordinator Binary Sensor Platform."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .combined_entities import (
    CombinedAvailabilityBinarySensor,
    CombinedComputedBinarySensor,
)
from .combined_specs import COMBINED_BINARY_METRIC_SPECS, combination_type_for_entry
from .const import CONF_ENTRY_TYPE, CONF_MM_GROUP, ENTRY_TYPE_COMBINED_DEVICE
from .coordinator import ModbusCoordinator
from .device_utils import (
    async_load_icons_json_keys,
    create_base_extra_state_attributes,
    get_entity_mm_group,
    is_coordinator_connected,
)
from .dynamic_devices import remember_platform_adder, take_new_entities
from .entity import ModbusEntity
from .logger import ModbusManagerLogger
from .modbus_utils import is_valid_modbus_address
from .runtime_data import ModbusManagerConfigEntry, runtime_from_entry

_LOGGER = ModbusManagerLogger(__name__)

# Coordinator reads are already serialized. 0 means Home Assistant does not queue updates.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ModbusManagerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    only_missing: bool = False,
) -> None:
    """Set up Modbus Manager coordinator binary sensors from a config entry."""
    await async_load_icons_json_keys(hass)
    try:
        # Get coordinator from hass.data
        runtime = runtime_from_entry(entry)
        coordinator = runtime.coordinator if runtime is not None else None

        if not coordinator:
            _LOGGER.error("No coordinator found for entry %s", entry.entry_id)
            return

        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE:
            combined_binary_entities: list[Any] = [
                CombinedAvailabilityBinarySensor(
                    coordinator,
                    entry,
                    "combined_source_a_available",
                    "Source A Available",
                ),
                CombinedAvailabilityBinarySensor(
                    coordinator,
                    entry,
                    "combined_source_b_available",
                    "Source B Available",
                ),
                CombinedAvailabilityBinarySensor(
                    coordinator,
                    entry,
                    "combined_any_source_available",
                    "Any Source Available",
                ),
            ]
            combination_type = combination_type_for_entry(hass, entry)
            binary_specs = COMBINED_BINARY_METRIC_SPECS.get(combination_type or "", {})
            for metric_key, metric_spec in binary_specs.items():
                combined_binary_entities.append(
                    CombinedComputedBinarySensor(
                        coordinator,
                        entry,
                        metric_key,
                        str(metric_spec.get("name", metric_key)),
                    )
                )
            async_add_entities(combined_binary_entities)
            return

        if not only_missing:
            remember_platform_adder(entry, "binary_sensor", async_add_entities)

        # Get binary sensors from coordinator (structured dict)
        entities_dict = await coordinator._collect_all_registers()
        binary_sensor_configs = entities_dict.get("binary_sensors", [])

        if not binary_sensor_configs:
            _LOGGER.debug("No binary sensor configs found in coordinator registers")
            return

        # All config entries should have devices array after migration
        devices = entry.data.get("devices")
        if not devices or not isinstance(devices, list):
            _LOGGER.error(
                "Config entry missing devices array. Please re-run the config flow to migrate."
            )
            return

        hub_config = entry.data.get("hub", {})
        host = hub_config.get("host") or entry.data.get("host", "unknown")
        port = hub_config.get("port") or entry.data.get("port", 502)

        entities_by_subentry: dict[str | None, list] = {}

        # NEW STRUCTURE: device_info is already in register configs from coordinator
        if True:  # Always use new structure after migration
            # NEW STRUCTURE: Separate template-based and register-based binary sensors
            _LOGGER.debug(
                "Using devices array structure with coordinator-provided device_info"
            )

            for config in binary_sensor_configs:
                try:
                    # Check if this is a template-based binary_sensor (has 'state' template, no 'address')
                    # or a register-based binary_sensor (has 'address')
                    has_state_template = config.get("state") is not None
                    has_address = is_valid_modbus_address(config.get("address"))

                    if has_state_template and not has_address:
                        # Template-based binary sensor - use ModbusCalculatedBinarySensor
                        from .calculated import ModbusCalculatedBinarySensor

                        device_info = config.get("device_info", {})
                        unique_id = config.get("unique_id", "")
                        # Extract device prefix from config (set by coordinator) or fallback to unique_id
                        device_prefix = config.get("device_prefix")
                        if not device_prefix:
                            # Fallback: extract from unique_id if not in config
                            device_prefix = (
                                unique_id.split("_")[0].lower()
                                if "_" in unique_id
                                else "unknown"
                            )

                        template_name = device_info.get("model", "unknown")

                        calculated_entity = ModbusCalculatedBinarySensor(
                            hass=hass,
                            config=config,
                            template_name=template_name,
                            host=host,
                            port=port,
                            slave_id=config.get("slave_id", 1),
                            config_entry_id=entry.entry_id,
                            device_prefix=device_prefix,
                        )
                        subentry_id = config.get("config_subentry_id")
                        entities_by_subentry.setdefault(subentry_id, []).append(
                            calculated_entity
                        )
                        _LOGGER.debug(
                            "Created calculated binary sensor: %s", config.get("name")
                        )

                    elif has_address:
                        # Register-based binary sensor - use ModbusCoordinatorBinarySensor
                        device_info = config.get("device_info")
                        if not device_info:
                            _LOGGER.warning(
                                "Binary sensor %s missing device_info from coordinator",
                                config.get("name"),
                            )
                            continue

                        register_entity = ModbusCoordinatorBinarySensor(
                            coordinator=coordinator,
                            register_config=config,
                            device_info=device_info,
                        )
                        subentry_id = config.get("config_subentry_id")
                        entities_by_subentry.setdefault(subentry_id, []).append(
                            register_entity
                        )
                        _LOGGER.debug(
                            "Created coordinator binary sensor: %s", config.get("name")
                        )

                    else:
                        _LOGGER.warning(
                            "Binary sensor %s has neither state template nor address, skipping",
                            config.get("name"),
                        )

                except Exception as e:
                    _LOGGER.error(
                        "Error creating binary sensor %s: %s",
                        config.get("name", "unknown"),
                        str(e),
                    )

        entities_count = 0
        for subentry_id, entities in entities_by_subentry.items():
            entities = take_new_entities(entry, "binary_sensor", entities, only_missing)
            if not entities:
                continue
            entities_count += len(entities)
            if subentry_id:
                async_add_entities(entities, config_subentry_id=subentry_id)
            else:
                async_add_entities(entities)
        if entities_count:
            _LOGGER.debug("Created %d binary sensors", entities_count)
        else:
            _LOGGER.debug("No binary sensors created")

    except Exception as e:
        _LOGGER.error("Error setting up coordinator binary sensors: %s", str(e))


class ModbusCoordinatorBinarySensor(ModbusEntity, BinarySensorEntity):
    """Representation of a Modbus Coordinator Binary Sensor."""

    def __init__(
        self,
        coordinator: ModbusCoordinator,
        register_config: dict[str, Any],
        device_info: dict[str, Any],
    ):
        """Initialize the coordinator binary sensor."""
        self._coordinator = coordinator
        self._register_config = register_config
        self.set_device_info_from_mapping(device_info)

        # Extract basic properties (already processed by coordinator)
        # unique_id is already processed by coordinator with prefix via _process_entities_with_prefix
        self._name = register_config.get("name", "Unknown Binary Sensor")
        self._unique_id = register_config.get("unique_id", "unknown")
        self._address = register_config.get("address", 0)
        self._input_type = register_config.get("input_type", "holding")
        self._data_type = register_config.get("data_type", "uint16")
        self._scan_interval = register_config.get("scan_interval", 30)

        # Create register key for coordinator lookup
        self._register_key = f"{self._unique_id}_{self._address}"

        self.apply_template_identity(
            register_config,
            domain="binary_sensor",
            fallback_name=self._name,
            set_force_update=True,
            set_category=True,
            default_category=EntityCategory.DIAGNOSTIC,
        )
        device_class = register_config.get("device_class")
        if device_class in (None, "", "None"):
            device_class = None
        self._attr_device_class = device_class

        # Minimize extra_state_attributes - only include static/essential attributes
        # Ensure slave_id is in register_config for base attributes
        register_config_with_slave = register_config.copy()
        if "slave_id" not in register_config_with_slave:
            register_config_with_slave["slave_id"] = coordinator.entry.data.get(
                "slave_id", 1
            )

        self._attr_extra_state_attributes = create_base_extra_state_attributes(
            unique_id=self._attr_unique_id,
            register_config=register_config_with_slave,
            scan_interval=self._scan_interval,
        )
        if "unit_of_measurement" in register_config:
            self._attr_extra_state_attributes["unit_of_measurement"] = register_config[
                "unit_of_measurement"
            ]
        if "device_class" in register_config:
            self._attr_extra_state_attributes["device_class"] = register_config[
                "device_class"
            ]
        if "state_class" in register_config:
            self._attr_extra_state_attributes["state_class"] = register_config[
                "state_class"
            ]
        mm_group = get_entity_mm_group(register_config)
        if mm_group is not None:
            self._attr_extra_state_attributes[CONF_MM_GROUP] = mm_group
        if "map" in register_config:
            self._attr_extra_state_attributes["map"] = register_config["map"]
        if "flags" in register_config:
            self._attr_extra_state_attributes["flags"] = register_config["flags"]
        if "options" in register_config:
            self._attr_extra_state_attributes["options"] = register_config["options"]
        if "swap" in register_config:
            self._attr_extra_state_attributes["swap"] = register_config["swap"]

    @property
    def is_on(self) -> bool | None:
        """Return the state of the binary sensor."""
        if not self._coordinator.data:
            return None

        register_data = self._coordinator.data.get(self._register_key)
        if register_data is None:
            return None

        # Extract the processed value
        processed_value = register_data.get("processed_value")
        if processed_value is None:
            return None

        # Convert to boolean based on data type and value
        if isinstance(processed_value, bool):
            return processed_value
        elif isinstance(processed_value, (int, float)):
            # For numeric values, consider 0 as False, anything else as True
            return bool(processed_value)
        elif isinstance(processed_value, str):
            # For string values, consider empty string as False, anything else as True
            return bool(processed_value.strip())
        else:
            return None

    @property
    def available(self) -> bool:
        """Return if the entity is available."""
        return (
            is_coordinator_connected(self._coordinator)
            and self._coordinator.last_update_success
        )

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._coordinator.async_add_listener(self._handle_coordinator_update)
        )

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()
