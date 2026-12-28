"""Setup screens for HA2ATV Alerts."""

from typing import Any

import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import BooleanSelector

from .const import CONF_ADD_TO_HOME, CONF_KEEP_COPY, DOMAIN, HA2ATV_URL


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
            description_placeholders={"ha2atv_url": HA2ATV_URL},
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_ADD_TO_HOME, default=True): BooleanSelector(),
                    probatio.Required(CONF_KEEP_COPY, default=True): BooleanSelector(),
                }
            ),
        )
