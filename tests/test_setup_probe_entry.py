"""Hub entry setup probes: slave id and template defaults (T041)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import yaml
from homeassistant.exceptions import ConfigEntryNotReady

from custom_components.modbus_manager import hub_identify as hi


def expect(ok: object, detail: object = "") -> None:
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def test_resolve_setup_slave_id_priority() -> None:
    """Per-device slave, hub root on single-device hubs, then template default."""
    ihm = {"default_slave_id": 247}
    keba = {"default_slave_id": 255}
    kostal = {"default_slave_id": 71}
    entry_wrong_root = {"slave_id": 1}

    expect(
        hi.resolve_setup_slave_id(
            ihm, entry_wrong_root, {"slave_id": 247}, multi_device_hub=True
        )
        == 247
    )
    expect(
        hi.resolve_setup_slave_id(ihm, entry_wrong_root, {}, multi_device_hub=True)
        == 247
    )
    expect(
        hi.resolve_setup_slave_id(keba, {"slave_id": 9}, None, multi_device_hub=False)
        == 9
    )
    expect(hi.resolve_setup_slave_id(keba, {}, None, multi_device_hub=False) == 255)
    expect(
        hi.resolve_setup_slave_id(
            kostal,
            {"slave_id": 1},
            {"slave_id": 71},
            multi_device_hub=True,
        )
        == 71
    )
    expect(
        hi.resolve_setup_slave_id(
            {"default_slave_id": 200},
            {"slave_id": 1},
            {"slave_id": 200},
            multi_device_hub=True,
        )
        == 200
    )


def test_all_device_templates_have_setup_probe_and_slave_default() -> None:
    """Every shipped YAML template must define a probe register and unit id default."""
    root = (
        Path(__file__).resolve().parents[1]
        / "custom_components/modbus_manager/device_templates"
    )
    missing_probe: list[str] = []
    for path in sorted(root.glob("*.yaml")):
        with path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
        if not isinstance(data, dict):
            missing_probe.append(f"{path.name}: not a mapping")
            continue
        if hi.probe_read_from_template(data) is None:
            missing_probe.append(f"{path.name}: no holding/input probe register")
            continue
        slave = hi._default_slave_id(data)
        if not 1 <= slave <= 255:
            missing_probe.append(f"{path.name}: default_slave_id {slave} out of range")
    expect(not missing_probe, missing_probe)


def test_setup_probe_dedupe_same_slave_and_address() -> None:
    key_a = hi._setup_probe_dedupe_key(
        hi.EntrySetupProbe(
            slave_id=247,
            probe=hi.SetupProbe(7999, 1, ("input",)),
            template_name="a",
        )
    )
    key_b = hi._setup_probe_dedupe_key(
        hi.EntrySetupProbe(
            slave_id=247,
            probe=hi.SetupProbe(7999, 1, ("input",)),
            template_name="b",
        )
    )
    expect(key_a == key_b)


def test_async_collect_ihomemanager_uses_device_slave_not_hub_root() -> None:
    async def _run() -> None:
        entry = SimpleNamespace(
            data={
                "template": "Sungrow iHomeManager",
                "slave_id": 1,
                "devices": [
                    {
                        "template": "Sungrow iHomeManager",
                        "slave_id": 247,
                        "prefix": "IHM",
                    }
                ],
            }
        )
        template = {
            "default_slave_id": 247,
            "sensors": [
                {
                    "unique_id": "device_type_code",
                    "address": 7999,
                    "input_type": "input",
                    "data_type": "uint16",
                }
            ],
        }
        with patch(
            "custom_components.modbus_manager.template_loader.get_template_by_name",
            new=AsyncMock(return_value=template),
        ):
            probes = await hi.async_collect_entry_setup_probes(entry)
        expect(len(probes) == 1)
        expect(probes[0].slave_id == 247)
        expect(probes[0].probe.address == 7999)

    asyncio.run(_run())


def test_async_collect_multi_device_uses_template_defaults_per_row() -> None:
    async def _run() -> None:
        entry = SimpleNamespace(
            data={
                "template": "Sungrow SHx",
                "slave_id": 1,
                "devices": [
                    {
                        "template": "Sungrow SHx",
                        "prefix": "INV",
                        "slave_id": 1,
                    },
                    {
                        "template": "Sungrow SBR Battery",
                        "prefix": "SBR",
                    },
                ],
            }
        )
        templates = {
            "Sungrow SHx": {
                "default_slave_id": 1,
                "sensors": [
                    {
                        "unique_id": "sungrow_device_type_code",
                        "address": 4999,
                        "input_type": "input",
                    }
                ],
            },
            "Sungrow SBR Battery": {
                "default_slave_id": 200,
                "sensors": [
                    {
                        "address": 1000,
                        "input_type": "holding",
                        "data_type": "uint16",
                    }
                ],
            },
        }

        async def _get(name: str) -> dict:
            return templates[name]

        with patch(
            "custom_components.modbus_manager.template_loader.get_template_by_name",
            new=AsyncMock(side_effect=_get),
        ):
            probes = await hi.async_collect_entry_setup_probes(entry)
        expect(len(probes) == 2)
        by_addr = {p.probe.address: p.slave_id for p in probes}
        expect(by_addr[4999] == 1)
        expect(by_addr[1000] == 200)

    asyncio.run(_run())


def _probe(slave_id: int, address: int, prefix: str) -> hi.EntrySetupProbe:
    return hi.EntrySetupProbe(
        slave_id=slave_id,
        probe=hi.SetupProbe(address, 1, ("input",)),
        template_name="Sungrow",
        device_prefix=prefix,
    )


def test_setup_probe_label_includes_the_device_prefix() -> None:
    expect(hi.setup_probe_label(_probe(1, 4999, "SH15T")) == "SH15T (Sungrow)")
    bare = hi.EntrySetupProbe(
        slave_id=1,
        probe=hi.SetupProbe(4999, 1, ("input",)),
        template_name="Sungrow",
    )
    expect(hi.setup_probe_label(bare) == "Sungrow")


def test_one_silent_device_does_not_fail_the_hub_setup() -> None:
    """A silent battery must not take a hub down while the inverter answers."""

    class _Hub:
        async def async_setup_probe(self, probe, slave_id=None) -> bool:
            return slave_id == 1

    async def _run() -> None:
        await hi.async_require_setup_probes(
            _Hub(),
            [_probe(1, 4999, "SH15T"), _probe(200, 10710, "SBH150")],
        )

    asyncio.run(_run())


def test_setup_fails_when_no_device_answers() -> None:
    class _Hub:
        async def async_setup_probe(self, probe, slave_id=None) -> bool:
            return False

    async def _run() -> None:
        try:
            await hi.async_require_setup_probes(
                _Hub(),
                [_probe(1, 4999, "SH15T"), _probe(200, 10710, "SBH150")],
            )
        except ConfigEntryNotReady as err:
            expect(err.translation_key == "setup_read_failed", err.translation_key)
            placeholders = err.translation_placeholders or {}
            expect(placeholders.get("slave_id") == "1", placeholders)
            expect(placeholders.get("label") == "SH15T (Sungrow)", placeholders)
            return
        raise AssertionError("expected ConfigEntryNotReady")

    asyncio.run(_run())


def test_setup_continues_when_every_probe_answers() -> None:
    class _Hub:
        async def async_setup_probe(self, probe, slave_id=None) -> bool:
            return True

    async def _run() -> None:
        await hi.async_require_setup_probes(_Hub(), [_probe(1, 4999, "SH15T")])

    asyncio.run(_run())


def test_async_collect_legacy_entry_uses_root_slave() -> None:
    async def _run() -> None:
        entry = SimpleNamespace(
            data={
                "template": "KEBA KeContact P30",
                "slave_id": 255,
            }
        )
        template = {
            "default_slave_id": 255,
            "sensors": [
                {
                    "address": 1000,
                    "input_type": "holding",
                    "data_type": "uint32",
                    "count": 2,
                }
            ],
        }
        with patch(
            "custom_components.modbus_manager.template_loader.get_template_by_name",
            new=AsyncMock(return_value=template),
        ):
            probes = await hi.async_collect_entry_setup_probes(entry)
        expect(len(probes) == 1)
        expect(probes[0].slave_id == 255)

    asyncio.run(_run())
