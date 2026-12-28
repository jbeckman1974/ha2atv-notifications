"""The camera whose picture is the current alert."""

from homeassistant.components.camera import Camera
from homeassistant.components.stream import Stream
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import AlertsEntity
from .screen import AlertsConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AlertsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the camera."""
    async_add_entities([AlertCamera(entry)])


class AlertCamera(AlertsEntity, Camera):
    """Shows the current alert as a still picture."""

    _attr_name = None

    def __init__(self, entry: AlertsConfigEntry) -> None:
        """Set up the camera."""
        Camera.__init__(self)
        AlertsEntity.__init__(self, entry, "camera")

    async def async_added_to_hass(self) -> None:
        """Follow the picture."""
        await super().async_added_to_hass()
        self.screen.on_picture = self.async_write_ha_state

    async def async_will_remove_from_hass(self) -> None:
        """Stop following the picture."""
        self.screen.on_picture = None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the current alert."""
        return self.screen.image

    async def stream_source(self) -> str:
        """Return the video HomeKit plays when the camera is opened."""
        return self.screen.stream_source

    async def async_create_stream(self) -> Stream | None:
        """Offer no live video outside HomeKit, so apps show the picture instead.

        The source above carries options that only HomeKit's player understands.
        """
        return None
