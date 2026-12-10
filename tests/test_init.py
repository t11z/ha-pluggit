"""Tests for setting up and unloading Pluggit."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant

from .conftest import setup_integration


async def test_setup_and_unload(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    patch_unit.fail_requests(ModbusConnectionError("down"))
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retry_after_info(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Live values fail while the device info could be read."""
    patch_unit.fail_read(472, ModbusConnectionError("down"))
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unavailable_and_back(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_integration(hass, mock_config_entry)
    entity = "sensor.pluggit_outdoor_air_temperature"
    assert hass.states.get(entity).state == "11.6"

    patch_unit.fail_requests(ModbusConnectionError("down"))
    freezer.tick(timedelta(seconds=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == STATE_UNAVAILABLE

    patch_unit.fail_requests(None)
    freezer.tick(timedelta(seconds=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "11.6"
