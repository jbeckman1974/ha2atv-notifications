"""The button that sends a test alert."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import AlertsEntity, add_for_each_doorbell
from .screen import AlertsConfigEntry, Doorbell


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the button."""
    add_for_each_doorbell(entry, async_add_entities, TestAlertButton)


class TestAlertButton(AlertsEntity, ButtonEntity):
    """Rings the television without an automation."""

    _attr_translation_key = "test_notification"

    def __init__(self, entry: AlertsConfigEntry, doorbell: Doorbell) -> None:
        """Set up the button."""
        super().__init__(entry, doorbell, "test_notification")

    async def async_press(self) -> None:
        """Send a test alert."""
        await self.screen.async_send_test(self.tvs)
