"""Sends alerts with Home Assistant's own send message action."""

from homeassistant.components.notify import NotifyEntity, NotifyEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .alert_queue import Alert
from .entity import AlertsEntity, add_for_each_doorbell
from .screen import AlertsConfigEntry, Doorbell


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the message box."""
    add_for_each_doorbell(entry, async_add_entities, AlertNotify)


class AlertNotify(AlertsEntity, NotifyEntity):
    """Shows any message sent to it on Apple TV."""

    _attr_name = None
    _attr_supported_features = NotifyEntityFeature.TITLE

    def __init__(self, entry: AlertsConfigEntry, doorbell: Doorbell) -> None:
        """Set up the message box."""
        super().__init__(entry, doorbell, "notify")

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        """Show a message."""
        await self.screen.async_send(
            Alert(message, title), context=self._context, tvs=self.tvs
        )
