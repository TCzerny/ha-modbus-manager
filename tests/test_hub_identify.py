"""Hub identify against a scripted register reader. No device is required."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from custom_components.modbus_manager import hub_identify as hi


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


class _Reader:
    """Returns scripted words, or raises when the table says so."""

    def __init__(
        self,
        table: dict,
        errors: dict | None = None,
        refused: set | None = None,
    ) -> None:
        self.table = table
        self.errors = errors or {}
        self.refused = refused or set()
        self.calls: list[tuple] = []

    async def __aenter__(self) -> _Reader:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        return None

    async def async_read(
        self, slave_id: int, address: int, count: int, input_type: str
    ):
        key = (int(slave_id), int(address), str(input_type))
        self.calls.append(key)
        if key in self.errors:
            raise self.errors[key]
        value = self.table.get(key)
        if value is None:
            return None
        return list(value)[:count]

    async def async_read_outcome(
        self, slave_id: int, address: int, count: int, input_type: str
    ):
        key = (int(slave_id), int(address), str(input_type))
        if key in self.refused:
            self.calls.append(key)
            return None, True
        return await self.async_read(slave_id, address, count, input_type), False


def _words(text: str) -> list[int]:
    raw = text.encode("utf-8")
    if len(raw) % 2:
        raw += b"\x00"
    return [(raw[idx] << 8) | raw[idx + 1] for idx in range(0, len(raw), 2)]


def _s32_words(value: int) -> list[int]:
    raw = int(value) & 0xFFFFFFFF
    return [raw & 0xFFFF, (raw >> 16) & 0xFFFF]


def test_parse_and_catalog_helpers() -> None:
    """Type codes, slave lists, and register specs follow the template shape."""
    expect(hi.parse_type_code(None) is None)
    expect(hi.parse_type_code(True) is None)
    expect(hi.parse_type_code(10) == 10)
    expect(hi.parse_type_code("  ") is None)
    expect(hi.parse_type_code("0x0A") == 10)
    expect(hi.parse_type_code("12") == 12)
    expect(hi.parse_type_code("nope") is None)

    expect(hi.type_code_models({}) == {})
    expect(hi.type_code_models({"dynamic_config": {"valid_models": "nope"}}) == {})
    models = hi.type_code_models(
        {
            "valid_models": {
                "SH10": {"type_code": "0x0A"},
                "skip": "nope",
                "blank": {},
            }
        }
    )
    expect(models == {10: "SH10"})

    expect(hi._default_slave_id({}) == 1)
    expect(hi._default_slave_id({"default_slave_id": "nope"}) == 1)
    expect(hi._default_slave_id({"default_slave_id": "7"}) == 7)
    expect(hi._detect_slave_ids({}) == [1])
    expect(hi._detect_slave_ids({"detect_slave_ids": "nope"}) == [1])
    expect(
        hi._detect_slave_ids(
            {"detect_slave_ids": [200, "bad", 200, 201], "default_slave_id": 1}
        )
        == [200, 201]
    )
    expect(hi._is_type_code_unique_id("device_type_code") is True)
    expect(hi._is_type_code_unique_id("sungrow_device_type_code") is True)
    expect(hi._is_type_code_unique_id("serial") is False)

    data = {
        "sensors": ["skip", {"unique_id": "device_type_code", "address": 5}],
        "binary_sensors": "nope",
        "controls": [{"unique_id": "other"}],
    }
    expect(hi._entity_by_unique_id(data, "") is None)
    expect(hi._entity_by_unique_id(data, "missing") is None)
    expect(hi._type_code_entity(data)["address"] == 5)
    probe = hi.probe_read_from_template(data)
    expect(probe is not None and probe.address == 5 and probe.input_types == ("input",))
    sungrow = {
        "sensors": [
            {
                "unique_id": "inverter_serial",
                "address": 4989,
                "input_type": "input",
                "data_type": "string",
                "count": 10,
            },
            {
                "unique_id": "sungrow_device_type_code",
                "address": 4999,
                "input_type": "input",
                "data_type": "uint16",
            },
        ]
    }
    sungrow_probe = hi.probe_read_from_template(sungrow)
    expect(
        sungrow_probe is not None
        and sungrow_probe.address == 4999
        and sungrow_probe.count == 1
        and sungrow_probe.input_types == ("input",)
    )
    keba = {
        "sensors": [
            {
                "unique_id": "product",
                "address": 1000,
                "input_type": "holding",
                "data_type": "uint32",
                "count": 2,
            }
        ]
    }
    keba_probe = hi.probe_read_from_template(keba)
    expect(
        keba_probe is not None
        and keba_probe.address == 1000
        and keba_probe.count == 2
        and keba_probe.input_types == ("holding",)
    )
    expect(hi.probe_read_from_template({"calculated": [{"address": 1}]}) is None)
    expect(
        hi.probe_read_from_template({"sensors": [{"address": 1, "input_type": "coil"}]})
        is None
    )
    first_sensor = hi.probe_read_from_template(
        {
            "controls": [{"address": 3, "input_type": "holding"}],
            "sensors": [{"address": 8, "input_type": "input"}],
        }
    )
    expect(first_sensor is not None and first_sensor.address == 8)
    expect(hi._register_count({"data_type": "string", "count": 0}) == 1)
    expect(hi._register_count({"data_type": "uint32"}) == 2)
    expect(hi._register_count({"data_type": "int32"}) == 2)
    expect(hi._register_count({"data_type": "float32"}) == 2)
    expect(hi._register_count({"data_type": "float"}) == 2)
    expect(hi._register_count({"count": 3}) == 3)
    expect(hi._input_types({"input_type": ["", "holding"]}) == ["holding"])
    expect(hi._input_types({"input_type": ["", ""]}) == ["input"])
    expect(hi._input_types({"input_type": "INPUT"}) == ["input"])
    expect(hi._input_types({"input_type": ""}) == ["input"])
    expect(hi._decode_registers({"data_type": "uint16"}, []) is None)
    expect(hi._decode_registers({"data_type": "uint32"}, [1]) is None)
    expect(hi._decode_registers({"data_type": "uint32"}, [1, 2]) == 65538)
    expect(
        hi._decode_registers({"data_type": "uint32", "swap": "word"}, [1, 2]) == 131073
    )
    negative = hi._decode_registers({"data_type": "int32"}, [0xFFFF, 0xFFFF])
    expect(negative == -1)
    expect(
        hi._decode_registers(
            {"data_type": "string", "count": 1},
            _words("AB"),
        )
        == "AB"
    )
    expect(hi._decode_registers({}, [0x0102]) == 0x0102)
    expect(hi._match_type_code("x", {}) is None)
    expect(hi._match_type_code(10, {10: "SH"}) == "SH")
    expect(hi._match_type_code(11, {10: "SH"}) is None)
    expect(hi._match_type_code(1, {}) is True)
    expect(hi._match_type_code(0, {}) is None)
    expect(hi._match_type_code(65535, {}) is None)
    expect(hi.sungrow_protocol_version(True) is None)
    expect(hi.sungrow_protocol_version("1") is None)
    expect(hi.sungrow_protocol_version(0) is None)
    expect(hi.sungrow_protocol_version(0xFFFFFFFF) is None)
    expect(hi.sungrow_protocol_version(0x01020300) == "1.2.3")
    expect(hi._sbr_family_model(9.6, {"skip": "nope", "zero": {"modules": 0}}) is None)
    expect(hi._sbr_family_model(9.6, {"oops": {"modules": "x"}}) is None)
    expect(hi._sbr_family_model(100, {"SBR096": {"modules": 1}}) is None)
    expect(hi._sbr_family_model(9.6, {"SBR096": {"modules": 3}}) == ("SBR096", 3))
    expect(hi._sbr_family_model(10.56, {"SBH100": {"modules": 3}}) == ("SBH100", 3))
    expect(hi._battery_config_default({}) == "sbr_battery")
    expect(
        hi._battery_config_default(
            {"dynamic_config": {"battery_config": {"default": None}}}
        )
        == "sbr_battery"
    )
    expect(
        hi._battery_config_default(
            {"dynamic_config": {"battery_config": {"default": "standard"}}}
        )
        == "standard"
    )
    expect(
        hi._battery_config_default({"dynamic_config": {"battery_config": "nope"}})
        == "sbr_battery"
    )


def test_read_spec_and_cache() -> None:
    """A spec walks input types until one word decodes."""

    async def _run() -> None:
        reader = _Reader(
            {
                (1, 10, "holding"): [4],
                (1, 11, "holding"): [],
                (1, 12, "holding"): [0xFFFF],
                (1, 13, "holding"): [0],
                (1, 14, "holding"): [1],
                (1, 15, "input"): [1, 2],
            },
            errors={(1, 9, "input"): RuntimeError("down")},
        )
        expect(await hi._read_spec(reader, 1, {}) is None)
        expect(
            await hi._read_spec(
                reader, 1, {"address": 9, "input_type": ["input", "holding"]}
            )
            is None
        )
        expect(
            await hi._read_spec(
                reader, 1, {"address": 10, "input_type": ["input", "holding"]}
            )
            == 4
        )
        expect(await hi._read_spec(reader, 1, {"address": 11}) is None)
        expect(await hi._read_spec(reader, 1, {"address": 12}) is None)
        expect(
            await hi._read_spec(
                reader,
                1,
                {
                    "address": 13,
                    "data_type": "string",
                    "count": 1,
                    "input_type": "holding",
                },
            )
            is None
        )
        short = await hi._read_spec(
            reader, 1, {"address": 14, "data_type": "uint32", "input_type": "holding"}
        )
        expect(short is None)
        cache = hi._ReadCache(reader)
        first = await cache.read(
            1, {"address": 15, "data_type": "uint32", "input_type": "input"}
        )
        second = await cache.read(
            1, {"address": 15, "data_type": "uint32", "input_type": "input"}
        )
        expect(first == second == 65538)
        expect(await cache.read(1, {}) is None)
        calls = [call for call in reader.calls if call[1] == 15]
        expect(len(calls) == 1)

    asyncio.run(_run())


def _inverter(**extra) -> dict:
    data = {
        "type": "pv_hybrid_inverter",
        "manufacturer": "Sungrow",
        "display_name": "SH",
        "default_slave_id": 1,
        "dynamic_config": {
            "valid_models": {"SH10RT": {"type_code": "0x0A"}},
            "protocol_version": {"options": {"1.0.0": "old", "1.2.3": "current"}},
            "connection_type": {
                "options": {"LAN": "lan", "WINET": "winet", "RS485": "rs"},
                "default": "LAN",
                "probe": {
                    "address": 6099,
                    "input_type": ["input", "holding"],
                    "data_type": "uint16",
                    "refused": "WINET",
                    "answered": "direct",
                },
            },
        },
        "sensors": [
            {
                "unique_id": "device_type_code",
                "address": 5000,
                "data_type": "uint16",
                "input_type": "input",
            },
            {
                "unique_id": "inverter_serial",
                "address": 5001,
                "data_type": "string",
                "count": 2,
                "input_type": "holding",
            },
            {
                "unique_id": "protocol_version_raw",
                "address": 4952,
                "data_type": "uint32",
                "input_type": "input",
            },
            {
                "unique_id": "battery_capacity",
                "address": 5630,
                "data_type": "uint16",
                "scale": 0.1,
                "input_type": "input",
            },
        ],
    }
    data.update(extra)
    return data


def _battery() -> dict:
    return {
        "type": "battery",
        "manufacturer": "Sungrow",
        "default_prefix": "PACK",
        "default_slave_id": 200,
        "detect_slave_ids": [1, "bad", 200],
        "dynamic_config": {
            "battery_config": {"default": "sbr_battery"},
            "valid_models": {
                "SBR096": {"modules": 3},
                "skip": "nope",
            },
        },
        "sensors": [
            {
                "unique_id": "battery_1_serial_number",
                "address": 100,
                "data_type": "string",
                "count": 2,
                "input_type": "holding",
            },
            {
                "unique_id": "battery_1_voltage",
                "address": 101,
                "data_type": "uint16",
                "input_type": "input",
            },
        ],
    }


def _wallbox() -> dict:
    return {
        "type": "ev_charger",
        "manufacturer": "Sungrow",
        "default_prefix": "WB",
        "detect_slave_ids": [1, 200, 11],
        "dynamic_config": {"valid_models": {"AC22": {"type_code": 22}}},
        "sensors": [
            {
                "unique_id": "wb_device_type_code",
                "address": 2000,
                "data_type": "uint16",
                "input_type": "input",
            }
        ],
    }


def test_identify_inverter_with_battery_and_wallbox() -> None:
    """A Sungrow hit fills path, protocol, pack, and wallbox from the same probe."""

    async def _run() -> None:
        table = {
            (1, 5000, "input"): [0x0A],
            (1, 5001, "holding"): _words("SN1"),
            (1, 4952, "input"): [0x0102, 0x0300],
            (1, 5630, "input"): [96],
            (1, 6099, "input"): [5],
            (200, 100, "holding"): _words("BATT"),
            (200, 101, "input"): [2010],
            (11, 2000, "input"): [22],
        }
        templates = {
            "battery_pack": _battery(),
            "wallbox": _wallbox(),
            "sh": _inverter(),
            "child_ignored": {"type": "battery", "sensors": []},
        }
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(table)
        ):
            hit = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, templates
            )
        expect(hit is not None)
        expect(hit.template_name == "sh")
        expect(hit.display_name == "SH")
        expect(hit.selected_model == "SH10RT")
        expect(hit.serial == "SN1")
        expect(hit.connection_type == "LAN")
        expect(hit.extras["connection_path_value"] == 5)
        expect(hit.protocol_version == "1.2.3")
        expect(hit.battery_slave_id == 200)
        expect(hit.battery_model == "SBR096")
        expect(hit.battery_modules == 3)
        expect(hit.battery_prefix == "PACK")
        expect(hit.battery_config == "sbr_battery")
        expect(hit.wallbox_model == "AC22")
        expect(hit.wallbox_slave_id == 11)
        expect(hit.wallbox_connected == "yes")

        no_map = _inverter()
        no_map["dynamic_config"]["protocol_version"]["options"] = {"9.9.9": "future"}
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(table)
        ):
            unmapped = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": no_map}
            )
        expect(unmapped.protocol_version is None)
        expect(unmapped.extras["protocol_version_detected"] == "1.2.3")

    asyncio.run(_run())


def test_identify_misses_and_other_parents() -> None:
    """Misses, WiNet, energy managers, and plain templates each stop in the right place."""

    async def _run() -> None:
        expect(
            await hi.async_identify_hub(SimpleNamespace(), {"host": "h"}, {}) is None
        )
        plain = {
            "type": "meter",
            "default_slave_id": 1,
            "sensors": [
                {
                    "unique_id": "meter_device_type_code",
                    "address": 1,
                    "data_type": "uint16",
                    "input_type": "input",
                }
            ],
        }
        with patch.object(
            hi,
            "TemporaryRegisterReader",
            lambda *_a, **_k: _Reader({(1, 1, "input"): [4]}),
        ):
            hit = await hi.async_identify_hub(
                SimpleNamespace(),
                {"host": "h"},
                {"meter": plain, "no_code": {"type": "meter"}},
            )
        expect(hit.template_name == "meter")
        expect(hit.selected_model is None)
        expect(hit.connection_type is None)
        expect(hit.wallbox_slave_id is None)
        expect(hit.charger_enabled is None)

        broken = {
            "type": "meter",
            "default_slave_id": 1,
            "sensors": [
                {
                    "unique_id": "device_type_code",
                    "address": 1,
                    "data_type": "string",
                    "count": "bad",
                }
            ],
        }
        good = {
            "type": "meter",
            "display_name": "",
            "default_slave_id": 2,
            "sensors": [
                {"unique_id": "device_type_code", "address": 2, "input_type": "holding"}
            ],
        }
        with patch.object(
            hi,
            "TemporaryRegisterReader",
            lambda *_a, **_k: _Reader({(2, 2, "holding"): [8]}),
        ):
            skipped = await hi.async_identify_hub(
                SimpleNamespace(),
                {"host": "h"},
                {"broken": broken, "good": good},
            )
        expect(skipped.template_name == "good")
        expect(skipped.display_name == "good")

        empty = _inverter()
        table = {
            (1, 5000, "input"): [0x0A],
            (1, 6099, "input"): [],
            (1, 6099, "holding"): [0xFFFF],
        }
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(table)
        ):
            unset_empty = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": empty}
            )
        expect(unset_empty.connection_type is None)

        refused = _Reader(
            {(1, 5000, "input"): [0x0A]},
            refused={(1, 6099, "input"), (1, 6099, "holding")},
        )
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: refused):
            win = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": _inverter()}
            )
        expect(win.connection_type == "WINET")

        silent = _Reader(
            {(1, 5000, "input"): [0x0A]},
            errors={
                (1, 6099, "input"): RuntimeError("x"),
                (1, 6099, "holding"): RuntimeError("y"),
            },
        )
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: silent):
            unset = await hi.async_identify_hub(
                SimpleNamespace(),
                {"host": "h"},
                {"sh": _inverter(manufacturer="Other")},
            )
        expect(unset.connection_type is None)

        none_path = _Reader(
            {(1, 5000, "input"): [0x0A]},
        )
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: none_path):
            missing_path = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": _inverter()}
            )
        expect(missing_path.connection_type is None)

        ihm = {
            "type": "energy_manager",
            "manufacturer": "Sungrow",
            "display_name": "iHM",
            "default_slave_id": 247,
            "sensors": [
                {"unique_id": "device_type_code", "address": 1, "input_type": "input"},
                {
                    "unique_id": "total_battery_rated_capacity",
                    "address": 10,
                    "input_type": "input",
                },
                {"unique_id": "battery_level", "address": 11, "input_type": "input"},
                {
                    "unique_id": "charger_status_raw",
                    "address": 12,
                    "input_type": "input",
                },
            ],
        }
        with patch.object(
            hi,
            "TemporaryRegisterReader",
            lambda *_a, **_k: _Reader(
                {
                    (247, 1, "input"): [3],
                    (247, 10, "input"): [40],
                    (247, 12, "input"): [2],
                }
            ),
        ):
            manager = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"ihm": ihm}
            )
        expect(manager.battery_config == "battery")
        expect(manager.charger_enabled is True)
        expect(manager.extras["ihm_charger_status"] == 2)

        level_only = {
            **ihm,
            "sensors": [
                row
                for row in ihm["sensors"]
                if row["unique_id"] != "total_battery_rated_capacity"
            ],
        }
        with patch.object(
            hi,
            "TemporaryRegisterReader",
            lambda *_a, **_k: _Reader(
                {
                    (247, 1, "input"): [3],
                    (247, 11, "input"): [50],
                    (247, 12, "input"): [0],
                }
            ),
        ):
            level = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"ihm": level_only}
            )
        expect(level.battery_config == "battery")
        expect(level.extras["ihm_battery_level"] == 50)
        expect(level.charger_enabled is None)

        absent = {
            **ihm,
            "sensors": [
                row
                for row in ihm["sensors"]
                if row["unique_id"] != "charger_status_raw"
            ],
        }
        with patch.object(
            hi,
            "TemporaryRegisterReader",
            lambda *_a, **_k: _Reader(
                {
                    (247, 1, "input"): [3],
                    (247, 10, "input"): [0],
                    (247, 11, "input"): [0xFFFF],
                }
            ),
        ):
            quiet = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"ihm": absent}
            )
        expect(quiet.battery_config is None)
        expect(quiet.charger_enabled is None)

        with patch.object(
            hi,
            "TemporaryRegisterReader",
            lambda *_a, **_k: _Reader({(1, 1, "input"): [1]}),
        ):
            missed = await hi.async_identify_hub(
                SimpleNamespace(),
                {"host": "h"},
                {
                    "coded": {
                        "type": "meter",
                        "sensors": [
                            {
                                "unique_id": "device_type_code",
                                "address": 1,
                                "input_type": "input",
                            }
                        ],
                        "dynamic_config": {"valid_models": {"M": {"type_code": 9}}},
                    }
                },
            )
        expect(missed is None)

        no_addr = {
            "type": "meter",
            "sensors": [{"unique_id": "device_type_code"}],
        }
        expect(
            await hi.async_identify_hub(SimpleNamespace(), {}, {"x": no_addr}) is None
        )

    asyncio.run(_run())


def test_battery_and_wallbox_edges() -> None:
    """Pack and wallbox fills skip the inverter slave and ignore a bad scale."""

    async def _run() -> None:
        parent = _inverter(manufacturer="")
        hit = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        cache = hi._ReadCache(_Reader({}))
        await hi._fill_battery(cache, hit, parent, {"pack": _battery()})
        await hi._fill_wallbox(cache, hit, parent, {"wb": _wallbox()})
        expect(hit.battery_slave_id is None and hit.wallbox_slave_id is None)

        parent = _inverter()
        other = _battery()
        other["manufacturer"] = "Other"
        no_serial = _battery()
        no_serial["sensors"] = []
        bad_scale = _inverter()
        for row in bad_scale["sensors"]:
            if row["unique_id"] == "battery_capacity":
                row["scale"] = "bad"
        table = {
            (200, 100, "holding"): _words("BATT"),
            (200, 101, "input"): [2010],
            (1, 5630, "input"): [96],
            (11, 2000, "input"): [99],
        }
        hit = hi.IdentifyHit(
            template_name="sh", display_name="SH", slave_id=1, selected_model="SH10RT"
        )
        cache = hi._ReadCache(_Reader(table))
        await hi._fill_battery(
            cache,
            hit,
            bad_scale,
            {"other": other, "noserial": no_serial, "pack": _battery()},
        )
        expect(hit.battery_slave_id == 200)
        expect(hit.battery_model is None)
        await hi._fill_wallbox(
            cache,
            hit,
            parent,
            {
                "plain": {"type": "ev_charger", "manufacturer": "Sungrow"},
                "wb": _wallbox(),
            },
        )
        expect(hit.wallbox_slave_id is None)

        far = _battery()
        far["dynamic_config"]["valid_models"] = {"SBR096": {"modules": 1}}
        hit2 = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery(
            hi._ReadCache(_Reader(table)), hit2, _inverter(), {"pack": far}
        )
        expect(hit2.battery_model is None)
        expect(hit2.battery_slave_id == 200)

        no_models = _battery()
        no_models["dynamic_config"] = {"battery_config": "nope"}
        hit3 = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery(
            hi._ReadCache(_Reader(table)), hit3, _inverter(), {"pack": no_models}
        )
        expect(hit3.battery_config == "sbr_battery")
        expect(hit3.battery_model is None)

        no_capacity = _inverter()
        no_capacity["sensors"] = [
            row
            for row in no_capacity["sensors"]
            if row["unique_id"] != "battery_capacity"
        ]
        hit4 = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery_model(
            hi._ReadCache(_Reader(table)), no_capacity, hit4, _battery()
        )
        expect(hit4.battery_model is None)

        text_capacity = {
            "address": 5630,
            "data_type": "string",
            "count": 1,
            "input_type": "holding",
            "unique_id": "battery_capacity",
        }
        hit5 = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        parent_text = {"sensors": [text_capacity]}
        await hi._fill_battery_model(
            hi._ReadCache(_Reader({(1, 5630, "holding"): _words("AB")})),
            parent_text,
            hit5,
            _battery(),
        )
        expect(hit5.battery_model is None)

        empty_first = _battery()
        empty_first["detect_slave_ids"] = [201, 200]
        hit6 = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery(
            hi._ReadCache(
                _Reader(
                    {
                        (200, 100, "holding"): _words("BATT"),
                        (200, 101, "input"): [2010],
                    }
                )
            ),
            hit6,
            _inverter(),
            {"pack": empty_first},
        )
        expect(hit6.battery_slave_id == 200)

        sungrow_meter = {"type": "meter", "manufacturer": "Sungrow"}
        hit7 = hi.IdentifyHit(template_name="m", display_name="M", slave_id=1)
        await hi._fill_connection_path(_Reader({}), sungrow_meter, hit7)
        expect(hit7.connection_type is None)

        raising = _Reader(
            {},
            errors={
                (1, 6099, "input"): RuntimeError("a"),
                (1, 6099, "holding"): RuntimeError("b"),
            },
        )
        path, value = await hi._probe_connection_path(
            raising, 1, {"address": 6099, "input_type": ["input", "holding"]}
        )
        expect(path is None and value is None)

        no_options = _inverter()
        no_options["dynamic_config"]["protocol_version"] = {"options": {}}
        hit8 = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_protocol_version(hi._ReadCache(_Reader({})), no_options, hit8)
        expect(hit8.protocol_version is None)
        no_entity = _inverter()
        no_entity["sensors"] = [
            row
            for row in no_entity["sensors"]
            if row["unique_id"] != "protocol_version_raw"
        ]
        await hi._fill_protocol_version(hi._ReadCache(_Reader({})), no_entity, hit8)
        expect(hit8.protocol_version is None)

        other_box = _wallbox()
        other_box["manufacturer"] = "Other"
        no_code = {"type": "ev_charger", "manufacturer": "Sungrow", "sensors": []}
        hit9 = hi.IdentifyHit(
            template_name="sh", display_name="SH", slave_id=1, battery_slave_id=200
        )
        await hi._fill_wallbox(
            hi._ReadCache(_Reader({(11, 2000, "input"): [99]})),
            hit9,
            _inverter(),
            {"other": other_box, "nocode": no_code, "wb": _wallbox()},
        )
        expect(hit9.wallbox_slave_id is None)

    asyncio.run(_run())


def test_pack_search_uses_voltage_and_the_module_unit_order() -> None:
    """WiNet asks unit 2 first. Voltage 0 is not a pack. A slave inverter is not a pack."""

    async def _run() -> None:
        pack = _battery()
        pack["detect_slave_ids"] = [200, 2]
        parent = _inverter()

        winet = hi.IdentifyHit(
            template_name="sh",
            display_name="SH",
            slave_id=1,
            connection_type="WINET",
        )
        await hi._fill_battery(
            hi._ReadCache(
                _Reader(
                    {
                        (2, 101, "input"): [1980],
                        (2, 100, "holding"): _words("BATT"),
                        (200, 101, "input"): [2010],
                    }
                )
            ),
            winet,
            parent,
            {"pack": pack},
        )
        expect(winet.battery_slave_id == 2, winet.battery_slave_id)
        expect(winet.extras.get("battery_serial") == "BATT")

        zero = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery(
            hi._ReadCache(_Reader({(200, 101, "input"): [0]})),
            zero,
            parent,
            {"pack": pack},
        )
        expect(zero.battery_slave_id is None)

        absent = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery(
            hi._ReadCache(_Reader({(200, 101, "input"): [0xFFFF]})),
            absent,
            parent,
            {"pack": pack},
        )
        expect(absent.battery_slave_id is None)

        slave = hi.IdentifyHit(
            template_name="sh",
            display_name="SH",
            slave_id=1,
            connection_type="WINET",
        )
        await hi._fill_battery(
            hi._ReadCache(
                _Reader(
                    {
                        (2, 101, "input"): [1980],
                        (2, 5000, "input"): [0x0A],
                        (200, 101, "input"): [2010],
                    }
                )
            ),
            slave,
            parent,
            {"pack": pack},
        )
        expect(slave.battery_slave_id == 200, slave.battery_slave_id)

        order = hi._pack_unit_order(
            hi.IdentifyHit(
                template_name="sh",
                display_name="SH",
                slave_id=1,
                connection_type="LAN",
            ),
            pack,
        )
        expect(order == [200, 2], order)

        serial_only = _battery()
        serial_only["sensors"] = [
            row
            for row in serial_only["sensors"]
            if row["unique_id"] != "battery_1_voltage"
        ]
        serial_hit = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_battery(
            hi._ReadCache(_Reader({(200, 100, "holding"): _words("BATT")})),
            serial_hit,
            parent,
            {"pack": serial_only},
        )
        expect(serial_hit.battery_slave_id == 200)

        no_code = _inverter()
        no_code["sensors"] = [
            row for row in no_code["sensors"] if row["unique_id"] != "device_type_code"
        ]
        bare = hi.IdentifyHit(
            template_name="sh",
            display_name="SH",
            slave_id=1,
            connection_type="WINET",
        )
        await hi._fill_battery(
            hi._ReadCache(_Reader({(2, 101, "input"): [1980]})),
            bare,
            no_code,
            {"pack": pack},
        )
        expect(bare.battery_slave_id == 2)

        templates = {"sh": parent, "pack": pack}
        table = {
            (1, 6099, "input"): [5],
            (200, 101, "input"): [2010],
            (200, 100, "holding"): _words("BATT"),
        }
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(table)
        ):
            found = await hi.async_probe_saved_pack(
                SimpleNamespace(),
                {"host": "h"},
                templates,
                inverter_slave_id=1,
                parent_template="sh",
            )
        expect(found is not None and found.battery_slave_id == 200)
        expect(
            await hi.async_probe_saved_pack(
                SimpleNamespace(),
                {"host": "h"},
                {"meter": {"type": "meter"}},
                inverter_slave_id=1,
                parent_template="meter",
            )
            is None
        )
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader({})):
            silent = await hi.async_probe_saved_pack(
                SimpleNamespace(),
                {"host": "h"},
                templates,
                inverter_slave_id=1,
                parent_template="sh",
            )
        expect(silent is None)

        refused_path = _Reader(
            {},
            refused={(1, 6099, "input"), (1, 6099, "holding")},
        )
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: refused_path
        ):
            path = await hi.async_probe_connection_path(
                SimpleNamespace(), {"host": "h"}, 1, _inverter()
            )
        expect(path == "WINET")
        skipped = await hi.async_probe_connection_path(
            SimpleNamespace(), {"host": "h"}, 1, {"dynamic_config": {}}
        )
        expect(skipped is None)

    asyncio.run(_run())


def _meter_probe_parent() -> dict:
    parent = _inverter()
    parent["dynamic_config"]["meter_type"] = {
        "options": ["None", "DTSU666", "DTSU666-20"],
        "probe": {
            "present": "meter_active_power_raw",
            "channel_2": "meter_channel_2_total_active_power_raw",
        },
    }
    parent["dynamic_config"]["valid_models"] = {
        "SH10RT": {"type_code": "0x0A"},
        "SH15T": {"type_code": "0xE25", "inverter_lan": False},
        "SH6.0RS": {"type_code": "0xD10", "inverter_lan": False},
    }
    parent["sensors"].extend(
        [
            {
                "unique_id": "meter_active_power_raw",
                "address": 5600,
                "input_type": "input",
                "data_type": "int32",
                "swap": "word",
                "nan_value": "0x7FFFFFFF",
            },
            {
                "unique_id": "meter_channel_2_total_active_power_raw",
                "address": 13199,
                "input_type": "input",
                "data_type": "int32",
                "swap": "word",
                "nan_value": "0x7FFFFFFF",
                "condition": (
                    "meter_type == 'DTSU666-20' and selected_model not in "
                    "[SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, "
                    "SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, "
                    "SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL]"
                ),
            },
        ]
    )
    return parent


def test_no_lan_models_and_meter_probe() -> None:
    """SH-T maps an answering 6100 to RS485. Meter type follows the YAML rows."""
    parent = _meter_probe_parent()
    expect(hi.model_has_inverter_lan(None, "SH15T") is True)
    expect(hi.model_has_inverter_lan(parent, "SH10RT") is True)
    expect(hi.model_has_inverter_lan(parent, "SH15T") is False)
    expect(hi.model_has_inverter_lan(parent, "SH6.0RS") is False)
    expect(hi.path_for_model("LAN", parent, "SH15T") == "RS485")
    expect(hi.path_for_model("WINET", parent, "SH15T") == "WINET")
    expect(hi.path_for_model("LAN", parent, "SH10RT") == "LAN")
    sg = {
        "dynamic_config": {
            "valid_models": {"SG5.0RS": {"type_code": "0x2606"}},
            "connection_type": {"options": {"LAN": "lan"}, "default": "LAN"},
        }
    }
    expect(hi.model_has_inverter_lan(sg, "SG5.0RS") is True)
    expect(hi.path_for_model("LAN", sg, "SG5.0RS") == "LAN")

    async def _run() -> None:
        table = {
            (1, 5000, "input"): [0xE25],
            (1, 6099, "input"): [5],
            (1, 5600, "input"): _s32_words(0),
            (1, 13199, "input"): _s32_words(0x7FFFFFFF),
        }
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(table)
        ):
            hit = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": parent}
            )
        expect(hit.selected_model == "SH15T")
        expect(hit.connection_type == "RS485")
        expect(hit.meter_type == "DTSU666")

        absent = dict(table)
        absent[(1, 5600, "input")] = _s32_words(0x7FFFFFFF)
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(absent)
        ):
            none_meter = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": parent}
            )
        expect(none_meter.meter_type == "None")

        dual = dict(table)
        dual[(1, 5000, "input")] = [0x0A]
        dual[(1, 13199, "input")] = _s32_words(120)
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(dual)
        ):
            channel = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": parent}
            )
        expect(channel.selected_model == "SH10RT")
        expect(channel.connection_type == "LAN")
        expect(channel.meter_type == "DTSU666-20")

        silent_meter = {
            (1, 5000, "input"): [0x0A],
            (1, 6099, "input"): [5],
        }
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(silent_meter)
        ):
            timeout = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": parent}
            )
        expect(timeout.meter_type is None)

        rs = _meter_probe_parent()
        rs["dynamic_config"]["valid_models"] = {
            "SH6.0RS": {"type_code": "0xD10", "inverter_lan": False}
        }
        rs_table = {
            (1, 5000, "input"): [0xD10],
            (1, 6099, "input"): [5],
            (1, 5600, "input"): _s32_words(-40),
        }
        rs_reader = _Reader(rs_table)
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: rs_reader):
            single = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": rs}
            )
        expect(single.connection_type == "RS485")
        expect(single.meter_type == "DTSU666")
        expect((1, 13199, "input") not in rs_reader.calls)

        refused = _Reader(
            {(1, 5000, "input"): [0xE25], (1, 5600, "input"): _s32_words(10)},
            refused={(1, 6099, "input"), (1, 6099, "holding")},
        )
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: refused):
            win = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": parent}
            )
        expect(win.connection_type == "WINET")

        channel_timeout = dict(table)
        channel_timeout[(1, 5000, "input")] = [0x0A]
        del channel_timeout[(1, 13199, "input")]
        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(channel_timeout)
        ):
            undecided = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sh": parent}
            )
        expect(undecided.meter_type is None)

        with patch.object(
            hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader(table)
        ):
            setup = await hi.async_probe_setup_choices(
                SimpleNamespace(),
                {"host": "h"},
                parent,
                slave_id=1,
                selected_model="SH15T",
            )
        expect(setup.connection_type == "RS485")
        expect(setup.meter_type == "DTSU666")

        other = _inverter(manufacturer="Other")
        other["dynamic_config"]["meter_type"] = {"options": ["None"]}
        hit_other = hi.IdentifyHit(template_name="sh", display_name="SH", slave_id=1)
        await hi._fill_meter(hi._ReadCache(_Reader({})), other, hit_other)
        expect(hit_other.meter_type is None)
        no_field = _inverter()
        await hi._fill_meter(hi._ReadCache(_Reader({})), no_field, hit_other)
        expect(hit_other.meter_type is None)
        expect(hi._meter_absent(True, {"nan_value": "0x7FFFFFFF"}) is True)
        expect(hi._meter_absent("0", {"nan_value": "0x7FFFFFFF"}) is True)
        expect(hi._meter_absent(0, {"nan_value": "0x7FFFFFFF"}) is False)

        sg = {
            "type": "pv_inverter",
            "manufacturer": "Sungrow",
            "display_name": "SG",
            "default_slave_id": 1,
            "dynamic_config": {
                "valid_models": {"SG5.0RS": {"type_code": "0x2606"}},
                "connection_type": {
                    "options": {"LAN": "lan", "WINET": "winet", "RS485": "rs"},
                    "default": "LAN",
                },
            },
            "sensors": [
                {
                    "unique_id": "sungrow_device_type_code",
                    "address": 4999,
                    "data_type": "uint16",
                    "input_type": "input",
                },
                {
                    "unique_id": "meter_active_power_raw",
                    "address": 5082,
                    "data_type": "int32",
                    "input_type": "input",
                    "swap": "word",
                },
            ],
        }
        sg_reader = _Reader(
            {
                (1, 4999, "input"): [0x2606],
                (1, 6099, "input"): [5],
                (1, 5600, "input"): _s32_words(10),
                (1, 5082, "input"): _s32_words(10),
            }
        )
        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: sg_reader):
            sg_hit = await hi.async_identify_hub(
                SimpleNamespace(), {"host": "h"}, {"sg": sg}
            )
        expect(sg_hit.selected_model == "SG5.0RS")
        expect(sg_hit.connection_type is None)
        expect(sg_hit.meter_type is None)
        expect((1, 6099, "input") not in sg_reader.calls)
        expect((1, 5600, "input") not in sg_reader.calls)
        expect((1, 5082, "input") not in sg_reader.calls)

        with patch.object(hi, "TemporaryRegisterReader", lambda *_a, **_k: _Reader({})):
            kostal = await hi.async_probe_setup_choices(
                SimpleNamespace(),
                {"host": "h"},
                {"dynamic_config": {"connection_type": {"options": ["LAN"]}}},
                slave_id=1,
                selected_model=None,
            )
        expect(kostal.connection_type is None)
        expect(kostal.meter_type is None)

    asyncio.run(_run())
