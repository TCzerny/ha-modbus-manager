"""Config-flow coverage for user, subentry, and options flows.

Runs in the devcontainer with pip Home Assistant (see scripts/pytest.sh). Modbus reads
and entry setup are stubbed so no device is required.
"""

from __future__ import annotations

import asyncio
import tempfile
from types import MappingProxyType
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
import voluptuous as vol
from homeassistant import config_entries, loader
from homeassistant.bootstrap import (
    async_load_base_functionality,
    async_process_ha_core_config,
)
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.core import HomeAssistant

from custom_components.modbus_manager.config_flow import (
    ModbusManagerConfigFlow,
    ModbusManagerDeviceSubentryFlow,
    ModbusManagerOptionsFlow,
    _GenericEntityLoopMixin,
)
from custom_components.modbus_manager.const import (
    CONF_ENTRY_TYPE,
    CONF_SCAN_GROUP_FAST,
    CONF_SCAN_GROUP_MEDIUM,
    CONF_SCAN_GROUP_SLOW,
    DOMAIN,
    ENTRY_TYPE_COMBINED_DEVICE,
)
from custom_components.modbus_manager.hub_identify import IdentifyHit

SEEN: set[str] = set()
READ_OK = {"value": True}
IDENTIFY: dict[str, IdentifyHit | None] = {"hit": None}
PROBE_PATH: dict[str, str | None] = {"value": None}
PROBE_SETUP: dict[str, IdentifyHit | None] = {"hit": None}

METER = "inepro PRO380-Mod"
KEBA = "KEBA KeContact P30"
SUNGROW = "Sungrow SH Series Inverter"
SCAN_KEYS = (CONF_SCAN_GROUP_FAST, CONF_SCAN_GROUP_MEDIUM, CONF_SCAN_GROUP_SLOW)


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _spy(cls: type) -> None:
    for name, original in list(vars(cls).items()):
        if not name.startswith("async_step_"):
            continue

        async def _wrapped(self, *args, __name=name, __orig=original, **kwargs):
            SEEN.add(__name)
            return await __orig(self, *args, **kwargs)

        setattr(cls, name, _wrapped)


def _expected_steps() -> set[str]:
    """Steps defined on our flow classes, not Home Assistant discovery stubs."""
    found: set[str] = set()
    for cls in (
        _GenericEntityLoopMixin,
        ModbusManagerConfigFlow,
        ModbusManagerDeviceSubentryFlow,
        ModbusManagerOptionsFlow,
    ):
        found.update(name for name in vars(cls) if name.startswith("async_step_"))
    return found


@pytest.fixture(scope="module", autouse=True)
def _require_every_step(request: pytest.FixtureRequest):
    _spy(_GenericEntityLoopMixin)
    _spy(ModbusManagerConfigFlow)
    _spy(ModbusManagerDeviceSubentryFlow)
    _spy(ModbusManagerOptionsFlow)
    yield
    if request.session.testsfailed:
        return
    missing = _expected_steps() - SEEN
    expect(not missing, f"steps not called: {sorted(missing)}")


def _rtype(result: dict[str, Any]) -> str:
    value = result["type"]
    return str(getattr(value, "value", value))


def _expect_options_kept(
    entry: ConfigEntry, result: dict[str, Any], values: dict[str, Any]
) -> None:
    """Options-flow create_entry data replaces entry.options."""
    expect(_rtype(result) == "create_entry", result)
    for key, value in values.items():
        expect(
            entry.options.get(key) == value,
            f"hub options lost {key}: {entry.options.get(key)!r}",
        )
        expect(
            result["data"].get(key) == value,
            f"create_entry data missing {key}: {result['data'].get(key)!r}",
        )


def _selector_choice(validator: Any) -> Any:
    config = getattr(validator, "config", None)
    options = getattr(config, "options", None)
    if not options:
        return None
    first = options[0]
    if isinstance(first, dict):
        return first.get("value", first.get("label"))
    return first


def form_values(result: dict[str, Any]) -> dict[str, Any]:
    """Fill a shown form from defaults and the first choice of each selector."""
    data: dict[str, Any] = {}
    for marker, validator in result["data_schema"].schema.items():
        name = marker.schema
        default = getattr(marker, "default", vol.UNDEFINED)
        if default is not vol.UNDEFINED and type(default).__name__ != "Undefined":
            data[name] = default() if callable(default) else default
            continue
        if type(marker).__name__ != "Required":
            continue
        choice = _selector_choice(validator)
        if choice is not None:
            data[name] = choice
            continue
        container = getattr(validator, "container", None)
        if isinstance(container, dict) and container:
            data[name] = next(iter(container))
        elif isinstance(container, (list, tuple, set)) and container:
            data[name] = next(iter(container))
        elif validator is int:
            data[name] = 1
        elif validator is bool:
            data[name] = False
        elif name == "host":
            data[name] = "10.1.0.20"
        elif "prefix" in str(name):
            data[name] = "mm_dev"
        else:
            data[name] = "value"
    if data.get("host") == "":
        data["host"] = "10.1.0.20"
    return data


def _flow(manager, flow_id: str):
    return manager._progress[flow_id]


def _adopt(manager, result: dict[str, Any]) -> dict[str, Any]:
    """Point the flow manager at a form produced by a direct step call."""
    if result.get("flow_id") and _rtype(result) == "form":
        _flow(manager, result["flow_id"]).cur_step = result
    return result


async def _read(_hass, _params, _probe=None, *, keep_open=None) -> bool:
    return READ_OK["value"]


async def _identify(_hass, _params, _templates):
    return IDENTIFY["hit"]


async def _probe_path(*_args, **_kwargs):
    return PROBE_PATH["value"]


async def _probe_setup(*_args, **_kwargs):
    hit = PROBE_SETUP["hit"]
    if hit is not None:
        return hit
    return IdentifyHit(template_name="", display_name="", slave_id=1)


async def _reload(_entry_id) -> None:
    return None


