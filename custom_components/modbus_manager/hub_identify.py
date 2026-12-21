"""Hub identify for a known host (config-flow probe, not FC43).

Step 1 reads each parent template's existing type-code entity and maps
``valid_models.type_code`` to template plus selected_model. Step 2 runs only
after an inverter or iHomeManager hit: connection path, then battery/wallbox
on child ``detect_slave_ids``. The user must confirm; existing config entries
are never rewritten here.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant

from .device_utils import find_applicable_version
from .logger import ModbusManagerLogger
from .modbus_client import SetupProbe, TemporaryRegisterReader
from .modbus_utils import decode_string_registers

_LOGGER = ModbusManagerLogger(__name__)

ABSENT_U16 = 0xFFFF
CHILD_TYPES = frozenset({"battery", "ev_charger"})
INVERTER_TYPES = frozenset({"pv_inverter", "pv_hybrid_inverter"})
ENERGY_MANAGER_TYPES = frozenset({"energy_manager"})
INVERTER_SLAVE_SKIP = 1


@dataclass(slots=True)
class IdentifyHit:
    """One template that matched the device on the wire."""

    template_name: str
    display_name: str
    slave_id: int
    selected_model: str | None = None
    serial: str | None = None
    connection_type: str | None = None
    battery_config: str | None = None
    battery_slave_id: int | None = None
    battery_template: str | None = None
    battery_model: str | None = None
    battery_modules: int | None = None
    battery_prefix: str | None = None
    wallbox_connected: str | None = None
    wallbox_template: str | None = None
    wallbox_slave_id: int | None = None
    wallbox_model: str | None = None
    wallbox_prefix: str | None = None
    charger_enabled: bool | None = None
    protocol_version: str | None = None
    meter_type: str | None = None
    extras: dict[str, Any] = field(default_factory=dict)


def field_probe(
    template_data: dict[str, Any] | None, field_name: str
) -> dict[str, Any] | None:
    """Optional probe block on one dynamic_config field. Missing means no probe."""
    if not isinstance(template_data, dict):
        return None
    dynamic = template_data.get("dynamic_config") or {}
    if not isinstance(dynamic, dict):
        return None
    field = dynamic.get(field_name)
    if not isinstance(field, dict):
        return None
    probe = field.get("probe")
    return probe if isinstance(probe, dict) else None


def model_has_inverter_lan(template_data: dict[str, Any] | None, model: Any) -> bool:
    """True unless this template marks the model with inverter_lan: false."""
    name = str(model or "").strip()
    if not name or not isinstance(template_data, dict):
        return True
    dynamic = template_data.get("dynamic_config") or {}
    models = dynamic.get("valid_models") if isinstance(dynamic, dict) else None
    row = models.get(name) if isinstance(models, dict) else None
    if not isinstance(row, dict) or "inverter_lan" not in row:
        return True
    return bool(row.get("inverter_lan"))


def path_for_model(
    connection_type: str | None,
    template_data: dict[str, Any] | None,
    model: Any,
) -> str | None:
    """An answering direct path is RS485 when the model has no inverter LAN port."""
    if str(
        connection_type or ""
    ).strip().upper() == "LAN" and not model_has_inverter_lan(template_data, model):
        return "RS485"
    return connection_type


def parse_type_code(raw: Any) -> int | None:
    """Parse a YAML type_code (int, decimal string, or 0xHEX) to int."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    text = str(raw).strip()
    if not text:
        return None
    try:
        if text.lower().startswith("0x"):
            return int(text, 16)
        return int(text, 10)
    except ValueError:
        return None


def type_code_models(template_data: dict[str, Any]) -> dict[int, str]:
    """Map numeric type_code → model name from valid_models."""
    dynamic = template_data.get("dynamic_config") or {}
    valid_models = dynamic.get("valid_models") or template_data.get("valid_models")
    if not isinstance(valid_models, dict):
        return {}
    mapping: dict[int, str] = {}
    for model_name, config in valid_models.items():
        if not isinstance(config, dict):
            continue
        code = parse_type_code(config.get("type_code"))
        if code is not None:
            mapping[code] = str(model_name)
    return mapping


def _template_type(template_data: dict[str, Any]) -> str:
    return str(template_data.get("type") or "").strip().lower()


def _manufacturer(template_data: dict[str, Any]) -> str:
    return str(template_data.get("manufacturer") or "").strip().lower()


def _display_name(template_name: str, template_data: dict[str, Any]) -> str:
    return str(template_data.get("display_name") or "").strip() or template_name


