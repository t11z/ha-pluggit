"""Tests for Pluggit sensors."""

from collections.abc import Generator
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import setup_integration


@pytest.fixture(autouse=True)
def only_this_platform() -> Generator[None]:
    """Load only the platform under test."""
    with patch("custom_components.pluggit.PLATFORMS", [Platform.SENSOR]):
        yield


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_sensors(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    await setup_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


async def test_room_sensor_only_with_t5(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    patch_unit.holding[140] = 0
    patch_unit.holding[141] = 16820  # 22.5 °C
    await setup_integration(hass, mock_config_entry)
    assert hass.states.get("sensor.pluggit_room_temperature").state == "22.5"


async def test_unknown_mode_is_unknown(
    hass: HomeAssistant,
    patch_unit: MockModbusUnit,
    mock_config_entry: MockConfigEntry,
) -> None:
    patch_unit.holding[472] = 99
    await setup_integration(hass, mock_config_entry)
    assert hass.states.get("sensor.pluggit_operating_mode").state == "unknown"
