"""Constants for the TTN Gateway integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "ttn_gateway"
NAME: Final = "TTN Gateway"

PLATFORMS: Final = [Platform.BINARY_SENSOR, Platform.SENSOR]

# The gateway serves its status as JSON (with a text/html content type) on its LAN address
STATUS_URL: Final = "http://{host}/status.cgi"
REQUEST_TIMEOUT: Final = 10
SCAN_INTERVAL: Final = timedelta(seconds=30)

MANUFACTURER: Final = "The Things Products"
MODEL: Final = "The Things Gateway"