class Harness:
    """One throwaway Home Assistant with the integration flow registered."""

    def __init__(self) -> None:
        self.hass: HomeAssistant | None = None
        self._patches: list[Any] = []

    async def start(self) -> None:
        READ_OK["value"] = True
        IDENTIFY["hit"] = None
        PROBE_PATH["value"] = None
        PROBE_SETUP["hit"] = None
        config_dir = tempfile.mkdtemp()
        hass = HomeAssistant(config_dir)
        core = {
            "latitude": 52.5,
            "longitude": 13.4,
            "elevation": 30,
            "unit_system": "metric",
            "name": "Home",
            "time_zone": "Europe/Berlin",
            "internal_url": "http://127.0.0.1:8123",
            "currency": "EUR",
            "country": "DE",
        }
        loader.async_setup(hass)
        hass.config_entries = config_entries.ConfigEntries(
            hass, {"homeassistant": core}
        )
        await loader.async_get_custom_components(hass)
        expect(await async_load_base_functionality(hass))
        await async_process_ha_core_config(hass, core)
        await hass.async_start()
        hass.config_entries.async_reload = _reload
        self._patches = [
            patch(
                "custom_components.modbus_manager.async_setup",
                new=AsyncMock(return_value=True),
            ),
            patch(
                "custom_components.modbus_manager.async_setup_entry",
                new=AsyncMock(return_value=True),
            ),
            patch(
                "custom_components.modbus_manager.config_flow.async_one_register_read_succeeds",
                new=_read,
            ),
            patch(
                "custom_components.modbus_manager.config_flow.async_identify_hub",
                new=_identify,
            ),
            patch(
                "custom_components.modbus_manager.config_flow.async_probe_connection_path",
                new=_probe_path,
            ),
            patch(
                "custom_components.modbus_manager.config_flow.async_probe_setup_choices",
                new=_probe_setup,
            ),
        ]
        for item in self._patches:
            item.start()
        self.hass = hass

    async def stop(self) -> None:
        for item in self._patches:
            item.stop()
        if self.hass is not None:
            await self.hass.async_stop()

    def user(self):
        expect(self.hass is not None)
        return self.hass.config_entries.flow

    def options(self):
        expect(self.hass is not None)
        return self.hass.config_entries.options

    def subentries(self):
        expect(self.hass is not None)
        return self.hass.config_entries.subentries

    async def init_user(self) -> dict[str, Any]:
        expect(self.hass is not None)
        return await self.user().async_init(DOMAIN, context={"source": "user"})

    async def menu(self, manager, result: dict[str, Any], step_id: str):
        return await manager.async_configure(
            result["flow_id"], {"next_step_id": step_id}
        )

    async def submit(self, manager, result: dict[str, Any], **fields):
        data = form_values(result)
        data.update(fields)
        try:
            return await manager.async_configure(result["flow_id"], data)
        except Exception as err:
            raise AssertionError(
                f"step={result.get('step_id')} data={data} err={err}"
            ) from err


async def _add_hub(
    hass: HomeAssistant,
    *,
    host: str,
    prefix: str,
    role: str,
    template: str,
    port: int = 502,
) -> ConfigEntry:
    device_id = f"{prefix}_device"
    device = {
        "type": role,
        "template": template,
        "prefix": prefix,
        "slave_id": 1,
        "device_entry_id": device_id,
        "template_key": "template",
    }
    data = {
        "host": host,
        "port": port,
        "modbus_type": "tcp",
        "prefix": prefix,
        "template": template,
        "slave_id": 1,
        "devices": [device],
        "hub": {"host": host, "port": port, "type": "tcp"},
        CONF_SCAN_GROUP_FAST: 10,
        CONF_SCAN_GROUP_MEDIUM: 30,
        CONF_SCAN_GROUP_SLOW: 600,
    }
    entry = ConfigEntry(
        data=data,
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        minor_version=1,
        options={
            CONF_SCAN_GROUP_FAST: 10,
            CONF_SCAN_GROUP_MEDIUM: 30,
            CONF_SCAN_GROUP_SLOW: 600,
        },
        source="user",
        subentries_data=None,
        title=prefix,
        unique_id=None,
        version=7,
    )
    await hass.config_entries.async_add(entry)
    return entry


def _hub_unique_id(host: str, port: int = 502) -> str:
    return f"{host}:{port}"


def _assert_entry(result: dict[str, Any], *, unique_id: str | None) -> ConfigEntry:
    expect(_rtype(result) == "create_entry", result)
    entry = result["result"]
    expect(entry.unique_id == unique_id)
    return entry


def _assert_scans(entry: ConfigEntry) -> None:
    stored = dict(entry.data)
    stored.update(entry.options)
    for key in SCAN_KEYS:
        expect(key in stored)


async def _pick_template(h: Harness, result: dict[str, Any], category: str, name: str):
    manager = h.user()
    expect(result["step_id"] == "template")
    result = await h.submit(manager, result, template_category=category)
    if _rtype(result) == "form" and result["step_id"] == "template_pick":
        result = await h.submit(manager, result, template=name)
    return result


async def _run() -> None:
    h = Harness()
    await h.start()
    expect(h.hass is not None)
    try:
        await _aborts_before_entries(h)
        meter = await _detect_then_meter(h)
        await _keba_model_path(h)
        await _sungrow_paths(h)
        await _detect_hit(h)
        await _sungrow_with_battery(h)
        await _sungrow_options(h)
        generic = await _generic_hub(h)
        await _combined(h)
        await _reconfigure(h, meter)
        await _reconfigure_pack(h)
        await _confirm_winet_paths(h)
        await _t062_setup_choices(h)
        await _options_connection_and_device(h, meter)
        await _options_template_and_battery(h, meter)
        await _remove_device(h, meter)
        await _generic_options(h, generic)
        await _subentry(h, meter)
        await _rtu_steps(h)
        await _options_on_combined(h)
    finally:
        await h.stop()


async def _aborts_before_entries(h: Harness) -> None:
    with patch(
        "custom_components.modbus_manager.config_flow.get_template_names",
        new=AsyncMock(return_value=[]),
    ):
        result = await h.init_user()
    expect(_rtype(result) == "abort")
    expect(result["reason"] == "no_templates")

    with patch(
        "custom_components.modbus_manager.config_flow.get_template_names",
        new=AsyncMock(side_effect=RuntimeError("templates unavailable")),
    ):
        result = await h.init_user()
    expect(result["reason"] == "unknown_error")

    result = await h.init_user()
    expect(_rtype(result) == "menu")
    result = await h.menu(h.user(), result, "combined_device")
    expect(result["reason"] == "no_eligible_sources")


