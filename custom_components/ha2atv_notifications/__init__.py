"""HA2ATV Notifications: shows Home Assistant messages on Apple TV as a doorbell pop-up."""

import logging

import probatio

from homeassistant.components.homekit.const import DOMAIN as HOMEKIT_DOMAIN
from homeassistant.components.homekit.util import async_find_next_available_port
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_ENTITY_ID, CONF_ICON, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .alert_queue import Alert
from .automations import async_follow_automations
from .const import CONF_ADD_TO_HOME, CONF_HOMEKIT_ENTRY_ID, DOMAIN, HOMEKIT_FIRST_PORT
from .page import async_add_page, async_setup_page, remove_page
from .render import TILE_COLORS
from .screen import AlertsConfigEntry, AlertScreen, categories_store, remove_files, waiting_store

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BUTTON, Platform.CAMERA, Platform.EVENT, Platform.NOTIFY]

SERVICE_SEND = "send"
ATTR_MESSAGE = "message"
ATTR_TITLE = "title"
ATTR_COLOR = "color"
ATTR_CATEGORY = "category"
SEND_SCHEMA = probatio.Schema(
    {
        probatio.Required(ATTR_MESSAGE): cv.string,
        probatio.Optional(ATTR_TITLE): cv.string,
        probatio.Optional(ATTR_COLOR): probatio.In(TILE_COLORS),
        probatio.Optional(CONF_ICON): cv.icon,
        probatio.Optional(ATTR_CATEGORY): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Add the action that sends an alert with an icon."""

    async def _async_send(call: ServiceCall) -> None:
        entries: list[AlertsConfigEntry] = hass.config_entries.async_entries(DOMAIN)
        for entry in entries:
            if entry.state is ConfigEntryState.LOADED:
                await entry.runtime_data.async_send(
                    Alert(
                        call.data[ATTR_MESSAGE],
                        call.data.get(ATTR_TITLE),
                        call.data.get(CONF_ICON),
                        color=call.data.get(ATTR_COLOR),
                    ),
                    category=call.data.get(ATTR_CATEGORY),
                    context=call.context,
                )
                return
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="not_set_up"
        )

    async_follow_automations(hass)
    hass.services.async_register(DOMAIN, SERVICE_SEND, _async_send, SEND_SCHEMA)
    await async_setup_page(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AlertsConfigEntry) -> bool:
    """Set up the pretend doorbell."""
    screen = AlertScreen(hass, entry)
    await screen.async_start()
    entry.runtime_data = screen
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_add_page(hass)
    if entry.data.get(CONF_ADD_TO_HOME) and CONF_HOMEKIT_ENTRY_ID not in entry.data:
        entry.async_create_task(hass, _async_add_to_home(hass, entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AlertsConfigEntry) -> bool:
    """Take the pretend doorbell away."""
    await entry.runtime_data.async_close()
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    remove_page(hass)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: AlertsConfigEntry) -> None:
    """Remove the HomeKit doorbell this integration made, and the stored picture."""
    homekit_id = entry.data.get(CONF_HOMEKIT_ENTRY_ID)
    if homekit_id and hass.config_entries.async_get_entry(homekit_id):
        await hass.config_entries.async_remove(homekit_id)
    await waiting_store(hass).async_remove()
    await categories_store(hass).async_remove()
    await hass.async_add_executor_job(remove_files, hass)


async def _async_add_to_home(hass: HomeAssistant, entry: AlertsConfigEntry) -> None:
    """Have Home Assistant's HomeKit Bridge offer the camera as its own accessory.

    This is the step HomeKit Bridge itself runs for cameras chosen on its setup
    screen. It then shows the pairing QR code as a notification.
    """
    camera_id = er.async_get(hass).async_get_entity_id(
        Platform.CAMERA, DOMAIN, f"{entry.entry_id}_camera"
    )
    if camera_id is None or hass.states.get(camera_id) is None:
        _LOGGER.error("The camera is missing, so it was not added to Apple Home")
        return
    result = await hass.config_entries.flow.async_init(
        HOMEKIT_DOMAIN,
        context={"source": "accessory"},
        data={
            CONF_ENTITY_ID: camera_id,
            CONF_PORT: async_find_next_available_port(hass, HOMEKIT_FIRST_PORT),
        },
    )
    if result["type"] is not FlowResultType.CREATE_ENTRY:
        _LOGGER.error("HomeKit Bridge did not add the camera: %s", result)
        return
    hass.config_entries.async_update_entry(
        entry,
        data={**entry.data, CONF_HOMEKIT_ENTRY_ID: result["result"].entry_id},
    )
