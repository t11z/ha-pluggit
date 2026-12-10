"""Tests for the Pluggit fan."""

from collections.abc import Generator
from typing import Any
from unittest.mock import patch

from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit, WriteEvent
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.fan import (
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    DOMAIN as FAN_DOMAIN,
    SERVICE_SET_PERCENTAGE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .conftest import setup_integration


@pytest.fixture(autouse=True)
def only_this_platform() -> Generator[None]:
    """Load only the platform under test, without waiting for mode switches."""
    with (
        patch("custom_components.pluggit.PLATFORMS", [Platform.FAN]),
        patch("custom_components.pluggit.fan.MODE_SWITCH_DELAY", 0),
    ):
        yield


ENTITY_ID = "fan.pluggit"
FAN_LEVEL = 324
MODE_COMMAND = 168
UNIT_MODE = 472


def record_writes(unit: MockModbusUnit) -> list[tuple[int, list[int]]]:
    """Record every register write the integration makes."""
    writes: list[tuple[int, list[int]]] = []

    def record(event: WriteEvent) -> None:
        writes.append((event.address, [int(v) for v in event.values]))

    unit.on_write(record)
    return writes


async def call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(
        FAN_DOMAIN, service, {ATTR_ENTITY_ID: ENTITY_ID, **data}, blocking=True
    )


async def test_fan(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    await setup_integration(hass, mock_config_entry)
    entries = er.async_entries_for_config_entry(
        entity_registry, mock_config_entry.entry_id
    )
    fan_entries = [e for e in entries if e.domain == FAN_DOMAIN]
    assert len(fan_entries) == 1
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    ("percentage", "level"), [(25, 1), (50, 2), (75, 3), (100, 4), (0, 0)]
)
async def test_set_percentage(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
    percentage: int,
    level: int,
) -> None:
    await setup_integration(hass, mock_config_entry)
    await call(hass, SERVICE_SET_PERCENTAGE, **{ATTR_PERCENTAGE: percentage})
    assert patch_unit.holding[FAN_LEVEL] == level
    state = hass.states.get(ENTITY_ID)
    assert state.attributes[ATTR_PERCENTAGE] == percentage


async def test_turn_off_and_on(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    await call(hass, SERVICE_TURN_OFF)
    assert patch_unit.holding[FAN_LEVEL] == 0
    assert hass.states.get(ENTITY_ID).state == STATE_OFF

    await call(hass, SERVICE_TURN_ON)
    assert patch_unit.holding[FAN_LEVEL] == 1

    await call(hass, SERVICE_TURN_ON, **{ATTR_PERCENTAGE: 75})
    assert patch_unit.holding[FAN_LEVEL] == 3


async def test_turn_on_when_running_keeps_level(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    writes = record_writes(patch_unit)
    await call(hass, SERVICE_TURN_ON)
    assert writes == []


@pytest.mark.parametrize(
    ("preset", "command"),
    [("demand", 0x2), ("week_program", 0x8), ("away", 0x10), ("fireplace", 0x40)],
)
async def test_set_preset(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
    preset: str,
    command: int,
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert hass.states.get(ENTITY_ID).attributes[ATTR_PRESET_MODE] == "manual"
    writes = record_writes(patch_unit)
    await call(hass, SERVICE_SET_PRESET_MODE, **{ATTR_PRESET_MODE: preset})
    assert writes == [(MODE_COMMAND, [command, 0])]


async def test_set_current_preset_does_nothing(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    writes = record_writes(patch_unit)
    await call(hass, SERVICE_SET_PRESET_MODE, **{ATTR_PRESET_MODE: "manual"})
    assert writes == []


@pytest.mark.parametrize(("mode", "end"), [(5, 0x8010), (9, 0x8040)])
async def test_leave_temporary_mode(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
    mode: int,
    end: int,
) -> None:
    patch_unit.holding[UNIT_MODE] = mode
    await setup_integration(hass, mock_config_entry)
    writes = record_writes(patch_unit)
    await call(
        hass, SERVICE_TURN_ON, **{ATTR_PRESET_MODE: "manual", ATTR_PERCENTAGE: 50}
    )
    assert writes == [
        (MODE_COMMAND, [end, 0]),
        (MODE_COMMAND, [0x4, 0]),
        (FAN_LEVEL, [2, 0]),
    ]


async def test_unknown_mode_has_no_preset(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    patch_unit.holding[UNIT_MODE] = 15  # defrost
    await setup_integration(hass, mock_config_entry)
    assert hass.states.get(ENTITY_ID).attributes[ATTR_PRESET_MODE] is None


async def test_write_error(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    patch_unit.fail_write(FAN_LEVEL, ModbusConnectionError("down"))
    with pytest.raises(HomeAssistantError, match="Error sending the command"):
        await call(hass, SERVICE_SET_PERCENTAGE, **{ATTR_PERCENTAGE: 100})


async def test_end_command_returns_to_requested_mode(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Ending fireplace mode returns to manual; no further command is sent."""
    patch_unit.holding[UNIT_MODE] = 9

    def unit_behaviour(event: WriteEvent) -> None:
        if event.address == MODE_COMMAND and event.values[0] == 0x8040:
            patch_unit.holding[UNIT_MODE] = 1

    patch_unit.on_write(unit_behaviour)
    await setup_integration(hass, mock_config_entry)
    writes = record_writes(patch_unit)
    await call(hass, SERVICE_SET_PRESET_MODE, **{ATTR_PRESET_MODE: "manual"})
    assert writes == [(MODE_COMMAND, [0x8040, 0])]
    assert hass.states.get(ENTITY_ID).attributes[ATTR_PRESET_MODE] == "manual"
