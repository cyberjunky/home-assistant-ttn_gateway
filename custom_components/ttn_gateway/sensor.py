"""Sensors of a The Things Gateway: packet counters, uptime, versions and network details."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import voluptuous as vol
from homeassistant.components.sensor import (
    PLATFORM_SCHEMA as SENSOR_PLATFORM_SCHEMA,
)
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import SOURCE_IMPORT
from homeassistant.const import CONF_HOST, CONF_RESOURCES, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.entity_platform import (
    AddConfigEntryEntitiesCallback,
    AddEntitiesCallback,
)
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType, StateType

from .const import DOMAIN, NAME
from .coordinator import TTNGatewayConfigEntry
from .entity import TTNGatewayEntity

PARALLEL_UPDATES = 0

# What the gateway reports as its network interface, and the state it gets in Home Assistant
INTERFACES = {
    "WIFI & Ethernet": "wifi_ethernet",
    "Ethernet": "ethernet",
    "WIFI": "wifi",
    "No": "none",
}

# The pre-2.0 YAML platform, read only to import it into a config entry
PLATFORM_SCHEMA = SENSOR_PLATFORM_SCHEMA.extend(
    {
        vol.Required(CONF_HOST): cv.string,
        vol.Optional(CONF_RESOURCES): vol.All(cv.ensure_list, [cv.string]),
    }
)


@dataclass(frozen=True, kw_only=True)
class TTNGatewaySensorEntityDescription(SensorEntityDescription):
    """A sensor, and the field of status.cgi it shows."""

    status_key: str


SENSORS: tuple[TTNGatewaySensorEntityDescription, ...] = (
    TTNGatewaySensorEntityDescription(
        key="packetsup",
        status_key="pup",
        translation_key="packets_up",
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    TTNGatewaySensorEntityDescription(
        key="packetsdown",
        status_key="pdown",
        translation_key="packets_down",
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    TTNGatewaySensorEntityDescription(
        key="uptime",
        status_key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="interface",
        status_key="interface",
        translation_key="interface",
        device_class=SensorDeviceClass.ENUM,
        options=list(INTERFACES.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="ssid",
        status_key="ssid",
        translation_key="ssid",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="region",
        status_key="region",
        translation_key="region",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="gwcard",
        status_key="gwcard",
        translation_key="gateway_card",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="hwversion",
        status_key="hwversion",
        translation_key="hardware_version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="blversion",
        status_key="blversion",
        translation_key="bootloader_version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewaySensorEntityDescription(
        key="fwversion",
        status_key="fwversion",
        translation_key="firmware_version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Import the old YAML platform into a config entry, and ask to remove the YAML."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_IMPORT}, data={CONF_HOST: config[CONF_HOST]}
    )
    imported = result["type"] is FlowResultType.CREATE_ENTRY or (
        result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"
    )
    reason = "deprecated_yaml" if imported else "deprecated_yaml_import_failed"
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{reason}_{config[CONF_HOST]}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=reason,
        translation_placeholders={"host": config[CONF_HOST], "integration_title": NAME},
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TTNGatewayConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of a gateway."""
    coordinator = entry.runtime_data
    async_add_entities(TTNGatewaySensor(coordinator, description) for description in SENSORS)


class TTNGatewaySensor(TTNGatewayEntity, SensorEntity):
    """A sensor of the gateway."""

    entity_description: TTNGatewaySensorEntityDescription

    @property
    def native_value(self) -> StateType:
        """Return the value the gateway reports."""
        value: Any = self.coordinator.data.get(self.entity_description.status_key)
        if self.entity_description.device_class is SensorDeviceClass.ENUM:
            return INTERFACES.get(value)
        if value is None or value == "":
            return None
        return value
