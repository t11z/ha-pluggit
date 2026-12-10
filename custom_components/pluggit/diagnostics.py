"""Diagnostics for Pluggit."""

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .coordinator import PluggitConfigEntry

TO_REDACT = {CONF_HOST, "serial_number"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PluggitConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    info = asdict(coordinator.device_info)
    info["components"] = sorted(
        flag.name or "" for flag in coordinator.device_info.components
    )
    return async_redact_data(
        {
            "entry": dict(entry.data),
            "device_info": info,
            "state": asdict(coordinator.data),
        },
        TO_REDACT,
    )
