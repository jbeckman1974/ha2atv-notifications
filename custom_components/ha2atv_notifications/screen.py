"""Keeps the current picture and rings the doorbell."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import asdict, replace
import logging
from pathlib import Path
import shlex
import shutil
from typing import Any

from homeassistant.components.ffmpeg import get_ffmpeg_manager
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .alert_queue import Alert, AlertQueue
from .automations import automation_category
from .categories import Categories
from .const import (
    CLIP_TIMEOUT_SECONDS,
    CONF_BACKGROUND,
    CONF_DOOR_NOTE,
    CONF_DOOR_NOTE_TEXT,
    CONF_ICON_COLOR,
    CONF_ICON_SIZE,
    CONF_KEEP_COPY,
    CONF_SHOW_NOTIFICATIONS,
    CONF_TEXT_SIZE,
    CONF_TIME,
    DOMAIN,
    KEEP_WAITING_SECONDS,
    MAX_WAITING_NOTIFICATIONS,
    POPUP_SECONDS,
    TWELVE_HOUR_COUNTRIES,
)
from .notifications import async_follow_notifications, async_keep_copy
from .render import Look, draw_alerts, make_look
from .words import DOOR_NOTE, words

_LOGGER = logging.getLogger(__name__)

type AlertsConfigEntry = ConfigEntry[AlertScreen]


def storage_folder(hass: HomeAssistant) -> Path:
    """Return where the picture is kept. It is not reachable from a browser."""
    return Path(hass.config.path(".storage", DOMAIN))


def waiting_store(hass: HomeAssistant) -> Store[list[dict[str, Any]]]:
    """Return where alerts that have not been shown yet are kept."""
    return Store(hass, 1, f"{DOMAIN}.waiting", private=True)


def categories_store(hass: HomeAssistant) -> Store[dict[str, dict[str, Any]]]:
    """Return where the categories and their switches are kept."""
    return Store(hass, 1, f"{DOMAIN}.categories", private=True)


def _replace(path: Path, data: bytes, outdated: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.write_bytes(data)
    # Without this, a clip that could not be made again would bring back an old alert.
    outdated.unlink(missing_ok=True)
    new.replace(path)


class AlertScreen:
    """The picture on the pretend doorbell camera, and its bell."""

    def __init__(self, hass: HomeAssistant, entry: AlertsConfigEntry) -> None:
        """Set up the screen."""
        self.hass = hass
        self.entry = entry
        self.image: bytes | None = None
        self.on_picture: CALLBACK_TYPE | None = None
        self.on_ring: CALLBACK_TYPE | None = None
        folder = storage_folder(hass)
        self._picture = folder / "alert.jpg"
        self._clip = folder / "alert.mp4"
        self._has_clip = False
        self._drawing = asyncio.Lock()
        self._store = waiting_store(hass)
        self._categories_store = categories_store(hass)
        self.categories = Categories(lambda: dt_util.now().toordinal())
        self._started = False
        self._early: list[tuple[Alert, Context | None]] = []
        self._queue = AlertQueue(self._async_show, self._call_later, self._run)

    async def async_start(self) -> None:
        """Bring back the last picture, or draw a first one."""
        # First, so that nothing added while the rest loads is missed.
        self.entry.async_on_unload(
            async_follow_notifications(self.hass, self._show_notification)
        )
        self.image = await self.hass.async_add_executor_job(self._read_picture)
        if self.image is None:
            await self._async_draw([Alert(self.words["first"], self.words["first_title"])])
        else:
            self._has_clip = await self.hass.async_add_executor_job(self._clip.exists)
        self.categories.load(await self._categories_store.async_load() or {})
        oldest = dt_util.utcnow().timestamp() - KEEP_WAITING_SECONDS
        saved = [Alert(**alert) for alert in await self._store.async_load() or []]
        self._queue.restore([alert for alert in saved if alert.sent > oldest])

        @callback
        def _resume(_hass: HomeAssistant) -> None:
            self._started = True
            self._queue.resume()
            early, self._early = self._early, []
            for alert, context in early:
                self._show_notification(alert, context)

        # HomeKit only listens for the bell once Home Assistant has started.
        self.entry.async_on_unload(async_at_started(self.hass, _resume))

    async def async_send(
        self,
        alert: Alert,
        *,
        keep_copy: bool = True,
        category: str | None = None,
        context: Context | None = None,
    ) -> None:
        """Show an alert on the television, now or once the current one is over.

        An alert whose category is off only leaves a copy. Without a category of its
        own, an alert has the one its automation has in Home Assistant.
        """
        if keep_copy and self.entry.options.get(CONF_KEEP_COPY, True):
            async_keep_copy(self.hass, alert.message, alert.title or self.words["new"])
        source = None
        if not (category and category.strip()):
            found = automation_category(self.hass, context)
            category, source = found or (None, None)
        if category:
            wanted, changed = self.categories.use(category, source)
            if changed:
                self._categories_store.async_delay_save(self.categories.data, 1)
            if not wanted:
                return
        sent = dt_util.utcnow().timestamp()
        alert = replace(alert, time=alert.time or self._time_now(), sent=sent)
        self._save_waiting()
        await self._queue.async_add(alert)

    @callback
    def _show_notification(self, alert: Alert, context: Context | None) -> None:
        """Show what Home Assistant added to its own Notifications, if wanted."""
        if not self.entry.options.get(CONF_SHOW_NOTIFICATIONS, True):
            return
        if not self._started:
            alert = replace(alert, time=self._time_now())
            self._early.append((alert, context))
            del self._early[MAX_WAITING_NOTIFICATIONS:]
        elif len(self._queue.waiting) < MAX_WAITING_NOTIFICATIONS:
            self._run(self._async_send_notification(alert, context))

    async def _async_send_notification(
        self, alert: Alert, context: Context | None
    ) -> None:
        try:
            await self.async_send(alert, keep_copy=False, context=context)
        except Exception:
            _LOGGER.exception("Could not show a Home Assistant notification")

    async def async_switch_category(self, name: str, on: bool) -> bool:
        """Turn a category on or off; return False if there is no such category."""
        if not self.categories.switch(name, on):
            return False
        await self._categories_store.async_save(self.categories.data())
        return True

    async def async_send_test(self) -> None:
        """Send a test alert. No copy is kept, as there is nothing to catch up on."""
        await self.async_send(
            Alert(self.words["test"], self.words["test_title"]), keep_copy=False
        )

    async def async_preview(self, sample: str) -> bytes:
        """Draw sample alerts with the settings in use, without showing them."""
        # Nothing about doors, as tvOS adds "Someone is at the door" underneath.
        if sample == "list":
            alerts = [
                Alert(self.words["dryer"], icon="mdi:tumble-dryer"),
                Alert(self.words["battery"], icon="mdi:battery-alert"),
                Alert(self.words["bins"], icon="mdi:trash-can"),
            ]
        else:
            alerts = [
                Alert(
                    self.words["washing"], self.words["laundry"], "mdi:washing-machine"
                )
            ]
        now = self._time_now()
        alerts = [replace(alert, time=now) for alert in alerts]
        image, _ = await self.hass.async_add_executor_job(
            draw_alerts, alerts, self._look()
        )
        return image

    @property
    def words(self) -> dict[str, str]:
        """Return the words for the language Home Assistant uses now."""
        return words(self.hass.config.language)

    @property
    def busy(self) -> bool:
        """Return whether a new alert would wait for the one on screen."""
        return self._queue.busy

    async def async_close(self) -> None:
        """Stop, wait for a picture still being made, and keep what was not shown."""
        self._queue.stop()
        async with self._drawing:
            await self._store.async_save(self._waiting())
            await self._categories_store.async_save(self.categories.data())

    def _waiting(self) -> list[dict[str, Any]]:
        return [asdict(alert) for alert in self._queue.waiting]

    @callback
    def _save_waiting(self) -> None:
        # Home Assistant also writes this when it stops within the delay.
        self._store.async_delay_save(self._waiting, 1)

    @property
    def stream_source(self) -> str:
        """Return what HomeKit plays when someone opens the camera.

        Home Assistant sets HomeKit cameras up to pass video through unchanged, so
        this has to be real H.264 video. The picture alone is only a fallback.
        """
        if self._has_clip:
            return f"-re -stream_loop -1 -i {shlex.quote(str(self._clip))}"
        return f"-re -loop 1 -framerate 5 -i {shlex.quote(str(self._picture))}"

    def _look(self) -> Look:
        options = self.entry.options
        note = ""
        if options.get(CONF_DOOR_NOTE, False):
            note = options.get(CONF_DOOR_NOTE_TEXT) or DOOR_NOTE
        return make_look(
            options.get(CONF_TEXT_SIZE, "standard"),
            options.get(CONF_ICON_SIZE, "standard"),
            options.get(CONF_ICON_COLOR, "blue"),
            options.get(CONF_BACKGROUND, "dark"),
            self.words["new"],
            note,
        )

    def _time_now(self) -> str | None:
        clock = self.entry.options.get(CONF_TIME, "automatic")
        if clock == "off":
            return None
        if clock == "automatic":
            twelve = self.hass.config.country in TWELVE_HOUR_COUNTRIES
            clock = "12_hour" if twelve else "24_hour"
        now = dt_util.now()
        if clock == "12_hour":
            return f"{now.hour % 12 or 12}:{now:%M}"
        return f"{now:%H:%M}"

    def _read_picture(self) -> bytes | None:
        try:
            return self._picture.read_bytes() or None
        except FileNotFoundError:
            return None
        except OSError as err:
            _LOGGER.warning("Could not read the last picture: %r", err)
            return None

    def _call_later(self, over: Callable[[], None]) -> Callable[[], None]:
        @callback
        def _over(_now: object) -> None:
            over()

        return async_call_later(self.hass, POPUP_SECONDS, _over)

    def _run(self, work: Awaitable[None]) -> None:
        self.entry.async_create_background_task(self.hass, work, f"{DOMAIN} next alert")

    async def _async_show(self, alerts: list[Alert]) -> int:
        shown = await self._async_draw(alerts)
        if self._queue.stopped:
            return 0
        self._save_waiting()
        # Apple TV asks for the picture as soon as the bell rings, so it goes first.
        if self.on_picture:
            self.on_picture()
        if self.on_ring:
            self.on_ring()
        return shown

    async def _async_draw(self, alerts: list[Alert]) -> int:
        async with self._drawing:
            image, shown = await self.hass.async_add_executor_job(
                draw_alerts, alerts, self._look()
            )
            self._has_clip = False
            await self.hass.async_add_executor_job(
                _replace, self._picture, image, self._clip
            )
            self.image = image
            self._has_clip = await self._async_make_clip()
        return shown

    async def _async_make_clip(self) -> bool:
        """Turn the picture into a few seconds of video for the live view."""
        new = self._clip.with_suffix(".new.mp4")
        options = [
            *("-v", "error", "-y", "-loop", "1", "-framerate", "10"),
            *("-i", str(self._picture), "-t", "4", "-an"),
            *("-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage"),
            *("-profile:v", "baseline", "-pix_fmt", "yuv420p", "-g", "10", str(new)),
        ]
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                get_ffmpeg_manager(self.hass).binary,
                *options,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            async with asyncio.timeout(CLIP_TIMEOUT_SECONDS):
                _, error = await process.communicate()
            if process.returncode:
                raise OSError(error.decode(errors="replace").strip()[-300:])
            await self.hass.async_add_executor_job(new.replace, self._clip)
        except (HomeAssistantError, OSError, TimeoutError, ValueError) as err:
            # The pop-up only needs the picture, so ring anyway.
            _LOGGER.warning("The live view may not work for this alert: %r", err)
            return False
        finally:
            if process is not None and process.returncode is None:
                process.kill()
                await process.wait()
        return True


def remove_files(hass: HomeAssistant) -> None:
    """Delete the stored picture and clip."""
    shutil.rmtree(storage_folder(hass), ignore_errors=True)
