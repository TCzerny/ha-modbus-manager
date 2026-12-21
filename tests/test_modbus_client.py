"""Modbus transport and identify I/O. No device is required."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.exceptions import HomeAssistantError

from custom_components.modbus_manager import modbus_client as mc
from custom_components.modbus_manager.device_identification import (
    DeviceIdentificationError,
)


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _entry(data: dict | None = None, options: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        data=data or {},
        options=options or {},
        title="Hub",
        entry_id="entry-1",
    )


class _Unit:
    """Stand-in for a Core Modbus unit."""

    def __init__(self, *, fail: Exception | None = None, ident=None) -> None:
        self.fail = fail
        self.ident = ident
        self.calls: list[tuple] = []
        self.spacing = None
        self.timeout = None
        self.delay = None

    def set_message_spacing(self, value: float) -> None:
        self.spacing = value

    def require_timeout(self, value: float) -> None:
        self.timeout = value

    def require_connect_delay(self, value: float) -> None:
        self.delay = value

    async def _maybe(self, name: str, *args):
        self.calls.append((name, *args))
        if self.fail:
            raise self.fail
        return args

    async def read_holding_registers(self, address: int, count: int):
        await self._maybe("holding", address, count)
        return [11, 12][:count]

    async def read_input_registers(self, address: int, count: int):
        await self._maybe("input", address, count)
        return [21]

    async def read_coils(self, address: int, count: int):
        await self._maybe("coils", address, count)
        return [True, False][:count]

    async def read_discrete_inputs(self, address: int, count: int):
        await self._maybe("discrete", address, count)
        return [False]

    async def write_registers(self, address: int, values: list[int]) -> None:
        await self._maybe("write_registers", address, tuple(values))

    async def write_register(self, address: int, value: int) -> None:
        await self._maybe("write_register", address, value)

    async def write_coils(self, address: int, values: list[bool]) -> None:
        await self._maybe("write_coils", address, tuple(values))

    async def write_coil(self, address: int, value: bool) -> None:
        await self._maybe("write_coil", address, value)

    async def read_device_identification(self):
        await self._maybe("ident")
        return self.ident


class _Temp:
    def __init__(self, unit: _Unit) -> None:
        self.unit = unit

    async def __aenter__(self) -> _Unit:
        return self.unit

    async def __aexit__(self, *_exc: object) -> None:
        return None


class _Hub:
    def __init__(self, hass: object, config: dict) -> None:
        self.hass = hass
        self.config = config
        self.closed = False
        self.close_error: Exception | None = None
        self.setup_error: Exception | None = None
        self.pb_result = SimpleNamespace(registers=[7])
        self.pymodbus_result = [1, 2]

    async def async_setup(self) -> None:
        if self.setup_error:
            raise self.setup_error

    async def async_close(self) -> None:
        if self.close_error:
            raise self.close_error
        self.closed = True

    async def async_pb_call(self, slave_id: int, address: int, value, call_type: str):
        return self.pb_result

    async def async_pymodbus_call(self, slave_id, address, count, call_type):
        return self.pymodbus_result


def test_tls_and_slave_ids() -> None:
    """TLS flags and unit-id collection follow the stored entry."""
    expect(mc.tls_requested(None) is False)
    expect(mc.tls_requested({}) is False)
    expect(mc.tls_requested({"tls": True}) is True)
    expect(mc.tls_requested({"tls": False}) is False)
    expect(mc.tls_requested({"tls": "yes"}) is True)
    expect(mc.tls_requested({"tls": "OFF"}) is False)
    expect(mc.tls_requested({"hub": {"tls": "1"}}) is True)
    expect(mc.tls_requested({"tls": None, "hub": {}}) is False)

    entry = _entry(
        {
            "slave_id": "",
            "battery_slave_id": "nope",
            "devices": ["skip", {"slave_id": "4"}, {"slave_id": None}],
        }
    )
    expect(mc.slave_ids_for_entry(entry) == [4])
    expect(mc.slave_ids_for_entry(_entry({"slave_id": "bad"})) == [1])
    rich = _entry(
        {
            "slave_id": "2",
            "battery_slave_id": 200,
            "devices": [{"slave_id": 2}, {"slave_id": "9"}],
        }
    )
    expect(mc.slave_ids_for_entry(rich) == [2, 9, 200])
    expect(mc.slave_ids_for_entry(_entry({"devices": "nope"})) == [1])


def test_connection_params() -> None:
    """Entry and probe payloads build TCP, TLS, RTU-over-TCP, and serial params."""
    tcp = mc.connection_params_from_entry(_entry({"host": "10.0.0.2", "port": 1502}))
    expect(type(tcp).__name__ == "ModbusTcpParams")
    expect(tcp.host == "10.0.0.2" and tcp.port == 1502 and tcp.framer == "socket")

    rtu = mc.connection_params_from_entry(
        _entry({"type": "rtuovertcp", "hub": {"host": "h", "port": "503"}})
    )
    expect(rtu.framer == "rtu" and rtu.host == "h" and rtu.port == 503)

    tls = mc.connection_params_from_entry(_entry({"host": "h", "tls": "on"}))
    expect(type(tls).__name__ == "ModbusTlsParams")
    expect(tls.verify is False and tls.check_hostname is False)

    serial = mc.connection_params_from_entry(
        _entry(
            {
                "modbus_type": "serial",
                "parity": "mark",
                "stop_bits": 3,
                "data_bits": 5,
                "hub": {"port": "/dev/ttyS0", "baudrate": 19200},
            }
        )
    )
    expect(type(serial).__name__ == "ModbusSerialParams")
    expect(serial.device == "/dev/ttyS0")
    expect(serial.parity == "N" and serial.bytesize == 8 and serial.stopbits == 1)
    expect(serial.baudrate == 19200)

    from_hub = mc.connection_params_from_entry(
        _entry(
            {
                "hub": {
                    "type": "serial",
                    "parity": "E",
                    "stopbits": 2,
                    "bytesize": 7,
                    "baudrate": 9600,
                }
            }
        )
    )
    expect(from_hub.device == "/dev/ttyUSB0")
    expect(from_hub.parity == "E" and from_hub.bytesize == 7 and from_hub.stopbits == 2)

    probe_serial = mc.connection_params_from_probe(
        {
            "connection_type": "serial",
            "serial_port": "/dev/ttyUSB1",
            "parity_name": "odd",
            "data_bits": 7,
            "stop_bits": 2,
        }
    )
    expect(probe_serial.device == "/dev/ttyUSB1" and probe_serial.parity == "O")
    probe_bad = mc.connection_params_from_probe(
        {"connection_type": "serial", "serial_port": "/dev/ttyUSB1", "parity_name": "z"}
    )
    expect(probe_bad.parity == "N" and probe_bad.baudrate == 9600)
    probe_tls = mc.connection_params_from_probe(
        {"connection_type": "tls", "host": "h", "port": 802}
    )
    expect(type(probe_tls).__name__ == "ModbusTlsParams")
    probe_flag = mc.connection_params_from_probe({"host": "h", "tls": True})
    expect(type(probe_flag).__name__ == "ModbusTlsParams")
    probe_rtu = mc.connection_params_from_probe(
        {"connection_type": "rtuovertcp", "host": "h"}
    )
    expect(probe_rtu.framer == "rtu" and probe_rtu.port == 502)


def test_core_units_available_import_failure() -> None:
    """A core without modbus_connection stays on the hub fallback."""
    expect(mc.core_units_available() is True)
    with patch.dict(sys.modules, {"modbus_connection": None}):
        expect(mc.core_units_available() is False)


def test_core_unit_reads_and_writes() -> None:
    """Every call type on the Core unit backend is translated."""

    async def _run() -> None:
        unit = _Unit()
        units: dict[int, _Unit] = {}

        def _get_unit(_hass, _entry, _params, slave_id: int) -> _Unit:
            units[slave_id] = unit
            return unit

        entry = _entry(
            {
                "host": "10.0.0.5",
                "message_wait_milliseconds": "bad",
                "timeout": "bad",
                "delay": "bad",
            }
        )
        transport = mc.ModbusTransport(SimpleNamespace(), entry)
        with patch(
            "homeassistant.components.modbus.async_get_unit",
            side_effect=_get_unit,
        ):
            holding = await transport.async_pb_call(
                1, 10, 2, mc.CALL_TYPE_REGISTER_HOLDING
            )
            again = await transport.async_pb_call(
                1, 10, 1, mc.CALL_TYPE_REGISTER_HOLDING
            )
            inputs = await transport.async_pb_call(1, 3, 1, mc.CALL_TYPE_REGISTER_INPUT)
            coils = await transport.async_pb_call(1, 4, 2, mc.CALL_TYPE_COIL)
            discrete = await transport.async_pb_call(1, 5, 1, mc.CALL_TYPE_DISCRETE)
            wrote = await transport.async_pb_call(
                1, 6, [1, 2], mc.CALL_TYPE_WRITE_REGISTERS
            )
            wrote_one = await transport.async_pb_call(
                1, 7, 9, mc.CALL_TYPE_WRITE_REGISTERS
            )
            reg_list = await transport.async_pb_call(
                1, 8, [3, 4], mc.CALL_TYPE_WRITE_REGISTER
            )
            reg_one = await transport.async_pb_call(
                1, 9, 5, mc.CALL_TYPE_WRITE_REGISTER
            )
            coil_list = await transport.async_pb_call(
                1, 10, [1, 0], mc.CALL_TYPE_WRITE_COILS
            )
            coil_one = await transport.async_pb_call(1, 11, 1, mc.CALL_TYPE_WRITE_COIL)
            coils_one = await transport.async_pb_call(
                1, 12, True, mc.CALL_TYPE_WRITE_COILS
            )
            coil_bits = await transport.async_pb_call(
                1, 13, [True], mc.CALL_TYPE_WRITE_COIL
            )
            unknown = await transport.async_pb_call(1, 14, 1, "not-a-type")
        expect(holding.registers == [11, 12])
        expect(again.registers == [11])
        expect(len(units) == 1)
        expect(inputs.registers == [21])
        expect(coils.bits == [True, False] and coils.registers == [])
        expect(discrete.bits == [False])
        expect(wrote is True and wrote_one is True)
        expect(reg_list is True and reg_one is True)
        expect(coil_list is True and coil_one is True)
        expect(coils_one is True and coil_bits is True)
        expect(unknown is None)
        expect(unit.spacing == mc.DEFAULT_MESSAGE_WAIT_MS / 1000.0)
        expect(unit.timeout == float(mc.DEFAULT_TIMEOUT))
        expect(unit.delay is None)
        expect(transport.is_connected() is True)
        expect(await transport.async_ensure_connected(1) is True)
        await transport.async_close()
        names = [call[0] for call in unit.calls]
        expect("write_register" in names and "write_coil" in names)

        class _Quiet:
            async def read_holding_registers(self, address: int, count: int):
                return [11]

        paced_unit = _Unit()
        paced = mc.ModbusTransport(
            SimpleNamespace(),
            _entry({"host": "h", "message_wait_milliseconds": 250, "delay": 2}),
        )

        def _paced(_hass, _entry, _params, slave_id: int) -> _Unit:
            return paced_unit

        with patch(
            "homeassistant.components.modbus.async_get_unit", side_effect=_paced
        ):
            await paced.async_pb_call(3, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING)
        expect(paced_unit.spacing == 0.25)
        expect(paced_unit.timeout == float(mc.DEFAULT_TIMEOUT))
        expect(paced_unit.delay == 2.0)

        quiet = mc.ModbusTransport(SimpleNamespace(), _entry({"host": "h", "delay": 1}))
        with patch(
            "homeassistant.components.modbus.async_get_unit",
            return_value=_Quiet(),
        ):
            quiet_words = await quiet.async_pb_call(
                3, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING
            )
        expect(quiet_words.registers == [11])

        failing = _Unit(fail=RuntimeError("down"))
        broken = mc.ModbusTransport(
            SimpleNamespace(), _entry({"host": "h", "delay": 0})
        )

        def _fail(_hass, _entry, _params, slave_id: int) -> _Unit:
            return failing

        with patch("homeassistant.components.modbus.async_get_unit", side_effect=_fail):
            expect(
                await broken.async_pb_call(1, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING)
                is None
            )

        missing = mc.ModbusTransport(SimpleNamespace(), None)
        try:
            await missing.async_pb_call(1, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING)
            raised = False
        except RuntimeError:
            raised = True
        expect(raised, "core transport without an entry")

        hub = _Hub(SimpleNamespace(), {})
        legacy = mc.ModbusTransport(SimpleNamespace(), _entry({"host": "h"}), hub=hub)
        try:
            legacy._unit_for(1)
            unit_raised = False
        except RuntimeError:
            unit_raised = True
        expect(unit_raised, "hub backend has no unit lookup")
        expect(await legacy.async_pb_call(1, 0, 1, "holding") is hub.pb_result)
        expect(legacy.last_failure_keeps_last_value is False, "hub success")
        hub.pb_result = SimpleNamespace(exception_code=4, registers=[])
        expect(await legacy.async_pb_call(1, 0, 1, "holding") is hub.pb_result)
        expect(legacy.last_failure_keeps_last_value is True, "hub 0x04 pdu")

        async def _raise_04(*_args, **_kwargs):
            raise type("ServerDeviceFailureError", (Exception,), {})("0x04")

        hub.async_pb_call = _raise_04
        try:
            await legacy.async_pb_call(1, 0, 1, "holding")
            raised_04 = False
        except Exception:
            raised_04 = True
        expect(raised_04, "hub 0x04 still raises")
        expect(legacy.last_failure_keeps_last_value is True, "hub 0x04 raise")
        legacy._hub = None
        await legacy.async_close()

    asyncio.run(_run())


def test_hub_backend_connect_and_sunspec() -> None:
    """The hub fallback delegates connect, close, and SunSpec reads."""

    async def _run() -> None:
        hub = _Hub(SimpleNamespace(), {})
        transport = mc.ModbusTransport(
            SimpleNamespace(), _entry({"host": "h"}), hub=hub
        )
        with (
            patch(
                "custom_components.modbus_manager.device_utils.hub_is_connected",
                return_value=True,
            ),
            patch(
                "custom_components.modbus_manager.device_utils.async_ensure_hub_connected",
                return_value=False,
            ),
        ):
            expect(transport.is_connected() is True)
            expect(await transport.async_ensure_connected(1) is False)
        await transport.async_close()
        expect(hub.closed is True)

        hub.pymodbus_result = None
        expect(await transport.async_pymodbus_call(1, 0, 1, "holding") is None)
        hub.pymodbus_result = [4, 5]
        expect(await transport.async_pymodbus_call(1, 0, 2, "holding") == [4, 5])
        hub.pymodbus_result = SimpleNamespace(registers=[8])
        expect(await transport.async_pymodbus_call(1, 0, 1, "holding") == [8])
        hub.pymodbus_result = SimpleNamespace(registers=None)
        expect(await transport.async_pymodbus_call(1, 0, 1, "holding") is None)
        hub.pymodbus_result = SimpleNamespace()
        expect(await transport.async_pymodbus_call(1, 0, 1, "holding") is None)

        core = mc.ModbusTransport(SimpleNamespace(), _entry({"host": "h"}))
        unit = _Unit()
        with patch(
            "homeassistant.components.modbus.async_get_unit",
            return_value=unit,
        ):
            words = await core.async_pymodbus_call(
                1, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING
            )
            unit.fail = RuntimeError("x")
            empty = await core.async_pymodbus_call(
                1, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING
            )
            expect(core.last_failure_keeps_last_value is False, "timeout flag")
            unit.fail = type("ServerDeviceFailureError", (Exception,), {})("0x04")
            kept = await core.async_pb_call(1, 0, 1, mc.CALL_TYPE_REGISTER_HOLDING)
            expect(kept is None)
            expect(core.last_failure_keeps_last_value is True, "0x04 flag")
        expect(words == [11])
        expect(empty is None)
        bare = SimpleNamespace()
        with patch.object(core, "async_pb_call", return_value=bare):
            expect(await core.async_pymodbus_call(1, 0, 1, "holding") is None)

    asyncio.run(_run())


def test_setup_probe() -> None:
    """Setup reads the given template register and rejects a silent bus."""

    async def _run() -> None:
        both = mc.SetupProbe(0, 1, ("holding", "input"))
        expect(
            await mc.ModbusTransport(SimpleNamespace(), None).async_setup_probe(both)
            is False
        )
        entry = _entry({"host": "h", "slave_id": 2})
        transport = mc.ModbusTransport(SimpleNamespace(), entry)
        with patch.object(
            transport,
            "async_pb_call",
            side_effect=[SimpleNamespace(registers=[1]), SimpleNamespace(registers=[])],
        ):
            expect(await transport.async_setup_probe(both) is True)
        with patch.object(
            transport,
            "async_pb_call",
            side_effect=[None, SimpleNamespace(registers=[2])],
        ):
            expect(await transport.async_setup_probe(both) is True)
        with patch.object(
            transport,
            "async_pb_call",
            side_effect=[SimpleNamespace(registers=[]), SimpleNamespace()],
        ):
            expect(await transport.async_setup_probe(both) is False)

        calls: list[tuple] = []

        async def _input_only(slave, address, count, call_type):
            calls.append((slave, address, count, call_type))
            return SimpleNamespace(registers=[4])

        with patch.object(transport, "async_pb_call", side_effect=_input_only):
            sungrow = mc.SetupProbe(4999, 1, ("input",))
            expect(await transport.async_setup_probe(sungrow) is True)
        expect(calls == [(2, 4999, 1, "input")])

        calls.clear()
        with patch.object(transport, "async_pb_call", side_effect=_input_only):
            expect(await transport.async_setup_probe(sungrow, slave_id=71) is True)
        expect(calls == [(71, 4999, 1, "input")])

    asyncio.run(_run())


def test_create_transport_core_and_tls_guard() -> None:
    """Core units are opened per slave. TLS without them is refused."""

    async def _run() -> None:
        seen: list[int] = []

        def _get_unit(_hass, _entry, _params, slave_id: int) -> _Unit:
            seen.append(slave_id)
            return _Unit()

        entry = _entry(
            {"host": "h", "slave_id": 1, "battery_slave_id": 200, "tls": True}
        )
        with patch(
            "homeassistant.components.modbus.async_get_unit", side_effect=_get_unit
        ):
            transport = await mc.async_create_modbus_transport(SimpleNamespace(), entry)
        expect(transport.uses_core_units is True)
        expect(seen == [1, 200])

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch.object(mc, "tls_requested", return_value=True),
        ):
            try:
                await mc.async_create_modbus_transport(SimpleNamespace(), entry)
                refused = False
            except HomeAssistantError:
                refused = True
        expect(refused, "TLS needs Core units")

    asyncio.run(_run())


def test_create_transport_hub_fallback() -> None:
    """The hub fallback reuses a live hub and rebuilds a stale one."""

    async def _run() -> None:
        hass = SimpleNamespace(data={})
        entry = _entry(
            {"host": "10.1.1.1", "port": 502, "request_delay": 77, "modbus_type": "tcp"}
        )
        live = _Hub(hass, {})
        hass.data[mc.DOMAIN] = {f"global_hub_{entry.data['host']}_502": live}
        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch(
                "custom_components.modbus_manager.device_utils.hub_is_connected",
                return_value=True,
            ),
        ):
            reused = await mc.async_create_modbus_transport(hass, entry)
        expect(reused._hub is live)

        wrapped = SimpleNamespace(_hub=live, uses_core_units=False)
        core_like = SimpleNamespace(uses_core_units=True)
        hass.data[mc.DOMAIN] = {f"global_hub_{entry.data['host']}_502": core_like}
        created: list[_Hub] = []

        class _Factory:
            def __call__(self, hass_arg, config):
                hub = _Hub(hass_arg, config)
                created.append(hub)
                return hub

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _Factory()),
            patch(
                "custom_components.modbus_manager.device_utils.hub_is_connected",
                return_value=False,
            ),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            built = await mc.async_create_modbus_transport(hass, entry)
        expect(built._hub is created[-1])
        expect(created[-1].config["message_wait_milliseconds"] == 77)
        expect(
            hass.data[mc.DOMAIN][f"global_hub_{entry.data['host']}_502"] is created[-1]
        )

        stale = _Hub(hass, {})
        stale.close_error = RuntimeError("close")
        hass.data[mc.DOMAIN] = {
            f"global_hub_{entry.data['host']}_502": SimpleNamespace(_hub=stale)
        }
        created.clear()
        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _Factory()),
            patch(
                "custom_components.modbus_manager.device_utils.hub_is_connected",
                return_value=False,
            ),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=False,
            ),
        ):
            timed = await mc.async_create_modbus_transport(hass, entry)
        expect(timed.uses_core_units is False)

        created.clear()

        class _Boom(_Factory):
            def __call__(self, hass_arg, config):
                hub = super().__call__(hass_arg, config)
                hub.setup_error = RuntimeError("setup")
                return hub

        hass.data[mc.DOMAIN] = {}
        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _Boom()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            try:
                await mc.async_create_modbus_transport(hass, entry)
                setup_failed = False
            except RuntimeError:
                setup_failed = True
        expect(setup_failed, "setup errors propagate")
        expect(wrapped._hub is live)

    asyncio.run(_run())


def test_device_identification_via_unit() -> None:
    """FC43 decodes object ids and wraps transport failures."""

    async def _run() -> None:
        unit = _Unit(ident={0: b"Sungrow\x00", "bad": "x", 2: "", 1: "A1"})

        def _temp(_hass, _params, _slave):
            return _Temp(unit)

        params = {
            "slave_id": 1,
            "host": "h",
            "connection_type": "tcp",
            "read_code": 4,
            "timeout": 2,
            "message_wait_milliseconds": 100,
            "target": "inverter",
        }
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            side_effect=_temp,
        ):
            decoded = await mc.async_read_device_identification_via_unit(
                SimpleNamespace(), params
            )
        expect(decoded == {0: "Sungrow", 1: "A1"})
        expect(unit.timeout == 2.0 and unit.spacing == 0.1)

        quiet = _Unit(ident=None)
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(quiet),
        ):
            expect(
                await mc.async_read_device_identification_via_unit(
                    SimpleNamespace(),
                    {"slave_id": 1, "host": "h", "read_code": 1},
                )
                == {}
            )

        class _NoPacing:
            def __init__(self) -> None:
                self.ident = {}

            async def read_device_identification(self):
                return self.ident

        bare = _NoPacing()
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(bare),
        ):
            expect(
                await mc.async_read_device_identification_via_unit(
                    SimpleNamespace(),
                    {
                        "slave_id": 1,
                        "host": "h",
                        "timeout": 1,
                        "message_wait_milliseconds": 5,
                    },
                )
                == {}
            )

        failing = _Unit()
        failing.fail = DeviceIdentificationError("nope")
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(failing),
        ):
            try:
                await mc.async_read_device_identification_via_unit(
                    SimpleNamespace(), {"slave_id": 1, "host": "h"}
                )
                saw = None
            except DeviceIdentificationError as err:
                saw = err
        expect(isinstance(saw, DeviceIdentificationError))

        failing.fail = RuntimeError("down")
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(failing),
        ):
            try:
                await mc.async_read_device_identification_via_unit(
                    SimpleNamespace(), {"slave_id": 1, "host": "h", "target": "meter"}
                )
                wrapped = None
            except DeviceIdentificationError as err:
                wrapped = err
        expect(wrapped is not None and "meter" in str(wrapped))

    asyncio.run(_run())


def test_temporary_reader_and_connection_check() -> None:
    """Temporary reads and the one-register check cover both backends."""

    async def _run() -> None:
        unit = _Unit()

        def _temp(_hass, _params, _slave):
            return _Temp(unit)

        params = {
            "host": "h",
            "port": 502,
            "modbus_type": "tcp",
            "timeout": 3,
            "message_wait_milliseconds": 40,
            "slave_id": 1,
        }
        unit_opens: list[int] = []

        def _temp_counting(_hass, _params, slave):
            unit_opens.append(int(slave))
            return _Temp(unit)

        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            side_effect=_temp_counting,
        ):
            async with mc.TemporaryRegisterReader(SimpleNamespace(), params) as reader:
                holding = await reader.async_read(1, 0, 1, "holding")
                inputs = await reader.async_read(1, 1, 1, "input")
            expect(unit_opens == [1])
            unit.fail = RuntimeError("down")
            async with mc.TemporaryRegisterReader(SimpleNamespace(), params) as reader:
                failed = await reader.async_read(1, 0, 1, "holding")
                failed_out = await reader.async_read_outcome(1, 0, 1, "holding")
        expect(holding == [11] and inputs == [21] and failed is None)
        expect(failed_out == (None, False))

        class _Refuse(Exception):
            exception_code = 2

        unit.fail = _Refuse()
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            side_effect=_temp_counting,
        ):
            async with mc.TemporaryRegisterReader(SimpleNamespace(), params) as reader:
                refused = await reader.async_read_outcome(1, 0, 1, "input")
        expect(refused == (None, True))
        expect(mc.read_was_refused(_Refuse()) is True)
        busy = type("ServerDeviceBusyError", (Exception,), {"exception_code": 6})()
        expect(mc.read_was_refused(busy) is False)

        class _Bare:
            async def read_holding_registers(self, address: int, count: int):
                return [11]

        bare = _Bare()
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(bare),
        ):
            async with mc.TemporaryRegisterReader(
                SimpleNamespace(),
                {"host": "h", "timeout": 1, "message_wait_milliseconds": 5},
            ) as reader:
                expect(await reader.async_read(1, 0, 1, "holding") == [11])

        with patch.object(mc, "core_units_available", return_value=False):
            reader = mc.TemporaryRegisterReader(
                SimpleNamespace(), {"host": "h", "connection_type": "serial"}
            )
            try:
                await reader.__aenter__()
                serial_refused = False
            except RuntimeError:
                serial_refused = True
            expect(serial_refused, "serial identify is not the hub probe")
            expect(await reader.async_read(1, 0, 1, "holding") is None)

        created: list[_Hub] = []

        class _Factory:
            def __call__(self, hass_arg, config):
                hub = _Hub(hass_arg, config)
                created.append(hub)
                return hub

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _Factory()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            async with mc.TemporaryRegisterReader(
                SimpleNamespace(),
                {"host": "h", "modbus_type": "rtu_over_tcp", "slave": 4},
            ) as reader:
                words = await reader.async_read(4, 0, 1, "holding")
                created[-1].pb_result = None
                empty = await reader.async_read(4, 1, 1, "input")
                created[-1].pb_result = SimpleNamespace()
                missing = await reader.async_read(4, 2, 1, "holding")
            expect(words == [7] and empty is None and missing is None)
            expect(created[-1].config["type"] == "rtuovertcp")
            expect(created[-1].closed is True)

        created.clear()

        class _CloseBoom(_Factory):
            def __call__(self, hass_arg, config):
                hub = super().__call__(hass_arg, config)
                hub.close_error = RuntimeError("close")
                return hub

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _CloseBoom()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            async with mc.TemporaryRegisterReader(SimpleNamespace(), {"host": "h"}):
                pass

    asyncio.run(_run())


def test_one_register_and_serial_hub() -> None:
    """The connection check reads the given register on TCP and serial."""

    async def _run() -> None:
        both = mc.SetupProbe(0, 1, ("holding", "input"))
        unit = _Unit()

        def _temp(_hass, _params, _slave):
            return _Temp(unit)

        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            side_effect=_temp,
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), {"host": "h", "slave": 3}, both
                )
                is True
            )

        unit.holding_empty = True

        class _EmptyHolding(_Unit):
            async def read_holding_registers(self, address: int, count: int):
                return []

        empty = _EmptyHolding()
        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(empty),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), {"host": "h", "connection_type": "rtu"}, both
                )
                is True
            )

        class _Silent(_Unit):
            async def read_holding_registers(self, address: int, count: int):
                return []

            async def read_input_registers(self, address: int, count: int):
                return []

        with patch(
            "homeassistant.components.modbus.async_get_temporary_unit",
            return_value=_Temp(_Silent()),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), {"host": "h"}, both
                )
                is False
            )

        class _BoomReader:
            async def __aenter__(self):
                raise RuntimeError("open")

            async def __aexit__(self, *_exc):
                return None

        with patch.object(
            mc, "TemporaryRegisterReader", lambda *_a, **_k: _BoomReader()
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), {"host": "h", "modbus_type": "tcp"}, both
                )
                is False
            )

        serial_params = {
            "connection_type": "serial",
            "port": "/dev/ttyUSB9",
            "parity": "mark",
            "slave_id": 1,
        }
        with (
            patch.object(mc, "core_units_available", return_value=True),
            patch(
                "homeassistant.components.modbus.async_get_temporary_unit",
                return_value=_Temp(_Unit()),
            ),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), serial_params, both
                )
                is True
            )

        created: list[_Hub] = []

        class _Factory:
            def __call__(self, hass_arg, config):
                hub = _Hub(hass_arg, config)
                created.append(hub)
                return hub

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _Factory()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), dict(serial_params), both
                )
                is True
            )
        expect(created[-1].config["type"] == "serial")
        expect(created[-1].config["parity"] == "N")
        expect(created[-1].closed is True)

        created.clear()

        class _InputOnly(_Hub):
            def __init__(self, hass, config):
                super().__init__(hass, config)
                self._calls = 0

            async def async_pb_call(self, slave_id, address, value, call_type):
                self._calls += 1
                if self._calls == 1:
                    return SimpleNamespace(registers=[])
                return SimpleNamespace(registers=[3])

        class _InputFactory:
            def __call__(self, hass_arg, config):
                hub = _InputOnly(hass_arg, config)
                created.append(hub)
                return hub

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _InputFactory()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=False,
            ),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), dict(serial_params), both
                )
                is False
            )

        created.clear()

        class _SilentFactory:
            def __call__(self, hass_arg, config):
                hub = _Hub(hass_arg, config)
                hub.pb_result = SimpleNamespace(registers=[])
                created.append(hub)
                return hub

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _SilentFactory()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), dict(serial_params), both
                )
                is False
            )

        class _SetupBoom(_Hub):
            async def async_setup(self) -> None:
                raise RuntimeError("setup")

        class _BoomFactory:
            def __call__(self, hass_arg, config):
                return _SetupBoom(hass_arg, config)

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _BoomFactory()),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), dict(serial_params), both
                )
                is False
            )

        class _CloseBoom(_Hub):
            async def async_pb_call(self, *args):
                return SimpleNamespace(registers=[1])

            async def async_close(self) -> None:
                raise RuntimeError("close")

        class _CloseFactory:
            def __call__(self, hass_arg, config):
                return _CloseBoom(hass_arg, config)

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _CloseFactory()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(), dict(serial_params), both
                )
                is True
            )

        with (
            patch.object(mc, "core_units_available", return_value=False),
            patch("homeassistant.components.modbus.ModbusHub", _InputFactory()),
            patch(
                "custom_components.modbus_manager.device_utils.async_wait_for_hub_connected",
                return_value=True,
            ),
        ):
            expect(
                await mc.async_one_register_read_succeeds(
                    SimpleNamespace(),
                    {
                        "connection_type": "rtu",
                        "serial_port": "/dev/ttyS1",
                        "parity_name": "even",
                    },
                    both,
                )
                is True
            )

    asyncio.run(_run())


def test_old_core_write_register_alias() -> None:
    """Module always exposes CALL_TYPE_WRITE_REGISTER (alias fallback in source)."""
    expect(mc.CALL_TYPE_WRITE_REGISTER)
    source = (
        Path(__file__).resolve().parents[1]
        / "custom_components/modbus_manager/modbus_client.py"
    )
    text = source.read_text(encoding="utf-8")
    expect(
        "CALL_TYPE_WRITE_REGISTER = CALL_TYPE_WRITE_REGISTERS" in text,
        "ImportError fallback must alias write_registers",
    )
