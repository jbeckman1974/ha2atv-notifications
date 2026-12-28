"""The one device that holds the camera, the doorbell and the message box."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .screen import AlertsConfigEntry


class AlertsEntity(Entity):
    """Part of the virtual doorbell device.

    HomeKit Bridge links the doorbell to the camera because they share a device.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: AlertsConfigEntry, key: str) -> None:
        """Set up the entity."""
        self.screen = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="HA2ATV virtual doorbell",
            manufacturer="HA2ATV",
            entry_type=DeviceEntryType.SERVICE,
        )
