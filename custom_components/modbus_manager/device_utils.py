"""Device utilities for consistent device creation across all platforms."""

import asyncio
import json
import logging
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, Optional, cast

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_ENTRY_TYPE,
    CONF_MM_GROUP,
    DOMAIN,
    ENTRY_TYPE_COMBINED_DEVICE,
    ENTRY_TYPE_HUB,
    GENERIC_TEMPLATE_SENTINEL,
    EntityIdStrategy,
)
from .device_registry_compat import device_subentry_ids_for_entry

_LOGGER = logging.getLogger(__name__)

_ICONS_JSON_KEYS: frozenset[tuple[str, str]] | None = None
_ICONS_JSON_LOCK: asyncio.Lock | None = None


def async_move_device_to_subentry(
    device_registry: dr.DeviceRegistry,
    device_id: str,
    config_entry_id: str,
    subentry_id: str | None,
) -> None:
    """Move a registry device onto a config entry, optionally a subentry.

    Home Assistant 2026.8+ wants ``new_config_entry_id`` /
    ``new_config_subentry_id`` (one device, one subentry). Older cores still
    use ``add_config_entry_id`` / ``add_config_subentry_id``. ``subentry_id``
    None attaches the device to the hub entry itself.
    """
    try:
        device_registry.async_update_device(
            device_id,
            new_config_entry_id=config_entry_id,
            new_config_subentry_id=subentry_id,
        )
    except TypeError:
        kwargs: dict[str, Any] = {"add_config_entry_id": config_entry_id}
        if subentry_id is not None:
            kwargs["add_config_subentry_id"] = subentry_id
        device_registry.async_update_device(device_id, **kwargs)


def async_get_registry_device(
    device_registry: dr.DeviceRegistry,
    identifier: str,
    config_entry_id: str,
) -> dr.DeviceEntry | None:
    """Look up a device by ``(DOMAIN, identifier)`` scoped to a config entry.

    Home Assistant 2026.8+ deprecates ``async_get_device`` because identifiers
    are no longer unique across config entries (removed in 2027.8). Use
    ``async_get_device_by_identifier`` when present; fall back on older cores
    so HACS minimum HA 2025.4.0 still works.
    """
    ident = (DOMAIN, identifier)
    getter = getattr(device_registry, "async_get_device_by_identifier", None)
    if getter is not None:
        found = getter(ident, config_entry_id)
        return cast(dr.DeviceEntry | None, found)
    found = device_registry.async_get_device(identifiers={ident})
    return cast(dr.DeviceEntry | None, found)


def devices_for_config_entry(
    device_registry: dr.DeviceRegistry, config_entry_id: str
) -> list[dr.DeviceEntry]:
    """Devices owned by one config entry (avoids deprecated ``devices.values()``)."""
    return list(dr.async_entries_for_config_entry(device_registry, config_entry_id))


def resolve_via_device_id(
    hass: HomeAssistant,
    identifier: tuple[str, str],
    config_entry_id: str,
) -> str | None:
    """Return the parent device id for ``via_device_id``, or None on older cores."""
    getter = getattr(dr, "async_get_device_id_by_identifier", None)
    if getter is None:
        return None
    try:
        found = getter(hass, identifier, config_entry_id=config_entry_id)
        return cast(str | None, found)
    except (TypeError, ValueError):
        return None


def via_device_info_fields(
    hass: HomeAssistant | None,
    via_device: tuple[str, str] | None,
    config_entry_id: str | None,
) -> dict[str, Any]:
    """``via_device_id`` on HA 2026.8+; ``via_device`` on older cores."""
    if not via_device:
        return {}
    if hass is not None and config_entry_id:
        via_id = resolve_via_device_id(hass, via_device, config_entry_id)
        if via_id:
            return {"via_device_id": via_id}
        if getattr(dr, "async_get_device_id_by_identifier", None) is not None:
            return {}
    return {"via_device": via_device}


# Template file stem -> device role for combined-device pairing and filtering.
KNOWN_TEMPLATE_DEVICE_TYPES: dict[str, str] = {
    "sungrow_ihomemanager": "energy_manager",
}

# Template YAML types that represent an inverter for combined-device pairing.
_INVERTER_ROLE_ALIASES = frozenset({"inverter", "pv_inverter", "pv_hybrid_inverter"})

# Nested under the hub inverter (or energy manager) in the device registry.
_VIA_CHILD_ROLES = frozenset({"battery", "wallbox", "ev_charger"})
_VIA_PARENT_ROLES = ("inverter", "energy_manager")


def connection_type_allowed(actual: Any, required: Any) -> bool:
    """Return True if actual connection_type matches requires_connection_type.

    ``required`` may be a string (legacy) or a list/tuple of allowed types.
    Comparison is case-insensitive. Missing/empty ``required`` always allows.
    """
    if required is None or required == "":
        return True
    actual_norm = str(actual or "LAN").strip().upper()
    if isinstance(required, (list, tuple, set)):
        allowed = {
            str(item).strip().upper() for item in required if item not in (None, "")
        }
        return actual_norm in allowed
    return actual_norm == str(required).strip().upper()


def clean_firmware_version_string(firmware_version: Any) -> str:
    """Return a bare firmware value for device_registry sw_version.

    The Home Assistant device page already labels this field "Firmware: <value>"
    in its own UI, so the value stored here must NOT carry that prefix itself
    (doing so previously produced a doubled "Firmware: Firmware: ..." display).
    Also strips any legacy prefix left over from a value stored before this fix.
    """
    text = str(firmware_version).strip()
    while text.lower().startswith("firmware:"):
        text = text[len("firmware:") :].strip()
    return text


def resolve_device_role_type(device: dict[str, Any]) -> str:
    """Return effective device role; template name overrides mis-stored type."""
    template = str(device.get("template", "")).strip().lower()
    mapped = KNOWN_TEMPLATE_DEVICE_TYPES.get(template)
    if not mapped and "ihomemanager" in template:
        mapped = "energy_manager"
    if mapped:
        return mapped
    device_type = str(device.get("type", "")).strip().lower()
    if device_type in _INVERTER_ROLE_ALIASES:
        return "inverter"
    return device_type or "inverter"


def entry_device_type_set(entry: ConfigEntry) -> set[str]:
    """Return normalized device types from one hub entry."""
    types: set[str] = set()
    devices = entry.data.get("devices", [])
    if isinstance(devices, list):
        for device in devices:
            if isinstance(device, dict):
                types.add(resolve_device_role_type(device))
    return types


# [[mm:domain:unique_id]] — resolved in entity init (registry may not be ready at coordinator build)
_MM_REGISTRY_MARKER = re.compile(r"\[\[mm:([a-zA-Z0-9_]+):([^\]]+)\]\]")
# Log at most one DEBUG line per (domain, unique_id) while missing; clear when it appears again.
_MM_MISS_LOGGED: set[tuple[str, str]] = set()