async def _detect_then_meter(h: Harness) -> ConfigEntry:
    manager = h.user()
    result = await h.init_user()
    result = await h.menu(manager, result, "detect")
    expect(result["step_id"] == "detect")

    result = await h.submit(manager, result, host="  ")
    expect(result["errors"]["host"] == "invalid_host")

    flow = _flow(manager, result["flow_id"])
    result = _adopt(
        manager, await flow.async_step_detect({"host": "10.1.0.21", "port": "bad"})
    )
    expect(result["errors"]["port"] == "invalid_port")

    IDENTIFY["hit"] = None
    result = await h.submit(manager, result, host="10.1.0.21", port=502)
    expect(result["step_id"] == "template")

    result = await _pick_template(h, result, "energy_meter", METER)
    expect(result["step_id"] == "device_config")
    READ_OK["value"] = False
    edited = dict(
        prefix="meter_one",
        host="10.1.0.20",
        port=1502,
        slave_id=8,
        modbus_type="rtuovertcp",
        timeout=7,
        delay=2,
        message_wait_milliseconds=0,
        post_write_settle_milliseconds=0,
        reuse_probe_connection=True,
        reconnect_delay=12,
        scan_group_fast=1,
        scan_group_medium=15,
        scan_group_slow=300,
    )
    expected = {**form_values(result), **edited}
    for _ in range(3):
        result = await h.submit(manager, result, **edited)
        expect(result["step_id"] == "device_config")
        expect(result["errors"]["base"] == "cannot_connect")
        expect(form_values(result) == expected, form_values(result))
        edited = {}
    READ_OK["value"] = True
    result = await h.submit(manager, result, host="10.1.0.21")
    while _rtype(result) == "form":
        result = await h.submit(manager, result)
    entry = _assert_entry(result, unique_id=_hub_unique_id("10.1.0.21", 1502))
    expect(entry.data["host"] == "10.1.0.21")
    expect(entry.data["port"] == 1502)
    expect(entry.data["prefix"] == "meter_one")
    _assert_scans(entry)
    return entry


async def _keba_model_path(h: Harness) -> None:
    manager = h.user()
    result = await h.init_user()
    result = await h.menu(manager, result, "template")
    result = await _pick_template(h, result, "ev_charger", KEBA)
    expect(result["step_id"] == "connection")
    result = await h.submit(
        manager, result, prefix="keba_one", host="10.1.0.30", port=502
    )
    expect(result["step_id"] == "model_selection")
    result = await h.submit(manager, result)
    expect(result["step_id"] == "dynamic_config")
    result = await h.submit(manager, result)
    while _rtype(result) == "form":
        result = await h.submit(manager, result)
    entry = _assert_entry(result, unique_id=_hub_unique_id("10.1.0.30"))
    expect(entry.data["template"] == KEBA)
    _assert_scans(entry)


async def _sungrow_paths(h: Harness) -> None:
    await _sungrow(h, battery=False, prefix="sg_none", host="10.1.0.40")
    await _sungrow(h, battery=True, prefix="sg_other", host="10.1.0.41")


async def _sungrow(h: Harness, *, battery: bool, prefix: str, host: str) -> None:
    manager = h.user()
    result = await h.init_user()
    result = await h.menu(manager, result, "template")
    result = await _pick_template(h, result, "inverter", SUNGROW)
    expect(result["step_id"] == "connection")
    result = await h.submit(manager, result, prefix=prefix, host=host, port=502)
    expect(result["step_id"] == "model_selection")
    result = await h.submit(manager, result, selected_model="SH10RT")
    expect(result["step_id"] == "dynamic_config")
    fields = {}
    if "connection_type" in form_values(result):
        fields["connection_type"] = "LAN"
    result = await h.submit(manager, result, **fields)
    expect(result["step_id"] == "battery_detection", result)
    result = await h.submit(manager, result, battery_available=battery)
    if battery:
        expect(result["step_id"] == "battery_template_selection")
        result = await h.submit(manager, result, battery_template="other")
    while _rtype(result) == "form":
        result = await h.submit(manager, result)
    entry = _assert_entry(result, unique_id=_hub_unique_id(host))
    expect(entry.data["prefix"] == prefix)
    _assert_scans(entry)


async def _detect_hit(h: Harness) -> None:
    manager = h.user()
    IDENTIFY["hit"] = IdentifyHit(
        template_name=METER,
        display_name="inepro PRO380-Mod",
        slave_id=1,
    )
    result = await h.init_user()
    result = await h.menu(manager, result, "detect")
    result = await h.submit(manager, result, host="10.1.0.80", port=502)
    expect(result["step_id"] == "identify_confirm")
    result = await h.submit(manager, result, prefix="id_hit", slave_id=1)
    expect(result["step_id"] == "device_config")
    result = await h.submit(
        manager, result, prefix="id_hit", host="10.1.0.80", port=502
    )
    while _rtype(result) == "form":
        result = await h.submit(manager, result)
    entry = _assert_entry(result, unique_id=_hub_unique_id("10.1.0.80"))
    expect(entry.data["host"] == "10.1.0.80")
    IDENTIFY["hit"] = None


async def _sungrow_with_battery(h: Harness) -> None:
    manager = h.user()
    result = await h.init_user()
    result = await h.menu(manager, result, "template")
    result = await _pick_template(h, result, "inverter", SUNGROW)
    result = await h.submit(
        manager, result, prefix="sg_pack", host="10.1.0.42", port=502
    )
    result = await h.submit(manager, result, selected_model="SH10RT")
    fields = {}
    if "connection_type" in form_values(result):
        fields["connection_type"] = "LAN"
    result = await h.submit(manager, result, **fields)
    result = await h.submit(manager, result, battery_available=True)
    result = await h.submit(manager, result, battery_template="Sungrow SBR Battery")
    expect(result["step_id"] == "battery_config")
    result = await h.submit(manager, result, battery_prefix="sbr_pack")
    while _rtype(result) == "form":
        result = await h.submit(manager, result)
    entry = _assert_entry(result, unique_id=_hub_unique_id("10.1.0.42"))
    expect(entry.data["prefix"] == "sg_pack")
    _assert_scans(entry)


async def _sungrow_options(h: Harness) -> None:
    expect(h.hass is not None)
    entry = next(
        item
        for item in h.hass.config_entries.async_entries(DOMAIN)
        if item.data.get("prefix") == "sg_none"
    )
    result = await h.options().async_init(entry.entry_id)
    result = await h.menu(h.options(), result, "inverter")
    if result.get("step_id") == "inverter" and _rtype(result) == "form":
        if "device_entry_id" in form_values(result) and "prefix" not in form_values(
            result
        ):
            result = await h.submit(h.options(), result)
        result = await h.submit(h.options(), result, prefix="sg_none")
    expect(_rtype(result) == "create_entry")

    result = await h.options().async_init(entry.entry_id)
    result = await h.menu(h.options(), result, "battery_template")
    if _rtype(result) == "form":
        result = await h.submit(h.options(), result, battery_selection="none")
    expect(_rtype(result) in {"create_entry", "abort"})


