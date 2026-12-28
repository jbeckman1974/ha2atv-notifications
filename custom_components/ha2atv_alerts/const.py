"""Constants for HA2ATV Alerts."""

from typing import Final

DOMAIN: Final = "ha2atv_alerts"

CONF_ADD_TO_HOME: Final = "add_to_home"
CONF_KEEP_COPY: Final = "keep_copy"
CONF_LARGE_TEXT: Final = "large_text"
CONF_LIGHT: Final = "light"
CONF_SHOW_TIME: Final = "show_time"
CONF_HOMEKIT_ENTRY_ID: Final = "homekit_entry_id"

# Apple TV showed the pop-up for 32 seconds when timed on tvOS 27.3. A second ring
# in that time does not change what is on screen, so alerts that arrive while one is
# showing wait a little longer than that, then appear together.
POPUP_SECONDS: Final = 36
# Home Assistant keeps the 12 or 24 hour choice per person, not for the whole home,
# so the clock follows the country set in Home Assistant.
TWELVE_HOUR_COUNTRIES: Final = frozenset(
    {"AU", "BD", "CA", "CO", "EG", "IN", "MY", "NZ", "PH", "PK", "SA", "US"}
)
CLIP_TIMEOUT_SECONDS: Final = 10
HOMEKIT_FIRST_PORT: Final = 21100