def resolve_entity_id_strategy(dynamic_config: Optional[dict[str, Any]]) -> str:
    """Resolve per-device entity id strategy; prefer entity_id_strategy, else legacy flag.

    Maps legacy ``entity_ids_without_prefix`` (yes/no) to :class:`EntityIdStrategy`.
    """
    if not isinstance(dynamic_config, dict):
        dynamic_config = {}
    raw = dynamic_config.get("entity_id_strategy")
    if raw in (
        EntityIdStrategy.HA_GENERATED,
        EntityIdStrategy.LEGACY_UNPREFIXED,
        EntityIdStrategy.LEGACY_PREFIXED,
    ):
        return str(raw)
    if raw is not None and str(raw).strip() != "":
        _LOGGER.warning(
            "Unknown entity_id_strategy %r; using legacy_prefixed. Valid: %s",
            raw,
            ", ".join(x.value for x in EntityIdStrategy),
        )
    ewp = str(dynamic_config.get("entity_ids_without_prefix", "no")).strip().lower()
    if ewp == "yes":
        return EntityIdStrategy.LEGACY_UNPREFIXED
    return EntityIdStrategy.LEGACY_PREFIXED


def ensure_entity_id_strategy_on_device(device: dict[str, Any]) -> None:
    """Set ``entity_id_strategy`` on a device dict when missing (migration / defaults)."""
    if not isinstance(device, dict):
        return
    if device.get("entity_id_strategy") in (
        EntityIdStrategy.HA_GENERATED,
        EntityIdStrategy.LEGACY_UNPREFIXED,
        EntityIdStrategy.LEGACY_PREFIXED,
    ):
        return
    device["entity_id_strategy"] = resolve_entity_id_strategy(device)


def _resolve_mm_registry_markers(
    hass: HomeAssistant, text: str | None, *, log_missing: bool = True
) -> tuple[Optional[str], bool]:
    """Replace [[mm:domain:unique_id]] with registry entity_id.

    Returns (resolved_string, all_markers_matched). If there are no ``[[mm:…]]`` markers,
    returns ``(text, True)`` so callers can treat the template as non-pending. If *text* is
    empty, returns ``(text, True)``.

    If a marker has no registry entry yet, uses ``{domain}.unknown`` and
    *all_markers_matched* is False.
    """
    if not text:
        return text, True
    if "[[mm:" not in text:
        return text, True
    reg = er.async_get(hass)
    all_matched = True
    out: list[str] = []
    pos = 0
    for m in _MM_REGISTRY_MARKER.finditer(text):
        out.append(text[pos : m.start()])
        dom, uid = m.group(1), m.group(2).strip()
        eid = reg.async_get_entity_id(dom, DOMAIN, uid)
        key = (dom, uid)
        if eid is not None:
            _MM_MISS_LOGGED.discard(key)
        elif eid is None:
            all_matched = False
            if log_missing and key not in _MM_MISS_LOGGED:
                _MM_MISS_LOGGED.add(key)
                _LOGGER.debug(
                    "No registry entity for [[mm:%s:%s]] (platform %s) yet; using placeholder",
                    dom,
                    uid,
                    DOMAIN,
                )
        repl = eid if eid is not None else f"{dom}.unknown"
        out.append(repl)
        pos = m.end()
    out.append(text[pos:])
    return "".join(out), all_matched


def resolve_mm_registry_markers(hass: HomeAssistant, text: str | None) -> str:
    """Replace [[mm:domain:unique_id]] with registry entity_id (modbus_manager platform).

    If no registry entry exists yet, logs at debug and substitutes ``domain.unknown``
    (templates should tolerate unavailable refs until the next reload).
    """
    result, _ = _resolve_mm_registry_markers(hass, text, log_missing=True)
    return result if result is not None else (text or "")


def resolve_mm_registry_markers_ex(
    hass: HomeAssistant, text: str | None, *, log_missing: bool = True
) -> tuple[str, bool]:
    """Like :func:`resolve_mm_registry_markers` but also returns whether every marker had a match.

    Used to stop repeated registry work once all ``[[mm:…]]`` references resolve.
    """
    s, ok = _resolve_mm_registry_markers(hass, text, log_missing=log_missing)
    return (s if s is not None else (text or ""), ok)


def get_entity_mm_group(entity_def: Dict[str, Any]) -> Any:
    """Resolve Modbus Manager template organization tag from entity config.

    Prefers ``mm_group`` when the key is present (including explicit null).
    Falls back to legacy ``group`` for older templates or stored config data.
    """
    if CONF_MM_GROUP in entity_def:
        return entity_def[CONF_MM_GROUP]
    return entity_def.get("group")


def resolve_firmware_profile_version(
    firmware_version: Optional[str],
    template_data: Optional[dict],
) -> Optional[str]:
    """Align stored firmware profile with current template options.

    If the configured value is missing or not listed under
    ``dynamic_config.firmware_version.options`` (removed option, typo, old value),
    use ``dynamic_config.firmware_version.default``, then template root
    ``firmware_version`` if that key is still valid, else the first option key.
    """
    if not template_data:
        return firmware_version

    dc = template_data.get("dynamic_config") or {}
    fw_meta = dc.get("firmware_version")
    if not isinstance(fw_meta, dict):
        return firmware_version

    opts = fw_meta.get("options", [])
    if isinstance(opts, dict):
        valid_keys = [str(k) for k in opts.keys()]
    elif isinstance(opts, (list, tuple)):
        valid_keys = [str(k) for k in opts]
    else:
        valid_keys = []

    if not valid_keys:
        return firmware_version

    current = None if firmware_version is None else str(firmware_version).strip()
    if current and current in valid_keys:
        return current

    default = fw_meta.get("default")
    if default is not None:
        d = str(default)
        if d in valid_keys:
            _LOGGER.info(
                "Firmware profile %r not in template options; using default %s",
                firmware_version,
                d,
            )
            return d

    root = template_data.get("firmware_version")
    if root is not None:
        r = str(root)
        if r in valid_keys:
            _LOGGER.info(
                "Firmware profile %r not in template options; using template root %s",
                firmware_version,
                r,
            )
            return r

    fallback = valid_keys[0]
    _LOGGER.info(
        "Firmware profile %r not in template options; using first option %s",
        firmware_version,
        fallback,
    )
    return fallback


def _parse_version_loose(value: Optional[str]) -> Any:
    """Parse a version string; return None if it is not a semantic version."""
    if value is None:
        return None
    try:
        from packaging import version

        return version.parse(str(value).lstrip("Vv"))
    except Exception:
        return None


def entity_allowed_for_protocol(entity: dict, protocol_version: Optional[str]) -> bool:
    """Return False if entity protocol_min/max_version excludes protocol_version."""
    min_v = entity.get("protocol_min_version")
    max_v = entity.get("protocol_max_version")
    if not min_v and not max_v:
        return True
    if not protocol_version:
        return True

    current = _parse_version_loose(protocol_version)
    if current is None:
        return True

    if min_v:
        min_parsed = _parse_version_loose(str(min_v))
        if min_parsed is not None and current < min_parsed:
            return False
    if max_v:
        max_parsed = _parse_version_loose(str(max_v))
        if max_parsed is not None and current > max_parsed:
            return False
    return True


