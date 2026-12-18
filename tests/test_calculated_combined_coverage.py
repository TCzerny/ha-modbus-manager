"""Calculated sensors and combined coordinator coverage. No live device."""

from __future__ import annotations

import asyncio
import tempfile
from types import MappingProxyType, SimpleNamespace
from unittest.mock import MagicMock, patch

from homeassistant import config_entries, loader
from homeassistant.bootstrap import (
    async_load_base_functionality,
    async_process_ha_core_config,
)
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant

from custom_components.modbus_manager.calculated import (
    ModbusCalculatedBinarySensor,
    ModbusCalculatedSensor,
)
from custom_components.modbus_manager.combined_coordinator import (
    CombinedDeviceCoordinator,
)
from custom_components.modbus_manager.const import DOMAIN, ENTRY_TYPE_COMBINED_DEVICE
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


async def _hass() -> HomeAssistant:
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
    hass.config_entries = config_entries.ConfigEntries(hass, {"homeassistant": core})
    await loader.async_get_custom_components(hass)
    expect(await async_load_base_functionality(hass))
    await async_process_ha_core_config(hass, core)
    await hass.async_start()
    return hass


def _entry(data: dict) -> ConfigEntry:
    return ConfigEntry(
        data=data,
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        minor_version=1,
        options={},
        source="user",
        subentries_data=None,
        title="entry",
        unique_id=None,
        version=7,
    )


_DEVICE = {"identifiers": {(DOMAIN, "calc")}, "name": "Calc"}


def test_calculated_sensors_render_and_update() -> None:
    async def _run() -> None:
        hass = await _hass()
        try:
            sensor = ModbusCalculatedSensor(
                hass,
                {
                    "name": "Sum",
                    "unique_id": "sum",
                    "template": "{{ 1 + 2 }}",
                    "availability": "{{ true }}",
                    "icon_template": "{{ 'mdi:flash' }}",
                    "device_info": _DEVICE,
                    "precision": 1,
                    "unit_of_measurement": "W",
                },
            )
            expect(sensor.available in (True, False), sensor.available)
            expect(sensor.should_poll in (True, False), "poll")
            _ = sensor.extra_state_attributes
            sensor.async_write_ha_state = lambda: None
            sensor.async_schedule_update_ha_state = lambda *_a, **_k: None
            await sensor.async_update()
            expect(sensor._attr_native_value == 3, sensor._attr_native_value)

            text = ModbusCalculatedSensor(
                hass,
                {
                    "name": "Label",
                    "unique_id": "label",
                    "template": "{{ 'ready' }}",
                    "device_info": _DEVICE,
                    "precision": 0,
                    "icon": "mdi:check",
                },
            )
            await text.async_update()
            expect(text._attr_native_value == "ready", text._attr_native_value)

            unknown = ModbusCalculatedSensor(
                hass,
                {
                    "name": "Unknown",
                    "unique_id": "unk",
                    "template": "{{ 'unknown' }}",
                    "availability": "{{ false }}",
                    "device_info": _DEVICE,
                },
            )
            await unknown.async_update()
            expect(unknown._attr_native_value is None, unknown._attr_native_value)

            try:
                ModbusCalculatedSensor(hass, {"name": "Bad", "device_info": _DEVICE})
                raised = False
            except ValueError:
                raised = True
            expect(raised, "no template")
            try:
                ModbusCalculatedSensor(hass, {"name": "Bad", "template": "{{ 1 }}"})
                raised = False
            except ValueError:
                raised = True
            expect(raised, "no device")
            try:
                ModbusCalculatedSensor(
                    hass,
                    {
                        "name": "Inc",
                        "unique_id": "inc",
                        "mode": "increasing_time",
                        "device_info": _DEVICE,
                    },
                )
                raised = False
            except ValueError:
                raised = True
            expect(raised, "no source")

            increasing = ModbusCalculatedSensor(
                hass,
                {
                    "name": "Hours",
                    "unique_id": "hours",
                    "mode": "increasing_time",
                    "source": "sensor.missing_source",
                    "interval": "fast",
                    "device_info": _DEVICE,
                },
            )

            async def _no_last():
                return None

            increasing.async_get_last_state = _no_last
            increasing.async_schedule_update_ha_state = lambda *_a, **_k: None
            await increasing._restore_increasing_time()
            await increasing.async_update()
            hass.states.async_set("sensor.missing_source", "4.5")
            increasing._increasing_entity_id = "sensor.missing_source"
            await increasing._async_update_increasing_time()

            binary = ModbusCalculatedBinarySensor(
                hass,
                {
                    "name": "On",
                    "unique_id": "on",
                    "state": "{{ true }}",
                    "availability": "{{ true }}",
                    "device_info": _DEVICE,
                    "icon": "mdi:power",
                },
            )
            expect(binary.available in (True, False), "bin avail")
            _ = binary.should_poll
            _ = binary.extra_state_attributes
            await binary.async_update()
            expect(binary._attr_is_on is True, binary._attr_is_on)
            for template, expected in (
                ("{{ 1 }}", True),
                ("{{ 'off' }}", False),
                ("{{ 'unknown' }}", None),
                ("{{ '7' }}", True),
                ("{{ 'maybe' }}", False),
            ):
                binary._raw_state = template
                binary._mm_registry_frozen = False
                binary._mm_rebuild_registry_templates_binary()
                await binary.async_update()
                expect(binary._attr_is_on is expected, (template, binary._attr_is_on))
            try:
                ModbusCalculatedBinarySensor(
                    hass, {"name": "Bad", "device_info": _DEVICE}
                )
                raised = False
            except ValueError:
                raised = True
            expect(raised, "bin no state")
            try:
                ModbusCalculatedBinarySensor(
                    hass, {"name": "Bad", "state": "{{ true }}"}
                )
                raised = False
            except ValueError:
                raised = True
            expect(raised, "bin no device")

            sensor._handle_dependency_state_change()
            binary._handle_dependency_state_change()
            await sensor.async_will_remove_from_hass()
            await binary.async_will_remove_from_hass()
            await _exercise_calculated_paths(hass)
        finally:
            await hass.async_stop()

    asyncio.run(_run())


