"""Template Loader for Modbus Manager."""

import asyncio
import logging
import os
import re
from typing import Any, Dict, List, Optional

import yaml
from homeassistant.core import HomeAssistant
from homeassistant.util.async_ import run_callback_threadsafe

from .device_utils import entity_allowed_for_protocol
from .modbus_utils import is_valid_modbus_address
from .value_processor import parse_nan_value

# Global reference to Home Assistant instance for custom template loading
_hass_instance: Optional[HomeAssistant] = None


def set_hass_instance(hass: HomeAssistant) -> None:
    """Set the Home Assistant instance for custom template loading."""
    global _hass_instance
    _hass_instance = hass


# Template cache with file modification time tracking
_template_cache: Dict[str, Dict[str, Any]] = {}
_base_template_cache: Optional[Dict[str, Dict[str, Any]]] = None
_cache_file_mtimes: Dict[str, float] = {}
# Cache mapping template names to file paths for faster lookup
_template_name_to_path: Dict[str, str] = {}
# Cache mapping template YAML `name` field to file stem (e.g. sungrow_shx_dynamic)
_template_name_to_stem: Dict[str, str] = {}


def _get_file_mtime(file_path: str) -> float:
    """Get file modification time, return 0 if file doesn't exist."""
    try:
        return os.path.getmtime(file_path)
    except OSError:
        return 0.0


def _is_cache_valid(file_path: str) -> bool:
    """Check if cached template is still valid based on file modification time."""
    if file_path not in _cache_file_mtimes:
        return False
    current_mtime = _get_file_mtime(file_path)
    return current_mtime == _cache_file_mtimes[file_path]


def _invalidate_cache() -> None:
    """Invalidate all template caches."""
    global _base_template_cache
    _template_cache.clear()
    _base_template_cache = None
    _cache_file_mtimes.clear()
    _template_name_to_path.clear()
    _template_name_to_stem.clear()


def invalidate_template_cache() -> None:
    """Drop in-memory YAML template caches so the next load reads from disk."""
    _invalidate_cache()


from .const import (
    CONF_MM_GROUP,
    CONF_READ_GROUP,
    CONF_SCAN_GROUP,
    DEFAULT_MAX_REGISTER_READ,
    DEFAULT_MAX_VALUE,
    DEFAULT_MIN_VALUE,
    DEFAULT_PRECISION,
    DEFAULT_UPDATE_INTERVAL,
    GENERIC_TEMPLATE_SENTINEL,
    ControlType,
    DataType,
    RegisterType,
)
from .device_utils import get_entity_mm_group
from .logger import ModbusManagerLogger
from .scan_groups import SCAN_GROUPS, annotate_register_scan_timing

_LOGGER = logging.getLogger(__name__)

# Template directories relative to project root
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "device_templates")
BASE_TEMPLATE_DIR = os.path.join(TEMPLATE_DIR, "base_templates")
MAPPING_DIR = os.path.join(TEMPLATE_DIR, "manufacturer_mappings")


def _list_yaml_files(directory: str) -> List[str]:
    """Return YAML file paths in ``directory`` (blocking; call from executor)."""
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    paths: List[str] = []
    for filename in names:
        if not filename.endswith((".yaml", ".yml")):
            continue
        path = os.path.join(directory, filename)
        if os.path.isdir(path):
            continue
        paths.append(path)
    return paths


def _yaml_paths_cache_valid(paths: List[str]) -> bool:
    """True when every path still matches the stored mtime (blocking)."""
    return all(_is_cache_valid(path) for path in paths)


def _register_template_name_stem(template_name: str, template_path: str) -> None:
    """Cache mapping from template YAML name to file stem."""
    if not template_name or not template_path:
        return
    stem = os.path.splitext(os.path.basename(template_path))[0]
    _template_name_to_stem[str(template_name).strip()] = stem


def _scan_template_directory_for_name_stems(template_dir: str) -> None:
    """Map YAML name fields to file stems. Blocking; call from the executor."""
    if not template_dir or not os.path.isdir(template_dir):
        return
    for filename in os.listdir(template_dir):
        if not filename.endswith((".yaml", ".yml")):
            continue
        template_path = os.path.join(template_dir, filename)
        if not os.path.isfile(template_path):
            continue
        try:
            with open(template_path, "r", encoding="utf-8") as handle:
                data = yaml.safe_load(handle) or {}
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(data, dict):
            continue
        template_name = data.get("name")
        if isinstance(template_name, str) and template_name.strip():
            _register_template_name_stem(template_name.strip(), template_path)


def _scan_template_name_stems(custom_dir: Optional[str]) -> None:
    """Scan built-in and custom template dirs. Blocking; executor only."""
    _scan_template_directory_for_name_stems(TEMPLATE_DIR)
    if custom_dir:
        _scan_template_directory_for_name_stems(custom_dir)


def resolve_template_key(template_name: str) -> str:
    """Resolve a template config key to a stable YAML file stem.

    Device registry identifiers use the file stem (e.g. sungrow_shx_dynamic),
    not the human-readable template name (e.g. Sungrow SH Series Inverter).

    Reads the in-memory cache filled at setup and when a template is loaded.
    No filesystem access.
    """
    if not template_name or not str(template_name).strip():
        return "template"

    name = str(template_name).strip()
    if name == GENERIC_TEMPLATE_SENTINEL:
        return name

    cached = _template_name_to_stem.get(name)
    if cached:
        return cached

    template_path = _template_name_to_path.get(name)
    if template_path:
        _register_template_name_stem(name, template_path)
        return _template_name_to_stem[name]

    # Already a stem-like key (no spaces) — keep as-is.
    if " " not in name:
        return name

    slug = re.sub(r"[^\w]+", "_", name).strip("_").lower()
    return slug or "template"


async def async_ensure_template_name_stems(
    hass: Optional[HomeAssistant] = None,
) -> None:
    """Scan template names once during setup, off the event loop.

    Later lookups use the cache. Loading a template registers its stem again.
    """
    if hass is not None:
        set_hass_instance(hass)
    custom_dir = None
    hass_ref = hass if hass is not None else _hass_instance
    if hass_ref is not None:
        custom_dir = hass_ref.config.path("modbus_manager/templates")
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _scan_template_name_stems, custom_dir)