def _default_slave_id(template_data: dict[str, Any]) -> int:
    try:
        return int(template_data.get("default_slave_id") or 1)
    except (TypeError, ValueError):
        return 1


def _detect_slave_ids(template_data: dict[str, Any]) -> list[int]:
    raw = template_data.get("detect_slave_ids")
    slaves: list[int] = []
    if isinstance(raw, list):
        for item in raw:
            try:
                value = int(item)
            except (TypeError, ValueError):
                continue
            if value not in slaves:
                slaves.append(value)
    if not slaves:
        slaves.append(_default_slave_id(template_data))
    return slaves


def _is_type_code_unique_id(unique_id: str) -> bool:
    uid = str(unique_id or "").strip()
    return uid == "device_type_code" or uid.endswith("_device_type_code")


def _iter_entities(template_data: dict[str, Any]) -> Iterator[dict[str, Any]]:
    for key in ("sensors", "binary_sensors", "controls"):
        rows = template_data.get(key) or []
        if not isinstance(rows, list):
            continue
        for row in rows:
            if isinstance(row, dict):
                yield row


def _entity_by_unique_id(
    template_data: dict[str, Any], unique_id: str
) -> dict[str, Any] | None:
    wanted = str(unique_id or "").strip()
    if not wanted:
        return None
    for row in _iter_entities(template_data):
        if str(row.get("unique_id") or "").strip() == wanted:
            return dict(row)
    return None


def _type_code_entity(template_data: dict[str, Any]) -> dict[str, Any] | None:
    for row in _iter_entities(template_data):
        if _is_type_code_unique_id(str(row.get("unique_id") or "")):
            return dict(row)
    return None


def _entity_address(row: dict[str, Any]) -> int | None:
    address = row.get("address")
    if isinstance(address, bool) or not isinstance(address, int) or address < 0:
        return None
    return address


def _input_types(spec: dict[str, Any]) -> list[str]:
    raw = spec.get("input_type") or "input"
    if isinstance(raw, (list, tuple)):
        values = [str(item).strip().lower() for item in raw if str(item).strip()]
        return values or ["input"]
    return [str(raw).strip().lower() or "input"]


def _register_count(spec: dict[str, Any]) -> int:
    data_type = str(spec.get("data_type") or "uint16").strip().lower()
    if data_type == "string":
        try:
            return max(1, int(spec.get("count") or 1))
        except (TypeError, ValueError):
            return 1
    if data_type in {"uint32", "int32", "float32", "float"}:
        return 2
    try:
        return max(1, int(spec.get("count") or 1))
    except (TypeError, ValueError):
        return 1


def _probe_from_entity(row: dict[str, Any]) -> SetupProbe | None:
    """One holding or input read described by this entity."""
    address = _entity_address(row)
    if address is None:
        return None
    input_types = tuple(
        item for item in _input_types(row) if item in {"holding", "input"}
    )
    if not input_types:
        return None
    return SetupProbe(
        address=address,
        count=_register_count(row),
        input_types=input_types,
    )


@dataclass(frozen=True, slots=True)
class EntrySetupProbe:
    """One setup read: template register at the configured unit id."""

    slave_id: int
    probe: SetupProbe
    template_name: str
    device_prefix: str | None = None


def resolve_setup_slave_id(
    template_data: dict[str, Any],
    entry_data: Mapping[str, Any],
    device: Mapping[str, Any] | None = None,
    *,
    multi_device_hub: bool,
) -> int:
    """Modbus unit id for a hub setup read.

    Per-device ``slave_id`` wins. On a single-device hub, hub-level ``slave_id``
    is used when the device record omits it. Otherwise the template
    ``default_slave_id`` applies (e.g. 247 for iHomeManager, 255 for KEBA).
    """
    if device is not None:
        raw = device.get("slave_id")
        if raw is not None and raw != "":
            try:
                return int(raw)
            except (TypeError, ValueError):
                pass
    if not multi_device_hub:
        raw = entry_data.get("slave_id")
        if raw is not None and raw != "":
            try:
                return int(raw)
            except (TypeError, ValueError):
                pass
    return _default_slave_id(template_data)


def _setup_probe_dedupe_key(item: EntrySetupProbe) -> tuple[int, int, tuple[str, ...]]:
    return (item.slave_id, item.probe.address, item.probe.input_types)


def setup_probe_label(item: EntrySetupProbe) -> str:
    """Name used in the setup-read warning and the not-ready message."""
    if item.device_prefix:
        return f"{item.device_prefix} ({item.template_name})"
    return item.template_name