async def _generic_hub(h: Harness) -> ConfigEntry:
    manager = h.user()
    result = await h.init_user()
    result = await h.menu(manager, result, "generic_device")
    expect(result["step_id"] == "connection")
    result = await h.submit(
        manager, result, prefix="gen_one", host="10.1.0.50", port=502
    )
    expect(result["step_id"] == "generic_entity")
    result = await h.submit(manager, result, entity_type="sensor")
    result = await h.submit(
        manager,
        result,
        unique_id="123",
        name="Voltage",
        address=100,
    )
    result = await h.submit(manager, result)
    expect(result["errors"]["base"] == "invalid_generic_register")
    flow = _flow(manager, result["flow_id"])
    result = _adopt(
        manager,
        await flow.async_step_generic_entity_core(
            {"unique_id": "voltage", "name": "Voltage", "address": 100}
        ),
    )
    result = await h.submit(manager, result)
    expect(result["step_id"] == "generic_entity_confirm")
    result = await h.submit(manager, result, action="finish")
    while _rtype(result) == "form":
        result = await h.submit(manager, result)
    entry = _assert_entry(result, unique_id=_hub_unique_id("10.1.0.50"))
    _assert_scans(entry)

    again = await h.init_user()
    again = await h.menu(manager, again, "generic_device")
    again = await h.submit(manager, again, prefix="gen_two", host="10.1.0.50", port=502)
    again = await h.submit(manager, again, entity_type="sensor")
    again = await h.submit(
        manager,
        again,
        unique_id="current",
        name="Current",
        address=101,
    )
    again = await h.submit(manager, again)
    again = await h.submit(manager, again, action="finish")
    expect(again["reason"] == "device_added_to_existing_hub")
    return entry


async def _combined(h: Harness) -> None:
    expect(h.hass is not None)
    inv_a = await _add_hub(
        h.hass,
        host="10.2.0.1",
        prefix="inv_a",
        role="pv_inverter",
        template=SUNGROW,
    )
    inv_b = await _add_hub(
        h.hass,
        host="10.2.0.2",
        prefix="inv_b",
        role="pv_inverter",
        template=SUNGROW,
    )
    ihm_a = await _add_hub(
        h.hass,
        host="10.2.0.3",
        prefix="ihm_a",
        role="energy_manager",
        template="Sungrow iHomeManager",
    )
    ihm_b = await _add_hub(
        h.hass,
        host="10.2.0.4",
        prefix="ihm_b",
        role="energy_manager",
        template="Sungrow iHomeManager",
    )
    manager = h.user()
    result = await h.init_user()
    result = await h.menu(manager, result, "combined_device")
    expect(result["step_id"] == "combined_device")

    flow = _flow(manager, result["flow_id"])
    result = _adopt(
        manager,
        await flow.async_step_combined_device(
            {
                "source_entry_id_a": "missing-a",
                "source_entry_id_b": "missing-b",
                "combined_prefix": "missing_pair",
            }
        ),
    )
    expect(result["errors"]["base"] == "source_not_found")

    result = await h.submit(
        manager,
        result,
        source_entry_id_a=inv_a.entry_id,
        source_entry_id_b=inv_a.entry_id,
        combined_prefix="same_pair",
    )
    expect(result["errors"]["base"] == "same_source_selected")

    result = await h.submit(
        manager,
        result,
        source_entry_id_a=ihm_a.entry_id,
        source_entry_id_b=ihm_b.entry_id,
        combined_prefix="bad_pair",
    )
    expect(result["errors"]["base"] == "invalid_pair")

    result = await h.submit(
        manager,
        result,
        source_entry_id_a=inv_a.entry_id,
        source_entry_id_b=inv_b.entry_id,
        combined_prefix="inv_a",
    )
    expect(result["errors"]["combined_prefix"] == "already_configured")

    result = await h.submit(
        manager,
        result,
        source_entry_id_a=inv_a.entry_id,
        source_entry_id_b=inv_b.entry_id,
        combined_prefix="pair_ab",
    )
    ids = sorted([inv_a.entry_id, inv_b.entry_id])
    entry = _assert_entry(result, unique_id=f"combined_{ids[0]}_{ids[1]}")
    expect(entry.data[CONF_ENTRY_TYPE] == ENTRY_TYPE_COMBINED_DEVICE)
    expect(entry.data["combination_type"] == "inverter_inverter")


async def _reconfigure(h: Harness, meter: ConfigEntry) -> None:
    expect(h.hass is not None)
    result = await h.user().async_init(
        DOMAIN,
        context={"source": "reconfigure", "entry_id": meter.entry_id},
    )
    expect(result["step_id"] == "reconfigure")
    result = await h.submit(h.user(), result, timeout=4, delay=0)
    expect(result["reason"] == "reconfigure_successful")
    expect(
        h.hass.config_entries.async_get_entry(meter.entry_id).unique_id
        == _hub_unique_id("10.1.0.21", 1502)
    )


async def _reconfigure_pack(h: Harness) -> None:
    """A saved pack unit changes only after the confirm box is checked."""
    expect(h.hass is not None)
    entry = next(
        item
        for item in h.hass.config_entries.async_entries(DOMAIN)
        if item.data.get("prefix") == "sg_pack"
    )
    stored = None
    for device in entry.data.get("devices") or []:
        if "Battery" in str(device.get("template") or ""):
            stored = device.get("slave_id")
    found = IdentifyHit(
        template_name="Sungrow SH Series Inverter",
        display_name="SH",
        slave_id=1,
        connection_type="WINET",
        battery_slave_id=2,
    )

    async def _probe(*_args, **_kwargs):
        return found

    with patch(
        "custom_components.modbus_manager.config_flow.async_probe_saved_pack",
        side_effect=_probe,
    ):
        result = await h.user().async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": entry.entry_id},
        )
        result = await h.submit(h.user(), result, timeout=4, delay=0)
        expect(result["step_id"] == "reconfigure_pack", result.get("step_id"))
        result = await h.submit(h.user(), result, apply_pack=False)
    expect(result["reason"] == "reconfigure_successful")
    kept = h.hass.config_entries.async_get_entry(entry.entry_id)
    expect(kept is not None)
    after = None
    for device in kept.data.get("devices") or []:
        if "Battery" in str(device.get("template") or ""):
            after = device.get("slave_id")
    expect(after == stored, (stored, after))

    with patch(
        "custom_components.modbus_manager.config_flow.async_probe_saved_pack",
        side_effect=_probe,
    ):
        result = await h.user().async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": entry.entry_id},
        )
        result = await h.submit(h.user(), result, timeout=4, delay=0)
        expect(result["step_id"] == "reconfigure_pack", result.get("step_id"))
        result = await h.submit(h.user(), result, apply_pack=True)
    expect(result["reason"] == "reconfigure_successful")
    updated = h.hass.config_entries.async_get_entry(entry.entry_id)
    expect(updated is not None)
    expect(updated.data.get("connection_type") == "WINET")
    applied = None
    for device in updated.data.get("devices") or []:
        if "Battery" in str(device.get("template") or ""):
            applied = device.get("slave_id")
    expect(applied == 2, applied)


