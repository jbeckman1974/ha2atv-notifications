"""Setup screens for HA2ATV Notifications."""

from typing import Any

import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import BooleanSelector

from .const import (
    CONF_ADD_TO_HOME,
    CONF_KEEP_COPY,
    CONF_SHOW_NOTIFICATIONS,
    DOMAIN,
    HA2ATV_URL,
)


class AlertsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adds the pretend doorbell."""

    VERSION = 1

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
