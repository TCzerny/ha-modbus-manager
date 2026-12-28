"""Modbus Manager Coordinator Text Platform."""

from __future__ import annotations

from typing import Any

from homeassistant.components.text import TextEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_ENTRY_TYPE, ENTRY_TYPE_COMBINED_DEVICE
from .coordinator import ModbusCoordinator
from .device_utils import (
    async_load_icons_json_keys,
    create_base_extra_state_attributes,
    is_coordinator_connected,
)
from .dynamic_devices import remember_platform_adder, take_new_entities
from .entity import ModbusEntity, action_error
from .logger import ModbusManagerLogger
from .modbus_utils import reject_hex_encoding_for_control
from .runtime_data import ModbusManagerConfigEntry, runtime_from_entry

_LOGGER = ModbusManagerLogger(__name__)

# Writes go through the coordinator lock. 0 means Home Assistant does not queue actions.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ModbusManagerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    only_missing: bool = False,
) -> None:
    """Set up Modbus Manager coordinator text entities from a config entry."""
    await async_load_icons_json_keys(hass)
    if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE:
        return
    runtime = runtime_from_entry(entry)
    if runtime is None or runtime.coordinator is None:
        return
    coordinator = runtime.coordinator
    if not only_missing:
        remember_platform_adder(entry, "text", async_add_entities)

    # Get all entities from coordinator (structured dict)
    entities_dict = await coordinator._collect_all_registers()

    # Get controls and filter for text type
    controls = entities_dict.get("controls", [])
    text_controls = [c for c in controls if c.get("type") == "text"]

    entities_by_subentry: dict[str | None, list] = {}

    for register_config in text_controls:
        try:
            entity = ModbusCoordinatorText(coordinator, register_config)
            subentry_id = register_config.get("config_subentry_id")
            entities_by_subentry.setdefault(subentry_id, []).append(entity)
            _LOGGER.debug(
                "ModbusCoordinatorText created: %s (key: %s)",
                entity.unique_id,
                entity._register_key,
            )
        except Exception as e:
            _LOGGER.error(
                "Error creating text entity %s: %s",
                register_config.get("name", "unknown"),
                str(e),
            )

    entities_count = 0
    for subentry_id, entities in entities_by_subentry.items():
        entities = take_new_entities(entry, "text", entities, only_missing)
        if not entities:
            continue
        entities_count += len(entities)
        if subentry_id:
            async_add_entities(entities, config_subentry_id=subentry_id)
        else:
            async_add_entities(entities)
    if entities_count:
        _LOGGER.debug("Created %d coordinator text entities", entities_count)
    else:
        _LOGGER.debug("No coordinator text entities created")