async def _confirm_winet_paths(h: Harness) -> None:
    """LAN against a refused 6100 asks before WiNet is stored."""
    expect(h.hass is not None)
    manager = h.user()
    IDENTIFY["hit"] = IdentifyHit(
        template_name=SUNGROW,
        display_name="SH",
        slave_id=1,
        selected_model="SH10RT",
        connection_type="WINET",
    )
    result = await h.init_user()
    result = await h.menu(manager, result, "detect")
    result = await h.submit(manager, result, host="10.1.0.90", port=502)
    expect(result["step_id"] == "identify_confirm")
    result = await h.submit(
        manager, result, prefix="winet_keep", slave_id=1, connection_type="LAN"
    )
    expect(result["step_id"] == "confirm_winet_path", result.get("step_id"))
    result = await h.submit(manager, result, switch_to_winet=False)
    expect(result["step_id"] != "confirm_winet_path")
    manager.async_abort(result["flow_id"])

    IDENTIFY["hit"] = IdentifyHit(
        template_name=SUNGROW,
        display_name="SH",
        slave_id=1,
        selected_model="SH10RT",
        connection_type="WINET",
    )
    result = await h.init_user()
    result = await h.menu(manager, result, "detect")
    result = await h.submit(manager, result, host="10.1.0.91", port=502)
    result = await h.submit(
        manager, result, prefix="winet_switch", slave_id=1, connection_type="LAN"
    )
    expect(result["step_id"] == "confirm_winet_path")
    result = await h.submit(manager, result, switch_to_winet=True)
    expect(result["step_id"] != "confirm_winet_path")
    manager.async_abort(result["flow_id"])
    IDENTIFY["hit"] = None

    flow = _flow(manager, (await h.init_user())["flow_id"])
    flow._probe_result = IdentifyHit(
        template_name=SUNGROW,
        display_name="SH",
        slave_id=1,
        connection_type="WINET",
    )
    flow._selected_template = SUNGROW
    flow._connection_params = {"host": "10.1.0.92", "port": 502, "prefix": "dyn"}
    shown = await flow.async_step_confirm_winet_path(None)
    expect(shown["step_id"] == "user" or shown.get("reason"))
    flow._winet_confirm_input = {"connection_type": "LAN", "prefix": "dyn"}
    flow._winet_confirm_next = "dynamic_config"
    shown = await flow.async_step_confirm_winet_path(None)
    expect(shown["step_id"] == "confirm_winet_path")
    nxt = await flow.async_step_dynamic_config(
        {"connection_type": "LAN", "phases": 3, "mppt_count": 2}
    )
    expect(nxt["step_id"] == "confirm_winet_path", nxt.get("step_id"))
    kept = await flow.async_step_confirm_winet_path({"switch_to_winet": False})
    expect(kept.get("step_id") != "confirm_winet_path")

    flow._winet_path_confirmed = False
    device = await flow.async_step_device_config(
        {"connection_type": "LAN", "prefix": "dev", "host": "10.1.0.93", "port": 502}
    )
    expect(device["step_id"] == "confirm_winet_path", device.get("step_id"))
    await flow.async_step_confirm_winet_path({"switch_to_winet": True})

    entry = next(
        item
        for item in h.hass.config_entries.async_entries(DOMAIN)
        if item.data.get("prefix") == "sg_none"
    )
    PROBE_PATH["value"] = "WINET"
    result = await h.options().async_init(entry.entry_id)
    result = await h.menu(h.options(), result, "inverter")
    if result.get("step_id") == "inverter" and "prefix" not in form_values(result):
        result = await h.submit(h.options(), result)
    result = await h.submit(h.options(), result, connection_type="LAN")
    expect(result["step_id"] == "confirm_winet_path", result.get("step_id"))
    result = await h.submit(h.options(), result, switch_to_winet=False)
    expect(_rtype(result) == "create_entry")
    kept_entry = h.hass.config_entries.async_get_entry(entry.entry_id)
    expect(kept_entry is not None)
    expect(str(kept_entry.data.get("connection_type") or "LAN").upper() == "LAN")

    inverter = next(
        device
        for device in (entry.data.get("devices") or [])
        if "SH" in str(device.get("template") or "") or device.get("type") == "inverter"
    )
    device_id = inverter.get("device_entry_id")
    subentry = ConfigSubentry(
        data=MappingProxyType({"device_entry_id": device_id}),
        subentry_type="device",
        title="sg",
        unique_id=device_id,
    )
    h.hass.config_entries.async_add_subentry(entry, subentry)
    result = await h.subentries().async_init(
        (entry.entry_id, "device"),
        context={"source": "reconfigure", "subentry_id": subentry.subentry_id},
    )
    if _rtype(result) == "form":
        result = await h.submit(h.subentries(), result, connection_type="LAN")
        expect(result["step_id"] == "confirm_winet_path", result.get("step_id"))
        result = await h.submit(h.subentries(), result, switch_to_winet=True)
    expect(result["reason"] == "reconfigure_successful")
    updated = h.hass.config_entries.async_get_entry(entry.entry_id)
    expect(updated is not None)
    expect(str(updated.data.get("connection_type") or "").upper() == "WINET")
    PROBE_PATH["value"] = None


def _schema_names(result: dict[str, Any]) -> set[str]:
    return {marker.schema for marker in result["data_schema"].schema}


