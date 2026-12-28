"""Sends alerts with Home Assistant's own send message action."""

from homeassistant.components.notify import NotifyEntity, NotifyEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .alert_queue import Alert
from .entity import AlertsEntity
from .screen import AlertsConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the message box."""
    async_add_entities([AlertNotify(entry, "notify")])


class AlertNotify(AlertsEntity, NotifyEntity):
    """Shows any message sent to it on Apple TV."""

    _attr_name = None
    _attr_supported_features = NotifyEntityFeature.TITLE

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        """Show a message."""
        await self.screen.async_send(Alert(message, title), context=self._context)