REQUIRED_FIELDS = {"name", "address"}
OPTIONAL_FIELDS = {
    "unique_id": "",
    "device_address": 1,
    "input_type": "input",
    "data_type": "uint16",
    "count": 1,
    "scan_interval": DEFAULT_UPDATE_INTERVAL,
    CONF_SCAN_GROUP: None,
    "precision": DEFAULT_PRECISION,
    "unit_of_measurement": "",
    "device_class": None,
    "state_class": None,
    "scale": 1.0,
    "swap": False,
    "byte_order": "big",  # Standard byte order (big endian)
    CONF_MM_GROUP: None,
    CONF_READ_GROUP: None,
    # Neue Felder aus modbus_connect
    "offset": 0.0,
    "multiplier": 1.0,
    "sum_scale": None,
    "shift_bits": 0,
    "bits": None,
    "bitmask": None,  # Bitmask (e.g., 0xFF for lower 8 bits)
    "bit_position": None,  # Einzelnes Bit an Position extrahieren (0-31)
    "bit_shift": 0,  # Bits nach links/rechts verschieben (positiv=links, negativ=rechts)
    "bit_rotate": 0,  # Bits rotieren (positiv=links, negativ=rechts)
    "bit_range": None,  # Bereich von Bits extrahieren [start, end]
    "float": False,
    "string": False,
    "encoding": "utf-8",  # String encoding (utf-8, ascii, latin1, or read-only hex)
    "max_length": None,  # Maximale String-Länge (None = unbegrenzt)
    "control": "none",
    "min_value": DEFAULT_MIN_VALUE,
    "max_value": DEFAULT_MAX_VALUE,
    "step": 1.0,
    "options": {},
    "map": {},
    "flags": {},
    "never_resets": False,
    "entity_category": None,
    "icon": None,
    "translation_key": None,
    "enabled_by_default": True,
    "read_function_code": None,  # Optional: Modbus function code for read (3, 4, or None for auto)
    "write_function_code": None,  # Optional: Modbus function code for write (6, 16, or None for auto)
    "force_update": False,  # Write each update to state machine, even if data is the same
}


async def get_custom_template_dir() -> Optional[str]:
    """Get custom template directory from Home Assistant config folder."""
    global _hass_instance
    if not _hass_instance:
        return None

    try:
        config_dir = _hass_instance.config.config_dir
        custom_dir = os.path.join(config_dir, "modbus_manager", "templates")
        loop = asyncio.get_running_loop()
        if await loop.run_in_executor(None, os.path.exists, custom_dir):
            return custom_dir
        return None
    except Exception as e:
        _LOGGER.debug("Could not get custom template directory: %s", str(e))
        return None