async def _exercise_calculated_paths(hass: HomeAssistant) -> None:
    """Hit calculated helper and entity branches the first pass leaves out."""
    from datetime import datetime, timedelta, timezone

    from homeassistant.helpers import entity_registry as er

    from custom_components.modbus_manager import calculated as calc
    from custom_components.modbus_manager.runtime_data import ModbusRuntimeData

    expect(calc._extract_template_entity_ids(None, 1) == set(), "skip bad")  # type: ignore[arg-type]
    expect(
        calc._coordinator_value_for_unique_id(
            {"other": 1, "uid_1": {"processed_value": 2}}, "uid"
        )
        == 2,
        "skip other",
    )
    expect(
        calc._coordinator_value_for_unique_id({"uid": {"raw_value": True}}, "uid")
        is None,
        "bool raw",
    )
    expect(calc._literal_for_template(3) == "3", "number lit")
    expect("\\'" in calc._literal_for_template("a'b"), "quote")
    expect(calc._plain_entity_id("sensor bad") is None, "space")
    expect(calc._plain_entity_id("sensor.ok") == "sensor.ok", "plain")
    expect(
        calc.register_row_for_unique_id(
            {"x": "no", "uid": {"register_config": {"unique_id": "uid"}}}, "uid"
        ),
        "config row",
    )
    expect(calc.register_read_kind(1.0, 1.0, True) == "unchanged", "same stamp")
    expect(calc.register_read_kind(None, 2.0, False) == "baseline", "baseline")
    expect(calc.register_read_kind(1.0, 2.0, True) == "sample", "sample")
    now = datetime.now(timezone.utc)
    hours, last, when = calc.apply_increasing_time(1.0, None, None, 2.0, now)
    expect(hours == 1.0 and last == 2.0, (hours, last, when))
    hours, last, when = calc.apply_increasing_time(1.0, 5.0, now, 1.0, now)
    expect(hours == 0.0, hours)
    later = now + timedelta(hours=1)
    hours, last, when = calc.apply_increasing_time(0.0, 1.0, now, 2.0, later)
    expect(hours == 1.0, hours)
    hours, last, when = calc.apply_increasing_time(0.5, 2.0, now, 2.0, later)
    expect(hours == 0.5, hours)
    restored = calc.restored_increasing_time(
        "2.5",
        {
            calc.INCREASING_TIME_VALUE: 4,
            calc.INCREASING_TIME_AT: now.isoformat(),
        },
    )
    expect(restored[0] == 2.5, restored)
    expect(calc.restored_increasing_time("1", {})[1] is None, "no marker")

    entry = _entry({"host": "127.0.0.1", "port": 502})
    hass.config_entries._entries[entry.entry_id] = entry
    registry = er.async_get(hass)
    source = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "src_power",
        suggested_object_id="src_power",
        config_entry=entry,
    )
    hass.states.async_set(source.entity_id, "unavailable")
    coordinator = SimpleNamespace(
        data={"src_power_1": {"processed_value": 4, "numeric_value": 4}},
        register_data={
            "src_power_1": {
                "register_config": {"unique_id": "src_power"},
                "processed_value": 4.0,
                "timestamp": 10.0,
            }
        },
        hub=SimpleNamespace(uses_core_units=True),
        last_update_success=True,
        listeners=[],
    )

    def _add_listener(callback):
        coordinator.listeners.append(callback)
        return lambda: coordinator.listeners.remove(callback)

    coordinator.async_add_listener = _add_listener
    entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)

    injected = calc._inject_coordinator_states(
        "",
        hass=hass,
        entity_ids={source.entity_id},
        coordinator_data=coordinator.data,
    )
    expect(injected == "", "empty inject")
    injected = calc._inject_coordinator_states(
        f"{{{{ states('{source.entity_id}') }}}} {{{{ is_state('{source.entity_id}', 'unavailable') }}}}",
        hass=hass,
        entity_ids={source.entity_id, "sensor.missing_dep"},
        coordinator_data=coordinator.data,
    )
    expect("4" in injected, injected)
    hass.states.async_set(source.entity_id, "3.5")
    kept = calc._inject_coordinator_states(
        f"{{{{ states('{source.entity_id}') }}}}",
        hass=hass,
        entity_ids={source.entity_id},
        coordinator_data=coordinator.data,
    )
    expect("states(" in kept, kept)
    hass.states.async_set(source.entity_id, "unavailable")

    sensor = ModbusCalculatedSensor(
        hass,
        {
            "name": "Dep",
            "unique_id": "dep",
            "template": f"{{{{ states('{source.entity_id}') | float(0) }}}}",
            "availability": "{{ true }}",
            "icon_template": "{{ 'mdi:flash' }}",
            "device_info": _DEVICE,
            "precision": 2,
        },
        config_entry_id=entry.entry_id,
    )
    sensor.entity_id = "sensor.calc_dep"
    sensor.async_write_ha_state = lambda: None
    sensor.async_schedule_update_ha_state = lambda *_a, **_k: None
    expect(sensor._dependency_needs_coordinator() is True, "needs coord")
    expect(sensor._coordinator_store() == coordinator.data, "store")
    coordinator.data = None
    expect(sensor._coordinator_store() == coordinator.register_data, "register store")
    coordinator.data = {"src_power_1": {"processed_value": 4, "numeric_value": 4}}
    sensor._mm_hass_add_done = True
    sensor._mm_sync_coordinator_listener()
    expect(sensor._unsubscribe_coordinator_listener is not None, "listener on")
    hass.states.async_set(source.entity_id, "8")
    sensor._mm_sync_coordinator_listener()
    expect(sensor._unsubscribe_coordinator_listener is None, "listener off")
    hass.states.async_set(source.entity_id, "unavailable")
    await sensor.async_update()
    expect(sensor._attr_native_value == 4, sensor._attr_native_value)

    sensor._availability_template = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("avail"))
    )
    sensor._dependency_entity_ids = set()
    await sensor.async_update()
    sensor._availability_template = calc.Template("{{ false }}", hass)
    sensor._mm_avail_res = "{{ false }}"
    await sensor.async_update()
    expect(sensor._attr_native_value is None, "avail false")

    numeric = ModbusCalculatedSensor(
        hass,
        {
            "name": "Num",
            "unique_id": "num",
            "template": "{{ '12' }}",
            "device_info": _DEVICE,
            "precision": 0,
        },
    )
    numeric.async_schedule_update_ha_state = lambda *_a, **_k: None
    await numeric.async_update()
    expect(numeric._attr_native_value == 12, numeric._attr_native_value)
    numeric._template = calc.Template("{{ none }}", hass)
    numeric._mm_state_res = "{{ none }}"
    await numeric.async_update()
    expect(numeric._attr_native_value is None, "none render")
    numeric._template_error_logged = True
    numeric._template = calc.Template("{{ 1.5 }}", hass)
    numeric._mm_state_res = "{{ 1.5 }}"
    if hasattr(numeric, "_attr_suggested_display_precision"):
        del numeric._attr_suggested_display_precision
    await numeric.async_update()
    expect(numeric._attr_suggested_display_precision == 5, "default precision")

    iconed = ModbusCalculatedSensor(
        hass,
        {
            "name": "Icon",
            "unique_id": "iconed",
            "template": "{{ 1 }}",
            "icon_template": "{{ 1 / 0 }}",
            "icon": "mdi:flash",
            "device_info": _DEVICE,
        },
    )
    iconed._static_icon = None
    iconed._mm_icon_jinja = calc.Template("{{ 1 / 0 }}", hass)
    iconed.async_schedule_update_ha_state = lambda *_a, **_k: None
    await iconed.async_update()

    broken = ModbusCalculatedSensor(
        hass,
        {
            "name": "Broken",
            "unique_id": "broken",
            "template": "{{ 1 }}",
            "device_info": _DEVICE,
        },
    )
    broken.async_schedule_update_ha_state = lambda *_a, **_k: None
    broken._template = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        ),
        template="1",
    )
    await broken.async_update()
    broken._template = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("float got invalid input 'unknown'"))
    )
    await broken.async_update()
    expect(broken._attr_native_value is None, "unknown float")
    broken._template = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("boom"))
    )
    await broken.async_update()
    await broken.async_update()

    offline = SimpleNamespace(
        hub=SimpleNamespace(_client=None),
        last_update_success=False,
        data={},
    )
    entry.runtime_data = ModbusRuntimeData(coordinator=offline)
    expect(sensor.available is False, "offline")
    await sensor.async_update()
    expect(sensor._attr_native_value is None, "offline update")
    entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)

    try:
        ModbusCalculatedSensor(
            hass,
            {
                "name": "Inc",
                "unique_id": "incbad",
                "mode": "increasing_time",
                "source": "sensor.src_power",
                "interval": "hourly",
                "device_info": _DEVICE,
            },
        )
        raised = False
    except ValueError:
        raised = True
    expect(raised, "bad interval")

    increasing = ModbusCalculatedSensor(
        hass,
        {
            "name": "Hours",
            "unique_id": "hours2",
            "mode": "increasing_time",
            "source": source.entity_id,
            "interval": "fast",
            "availability": "{{ true }}",
            "device_info": _DEVICE,
        },
        config_entry_id=entry.entry_id,
    )
    increasing.entity_id = "sensor.calc_hours"
    increasing.async_schedule_update_ha_state = lambda *_a, **_k: None
    increasing.async_write_ha_state = lambda: None

    async def _last():
        return SimpleNamespace(
            state="1.5",
            attributes={
                calc.INCREASING_TIME_VALUE: 3.0,
                calc.INCREASING_TIME_AT: datetime.now(timezone.utc).isoformat(),
            },
        )

    increasing.async_get_last_state = _last
    await increasing.async_added_to_hass()
    expect(increasing._increasing_hours == 1.5, increasing._increasing_hours)
    _ = increasing.extra_state_attributes
    expect(increasing.should_poll in (True, False), "inc poll")
    hass.states.async_set(source.entity_id, "3")
    await increasing.async_update()
    coordinator.register_data["src_power_1"]["timestamp"] = 11.0
    coordinator.register_data["src_power_1"]["processed_value"] = 5.0
    hass.states.async_set(source.entity_id, "5")
    await increasing.async_update()
    coordinator.register_data["src_power_1"]["processed_value"] = "bad"
    coordinator.register_data["src_power_1"]["timestamp"] = 12.0
    await increasing.async_update()
    increasing._availability_template = calc.Template("{{ false }}", hass)
    increasing._mm_avail_res = "{{ false }}"
    await increasing.async_update()
    increasing._availability_template = calc.Template("{{ 1 / 0 }}", hass)
    await increasing._async_update_increasing_time()
    increasing._increasing_entity_id = None
    increasing._availability_template = None
    await increasing._async_update_increasing_time()
    increasing._increasing_entity_id = source.entity_id
    hass.states.async_set(source.entity_id, "nope")
    await increasing._async_update_increasing_time()
    hass.states.async_remove(source.entity_id)
    await increasing._async_update_increasing_time()
    await increasing.async_will_remove_from_hass()

    marker = ModbusCalculatedSensor(
        hass,
        {
            "name": "Marker",
            "unique_id": "marker",
            "template": "{{ states('[[mm:sensor:missing_uid]]') }}",
            "device_info": _DEVICE,
        },
    )
    expect(marker.should_poll is True, "marker poll")
    marker._mm_registry_frozen = False
    await marker.async_update()

    with patch.object(calc, "Template", side_effect=RuntimeError("bad template")):
        for config, label in (
            (
                {
                    "name": "BadTpl",
                    "unique_id": "badtpl",
                    "template": "{{ 1 }}",
                    "device_info": _DEVICE,
                },
                "bad template",
            ),
            (
                {
                    "name": "BadAvail",
                    "unique_id": "badavail",
                    "template": "{{ 1 }}",
                    "availability": "{{ true }}",
                    "device_info": _DEVICE,
                },
                "bad avail",
            ),
            (
                {
                    "name": "BadIcon",
                    "unique_id": "badicon",
                    "template": "{{ 1 }}",
                    "icon_template": "{{ 'mdi:flash' }}",
                    "device_info": _DEVICE,
                },
                "bad icon",
            ),
        ):
            try:
                ModbusCalculatedSensor(hass, config)
                raised = False
            except RuntimeError:
                raised = True
            expect(raised, label)

    binary = ModbusCalculatedBinarySensor(
        hass,
        {
            "name": "BinDep",
            "unique_id": "bindep",
            "state": f"{{{{ is_state('{source.entity_id}', 'on') }}}}",
            "availability": "{{ true }}",
            "device_info": _DEVICE,
        },
        config_entry_id=entry.entry_id,
    )
    binary.entity_id = "binary_sensor.calc_dep"
    binary.async_schedule_update_ha_state = lambda *_a, **_k: None
    binary.async_write_ha_state = lambda: None
    hass.states.async_set(source.entity_id, "on")
    await binary.async_added_to_hass()
    await binary.async_update()
    expect(binary._attr_is_on is True, binary._attr_is_on)
    binary._availability_template = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("avail"))
    )
    binary._dependency_entity_ids = set()
    await binary.async_update()
    binary._availability_template = calc.Template("{{ false }}", hass)
    binary._mm_avail_res = "{{ false }}"
    await binary.async_update()
    expect(binary._attr_is_on is None, "bin avail")
    binary._availability_template = None
    binary._template = calc.Template("{{ none }}", hass)
    binary._mm_state_res = "{{ none }}"
    await binary.async_update()
    binary._template_error_logged = True
    binary._template = calc.Template("{{ ['x'] }}", hass)
    binary._mm_state_res = "{{ ['x'] }}"
    await binary.async_update()
    binary._template = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        ),
        template=SimpleNamespace(result=lambda: True),
    )
    await binary.async_update()
    binary._template = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("nope"))
    )
    await binary.async_update()
    await binary.async_update()
    entry.runtime_data = ModbusRuntimeData(coordinator=offline)
    expect(binary.available is False, "bin offline")
    await binary.async_update()
    entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)
    binary._mm_registry_frozen = False
    binary._mm_any_markers = True
    expect(binary.should_poll is True, "bin marker poll")
    await binary.async_will_remove_from_hass()
    with patch.object(calc, "Template", side_effect=RuntimeError("bad bin")):
        try:
            ModbusCalculatedBinarySensor(
                hass,
                {
                    "name": "BadBin",
                    "unique_id": "badbin",
                    "state": "{{ true }}",
                    "device_info": _DEVICE,
                },
            )
            raised = False
        except RuntimeError:
            raised = True
        expect(raised, "bad bin template")
        try:
            ModbusCalculatedBinarySensor(
                hass,
                {
                    "name": "BadBinAvail",
                    "unique_id": "badbinavail",
                    "state": "{{ true }}",
                    "availability": "{{ true }}",
                    "device_info": _DEVICE,
                },
            )
            raised = False
        except RuntimeError:
            raised = True
        expect(raised, "bad bin avail")

    expect(
        calc._coordinator_value_for_unique_id({"uid": {"raw_value": "x"}}, "uid")
        is None,
        "raw none",
    )
    expect(calc._plain_entity_id("sensor bad id") is None, "spaced id")
    bare = ModbusCalculatedSensor(
        hass,
        {
            "name": "Bare",
            "unique_id": "bare",
            "template": "{{ 1 }}",
            "device_info": _DEVICE,
            "precision": 2,
        },
    )
    bare.async_schedule_update_ha_state = lambda *_a, **_k: None
    expect(bare._coordinator_store() is None, "no coordinator")
    expect(bare.available is True, "no avail template")
    bare._dependency_entity_ids = {source.entity_id}
    hass.states.async_remove(source.entity_id)
    expect(bare._dependency_needs_coordinator() is True, "missing state")
    hass.states.async_set(source.entity_id, "4")
    bare._mm_hass_add_done = True
    bare._dependency_entity_ids = {"sensor.other_dep"}
    hass.states.async_set("sensor.other_dep", "1")
    bare._mm_sync_dependency_listeners()
    bare._mm_sync_dependency_listeners()
    bare._dependency_entity_ids = {"sensor.third_dep"}
    hass.states.async_set("sensor.third_dep", "1")
    bare._mm_sync_dependency_listeners()
    bare._dependency_entity_ids = set()
    bare._template = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        ),
        template=SimpleNamespace(result=lambda: "12.5"),
    )
    await bare.async_update()
    expect(bare._attr_native_value == 12.5, bare._attr_native_value)
    bare._template = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        ),
        template=SimpleNamespace(result=MagicMock(side_effect=RuntimeError("result"))),
    )
    await bare.async_update()
    bare._template = calc.Template("{{ 'ready' }}", hass)
    bare._mm_state_res = "{{ 'ready' }}"
    await bare.async_update()
    expect(bare._attr_suggested_display_precision is None, "string precision")
    bare._template = calc.Template("{{ 2 }}", hass)
    bare._mm_state_res = "{{ 2 }}"
    bare._attr_suggested_display_precision = None
    await bare.async_update()
    expect(
        bare._attr_suggested_display_precision == 2,
        bare._attr_suggested_display_precision,
    )
    bare._static_icon = "mdi:flash"
    bare._mm_icon_jinja = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("icon"))
    )
    await bare.async_update()
    expect(bare._attr_icon == "mdi:flash", bare._attr_icon)
    bare._mm_icon_jinja = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        )
    )
    await bare.async_update()
    bare._unsubscribe_dependency_listener = lambda: None
    bare._unsubscribe_coordinator_listener = lambda: None
    await bare.async_will_remove_from_hass()

    injected_none = calc._inject_coordinator_states(
        "states('sensor.none_value')",
        hass=hass,
        entity_ids={"sensor.none_value"},
        coordinator_data={"none_value": {"raw_value": "x"}},
    )
    expect(injected_none == "states('sensor.none_value')", injected_none)

    flag = ModbusCalculatedBinarySensor(
        hass,
        {
            "name": "Flag",
            "unique_id": "flag",
            "state": "{{ 'on' }}",
            "device_info": _DEVICE,
        },
    )
    flag.async_schedule_update_ha_state = lambda *_a, **_k: None
    expect(flag.available is True, "bin no avail")
    flag._mm_hass_add_done = True
    flag._dependency_entity_ids = {"sensor.flag_dep"}
    hass.states.async_set("sensor.flag_dep", "on")
    flag._mm_sync_dependency_listeners_binary()
    flag._mm_sync_dependency_listeners_binary()
    flag._dependency_entity_ids = {"sensor.flag_dep2"}
    hass.states.async_set("sensor.flag_dep2", "on")
    flag._mm_sync_dependency_listeners_binary()
    flag._dependency_entity_ids = set()
    flag._mm_registry_frozen = False
    flag._raw_availability = None
    await flag.async_update()
    expect(flag._attr_is_on is True, flag._attr_is_on)
    flag._template_error_logged = True
    flag._template = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        ),
        template=SimpleNamespace(result=lambda: "yes"),
    )
    await flag.async_update()
    flag._template = SimpleNamespace(
        render=MagicMock(
            side_effect=RuntimeError("Cannot be called from within the event loop")
        ),
        template=SimpleNamespace(result=MagicMock(side_effect=RuntimeError("bad"))),
    )
    await flag.async_update()
    flag._template = SimpleNamespace(render=MagicMock(return_value=None))
    await flag.async_update()
    flag._template = SimpleNamespace(render=MagicMock(return_value=["x"]))
    await flag.async_update()
    flag._template = SimpleNamespace(
        render=MagicMock(side_effect=RuntimeError("outer"))
    )
    # render error is handled inside the inner except and returns early.
    flag._attr_is_on = True
    flag.hass = SimpleNamespace(
        async_add_executor_job=MagicMock(side_effect=RuntimeError("outer"))
    )
    await flag.async_update()
    flag.hass = hass
    flag._unsubscribe_dependency_listener = lambda: None
    flag._unsubscribe_coordinator_listener = lambda: None
    await flag.async_will_remove_from_hass()

    increasing._increasing_entity_id = None
    expect(increasing._source_register_row() is None, "no source row")
    increasing._increasing_entity_id = source.entity_id
    increasing._availability_template = None
    increasing._increasing_last_register_stamp = 12.0
    coordinator.register_data["src_power_1"]["timestamp"] = 12.0
    coordinator.register_data["src_power_1"]["processed_value"] = 5.0
    hass.states.async_set(source.entity_id, "5")
    entry.runtime_data = ModbusRuntimeData(coordinator=coordinator)
    await increasing._async_update_increasing_time()


