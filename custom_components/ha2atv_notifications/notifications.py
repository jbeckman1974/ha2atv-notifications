"""Shows what Home Assistant adds to its Notifications list on Apple TV too."""

from collections import deque
from collections.abc import Callable

from homeassistant.components import persistent_notification
from homeassistant.components.homekit.const import DOMAIN as HOMEKIT_DOMAIN
from homeassistant.components.http.ban import (
    NOTIFICATION_ID_BAN,
    NOTIFICATION_ID_LOGIN,
)
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey
from homeassistant.util.uuid import random_uuid_hex

from .alert_queue import Alert
from .const import DOMAIN, MAX_COPIES, MAX_COPY_LENGTH, MAX_TITLE_LENGTH
from .plain_text import Repeats, SignInLimit, plain_text, without_links

_OWN_COPY = f"{DOMAIN}-"
# The two actions that add to the list. Other messages never reach it.
_ACTIONS = {("persistent_notification", "create"), ("notify", "persistent_notification")}
_REMEMBERED_CALLS = 20
# Anyone who can reach Home Assistant can cause these, without an account.
_SIGN_INS = {NOTIFICATION_ID_BAN, NOTIFICATION_ID_LOGIN}
_COPIES: HassKey[deque[str]] = HassKey(f"{DOMAIN}.copies")
_SIGN_IN_LIMIT: HassKey[SignInLimit] = HassKey(f"{DOMAIN}.sign_in_limit")


@callback
def async_keep_copy(hass: HomeAssistant, message: str, title: str) -> None:
    """Add a copy of an alert, marked so that it is not shown a second time.

    Only the newest copies stay, so a fault cannot fill Notifications.
    """
    key = f"{_OWN_COPY}{random_uuid_hex()}"
    copies = hass.data.setdefault(_COPIES, deque())
    copies.append(key)
    while len(copies) > MAX_COPIES:
        persistent_notification.async_dismiss(hass, copies.popleft())
    persistent_notification.async_create(
        hass,
        without_links(message[:MAX_COPY_LENGTH]),
        without_links(title[:MAX_TITLE_LENGTH]),
        key,
    )


@callback
def async_follow_notifications(
    hass: HomeAssistant,
    show: Callable[[Alert, Context | None], None],
    show_sign_ins: Callable[[], bool],
) -> CALLBACK_TYPE:
    """Call `show` for each new notification; return a function that stops it."""
    repeats = Repeats()
    # Kept apart from the entry, so that adding an Apple TV does not start it again.
    sign_ins = hass.data.setdefault(_SIGN_IN_LIMIT, SignInLimit())
    calls: deque[tuple[str, str, Context]] = deque(maxlen=_REMEMBERED_CALLS)

    @callback
    def _called(event: Event) -> None:
        # A notification does not say what made it, so note what automations ask for.
        # Home Assistant adds it straight after this event.
        if (event.data["domain"], event.data["service"]) in _ACTIONS:
            data = event.data["service_data"]
            if "message" in data:
                asked = (str(data["message"]), str(data.get("title") or ""))
                calls.append((*asked, event.context))

    @callback
    def _changed(
        update: persistent_notification.UpdateType,
        notifications: dict[str, persistent_notification.Notification],
    ) -> None:
        if update not in (
            persistent_notification.UpdateType.ADDED,
            persistent_notification.UpdateType.UPDATED,
        ):
            return
        for key, notification in notifications.items():
            if key.startswith(_OWN_COPY) or _is_pairing_code(hass, key):
                continue
            if key in _SIGN_INS and not (
                show_sign_ins() and sign_ins.allows(key, dt_util.utcnow().timestamp())
            ):
                continue
            message = str(notification["message"])
            title = str(notification["title"] or "")
            context = None
            for call in reversed(calls):
                if call[:2] == (message, title):
                    context = call[2]
                    calls.remove(call)
                    break
            text, heading = plain_text(message), plain_text(title)
            if (text or heading) and repeats.is_new(
                key,
                f"{heading}\n{text}",
                dt_util.utcnow().timestamp(),
                update=update is persistent_notification.UpdateType.UPDATED,
            ):
                alert = Alert(text, heading or None) if text else Alert(heading)
                show(alert, context)

    stops = [
        hass.bus.async_listen(EVENT_CALL_SERVICE, _called),
        persistent_notification.async_register_callback(hass, _changed),
    ]

    @callback
    def _stop() -> None:
        for stop in stops:
            stop()

    return _stop


@callback
def _is_pairing_code(hass: HomeAssistant, key: str) -> bool:
    """Return whether this is a HomeKit pairing code, which the room must not see."""
    entry = hass.config_entries.async_get_entry(key)
    return entry is not None and entry.domain == HOMEKIT_DOMAIN
