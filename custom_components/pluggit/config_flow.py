"""Config flow for Pluggit."""

from collections.abc import Mapping
from typing import Any, override

from modbus_connection import ModbusError, ModbusTcpParams
import probatio
from pypluggit import Pluggit

from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.exceptions import HomeAssistantError

from .const import DEFAULT_PORT, DOMAIN, LOGGER, UNIT_ID

DATA_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_HOST): str,
        probatio.Optional(CONF_PORT, default=DEFAULT_PORT): probatio.Port(),
    }
)


class PluggitConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Pluggit."""

    async def _async_read_serial(self, host: str, port: int) -> str:
        """Connect to the unit and return its serial number."""
        async with async_get_temporary_unit(
            self.hass, ModbusTcpParams(host=host, port=port), UNIT_ID
        ) as unit:
            info = await Pluggit(unit).async_get_device_info()
        return str(info.serial_number)

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the unit's address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                serial = await self._async_read_serial(
                    user_input[CONF_HOST], user_input[CONF_PORT]
                )
            except ModbusError, HomeAssistantError, ValueError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                LOGGER.exception("Unexpected error")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(serial, raise_on_progress=False)
                if self.source == SOURCE_RECONFIGURE:
                    self._abort_if_unique_id_mismatch()
                    return self.async_update_reload_and_abort(
                        self._get_reconfigure_entry(), data_updates=user_input
                    )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Pluggit", data=user_input)

        suggested: Mapping[str, Any] = user_input or (
            self._get_reconfigure_entry().data
            if self.source == SOURCE_RECONFIGURE
            else {}
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(DATA_SCHEMA, suggested),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: Mapping[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the unit's address."""
        return await self.async_step_user()