class ModbusCoordinatorText(ModbusEntity, TextEntity):
    """Representation of a Modbus Coordinator Text Entity."""

    def __init__(self, coordinator: ModbusCoordinator, register_config: dict[str, Any]):
        """Initialize the coordinator text entity."""
        reject_hex_encoding_for_control(register_config.get("encoding", "utf-8"))
        self._coordinator = coordinator
        self._register_config = register_config

        # Extract basic properties
        # unique_id is already processed by coordinator with prefix via _process_entities_with_prefix
        self._name = register_config.get("name", "Unknown Text Entity")
        self._unique_id = register_config.get("unique_id", "unknown")
        self._address = register_config.get("address", 0)
        self._input_type = register_config.get("input_type", "holding")
        self._data_type = register_config.get("data_type", "string")
        self._scan_interval = register_config.get("scan_interval", 30)

        # Text-specific properties
        self._min_length = register_config.get("min_length", 0)
        self._max_length = register_config.get("max_length", 255)
        self._pattern = register_config.get("pattern", None)
        self._mode = register_config.get("mode", "text")

        # Create register key for coordinator lookup
        self._register_key = f"{self._unique_id}_{self._address}"

        self.apply_template_identity(
            register_config,
            domain="text",
            fallback_name=self._name,
            set_force_update=True,
            set_category=True,
        )
        # Get device info from register_config (provided by coordinator)
        device_info = register_config.get("device_info")
        if not device_info:
            _LOGGER.error(
                "Text entity %s missing device_info. Coordinator should provide this.",
                self._name,
            )
            raise ValueError("device_info missing from coordinator")

        # Set text entity properties
        self._attr_native_min = self._min_length
        self._attr_native_max = self._max_length
        self._attr_pattern = self._pattern
        self._attr_mode = self._mode

        # device_info already retrieved above for prefix extraction
        self.set_device_info_from_mapping(device_info)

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
            additional_attributes={
                # Text-specific static values
                "min_length": self._min_length,
                "max_length": self._max_length,
                "pattern": self._pattern,
                "mode": self._mode,
            },
        )

        # Add optional attributes if present
        if register_config.get("map"):
            self._attr_extra_state_attributes["map"] = register_config["map"]
        if register_config.get("flags"):
            self._attr_extra_state_attributes["flags"] = register_config["flags"]
        if register_config.get("options"):
            self._attr_extra_state_attributes["options"] = register_config["options"]

    @property
    def native_value(self) -> str | None:
        """Return the current value of the text entity."""
        if not self._coordinator.data:
            return None

        register_data = self._coordinator.data.get(self._register_key)
        if register_data is None:
            return None

        # Extract the processed value
        processed_value = register_data.get("processed_value")
        if processed_value is None:
            return None

        # Convert to string
        if isinstance(processed_value, str):
            return processed_value
        else:
            return str(processed_value)

    @property
    def available(self) -> bool:
        """Return if the entity is available."""
        return (
            is_coordinator_connected(self._coordinator)
            and self._coordinator.last_update_success
        )

    async def async_set_value(self, value: str) -> None:
        """Set the text value."""
        # For text entities, we typically write to holding registers
        if self._input_type == "holding":
            try:
                from .modbus_utils import (
                    encode_register_write_value,
                    get_write_call_type,
                )

                write_function_code = self._register_config.get("write_function_code")
                slave_id = self._register_config.get("slave_id", 1)
                write_value, count = encode_register_write_value(
                    value, self._register_config
                )
                call_type = get_write_call_type(count, write_function_code)

                result = await self._coordinator.async_pb_write(
                    slave_id,
                    self._address,
                    write_value,
                    call_type,
                )
                if not result:
                    raise action_error(
                        HomeAssistantError, "write_failed", name=self._name
                    )
                _LOGGER.debug(
                    "Text value written to register %d: %s", self._address, value
                )
            except (HomeAssistantError, ServiceValidationError):
                raise
            except ValueError as err:
                raise action_error(
                    ServiceValidationError, "invalid_value", name=self._name
                ) from err
            except Exception as err:
                raise action_error(
                    HomeAssistantError, "write_failed", name=self._name
                ) from err
        else:
            raise action_error(ServiceValidationError, "read_only", name=self._name)

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._coordinator.async_add_listener(self._handle_coordinator_update)
        )

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        try:
            # Update raw/processed/numeric values in attributes if available
            if self._coordinator.data:
                register_data = self._coordinator.data.get(self._register_key)
                if register_data:
                    raw_value = register_data.get("raw_value")
                    processed_value = register_data.get("processed_value")
                    numeric_value = register_data.get("numeric_value")

                    # Update extra_state_attributes with raw/processed/numeric values
                    self._attr_extra_state_attributes = {
                        **self._attr_extra_state_attributes,
                        "raw_value": raw_value if raw_value is not None else "N/A",
                        "processed_value": (
                            processed_value if processed_value is not None else "N/A"
                        ),
                    }
                    if numeric_value is not None:
                        self._attr_extra_state_attributes[
                            "numeric_value"
                        ] = numeric_value
        except Exception as e:
            _LOGGER.debug("Error updating text attributes: %s", str(e))

        self.async_write_ha_state()
