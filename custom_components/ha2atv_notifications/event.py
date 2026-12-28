"""The doorbell that makes Apple TV show the camera."""

from homeassistant.components.event import (
    DoorbellEventType,
    EventDeviceClass,
    EventEntity,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import AlertsEntity, add_for_each_doorbell
from .screen import AlertsConfigEntry, Doorbell


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the doorbell."""
    add_for_each_doorbell(entry, async_add_entities, AlertDoorbell)


class AlertDoorbell(AlertsEntity, EventEntity):
    """Rings once for each alert picture."""

    _attr_device_class = EventDeviceClass.DOORBELL
    _attr_event_types = [DoorbellEventType.RING]
    _attr_translation_key = "doorbell"

    def __init__(self, entry: AlertsConfigEntry, doorbell: Doorbell) -> None:
        """Set up the doorbell."""
        super().__init__(entry, doorbell, "doorbell")

    async def async_added_to_hass(self) -> None:
        """Listen for rings."""
        await super().async_added_to_hass()
        self.doorbell.on_ring = self._async_ring

    async def async_will_remove_from_hass(self) -> None:
        """Stop listening for rings."""
        self.doorbell.on_ring = None

    @callback
    def _async_ring(self) -> None:
        self._trigger_event(DoorbellEventType.RING)
        self.async_write_ha_state()