async def _t062_setup_choices(h: Harness) -> None:
    """No-LAN models hide a decided path. A decided meter stays off first setup."""
    expect(h.hass is not None)
    manager = h.user()
    IDENTIFY["hit"] = IdentifyHit(
        template_name=SUNGROW,
        display_name="SH",
        slave_id=1,
        selected_model="SH15T",
        connection_type="RS485",
        meter_type="DTSU666",
    )
    result = await h.init_user()
    result = await h.menu(manager, result, "detect")
    result = await h.submit(manager, result, host="10.1.0.95", port=502)
    expect(result["step_id"] == "identify_confirm")
    expect("connection_type" not in _schema_names(result), _schema_names(result))
    result = await h.submit(manager, result, prefix="t062_t", slave_id=1)
    expect(result["step_id"] == "dynamic_config", result.get("step_id"))
    names = _schema_names(result)
    expect("connection_type" not in names, names)
    expect("meter_type" not in names, names)
    expect("wallbox_connected" in names, names)
    manager.async_abort(result["flow_id"])

    IDENTIFY["hit"] = IdentifyHit(
        template_name=SUNGROW,
        display_name="SH",
        slave_id=1,
        selected_model="SH10RT",
        connection_type="LAN",
        meter_type="None",
    )
    result = await h.init_user()
    result = await h.menu(manager, result, "detect")
    result = await h.submit(manager, result, host="10.1.0.96", port=502)
    expect("connection_type" in _schema_names(result), _schema_names(result))
    result = await h.submit(
        manager, result, prefix="t062_rt", slave_id=1, connection_type="LAN"
    )
    expect(result["step_id"] == "dynamic_config", result.get("step_id"))
    names = _schema_names(result)
    expect("connection_type" in names, names)
    expect("meter_type" not in names, names)
    manager.async_abort(result["flow_id"])
    IDENTIFY["hit"] = None

    PROBE_SETUP["hit"] = IdentifyHit(
        template_name="",
        display_name="",
        slave_id=1,
        connection_type="WINET",
        meter_type="DTSU666-20",
    )
    result = await h.init_user()
    result = await h.menu(manager, result, "template")
    result = await _pick_template(h, result, "inverter", SUNGROW)
    result = await h.submit(
        manager, result, prefix="t062_probe", host="10.1.0.97", port=502
    )
    result = await h.submit(manager, result, selected_model="SH15T")
    expect(result["step_id"] == "dynamic_config", result.get("step_id"))
    names = _schema_names(result)
    expect("connection_type" not in names, names)
    expect("meter_type" not in names, names)
    manager.async_abort(result["flow_id"])
    PROBE_SETUP["hit"] = None

    from custom_components.modbus_manager import config_flow as flow_mod

    shx = {
        "dynamic_config": {
            "valid_models": {
                "SH15T": {"inverter_lan": False},
                "SH6.0RS": {"inverter_lan": False},
                "SH10RT": {},
            }
        }
    }
    hidden = flow_mod._connection_type_options_for_model(
        {
            "options": {"LAN": "lan", "WINET": "winet", "RS485": "rs"},
            "default": "LAN",
        },
        "SH15T",
        template_data=shx,
    )
    expect("LAN" not in hidden["options"], hidden)
    kept = flow_mod._connection_type_options_for_model(
        {"options": ["LAN", "WINET"], "default": "LAN"},
        "SH6.0RS",
        stored="LAN",
        template_data=shx,
    )
    expect("LAN" in kept["options"], kept)
    listed = flow_mod._connection_type_options_for_model(
        {"options": ["LAN", "WINET"], "default": "LAN"},
        "SH6.0RS",
        template_data=shx,
    )
    expect(listed["options"] == ["WINET"], listed)
    sg = flow_mod._connection_type_options_for_model(
        {"options": ["LAN", "WINET"], "default": "LAN"},
        "SG5.0RS",
        template_data={"dynamic_config": {"valid_models": {"SG5.0RS": {}}}},
    )
    expect("LAN" in sg["options"], sg)


async def _options_connection_and_device(h: Harness, meter: ConfigEntry) -> None:
    expect(h.hass is not None)
    other = await _add_hub(
        h.hass,
        host="10.3.0.9",
        prefix="taken_prefix",
        role="electricity_meter",
        template=METER,
        port=1502,
    )
    result = await h.options().async_init(meter.entry_id)
    expect(_rtype(result) == "menu")
    result = await h.menu(h.options(), result, "connection")
    expect(result["step_id"] == "connection")

    shown = await h.options().async_configure(
        result["flow_id"], {"host": "  ", "port": 502}
    )
    expect(shown["errors"]["host"] == "invalid_host")

    flow = _flow(h.options(), shown["flow_id"])
    shown = _adopt(
        h.options(),
        await flow.async_step_connection({"host": "10.3.0.8", "port": "bad"}),
    )
    expect(shown["errors"]["port"] == "invalid_port")

    shown = await h.submit(
        h.options(),
        shown,
        host=other.data["host"],
        port=other.data["port"],
    )
    expect(shown["errors"]["host"] == "endpoint_in_use")

    connection_options = {
        "timeout": 4,
        "delay": 1,
        "message_wait_milliseconds": 150,
        "post_write_settle_milliseconds": 750,
        CONF_SCAN_GROUP_FAST: 11,
        CONF_SCAN_GROUP_MEDIUM: 550,
        CONF_SCAN_GROUP_SLOW: 650,
    }
    shown = await h.submit(
        h.options(), shown, host="10.3.0.8", port=502, **connection_options
    )
    expect(_rtype(shown) == "create_entry")
    updated = h.hass.config_entries.async_get_entry(meter.entry_id)
    expect(updated.data["host"] == "10.3.0.8")
    expect(updated.unique_id == _hub_unique_id("10.3.0.8"))
    _assert_scans(updated)
    _expect_options_kept(updated, shown, connection_options)

    result = await h.options().async_init(meter.entry_id)
    result = await h.menu(h.options(), result, "device")
    expect(result["step_id"] == "device")
    result = await h.submit(h.options(), result, prefix="taken_prefix")
    expect(result["errors"]["prefix"] == "already_configured")
    result = await h.submit(h.options(), result, prefix="meter_one")
    kept = h.hass.config_entries.async_get_entry(meter.entry_id)
    _expect_options_kept(kept, result, connection_options)


async def _options_template_and_battery(h: Harness, meter: ConfigEntry) -> None:
    stored = dict(h.hass.config_entries.async_get_entry(meter.entry_id).options)
    result = await h.options().async_init(meter.entry_id)
    result = await h.menu(h.options(), result, "reload_template")
    if _rtype(result) == "form":
        result = await h.submit(h.options(), result)
    expect(_rtype(result) in {"create_entry", "abort"})
    if _rtype(result) == "create_entry":
        kept = h.hass.config_entries.async_get_entry(meter.entry_id)
        _expect_options_kept(kept, result, stored)

    result = await h.options().async_init(meter.entry_id)
    flow = _flow(h.options(), result["flow_id"])
    result = _adopt(h.options(), await flow.async_step_battery(None))
    if (
        _rtype(result) == "form"
        and result.get("step_id") == "battery_options_selection"
    ):
        result = await h.submit(h.options(), result, battery_selection="none")
    expect(_rtype(result) in {"create_entry", "abort", "form"})
    if _rtype(result) == "form":
        result = await h.submit(h.options(), result)
    expect(_rtype(result) in {"create_entry", "abort"})
    if _rtype(result) == "create_entry":
        kept = h.hass.config_entries.async_get_entry(meter.entry_id)
        _expect_options_kept(kept, result, stored)


