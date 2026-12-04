"""The gateway as a device, and the base of its entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL, NAME
from .coordinator import TTNGatewayCoordinator


def _version(value: object) -> str | None:
    """Drop the build time: "v1.0.8-1a2b3c4d (2020-06-15T06:39:03Z)" becomes "v1.0.8-1a2b3c4d"."""
    if not isinstance(value, str) or not value:
        return None
    return value.split(" ", 1)[0]


class TTNGatewayEntity(CoordinatorEntity[TTNGatewayCoordinator]):
    """An entity of the gateway."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: TTNGatewayCoordinator, description: EntityDescription) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        data = coordinator.data
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=NAME,
            manufacturer=MANUFACTURER,
            model=MODEL,
            hw_version=data.get("hwversion") or None,
            sw_version=_version(data.get("fwversion")),
            configuration_url=f"http://{coordinator.host}",
        )