async def load_templates_from_dir(
    template_dir: str, base_templates: Dict[str, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Load templates from a specific directory."""
    templates = []
    try:
        loop = asyncio.get_running_loop()
        yaml_paths = await loop.run_in_executor(None, _list_yaml_files, template_dir)

        for template_path in yaml_paths:
            template_data = await load_single_template(template_path, base_templates)
            if template_data:
                template_data["_is_custom"] = True
                template_data["_custom_path"] = template_path
                templates.append(template_data)
                _LOGGER.debug(
                    "Loaded template from %s: %s",
                    template_dir,
                    template_data.get("name"),
                )

    except Exception as e:
        _LOGGER.error("Error loading templates from %s: %s", template_dir, str(e))

    return templates


async def load_templates() -> List[Dict[str, Any]]:
    """Load all template files asynchronously.

    Priority:
    1. Built-in templates (from device_templates directory)
    2. Custom templates (from config/modbus_manager/templates/)
       Custom templates can override built-in templates with the same name.
    """
    try:
        # Load base templates first
        base_templates = await load_base_templates()

        # Dictionary to track templates by name (for override detection)
        templates_dict: Dict[str, Dict[str, Any]] = {}

        # 1. Load built-in templates first (PRIORITY 1)
        loop = asyncio.get_running_loop()
        if not await loop.run_in_executor(None, os.path.exists, TEMPLATE_DIR):
            _LOGGER.error("Template directory %s does not exist", TEMPLATE_DIR)
        else:
            yaml_paths = await loop.run_in_executor(
                None, _list_yaml_files, TEMPLATE_DIR
            )

            for template_path in yaml_paths:
                template_data = await load_single_template(
                    template_path, base_templates
                )
                if template_data:
                    template_name = template_data.get("name")
                    if template_name:
                        templates_dict[template_name] = template_data
                        _LOGGER.debug("Loaded built-in template: %s", template_name)

            if await loop.run_in_executor(None, os.path.exists, MAPPING_DIR):
                mapping_paths = await loop.run_in_executor(
                    None, _list_yaml_files, MAPPING_DIR
                )
                for mapping_path in mapping_paths:
                    mapping_data = await load_mapping_template(
                        mapping_path, base_templates
                    )
                    if mapping_data:
                        template_name = mapping_data.get("name")
                        if template_name:
                            templates_dict[template_name] = mapping_data
                            _LOGGER.debug(
                                "Loaded built-in mapping template: %s",
                                template_name,
                            )

        # 2. Load custom templates (PRIORITY 2 - can override built-in)
        custom_dir = await get_custom_template_dir()
        if custom_dir:
            custom_templates = await load_templates_from_dir(custom_dir, base_templates)
            for template_data in custom_templates:
                template_name = template_data.get("name")
                if template_name:
                    if template_name in templates_dict:
                        _LOGGER.info(
                            "Custom template '%s' overrides built-in template",
                            template_name,
                        )
                    templates_dict[template_name] = template_data
                    _LOGGER.debug("Loaded custom template: %s", template_name)
        else:
            _LOGGER.debug("No custom template directory found")

        templates = list(templates_dict.values())

        _LOGGER.debug(
            "Loaded %d templates total (%d built-in, %d custom)",
            len(templates),
            len([t for t in templates if not t.get("_is_custom", False)]),
            len([t for t in templates if t.get("_is_custom", False)]),
        )
        return templates

    except Exception as e:
        _LOGGER.error("Error loading templates: %s", str(e))
        return []


async def load_base_templates() -> Dict[str, Dict[str, Any]]:
    """Load all base template files asynchronously with caching."""
    global _base_template_cache

    try:
        loop = asyncio.get_running_loop()
        # base_templates/ is optional and not shipped. Missing means none.
        # Do not create it under custom_components (HACS replaces that tree).
        if not await loop.run_in_executor(None, os.path.isdir, BASE_TEMPLATE_DIR):
            _base_template_cache = {}
            return _base_template_cache

        yaml_paths = await loop.run_in_executor(
            None, _list_yaml_files, BASE_TEMPLATE_DIR
        )

        if _base_template_cache is not None:
            cache_valid = await loop.run_in_executor(
                None, _yaml_paths_cache_valid, yaml_paths
            )
            if cache_valid:
                _LOGGER.debug("Using cached base templates")
                return _base_template_cache

        base_templates = {}
        for template_path in yaml_paths:
            template_data = await load_single_template(template_path, {})
            if template_data:
                base_name = template_data.get("name")
                if base_name:
                    base_templates[base_name] = template_data
                    _cache_file_mtimes[template_path] = await loop.run_in_executor(
                        None, _get_file_mtime, template_path
                    )

        _base_template_cache = base_templates
        _LOGGER.debug("Loaded and cached %d base templates", len(base_templates))
        return base_templates

    except Exception as e:
        _LOGGER.error("Error loading BASE templates: %s", str(e))
        return {}


def validate_custom_control(ctrl: Dict[str, Any], template_name: str) -> bool:
    """Validate a custom control in a template."""
    try:
        # Required fields
        required_fields = ["type", "name", "address"]
        for field in required_fields:
            if field not in ctrl:
                _LOGGER.error(
                    "Template %s: Custom Control fehlt Pflichtfeld %s",
                    template_name,
                    field,
                )
                return False

        # Validate control type
        ctrl_type = ctrl.get("type")
        valid_control_types = {"select", "number", "button", "switch"}
        if ctrl_type not in valid_control_types:
            _LOGGER.error(
                "Template %s: Invalid control type for %s: %s",
                template_name,
                ctrl.get("name"),
                ctrl_type,
            )
            return False

        # Validate address
        address = ctrl.get("address")
        if not is_valid_modbus_address(address):
            _LOGGER.error(
                "Template %s: Invalid address for control %s: %s",
                template_name,
                ctrl.get("name"),
                address,
            )
            return False

        # Type-specific validation
        if ctrl_type == "select":
            options = ctrl.get("options", {})
            if not isinstance(options, dict) or not options:
                _LOGGER.error(
                    "Template %s: Select control %s requires valid options",
                    template_name,
                    ctrl.get("name"),
                )
                return False

        elif ctrl_type == "number":
            min_val = ctrl.get("min_value")
            max_val = ctrl.get("max_value")
            if min_val is not None and max_val is not None:
                if min_val >= max_val:
                    _LOGGER.error(
                        "Template %s: Invalid min/max values for control %s: min=%s, max=%s",
                        template_name,
                        ctrl.get("name"),
                        min_val,
                        max_val,
                    )
                    return False

        return True

    except Exception as e:
        _LOGGER.error(
            "Error validating custom controls in template %s: %s",
            template_name,
            str(e),
        )
        return False


async def load_single_template(
    template_path: str, base_templates: Dict[str, Dict[str, Any]] | None = None
) -> Optional[Dict[str, Any]]:
    """Load a single template file asynchronously with caching."""
    try:
        cache_key = template_path
        loop = asyncio.get_running_loop()
        if cache_key in _template_cache:
            if await loop.run_in_executor(None, _is_cache_valid, template_path):
                _LOGGER.debug("Using cached template: %s", template_path)
                return _template_cache[cache_key]

        data = await loop.run_in_executor(None, _read_template_file, template_path)

        if not data:
            _LOGGER.error("Template %s ist leer", template_path)
            return None

        # Template-Metadaten extrahieren
        template_name = data.get("name")
        if not template_name:
            _LOGGER.error("Template %s hat keinen Namen", template_path)
            return None

        # _LOGGER.debug("Processing template %s", template_name)

        # Check if template extends a base template
        extends_name = data.get("extends")
        if extends_name and base_templates and extends_name in base_templates:
            # Extend from base template
            base_template = base_templates[extends_name]
            # _LOGGER.debug("Template %s erweitert BASE-Template %s", template_name, extends_name)

            # Check if this is a simple template (requires only prefix and name)
            if "required_fields" in data and "auto_generated_sensors" in data:
                # _LOGGER.debug("Template %s ist ein vereinfachtes Template", template_name)
                # Simple templates are processed later when user config is available
                # For now, just return the template data for later processing
                return {
                    "name": template_name,
                    "template_data": data,
                    "base_template": base_template,
                    "is_simple_template": True,
                }

            # Process register mappings if present (legacy approach)
            register_mapping = data.get("register_mapping", {})

            # Start with base template registers
            base_registers = base_template.get("sensors", [])

            # Apply mappings to base registers
            mapped_registers = []
            for reg in base_registers:
                # Create a copy of the register to avoid modifying the original
                mapped_reg = dict(reg)

                # Apply address mapping if present
                reg_name = reg.get("name")
                if reg_name in register_mapping:
                    mapped_address = register_mapping[reg_name]
                    _LOGGER.debug(
                        "Mapping register %s from address %s to %s",
                        reg_name,
                        mapped_reg.get("address"),
                        mapped_address,
                    )
                    mapped_reg["address"] = mapped_address

                mapped_registers.append(mapped_reg)

            # Use the combined registers
            raw_registers = mapped_registers

            # Add custom registers if present
            custom_registers = data.get("custom_registers", [])
            if custom_registers:
                _LOGGER.debug(
                    "Adding %d custom registers to template %s",
                    len(custom_registers),
                    template_name,
                )
                raw_registers.extend(custom_registers)

            # Include calculated entities from base template
            base_calculated = base_template.get("calculated", [])
            custom_calculated = data.get("calculated", [])

            # Combine calculated entities, avoiding duplicates by unique_id
            calculated_entities = list(
                base_calculated
            )  # Make a copy to avoid modifying the original
            custom_calculated_ids = {
                calc.get("unique_id")
                for calc in custom_calculated
                if "unique_id" in calc
            }

            # Remove base calculated entities that are overridden by custom ones
            calculated_entities = [
                calc
                for calc in calculated_entities
                if "unique_id" not in calc
                or calc["unique_id"] not in custom_calculated_ids
            ]

            # Add custom calculated entities
            calculated_entities.extend(custom_calculated)

            # Include controls from base template
            base_controls = base_template.get("controls", [])
            custom_controls = data.get("custom_controls", [])

            # Combine controls, avoiding duplicates by name
            controls = list(
                base_controls
            )  # Make a copy to avoid modifying the original
            custom_control_names = {
                ctrl.get("name") for ctrl in custom_controls if "name" in ctrl
            }

            # Remove base controls that are overridden by custom ones
            controls = [
                ctrl
                for ctrl in controls
                if "name" not in ctrl or ctrl["name"] not in custom_control_names
            ]

            # Add custom controls
            controls.extend(custom_controls)
            binary_sensors = data.get(
                "binary_sensors", base_template.get("binary_sensors", [])
            )

        else:
            # Standard template processing
            raw_registers = data.get("sensors", [])  # Process sensors if present
            calculated_entities = data.get(
                "calculated", []
            )  # Process calculated if present
            controls = data.get("controls", [])  # Process controls if present
            binary_sensors = data.get(
                "binary_sensors", []
            )  # Process binary sensors if present
            if not raw_registers:
                # Allow empty base templates
                if "type" in data and data["type"] == "base_template":
                    _LOGGER.debug(
                        "Template %s is base template (no sensors expected)",
                        template_name,
                    )
                    raw_registers = []
                else:
                    if not (calculated_entities or controls or binary_sensors):
                        _LOGGER.warning(
                            "Template %s has no entities defined", template_name
                        )
                        return None
                    _LOGGER.debug(
                        "Template %s has no sensors but includes non-sensor entities",
                        template_name,
                    )

        # _LOGGER.debug("Template %s: %d sensors found", template_name, len(raw_registers))

        validated_registers = []
        for reg in raw_registers:
            validated_reg = validate_and_process_register(reg, template_name)
            if validated_reg:
                # Add template name to each register
                validated_reg["template"] = template_name
                validated_registers.append(validated_reg)
            else:
                _LOGGER.warning(
                    "Register %s in Template %s could not be validated",
                    reg.get("name", "unknown"),
                    template_name,
                )

        # For base templates, allow empty register lists
        if not validated_registers and not (
            "type" in data and data["type"] == "base_template"
        ):
            if not (calculated_entities or controls or binary_sensors):
                _LOGGER.error("Template %s has no valid entities", template_name)
                return None

        # _LOGGER.debug("Template %s: %d valid registers processed", template_name, len(validated_registers))

        # Template structure summary (only log if there are issues)
        template_type = data.get("type", "device_template")
        is_base_template = template_type == "base_template"

        if (
            len(validated_registers) == 0
            and len(calculated_entities) == 0
            and len(binary_sensors) == 0
            and len(controls) == 0
            and not is_base_template
        ):
            _LOGGER.warning("Template %s: No entities found", template_name)

        from .keepalive import KEEPALIVE_GROUPS_KEY, validate_template_keepalive

        keepalive_groups = validate_template_keepalive(
            data.get(KEEPALIVE_GROUPS_KEY),
            controls,
            template_name,
            {
                entity.get("unique_id")
                for entity in [
                    *validated_registers,
                    *calculated_entities,
                    *binary_sensors,
                ]
                if isinstance(entity, dict) and entity.get("unique_id")
            },
        )

        result = {
            "name": template_name,
            "sensors": validated_registers,
            "calculated": calculated_entities,
            "binary_sensors": binary_sensors,
            "controls": controls,
            "type": data.get("type", "device_template"),
            "version": data.get("version", 1),
            "description": data.get("description", ""),
            "manufacturer": data.get("manufacturer", ""),
            "model": data.get("model", ""),
            "default_prefix": data.get("default_prefix", "device"),
            "default_slave_id": data.get("default_slave_id", 1),
            "firmware_version": data.get("firmware_version", "1.0.0"),
            "available_firmware_versions": data.get("available_firmware_versions", []),
        }
        detect_slave_ids = data.get("detect_slave_ids")
        if isinstance(detect_slave_ids, list):
            result["detect_slave_ids"] = detect_slave_ids
        if keepalive_groups:
            result[KEEPALIVE_GROUPS_KEY] = keepalive_groups

        # Include dynamic_config if present
        if "dynamic_config" in data:
            result["dynamic_config"] = data["dynamic_config"]
            _LOGGER.debug("Template %s includes dynamic_config", template_name)

        # Include config-flow metadata (e.g. for battery template filtering)
        if "requires_connection_type" in data:
            result["requires_connection_type"] = data["requires_connection_type"]
        if "config_flow_note" in data:
            result["config_flow_note"] = data["config_flow_note"]
        # Optional UI label in config flow (stored config still uses `name` as template key)
        display_name = data.get("display_name")
        if display_name is not None and str(display_name).strip():
            result["display_name"] = str(display_name).strip()

        # Extract SunSpec metadata if present
        if "sunspec_enabled" in data:
            result["sunspec_enabled"] = data["sunspec_enabled"]
            if data["sunspec_enabled"]:
                _LOGGER.debug("Template %s has SunSpec enabled", template_name)
                if "sunspec_models" in data:
                    result["sunspec_models"] = data["sunspec_models"]
                    _LOGGER.debug(
                        "Template %s defines %d SunSpec models",
                        template_name,
                        len(data["sunspec_models"]),
                    )

        # Add extends information if present
        if extends_name:
            result["extends"] = extends_name

        # Cache the result
        cache_key = template_path
        _template_cache[cache_key] = result
        _cache_file_mtimes[template_path] = await loop.run_in_executor(
            None, _get_file_mtime, template_path
        )
        # Cache template name to path mapping
        if template_name:
            _template_name_to_path[template_name] = template_path
            _register_template_name_stem(template_name, template_path)

        return result

    except yaml.YAMLError as e:
        _LOGGER.error("YAML error in template %s: %s", template_path, str(e))
        return None
    except Exception as e:
        _LOGGER.error("Unexpected error loading template %s: %s", template_path, str(e))
        return None


def _read_template_file(template_path: str) -> Optional[Dict[str, Any]]:
    """Read template file synchronously (called in executor)."""
    try:
        with open(template_path, "r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f)
            return loaded if isinstance(loaded, dict) else None
    except Exception as e:
        _LOGGER.error("Error reading template %s: %s", template_path, str(e))
        return None


def _should_include_sensor(
    sensor: dict,
    phases: int,
    mppt_count: int,
    battery_enabled: bool,
    battery_type: str,
    battery_slave_id: int,
    firmware_version: str,
    connection_type: str,
    dynamic_config: dict,
    string_count: int = 0,
) -> bool:
    """Check if sensor should be included based on configuration."""
    sensor_name = sensor.get("name", "")
    unique_id = sensor.get("unique_id", "").lower()

    if not entity_allowed_for_protocol(
        sensor, dynamic_config.get("protocol_version") if dynamic_config else None
    ):
        return False

    # Check if name contains module number and compare with actual modules
    if "module" in sensor_name.lower():
        # Extract module number from name like "Battery 1 Max Cell Voltage of Module 5"
        module_match = re.search(r"module\s+(\d+)", sensor_name.lower())
        if module_match:
            module_number = int(module_match.group(1))
            actual_modules = dynamic_config.get("modules", 0)

            _LOGGER.debug(
                "Checking module number from name '%s': module=%d, actual_modules=%d",
                sensor_name,
                module_number,
                actual_modules,
            )

            if module_number > actual_modules:
                _LOGGER.debug(
                    "Excluding sensor due to module number in name: %s (module=%d, actual_modules=%d)",
                    sensor_name,
                    module_number,
                    actual_modules,
                )
                return False

    # Check condition filter first
    condition = sensor.get("condition")
    if condition:
        if not _evaluate_condition(condition, dynamic_config):
            _LOGGER.debug(
                "Excluding sensor due to condition '%s': %s (unique_id: %s)",
                condition,
                sensor.get("name", "unknown"),
                sensor.get("unique_id", "unknown"),
            )
            return False

    # Legacy condition parsing (kept for backward compatibility with old format)
    # This handles old conditions that don't use the new _evaluate_single_condition function
    # Can be removed once all templates are migrated
    condition_legacy = sensor.get("condition")
    if (
        isinstance(condition_legacy, str)
        and condition_legacy
        and " or " not in condition_legacy
    ):
        condition = condition_legacy
        # Parse condition like "modules >= 5", "phases == 3", or "dual_channel_meter == true"
        # Extract variable name and operator
        if "==" in condition_legacy:
            try:
                parts = condition.split("==")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_value_str = parts[1].strip()

                    # Get actual value from dynamic_config
                    actual_value = dynamic_config.get(variable_name)

                    # Try to convert to bool first (for true/false)
                    required_value: Any
                    if required_value_str.lower() in ["true", "false"]:
                        required_value = required_value_str.lower() == "true"
                        actual_value = (
                            bool(actual_value) if actual_value is not None else False
                        )
                    else:
                        # Try to convert to int, then string
                        try:
                            required_value = int(required_value_str)
                            actual_value = (
                                int(actual_value) if actual_value is not None else 0
                            )
                        except (ValueError, TypeError):
                            required_value = required_value_str
                            actual_value = (
                                str(actual_value) if actual_value is not None else ""
                            )

                    _LOGGER.debug(
                        "Checking condition '%s' for sensor %s: required=%s, actual=%s",
                        condition,
                        sensor.get("name", "unknown"),
                        required_value,
                        actual_value,
                    )

                    if actual_value != required_value:
                        _LOGGER.debug(
                            "Excluding sensor due to condition '%s': %s (unique_id: %s, required: %s, actual: %s)",
                            condition,
                            sensor.get("name", "unknown"),
                            sensor.get("unique_id", "unknown"),
                            required_value,
                            actual_value,
                        )
                        return False
            except (ValueError, IndexError) as e:
                _LOGGER.warning(
                    "Invalid condition '%s' for sensor %s: %s",
                    condition,
                    sensor.get("name", "unknown"),
                    str(e),
                )
        elif ">=" in condition:
            try:
                parts = condition.split(">=")
                if len(parts) == 2:
                    variable_name = parts[0].strip()
                    required_value_str = parts[1].strip()

                    # Try to convert to int first, if that fails try as string
                    required_ge: Any
                    actual_ge: Any
                    try:
                        required_ge = int(required_value_str)
                        actual_ge = dynamic_config.get(variable_name, 0)
                        # Ensure actual_value is also int for comparison
                        if isinstance(actual_ge, str):
                            actual_ge = int(actual_ge)
                    except ValueError:
                        # If conversion to int fails, treat as string comparison
                        required_ge = required_value_str
                        actual_ge = str(dynamic_config.get(variable_name, ""))

                    _LOGGER.debug(
                        "Checking condition '%s' for sensor %s: required=%s, actual=%s",
                        condition,
                        sensor.get("name", "unknown"),
                        required_ge,
                        actual_ge,
                    )

                    if actual_ge < required_ge:
                        _LOGGER.debug(
                            "Excluding sensor due to condition '%s': %s (unique_id: %s, required: %s, actual: %s)",
                            condition,
                            sensor.get("name", "unknown"),
                            sensor.get("unique_id", "unknown"),
                            required_ge,
                            actual_ge,
                        )
                        return False
            except (ValueError, IndexError) as e:
                _LOGGER.warning(
                    "Invalid condition '%s' for sensor %s: %s",
                    condition,
                    sensor.get("name", "unknown"),
                    str(e),
                )

    # Check both sensor_name and unique_id for filtering
    search_text = f"{sensor_name.lower()} {unique_id}".lower()

    # Debug: Log what we're checking
    _LOGGER.debug(
        "Checking sensor: name='%s', unique_id='%s', search_text='%s'",
        sensor_name,
        unique_id,
        search_text,
    )

    # Phase-specific sensors
    if phases == 1:
        # Exclude phase B and C sensors for single phase
        if any(
            phase in search_text
            for phase in ["phase_b", "phase_c", "phase b", "phase c"]
        ):
            _LOGGER.debug(
                "Excluding sensor due to single phase config: %s (unique_id: %s)",
                sensor.get("name", "unknown"),
                sensor.get("unique_id", "unknown"),
            )
            return False
    elif phases == 3:
        # Include all phase sensors
        pass

    # MPPT-specific sensors
    if "mppt" in search_text:
        # Extract MPPT number from sensor name or unique_id
        mppt_number = _extract_mppt_number(search_text)
        if mppt_number and mppt_number > mppt_count:
            _LOGGER.debug(
                "Excluding sensor due to MPPT count config: %s (unique_id: %s, MPPT %d > %d)",
                sensor.get("name", "unknown"),
                sensor.get("unique_id", "unknown"),
                mppt_number,
                mppt_count,
            )
            return False

    # String-specific sensors
    if "string" in search_text:
        # Extract string number from sensor name or unique_id
        string_number = _extract_string_number(search_text)
        if string_number and string_number > string_count:
            _LOGGER.debug(
                "Excluding sensor due to string count config: %s (unique_id: %s, String %d > %d)",
                sensor.get("name", "unknown"),
                sensor.get("unique_id", "unknown"),
                string_number,
                string_count,
            )
            return False

    # Battery-specific sensors (general keywords)
    if not battery_enabled:
        battery_keywords = ["battery", "bms", "soc", "charge", "discharge", "backup"]
        if any(keyword in search_text for keyword in battery_keywords):
            _LOGGER.debug(
                "Excluding sensor due to battery disabled: %s (unique_id: %s)",
                sensor.get("name", "unknown"),
                sensor.get("unique_id", "unknown"),
            )
            return False

    # Battery type specific sensors (SBR Battery)
    sensor_group = get_entity_mm_group(sensor) or ""
    if battery_type == "none":
        # No battery selected - exclude all battery sensors (already handled by battery_enabled check above)
        pass
    elif battery_type == "standard_battery":
        # Standard Battery selected - exclude battery sensors (they are now separate)
        if sensor_group in ["battery", "battery_cells"]:
            _LOGGER.debug(
                "Excluding sensor due to standard battery selected: %s (unique_id: %s)",
                sensor.get("name", "unknown"),
                sensor.get("unique_id", "unknown"),
            )
            return False

    # Firmware version specific sensors
    sensor_firmware_min = sensor.get("firmware_min_version")
    if sensor_firmware_min:
        from packaging import version

        try:
            # Compare firmware versions
            current_ver = version.parse(firmware_version)
            min_ver = version.parse(sensor_firmware_min)
            if current_ver < min_ver:
                _LOGGER.debug(
                    "Excluding sensor due to firmware version: %s (unique_id: %s, requires: %s, current: %s)",
                    sensor.get("name", "unknown"),
                    sensor.get("unique_id", "unknown"),
                    sensor_firmware_min,
                    firmware_version,
                )
                return False
        except version.InvalidVersion:
            # Fallback to string comparison for non-semantic versions
            if firmware_version < sensor_firmware_min:
                _LOGGER.debug(
                    "Excluding sensor due to firmware version (string): %s (unique_id: %s, requires: %s, current: %s)",
                    sensor.get("name", "unknown"),
                    sensor.get("unique_id", "unknown"),
                    sensor_firmware_min,
                    firmware_version,
                )
                return False

    # Connection type specific sensors (DEPRECATED: Use condition instead)
    # This is kept for backward compatibility with old templates
    # New templates should use condition: "connection_type == 'LAN'" on sensors
    # Safe access: connection_type may be overwritten with string (e.g. "LAN")
    connection_type_val = dynamic_config.get("connection_type", {})
    connection_config = (
        connection_type_val.get("sensor_availability", {})
        if isinstance(connection_type_val, dict)
        else {}
    )
    if connection_config:  # Only check if sensor_availability is defined
        if connection_type == "LAN":
            # Exclude WINET-only sensors
            winet_only_sensors = connection_config.get("winet_only_sensors", [])
            if unique_id in winet_only_sensors:
                _LOGGER.debug(
                    "Excluding sensor due to LAN connection (deprecated sensor_availability): %s (unique_id: %s)",
                    sensor.get("name", "unknown"),
                    sensor.get("unique_id", "unknown"),
                )
                return False
        elif connection_type == "WINET":
            # Exclude LAN-only sensors
            lan_only_sensors = connection_config.get("lan_only_sensors", [])
            if unique_id in lan_only_sensors:
                _LOGGER.debug(
                    "Excluding sensor due to WINET connection (deprecated sensor_availability): %s (unique_id: %s)",
                    sensor.get("name", "unknown"),
                    sensor.get("unique_id", "unknown"),
                )
                return False

    return True


def _evaluate_condition(condition: str, dynamic_config: dict) -> bool:
    """Evaluate a condition with support for nested AND/OR operators and parentheses.

    Supports:
    - Simple conditions: "phases > 1", "meter_type == 'DTSU666'"
    - AND conditions: "a == 1 and b == 2"
    - OR conditions: "a == 1 or a == 2"
    - Nested conditions: "(a == 1 or a == 2) and b > 1"

    Args:
        condition: The condition string to evaluate
        dynamic_config: Dictionary containing dynamic configuration values

    Returns:
        True if condition is met, False otherwise
    """
    condition = condition.strip()

    # Remove outer parentheses if present
    while condition.startswith("(") and condition.endswith(")"):
        # Check if parentheses are balanced
        depth = 0
        is_outer = True
        for i, char in enumerate(condition):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0 and i < len(condition) - 1:
                    is_outer = False
                    break
        if is_outer:
            condition = condition[1:-1].strip()
        else:
            break

    # Find the operator with lowest precedence (outside parentheses)
    # OR has lower precedence than AND
    depth = 0
    or_pos = -1
    and_pos = -1

    for i, char in enumerate(condition):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif depth == 0:
            # Check for " or " (with spaces)
            if i + 4 <= len(condition) and condition[i : i + 4] == " or ":
                or_pos = i + 2  # Position after "or"
            # Check for " and " (with spaces)
            elif i + 5 <= len(condition) and condition[i : i + 5] == " and ":
                if and_pos == -1:  # Only record first AND at this level
                    and_pos = i + 2  # Position after "and"

    # Split by lowest precedence operator
    if or_pos != -1:
        # Split by OR
        left = condition[: or_pos - 2].strip()
        right = condition[or_pos + 2 :].strip()
        return _evaluate_condition(left, dynamic_config) or _evaluate_condition(
            right, dynamic_config
        )
    elif and_pos != -1:
        # Split by AND
        left = condition[: and_pos - 2].strip()
        right = condition[and_pos + 3 :].strip()
        return _evaluate_condition(left, dynamic_config) and _evaluate_condition(
            right, dynamic_config
        )
    else:
        # No operators found, evaluate as single condition
        return _evaluate_single_condition(condition, dynamic_config)


def _evaluate_single_condition(condition: str, dynamic_config: dict) -> bool:
    """Evaluate a single condition (without OR/AND support).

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

                if required_values_str.startswith("[") and required_values_str.endswith(
                    "]"
                ):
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

                if required_values_str.startswith("[") and required_values_str.endswith(
                    "]"
                ):
                    required_values_str = required_values_str[1:-1]
                required_values = [
                    value.strip().strip("'\"")
                    for value in required_values_str.split(",")
                    if value.strip()
                ]

                if isinstance(actual_value, (list, tuple, set)):
                    actual_values = {str(value) for value in actual_value}
                    result = any(value in actual_values for value in required_values)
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
                required_value_str = parts[1].strip().strip("'\"")  # Remove quotes

                # Get actual value from dynamic_config
                actual_value = dynamic_config.get(variable_name)

                # Try to convert to bool first (for true/false)
                required_value: Any
                if required_value_str.lower() in ["true", "false"]:
                    required_value = required_value_str.lower() == "true"
                    actual_value = (
                        bool(actual_value) if actual_value is not None else False
                    )
                else:
                    # Try to convert to int, then string
                    try:
                        required_value = int(required_value_str)
                        actual_value = (
                            int(actual_value) if actual_value is not None else 0
                        )
                    except (ValueError, TypeError):
                        required_value = required_value_str
                        actual_value = (
                            str(actual_value) if actual_value is not None else ""
                        )

                result = actual_value != required_value
                _LOGGER.debug(
                    "Evaluating condition '%s': variable=%s, required=%s, actual=%s, result=%s",
                    condition,
                    variable_name,
                    required_value,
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
                required_value_str = parts[1].strip().strip("'\"")  # Remove quotes

                # Get actual value from dynamic_config
                actual_value = dynamic_config.get(variable_name)

                # Try to convert to bool first (for true/false)
                required_eq: Any
                if required_value_str.lower() in ["true", "false"]:
                    required_eq = required_value_str.lower() == "true"
                    actual_value = (
                        bool(actual_value) if actual_value is not None else False
                    )
                else:
                    # Try to convert to int, then string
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
                    required_value = int(required_value_str)
                    actual_ge = dynamic_config.get(variable_name, 0)
                    if isinstance(actual_ge, str):
                        actual_ge = int(actual_ge)
                    return bool(int(actual_ge) >= required_value)
                except ValueError:
                    return False
        except (ValueError, IndexError) as e:
            _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
            return False
    elif ">" in condition:
        try:
            parts = condition.split(">")
            if len(parts) == 2:
                variable_name = parts[0].strip()
                required_value_str = parts[1].strip()

                try:
                    required_value = int(required_value_str)
                    actual_gt = dynamic_config.get(variable_name, 0)
                    if isinstance(actual_gt, str):
                        actual_gt = int(actual_gt)
                    return bool(int(actual_gt) > required_value)
                except ValueError:
                    return False
        except (ValueError, IndexError) as e:
            _LOGGER.warning("Invalid condition '%s': %s", condition, str(e))
            return False

    # Unknown condition format - return True to be safe (include sensor)
    _LOGGER.warning("Unknown condition format '%s', including sensor", condition)
    return True


def _extract_mppt_number(search_text: str) -> int | None:
    """Extract MPPT number from sensor name or unique_id."""
    import re

    match = re.search(r"mppt(\d+)", search_text.lower())
    return int(match.group(1)) if match else None


def _extract_string_number(search_text: str) -> int | None:
    """Extract string number from sensor name or unique_id."""
    import re

    match = re.search(r"string(\d+)", search_text.lower())
    return int(match.group(1)) if match else None


def validate_and_process_register(
    reg: Dict[str, Any], template_name: str
) -> Dict[str, Any] | None:
    """Validate and process a single register definition."""
    try:
        # Check required fields
        if not all(field in reg for field in REQUIRED_FIELDS):
            missing_fields = REQUIRED_FIELDS - set(reg.keys())
            _LOGGER.warning(
                "Register in template %s missing required fields: %s",
                template_name,
                missing_fields,
            )
            return None

        # Add required fields
        processed_reg = {}
        for field in REQUIRED_FIELDS:
            processed_reg[field] = reg[field]

        # Handle count parameter: only use template value if explicitly set
        data_type = reg.get("data_type")
        template_count = reg.get("count")

        if template_count is not None:
            # Use count from template if explicitly set
            processed_reg["count"] = template_count
            # Using count from template
        else:
            # Don't set count here - let sensor init handle defaults based on data_type
            # This allows the sensor to determine the correct count based on data_type
            processed_reg["count"] = None
            # No count specified - will use data_type-based defaults in sensor init

        # Set default values for optional fields (skip count - handled above)
        for field, default_value in OPTIONAL_FIELDS.items():
            if field not in processed_reg and field != "count":
                if field == "scan_interval" and field not in reg:
                    continue
                processed_reg[field] = reg.get(field, default_value)

        # Zusätzliche Felder aus dem Template übernehmen
        for field, value in reg.items():
            if field not in processed_reg:
                processed_reg[field] = value

        if processed_reg.get("nan_value") is not None:
            try:
                processed_reg["nan_value"] = parse_nan_value(processed_reg["nan_value"])
            except ValueError:
                _LOGGER.warning(
                    "Template %s register %s: ignoring invalid nan_value %r",
                    template_name,
                    processed_reg.get("name", "unknown"),
                    processed_reg.get("nan_value"),
                )
                processed_reg.pop("nan_value", None)

        # Entity-Typ bestimmen
        processed_reg["entity_type"] = determine_entity_type(processed_reg)
        annotate_register_scan_timing(processed_reg)

        # Validate register
        if not validate_register_data(processed_reg, template_name):
            return None

        return processed_reg

    except Exception as e:
        _LOGGER.error(
            "Error processing register in Template %s: %s", template_name, str(e)
        )
        return None


def determine_entity_type(register_data: Dict[str, Any]) -> str:
    """Determine the appropriate entity type based on register configuration."""
    control = register_data.get("control", "none")

    if control == "number":
        return "number"
    elif control == "select":
        return "select"
    elif control == "switch":
        return "switch"
    elif control == "button":
        return "button"
    elif control == "text":
        return "text"
    elif register_data.get("data_type") == "boolean":
        return "binary_sensor"
    else:
        return "sensor"


def validate_register_data(reg: Dict[str, Any], template_name: str) -> bool:
    """Validate register data for consistency."""
    try:
        # Validate address
        address = reg.get("address")
        if not is_valid_modbus_address(address):
            _LOGGER.error("Invalid address in Template %s: %s", template_name, address)
            return False

        # Validate data type
        data_type = reg.get("data_type")
        valid_data_types = {
            "uint16",
            "int16",
            "uint32",
            "int32",
            "string",
            "float",
            "float32",
            "float64",
            "boolean",
        }
        if data_type not in valid_data_types:
            _LOGGER.error(
                "Invalid data_type in Template %s: %s", template_name, data_type
            )
            return False

        # Validate count (allow None for sensor init to handle defaults)
        count = reg.get("count")
        if count is not None and (not isinstance(count, int) or count < 1):
            _LOGGER.error("Invalid count in Template %s: %s", template_name, count)
            return False

        # Float-specific validation (only if count is specified)
        if data_type in ["float", "float32", "float64"] and count is not None:
            # Float type requires at least 2 registers for 32-bit and 4 registers for 64-bit
            min_count = 2 if data_type in ["float", "float32"] else 4
            if count < min_count:
                _LOGGER.error(
                    "Float type %s in Template %s requires at least %d registers, but count=%d",
                    data_type,
                    template_name,
                    min_count,
                    count,
                )
                return False

        # Validate scale
        scale = reg.get("scale")
        if not isinstance(scale, (int, float)) or scale <= 0:
            _LOGGER.error("Invalid scale in Template %s: %s", template_name, scale)
            return False

        # Validate scan interval / scan_group
        scan_group = reg.get(CONF_SCAN_GROUP)
        if scan_group is not None and scan_group not in SCAN_GROUPS:
            _LOGGER.error(
                "Invalid scan_group in Template %s: %s", template_name, scan_group
            )
            return False
        scan_interval = reg.get("scan_interval")
        if not isinstance(scan_interval, int) or scan_interval < 0:
            _LOGGER.error(
                "Invalid scan_interval in Template %s: %s", template_name, scan_interval
            )
            return False

        # Validate scan interval range (0 = never update, 1-3600 = normal range)
        register_name = reg.get("name", "unknown")

        # Optional optimizer transaction group. Its absence preserves automatic
        # address-based merging; when present it must be a stable non-empty key.
        read_group = reg.get(CONF_READ_GROUP)
        if read_group is not None and (
            not isinstance(read_group, str) or not read_group.strip()
        ):
            _LOGGER.error(
                "Invalid read_group in Template %s register %s: expected a non-empty string",
                template_name,
                register_name,
            )
            return False

        # Control-specific validation
        if not validate_control_settings(reg, template_name):
            return False

        # Validate sum_scale
        sum_scale = reg.get("sum_scale")
        if sum_scale is not None:
            if not isinstance(sum_scale, list) or not all(
                isinstance(x, (int, float)) for x in sum_scale
            ):
                _LOGGER.error(
                    "Invalid sum_scale in Template %s: %s", template_name, sum_scale
                )
                return False

        # Validate options for Select entities
        if reg.get("control") == "select":
            options = reg.get("options", {})
            if not isinstance(options, dict) or not options:
                _LOGGER.error(
                    "Select entity in Template %s requires valid options", template_name
                )
                return False

        return True

    except Exception as e:
        _LOGGER.error(
            "Error in data validation in Template %s: %s", template_name, str(e)
        )
        return False


def validate_control_settings(reg: Dict[str, Any], template_name: str) -> bool:
    """Validate control-specific settings."""
    try:
        control = reg.get("control", "none")

        if control == "number":
            min_val = reg.get("min_value")
            max_val = reg.get("max_value")
            if min_val is not None and max_val is not None:
                if min_val >= max_val:
                    _LOGGER.error(
                        "Invalid min/max values in Template %s: min=%s, max=%s",
                        template_name,
                        min_val,
                        max_val,
                    )
                    return False

        elif control == "switch":
            switch_config = reg.get("switch", {})
            if switch_config:
                on_val = switch_config.get("on", 1)
                off_val = switch_config.get("off", 0)
                if on_val == off_val:
                    _LOGGER.error(
                        "Switch on/off values must be different in Template %s",
                        template_name,
                    )
                    return False

        return True

    except Exception as e:
        _LOGGER.error(
            "Error in control validation in Template %s: %s", template_name, str(e)
        )
        return False


async def get_template_names() -> List[str]:
    """Get list of available template names."""
    templates = await load_templates()
    return [template["name"] for template in templates]


async def load_mapping_template(
    mapping_path: str, base_templates: Dict[str, Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    """Load a manufacturer mapping template file."""
    try:
        # Use the standard template loader with base templates
        mapping_data = await load_single_template(mapping_path, base_templates)

        if mapping_data and "extends" in mapping_data:
            _LOGGER.debug(
                "Loaded mapping template %s extending %s",
                mapping_data.get("name"),
                mapping_data.get("extends"),
            )
            return mapping_data
        else:
            _LOGGER.warning(
                "Mapping template %s does not extend a base template", mapping_path
            )
            return None

    except Exception as e:
        _LOGGER.error("Error loading mapping template %s: %s", mapping_path, str(e))
        return None


async def get_template_by_name(template_name: str) -> Optional[Dict[str, Any]]:
    """Get a specific template by name - optimized with caching.

    Priority:
    1. Check custom templates first (can override built-in)
    2. Check built-in templates
    3. Check manufacturer mappings
    """
    try:
        # Load base templates first (cached)
        base_templates = await load_base_templates()

        # 1. Check custom templates first (highest priority)
        custom_dir = await get_custom_template_dir()
        if custom_dir:
            custom_templates = await load_templates_from_dir(custom_dir, base_templates)
            for template_data in custom_templates:
                if template_data.get("name") == template_name:
                    _LOGGER.debug("Loaded custom template: %s", template_name)
                    return template_data

        # 2. Check cache first - if we know the path, load directly
        loop = asyncio.get_running_loop()
        if template_name in _template_name_to_path:
            cached_path = _template_name_to_path[template_name]
            if cached_path in _template_cache and await loop.run_in_executor(
                None, _is_cache_valid, cached_path
            ):
                _LOGGER.debug("Using cached template: %s", template_name)
                return _template_cache[cached_path]
            loaded_cached = await load_single_template(cached_path, base_templates)
            if loaded_cached and loaded_cached.get("name") == template_name:
                return loaded_cached

        if await loop.run_in_executor(None, os.path.exists, TEMPLATE_DIR):
            yaml_paths = await loop.run_in_executor(
                None, _list_yaml_files, TEMPLATE_DIR
            )

            for template_path in yaml_paths:
                loaded_builtin = await load_single_template(
                    template_path, base_templates
                )
                if loaded_builtin and loaded_builtin.get("name") == template_name:
                    template_data = loaded_builtin
                    _LOGGER.debug(
                        "Loaded specific built-in template: %s", template_name
                    )
                    return template_data

        if await loop.run_in_executor(None, os.path.exists, MAPPING_DIR):
            mapping_paths = await loop.run_in_executor(
                None, _list_yaml_files, MAPPING_DIR
            )
            for mapping_path in mapping_paths:
                mapping_data = await load_mapping_template(mapping_path, base_templates)
                if mapping_data and mapping_data.get("name") == template_name:
                    _LOGGER.debug("Loaded specific mapping template: %s", template_name)
                    return mapping_data

        _LOGGER.warning("Template %s not found", template_name)
        return None

    except Exception as e:
        _LOGGER.error("Error loading template %s: %s", template_name, str(e))
        return None
