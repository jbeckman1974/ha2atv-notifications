"""The button that sends a test alert."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import AlertsEntity
from .screen import AlertsConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the button."""
    async_add_entities([TestAlertButton(entry)])


class TestAlertButton(AlertsEntity, ButtonEntity):
    """Rings the television without an automation."""

    _attr_translation_key = "test_notification"

    def __init__(self, entry: AlertsConfigEntry) -> None:
        """Set up the button."""
        super().__init__(entry, "test_notification")

    async def async_press(self) -> None:
        """Send a test alert."""
        await self.screen.async_send_test()