def filter_by_protocol_version(entities: list, protocol_version: Optional[str]) -> list:
    """Drop entities whose protocol_min/max_version does not match."""
    if not entities:
        return entities
    return [
        entity
        for entity in entities
        if entity_allowed_for_protocol(entity, protocol_version)
    ]


def collect_version_replacements(template_dynamic_config: Optional[dict]) -> dict:
    """Merge sensor_replacements from firmware_version and protocol_version blocks."""
    merged: dict = {}
    if not isinstance(template_dynamic_config, dict):
        return merged
    for block_key in ("firmware_version", "protocol_version"):
        block = template_dynamic_config.get(block_key)
        if not isinstance(block, dict):
            continue
        replacements = block.get("sensor_replacements") or {}
        if not isinstance(replacements, dict):
            continue
        for unique_id, versions in replacements.items():
            if not isinstance(versions, dict):
                continue
            merged.setdefault(unique_id, {}).update(versions)
    top = template_dynamic_config.get("sensor_replacements")
    if isinstance(top, dict):
        for unique_id, versions in top.items():
            if isinstance(versions, dict):
                merged.setdefault(unique_id, {}).update(versions)
    return merged


def find_applicable_version(
    current_version: Optional[str], available_versions: list
) -> Optional[str]:
    """Highest semantic version in available_versions that is <= current_version."""
    if not current_version or not available_versions:
        return None
    current = _parse_version_loose(current_version)
    if current is None:
        if current_version in available_versions:
            return current_version
        return None

    applicable = []
    for ver_str in available_versions:
        parsed = _parse_version_loose(str(ver_str))
        if parsed is not None and parsed <= current:
            applicable.append((parsed, str(ver_str)))
    if not applicable:
        return None
    applicable.sort(key=lambda item: item[0])
    return applicable[-1][1]


def apply_version_replacements(
    entity: dict,
    current_version: Optional[str],
    replacements: dict,
) -> dict:
    """Apply unique_id-keyed field replacements for the matching version profile."""
    if not entity or not current_version or not replacements:
        return entity
    unique_id = entity.get("unique_id", "")
    versions = replacements.get(unique_id)
    if not isinstance(versions, dict) or not versions:
        return entity
    applicable = find_applicable_version(current_version, list(versions.keys()))
    if not applicable:
        return entity
    replacement_config = versions.get(applicable) or {}
    if not isinstance(replacement_config, dict):
        return entity
    modified = entity.copy()
    for param, value in replacement_config.items():
        if param == "description":
            continue
        modified[param] = value
    return modified


def _coerce_compare_value(value: Any) -> Any:
    """Normalize hex strings and numbers for register dependency compares."""
    if isinstance(value, str):
        trimmed = value.strip()
        if trimmed.lower().startswith("0x"):
            try:
                return int(trimmed, 16)
            except ValueError:
                return trimmed
        if trimmed.isdigit() or (trimmed.startswith("-") and trimmed[1:].isdigit()):
            try:
                return int(trimmed)
            except ValueError:
                return trimmed
        return trimmed
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def is_register_dependency_met(
    coordinator_data: Optional[dict],
    dependency: Optional[dict],
) -> bool:
    """True if depends_on_register is unset, unmet data is missing (fail open), or value matches.

    ``required_value`` or ``required_values`` (list) are accepted. Mapped select
    states are compared via ``numeric_value`` when present.
    """
    if not dependency:
        return True
    dep_register_id = dependency.get("register_unique_id")
    required = dependency.get("required_values")
    if required is None and dependency.get("required_value") is not None:
        required = [dependency.get("required_value")]
    if not dep_register_id or required is None:
        return True
    if not isinstance(required, (list, tuple, set)):
        required = [required]
    required_norm = [_coerce_compare_value(item) for item in required]

    if not coordinator_data:
        return True

    dep_address = dependency.get("register_address")
    register_data = None
    if dep_address is not None:
        register_data = coordinator_data.get(f"{dep_register_id}_{dep_address}")
    if not register_data:
        for register_key, data in coordinator_data.items():
            if dep_register_id in str(register_key):
                register_data = data
                break
    if not register_data:
        return True

    proc_val = register_data.get("numeric_value")
    if proc_val is None:
        proc_val = register_data.get("processed_value")
    if proc_val is None:
        return False

    proc_norm = _coerce_compare_value(proc_val)
    for req in required_norm:
        try:
            if int(proc_norm) == int(req):
                return True
        except (TypeError, ValueError):
            if proc_norm == req:
                return True
    return False


def generate_unique_id(
    prefix: str, template_unique_id: str | None = None, name: str | None = None
) -> str:
    """Generate consistent unique_id across all platforms.

    Matches **v0.1.9** coordinator logic so existing entity registry rows keep the same
    ``unique_id`` after upgrades (avoids duplicate ``*_2`` entity_ids when
    ``entity_id`` stays the same). Non-empty prefix keeps **configured casing**
    (e.g. ``SG_`` not ``sg_``). ``default_entity_id`` / ``entity_id`` are still
    lowercased elsewhere from this string.

    For an **empty** device prefix: ``f"{prefix}_{id}"`` → ``_id`` (leading underscore),
    not ``unknown_id`` (discussion #54).

    Args:
        prefix: Device prefix (e.g. ``"SG"``) as in config
        template_unique_id: ``unique_id`` fragment from template (optional)
        name: Fallback if no template ``unique_id`` (optional)

    Returns:
        Registry ``unique_id`` string (legacy-compatible)
    """
    p = str(prefix or "").strip()
    if not p:
        if template_unique_id:
            t = str(template_unique_id).strip()
            t_lower = t.lower()
            if t_lower.startswith("_"):
                return t_lower
            return f"_{t_lower}"
        if name:
            clean_name = (
                name.lower()
                .replace(" ", "_")
                .replace("-", "_")
                .replace("(", "")
                .replace(")", "")
            )
            return f"_{clean_name}"
        return "_unknown"

    if template_unique_id:
        t = str(template_unique_id).strip()
        if t.startswith(f"{p}_"):
            return t
        return f"{p}_{t}"
    if name:
        clean_name = (
            name.lower()
            .replace(" ", "_")
            .replace("-", "_")
            .replace("(", "")
            .replace(")", "")
        )
        return f"{p}_{clean_name}"
    return f"{p}_unknown"


def template_enabled_by_default(register_config: dict[str, Any]) -> bool:
    """Whether a new entity is enabled in the registry (existing rows keep theirs).

    YAML ``enabled_by_default`` or ``enable_default``. Absent means True.
    """
    if "enabled_by_default" in register_config:
        value = register_config.get("enabled_by_default")
    elif "enable_default" in register_config:
        value = register_config.get("enable_default")
    else:
        return True
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    return text not in {"false", "0", "no", "off"}


