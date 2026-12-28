"""Shows the words of each notification in Home Assistant's Activity."""

from collections.abc import Callable

from homeassistant.components.logbook import (
    LOGBOOK_ENTRY_ICON,
    LOGBOOK_ENTRY_MESSAGE,
    LOGBOOK_ENTRY_NAME,
)
from homeassistant.core import Event, HomeAssistant, callback

from .const import DOMAIN, EVENT_SHOWN


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[Event], dict[str, str]]], None],
) -> None:
    """Tell Activity how to describe a notification."""

    @callback
    def _describe(event: Event) -> dict[str, str]:
        data = event.data
        # Without the entity, or Activity would write its name, "Ring", instead.
        return {
            LOGBOOK_ENTRY_NAME: data.get("name", "HA2ATV"),
            LOGBOOK_ENTRY_MESSAGE: f"showed “{data.get('text', '')}”",
            LOGBOOK_ENTRY_ICON: "mdi:television",
        }

    async_describe_event(DOMAIN, EVENT_SHOWN, _describe)
