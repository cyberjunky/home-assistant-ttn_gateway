"""Reading the status page of a The Things Gateway every 30 seconds."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, REQUEST_TIMEOUT, SCAN_INTERVAL, STATUS_URL

_LOGGER = logging.getLogger(__name__)

type TTNGatewayConfigEntry = ConfigEntry[TTNGatewayCoordinator]


class CannotConnectError(Exception):
    """The gateway does not answer."""


class InvalidDataError(Exception):
    """Something answers, but it is not the status of a The Things Gateway."""


async def async_fetch_status(hass: HomeAssistant, host: str) -> dict[str, Any]:
    """Read status.cgi of the gateway at host."""
    session = async_get_clientsession(hass)
    url = STATUS_URL.format(host=host)
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            response = await session.get(url)
            response.raise_for_status()
            # The gateway sends its JSON as text/html
            data = await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError) as err:
        raise CannotConnectError(f"{url}: {err or type(err).__name__}") from err
    except ValueError as err:
        raise InvalidDataError(f"{url}: {err}") from err
    # Every firmware release starts its status with "gateway": true
    if not isinstance(data, dict) or "gateway" not in data:
        raise InvalidDataError(f"{url} is not the status of a The Things Gateway")
    _LOGGER.debug("Status of %s: %s", host, data)
    return data


class TTNGatewayCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """One gateway. Its data is the JSON status as the gateway sends it."""

    config_entry: TTNGatewayConfigEntry

    def __init__(self, hass: HomeAssistant, entry: TTNGatewayConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.host: str = entry.data[CONF_HOST]

    async def _async_update_data(self) -> dict[str, Any]:
        """Read the gateway."""
        try:
            return await async_fetch_status(self.hass, self.host)
        except (CannotConnectError, InvalidDataError) as err:
            raise UpdateFailed(str(err)) from err