def apply_template_entity_display(
    entity: Any, register_config: dict[str, Any], *, fallback_name: str
) -> None:
    """Set name, translation_key, and enabled-by-default from a template row.

    ``unique_id`` is unchanged. Without ``translation_key``, YAML ``name`` is
    the entity name. With a key, Home Assistant resolves
    ``entity.<platform>.<translation_key>.name`` (English belongs in
    ``translations/en.json``). ``_attr_name`` must be absent in that case:
    Home Assistant gives it precedence over entity-name translations.
    """
    key = str(register_config.get("translation_key") or "").strip()
    entity._attr_has_entity_name = True
    if key:
        entity._attr_translation_key = key
        # Remove only an instance attribute. Do not alter a class attribute;
        # template-backed platform classes do not define one.
        if "_attr_name" in vars(entity):
            del entity._attr_name
    else:
        entity._attr_name = fallback_name
    entity._attr_entity_registry_enabled_default = template_enabled_by_default(
        register_config
    )


def load_icons_json_keys() -> frozenset[tuple[str, str]]:
    """Read ``icons.json`` keys. Blocking; executor or a test without a loop."""
    global _ICONS_JSON_KEYS
    path = Path(__file__).with_name("icons.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    keys: set[tuple[str, str]] = set()
    entity = data.get("entity", {})
    if not isinstance(entity, dict):
        _ICONS_JSON_KEYS = frozenset()
        return _ICONS_JSON_KEYS
    for platform, rows in entity.items():
        if not isinstance(rows, dict):
            continue
        for key in rows:
            keys.add((str(platform), str(key)))
    _ICONS_JSON_KEYS = frozenset(keys)
    return _ICONS_JSON_KEYS


async def async_load_icons_json_keys(hass: HomeAssistant) -> None:
    """Load ``icons.json`` in the executor before entities are created."""
    global _ICONS_JSON_LOCK
    if _ICONS_JSON_KEYS is not None:
        return
    if _ICONS_JSON_LOCK is None:
        _ICONS_JSON_LOCK = asyncio.Lock()
    async with _ICONS_JSON_LOCK:
        if _ICONS_JSON_KEYS is not None:
            return
        await hass.async_add_executor_job(load_icons_json_keys)


def reset_icons_json_keys_cache() -> None:
    """Drop the cached ``icons.json`` keys. Tests only."""
    global _ICONS_JSON_KEYS
    _ICONS_JSON_KEYS = None


def _icons_json_keys() -> frozenset[tuple[str, str]]:
    """Return cached ``(platform, translation_key)`` pairs from ``icons.json``.

    A running event loop must already have called
    ``async_load_icons_json_keys``. This function does not read the file on
    that loop.
    """
    if _ICONS_JSON_KEYS is not None:
        return _ICONS_JSON_KEYS
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return load_icons_json_keys()
    raise RuntimeError(
        "icons.json must be loaded with async_load_icons_json_keys "
        "before entity setup"
    )


def apply_template_icon(
    entity: Any, register_config: dict[str, Any], platform: str
) -> None:
    """Leave a keyed static icon to ``icons.json``.

    A Generic Device row may carry a translation key that ``icons.json`` does
    not list. That row still sets ``_attr_icon`` from the stored icon. A row
    without a translation key does the same. ``unique_id`` is unchanged.
    """
    icon = str(register_config.get("icon") or "").strip()
    key = str(register_config.get("translation_key") or "").strip()
    if key and (platform, key) in _icons_json_keys():
        if "_attr_icon" in vars(entity):
            del entity._attr_icon
        return
    if icon:
        entity._attr_icon = icon
    elif "_attr_icon" in vars(entity):
        del entity._attr_icon


def process_template_entities_with_prefix(
    entities: list, prefix: str, template_name: str = "unknown"
) -> list:
    """Process template entities and add prefix to unique_id and name.

    Args:
        entities: List of entity dictionaries from template
        prefix: Device prefix (e.g., "SG", "SBR")
        template_name: Template name for logging

    Returns:
        List of processed entities with prefix applied
    """
    processed_entities = []

    for entity in entities:
        processed_entity = entity.copy()

        # Process unique_id (same rules as coordinator / :func:`generate_unique_id`)
        template_unique_id = entity.get("unique_id")
        name = entity.get("name", "unknown")
        processed_entity["unique_id"] = generate_unique_id(
            prefix, template_unique_id, name
        )

        # Ensure default_entity_id is set (used to force entity_id)
        if "default_entity_id" not in processed_entity:
            default_entity_id = processed_entity.get("unique_id")
            processed_entity["default_entity_id"] = (
                default_entity_id.lower()
                if isinstance(default_entity_id, str)
                else default_entity_id
            )

        # Process name - avoid double prefixes
        template_name_value = entity.get("name")
        if template_name_value:
            # Check if name already starts with prefix to avoid double prefixes
            if not template_name_value.startswith(f"{prefix} "):
                processed_entity["name"] = f"{prefix} {template_name_value}"
            else:
                # Name already has prefix, keep it as is
                processed_entity["name"] = template_name_value

        processed_entities.append(processed_entity)

    return processed_entities


def _expand_mm_registry_prefix_markers(result: str, p_reg: str) -> str:
    """Turn [[mm:domain:{PREFIX}_suffix]] into [[mm:domain:prefix_suffix]] before {PREFIX} clearing.

    *p_reg* is the **registry** device prefix (strip only; may be empty or e.g. ``"SG"``)
    and must match :func:`generate_unique_id` (v0.1.9-compatible).
    """
    return re.sub(
        r"\[\[mm:([a-zA-Z0-9_]+):\{PREFIX\}_([a-zA-Z0-9_]+)\]\]",
        lambda m: (
            f"[[mm:{m.group(1)}:{p_reg}_{m.group(2)}]]"
            if p_reg
            else f"[[mm:{m.group(1)}:_{m.group(2)}]]"
        ),
        result,
    )


def replace_template_placeholders(
    template_string: str,
    prefix: str,
    slave_id: int = 1,
    battery_slave_id: int = 200,
    entity_id_strategy: str = EntityIdStrategy.LEGACY_PREFIXED,
    model_config: Optional[Dict[str, Any]] = None,
    *,
    for_registry_unique_id: bool = False,
) -> str:
    """Replace template placeholders in strings with actual values.

    Args:
        template_string: String containing placeholders like {PREFIX}, {SLAVE_ID}
        prefix: Device prefix to replace {PREFIX}
        slave_id: Slave ID to replace {SLAVE_ID} (legacy, no longer used in register definitions)
        battery_slave_id: Battery slave ID to replace {BATTERY_SLAVE_ID} (legacy, no longer used)
        entity_id_strategy: When :attr:`EntityIdStrategy.LEGACY_UNPREFIXED`, ``{PREFIX}`` and
            ``{PREFIX}_`` become empty (entity_id-style references). For :attr:`EntityIdStrategy.HA_GENERATED`
            and :attr:`EntityIdStrategy.LEGACY_PREFIXED`, ``{PREFIX}`` is usually the **lowercased** device
            prefix (``entity_id`` / ``states('sensor.…')``). Use ``for_registry_unique_id`` when
            building values that must match the raw registry ``unique_id`` (v0.1.9 style).
        model_config: If set, numeric fields from valid_models are substituted as {KEY_UPPER},
            e.g. max_ac_output_power -> {MAX_AC_OUTPUT_POWER}. Used in calculated/binary templates.
            Remaining {MAX_AC_OUTPUT_POWER}, {MAX_CHARGE_POWER}, {MAX_DISCHARGE_POWER} default to 0.
        for_registry_unique_id: If True, ``{PREFIX}`` is the **raw** strip-only prefix (same casing
            as in config) so the string matches :func:`generate_unique_id` / ``[[mm:…]]`` resolution.
            Jinja / ``states(…)`` should keep using the default (lowercased) ``{PREFIX}``.

    Returns:
        String with placeholders replaced

    Note:
        {SLAVE_ID} and {BATTERY_SLAVE_ID} are kept for backward compatibility but should
        not be used in new templates. slave_id is now always set from device config.
    """
    if not isinstance(template_string, str):
        return template_string

    p_reg = str(prefix or "").strip()
    p_norm = p_reg.lower()

    # 1) [[mm:…:{PREFIX}_…]] — registry id must follow generate_unique_id (p_reg, not p_norm)
    result = _expand_mm_registry_prefix_markers(template_string, p_reg)
    # 2) Jinja: entity_id in HA is lowercased — always use p_norm for states('sensor…')
    result = result.replace("sensor.{PREFIX}_' ~", f"sensor.{p_norm}_' ~")

    # 3) Remaining placeholders: {PREFIX} for entity_id / registry text, {SLAVE_ID}, model keys
    # LEGACY_UNPREFIXED: entity_ids have no prefix, so {PREFIX}_ and {PREFIX} become ""
    if entity_id_strategy == EntityIdStrategy.LEGACY_UNPREFIXED:
        replacements = {
            "{PREFIX}_": "",
            "{PREFIX}": "",
            "{SLAVE_ID}": str(slave_id),
            "{BATTERY_SLAVE_ID}": str(battery_slave_id),
        }
    else:
        ph_prefix = p_reg if for_registry_unique_id else p_norm
        replacements = {
            "{PREFIX}": ph_prefix,
            "{SLAVE_ID}": str(slave_id),
            "{BATTERY_SLAVE_ID}": str(battery_slave_id),
        }

    for placeholder, value in replacements.items():
        result = result.replace(placeholder, value)

    mc = model_config or {}
    for key, value in mc.items():
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            token = "{" + key.upper() + "}"
            if token in result:
                if isinstance(value, float) and value.is_integer():
                    result = result.replace(token, str(int(value)))
                else:
                    result = result.replace(token, str(value))
    for key in ("max_ac_output_power", "max_charge_power", "max_discharge_power"):
        token = "{" + key.upper() + "}"
        if token in result:
            result = result.replace(token, "0")

    return result


def generate_entity_name(prefix: str, name: str) -> str:
    """Generate consistent entity name across all platforms.

    Args:
        prefix: Device prefix (e.g., "SG", "SBR")
        name: Base name from template

    Returns:
        Generated entity name with prefix
    """
    return f"{prefix} {name}"


def generate_entity_id(platform: str, unique_id: str) -> str:
    """Generate consistent entity_id across all platforms.

    Args:
        platform: Platform name (e.g., "sensor", "switch", "select")
        unique_id: Generated unique_id

    Returns:
        Generated entity_id
    """
    return f"{platform}.{unique_id}"


def legacy_build_device_entry_id(device: dict[str, Any]) -> str:
    """Build device_entry_id using the pre-v7 template display name."""
    prefix = str(device.get("prefix", "device")).strip() or "device"
    slave_id = str(device.get("slave_id", 1)).strip() or "1"
    template = str(device.get("template", "template")).strip() or "template"
    return f"{prefix}_{slave_id}_{template}"


def build_device_entry_id(device: dict[str, Any]) -> str:
    """Build stable logical device id for one hub subentry."""
    prefix = str(device.get("prefix", "device")).strip() or "device"
    slave_id = str(device.get("slave_id", 1)).strip() or "1"
    template_key = device.get("template_key")
    if not template_key:
        from .template_loader import resolve_template_key

        template_key = resolve_template_key(str(device.get("template", "template")))
    return f"{prefix}_{slave_id}_{template_key}"


def legacy_hub_device_identifier(host: str, port: int, slave_id: int | str) -> str:
    """Legacy device registry identifier keyed only by Modbus slave ID."""
    return f"modbus_manager_{host}_{port}_slave_{slave_id}"


def hub_device_identifier(host: str, port: int, device_entry_id: str) -> str:
    """Build device registry identifier for one logical device subentry."""
    return f"modbus_manager_{host}_{port}_{device_entry_id}"


def via_parent_device(devices: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Inverter (else energy manager) dict from a hub ``devices[]`` list."""
    ranked: dict[str, dict[str, Any]] = {}
    for device in devices:
        if not isinstance(device, dict):
            continue
        role = resolve_device_role_type(device)
        if role not in _VIA_PARENT_ROLES:
            continue
        ranked[role] = device
    for role in _VIA_PARENT_ROLES:
        if role in ranked:
            return ranked[role]
    return None


def via_parent_hub_identifier(
    devices: list[dict[str, Any]], host: str, port: int
) -> str | None:
    """Registry identifier of the inverter (else energy manager) on this hub."""
    parent = via_parent_device(devices)
    if parent is None:
        return None
    entry_id = parent.get("device_entry_id") or build_device_entry_id(parent)
    return hub_device_identifier(host, port, entry_id)


def _logical_device_id(device: dict[str, Any]) -> str:
    """Stable logical id; same formula as ``build_device_entry_id`` when missing."""
    return device.get("device_entry_id") or build_device_entry_id(device)


def logical_device_for_registry_entry(
    entry: ConfigEntry, device_entry: dr.DeviceEntry | dr.ChildDeviceEntry | None
) -> dict[str, Any] | None:
    """Match a device-registry entry to one ``devices[]`` record on this hub."""
    if device_entry is None:
        return None
    devices = entry.data.get("devices", [])
    if not isinstance(devices, list):
        return None
    host, port = entry_host_port(entry)
    idents = {
        ident[1] for ident in device_entry.identifiers if ident and ident[0] == DOMAIN
    }
    if not idents:
        return None
    for device in devices:
        if not isinstance(device, dict):
            continue
        if hub_device_identifier(host, port, _logical_device_id(device)) in idents:
            return device
    return None


def via_device_tuple(
    device: dict[str, Any],
    devices: list[dict[str, Any]],
    host: str,
    port: int,
) -> tuple[str, str] | None:
    """Return ``(domain, identifier)`` so battery/wallbox nest under the inverter."""
    parent_ident = via_parent_hub_identifier(devices, host, port)
    if not parent_ident:
        return None
    if resolve_device_role_type(device) not in _VIA_CHILD_ROLES:
        return None
    child_id = device.get("device_entry_id") or build_device_entry_id(device)
    child_ident = hub_device_identifier(host, port, child_id)
    if child_ident == parent_ident:
        return None
    return (DOMAIN, parent_ident)


def hub_entry_title_for_new_entry(
    devices: list[dict[str, Any]], host: str, port: int
) -> str:
    """Title for a newly created hub; host:port kept so two plants stay distinct."""
    identity = None
    for device in devices:
        if isinstance(device, dict) and resolve_device_role_type(device) == "inverter":
            identity = device.get("selected_model") or device.get("prefix")
            break
    if not identity:
        for device in devices:
            if not isinstance(device, dict):
                continue
            identity = device.get("selected_model") or device.get("prefix")
            if identity:
                break
    if identity:
        return f"{identity} ({host}:{port})"
    return f"Modbus Hub ({host}:{port})"


def updated_hub_entry_title(
    current_title: str,
    old_host: str,
    old_port: int,
    new_host: str,
    new_port: int,
) -> str | None:
    """New title when the endpoint changes; None means leave the stored title."""
    if (str(old_host), int(old_port)) == (str(new_host), int(new_port)):
        return None
    old_default = f"Modbus Hub ({old_host}:{old_port})"
    new_default = f"Modbus Hub ({new_host}:{new_port})"
    if current_title == old_default:
        return new_default
    old_suffix = f" ({old_host}:{old_port})"
    if current_title.endswith(old_suffix):
        return current_title[: -len(old_suffix)] + f" ({new_host}:{new_port})"
    return None


def create_device_info_dict(
    hass: HomeAssistant,
    host: str,
    port: int,
    slave_id: int,
    prefix: str,
    template_name: str,
    device_entry_id: str,
    firmware_version: str | None = None,
    config_entry_id: str | None = None,
    *,
    manufacturer: str | None = None,
    model: str | None = None,
    via_device: tuple[str, str] | None = None,
) -> Dict[str, Any]:
    """Create device info dict using the device factory.

    This is a convenience function that creates device info using the
    centralized device factory and converts it to a dict format that
    can be used by all platforms.

    Args:
        device_entry_id: Stable logical device id (device-registry identifier).
                         Nested battery/wallbox share the parent config subentry.
        firmware_version: Firmware version from config entry or register.
                         If None, defaults to "1.0.0".
        manufacturer: Template manufacturer; defaults to "Modbus Manager".
        model: Selected model or template display name.
        via_device: Parent ``(domain, identifier)`` for battery/wallbox nesting.
            Resolved to ``via_device_id`` on HA 2026.8+.
    """
    device_identifier = hub_device_identifier(host, port, device_entry_id)

    if firmware_version is None:
        firmware_version = "1.0.0"

    selected = (model or "").strip()
    if str(template_name) == GENERIC_TEMPLATE_SENTINEL:
        display_model = selected or "Generic Modbus Device"
        display_manufacturer = (manufacturer or "").strip() or "Generic"
        display_name = selected or prefix
    else:
        display_model = selected or template_name
        display_manufacturer = (manufacturer or "").strip() or "Modbus Manager"
        display_name = selected or prefix

    info: Dict[str, Any] = {
        "identifiers": {(DOMAIN, device_identifier)},
        "name": display_name,
        "manufacturer": display_manufacturer,
        "model": f"{display_model} (Slave {slave_id})",
        "sw_version": clean_firmware_version_string(firmware_version),
    }
    info.update(via_device_info_fields(hass, via_device, config_entry_id))
    return info


async def async_register_entry_devices(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Create registry devices before platforms so the flow can assign name/area.

    Uses the same identifiers as ``create_device_info_dict``. ``name`` /
    ``manufacturer`` / ``model`` replace deprecated ``default_*`` (HA 2027.9).
    User-renamed devices keep ``name_by_user``.
    """
    device_registry = dr.async_get(hass)
    if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) == ENTRY_TYPE_COMBINED_DEVICE:
        prefix = str(entry.data.get("combined_prefix") or entry.entry_id).strip()
        device_registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, f"combined_{entry.entry_id}")},
            name=f"Combined {prefix}",
            manufacturer="Modbus Manager",
            model="Cross-hub Combined Device",
        )
        return

    devices = entry.data.get("devices", [])
    if not isinstance(devices, list) or not devices:
        return

    host, port = entry_host_port(entry)
    from .generic_device import is_generic_device_template
    from .template_loader import get_template_by_name

    ordered = sorted(
        (d for d in devices if isinstance(d, dict)),
        key=lambda d: (
            0 if resolve_device_role_type(d) in _VIA_PARENT_ROLES else 1,
            str(d.get("prefix", "")),
        ),
    )
    created_ids: dict[str, str] = {}
    use_via_device_id = (
        getattr(dr, "async_get_device_id_by_identifier", None) is not None
    )
    for device in ordered:
        template_name = str(device.get("template") or "template")
        manufacturer = None
        model = device.get("selected_model")
        if is_generic_device_template(template_name):
            manufacturer = "Generic"
            model = model or "Generic Modbus Device"
            template_name = "Generic Modbus Device"
        else:
            try:
                template = await get_template_by_name(template_name)
            except Exception:
                template = None
            if isinstance(template, dict):
                manufacturer = template.get("manufacturer")
        via_tuple = via_device_tuple(device, devices, host, port)
        info = create_device_info_dict(
            hass=hass,
            host=host,
            port=port,
            slave_id=int(device.get("slave_id", 1) or 1),
            prefix=str(device.get("prefix") or "device"),
            template_name=template_name,
            device_entry_id=_logical_device_id(device),
            config_entry_id=entry.entry_id,
            manufacturer=manufacturer,
            model=device.get("selected_model"),
            via_device=via_tuple,
        )
        kwargs: dict[str, Any] = {
            "config_entry_id": entry.entry_id,
            "identifiers": info["identifiers"],
            "name": info["name"],
            "manufacturer": info["manufacturer"],
            "model": info["model"],
        }
        if via_tuple:
            if use_via_device_id:
                parent_id = created_ids.get(via_tuple[1]) or info.get("via_device_id")
                if parent_id:
                    kwargs["via_device_id"] = parent_id
            else:
                kwargs["via_device"] = via_tuple
        created = device_registry.async_get_or_create(**kwargs)
        ident = next(iter(info["identifiers"]))
        created_ids[ident[1]] = created.id


