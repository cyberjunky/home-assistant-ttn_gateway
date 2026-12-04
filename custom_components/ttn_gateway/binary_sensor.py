"""Binary sensors of a The Things Gateway: network and broker connection, and its state."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TTNGatewayConfigEntry
from .entity import TTNGatewayEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class TTNGatewayBinarySensorEntityDescription(BinarySensorEntityDescription):
    """A binary sensor, and the field of status.cgi it shows."""

    status_key: str


BINARY_SENSORS: tuple[TTNGatewayBinarySensorEntityDescription, ...] = (
    TTNGatewayBinarySensorEntityDescription(
        key="brokerconnected",
        status_key="connbroker",
        translation_key="broker_connected",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
    ),
    TTNGatewayBinarySensorEntityDescription(
        key="connected",
        status_key="connected",
        translation_key="connected",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewayBinarySensorEntityDescription(
        key="configured",
        status_key="configured",
        translation_key="configured",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewayBinarySensorEntityDescription(
        key="activationlocked",
        status_key="activation_locked",
        translation_key="activation_locked",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    TTNGatewayBinarySensorEntityDescription(
        key="estore",
        status_key="estor",
        translation_key="external_storage",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Always on: the firmware reports "gateway": true. Kept from the YAML sensor, off by default.
    TTNGatewayBinarySensorEntityDescription(
        key="gateway",
        status_key="gateway",
        translation_key="gateway",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TTNGatewayConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of a gateway."""
    coordinator = entry.runtime_data
    async_add_entities(
        TTNGatewayBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class TTNGatewayBinarySensor(TTNGatewayEntity, BinarySensorEntity):
    """A binary sensor of the gateway."""

    entity_description: TTNGatewayBinarySensorEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return the state the gateway reports."""
        value = self.coordinator.data.get(self.entity_description.status_key)
        return value if isinstance(value, bool) else None
