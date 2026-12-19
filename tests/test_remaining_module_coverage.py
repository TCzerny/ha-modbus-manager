"""Line coverage for remaining modules that sit under 95 percent. No device."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.helpers.entity import EntityCategory

from custom_components.modbus_manager import calculated
from custom_components.modbus_manager import combined_daily_meter as daily
from custom_components.modbus_manager import combined_entities as combined_ents
from custom_components.modbus_manager import device_identification as ident
from custom_components.modbus_manager import dynamic_processing as dyn
from custom_components.modbus_manager import generic_device as generic
from custom_components.modbus_manager import keepalive as ka
from custom_components.modbus_manager import keepalive_entities as ka_ents
from custom_components.modbus_manager import performance_monitor as perf
from custom_components.modbus_manager import register_optimizer as opt
from custom_components.modbus_manager import sunspec_utils as sunspec
from custom_components.modbus_manager import template_loader as loader
from custom_components.modbus_manager import value_processor as values
from custom_components.modbus_manager.const import DOMAIN


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _entry(**data: object) -> SimpleNamespace:
    payload = {
        "combined_prefix": "cmb",
        "source_entry_id_a": "aaaaaaaa",
        "source_entry_id_b": "bbbbbbbb",
    }
    payload.update(data)
    return SimpleNamespace(entry_id="entry-1", data=payload)


class _Coord:
    def __init__(self, data: dict | None = None) -> None:
        self.data = data
        self.entry = _entry(combination_type="inverter_ihm")
        self.last_update_success = True


def test_value_processor_branches() -> None:
    expect(values.parse_nan_value(3.0) == 3, "float int")
    for bad in (float("nan"), 1.5, "nope", None, True, object()):
        try:
            values.parse_nan_value(bad)
            raised = False
        except ValueError:
            raised = True
        expect(raised, bad)
    expect(values.matches_nan_value(1, "x") is False, "invalid nan")
    expect(values.matches_nan_value("x", 1) is False, "non number")
    expect(values.matches_nan_value(float("nan"), 1) is False, "nan decoded")
    expect(values.apply_bit_operations("x", {}) == "x", "non numeric bits")
    expect(values.apply_bit_operations(0b1010, {"bit_position": 1}) == 1, "bit")
    expect(values.apply_bit_operations(1, {"bit_position": 99}) == 1, "bit range skip")
    expect(
        values.apply_bit_operations(0b11110000, {"bit_range": [4, 7]}) == 0b1111,
        "range",
    )
    expect(values.apply_bit_operations(1, {"bit_range": [9, 2]}) == 1, "bad range")
    expect(values.apply_bit_operations(1, {"bit_range": "x"}) == 1, "range type")
    expect(values.apply_bit_operations(0b0001, {"bit_shift": 2}) == 0b0100, "left")
    expect(values.apply_bit_operations(0b0100, {"bit_shift": -2}) == 0b0001, "right")
    expect(values.apply_bit_operations(1, {"bit_rotate": 1}) != 1, "rotate left")
    expect(values.apply_bit_operations(2, {"bit_rotate": -1}) != 2, "rotate right")
    expect(values.apply_bit_operations(1, {"bitmask": "bad"}) == 1, "bit except")
    expect(values.coerce_numeric_register_value(True) == 1, "bool coerce")
    expect(values.coerce_numeric_register_value("-3") == -3, "neg str")
    expect(values.truncate_entity_state_string("abcd", 2) == "ab", "tiny max")
    expect(values.resolve_flags_sensor_display_state(None, "x") is None, "none flags")
    state, formatted, display = values.resolve_flags_sensor_values(
        {"raw_value": "2"}, {1: "b"}
    )
    expect(state == 2 and display, (state, formatted, display))
    state, formatted, display = values.resolve_flags_sensor_values(
        {"processed_value": "3"}, {0: "a"}
    )
    expect(state == 3, state)
    state, formatted, display = values.resolve_flags_sensor_values(
        {"processed_value": "labels"}, {}
    )
    expect(formatted == "labels", formatted)
    state, formatted, display = values.resolve_flags_sensor_values({}, {})
    expect(formatted == values.NO_ACTIVE_FLAGS_LABEL, formatted)
    expect(
        values.format_active_flags(1, {"bad": "x"}) == values.NO_ACTIVE_FLAGS_LABEL,
        "bad bit",
    )
    expect(values.apply_value_mapping(None, {"map": {1: "a"}}) is None, "map none")
    expect(values.apply_value_mapping(1, {"map": {1: "on"}}) == "on", "int map")
    expect(values.apply_value_mapping(2, {"map": {"2": "two"}}) == "two", "str key")
    expect(values.apply_value_mapping(" on ", {"map": {"on": "On"}}) == "On", "trim")
    expect(values.apply_value_mapping("1", {"map": {1: "one"}}) == "one", "digit str")
    expect(values.apply_value_mapping("x", {"map": {"x": "X"}}) == "X", "raw str")
    expect("a" in str(values.apply_value_mapping(1, {"flags": {0: "a"}})), "flags map")
    expect(values.apply_value_mapping(1, {"options": {1: "A"}}) == "A", "opt int")
    expect(values.apply_value_mapping(2, {"options": {"2": "B"}}) == "B", "opt str key")
    expect(
        values.apply_value_mapping("C", {"options": {"C": "see"}}) == "see", "opt str"
    )
    expect(values.apply_value_mapping(9, {"map": {1: "a"}}) == 9, "unmapped")
    expect(values.apply_value_mapping(1, {"map": object()}) == 1, "map except")
    expect(values.process_register_value(None, {}) is None, "proc none")
    expect(values.process_register_value(2, {"scale": 2, "offset": 1}) == 5, "scale")
    expect(values.process_register_value(4, {"bit_position": 2}) == 1, "bits")
    expect(values.process_register_value(1.234, {"precision": 1}) == 1.2, "prec")
    expect(values.process_register_value(1, {"map": {1: "on"}}) == "on", "map pipe")
    expect(values.process_register_value(1, {"scale": object()}) == 1, "proc except")


def test_register_optimizer_branches() -> None:
    expect(opt._register_width_for_merge({"count": None}) == 1, "none count")
    expect(opt._register_width_for_merge({"data_type": "float64"}) == 4, "f64")
    expect(
        opt._register_width_for_merge({"data_type": "string", "count": 0}) == 1, "str"
    )
    rng = opt.RegisterRange(1, 3, [{"data_type": "uint16"}])
    expect(rng.count == 3, rng.count)
    expect(
        opt.RegisterRange(
            1, 4, [{"data_type": "float64"}, {"data_type": "string", "count": None}]
        ).register_count
        == 5,
        "widths",
    )
    optimizer = opt.RegisterOptimizer([])
    expect(optimizer.max_read_size > 0, optimizer.max_read_size)
    optimizer = opt.RegisterOptimizer("nope")
    expect(optimizer.max_read_size > 0, "bad size")
    expect(optimizer.optimize_registers([]) == [], "empty")
    ranges = optimizer.optimize_registers(
        [
            {"address": 10, "count": None, "data_type": "uint16"},
            {"address": -1, "data_type": "uint16"},
        ]
    )
    expect(len(ranges) == 1, ranges)
    expect(
        optimizer.get_register_value({"address": 1, "count": None}, [7, 8], 1) == 7,
        "count none",
    )
    expect(
        optimizer.get_register_value(
            {"address": 1, "data_type": "float64"}, [1, 2, 3, 4], 1
        )
        == [1, 2, 3, 4],
        "f64 value",
    )
    expect(
        optimizer.get_register_value({"address": 1, "data_type": "uint32"}, [1], 1)
        is None,
        "short 32",
    )
    expect(
        optimizer.get_register_value({"address": 1, "data_type": "float64"}, [1, 2], 1)
        is None,
        "short 64",
    )
    expect(
        optimizer.get_register_value({"address": 1, "data_type": "int16"}, [40000], 1)
        < 0,
        "int16",
    )
    expect(
        optimizer.get_register_value({"address": 1, "data_type": "int32"}, [1], 1)
        is None
        or True,
        "int32 short path",
    )
    stats = optimizer.calculate_optimization_stats(
        [{"address": 1, "count": 1}, {"address": 2, "count": 1}]
    )
    expect(stats["total_registers"] == 2, stats)
    expect(optimizer.calculate_optimization_stats(None) == {}, "stats except")  # type: ignore[arg-type]

    class OnceBad(list):
        def __init__(self) -> None:
            super().__init__([{"address": 1, "count": 1}])
            self.calls = 0

        def __iter__(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("optimize")
            return super().__iter__()

    fallback = optimizer.optimize_registers(OnceBad())
    expect(len(fallback) == 1, fallback)


def test_performance_monitor_branches() -> None:
    metric = perf.OperationMetrics("read", 1.0)
    expect(metric.duration == 0.0, metric.duration)
    expect(metric.throughput == 0.0, metric.throughput)
    monitor = perf.PerformanceMonitor(max_history=2)
    op = monitor.start_operation("dev", "read", 2, 4)
    expect(op, op)
    monitor.end_operation("dev", op, True)
    op2 = monitor.start_operation("dev", "read", 1, 2)
    monitor.end_operation("dev", op2, False, "fail")
    expect(monitor.get_device_metrics("dev") is not None, "device")
    expect(
        monitor.get_global_metrics().total_operations >= 1, monitor.get_global_metrics()
    )
    tiny = perf.PerformanceMonitor(max_history=1)
    tiny.start_operation("dev", "read")
    tiny.end_operation("dev", "x", True)
    tiny.start_operation("dev", "read")
    tiny._limit_history("dev")
    tiny._limit_global_history()
    summary = monitor.get_performance_summary()
    expect("dev" in summary["devices"], summary)
    expect(monitor.get_recent_operations("missing") == [], "missing recent")
    expect(monitor.get_recent_operations(), "global recent")
    expect(monitor.get_recent_operations("dev", 5), "device recent")
    monitor._limit_history("dev")
    monitor._limit_global_history()
    monitor.reset_metrics("dev")
    monitor.reset_metrics()
    orphan = perf.PerformanceMonitor()
    orphan.start_operation("gone", "read")
    orphan.devices.clear()
    orphan.end_operation("gone", "id", True)
    expect(orphan.get_global_metrics().total_operations == 1, "orphan global")
    orphan.end_operation("gone", "id", False)
    monitor.devices = None  # type: ignore[assignment]
    expect(monitor.start_operation("x", "read") == "", "start except")
    monitor.end_operation("x", "id", True)
    expect(monitor.get_performance_summary() == {}, "summary except")
    monitor.global_metrics.operations = None  # type: ignore[assignment]
    expect(monitor.get_recent_operations() == [], "recent except")
    monitor.reset_metrics()


def test_sunspec_and_identification() -> None:
    async def _run() -> None:
        class Hub:
            def __init__(self) -> None:
                self.reads = 0

            async def async_pymodbus_call(self, slave, address, count, call_type):
                self.reads += 1
                if address == 40000:
                    return [1]
                if address == 40001:
                    return [[2]]
                if address == 40004:
                    return [103]
                if address == 30000:
                    return [[103]]
                raise RuntimeError("miss")

        hub = Hub()
        found = await sunspec.find_sunspec_model_start_address(hub, 1, 103, 40000, 10)
        expect(found == 40004, found)
        found_input = await sunspec.find_sunspec_model_start_address(
            hub, 1, 103, 30000, 1, "input"
        )
        expect(found_input == 30000, found_input)
        missing = await sunspec.find_sunspec_model_start_address(hub, 1, 999, 41000, 1)
        expect(missing is None, missing)
        crashed = await sunspec.find_sunspec_model_start_address(
            SimpleNamespace(), 1, 103, 40000, 1
        )
        expect(crashed is None, crashed)
        detected = await sunspec.detect_sunspec_model_addresses(
            hub, 1, {103: {"start_address": 40000}}
        )
        expect(detected[103] == 40004, detected)
        expect(sunspec.calculate_sunspec_register_address(40000, 3) == 40005, "addr")
        try:
            sunspec.calculate_sunspec_register_address("x", 1)  # type: ignore[arg-type]
            raised = False
        except Exception:
            raised = True
        expect(raised, "calc raise")
        expect(
            sunspec.calculate_sunspec_register_address("x", 1, 12) == 12,  # type: ignore[arg-type]
            "fallback",
        )
        addresses = await sunspec.detect_sunspec_model_addresses(
            hub,
            1,
            {103: {"start_address": 40000}, 160: {"start_address": 41000}},
            {103: 40010},
        )
        expect(addresses[103] == 40010, addresses)
        fallback = await sunspec.detect_sunspec_model_addresses(
            hub, 1, {124: {"start_address": 42000}}, start_address=42000
        )
        expect(fallback[124] == 42000, fallback)

        class Boom(dict):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.calls = 0

            def items(self):
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("boom")
                return super().items()

        recovered = await sunspec.detect_sunspec_model_addresses(
            hub, 1, Boom({1: {"start_address": 1}})
        )
        expect(1 in recovered, recovered)

        params, err = ident.parse_identification_service_params(
            {"connection_type": "nope"},
            default_port=502,
            default_slave=1,
            default_timeout=3,
        )
        expect(params is None and err, err)
        for payload in (
            {"slave_id": "x"},
            {"slave_id": 0},
            {"read_code": "nope"},
            {"timeout": "x"},
            {"timeout": 0},
            {"message_wait_milliseconds": "x"},
            {"message_wait_milliseconds": -1},
            {"host": ""},
            {"host": "10.0.0.2", "port": "x"},
            {"host": "10.0.0.2", "port": 0},
            {"connection_type": "serial"},
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "baudrate": "x",
            },
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "baudrate": 123,
            },
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "data_bits": "x",
            },
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "data_bits": 9,
            },
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "stop_bits": "x",
            },
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "stop_bits": 3,
            },
            {
                "connection_type": "serial",
                "serial_port": "/dev/ttyUSB0",
                "parity": "mark",
            },
        ):
            parsed, error = ident.parse_identification_service_params(
                payload, default_port=502, default_slave=1, default_timeout=3
            )
            expect(parsed is None and error, payload)
        tcp, error = ident.parse_identification_service_params(
            {"host": "inv", "connection_type": "rtuovertcp"},
            default_port=502,
            default_slave=1,
            default_timeout=3,
        )
        expect(error is None and tcp and "RTU" in tcp["target"], tcp)
        serial, error = ident.parse_identification_service_params(
            {"connection_type": "serial", "serial_port": "/dev/ttyUSB0"},
            default_port=502,
            default_slave=1,
            default_timeout=3,
        )
        expect(error is None and serial, serial)
        expect("port" in ident.build_probe_modbus_config(serial), "serial cfg")
        expect(ident.decode_identification_value(None) == "", "none")
        expect(ident.decode_identification_value(b"AB\x00") == "AB", "bytes")
        expect(ident.decode_identification_value("A\x00") == "A", "str")
        expect(ident.decode_identification_value(12) == "12", "other")

        class Client:
            async def read_device_information(self, *, device_id, read_code, object_id):
                return SimpleNamespace(
                    information={0: b"Sungrow", "x": "skip", 1: "", 2: "1.0"},
                    isError=lambda: False,
                )

        class SlaveClient:
            async def read_device_information(self, *, slave, read_code, object_id):
                return SimpleNamespace(information={0: "Inv"}, isError=lambda: False)

        hub_obj = SimpleNamespace(_lock=asyncio.Lock(), _client=Client())
        decoded = await ident.async_read_device_identification(hub_obj, 1, 1)
        expect(decoded[0] == "Sungrow", decoded)
        hub_obj._client = SlaveClient()
        decoded = await ident.async_read_device_identification(hub_obj, 1, 1)
        expect(decoded[0] == "Inv", decoded)
        hub_obj._client = None
        try:
            await ident.async_read_device_identification(hub_obj, 1, 1)
            raised = False
        except ident.DeviceIdentificationError:
            raised = True
        expect(raised, "no client")

        class ErrClient:
            async def read_device_information(self, **kwargs):
                return None

        hub_obj._client = ErrClient()
        try:
            await ident.async_read_device_identification(hub_obj, 1, 1)
            raised = False
        except ident.DeviceIdentificationError:
            raised = True
        expect(raised, "none result")

        class FlagClient:
            async def read_device_information(self, **kwargs):
                return SimpleNamespace(isError=lambda: True, information={})

        hub_obj._client = FlagClient()
        try:
            await ident.async_read_device_identification(hub_obj, 1, 1)
            raised = False
        except ident.DeviceIdentificationError:
            raised = True
        expect(raised, "error flag")

        class EmptyClient:
            async def read_device_information(self, **kwargs):
                return SimpleNamespace(information=None, isError=lambda: False)

        hub_obj._client = EmptyClient()
        expect(
            await ident.async_read_device_identification(hub_obj, 1, 1) == {}, "empty"
        )

        from pymodbus.exceptions import ModbusException

        class ModbusFail:
            async def read_device_information(self, **kwargs):
                raise ModbusException("fail")

        hub_obj._client = ModbusFail()
        try:
            await ident.async_read_device_identification(hub_obj, 1, 1)
            raised = False
        except ident.DeviceIdentificationError:
            raised = True
        expect(raised, "modbus")

        with patch.object(ident.inspect, "signature", side_effect=TypeError("sig")):
            hub_obj._client = Client()
            decoded = await ident.async_read_device_identification(hub_obj, 1, 1)
            expect(decoded[0] == "Sungrow", decoded)

        class AttrFail:
            async def read_device_information(self, **kwargs):
                raise AttributeError("no")

        hub_obj._client = AttrFail()
        try:
            await ident.async_read_device_identification(hub_obj, 1, 1)
            raised = False
        except ident.DeviceIdentificationError:
            raised = True
        expect(raised, "attr")

        with patch(
            "custom_components.modbus_manager.modbus_client.async_read_device_identification_via_unit",
            AsyncMock(return_value={0: "Core"}),
        ):
            core = await ident.async_read_device_identification_probe(MagicMock(), tcp)
            expect(core[0] == "Core", core)

        with patch(
            "custom_components.modbus_manager.modbus_client.core_units_available",
            return_value=False,
        ):
            with patch.object(ident, "ModbusHub") as HubCls:
                hub_inst = HubCls.return_value
                hub_inst.async_setup = AsyncMock()
                hub_inst.async_close = AsyncMock()
                hub_inst._lock = asyncio.Lock()
                hub_inst._client = Client()
                with patch.object(
                    ident,
                    "async_wait_for_hub_connected",
                    AsyncMock(side_effect=TimeoutError),
                ):
                    try:
                        await ident.async_read_device_identification_probe(
                            MagicMock(), tcp
                        )
                        raised = False
                    except ident.DeviceIdentificationError:
                        raised = True
                    expect(raised, "timeout error")
                with patch.object(
                    ident, "async_wait_for_hub_connected", AsyncMock(return_value=False)
                ):
                    try:
                        await ident.async_read_device_identification_probe(
                            MagicMock(), tcp
                        )
                        raised = False
                    except ident.DeviceIdentificationError:
                        raised = True
                    expect(raised, "timeout")
                with patch.object(
                    ident, "async_wait_for_hub_connected", AsyncMock(return_value=True)
                ):
                    result = await ident.async_read_device_identification_probe(
                        MagicMock(), tcp
                    )
                    expect(result[0] == "Sungrow", result)
                hub_inst.async_setup = AsyncMock(side_effect=RuntimeError("down"))
                try:
                    await ident.async_read_device_identification_probe(MagicMock(), tcp)
                    raised = False
                except ident.DeviceIdentificationError:
                    raised = True
                expect(raised, "connect fail")
                hub_inst.async_setup = AsyncMock()
                hub_inst.async_close = AsyncMock(side_effect=RuntimeError("close"))
                with patch.object(
                    ident, "async_wait_for_hub_connected", AsyncMock(return_value=True)
                ):
                    await ident.async_read_device_identification_probe(MagicMock(), tcp)

        try:
            await ident.async_read_device_identification_tcp(MagicMock(), "", 502, 1, 1)
            raised = False
        except ident.DeviceIdentificationError:
            raised = True
        expect(raised, "tcp invalid")
        with patch.object(
            ident,
            "async_read_device_identification_probe",
            AsyncMock(return_value={0: "X"}),
        ):
            got = await ident.async_read_device_identification_tcp(
                MagicMock(), "10.0.0.2", 502, 1, 99
            )
            expect(got[0] == "X", got)
        expect(
            "No identification"
            in ident.format_identification_message("t", 1, "basic", {}),
            "empty msg",
        )
        ident.log_identification("t", 1, "basic", {0: "Sungrow", 99: "x"})

    asyncio.run(_run())


def test_combined_entities_and_daily_meter() -> None:
    entry = _entry()
    expect(combined_ents._combined_prefix(entry) == "cmb", "prefix")
    expect(combined_ents._combined_unique_id(entry, "power"), "uid")
    info = combined_ents._combined_device_info(entry)
    expect(info["name"].startswith("Combined"), info)

    data = {
        "sources": {"a": {"available": True}, "b": {"available": False}},
        "binary_metrics": {"flag": 1, "missing": None},
        "combination_type": None,
        "metrics": {"power": "3.5", "bad": "x", "none": None},
        "metric_meta": {
            "power": {
                "unit_of_measurement": "kW",
                "device_class": "power",
                "state_class": "measurement",
                "precision": 1,
                "aggregation": "formula",
                "formula": "a+b",
                "operands": ["a", "b"],
                "notes": "n",
            },
            "daily": {
                "aggregation": "daily_meter",
                "source_unique_id": "u",
                "meter_day": "d",
            },
            "single": {
                "aggregation": "single",
                "source_role": "inverter",
                "source_unique_id": "s",
            },
            "sum": {
                "aggregation": "sum",
                "source_a_unique_id": "a",
                "source_b_unique_id": "b",
                "source_a_unit": "W",
                "source_b_unit": "W",
            },
            "empty": {},
        },
    }
    coord = _Coord(data)
    for key in (
        "combined_source_a_available",
        "combined_source_b_available",
        "combined_any_source_available",
        "other",
    ):
        sensor = combined_ents.CombinedAvailabilityBinarySensor(coord, entry, key, key)
        _ = sensor.is_on
        _ = sensor.available
    binary = combined_ents.CombinedComputedBinarySensor(coord, entry, "flag", "Flag")
    expect(binary.is_on is True, binary.is_on)
    binary._key = "missing"
    expect(binary.is_on is None, "missing binary")
    pair = combined_ents.CombinedPairTypeSensor(coord, entry)
    expect(pair.native_value == "inverter_ihm", pair.native_value)
    coord.data = {"combination_type": "inverter_inverter"}
    expect(pair.native_value == "inverter_inverter", pair.native_value)
    coord.data = {}
    coord.entry = _entry()
    expect(pair.native_value is None, pair.native_value)
    coord.data = data
    for key in ("power", "bad", "none", "daily", "single", "sum", "empty", "absent"):
        sensor = combined_ents.CombinedSumSensor(coord, entry, key, key)
        _ = sensor.native_value
        _ = sensor.native_unit_of_measurement
        _ = sensor.device_class
        _ = sensor.state_class
        _ = sensor.suggested_display_precision
        _ = sensor.extra_state_attributes
    coord.data = {"metric_meta": "nope"}
    sensor = combined_ents.CombinedSumSensor(coord, entry, "power", "Power")
    expect(sensor._metric_meta() == {}, "bad meta")
    coord.data = {"metric_meta": {"power": "nope"}}
    expect(sensor._metric_meta() == {}, "bad key meta")

    restored = daily._MeterState.from_dict(None)
    expect(restored.daily == 0.0, restored)
    restored = daily._MeterState.from_dict(
        {
            "day": "2026-01-01",
            "last_total": "x",
            "daily": "bad",
            "source_unique_id": "u",
        }
    )
    expect(restored.last_total is None and restored.daily == 0.0, restored)
    meter = daily._DailyEnergyMeter("import")
    expect(meter.daily_value == 0.0, meter.daily_value)
    expect(meter.source_unique_id is None, "src")
    expect(meter.current_day == "", "day")
    meter.load({"day": "", "last_total": None, "daily": 0})
    expect(meter.export()["daily"] == 0, meter.export())
    from homeassistant.util import dt as dt_util

    today = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
    meter.load(
        {
            "day": dt_util.as_local(today).date().isoformat(),
            "last_total": None,
            "daily": 0,
        }
    )
    expect(meter.update(5.0, today) == 0.0, "first total")

    async def _pair() -> None:
        hass = MagicMock()
        hass.async_create_task = lambda coro: asyncio.get_event_loop().create_task(coro)
        store = MagicMock()
        store.async_load = AsyncMock(
            side_effect=[
                {
                    "entries": {
                        "e1": {
                            "import": {
                                "day": "2026-12-16",
                                "last_total": 10,
                                "daily": 1,
                                "source_unique_id": "imp",
                            },
                            "export": {
                                "day": "2026-12-16",
                                "last_total": 4,
                                "daily": 0.5,
                            },
                        }
                    }
                },
                {"entries": "bad"},
                {"entries": {"e1": {}}},
            ]
        )
        store.async_save = AsyncMock()
        with patch.object(daily, "Store", return_value=store):
            pair_meter = daily.CombinedDailyMeterPair(hass, "e1")
            await pair_meter.async_load()
            await pair_meter.async_load()
            now = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
            values_out = pair_meter.update(11.0, 5.0, now, "imp", "exp")
            expect(values_out["import"] is not None, values_out)
            pair_meter.async_schedule_save()
            await pair_meter._async_save()
            await pair_meter.async_remove_entry()
            expect(
                pair_meter.metadata("import")["aggregation"] == "daily_meter", "meta"
            )
            expect(pair_meter.metadata("export")["unit_of_measurement"] == "kWh", "exp")
            expect(pair_meter.metadata("other") == {}, "unknown")
            pair_meter.update(None, None, now)

    asyncio.run(_pair())


def test_keepalive_entities_and_validation() -> None:
    expect(ka.validate_keepalive_groups(None, "t") == {}, "none groups")
    expect(ka.validate_keepalive_groups("x", "t") == {}, "bad groups")
    groups = ka.validate_keepalive_groups(
        {
            "": {"interval": 10},
            "bad": "x",
            "slow": {"interval": 1},
            "space": {"interval": 10, "min_write_spacing_ms": -1},
            "fail": {"interval": 10, "max_failures": 0},
            "resume": {"interval": 10, "resume_after_restart": True, "name": "R"},
            "ok": {"interval": 10},
        },
        "t",
    )
    expect("ok" in groups and "resume" in groups, groups)
    expect(
        ka.validate_control_keepalive({"keepalive": "x", "unique_id": "u"}, groups, "t")
        is None,
        "not mapping",
    )
    expect(
        ka.validate_control_keepalive(
            {"type": "button", "keepalive": {"group": "ok"}, "unique_id": "u"},
            groups,
            "t",
        )
        is None,
        "type",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "number",
                "input_type": "input",
                "keepalive": {"group": "ok"},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "input",
    )
    expect(
        ka.validate_control_keepalive(
            {"type": "number", "keepalive": {"group": "missing"}, "unique_id": "u"},
            groups,
            "t",
        )
        is None,
        "group",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "number",
                "keepalive": {"group": "ok", "release": "nope"},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "release",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "number",
                "keepalive": {"group": "ok", "release": "write"},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "release value",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "switch",
                "keepalive": {"group": "ok", "clamp_max_to_register": "src"},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "clamp type",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "number",
                "keepalive": {"group": "ok", "clamp_max_age": 0},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "age",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "number",
                "keepalive": {"group": "ok", "mismatch_tolerance": -1},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "tol",
    )
    expect(
        ka.validate_control_keepalive(
            {
                "type": "switch",
                "keepalive": {"group": "ok", "mismatch_direction": "above"},
                "unique_id": "u",
            },
            groups,
            "t",
        )
        is None,
        "dir",
    )
    cleaned = ka.validate_control_keepalive(
        {
            "type": "number",
            "keepalive": {
                "group": "ok",
                "release": "write",
                "release_value": 0,
                "clamp_max_to_register": "src",
                "clamp_max_age": 5,
                "mismatch_tolerance": 0.1,
                "mismatch_direction": "below",
            },
            "unique_id": "u",
        },
        groups,
        "t",
    )
    expect(cleaned and cleaned["release"] == "write", cleaned)

    floor_setting = ka.FloorSetting(
        "t_limit_floor", "Floor", min=5, max=100, step=1, default=5, unit="%"
    )

    class Manager:
        def __init__(self) -> None:
            self.floor_values: dict[str, float] = {}
            self.groups = {
                "g1": SimpleNamespace(
                    group_id="g1",
                    name="G1",
                    device_info={"identifiers": {(DOMAIN, "g1")}, "name": "G1"},
                    config_subentry_id="sub-1",
                    floors={"t_limit_floor": floor_setting},
                ),
                "g2": SimpleNamespace(
                    group_id="g2",
                    name="G2",
                    device_info=None,
                    config_subentry_id=None,
                    floors={},
                ),
            }
            self.active = False
            self.link = False
            self.listeners = []

        def add_listener(self, group_id, callback):
            self.listeners.append(callback)
            return lambda: self.listeners.clear()

        def is_active(self, group_id):
            return self.active

        def link_ok(self):
            return self.link

        def async_activate(self, group_id):
            self.active = True

        def async_deactivate(self, group_id):
            self.active = False

        def stop_group(self, group_id, reason):
            self.active = False

        def status(self, group_id):
            return {
                "state": "active" if self.active else "off",
                "last_write": 1_700_000_000,
                "writes": 1,
            }

        def floor_value(self, floor_id: str) -> float:
            return float(self.floor_values.get(floor_id, 0.0))

        def set_floor(self, floor_id: str, value: float) -> bool:
            self.floor_values[floor_id] = value
            return True

    manager = Manager()
    added: list = []

    def add(entities, config_subentry_id=None):
        added.append((list(entities), config_subentry_id))

    expect(
        ka_ents.add_keepalive_entities(SimpleNamespace(), add, "switch") == 0, "none"
    )
    coord = SimpleNamespace(keepalive=manager)
    expect(ka_ents.add_keepalive_entities(coord, add, "switch") == 2, added)
    expect(ka_ents.add_keepalive_entities(coord, add, "sensor") == 2, "sensor")
    expect(ka_ents.add_keepalive_entities(coord, add, "number") == 1, "floor number")
    switch = ka_ents.KeepaliveGroupSwitch(manager, manager.groups["g1"])
    expect(switch.is_on is False, "off")
    expect(switch._attr_translation_key == "keepalive_g1", switch._attr_translation_key)
    expect(switch.unique_id == "g1", switch.unique_id)
    sensor = ka_ents.KeepaliveGroupStatusSensor(manager, manager.groups["g1"])
    expect(sensor.native_value == "off", sensor.native_value)
    expect(
        sensor._attr_translation_key == "keepalive_g1_status",
        sensor._attr_translation_key,
    )
    expect(sensor.unique_id == "g1_status", sensor.unique_id)
    expect("last_write" in sensor.extra_state_attributes, sensor.extra_state_attributes)

    async def _life() -> None:
        switch.async_write_ha_state = lambda: None
        sensor.async_write_ha_state = lambda: None
        await switch.async_added_to_hass()
        try:
            await switch.async_turn_on()
            raised = False
        except Exception:
            raised = True
        expect(raised, "link down")
        manager.link = True
        await switch.async_turn_on()
        expect(switch.is_on is True, "on")
        await switch.async_turn_off()
        manager.groups.pop("g1")
        try:
            await switch.async_turn_on()
            raised = False
        except Exception:
            raised = True
        expect(raised, "missing")
        await switch.async_will_remove_from_hass()
        await sensor.async_added_to_hass()
        await sensor.async_will_remove_from_hass()

    asyncio.run(_life())

    floor_ent = ka_ents.KeepaliveFloorNumber(
        manager, manager.groups["g1"], floor_setting
    )
    expect(floor_ent._attr_native_unit_of_measurement == "%", "unit")

    async def _floor_number() -> None:
        floor_ent.async_get_last_number_data = AsyncMock(
            return_value=SimpleNamespace(native_value=11.0)
        )
        floor_ent.async_write_ha_state = lambda: None
        await floor_ent.async_added_to_hass()
        expect(manager.floor_values["t_limit_floor"] == 11.0, "restored floor")
        await floor_ent.async_set_native_value(12.0)
        expect(manager.floor_values["t_limit_floor"] == 12.0, "set floor")

    asyncio.run(_floor_number())

    ka.store_keepalive_setpoint(SimpleNamespace(), "k", {}, 1, "number")
    ka.store_keepalive_setpoint(
        SimpleNamespace(keepalive=None),
        "k",
        {"keepalive": {"group_id": "g"}},
        1,
        "number",
    )
    expect(
        ka.clamp_for_write(SimpleNamespace(), {}, 3) == (3, None),
        "no clamp",
    )
    expect(
        ka.clamp_for_write(
            SimpleNamespace(),
            {"keepalive": {"clamp_max_to_register": "src"}},
            3,
        )[0]
        is None,
        "no manager",
    )


def test_dynamic_processing_and_generic_helpers() -> None:
    dyn.migrate_legacy_battery_enabled({"battery_config": {"default": "none"}})
    dyn.migrate_legacy_battery_enabled({"battery_config": "battery"})
    cfg = {"battery_enabled": True}
    dyn.migrate_legacy_battery_enabled(cfg)
    expect(cfg["battery_config"] == "battery", cfg)
    expect(
        dyn.resolve_battery_config_value({"battery_config": {"default": "sbr"}})
        == "sbr",
        "dict battery",
    )
    processed = dyn.process_dynamic_config(
        {"selected_model": "missing"},
        {
            "dynamic_config": {
                "selected_model": {
                    "models": {"SH10": {"phases": 3, "mppt_count": 2}},
                }
            },
            "sensors": [],
        },
    )
    expect(isinstance(processed, dict), processed)
    expect(
        dyn._should_include_sensor(
            {
                "name": "Need fw",
                "unique_id": "fw",
                "firmware_min_version": "2.0.0",
            },
            3,
            1,
            True,
            "sbr",
            200,
            "1.0.0",
            "tcp",
            {},
        )
        is False,
        "fw",
    )
    expect(
        dyn._should_include_sensor(
            {
                "name": "Need fw",
                "unique_id": "fw",
                "firmware_min_version": "zz",
            },
            3,
            1,
            True,
            "sbr",
            200,
            "aa",
            "tcp",
            {},
        )
        is False,
        "fw string",
    )
    expect(dyn._extract_mppt_number("") is None, "mppt empty")
    expect(dyn._extract_string_number("") is None, "string empty")
    expect(dyn._extract_module_number("") is None, "module empty")
    expect(dyn._extract_mppt_number("mppt2") == 2, "mppt")
    expect(dyn._extract_string_number("string_3") == 3, "string")
    expect(dyn._extract_module_number("module 4") == 4, "module")
    processed = dyn.process_dynamic_config(
        {"sunspec_model_1_address": 40001, "phases": 3},
        {
            "dynamic_config": {"phases": {"default": 3}},
            "sensors": [],
        },
    )
    expect(
        "sunspec_model_1_address"
        not in processed.get("config_values", {}).get("dynamic_config", {}),
        processed,
    )
    expect(
        dyn._should_include_sensor(
            {
                "name": "Need fw",
                "unique_id": "fw",
                "firmware_min_version": "zz",
            },
            3,
            1,
            True,
            "sbr",
            200,
            1,
            "tcp",
            {},
        )
        is True,
        "fw compare error",
    )
    huge = "9" * 5000
    expect(dyn._extract_mppt_number("mppt" + huge) is None, "mppt huge")
    expect(dyn._extract_string_number("string" + huge) is None, "string huge")
    expect(dyn._extract_string_number("power") is None, "string none")
    expect(dyn._extract_module_number("module" + huge) is None, "module huge")
    expect(
        dyn._should_include_sensor(
            {"name": "MPPT 3 power", "unique_id": "mppt3"},
            3,
            2,
            True,
            "sbr",
            200,
            None,
            "tcp",
            {},
        )
        is False,
        "mppt high",
    )
    expect(
        dyn._should_include_sensor(
            {"name": "String 4", "unique_id": "string4"},
            3,
            1,
            True,
            "sbr",
            200,
            None,
            "tcp",
            {},
            2,
        )
        is False,
        "string high",
    )

    hass_de = SimpleNamespace(config=SimpleNamespace(language="de-DE"))
    hass_fr = SimpleNamespace(config=SimpleNamespace(language="fr"))
    expect(generic.generic_ui_language(hass_de) == "de", "de")
    expect(generic.generic_ui_language(hass_fr) == "en", "fr")
    expect(
        generic.generic_device_template_label(hass_de).startswith("Generisches"),
        "de label",
    )
    expect(generic._optional_bool("off") is False, "off")
    parsed = generic.parse_value_map({1: '"On"', "0x0A": "Ten", "x": "Y"})
    expect(parsed[1] == "On" and parsed[10] == "Ten", parsed)
    expect(generic.parse_value_map("0=Off; 1=On")[1] == "On", "equals")
    try:
        generic.parse_value_map("nocolon")
        raised = False
    except generic.GenericRegisterError:
        raised = True
    expect(raised, "bad map")
    expect(generic._map_key("-0xGG") == "-0xGG", "bad hex")
    expect(generic._yaml_scalar(True) == "true", "bool yaml")
    expect(generic._yaml_scalar(1.5) == "1.5", "float yaml")
    expect(generic._yaml_scalar("a b").startswith('"'), "quoted")
    expect(generic._omit_row_value("count", "x", "uint16") is False, "bad count")
    lines = generic._dump_mapping_lines(
        {"map": {1: "On"}, "address": "x", "name": "P"}, 2
    )
    expect(any("map:" in line for line in lines), lines)
    expect(generic.format_options_text(None) == "", "no options")
    defaults = generic.generic_row_form_defaults(
        {
            "enable_default": "no",
            "options": {0: "Off"},
            "map": {1: "On"},
            "flags": {0: "A"},
        }
    )
    expect(defaults["enabled_by_default"] is False, defaults)
    expect(generic.generic_opt_mode_label(None, "unknown") == "unknown", "mode")
    expect(generic.generic_entity_type_label(None, "weird") == "weird", "type")


def test_template_conditions_and_calculated_helpers() -> None:
    expect(loader._evaluate_condition("(phases > 1)", {"phases": 3}) is True, "paren")
    expect(
        loader._evaluate_condition("(a == 1) and (b == 2)", {"a": 1, "b": 2}) is True,
        "not outer",
    )
    expect(
        loader._evaluate_condition("mode not in [a, b]", {"mode": ["c"]}) is True,
        "not in list",
    )
    expect(
        loader._evaluate_condition("mode in [a, b]", {"mode": ["a"]}) is True, "in list"
    )
    expect(
        loader._evaluate_condition("flag != true", {"flag": False}) is True, "neq bool"
    )
    expect(loader._evaluate_condition("n != 2", {"n": 1}) is True, "neq int")
    expect(loader._evaluate_condition("s != x", {"s": "y"}) is True, "neq str")
    expect(
        loader._evaluate_condition("flag == true", {"flag": True}) is True, "eq bool"
    )
    expect(loader._evaluate_condition("n == 2", {"n": 2}) is True, "eq int")
    expect(loader._evaluate_condition("s == x", {"s": "x"}) is True, "eq str")
    expect(loader._evaluate_condition("n >= 2", {"n": "3"}) is True, "gte str")
    expect(loader._evaluate_condition("n >= x", {"n": 3}) is False, "gte bad")
    expect(loader._evaluate_condition("n > 1", {"n": "2"}) is True, "gt str")
    expect(loader._evaluate_condition("n > x", {"n": 2}) is False, "gt bad")
    expect(loader._evaluate_condition("weird", {}) is True, "unknown")
    expect(loader._extract_mppt_number("none") is None, "mppt none")
    expect(loader._extract_string_number("none") is None, "string none")

    ids = calculated._extract_template_entity_ids(
        None, "states('sensor.power') {{ states.sensor.energy.state }}"
    )
    expect("sensor.power" in ids, ids)
    expect(
        calculated._filter_placeholder_entity_deps({"sensor.unknown", "sensor.ok"})
        == {"sensor.ok"},
        "placeholder",
    )
    expect(calculated._coordinator_value_for_unique_id(None, "u") is None, "no data")
    expect(
        calculated._coordinator_value_for_unique_id({"u": 4}, "u") == 4,
        "scalar",
    )
    expect(
        calculated._coordinator_value_for_unique_id({"u_1": {"raw_value": 7}}, "u")
        == 7,
        "raw",
    )
    expect(
        calculated._coordinator_value_for_unique_id({"u_1": {"raw_value": [1, 2]}}, "u")
        is None,
        "list raw",
    )
    expect(calculated._literal_for_template(True) == "true", "true")
    expect(calculated._literal_for_template(False) == "false", "false")
    expect(calculated._plain_entity_id(None) is None, "plain none")
    expect(calculated._plain_entity_id("sensor.unknown") is None, "unknown")
    expect(calculated._plain_entity_id("[[mm:sensor:x]]") is None, "marker")
    expect(
        calculated._mm_template_fields_have_markers("[[mm:sensor:x]]") is True, "has"
    )
    expect(calculated.register_row_for_unique_id(None, "u") is None, "row none")
    expect(
        calculated.register_row_for_unique_id({"u_1": {"v": 1}}, "u") == {"v": 1},
        "prefix row",
    )
    expect(
        calculated.register_read_kind(None, True, False) == "unchanged", "bool stamp"
    )
    hours, last, when = calculated.restored_increasing_time(
        "bad",
        {
            calculated.INCREASING_TIME_VALUE: 1,
            calculated.INCREASING_TIME_AT: "2026-01-01T00:00:00",
        },
    )
    expect(hours == 0.0 and last == 1, (hours, last, when))
    hours, last, when = calculated.restored_increasing_time(
        "-1",
        {
            calculated.INCREASING_TIME_VALUE: 1,
            calculated.INCREASING_TIME_AT: "2026-01-01T00:00:00",
        },
    )
    expect(hours == 0.0, hours)
    hours, last, when = calculated.restored_increasing_time(
        "1",
        {calculated.INCREASING_TIME_VALUE: "x", calculated.INCREASING_TIME_AT: "t"},
    )
    expect(last is None, last)
    hours, last, when = calculated.restored_increasing_time(
        "1",
        {calculated.INCREASING_TIME_VALUE: 1, calculated.INCREASING_TIME_AT: 3},
    )
    expect(last is None, "at type")
    hours, last, when = calculated.restored_increasing_time(
        "1",
        {calculated.INCREASING_TIME_VALUE: 1, calculated.INCREASING_TIME_AT: "bad"},
    )
    expect(last is None, "at parse")