def create_base_extra_state_attributes(
    unique_id: str | None,
    register_config: Dict[str, Any],
    scan_interval: Any = None,
    additional_attributes: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Create base extra_state_attributes dict with common attributes for all entities.

    This centralizes the common attributes to avoid duplication across entity classes.
    Entity-specific attributes can be added via additional_attributes parameter.

    Args:
        unique_id: The entity's unique_id
        register_config: Register configuration dict containing address, data_type, etc.
        scan_interval: Scan interval value (optional, can be in register_config)
        additional_attributes: Optional dict of entity-specific attributes to merge

    Returns:
        Dict with common extra_state_attributes that can be used by all entity types
    """
    # Ensure unique_id is lowercase in attributes
    unique_id_lower = unique_id.lower() if isinstance(unique_id, str) else unique_id

    base_attributes: dict[str, Any] = {
        "unique_id": unique_id_lower,
    }

    # Only add fields if they have values (not None)
    if register_config.get("address") is not None:
        base_attributes["register_address"] = register_config.get("address")
    if register_config.get("data_type") is not None:
        base_attributes["data_type"] = register_config.get("data_type")
    if register_config.get("slave_id") is not None:
        base_attributes["slave_id"] = register_config.get("slave_id")
    if register_config.get("input_type") is not None:
        base_attributes["input_type"] = register_config.get("input_type")
    # Static configuration values
    if register_config.get("scale") is not None:
        base_attributes["scale"] = register_config.get("scale")
    if register_config.get("offset") is not None:
        base_attributes["offset"] = register_config.get("offset")
    if register_config.get("precision") is not None:
        base_attributes["precision"] = register_config.get("precision")
    mm_group = get_entity_mm_group(register_config)
    if mm_group is not None:
        base_attributes[CONF_MM_GROUP] = mm_group
    scan_interval_value = scan_interval or register_config.get("scan_interval")
    if scan_interval_value is not None:
        base_attributes["scan_interval"] = scan_interval_value
    scan_group_value = register_config.get("scan_group")
    if scan_group_value:
        base_attributes["scan_group"] = scan_group_value
    if register_config.get("swap") is not None:
        base_attributes["swap"] = register_config.get("swap")

    # Merge additional entity-specific attributes if provided
    if additional_attributes:
        base_attributes.update(additional_attributes)

    return base_attributes


def hub_is_connected(hub: Any) -> bool:
    """Return True when the Modbus backend can accept I/O.

    Core units (HA 2026.9+) connect lazily on the first request, so they
    count as ready. The ``ModbusHub`` fallback still needs a live socket.
    """
    if hub is None:
        return False
    if getattr(hub, "uses_core_units", False):
        return True
    inner = getattr(hub, "_hub", None)
    if inner is not None:
        hub = inner
    client = getattr(hub, "_client", None)
    if client is None:
        return False
    connected = getattr(client, "connected", None)
    if connected is not None:
        return bool(connected)
    event = getattr(hub, "event_connected", None)
    return event is not None and event.is_set()


async def _async_wait_for_connect_task(hub: Any, timeout: float) -> bool:
    """Wait for the ModbusHub background connect task to finish."""
    connect_task = getattr(hub, "_connect_task", None)
    if connect_task is None:
        return hub_is_connected(hub)
    try:
        await asyncio.wait_for(asyncio.shield(connect_task), timeout=timeout)
    except (TimeoutError, asyncio.CancelledError):
        return False
    return hub_is_connected(hub)


async def async_wait_for_hub_connected(hub: Any, timeout: float) -> bool:
    """Wait for the connect task from async_setup() without a duplicate connect."""
    if getattr(hub, "uses_core_units", False):
        return True
    inner = getattr(hub, "_hub", None)
    if inner is not None:
        hub = inner
    if hub_is_connected(hub):
        return True
    event = getattr(hub, "event_connected", None)
    if event is None:
        return False
    if not event.is_set():
        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
        except TimeoutError:
            return False
    return await _async_wait_for_connect_task(hub, timeout)


async def async_ensure_hub_connected(hub: Any, timeout: float) -> bool:
    """Restore or wait for a live Modbus session (coordinator reconnect path)."""
    if getattr(hub, "uses_core_units", False):
        return True
    inner = getattr(hub, "_hub", None)
    if inner is not None:
        hub = inner
    if hub_is_connected(hub):
        return True

    client = getattr(hub, "_client", None)
    connect_task = getattr(hub, "_connect_task", None)

    if client is None or (
        connect_task is not None and connect_task.done() and not hub_is_connected(hub)
    ):
        try:
            await hub.async_restart()
        except Exception:
            return False
        return await _async_wait_for_connect_task(hub, timeout)

    if connect_task is not None and not connect_task.done():
        return await _async_wait_for_connect_task(hub, timeout)

    event = getattr(hub, "event_connected", None)
    if event is not None and not event.is_set():
        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
        except TimeoutError:
            return False

    return hub_is_connected(hub)


def is_coordinator_connected(coordinator: Any) -> bool:
    """Return True if the coordinator hub is connected."""
    return hub_is_connected(getattr(coordinator, "hub", None))


def hub_config_unique_id(data: Mapping[str, Any]) -> str:
    """Return the config-entry unique id for one hub connection.

    TCP and RTU-over-TCP use host and port. Serial uses the port path.
    Combined Device entries keep their own ``combined_`` id.
    """
    hub_raw = data.get("hub")
    hub = hub_raw if isinstance(hub_raw, dict) else {}
    modbus_type = (
        str(data.get("modbus_type") or data.get("type") or hub.get("type") or "tcp")
        .strip()
        .lower()
    )
    if modbus_type in ("serial", "rtu"):
        path = (
            data.get("serial_port")
            or hub.get("serial_port")
            or data.get("host")
            or hub.get("host")
            or data.get("port")
            or hub.get("port")
            or ""
        )
        return f"serial:{str(path).strip()}"
    host = str(data.get("host") or hub.get("host") or "").strip()
    port_raw = data.get("port", hub.get("port", 502))
    try:
        port = int(port_raw)
    except (TypeError, ValueError):
        port = 502
    return f"{host}:{port}"


def entry_host_port(entry: ConfigEntry) -> tuple[str, int]:
    """Return TCP host and port stored on a hub config entry."""
    hub_config = entry.data.get("hub", {})
    if isinstance(hub_config, dict):
        host = hub_config.get("host") or entry.data.get("host", "")
        port = hub_config.get("port") or entry.data.get("port", 502)
    else:
        host = entry.data.get("host", "")
        port = entry.data.get("port", 502)
    try:
        port_int = int(port)
    except (TypeError, ValueError):
        port_int = 502
    return str(host or "").strip(), port_int


def is_hub_endpoint_taken(
    hass: HomeAssistant,
    host: str,
    port: int,
    exclude_entry_id: str,
) -> bool:
    """Return True if another hub entry already uses host:port."""
    normalized_host = str(host).strip()
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.entry_id == exclude_entry_id:
            continue
        if (
            entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)
            == ENTRY_TYPE_COMBINED_DEVICE
        ):
            continue
        entry_host, entry_port = entry_host_port(entry)
        if entry_host == normalized_host and entry_port == port:
            return True
    return False


def _find_device_registry_entry_for_logical_device(
    device_registry: dr.DeviceRegistry,
    entry: ConfigEntry,
    host: str,
    port: int,
    device: dict[str, Any],
    target_subentry_id: str | None,
) -> dr.DeviceEntry | None:
    """Locate a device registry row for one logical devices[] record."""
    device_entry_id = device.get("device_entry_id") or build_device_entry_id(device)
    new_identifier = hub_device_identifier(host, port, device_entry_id)
    device_entry = async_get_registry_device(
        device_registry, new_identifier, entry.entry_id
    )
    if device_entry is not None:
        return device_entry

    slave_id = device.get("slave_id", 1)
    legacy_identifier = legacy_hub_device_identifier(host, port, slave_id)
    device_entry = async_get_registry_device(
        device_registry, legacy_identifier, entry.entry_id
    )
    if device_entry is not None:
        return device_entry

    if not target_subentry_id:
        return None

    for candidate in devices_for_config_entry(device_registry, entry.entry_id):
        if target_subentry_id in device_subentry_ids_for_entry(
            candidate, entry.entry_id
        ):
            return candidate
    return None


def migrate_subentry_device_identifiers(hass: HomeAssistant, entry: ConfigEntry) -> int:
    """Migrate device registry identifiers from slave-based keys to subentry keys."""
    device_registry = dr.async_get(hass)
    devices = entry.data.get("devices", [])
    if not isinstance(devices, list):
        return 0

    host, port = entry_host_port(entry)
    subentry_ids_by_device: dict[str, str] = {}
    for subentry in entry.subentries.values():
        if subentry.subentry_type == "device" and subentry.unique_id:
            subentry_ids_by_device[subentry.unique_id] = subentry.subentry_id

    migrated = 0
    for device in devices:
        if not isinstance(device, dict):
            continue

        device_entry_id = device.get("device_entry_id") or build_device_entry_id(device)
        target_subentry_id = subentry_ids_by_device.get(device_entry_id)
        new_identifier = hub_device_identifier(host, port, device_entry_id)

        if async_get_registry_device(device_registry, new_identifier, entry.entry_id):
            continue

        device_entry = _find_device_registry_entry_for_logical_device(
            device_registry,
            entry,
            host,
            port,
            {**device, "device_entry_id": device_entry_id},
            target_subentry_id,
        )
        if device_entry is None:
            _LOGGER.debug(
                "No device registry entry to migrate for logical device %s",
                device_entry_id,
            )
            continue

        if (DOMAIN, new_identifier) in device_entry.identifiers:
            continue

        device_registry.async_update_device(
            device_entry.id,
            new_identifiers={(DOMAIN, new_identifier)},
        )
        migrated += 1
        _LOGGER.info(
            "Migrated device identifier for %s -> %s",
            device_entry_id,
            new_identifier,
        )

    return migrated


def migrate_hub_device_identifiers(
    hass: HomeAssistant,
    entry: ConfigEntry,
    old_host: str,
    old_port: int,
    new_host: str,
    new_port: int,
) -> int:
    """Update device registry identifiers after host/port change."""
    if (old_host, old_port) == (new_host, new_port):
        return 0

    device_registry = dr.async_get(hass)
    devices = entry.data.get("devices", [])
    if not isinstance(devices, list):
        return 0

    subentry_ids_by_device: dict[str, str] = {}
    for subentry in entry.subentries.values():
        if subentry.subentry_type == "device" and subentry.unique_id:
            subentry_ids_by_device[subentry.unique_id] = subentry.subentry_id

    migrated = 0
    for device in devices:
        if not isinstance(device, dict):
            continue

        device_entry_id = device.get("device_entry_id") or build_device_entry_id(device)
        target_subentry_id = subentry_ids_by_device.get(device_entry_id)
        old_identifier = hub_device_identifier(old_host, old_port, device_entry_id)
        new_identifier = hub_device_identifier(new_host, new_port, device_entry_id)

        device_entry = _find_device_registry_entry_for_logical_device(
            device_registry,
            entry,
            old_host,
            old_port,
            {**device, "device_entry_id": device_entry_id},
            target_subentry_id,
        )
        if device_entry is None:
            _LOGGER.warning(
                "Device registry entry not found for %s while migrating host/port",
                old_identifier,
            )
            continue

        if (DOMAIN, new_identifier) in device_entry.identifiers:
            continue

        device_registry.async_update_device(
            device_entry.id,
            new_identifiers={(DOMAIN, new_identifier)},
        )
        migrated += 1
        _LOGGER.info(
            "Migrated device identifier %s -> %s",
            old_identifier,
            new_identifier,
        )
    return migrated


def apply_device_entry_id_remap(
    hass: HomeAssistant,
    entry: ConfigEntry,
    id_remap: dict[str, str],
) -> int:
    """Update subentry unique_ids and registry identifiers after id format change."""
    if not id_remap:
        return 0

    device_registry = dr.async_get(hass)
    host, port = entry_host_port(entry)
    updated = 0

    subentry_by_unique_id = {
        subentry.unique_id: subentry
        for subentry in entry.subentries.values()
        if subentry.subentry_type == "device" and subentry.unique_id
    }

    for old_id, new_id in id_remap.items():
        if not old_id or not new_id or old_id == new_id:
            continue

        subentry = subentry_by_unique_id.get(old_id)
        if subentry is not None:
            hass.config_entries.async_update_subentry(
                entry=entry,
                subentry=subentry,
                unique_id=new_id,
            )
            subentry_by_unique_id[new_id] = subentry
            updated += 1
            _LOGGER.info(
                "Updated subentry unique_id %s -> %s for entry %s",
                old_id,
                new_id,
                entry.entry_id,
            )

        old_identifier = hub_device_identifier(host, port, old_id)
        new_identifier = hub_device_identifier(host, port, new_id)
        device_entry = async_get_registry_device(
            device_registry, old_identifier, entry.entry_id
        )
        if device_entry is None:
            device_entry = async_get_registry_device(
                device_registry, new_identifier, entry.entry_id
            )
        if device_entry is None and subentry is not None:
            for candidate in devices_for_config_entry(device_registry, entry.entry_id):
                if subentry.subentry_id in device_subentry_ids_for_entry(
                    candidate, entry.entry_id
                ):
                    device_entry = candidate
                    break

        if device_entry is None:
            continue

        if (DOMAIN, new_identifier) in device_entry.identifiers:
            continue

        device_registry.async_update_device(
            device_entry.id,
            new_identifiers={(DOMAIN, new_identifier)},
        )
        updated += 1
        _LOGGER.info(
            "Migrated device registry identifier %s -> %s",
            old_identifier,
            new_identifier,
        )

    return updated


def combined_entries_for_source(
    hass: HomeAssistant, source_entry_id: str
) -> list[ConfigEntry]:
    """Return combined-device entries that reference a hub entry."""
    matches: list[ConfigEntry] = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE) != ENTRY_TYPE_COMBINED_DEVICE:
            continue
        if source_entry_id in (
            entry.data.get("source_entry_id_a"),
            entry.data.get("source_entry_id_b"),
        ):
            matches.append(entry)
    return matches


async def reload_dependent_combined_entries(
    hass: HomeAssistant, source_entry_id: str
) -> None:
    """Reload combined entries that aggregate the given source hub."""
    for combined_entry in combined_entries_for_source(hass, source_entry_id):
        _LOGGER.info(
            "Reloading combined entry %s after source hub %s endpoint change",
            combined_entry.entry_id,
            source_entry_id,
        )
        await hass.config_entries.async_reload(combined_entry.entry_id)