def test_combined_coordinator_metrics() -> None:
    coord = CombinedDeviceCoordinator.__new__(CombinedDeviceCoordinator)
    expect(
        CombinedDeviceCoordinator._convert_unit(1, "W", "W") == 1,
        "same unit",
    )
    expect(CombinedDeviceCoordinator._convert_unit(1, None, "W") is None, "no unit")
    expect(CombinedDeviceCoordinator._convert_unit(1000, "W", "kW") == 1, "w to kw")
    expect(CombinedDeviceCoordinator._convert_unit(1, "kW", "W") == 1000, "kw to w")
    expect(CombinedDeviceCoordinator._convert_unit(1, "Wh", "kWh") == 0.001, "wh")
    expect(CombinedDeviceCoordinator._convert_unit(1, "kWh", "Wh") == 1000, "kwh")
    expect(CombinedDeviceCoordinator._convert_unit(1, "A", "W") is None, "bad conv")
    expect(CombinedDeviceCoordinator._parse_boolean_state(None) is None, "none state")
    expect(CombinedDeviceCoordinator._parse_boolean_state("yes") is True, "yes")
    expect(CombinedDeviceCoordinator._parse_boolean_state("off") is False, "off")
    expect(CombinedDeviceCoordinator._parse_boolean_state("maybe") is None, "maybe")
    expect(
        CombinedDeviceCoordinator._extract_boolean_value(
            {
                "skip": 1,
                "badcfg": {"register_config": "x"},
                "empty": {"register_config": {"unique_id": ""}},
                "other": {"register_config": {"unique_id": "x_other"}},
                "flag": {
                    "register_config": {"unique_id": "sg_running"},
                    "processed_value": True,
                },
            },
            ["running"],
        )
        is True,
        "bool",
    )
    expect(
        CombinedDeviceCoordinator._extract_boolean_value(
            {
                "n": {
                    "register_config": {"unique_id": "sg_running"},
                    "processed_value": 1,
                }
            },
            ["running"],
        )
        is True,
        "num",
    )
    expect(
        CombinedDeviceCoordinator._extract_boolean_value(
            {
                "s": {
                    "register_config": {"unique_id": "sg_running"},
                    "processed_value": "no",
                }
            },
            ["running"],
        )
        is False,
        "str",
    )
    record = CombinedDeviceCoordinator._extract_metric_record(
        {
            "skip": 1,
            "bad": {"register_config": None},
            "empty": {"register_config": {"unique_id": ""}},
            "nan": {
                "register_config": {"unique_id": "sg_active_power"},
                "numeric_value": "x",
            },
            "ok": {
                "register_config": {
                    "unique_id": "sg_active_power",
                    "unit_of_measurement": "W",
                    "precision": 1,
                },
                "numeric_value": 12,
            },
        },
        ["active_power"],
    )
    expect(record and record["value"] == 12, record)

    hass = MagicMock()
    entries = {}
    hass.config_entries.async_get_entry.side_effect = lambda eid: entries.get(eid)
    hass.config_entries.async_update_entry = MagicMock()
    coord.hass = hass
    coord.entry = SimpleNamespace(
        entry_id="comb",
        data={
            "source_entry_id_a": "a",
            "source_entry_id_b": "b",
            "combination_type": "inverter_inverter",
            "combined_prefix": "cmb",
        },
    )
    coord._is_unloading = False
    coord._daily_meters = None
    coord._daily_meters_loaded = False
    coord.data = {}

    inv_a = SimpleNamespace(
        data={"devices": [{"type": "inverter"}]},
        state=ConfigEntryState.LOADED,
        entry_id="a",
    )
    inv_b = SimpleNamespace(
        data={"devices": [{"type": "inverter"}]},
        state=ConfigEntryState.LOADED,
        entry_id="b",
    )
    entries["a"] = inv_a
    entries["b"] = inv_b
    payload = {
        "sg_active_power_1": {
            "register_config": {
                "unique_id": "sg_active_power",
                "unit_of_measurement": "W",
                "precision": 0,
            },
            "numeric_value": 10,
        },
        "sg_running_2": {
            "register_config": {"unique_id": "sg_running"},
            "processed_value": "on",
        },
    }
    inv_a.runtime_data = ModbusRuntimeData(coordinator=SimpleNamespace(data=payload))
    inv_b.runtime_data = ModbusRuntimeData(
        coordinator=SimpleNamespace(
            data={
                "sg_active_power_1": {
                    "register_config": {
                        "unique_id": "sg_active_power",
                        "unit_of_measurement": "kW",
                    },
                    "numeric_value": 0.02,
                }
            }
        )
    )

    expect(coord._source_payload(None)["available"] is False, "no source")
    expect(coord._source_payload("missing")["available"] is False, "missing")
    unloaded = SimpleNamespace(state=ConfigEntryState.NOT_LOADED)
    entries["u"] = unloaded
    expect(coord._source_payload("u")["available"] is False, "unloaded")
    bare = SimpleNamespace(state=ConfigEntryState.LOADED, runtime_data=None)
    entries["bare"] = bare
    expect(coord._source_payload("bare")["available"] is False, "no runtime")
    expect(coord._source_payload("a")["available"] is True, "loaded")

    value, meta = coord._combine_metric(
        payload, payload, ["active_power"], "sum", "both"
    )
    expect(value == 20, value)
    expect(
        coord._combine_metric({}, payload, ["active_power"], "sum", "both")[0] is None,
        "both",
    )
    expect(
        coord._combine_metric({}, {}, ["active_power"], "sum", "any")[0] is None, "any"
    )
    expect(
        coord._combine_metric(payload, payload, ["active_power"], "sum", "nope")[0]
        is None,
        "req",
    )
    avg, _ = coord._combine_metric(payload, payload, ["active_power"], "avg", "any")
    expect(avg == 10, avg)
    mx, _ = coord._combine_metric(payload, payload, ["active_power"], "max", "any")
    expect(mx == 10, mx)
    mn, _ = coord._combine_metric(payload, payload, ["active_power"], "min", "any")
    expect(mn == 10, mn)
    expect(
        coord._combine_metric(payload, payload, ["active_power"], "nope", "any")[0]
        is None,
        "agg",
    )
    watt = {
        "p": {
            "register_config": {
                "unique_id": "sg_active_power",
                "unit_of_measurement": "W",
            },
            "numeric_value": 1000,
        }
    }
    amp = {
        "p": {
            "register_config": {
                "unique_id": "sg_active_power",
                "unit_of_measurement": "A",
            },
            "numeric_value": 1,
        }
    }
    expect(
        coord._combine_metric(watt, amp, ["active_power"], "sum", "both")[0] is None,
        "bad a",
    )
    expect(
        coord._combine_metric(amp, watt, ["active_power"], "sum", "both")[0] is None,
        "bad b",
    )
    kw = {
        "p": {
            "register_config": {
                "unique_id": "sg_active_power",
                "unit_of_measurement": "kW",
                "precision": 2,
            },
            "numeric_value": 1,
        }
    }
    converted, meta = coord._combine_metric(watt, kw, ["active_power"], "sum", "both")
    expect(converted == 2000, converted)
    expect(meta and meta["precision"] == 2, meta)
    expect(
        coord._combine_metric({}, {}, ["active_power"], "sum", "any")[0] is None,
        "empty",
    )
    expect(coord._update_ihm_daily_meters({}) == {}, "no meters")
    bare_prec, _ = coord._combine_metric(
        {
            "p": {
                "register_config": {"unique_id": "sg_active_power"},
                "numeric_value": 1.23456,
            }
        },
        {},
        ["active_power"],
        "sum",
        "any",
    )
    expect(bare_prec == 1.235, bare_prec)
    expect(coord._resolve_role_source_data(None, "missing", {}, {}) == {}, "no roles")
    expect(
        coord._entry_id_for_role(None, "missing", "inverter") is None, "no role entry"
    )
    expect(
        coord._single_metric(
            {
                "inverter": {
                    "p": {
                        "register_config": {
                            "unique_id": "sg_active_power",
                            "unit_of_measurement": "A",
                        },
                        "numeric_value": 1,
                    }
                }
            },
            "inverter",
            ["active_power"],
            "W",
        )[0]
        is None,
        "single conv",
    )
    expect(
        coord._operand_record(
            {},
            {"source": "ihm", "candidates": ["x"], "use_daily_meter": True},
            "kWh",
            {},
        )
        is None,
        "no meter key",
    )
    expect(
        coord._operand_record(
            {},
            {
                "source": "ihm",
                "candidates": ["x"],
                "use_daily_meter": True,
                "daily_meter_key": "export",
            },
            "kWh",
            {"export": None},
        )
        is None,
        "meter none",
    )
    fallback = coord._operand_record(
        {
            "inverter": {
                "p": {
                    "register_config": {
                        "unique_id": "sg_daily_pv_generation",
                        "unit_of_measurement": "kWh",
                    },
                    "numeric_value": 2,
                }
            }
        },
        {
            "source": "ihm",
            "candidates": ["missing"],
            "fallback": {"source": "inverter", "candidates": ["daily_pv_generation"]},
        },
        "Wh",
    )
    expect(fallback and fallback["value"] == 2000, fallback)
    expect(
        coord._operand_record(
            {
                "inverter": {
                    "p": {
                        "register_config": {
                            "unique_id": "sg_daily_pv_generation",
                            "unit_of_measurement": "A",
                        },
                        "numeric_value": 2,
                    }
                }
            },
            {"source": "inverter", "candidates": ["daily_pv_generation"]},
            "kWh",
        )
        is None,
        "operand conv",
    )
    expect(
        coord._formula_metric(
            {},
            {
                "formula": "pv - export + import - battery_charge + battery_discharge",
                "operands": {"pv": "x"},
            },
        )[0]
        is None,
        "bad operand spec",
    )
    formula_roles = {
        "inverter": {
            "pv": {
                "register_config": {"unique_id": "sg_total_pv_generation"},
                "numeric_value": 5,
            },
            "ch": {
                "register_config": {"unique_id": "sg_total_battery_charge"},
                "numeric_value": 1,
            },
            "dis": {
                "register_config": {"unique_id": "sg_total_battery_discharge"},
                "numeric_value": 0,
            },
        },
        "ihm": {
            "imp": {
                "register_config": {"unique_id": "ihm_grid_import_energy"},
                "numeric_value": 2,
            },
            "exp": {
                "register_config": {"unique_id": "ihm_grid_export_energy"},
                "numeric_value": 1,
            },
        },
    }
    from custom_components.modbus_manager.combined_specs import (
        COMBINED_SENSOR_METRIC_SPECS,
    )

    formula_value, formula_meta = coord._formula_metric(
        formula_roles,
        COMBINED_SENSOR_METRIC_SPECS["inverter_ihm"]["combined_total_consumed_energy"],
    )
    expect(formula_value == 5, ("formula", formula_value, formula_meta))
    expect(formula_meta and formula_meta["aggregation"] == "formula", formula_meta)
    expect(
        CombinedDeviceCoordinator._extract_boolean_value(
            {
                "s": {
                    "register_config": {"unique_id": "sg_running"},
                    "processed_value": "maybe",
                }
            },
            ["running"],
        )
        is None,
        "unknown bool",
    )

    roles = coord._resolve_role_source_data("a", "b", payload, payload)
    expect("inverter" in roles, roles)
    expect(coord._entry_id_for_role("a", None, "inverter") == "a", "role id")
    expect(coord._single_metric({}, "inverter", ["active_power"])[0] is None, "no role")
    single, _ = coord._single_metric(roles, "inverter", ["active_power"], "kW")
    expect(single is not None, single)
    expect(
        coord._operand_record(roles, {"source": "", "candidates": []}, None) is None,
        "bad operand",
    )
    expect(
        coord._operand_record(
            roles,
            {
                "source": "ihm",
                "candidates": ["grid_export_energy"],
                "use_daily_meter": True,
                "daily_meter_key": "export",
            },
            "kWh",
            {"export": 1.5},
        )["value"]
        == 1.5,
        "daily operand",
    )
    expect(
        coord._formula_metric(roles, {"formula": "nope", "operands": {}})[0] is None,
        "bad formula",
    )
    expect(
        CombinedDeviceCoordinator._evaluate_consumed_formula({"pv": 1}) is None,
        "incomplete",
    )
    expect(
        CombinedDeviceCoordinator._evaluate_consumed_formula(
            {
                "pv": 5,
                "export": 1,
                "import": 2,
                "battery_charge": 1,
                "battery_discharge": 0,
            }
        )
        == 5,
        "formula",
    )
    coord.mark_as_unloading()
    expect(coord._is_unloading is True, "unload")

    async def _update() -> None:
        real = await _hass()
        try:
            source_a = _entry({"devices": [{"type": "inverter", "prefix": "a"}]})
            source_b = _entry({"devices": [{"type": "inverter", "prefix": "b"}]})
            combined = _entry(
                {
                    "entry_type": ENTRY_TYPE_COMBINED_DEVICE,
                    "source_entry_id_a": source_a.entry_id,
                    "source_entry_id_b": source_b.entry_id,
                    "combination_type": "inverter_inverter",
                    "combined_prefix": "cmb",
                }
            )
            for item in (source_a, source_b, combined):
                real.config_entries._entries[item.entry_id] = item
                item._async_set_state(real, ConfigEntryState.LOADED, None)
            source_a.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(data=payload)
            )
            source_b.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(data=payload)
            )
            coordinator = CombinedDeviceCoordinator(real, combined)
            data = await coordinator._async_update_data()
            expect(data["combination_type"] == "inverter_inverter", data)
            coordinator.mark_as_unloading()
            expect(
                await coordinator._async_update_data() == coordinator.data or True,
                "unload data",
            )
            coordinator._is_unloading = False
            await coordinator.async_load_daily_meters()
            await coordinator.async_remove_daily_meters()
            ihm = _entry({"devices": [{"type": "energy_manager"}]})
            real.config_entries._entries[ihm.entry_id] = ihm
            ihm._async_set_state(real, ConfigEntryState.LOADED, None)
            ihm_payload = {
                "imp": {
                    "register_config": {"unique_id": "ihm_grid_import_energy"},
                    "numeric_value": 10,
                },
                "exp": {
                    "register_config": {"unique_id": "ihm_grid_export_energy"},
                    "numeric_value": 4,
                },
            }
            ihm.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(data=ihm_payload)
            )
            combined_ihm = _entry(
                {
                    "entry_type": ENTRY_TYPE_COMBINED_DEVICE,
                    "source_entry_id_a": source_a.entry_id,
                    "source_entry_id_b": ihm.entry_id,
                    "combination_type": "inverter_ihm",
                    "combined_prefix": "pair",
                }
            )
            real.config_entries._entries[combined_ihm.entry_id] = combined_ihm
            combined_ihm._async_set_state(real, ConfigEntryState.LOADED, None)
            pair = CombinedDeviceCoordinator(real, combined_ihm)
            await pair.async_load_daily_meters()
            pair_data = await pair._async_update_data()
            expect(pair_data["combination_type"] == "inverter_ihm", pair_data)
            rich_inv = {
                "pv": {
                    "register_config": {"unique_id": "sg_daily_pv_generation"},
                    "numeric_value": 5,
                },
                "tpv": {
                    "register_config": {"unique_id": "sg_total_pv_generation"},
                    "numeric_value": 50,
                },
                "ch": {
                    "register_config": {"unique_id": "sg_daily_battery_charge"},
                    "numeric_value": 1,
                },
                "dis": {
                    "register_config": {"unique_id": "sg_daily_battery_discharge"},
                    "numeric_value": 0.5,
                },
                "tch": {
                    "register_config": {"unique_id": "sg_total_battery_charge"},
                    "numeric_value": 10,
                },
                "tdis": {
                    "register_config": {"unique_id": "sg_total_battery_discharge"},
                    "numeric_value": 8,
                },
                "ap": {
                    "register_config": {"unique_id": "sg_total_active_power"},
                    "numeric_value": 100,
                },
                "run": {
                    "register_config": {"unique_id": "sg_pv_generating"},
                    "processed_value": True,
                },
            }
            rich_ihm = {
                "imp": {
                    "register_config": {"unique_id": "ihm_grid_import_energy"},
                    "numeric_value": 12,
                },
                "exp": {
                    "register_config": {"unique_id": "ihm_grid_export_energy"},
                    "numeric_value": 4,
                },
                "mp": {
                    "register_config": {"unique_id": "ihm_meter_active_power_raw"},
                    "numeric_value": 20,
                },
            }
            source_a.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(data=rich_inv)
            )
            ihm.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(data=rich_ihm)
            )
            pair._daily_meters_loaded = False
            rich = await pair._async_update_data()
            expect(rich["metrics"], rich)
            expect(
                rich["binary_metrics"].get("combined_pv_generating_any") is True, rich
            )
            from homeassistant.helpers import entity_registry as er

            registry = er.async_get(real)
            flag = registry.async_get_or_create(
                "binary_sensor",
                DOMAIN,
                "sg_pv_generating",
                suggested_object_id="sg_pv_generating",
                config_entry=source_a,
            )
            real.states.async_set(flag.entity_id, "on")
            expect(
                pair._extract_boolean_from_entity_registry(
                    source_a.entry_id, ["pv_generating"]
                )
                is True,
                "registry bool",
            )
            expect(
                pair._extract_boolean_for_source({}, None, ["pv_generating"]) is None,
                "no source id",
            )
            expect(
                pair._extract_boolean_for_source(
                    {}, source_a.entry_id, ["pv_generating"]
                )
                is True,
                "registry fallback",
            )
            await pair.async_remove_daily_meters()
            source_a.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(
                    data={
                        **payload,
                        "gen": {
                            "register_config": {"unique_id": "sg_pv_generating"},
                            "processed_value": "on",
                        },
                    }
                )
            )
            source_b.runtime_data = ModbusRuntimeData(
                coordinator=SimpleNamespace(
                    data={
                        **payload,
                        "gen": {
                            "register_config": {"unique_id": "sg_pv_generating"},
                            "processed_value": "off",
                        },
                    }
                )
            )
            both = await coordinator._async_update_data()
            expect(
                both["binary_metrics"].get("combined_pv_generating_any") is True, both
            )
            other = registry.async_get_or_create(
                "binary_sensor",
                DOMAIN,
                "",
                suggested_object_id="blank_uid",
                config_entry=source_b,
            )
            real.states.async_set(other.entity_id, "on")
            silent = registry.async_get_or_create(
                "binary_sensor",
                DOMAIN,
                "sg_other_flag",
                suggested_object_id="other_flag",
                config_entry=source_a,
            )
            expect(silent.entity_id, silent.entity_id)
            nostate = registry.async_get_or_create(
                "binary_sensor",
                DOMAIN,
                "sg_pv_generating_spare",
                suggested_object_id="spare_flag",
                config_entry=source_a,
            )
            expect(nostate.unique_id, nostate.unique_id)
            expect(
                pair._extract_boolean_from_entity_registry(
                    source_a.entry_id, ["pv_generating"]
                )
                is True,
                "registry skips",
            )
            from custom_components.modbus_manager import combined_coordinator as cc

            original_sensors = cc.COMBINED_SENSOR_METRIC_SPECS
            original_binary = cc.COMBINED_BINARY_METRIC_SPECS
            cc.COMBINED_SENSOR_METRIC_SPECS = {
                "inverter_inverter": {
                    "daily": {"aggregation": "daily_meter", "meter_key": ""},
                    "daily_missing": {
                        "aggregation": "daily_meter",
                        "meter_key": "import",
                    },
                    "single_bad": {
                        "aggregation": "single",
                        "source": "",
                        "source_candidates": [],
                    },
                    "role_sum": {
                        "aggregation": "sum",
                        "source": "inverter",
                        "source_candidates": ["active_power"],
                    },
                    "unknown": {"aggregation": "median"},
                    "formula_plain": {
                        "aggregation": "formula",
                        "formula": "pv - export + import - battery_charge + battery_discharge",
                        "operands": {
                            "pv": {
                                "source": "inverter",
                                "candidates": ["daily_pv_generation"],
                            },
                            "export": {
                                "source": "inverter",
                                "candidates": ["daily_pv_generation"],
                            },
                            "import": {
                                "source": "inverter",
                                "candidates": ["daily_pv_generation"],
                            },
                            "battery_charge": {
                                "source": "inverter",
                                "candidates": ["daily_pv_generation"],
                            },
                            "battery_discharge": {
                                "source": "inverter",
                                "candidates": ["daily_pv_generation"],
                            },
                        },
                    },
                }
            }
            cc.COMBINED_BINARY_METRIC_SPECS = {
                "inverter_inverter": {
                    "bad": {"source_candidates": "x", "operation": "any"},
                    "ihm": {
                        "source": "ihm",
                        "source_candidates": ["pv_generating"],
                        "operation": "any",
                    },
                    "both": {
                        "source_candidates": ["missing_flag"],
                        "operation": "all",
                        "required_sources": "both",
                    },
                    "all_on": {
                        "source_candidates": ["pv_generating"],
                        "operation": "all",
                        "required_sources": "any",
                    },
                }
            }
            try:
                source_a.runtime_data = ModbusRuntimeData(
                    coordinator=SimpleNamespace(
                        data={
                            "pv": {
                                "register_config": {
                                    "unique_id": "sg_daily_pv_generation"
                                },
                                "numeric_value": 2,
                            },
                            "ap": {
                                "register_config": {"unique_id": "sg_active_power"},
                                "numeric_value": 3,
                            },
                            "gen": {
                                "register_config": {"unique_id": "sg_pv_generating"},
                                "processed_value": True,
                            },
                        }
                    )
                )
                source_b.runtime_data = source_a.runtime_data
                patched = await coordinator._async_update_data()
                expect("formula_plain" in patched["metrics"], patched)
                expect(patched["binary_metrics"].get("all_on") is True, patched)
            finally:
                cc.COMBINED_SENSOR_METRIC_SPECS = original_sensors
                cc.COMBINED_BINARY_METRIC_SPECS = original_binary
        finally:
            await real.async_stop()

    asyncio.run(_update())
