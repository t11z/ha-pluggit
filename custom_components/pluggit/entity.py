"""Base entity for Pluggit."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PluggitCoordinator


class PluggitEntity(CoordinatorEntity[PluggitCoordinator]):
    """A Pluggit entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PluggitCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.serial_number}-{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.serial_number)},
            manufacturer="Pluggit",
            name=coordinator.config_entry.title,
            serial_number=coordinator.serial_number,
            sw_version=coordinator.device_info.firmware_version,
        )
