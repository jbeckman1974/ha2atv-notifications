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
from homeassistant.helpers.selector import (
    BooleanSelector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_ADD_TO_HOME,
    CONF_BACKGROUND,
    CONF_ICON_COLOR,
    CONF_ICON_SIZE,
    CONF_KEEP_COPY,
    CONF_TEXT_SIZE,
    CONF_TIME,
    DOMAIN,
)
from .render import BACKGROUNDS, ICON_SIZES, TEXT_SIZES, TILE_COLORS

# Each choice on the options screen. The first one is what a new setup uses.
CHOICES = {
    CONF_TEXT_SIZE: list(TEXT_SIZES),
    CONF_ICON_SIZE: list(ICON_SIZES),
    CONF_ICON_COLOR: list(TILE_COLORS),
    CONF_BACKGROUND: list(BACKGROUNDS),
    CONF_TIME: ["automatic", "12_hour", "24_hour", "off"],
}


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
        fields: dict[probatio.Required, Any] = {
            probatio.Required(key, default=now.get(key, choices[0])): SelectSelector(
                SelectSelectorConfig(
                    options=choices,
                    translation_key="color" if key == CONF_ICON_COLOR else key,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            )
            for key, choices in CHOICES.items()
        }
        keep = now.get(CONF_KEEP_COPY, True)
        fields[probatio.Required(CONF_KEEP_COPY, default=keep)] = BooleanSelector()
        return self.async_show_form(step_id="init", data_schema=probatio.Schema(fields))
