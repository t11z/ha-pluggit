"""Fixtures for the Pluggit integration tests."""

from collections.abc import AsyncIterator, Generator
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import PropertyMock, patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.syrupy import HomeAssistantSnapshotExtension
from syrupy.assertion import SnapshotAssertion

from custom_components.pluggit.const import DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

SERIAL = "1903051550882"

# Raw register values read from a Pluggit AP310 (firmware 2.68), low word first.
AP310_REGISTERS: dict[int, list[int]] = {
    2: [13795, 512],
    4: [12450, 5814, 443, 0],
    8: [25942, 29806, 27753, 29793, 28521, 8302, 28277, 29801] + [0] * 8,
    24: [580, 0],
    100: [24577, 17550],
    102: [3728, 17549],
    108: [47719, 27418],
    132: [34338, 16697],
    134: [47974, 16773],
    136: [41450, 16833],
    138: [22995, 16717],
    140: [0, 17072],
    160: [0, 0],
    168: [4, 0],
    196: [0, 0],
    198: [0, 0],
    324: [2, 0],
    430: [0, 0],
    444: [0, 16720],
    446: [0, 16808],
    448: [0, 0],
    466: [2, 0],
    472: [1, 0],
    516: [0, 0],
    554: [133, 0],
    556: [360, 0],
    610: [13607, 512],
    612: [1, 0],
    624: [62015, 0],
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load custom_components in every test."""


@pytest.fixture
def mock_unit() -> MockModbusUnit:
    """A mock Modbus unit answering like an AP310."""
    unit = MockModbusConnection().for_unit(1)
    for address, words in AP310_REGISTERS.items():
        for i, word in enumerate(words):
            unit.holding[address + i] = word
    return unit


@pytest.fixture
def patch_unit(mock_unit: MockModbusUnit) -> Generator[MockModbusUnit]:
    """Hand the mock unit to the integration and its config flow."""

    @asynccontextmanager
    async def temporary_unit(*args: Any) -> AsyncIterator[MockModbusUnit]:
        yield mock_unit

    with (
        patch("custom_components.pluggit.async_get_unit", return_value=mock_unit),
        patch(
            "custom_components.pluggit.config_flow.async_get_temporary_unit",
            temporary_unit,
        ),
    ):
        yield mock_unit


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """A Pluggit config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Pluggit",
        unique_id=SERIAL,
        data={CONF_HOST: "192.0.2.10", CONF_PORT: 502},
    )


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the integration."""
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.fixture
def entity_registry_enabled_by_default() -> Generator[None]:
    """Enable entities that are disabled by default."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        return_value=True,
        new_callable=PropertyMock,
    ):
        yield


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    """Serialize Home Assistant objects without volatile fields."""
    return snapshot.use_extension(HomeAssistantSnapshotExtension)
