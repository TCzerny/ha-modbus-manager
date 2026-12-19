"""Device-page removal is allowed only for orphan registry devices."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from custom_components.modbus_manager import async_remove_config_entry_device
from custom_components.modbus_manager.const import (
    CONF_ENTRY_TYPE,
    DOMAIN,
    ENTRY_TYPE_COMBINED_DEVICE,
)
from custom_components.modbus_manager.device_utils import (
    hub_device_identifier,
    legacy_hub_device_identifier,
)
from custom_components.modbus_manager.stale_devices import (
    can_remove_config_entry_device,
    registry_device_is_configured,
)


def expect(ok: object, detail: object = "") -> None:
    """Fail the test without a bare assert (bandit)."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _hub_entry():
    return SimpleNamespace(
        entry_id="entry-1",
        data={
            "host": "10.0.0.1",
            "port": 502,
            "devices": [
                "skip",
                {
                    "prefix": "SG",
                    "slave_id": 1,
                    "template": "sungrow_sg",
                    "device_entry_id": "SG_1_sungrow_sg",
                },
            ],
        },
    )


def test_configured_device_cannot_be_removed_from_the_page() -> None:
    entry = _hub_entry()
    current = SimpleNamespace(
        identifiers={
            (DOMAIN, hub_device_identifier("10.0.0.1", 502, "SG_1_sungrow_sg"))
        }
    )
    legacy = SimpleNamespace(
        identifiers={(DOMAIN, legacy_hub_device_identifier("10.0.0.1", 502, 1))}
    )
    expect(registry_device_is_configured(entry, current), "current id")
    expect(not can_remove_config_entry_device(entry, current), "keep configured")
    expect(registry_device_is_configured(entry, legacy), "legacy id")


def test_orphan_device_can_be_removed_from_the_page() -> None:
    entry = _hub_entry()
    orphan = SimpleNamespace(
        identifiers={(DOMAIN, hub_device_identifier("10.0.0.1", 502, "gone_2_meter"))}
    )
    empty = SimpleNamespace(identifiers=set())
    other = SimpleNamespace(identifiers={("other", "x")})
    expect(can_remove_config_entry_device(entry, orphan), "orphan")
    expect(can_remove_config_entry_device(entry, empty), "no ident")
    expect(can_remove_config_entry_device(entry, other), "foreign")

    async def run() -> None:
        expect(
            await async_remove_config_entry_device(None, entry, orphan),
            "hook orphan",
        )
        configured = SimpleNamespace(
            identifiers={
                (DOMAIN, hub_device_identifier("10.0.0.1", 502, "SG_1_sungrow_sg"))
            }
        )
        expect(
            not await async_remove_config_entry_device(None, entry, configured),
            "hook configured",
        )

    asyncio.run(run())


def test_combined_device_stays_with_the_entry() -> None:
    entry = SimpleNamespace(
        entry_id="comb-1",
        data={CONF_ENTRY_TYPE: ENTRY_TYPE_COMBINED_DEVICE},
    )
    combined = SimpleNamespace(identifiers={(DOMAIN, "combined_comb-1")})
    stray = SimpleNamespace(identifiers={(DOMAIN, "combined_other")})
    expect(not can_remove_config_entry_device(entry, combined), "combined stays")
    expect(can_remove_config_entry_device(entry, stray), "stray combined")
    bare = SimpleNamespace(entry_id="e", data={"devices": "nope"})
    expect(
        not registry_device_is_configured(
            bare, SimpleNamespace(identifiers={(DOMAIN, "x")})
        ),
        "bad devices",
    )