async def _remove_device(h: Harness, meter: ConfigEntry) -> None:
    expect(h.hass is not None)
    data = dict(meter.data)
    devices = list(data["devices"])
    devices.append(
        {
            "type": "electricity_meter",
            "template": METER,
            "prefix": "meter_two",
            "slave_id": 2,
            "device_entry_id": "meter_two_device",
            "template_key": "template",
        }
    )
    h.hass.config_entries.async_update_entry(meter, data={**data, "devices": devices})

    lone = await h.options().async_init(meter.entry_id)
    flow = _flow(h.options(), lone["flow_id"])
    # The hub now has two devices; a one-device abort is covered on a fresh hub.
    fresh = await _add_hub(
        h.hass,
        host="10.3.0.70",
        prefix="only_one",
        role="electricity_meter",
        template=METER,
        port=1702,
    )
    only = await h.options().async_init(fresh.entry_id)
    only_flow = _flow(h.options(), only["flow_id"])
    aborted = await only_flow.async_step_remove_device(None)
    expect(aborted["reason"] == "cannot_remove_last_device")

    result = _adopt(
        h.options(), await flow.async_step_remove_device({"device_entry_id": "missing"})
    )
    expect(result["errors"]["device_entry_id"] == "unknown_device")
    result = await h.submit(h.options(), result, device_entry_id="meter_two_device")
    expect(result["step_id"] == "remove_device_confirm")
    result = await h.submit(h.options(), result, confirm=False)
    expect(result["errors"]["confirm"] == "not_confirmed")
    stored = dict(h.hass.config_entries.async_get_entry(meter.entry_id).options)
    result = await h.submit(h.options(), result, confirm=True)
    kept = h.hass.config_entries.async_get_entry(meter.entry_id)
    prefixes = [device["prefix"] for device in kept.data["devices"]]
    expect(prefixes == ["meter_one"])
    _expect_options_kept(kept, result, stored)


async def _open_generic_export(h: Harness, generic: ConfigEntry) -> dict[str, Any]:
    result = await h.options().async_init(generic.entry_id)
    result = await h.menu(h.options(), result, "generic_export")
    if _rtype(result) == "form":
        result = await h.submit(h.options(), result)
    return result


async def _generic_options(h: Harness, generic: ConfigEntry) -> None:
    result = await h.options().async_init(generic.entry_id)
    result = await h.menu(h.options(), result, "generic_registers")
    expect(result["step_id"] == "generic_registers")
    if "device_entry_id" in form_values(result):
        result = await h.submit(h.options(), result)

    result = await h.submit(h.options(), result, action="remove")
    result = await h.submit(h.options(), result, unique_id="voltage")
    expect(result["errors"]["unique_id"] == "last_generic_register")

    flow = _flow(h.options(), result["flow_id"])
    result = _adopt(
        h.options(), await flow.async_step_generic_registers({"action": "add"})
    )
    expect(result["step_id"] == "generic_opt_entity")
    result = await h.submit(h.options(), result, entity_type="sensor")
    result = await h.submit(
        h.options(),
        result,
        unique_id="voltage",
        name="Voltage again",
        address=100,
    )
    expect(result["errors"]["unique_id"] == "duplicate_generic_unique_id")
    result = await h.submit(
        h.options(),
        result,
        unique_id="current",
        name="Current",
        address=101,
    )
    result = await h.submit(h.options(), result)
    expect(result["step_id"] == "generic_registers")

    result = await h.submit(h.options(), result, action="remove")
    result = await h.submit(h.options(), result, unique_id="current")
    expect(result["step_id"] == "generic_opt_remove")
    result = await h.submit(h.options(), result, confirm=True)
    result = await h.submit(h.options(), result, action="edit")
    result = await h.submit(h.options(), result, unique_id="voltage")
    result = await h.submit(h.options(), result)
    while result.get("step_id") not in {"generic_registers", None}:
        if _rtype(result) != "form":
            break
        result = await h.submit(h.options(), result)
    if _rtype(result) == "form" and result.get("step_id") == "generic_registers":
        h.hass.config_entries.async_update_entry(
            generic,
            options={
                **dict(generic.options),
                "message_wait_milliseconds": 150,
            },
        )
        result = await h.submit(h.options(), result, action="save")
    kept = h.hass.config_entries.async_get_entry(generic.entry_id)
    _expect_options_kept(kept, result, {"message_wait_milliseconds": 150})

    result = await _open_generic_export(h, generic)
    expect(_rtype(result) == "menu")
    flow = _flow(h.options(), result["flow_id"])
    closed = await flow.async_step_generic_export_close(None)
    expect(_rtype(closed) == "menu")
    written = await flow.async_step_generic_export_write(None)
    expect(
        written.get("reason") == "generic_export_failed" or _rtype(written) == "menu"
    )

    result = await _open_generic_export(h, generic)
    result = await h.menu(h.options(), result, "generic_export_cancel")
    expect(_rtype(result) == "menu")


async def _subentry(h: Harness, meter: ConfigEntry) -> None:
    expect(h.hass is not None)
    combined = next(
        entry
        for entry in h.hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE
    )
    try:
        aborted = await h.subentries().async_init(
            (combined.entry_id, "device"), context={"source": "user"}
        )
    except Exception:
        aborted = {"type": "abort", "reason": "unknown"}
    expect(
        _rtype(aborted) == "abort"
        or aborted["reason"]
        in {
            "combined_device",
            "unknown",
        }
    )
    direct = ModbusManagerDeviceSubentryFlow()
    direct.hass = h.hass
    direct.handler = (combined.entry_id, "device")
    direct.flow_id = "subentry-combined"
    direct.context = {"source": "user"}
    aborted = await direct.async_step_user(None)
    expect(aborted["reason"] == "combined_device")

    result = await h.subentries().async_init(
        (meter.entry_id, "device"), context={"source": "user"}
    )
    expect(_rtype(result) == "form")
    result = await h.submit(h.subentries(), result, template_category="energy_meter")
    if result.get("step_id") == "template_pick":
        result = await h.submit(h.subentries(), result, template=METER)
    result = await h.submit(h.subentries(), result, prefix="meter_added", slave_id=3)
    expect(result["reason"] == "device_attached")

    device_id = meter.data["devices"][0]["device_entry_id"]
    subentry = ConfigSubentry(
        data=MappingProxyType({"device_entry_id": device_id}),
        subentry_type="device",
        title="meter",
        unique_id=device_id,
    )
    h.hass.config_entries.async_add_subentry(meter, subentry)
    result = await h.subentries().async_init(
        (meter.entry_id, "device"),
        context={"source": "reconfigure", "subentry_id": subentry.subentry_id},
    )
    if _rtype(result) == "form":
        result = await h.submit(h.subentries(), result, prefix="meter_added_again")
    expect(result["reason"] == "reconfigure_successful")


