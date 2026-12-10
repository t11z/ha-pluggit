"""Data update coordinator for Pluggit."""

from typing import override

from modbus_connection import ModbusError
from pypluggit import Pluggit, PluggitDeviceInfo, PluggitState

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, LOGGER, SCAN_INTERVAL

type PluggitConfigEntry = ConfigEntry[PluggitCoordinator]


class PluggitCoordinator(DataUpdateCoordinator[PluggitState]):
    """Poll a Pluggit unit."""

    config_entry: PluggitConfigEntry
    device_info: PluggitDeviceInfo

    def __init__(
        self, hass: HomeAssistant, entry: PluggitConfigEntry, device: Pluggit
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.device = device
        assert entry.unique_id
        self.serial_number = entry.unique_id

    @override
    async def _async_setup(self) -> None:
        """Read the static device information once."""
        try:
            self.device_info = await self.device.async_get_device_info()
        except (ModbusError, ValueError) as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_error",
                translation_placeholders={"error": str(err)},
            ) from err

    @override
    async def _async_update_data(self) -> PluggitState:
        """Fetch the live values."""
        try:
            return await self.device.async_update()
        except (ModbusError, ValueError) as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_error",
                translation_placeholders={"error": str(err)},
            ) from err
