"""Constants for HA2ATV Alerts."""

from typing import Final

DOMAIN: Final = "ha2atv_alerts"

CONF_ADD_TO_HOME: Final = "add_to_home"
CONF_KEEP_COPY: Final = "keep_copy"
CONF_HOMEKIT_ENTRY_ID: Final = "homekit_entry_id"

# Apple TV keeps the doorbell pop-up on screen for about this long. Alerts that
# arrive while one is showing wait, then appear together.
POPUP_SECONDS: Final = 20
CLIP_TIMEOUT_SECONDS: Final = 10
HOMEKIT_FIRST_PORT: Final = 21100
