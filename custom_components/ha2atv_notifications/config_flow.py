"""Setup screens for HA2ATV Notifications."""

from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import BooleanSelector, TextSelector

from .const import (
    CONF_ADD_TO_HOME,
    CONF_KEEP_COPY,
    CONF_SHOW_NOTIFICATIONS,
    DOMAIN,
    HA2ATV_URL,
    SUBENTRY_APPLE_TV,
)


class AlertsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adds the pretend doorbell."""

    VERSION = 1

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Offer to add an Apple TV of its own."""
        return {SUBENTRY_APPLE_TV: AppleTVFlow}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the setup questions."""
        if user_input is not None:
            return self.async_create_entry(
                title="HA2ATV virtual doorbell",
                data={CONF_ADD_TO_HOME: user_input[CONF_ADD_TO_HOME]},
                options={
                    key: user_input[key]
                    for key in (CONF_SHOW_NOTIFICATIONS, CONF_KEEP_COPY)
                },
            )
        return self.async_show_form(
            step_id="user",
            description_placeholders={"ha2atv_url": HA2ATV_URL},
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_ADD_TO_HOME, default=True): BooleanSelector(),
                    probatio.Required(
                        CONF_SHOW_NOTIFICATIONS, default=True
                    ): BooleanSelector(),
                    probatio.Required(CONF_KEEP_COPY, default=True): BooleanSelector(),
                }
            ),
        )


class AppleTVFlow(ConfigSubentryFlow):
    """Adds a pretend doorbell for one Apple TV."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Ask for the name of the Apple TV."""
        errors = {}
        if user_input is not None:
            name = " ".join(user_input[CONF_NAME].split())
            taken = {tv.title.casefold() for tv in self._get_entry().subentries.values()}
            if not name:
                errors[CONF_NAME] = "no_name"
            elif name.casefold() in taken:
                errors[CONF_NAME] = "name_taken"
            else:
                return self.async_create_entry(title=name, data={})
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema({probatio.Required(CONF_NAME): TextSelector()}),
            errors=errors,
        )
