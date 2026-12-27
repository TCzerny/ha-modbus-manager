"""Combined metrics can use calculated source sensors."""

from types import SimpleNamespace

import pytest

from custom_components.modbus_manager import combined_coordinator as module
from custom_components.modbus_manager.combined_specs import source_candidate_names

Coordinator = module.CombinedDeviceCoordinator
DEVICES = ({"prefix": "IHM"},)


def _state(value, **attributes):
    return SimpleNamespace(state=value, attributes=attributes)


def _register(unique_id, value):
    return {"register_config": {"unique_id": unique_id}, "numeric_value": value}


@pytest.fixture
def coordinator(monkeypatch):
    """Coordinator whose entity_id equals the unique_id."""
    states = {}

    def entity_id(domain, platform, unique_id):
        assert (domain, platform) == ("sensor", module.DOMAIN)
        return unique_id if unique_id in states else None

    registry = SimpleNamespace(async_get_entity_id=entity_id)
    monkeypatch.setattr(module.er, "async_get", lambda hass: registry)

    item = object.__new__(Coordinator)
    item.hass = SimpleNamespace(states=SimpleNamespace(get=states.get))
    item.states = states
    return item


def _merge(coordinator, register_data, devices=DEVICES):
    entry = SimpleNamespace(data={"devices": list(devices)})
    return coordinator._with_calculated_values(entry, register_data)


def _added(data):
    return {key for key in data if key.startswith("calculated:")}


def test_empty_register_data_is_returned_unchanged(coordinator):
    coordinator.states["IHM_import_power"] = _state("1200")
    source = {}

    assert _merge(coordinator, source) is source


def test_calculated_value_is_added_with_metadata(coordinator):
    coordinator.states["IHM_import_power"] = _state(
        "1200",
        unit_of_measurement="W",
        device_class="power",
        state_class="measurement",
    )
    source = {"a": _register("IHM_battery_level", 50)}

    data = _merge(coordinator, source)

    assert data["calculated:IHM_import_power"] == {
        "register_config": {
            "unique_id": "IHM_import_power",
            "unit_of_measurement": "W",
            "device_class": "power",
            "state_class": "measurement",
        },
        "numeric_value": 1200.0,
    }
    assert list(source) == ["a"]


@pytest.mark.parametrize("state", ["unknown", "unavailable", "nan", "inf"])
def test_unusable_states_are_skipped(coordinator, state):
    coordinator.states["IHM_import_power"] = _state(state)

    assert not _added(_merge(coordinator, {"a": _register("IHM_x", 1)}))


def test_register_wins(coordinator):
    coordinator.states["IHM_import_power"] = _state("1200")
    source = {"a": _register("IHM_import_power", 5)}

    assert _merge(coordinator, source) == source


def test_register_without_value_falls_back(coordinator):
    coordinator.states["IHM_import_power"] = _state("1200")

    data = _merge(coordinator, {"a": _register("IHM_import_power", None)})

    assert _added(data) == {"calculated:IHM_import_power"}


@pytest.mark.parametrize("data", [{}, {"devices": None}])
def test_entry_without_devices(coordinator, data):
    source = {"a": _register("IHM_x", 1)}
    entry = SimpleNamespace(data=data)

    assert coordinator._with_calculated_values(entry, source) == source


def test_first_matching_device_wins(coordinator):
    coordinator.states["B_import_power"] = _state("2")
    coordinator.states["C_import_power"] = _state("3")
    devices = [{"prefix": "A"}, {"prefix": "B"}, {"prefix": "C"}]

    data = _merge(coordinator, {"a": _register("A_x", 1)}, devices)

    assert _added(data) == {"calculated:B_import_power"}


def test_value_reaches_single_and_sum_paths(coordinator):
    coordinator.states["IHM_import_power"] = _state("1200")
    data = _merge(coordinator, {"a": _register("IHM_x", 1)})

    record = coordinator._extract_metric_record(data, ["import_power"])
    total, _ = coordinator._combine_metric(data, data, ["import_power"])

    assert record["value"] == 1200
    assert total == 2400


def test_source_payload_contains_calculated_value(coordinator, monkeypatch):
    coordinator.states["IHM_import_power"] = _state("1200")
    entry = SimpleNamespace(
        state=module.ConfigEntryState.LOADED, data={"devices": list(DEVICES)}
    )
    coordinator.hass.config_entries = SimpleNamespace(
        async_get_entry=lambda entry_id: entry
    )
    runtime = SimpleNamespace(
        coordinator=SimpleNamespace(data={"a": _register("IHM_x", 1)})
    )
    monkeypatch.setattr(module, "runtime_from_entry", lambda _entry: runtime)

    payload = coordinator._source_payload("ihm")

    assert _added(payload["data"]) == {"calculated:IHM_import_power"}


def test_source_candidate_names():
    names = source_candidate_names()

    # Metric specs, consumption operands and their nested fallbacks.
    assert {"import_power", "export_power", "daily_pv_generation"} <= names
    assert {"total_battery_discharge", "grid_import_energy"} <= names
    assert all(isinstance(name, str) for name in names)
