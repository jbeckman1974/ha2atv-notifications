"""The device for each doorbell, with its camera, bell and message box."""

from collections.abc import Callable

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, MODEL_APPLE_TV
from .screen import AlertsConfigEntry, Doorbell


def add_for_each_doorbell(
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    make: Callable[[AlertsConfigEntry, Doorbell], Entity],
) -> None:
    """Add an entity to every doorbell, under its Apple TV if it is for one."""
    for doorbell in entry.runtime_data.doorbells:
        async_add_entities([make(entry, doorbell)], config_subentry_id=doorbell.tv_id)


class AlertsEntity(Entity):
    """Part of the virtual doorbell device.

    HomeKit Bridge links the doorbell to the camera because they share a device.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: AlertsConfigEntry, doorbell: Doorbell, key: str) -> None:
        """Set up the entity."""
        self.screen = entry.runtime_data
        self.doorbell = doorbell
        self.tvs = [doorbell.tv_id] if doorbell.tv_id else []
        self._attr_unique_id = f"{doorbell.key}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, doorbell.key)},
            name=doorbell.name,
            manufacturer="Nomi Digital",
            model=MODEL_APPLE_TV if doorbell.tv_id else "Virtual Doorbell",
            entry_type=DeviceEntryType.SERVICE,
        )
