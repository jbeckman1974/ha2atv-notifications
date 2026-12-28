"""Finds the Home Assistant category of the automation that sent an alert."""

from homeassistant.components.automation import (
    DOMAIN as AUTOMATION_DOMAIN,
    EVENT_AUTOMATION_TRIGGERED,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers import category_registry as cr, entity_registry as er
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

# Enough for an alert sent long after its automation started, in a busy home.
_REMEMBERED = 2000
_RUNS: HassKey[dict[str, str]] = HassKey(f"{DOMAIN}.automation_runs")


@callback
def async_follow_automations(hass: HomeAssistant) -> None:
    """Remember which automation started each run.

    Everything a run does carries the same context, also through scripts.
    """
    runs = hass.data[_RUNS] = {}

    @callback
    def _remember(event: Event) -> None:
        runs[event.context.id] = event.data[ATTR_ENTITY_ID]
        if len(runs) > _REMEMBERED:
            del runs[next(iter(runs))]

    hass.bus.async_listen(EVENT_AUTOMATION_TRIGGERED, _remember)


@callback
def automation_category(
    hass: HomeAssistant, context: Context | None
) -> tuple[str, str] | None:
    """Return the name and id of the sending automation's category, if any."""
    if context is None or (automation := hass.data[_RUNS].get(context.id)) is None:
        return None
    entry = er.async_get(hass).async_get(automation)
    if entry is None or (key := entry.categories.get(AUTOMATION_DOMAIN)) is None:
        return None
    category = cr.async_get(hass).async_get_category(
        scope=AUTOMATION_DOMAIN, category_id=key
    )
    return (category.name, category.category_id) if category else None