async def async_require_setup_probes(
    hub: Any, setup_probes: list[EntrySetupProbe]
) -> None:
    """Fail setup only when no configured device answers its probe.

    One silent device on a shared hub must not take the devices that
    answered down with it. Their entities stay and become unavailable
    when later reads fail.
    """
    from homeassistant.exceptions import ConfigEntryNotReady

    from .entity import action_error

    failed: list[EntrySetupProbe] = []
    for item in setup_probes:
        if await hub.async_setup_probe(item.probe, slave_id=item.slave_id):
            continue
        failed.append(item)
    if not failed:
        return
    if len(failed) == len(setup_probes):
        item = failed[0]
        kinds = " or ".join(item.probe.input_types)
        raise action_error(
            ConfigEntryNotReady,
            "setup_read_failed",
            kinds=kinds,
            address=item.probe.address,
            slave_id=item.slave_id,
            label=setup_probe_label(item),
        )
    for item in failed:
        kinds = " or ".join(item.probe.input_types)
        _LOGGER.warning(
            "Setup read of %s register %s on slave %s for %s was not answered; "
            "continuing because another device answered",
            kinds,
            item.probe.address,
            item.slave_id,
            setup_probe_label(item),
        )


async def async_collect_entry_setup_probes(
    entry: Any,
) -> list[EntrySetupProbe]:
    """Build setup probes for each configured hub device (or legacy top-level row)."""
    from homeassistant.exceptions import ConfigEntryError

    from .const import CONF_GENERIC_REGISTERS
    from .entity import action_error
    from .generic_device import (
        GenericRegisterError,
        is_generic_device_template,
        normalize_generic_registers,
    )
    from .template_loader import get_template_by_name

    data = entry.data if hasattr(entry, "data") else entry
    if not isinstance(data, Mapping):
        return []

    async def _template_data(
        template_name: str, device: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        if not is_generic_device_template(template_name):
            template = await get_template_by_name(template_name)
            if not template:
                raise action_error(
                    ConfigEntryError, "template_missing", template_name=template_name
                )
            return template
        rows = data.get(CONF_GENERIC_REGISTERS)
        if device is not None:
            rows = device.get(CONF_GENERIC_REGISTERS) or rows
        try:
            normalized = normalize_generic_registers(rows)
        except GenericRegisterError as err:
            raise action_error(ConfigEntryError, "setup_no_register") from err
        return {"sensors": normalized}

    devices = [
        device for device in (data.get("devices") or []) if isinstance(device, Mapping)
    ]
    multi_device_hub = len(devices) > 1
    collected: list[EntrySetupProbe] = []

    async def _append_for_device(
        template_name: str, device: Mapping[str, Any] | None
    ) -> None:
        name = str(template_name or "").strip()
        if not name:
            return
        template_data = await _template_data(name, device)
        probe = probe_read_from_template(template_data)
        if probe is None:
            raise action_error(
                ConfigEntryError,
                "template_no_setup_register",
                template_name=name,
            )
        slave_id = resolve_setup_slave_id(
            template_data, data, device, multi_device_hub=multi_device_hub
        )
        prefix = None
        if device is not None:
            raw_prefix = device.get("prefix")
            if raw_prefix is not None and str(raw_prefix).strip():
                prefix = str(raw_prefix).strip()
        collected.append(
            EntrySetupProbe(
                slave_id=slave_id,
                probe=probe,
                template_name=name,
                device_prefix=prefix,
            )
        )

    if devices:
        for device in devices:
            template_name = str(device.get("template") or data.get("template") or "")
            await _append_for_device(template_name, device)
    else:
        template_name = str(data.get("template") or "")
        if not template_name:
            raise action_error(ConfigEntryError, "hub_no_template")
        await _append_for_device(template_name, None)

    if not collected:
        raise action_error(ConfigEntryError, "hub_no_template")

    seen: set[tuple[int, int, tuple[str, ...]]] = set()
    unique: list[EntrySetupProbe] = []
    for item in collected:
        key = _setup_probe_dedupe_key(item)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def probe_read_from_template(template_data: dict[str, Any] | None) -> SetupProbe | None:
    """Register the setup read should use for this template.

    A type-code entity wins. Otherwise the first sensor, then binary sensor,
    then control that names a holding or input address. No extra addresses
    are tried.
    """
    if not isinstance(template_data, dict):
        return None
    type_code = _type_code_entity(template_data)
    if type_code is not None:
        probe = _probe_from_entity(type_code)
        if probe is not None:
            return probe
    for key in ("sensors", "binary_sensors", "controls"):
        rows = template_data.get(key) or []
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            probe = _probe_from_entity(row)
            if probe is not None:
                return probe
    return None


def _decode_registers(spec: dict[str, Any], registers: list[int]) -> Any:
    data_type = str(spec.get("data_type") or "uint16").strip().lower()
    if data_type == "string":
        return decode_string_registers(
            registers,
            encoding=str(spec.get("encoding") or "utf-8"),
            byte_order=str(spec.get("byte_order") or "big"),
            swap=spec.get("swap") or "none",
        )
    if not registers:
        return None
    if data_type in {"uint32", "int32"}:
        if len(registers) < 2:
            return None
        high, low = int(registers[0]) & 0xFFFF, int(registers[1]) & 0xFFFF
        if str(spec.get("swap") or "").strip().lower() == "word":
            high, low = low, high
        value = (high << 16) | low
        if data_type == "int32" and value >= 0x80000000:
            value -= 0x100000000
        return value
    return int(registers[0]) & 0xFFFF


def _read_key(slave_id: int, spec: dict[str, Any]) -> tuple[Any, ...]:
    return (
        int(slave_id),
        int(spec.get("address") or 0),
        tuple(_input_types(spec)),
        _register_count(spec),
        str(spec.get("data_type") or "uint16").strip().lower(),
        str(spec.get("swap") or ""),
        str(spec.get("encoding") or ""),
    )


class _ReadCache:
    """Dedupe identical temporary-unit reads within one identify run."""

    def __init__(self, reader: TemporaryRegisterReader) -> None:
        self._reader = reader
        self._values: dict[tuple[Any, ...], Any] = {}

    async def read(self, slave_id: int, spec: dict[str, Any]) -> Any | None:
        address = spec.get("address")
        if address is None:
            return None
        key = _read_key(slave_id, spec)
        if key in self._values:
            return self._values[key]
        value = await _read_spec(self._reader, slave_id, spec)
        self._values[key] = value
        return value


async def _register_words(
    reader: TemporaryRegisterReader,
    slave_id: int,
    address: int,
    count: int,
    input_type: str,
) -> list[int] | None:
    """Return register words, or None when the read fails or raises."""
    try:
        return await reader.async_read(slave_id, address, count, input_type)
    except Exception:
        return None


async def _read_spec(
    reader: TemporaryRegisterReader,
    slave_id: int,
    spec: dict[str, Any],
) -> Any | None:
    """Read one register spec. None means no usable value."""
    address = spec.get("address")
    if address is None:
        return None
    try:
        count = _register_count(spec)
    except (TypeError, ValueError):
        return None
    for input_type in _input_types(spec):
        registers = await _register_words(
            reader, slave_id, int(address), count, input_type
        )
        if not registers:
            continue
        decoded = _decode_registers(spec, registers)
        if decoded is None:
            continue
        if isinstance(decoded, int) and decoded == ABSENT_U16:
            continue
        if isinstance(decoded, str) and not decoded:
            continue
        return decoded
    return None


def _sbr_family_model(kwh: float, models: dict[str, Any]) -> tuple[str, int] | None:
    """Map measured pack kWh to an SBR/SBH valid_models name."""
    best_name: str | None = None
    best_modules = 0
    best_error: float | None = None
    for name, config in models.items():
        if not isinstance(config, dict):
            continue
        try:
            modules = int(config.get("modules") or 0)
        except (TypeError, ValueError):
            continue
        if modules < 1:
            continue
        per_module = 3.52 if str(name).upper().startswith("SBH") else 3.2
        error = abs(kwh - (modules * per_module))
        if best_error is None or error < best_error:
            best_error = error
            best_name = str(name)
            best_modules = modules
    if best_name is None or best_error is None or best_error > 1.0:
        return None
    return best_name, best_modules


def _parent_catalog(
    templates: dict[str, dict[str, Any]],
) -> list[tuple[str, dict[str, Any], dict[str, Any], dict[int, str]]]:
    """Parent templates that expose a type-code entity (not battery/wallbox)."""
    catalog: list[tuple[str, dict[str, Any], dict[str, Any], dict[int, str]]] = []
    for name, data in templates.items():
        if _template_type(data) in CHILD_TYPES:
            continue
        entity = _type_code_entity(data)
        if entity is None or entity.get("address") is None:
            continue
        catalog.append((name, data, entity, type_code_models(data)))
    catalog.sort(
        key=lambda item: (
            0 if item[3] else 1,
            _default_slave_id(item[1]),
            int(item[2].get("address") or 0),
            item[0],
        )
    )
    return catalog


def _match_type_code(
    value: Any,
    models: dict[int, str],
) -> str | bool | None:
    """Return selected_model, True for a unique-slave match, or None."""
    if not isinstance(value, int):
        return None
    if models:
        return models.get(value)
    if 1 <= value <= 65534:
        return True
    return None


async def _step1_match(
    cache: _ReadCache,
    templates: dict[str, dict[str, Any]],
) -> IdentifyHit | None:
    """Read type-code entities; first matching parent template wins."""
    for name, data, entity, models in _parent_catalog(templates):
        slave_id = _default_slave_id(data)
        value = await cache.read(slave_id, entity)
        matched = _match_type_code(value, models)
        if matched is None:
            continue
        selected_model = matched if isinstance(matched, str) else None
        hit = IdentifyHit(
            template_name=name,
            display_name=_display_name(name, data),
            slave_id=slave_id,
            selected_model=selected_model,
        )
        if isinstance(value, int):
            hit.extras["type_code"] = value
        await _fill_serial(cache, data, hit)
        return hit
    return None


async def _fill_serial(
    cache: _ReadCache,
    template_data: dict[str, Any],
    hit: IdentifyHit,
) -> None:
    entity = _entity_by_unique_id(template_data, "inverter_serial")
    if entity is None:
        return
    decoded = await cache.read(hit.slave_id, entity)
    if decoded:
        hit.serial = str(decoded)


async def _path_read_outcome(
    reader: Any, slave_id: int, address: int, input_type: str
) -> tuple[list[int] | None, bool]:
    """Read one path-probe word and say whether the device refused it."""
    outcome = getattr(reader, "async_read_outcome", None)
    if callable(outcome):
        try:
            words, refused = await outcome(slave_id, address, 1, input_type)
        except Exception:
            return None, False
        return words, bool(refused)
    try:
        words = await reader.async_read(slave_id, address, 1, input_type)
    except Exception as err:
        from .modbus_client import read_was_refused

        return None, read_was_refused(err)
    return words, False


async def _probe_connection_path(
    reader: TemporaryRegisterReader,
    slave_id: int,
    spec: dict[str, Any],
) -> tuple[str | None, int | None]:
    """Distinguish a direct path from a module. Only a refusal is a module.

    A real value means no communication module is in the path.
    Empty words, 0xFFFF, timeout, and busy leave the path unset.
    """
    address = spec.get("address")
    if address is None:
        return None, None
    refused_path = str(spec.get("refused") or "WINET")
    answered_path = str(spec.get("answered") or "direct")
    direct = "LAN" if answered_path == "direct" else answered_path
    refused = False
    for input_type in _input_types(spec):
        registers, was_refused = await _path_read_outcome(
            reader, slave_id, int(address), input_type
        )
        if was_refused:
            refused = True
            continue
        if not registers:
            continue
        value = int(registers[0]) & 0xFFFF
        if value != ABSENT_U16:
            return direct, value
    if refused:
        return refused_path, None
    return None, None


async def _fill_connection_path(
    reader: TemporaryRegisterReader,
    template_data: dict[str, Any],
    hit: IdentifyHit,
) -> None:
    spec = field_probe(template_data, "connection_type")
    if spec is None:
        return
    connection_type, value = await _probe_connection_path(reader, hit.slave_id, spec)
    if connection_type is None:
        return
    hit.connection_type = path_for_model(
        connection_type, template_data, hit.selected_model
    )
    if value is not None:
        hit.extras["connection_path_value"] = value


def _meter_absent(value: Any, spec: dict[str, Any]) -> bool:
    """True when the word is the template nan_value. 0 W stays present."""
    if not isinstance(value, int) or isinstance(value, bool):
        return True
    raw = spec.get("nan_value")
    if raw is None:
        return False
    try:
        absent = int(str(raw), 0)
    except (TypeError, ValueError):
        return False
    return value == absent


def _model_excluded(condition: Any, model: Any) -> bool:
    """True when a sensor condition lists this model under selected_model not in."""
    name = str(model or "").strip()
    text = str(condition or "")
    marker = "selected_model not in"
    if not name or marker not in text:
        return False
    start = text.find("[", text.find(marker))
    end = text.find("]", start)
    if start < 0 or end < 0:
        return False
    names = [part.strip().strip("'\"") for part in text[start + 1 : end].split(",")]
    return name in names


async def _fill_meter(
    cache: _ReadCache,
    template_data: dict[str, Any],
    hit: IdentifyHit,
) -> None:
    """Pre-fill meter_type from the template's own meter rows."""
    probe = field_probe(template_data, "meter_type")
    if probe is None:
        return
    present_id = str(probe.get("present") or "").strip()
    present = _entity_by_unique_id(template_data, present_id) if present_id else None
    if present is None:
        return
    power = await cache.read(hit.slave_id, present)
    if power is None:
        return
    if _meter_absent(power, present):
        hit.meter_type = "None"
        return
    hit.meter_type = "DTSU666"
    channel_id = str(probe.get("channel_2") or "").strip()
    channel = _entity_by_unique_id(template_data, channel_id) if channel_id else None
    if channel is None or _model_excluded(channel.get("condition"), hit.selected_model):
        return
    channel_2 = await cache.read(hit.slave_id, channel)
    if channel_2 is None:
        hit.meter_type = None
        return
    if not _meter_absent(channel_2, channel):
        hit.meter_type = "DTSU666-20"


def sungrow_protocol_version(raw: Any) -> str | None:
    """Decode SHx reg 4952-4953 (0xMMmmppbb, one BCD byte each) to M.m.p."""
    if not isinstance(raw, int) or isinstance(raw, bool):
        return None
    if raw <= 0 or raw >= 0xFFFFFFFF:
        return None
    parts = []
    for shift in (24, 16, 8):
        byte = (raw >> shift) & 0xFF
        parts.append((byte >> 4) * 10 + (byte & 0x0F))
    return ".".join(str(part) for part in parts)


async def _fill_protocol_version(
    cache: _ReadCache,
    template_data: dict[str, Any],
    hit: IdentifyHit,
) -> None:
    """Pre-fill the protocol_version dropdown; the user still confirms it."""
    if _manufacturer(template_data) != "sungrow":
        return
    dynamic = template_data.get("dynamic_config") or {}
    section = dynamic.get("protocol_version") if isinstance(dynamic, dict) else None
    options = section.get("options") if isinstance(section, dict) else None
    if not isinstance(options, dict) or not options:
        return
    entity = _entity_by_unique_id(template_data, "protocol_version_raw")
    if entity is None:
        return
    detected = sungrow_protocol_version(await cache.read(hit.slave_id, entity))
    if detected is None:
        return
    hit.extras["protocol_version_detected"] = detected
    mapped = find_applicable_version(detected, [str(key) for key in options])
    if mapped is not None:
        hit.protocol_version = mapped


async def _fill_battery_model(
    cache: _ReadCache,
    parent_data: dict[str, Any],
    hit: IdentifyHit,
    battery_data: dict[str, Any],
) -> None:
    valid_models = (battery_data.get("dynamic_config") or {}).get("valid_models") or {}
    if not isinstance(valid_models, dict) or not valid_models:
        return
    capacity = _entity_by_unique_id(parent_data, "battery_capacity")
    if capacity is None:
        return
    raw = await cache.read(hit.slave_id, capacity)
    if not isinstance(raw, int):
        return
    try:
        scale = float(capacity.get("scale") or 1)
    except (TypeError, ValueError):
        scale = 1.0
    kwh = raw * scale
    mapped = _sbr_family_model(kwh, valid_models)
    if mapped is None:
        return
    hit.battery_model, hit.battery_modules = mapped
    hit.extras["battery_capacity_kwh"] = kwh


def _battery_config_default(battery_data: dict[str, Any]) -> str:
    dynamic = battery_data.get("dynamic_config") or {}
    section = dynamic.get("battery_config") if isinstance(dynamic, dict) else None
    if isinstance(section, dict) and section.get("default") is not None:
        return str(section.get("default"))
    return "sbr_battery"


def _pack_unit_order(hit: IdentifyHit, battery_data: dict[str, Any]) -> list[int]:
    """Units to ask for a pack. A module in the path is asked on unit 2 first."""
    units = [
        slave_id
        for slave_id in _detect_slave_ids(battery_data)
        if slave_id != INVERTER_SLAVE_SKIP and slave_id != hit.slave_id
    ]
    if str(hit.connection_type or "").strip().upper() == "WINET" and 2 in units:
        return [2, *[slave_id for slave_id in units if slave_id != 2]]
    return units


async def _unit_answers_as_inverter(
    cache: _ReadCache,
    parent_data: dict[str, Any],
    slave_id: int,
) -> bool:
    """True when this unit names itself with the parent inverter type code."""
    if slave_id == 200:
        return False
    entity = _type_code_entity(parent_data)
    models = type_code_models(parent_data)
    if entity is None or not models:
        return False
    value = await cache.read(slave_id, entity)
    return isinstance(value, int) and value in models


async def _pack_voltage_answers(
    cache: _ReadCache, slave_id: int, voltage_entity: dict[str, Any]
) -> bool:
    """Pack voltage proves the unit. 0 and 0xFFFF do not."""
    raw = await cache.read(slave_id, voltage_entity)
    return isinstance(raw, int) and raw not in (0, ABSENT_U16)


async def _fill_battery(
    cache: _ReadCache,
    hit: IdentifyHit,
    parent_data: dict[str, Any],
    templates: dict[str, dict[str, Any]],
) -> None:
    parent_mfr = _manufacturer(parent_data)
    if not parent_mfr:
        return
    for name, data in sorted(templates.items(), key=lambda item: item[0]):
        if _template_type(data) != "battery":
            continue
        if _manufacturer(data) != parent_mfr:
            continue
        voltage_entity = _entity_by_unique_id(data, "battery_1_voltage")
        serial_entity = _entity_by_unique_id(data, "battery_1_serial_number")
        if voltage_entity is None and serial_entity is None:
            continue
        for slave_id in _pack_unit_order(hit, data):
            if await _unit_answers_as_inverter(cache, parent_data, slave_id):
                continue
            if voltage_entity is not None:
                if not await _pack_voltage_answers(cache, slave_id, voltage_entity):
                    continue
            elif serial_entity is not None:
                decoded = await cache.read(slave_id, serial_entity)
                if not decoded:
                    continue
            else:
                continue
            hit.battery_slave_id = slave_id
            hit.battery_template = name
            hit.battery_config = _battery_config_default(data)
            hit.battery_prefix = str(data.get("default_prefix") or "SBR")
            if serial_entity is not None:
                serial = await cache.read(slave_id, serial_entity)
                if serial:
                    hit.extras["battery_serial"] = str(serial)
            await _fill_battery_model(cache, parent_data, hit, data)
            return


async def async_probe_setup_choices(
    hass: HomeAssistant,
    connection: dict[str, Any],
    template_data: dict[str, Any],
    *,
    slave_id: int,
    selected_model: str | None,
) -> IdentifyHit:
    """Read the path and the meter on first setup. Does not write an entry."""
    hit = IdentifyHit(
        template_name="",
        display_name="",
        slave_id=int(slave_id),
        selected_model=selected_model,
    )
    if (
        field_probe(template_data, "connection_type") is None
        and field_probe(template_data, "meter_type") is None
    ):
        return hit
    async with TemporaryRegisterReader(hass, connection) as reader:
        cache = _ReadCache(reader)
        await _fill_connection_path(reader, template_data, hit)
        await _fill_meter(cache, template_data, hit)
    return hit


async def async_probe_connection_path(
    hass: HomeAssistant,
    connection: dict[str, Any],
    slave_id: int,
    template_data: dict[str, Any] | None = None,
) -> str | None:
    """Return the probed path, or None when this template has no path probe."""
    spec = field_probe(template_data, "connection_type")
    if spec is None:
        return None
    async with TemporaryRegisterReader(hass, connection) as reader:
        connection_type, _value = await _probe_connection_path(
            reader, int(slave_id), spec
        )
    return path_for_model(connection_type, template_data, None)


async def async_probe_saved_pack(
    hass: HomeAssistant,
    connection: dict[str, Any],
    templates: dict[str, dict[str, Any]],
    *,
    inverter_slave_id: int,
    parent_template: str,
) -> IdentifyHit | None:
    """Find the pack unit and the connection path. Does not write an entry."""
    parent = templates.get(parent_template) or {}
    if _template_type(parent) not in INVERTER_TYPES:
        return None
    hit = IdentifyHit(
        template_name=parent_template,
        display_name=_display_name(parent_template, parent),
        slave_id=int(inverter_slave_id),
    )
    async with TemporaryRegisterReader(hass, connection) as reader:
        cache = _ReadCache(reader)
        await _fill_connection_path(reader, parent, hit)
        await _fill_battery(cache, hit, parent, templates)
    if hit.battery_slave_id is None and hit.connection_type is None:
        return None
    return hit


async def _fill_wallbox(
    cache: _ReadCache,
    hit: IdentifyHit,
    parent_data: dict[str, Any],
    templates: dict[str, dict[str, Any]],
) -> None:
    parent_mfr = _manufacturer(parent_data)
    if not parent_mfr:
        return
    skip_ids = {INVERTER_SLAVE_SKIP, int(hit.slave_id)}
    if hit.battery_slave_id is not None:
        skip_ids.add(int(hit.battery_slave_id))
    for name, data in sorted(templates.items(), key=lambda item: item[0]):
        if _template_type(data) != "ev_charger":
            continue
        if _manufacturer(data) != parent_mfr:
            continue
        entity = _type_code_entity(data)
        models = type_code_models(data)
        if entity is None or not models:
            continue
        for slave_id in _detect_slave_ids(data):
            if slave_id in skip_ids:
                continue
            value = await cache.read(slave_id, entity)
            if not isinstance(value, int) or value not in models:
                continue
            hit.wallbox_connected = "yes"
            hit.wallbox_template = name
            hit.wallbox_slave_id = slave_id
            hit.wallbox_model = models[value]
            hit.wallbox_prefix = str(data.get("default_prefix") or "WB")
            hit.extras["wallbox_type_code"] = value
            return


async def _fill_ihm_extras(
    cache: _ReadCache,
    template_data: dict[str, Any],
    hit: IdentifyHit,
) -> None:
    """Battery and charger on unit 247 only — no RS485 sibling sweep."""
    capacity = _entity_by_unique_id(template_data, "total_battery_rated_capacity")
    if capacity is not None:
        raw = await cache.read(hit.slave_id, capacity)
        if isinstance(raw, int) and raw > 0:
            hit.battery_config = "battery"
            hit.extras["ihm_battery_capacity"] = raw
    if hit.battery_config is None:
        level = _entity_by_unique_id(template_data, "battery_level")
        if level is not None:
            raw = await cache.read(hit.slave_id, level)
            if isinstance(raw, int) and raw != ABSENT_U16:
                hit.battery_config = "battery"
                hit.extras["ihm_battery_level"] = raw
    charger = _entity_by_unique_id(template_data, "charger_status_raw")
    if charger is None:
        return
    status = await cache.read(hit.slave_id, charger)
    if isinstance(status, int) and status not in {0, ABSENT_U16}:
        hit.charger_enabled = True
        hit.extras["ihm_charger_status"] = status


async def _step2_fill(
    cache: _ReadCache,
    reader: TemporaryRegisterReader,
    hit: IdentifyHit,
    templates: dict[str, dict[str, Any]],
) -> None:
    parent = templates.get(hit.template_name) or {}
    template_type = _template_type(parent)
    if template_type in ENERGY_MANAGER_TYPES:
        await _fill_ihm_extras(cache, parent, hit)
        return
    if template_type not in INVERTER_TYPES:
        return
    await _fill_connection_path(reader, parent, hit)
    await _fill_protocol_version(cache, parent, hit)
    await _fill_meter(cache, parent, hit)
    await _fill_battery(cache, hit, parent, templates)
    await _fill_wallbox(cache, hit, parent, templates)


async def async_identify_hub(
    hass: HomeAssistant,
    connection: dict[str, Any],
    templates: dict[str, dict[str, Any]],
) -> IdentifyHit | None:
    """Probe parent type-code entities, then bus extras. First match wins."""
    catalog = _parent_catalog(templates)
    if not catalog:
        return None
    async with TemporaryRegisterReader(hass, connection) as reader:
        cache = _ReadCache(reader)
        hit = await _step1_match(cache, templates)
        if hit is None:
            _LOGGER.debug(
                "Hub identify: no parent template matched (%s type-code probes)",
                len(catalog),
            )
            return None
        await _step2_fill(cache, reader, hit, templates)
        if hit.wallbox_slave_id is not None:
            ev_charger = f"{hit.wallbox_model}/{hit.wallbox_slave_id}"
        elif hit.charger_enabled:
            ev_charger = "ihm"
        else:
            ev_charger = "none"
        _LOGGER.info(
            "Identified %s (%s) slave=%s model=%s connection=%s protocol=%s meter=%s battery=%s/%s ev_charger=%s",
            hit.display_name,
            hit.template_name,
            hit.slave_id,
            hit.selected_model,
            hit.connection_type,
            hit.protocol_version,
            hit.meter_type,
            hit.battery_model or hit.battery_config,
            hit.battery_slave_id,
            ev_charger,
        )
        return hit