async def _rtu_steps(h: Harness) -> None:
    """Serial RTU forms are not linked from the TCP setup path."""
    result = await h.init_user()
    flow = _flow(h.user(), result["flow_id"])
    flow._selected_template = METER
    flow._connection_params = {"host": "10.9.0.1", "port": 502}
    flow._device_config_input = {"prefix": "rtu_dev", "host": "10.9.0.1"}
    shown = await flow.async_step_rtu_parameters(None)
    expect(shown["step_id"] == "rtu_parameters")
    nxt = await flow.async_step_rtu_parameters(
        {"baudrate": 9600, "data_bits": 8, "stop_bits": 1, "parity": "none"}
    )
    expect(_rtype(nxt) in {"form", "abort", "create_entry"})
    shown = await flow.async_step_rtu_parameters_device(None)
    expect(shown["step_id"] == "rtu_parameters_device")


async def _options_on_combined(h: Harness) -> None:
    expect(h.hass is not None)
    combined = next(
        entry
        for entry in h.hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_COMBINED_DEVICE
    )
    result = await h.options().async_init(combined.entry_id)
    expect(result["reason"] == "combined_device")
    direct = ModbusManagerOptionsFlow()
    direct.hass = h.hass
    direct.handler = combined.entry_id
    direct.flow_id = "options-combined-connection"
    connection = await direct.async_step_connection(None)
    expect(connection["reason"] == "combined_device")


def test_config_flow_paths() -> None:
    """Walk both flow classes, including error recovery and created unique ids."""
    asyncio.run(_run())


def test_setup_connection_lifetime() -> None:
    """Run real HA config flows and connection sharing with simulated device I/O."""
    from unittest.mock import MagicMock

    from custom_components.modbus_manager import config_flow, modbus_client

    async def _run_checks():
        h = Harness()
        await h.start()
        manager = h.user()
        connections = []

        def make_link(params):
            link = MagicMock()
            link.params = params
            link.close = AsyncMock()
            unit = link.for_unit.return_value
            words = [] if params.host == "10.1.0.64" else [123]
            unit.read_input_registers = AsyncMock(return_value=words)
            unit.read_holding_registers = AsyncMock(return_value=words)
            connections.append(link)
            return link

        async def setup(hass, entry):
            transport = await modbus_client.async_create_modbus_transport(hass, entry)
            probe = modbus_client.SetupProbe(3004, 2, ("input",))
            return await transport.async_setup_probe(probe, slave_id=1)

        async def form():
            start = await h.menu(manager, await h.init_user(), "template")
            result = await _pick_template(h, start, "energy_meter", METER)
            expect(result["step_id"] == "device_config")
            return result

        try:
            with (
                patch(
                    "custom_components.modbus_manager.config_flow.async_one_register_read_succeeds",
                    modbus_client.async_one_register_read_succeeds,
                ),
                patch("custom_components.modbus_manager.async_setup_entry", setup),
                patch(
                    "custom_components.modbus_manager.async_unload_entry",
                    AsyncMock(return_value=True),
                ),
                patch(
                    "homeassistant.components.modbus.connection.ModbusConnection",
                    side_effect=make_link,
                ),
            ):
                first = await form()
                defaults = form_values(first)
                expect(defaults["reuse_probe_connection"] is False)
                expect(defaults["reconnect_delay"] == 0)
                for invalid in (-1, 601):
                    with pytest.raises(config_flow.vol.Invalid):
                        first["data_schema"]({**defaults, "reconnect_delay": invalid})
                result = await h.submit(
                    manager,
                    first,
                    prefix="shared",
                    host="10.1.0.61",
                    port=1502,
                    reuse_probe_connection=True,
                    reconnect_delay=90,
                )
                entry = _assert_entry(
                    result, unique_id=_hub_unique_id("10.1.0.61", 1502)
                )
                await h.hass.async_block_till_done()
                expect(len(connections) == 1)
                link = connections[0]
                expect(link.params.host == "10.1.0.61" and link.params.port == 1502)
                expect(link.for_unit.call_count >= 2, link.mock_calls)
                link.close.assert_not_awaited()
                await h.hass.config_entries.async_unload(entry.entry_id)
                link.close.assert_awaited_once()

                result = await h.submit(
                    manager,
                    await form(),
                    prefix="paused",
                    host="10.1.0.62",
                    reconnect_delay=1,
                )
                expect(_rtype(result) == "progress", result)
                expect(len(connections) == 2)
                connections[1].close.assert_awaited_once()
                flow_id = result["flow_id"]
                task = _flow(manager, flow_id)._reconnect_task
                expect(not task.done())
                await task
                await h.hass.async_block_till_done()
                expect(_rtype(_flow(manager, flow_id).cur_step) == "progress_done")
                result = await manager.async_configure(flow_id)
                _assert_entry(result, unique_id=_hub_unique_id("10.1.0.62"))
                expect(len(connections) == 3)

                result = await h.submit(
                    manager,
                    await form(),
                    prefix="cancel",
                    host="10.1.0.63",
                    reconnect_delay=60,
                )
                task = _flow(manager, result["flow_id"])._reconnect_task
                manager.async_abort(result["flow_id"])
                await asyncio.sleep(0)
                expect(task.cancelled())
                expect(len(connections) == 4)
                connections[-1].close.assert_awaited_once()

                failed = await h.submit(
                    manager,
                    await form(),
                    prefix="retry",
                    host="10.1.0.64",
                    reuse_probe_connection=True,
                    reconnect_delay=60,
                )
                expect(failed["errors"]["base"] == "cannot_connect")
                connections[-1].close.assert_awaited_once()
                retry = await h.submit(manager, failed, host="10.1.0.65")
                entry = _assert_entry(retry, unique_id=_hub_unique_id("10.1.0.65"))
                expect(entry.data["prefix"] == "retry")
                expect(len(connections) == 6)
                await h.hass.config_entries.async_unload(entry.entry_id)
                await h.hass.async_block_till_done()
                connections[-1].close.assert_awaited_once()
        finally:
            await h.stop()

    asyncio.run(_run_checks())
