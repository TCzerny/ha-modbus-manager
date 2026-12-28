"""Modbus Manager Coordinator Button Platform."""

from __future__ import annotations

from typing import Any

from homeassistant.components.button import ButtonEntity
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
from .runtime_data import ModbusManagerConfigEntry, runtime_from_entry

_LOGGER = ModbusManagerLogger(__name__)

# Writes go through the coordinator lock. 0 means Home Assistant does not queue actions.
PARALLEL_UPDATES = 0


def button_write_value(register_config: dict[str, Any]) -> Any:
    """Value written when the button is pressed.

    Only ``button_press_value`` is read, including 0. ``write_value`` belongs
    to switches. A button without ``button_press_value`` writes 1.
    """
    press = register_config.get("button_press_value")
    if "button_press_value" in register_config and press is not None:
        return press
    return 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ModbusManagerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    only_missing: bool = False,
) -> None:
    """Set up Modbus Manager coordinator button entities from a config entry."""
    await async_load_icons_json_keys(hass)
    if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE:
        return
    runtime = runtime_from_entry(entry)
    if runtime is None or runtime.coordinator is None:
        return
    coordinator = runtime.coordinator
    if not only_missing:
        remember_platform_adder(entry, "button", async_add_entities)

    # Get all entities from coordinator (structured dict)
    entities_dict = await coordinator._collect_all_registers()

    # Get controls and filter for button type
    controls = entities_dict.get("controls", [])
    button_controls = [c for c in controls if c.get("type") == "button"]

    entities_by_subentry: dict[str | None, list] = {}

    for register_config in button_controls:
        try:
            entity = ModbusCoordinatorButton(coordinator, register_config)
            subentry_id = register_config.get("config_subentry_id")
            entities_by_subentry.setdefault(subentry_id, []).append(entity)
            _LOGGER.debug(
                "ModbusCoordinatorButton created: %s (key: %s)",
                entity.unique_id,
                entity._register_key,
            )
        except Exception as e:
            _LOGGER.error(
                "Error creating button entity %s: %s",
                register_config.get("name", "unknown"),
                str(e),
            )

    entities_count = 0
    for subentry_id, entities in entities_by_subentry.items():
        entities = take_new_entities(entry, "button", entities, only_missing)
        if not entities:
            continue
        entities_count += len(entities)
        if subentry_id:
            async_add_entities(entities, config_subentry_id=subentry_id)
        else:
            async_add_entities(entities)
    if entities_count:
        _LOGGER.debug("Created %d coordinator button entities", entities_count)
    else:
        _LOGGER.debug("No coordinator button entities created")


class ModbusCoordinatorButton(ModbusEntity, ButtonEntity):
    """Representation of a Modbus Coordinator Button Entity."""

    def __init__(self, coordinator: ModbusCoordinator, register_config: dict[str, Any]):
        """Initialize the coordinator button entity."""
        self._coordinator = coordinator
        self._register_config = register_config

        # Extract basic properties
        # unique_id is already processed by coordinator with prefix via _process_entities_with_prefix
        self._name = register_config.get("name", "Unknown Button")
        self._unique_id = register_config.get("unique_id", "unknown")
        self._address = register_config.get("address", 0)
        self._input_type = register_config.get("input_type", "holding")
        self._data_type = register_config.get("data_type", "uint16")
        self._scan_interval = register_config.get("scan_interval", 30)

        # Button-specific properties
        self._button_press_value = button_write_value(register_config)
        self._button_press_duration = register_config.get("button_press_duration", 0)

        # Create register key for coordinator lookup
        self._register_key = f"{self._unique_id}_{self._address}"

        self.apply_template_identity(
            register_config,
            domain="button",
            fallback_name=self._name,
            set_force_update=True,
            set_category=True,
        )
        # Get device info from register_config (provided by coordinator)
        device_info = register_config.get("device_info")
        if not device_info:
            _LOGGER.error(
                "Button %s missing device_info. Coordinator should provide this.",
                self._name,
            )
            raise ValueError("device_info missing from coordinator")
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
                # Button-specific static values
                "button_press_value": self._button_press_value,
                "button_press_duration": self._button_press_duration,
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
    def available(self) -> bool:
        """Return if the entity is available."""
        return (
            is_coordinator_connected(self._coordinator)
            and self._coordinator.last_update_success
        )

    async def async_press(self) -> None:
        """Handle the button press."""
        try:
            # Write the button press value to the register
            if self._input_type == "holding":
                from .modbus_utils import (
                    encode_register_write_value,
                    get_write_call_type,
                )

                write_function_code = self._register_config.get("write_function_code")
                slave_id = self._register_config.get("slave_id", 1)

                write_value, count = encode_register_write_value(
                    self._button_press_value, self._register_config
                )
                call_type = get_write_call_type(count, write_function_code)

                result = await self._coordinator.async_pb_write(
                    slave_id,
                    self._address,
                    write_value,
                    call_type,
                    refresh=self._button_press_duration <= 0,
                )
                if not result:
                    raise action_error(
                        HomeAssistantError, "write_failed", name=self._name
                    )
                _LOGGER.debug(
                    "Button pressed: wrote value %d to register %d",
                    self._button_press_value,
                    self._address,
                )

                # If there's a duration specified, reset the value after that time
                if self._button_press_duration > 0:
                    import asyncio

                    await asyncio.sleep(self._button_press_duration)
                    reset_value, reset_count = encode_register_write_value(
                        0, self._register_config
                    )
                    reset_call_type = get_write_call_type(
                        reset_count, write_function_code
                    )
                    reset_result = await self._coordinator.async_pb_write(
                        slave_id,
                        self._address,
                        reset_value,
                        reset_call_type,
                    )
                    if not reset_result:
                        raise action_error(
                            HomeAssistantError, "write_failed", name=self._name
                        )
                    _LOGGER.debug(
                        "Button reset: wrote value 0 to register %d after %d seconds",
                        self._address,
                        self._button_press_duration,
                    )
            else:
                raise action_error(ServiceValidationError, "read_only", name=self._name)

        except (HomeAssistantError, ServiceValidationError):
            raise
        except Exception as err:
            raise action_error(
                HomeAssistantError, "write_failed", name=self._name
            ) from err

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
            _LOGGER.debug("Error updating button attributes: %s", str(e))

        self.async_write_ha_state()
