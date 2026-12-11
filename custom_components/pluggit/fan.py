"""Fan platform for Pluggit."""

import asyncio
from collections.abc import Awaitable
from typing import Any, override

from modbus_connection import ModbusError
from pypluggit import ModeCommand, UnitMode
from pypluggit.const import FAN_LEVEL_MAX

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.percentage import (
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)

from .const import DOMAIN
from .coordinator import PluggitConfigEntry, PluggitCoordinator
from .entity import PluggitEntity

PARALLEL_UPDATES = 1

SPEED_RANGE = (1, FAN_LEVEL_MAX)

# The unit takes about a second to report a new operating mode.
MODE_SWITCH_DELAY = 1.5

PRESET_MANUAL = "manual"
PRESET_DEMAND = "demand"
PRESET_WEEK_PROGRAM = "week_program"
PRESET_AWAY = "away"
PRESET_FIREPLACE = "fireplace"

# Preset -> (reported mode, command that starts it).
PRESETS: dict[str, tuple[UnitMode, ModeCommand]] = {
    PRESET_MANUAL: (UnitMode.MANUAL, ModeCommand.MANUAL),
    PRESET_DEMAND: (UnitMode.DEMAND, ModeCommand.DEMAND),
    PRESET_WEEK_PROGRAM: (UnitMode.WEEK_PROGRAM, ModeCommand.WEEK_PROGRAM),
    PRESET_AWAY: (UnitMode.AWAY, ModeCommand.START_AWAY),
    PRESET_FIREPLACE: (UnitMode.FIREPLACE, ModeCommand.START_FIREPLACE),
}

# Temporary modes have to be ended explicitly; the unit then returns to the
# mode it was in before.
END_COMMANDS: dict[int, ModeCommand] = {
    UnitMode.AWAY: ModeCommand.END_AWAY,
    UnitMode.FIREPLACE: ModeCommand.END_FIREPLACE,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PluggitConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Pluggit fan."""
    async_add_entities([PluggitFan(entry.runtime_data)])


class PluggitFan(PluggitEntity, FanEntity):
    """The ventilation of a Pluggit unit."""

    _attr_name = None
    _attr_translation_key = "ventilation"
    _attr_speed_count = FAN_LEVEL_MAX
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator: PluggitCoordinator) -> None:
        """Initialize the fan."""
        super().__init__(coordinator, "ventilation")
        self._attr_preset_modes = list(PRESETS)

    @property
    @override
    def is_on(self) -> bool:
        """Return whether the fans are running."""
        return self.coordinator.data.fan_level > 0

    @property
    @override
    def percentage(self) -> int:
        """Return the fan level as a percentage."""
        level = self.coordinator.data.fan_level
        if level <= 0:
            return 0
        return ranged_value_to_percentage(SPEED_RANGE, level)

    @property
    @override
    def preset_mode(self) -> str | None:
        """Return the active operating mode, if it is one of the presets."""
        mode = self.coordinator.data.unit_mode
        for preset, (preset_mode, _) in PRESETS.items():
            if mode == preset_mode:
                return preset
        return None

    async def _async_call(self, call: Awaitable[None]) -> None:
        try:
            await call
        except ModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_error",
                translation_placeholders={"error": str(err)},
            ) from err

    async def _async_set_level(self, level: int) -> None:
        await self._async_call(self.coordinator.device.async_set_fan_level(level))

    async def _async_set_preset(self, preset_mode: str) -> None:
        target_mode, command = PRESETS[preset_mode]
        current = self.coordinator.data.unit_mode
        if current == target_mode:
            return
        device = self.coordinator.device
        if (end := END_COMMANDS.get(current)) is not None:
            # A command sent right after an end command is lost, and the unit
            # stays in the temporary mode. Wait until it has returned to the
            # previous mode, which may already be the one requested.
            await self._async_call(device.async_send_mode_command(end))
            await asyncio.sleep(MODE_SWITCH_DELAY)
            await self.coordinator.async_refresh()
            if self.coordinator.data.unit_mode == target_mode:
                return
        await self._async_call(device.async_send_mode_command(command))
        await asyncio.sleep(MODE_SWITCH_DELAY)

    @override
    async def async_set_percentage(self, percentage: int) -> None:
        """Set the fan level."""
        if percentage == 0:
            await self._async_set_level(0)
        else:
            level = round(percentage_to_ranged_value(SPEED_RANGE, percentage))
            await self._async_set_level(level)
        await self.coordinator.async_request_refresh()

    @override
    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Switch the operating mode."""
        await self._async_set_preset(preset_mode)
        await self.coordinator.async_request_refresh()

    @override
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn the fans on."""
        if preset_mode is not None:
            await self._async_set_preset(preset_mode)
        if percentage is not None:
            await self.async_set_percentage(percentage)
            return
        if preset_mode is None and not self.is_on:
            await self._async_set_level(1)
        await self.coordinator.async_request_refresh()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the fans."""
        await self._async_set_level(0)
        await self.coordinator.async_request_refresh()
