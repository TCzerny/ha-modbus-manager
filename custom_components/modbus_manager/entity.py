"""Base entity shared by every Modbus Manager platform."""

from __future__ import annotations

from typing import Any, cast

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo, Entity, EntityCategory

from .const import DOMAIN
from .device_utils import apply_template_entity_display, apply_template_icon


class ModbusEntity(Entity):
    """Name, unique id, and device info for one template row or fixed entity.

    Template rows keep the unique id already stored on the row. Callers that
    build an id themselves pass that same string in. This module does not
    invent a new id and does not read or write config-entry keys.
    """

    _attr_has_entity_name = True

    def apply_template_identity(
        self,
        register_config: dict[str, Any],
        *,
        domain: str,
        fallback_name: str,
        set_force_update: bool = False,
        set_category: bool = False,
        default_category: EntityCategory | None = None,
    ) -> None:
        """Apply the shared template name, unique id, and optional category.

        ``unique_id`` stays ``register_config.get("unique_id", "unknown")``.
        """
        apply_template_entity_display(
            self,
            register_config,
            fallback_name=fallback_name,
        )
        apply_template_icon(self, register_config, domain)
        self._attr_unique_id = register_config.get("unique_id", "unknown")
        default_entity_id = register_config.get("default_entity_id")
        if default_entity_id:
            if isinstance(default_entity_id, str):
                default_entity_id = default_entity_id.lower()
            if "." in default_entity_id:
                self.entity_id = default_entity_id
            else:
                self.entity_id = f"{domain}.{default_entity_id}"
        if set_force_update:
            self._attr_force_update = register_config.get("force_update", False)
        if set_category:
            self._attr_entity_category = _category_from_template(
                register_config.get("entity_category"),
                default_category,
            )

    def set_device_info(self, device_info: DeviceInfo | None) -> None:
        """Attach a device that the caller already built."""
        self._attr_device_info = device_info

    def set_device_info_from_mapping(self, device_info: dict[str, Any]) -> None:
        """Attach device info from the coordinator mapping."""
        self._attr_device_info = cast(DeviceInfo, device_info)

    def assign_fixed_identity(
        self,
        *,
        unique_id: str,
        name: str,
        translation_key: str | None = None,
        device_info: DeviceInfo | None = None,
        entity_category: EntityCategory | None = None,
    ) -> None:
        """Set identity fields whose values the caller already computed.

        A translation key is the displayed name. ``_attr_name`` stays unset
        in that case, because Home Assistant prefers it over the translation.
        ``unique_id`` is the value the caller already computed.
        """
        self._attr_has_entity_name = True
        if translation_key is not None:
            self._attr_translation_key = translation_key
            if hasattr(self, "_attr_name"):
                del self._attr_name
        else:
            self._attr_name = name
        self._attr_unique_id = unique_id
        if entity_category is not None:
            self._attr_entity_category = entity_category
        self._attr_device_info = device_info


def action_error(
    exc_type: type[HomeAssistantError],
    translation_key: str,
    **placeholders: Any,
) -> HomeAssistantError:
    """Build a translated action error. The caller raises it."""
    kwargs: dict[str, Any] = {
        "translation_domain": DOMAIN,
        "translation_key": translation_key,
    }
    if placeholders:
        kwargs["translation_placeholders"] = {
            key: str(value) for key, value in placeholders.items()
        }
    return exc_type(**kwargs)


def _category_from_template(
    raw: Any, default: EntityCategory | None
) -> EntityCategory | None:
    """Map a template category string. Anything else keeps the platform default."""
    if raw == "diagnostic":
        return EntityCategory.DIAGNOSTIC
    if raw == "config":
        return EntityCategory.CONFIG
    return default
