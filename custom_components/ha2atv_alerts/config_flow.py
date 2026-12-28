"""Setup screens for HA2ATV Alerts."""

from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import BooleanSelector

from .const import (
    CONF_ADD_TO_HOME,
    CONF_KEEP_COPY,
    CONF_LARGE_TEXT,
    CONF_LIGHT,
    CONF_SHOW_TIME,
    DOMAIN,
)


class AlertsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adds the pretend doorbell."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the two setup questions."""
        if user_input is not None:
            return self.async_create_entry(
                title="TV alerts",
                data={CONF_ADD_TO_HOME: user_input[CONF_ADD_TO_HOME]},
                options={CONF_KEEP_COPY: user_input[CONF_KEEP_COPY]},
            )
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_ADD_TO_HOME, default=True): BooleanSelector(),
                    probatio.Required(CONF_KEEP_COPY, default=True): BooleanSelector(),
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        """Return the options screen."""
        return AlertsOptionsFlow()


class AlertsOptionsFlow(OptionsFlowWithReload):
    """Changes how alerts look and whether a copy is kept."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        now = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {
                    probatio.Required(key, default=now.get(key, usual)): BooleanSelector()
                    for key, usual in (
                        (CONF_LARGE_TEXT, False),
                        (CONF_LIGHT, False),
                        (CONF_SHOW_TIME, True),
                        (CONF_KEEP_COPY, True),
                    )
                }
            ),
        )
