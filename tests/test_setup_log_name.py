"""Setup must not read entity.name before the entity is added to a platform."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.modbus_manager import button, switch, text
from custom_components.modbus_manager.runtime_data import ModbusRuntimeData


@pytest.mark.parametrize(
    ("module", "kind"), [(switch, "switch"), (button, "button"), (text, "text")]
)
def test_translated_entity_logs_no_setup_error(module, kind):
    row = {
        "type": kind,
        "name": "Active Power Limitation",
        "translation_key": "active_power_limitation",
        "unique_id": "sg_apl",
        "address": 10,
        "device_info": {"identifiers": {("modbus_manager", "test")}},
    }

    async def collect():
        return {"controls": [row]}

    coordinator = SimpleNamespace(
        _collect_all_registers=collect,
        entry=SimpleNamespace(data={"slave_id": 1}),
    )
    entry = SimpleNamespace(
        entry_id="entry-1",
        data={},
        runtime_data=ModbusRuntimeData(coordinator=coordinator),
    )
    added = []

    with (
        patch.object(module._LOGGER, "error") as error,
        patch(
            "custom_components.modbus_manager.keepalive_entities.add_keepalive_entities",
            return_value=0,
        ),
    ):
        asyncio.run(
            module.async_setup_entry(
                None, entry, lambda entities, **_: added.extend(entities)
            )
        )

    assert len(added) == 1
    error.assert_not_called()
