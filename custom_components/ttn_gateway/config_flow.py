"""Adding a The Things Gateway by its address on the local network."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST

from .const import DOMAIN, NAME
from .coordinator import CannotConnectError, InvalidDataError, async_fetch_status

_LOGGER = logging.getLogger(__name__)


class TTNGatewayConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for TTN Gateway.

    The status page has no gateway ID or EUI, so a gateway is known by its address.
    """

    VERSION = 1

    async def _async_check(self, host: str, errors: dict[str, str]) -> bool:
        """Read the status page; on failure, set the error to show."""
        try:
            await async_fetch_status(self.hass, host)
        except CannotConnectError as err:
            _LOGGER.debug("Cannot connect to %s: %s", host, err)
            errors["base"] = "cannot_connect"
        except InvalidDataError as err:
            _LOGGER.debug("No gateway status at %s: %s", host, err)
            errors["base"] = "invalid_data"
        except Exception:
            _LOGGER.exception("Unexpected error reading %s", host)
            errors["base"] = "unknown"
        return not errors

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the address of the gateway."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()
            if await self._async_check(host, errors):
                return self.async_create_entry(title=NAME, data={CONF_HOST: host})
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}), user_input
            ),
            errors=errors,
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """Import the gateway from the old YAML sensor platform."""
        host = import_data[CONF_HOST].strip()
        await self.async_set_unique_id(host)
        self._abort_if_unique_id_configured()
        errors: dict[str, str] = {}
        if not await self._async_check(host, errors):
            return self.async_abort(reason=errors["base"])
        return self.async_create_entry(title=NAME, data={CONF_HOST: host})

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The gateway got another address."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if host != entry.unique_id:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
            if await self._async_check(host, errors):
                return self.async_update_reload_and_abort(
                    entry, unique_id=host, data_updates={CONF_HOST: host}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}), user_input or entry.data
            ),
            errors=errors,
        )
