"""Keeps the current picture and rings the doorbell."""

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import asdict, fields, replace
import logging
import os
from pathlib import Path
import shlex
import shutil
from typing import Any

from homeassistant.components.ffmpeg import get_ffmpeg_manager
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.uuid import random_uuid_hex

from .alert_queue import Alert, AlertQueue
from .automations import automation_category
from .camera_picture import async_camera_picture, async_smaller
from .categories import Categories
from .const import (
    CAMERA_TIMEOUT_SECONDS,
    CLIP_TIMEOUT_SECONDS,
    CONF_BACKGROUND,
    CONF_DETAILS,
    CONF_DOOR_NOTE,
    CONF_DOOR_NOTE_TEXT,
    CONF_ICON_COLOR,
    CONF_ICON_SIZE,
    CONF_KEEP_COPY,
    CONF_SHOW_NOTIFICATIONS,
    CONF_SHOW_SIGN_INS,
    CONF_TEXT_SIZE,
    CONF_TIME,
    DETAILS_OFF,
    DETAILS_OPENED,
    DOMAIN,
    KEEP_WAITING_SECONDS,
    MAX_MESSAGE_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_WAITING,
    POPUP_SECONDS,
    READING_SECONDS,
    SUBENTRY_APPLE_TV,
    TWELVE_HOUR_COUNTRIES,
)
from .notifications import async_follow_notifications, async_keep_copy
from .pages import draw
from .render import Look, make_look
from .repeats import Repeats
from .video_watch import Clip, VideoWatch
from .words import DOOR_NOTE, words

_LOGGER = logging.getLogger(__name__)

type AlertsConfigEntry = ConfigEntry[AlertScreen]


def storage_folder(hass: HomeAssistant, tv_id: str | None = None) -> Path:
    """Return where the picture is kept. It is not reachable from a browser."""
    folder = Path(hass.config.path(".storage", DOMAIN))
    return folder / tv_id if tv_id else folder


def waiting_store(
    hass: HomeAssistant, tv_id: str | None = None
) -> Store[list[dict[str, Any]]]:
    """Return where alerts that have not been shown yet are kept."""
    name = f"{DOMAIN}.waiting"
    return Store(hass, 1, f"{name}.{tv_id}" if tv_id else name, private=True)


def categories_store(hass: HomeAssistant) -> Store[dict[str, dict[str, Any]]]:
    """Return where the categories and their switches are kept."""
    return Store(hass, 1, f"{DOMAIN}.categories", private=True)


def _replace(path: Path, data: bytes) -> None:
    # Messages can be private, so only Home Assistant's own user may read them.
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    new = path.with_suffix(".new")
    new.unlink(missing_ok=True)
    with open(new, "wb", opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
        file.write(data)
    new.replace(path)


def _remove_old_videos(folder: Path) -> None:
    """Remove the videos that versions up to 1.1.0 left behind, with words in them."""
    for name in ("alert.mp4", "alert.new.mp4"):
        (folder / name).unlink(missing_ok=True)


class Doorbell:
    """One pretend doorbell: its picture, its bell and what waits to be shown.

    The first one is for every Apple TV. The others are each for one Apple TV.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: AlertsConfigEntry,
        look: Callable[[], Look],
        details: Callable[[], str],
        pictures: dict[str, asyncio.Task[bytes | None]],
        blocked: Callable[[], bool],
        freed: Callable[[], None],
        repeats: Repeats,
        tv: ConfigSubentry | None = None,
    ) -> None:
        """Set up the doorbell."""
        self.hass = hass
        self.entry = entry
        self.tv_id = tv.subentry_id if tv else None
        self.title = tv.title if tv else ""
        self.name = f"HA2ATV {tv.title}" if tv else "HA2ATV Virtual Doorbell"
        self.key = self.tv_id or entry.entry_id
        self.image: bytes | None = None
        self._first: Alert | None = None
        self.on_picture: CALLBACK_TYPE | None = None
        self.on_ring: Callable[[list[Alert]], None] | None = None
        folder = storage_folder(hass, self.tv_id)
        self._picture = folder / "alert.jpg"
        self._drawing = asyncio.Lock()
        self._look = look
        self._details = details
        self._pictures = pictures
        self._store = waiting_store(hass, self.tv_id)
        self._repeats = repeats
        # What this doorbell showed and will show again, and which of it was last.
        self._repeating: list[Alert] = []
        self._last_shown: list[Alert] = []
        self._watch = VideoWatch(hass, self._video_opened)
        self.queue = AlertQueue(
            self._async_show, self._call_later, self._run, blocked, freed, self._quiet
        )

    async def async_start(self, first: Alert) -> None:
        """Draw the picture shown between alerts, and bring back what was waiting."""
        self._first = first
        await self.hass.async_add_executor_job(
            _remove_old_videos, self._picture.parent
        )
        await self._async_draw([first])
        oldest = dt_util.utcnow().timestamp() - KEEP_WAITING_SECONDS
        # A later version may have saved more than this one knows.
        known = {field.name for field in fields(Alert)}
        saved = [
            Alert(**{key: value for key, value in alert.items() if key in known})
            for alert in await self._store.async_load() or []
        ]
        kept = [alert for alert in saved if alert.sent > oldest]
        for alert in kept:
            if alert.repeat:
                age = dt_util.utcnow().timestamp() - alert.sent
                self._repeats.add(alert, age=max(age, 0))
        self.queue.restore(kept)
        await self._watch.async_start()

    async def async_stop(self) -> None:
        """Wait for a picture still being made, and stop following the videos."""
        await self.async_drawn()
        await self._watch.async_stop()

    async def async_add(self, alert: Alert) -> None:
        """Show an alert, now or once the current one is over."""
        self._save_waiting()
        await self.queue.async_add(alert)

    async def async_drawn(self) -> None:
        """Wait for a picture still being made."""
        async with self._drawing:
            pass

    async def async_save(self) -> None:
        """Keep what was not shown, also what arrives while this is being written."""
        saved = None
        while saved != (waiting := self._waiting()):
            await self._store.async_save(waiting)
            saved = waiting

    def _waiting(self) -> list[dict[str, Any]]:
        waiting = self.queue.waiting
        again = [alert for alert in self._repeating if alert not in waiting]
        return [
            # Without what is empty, an earlier version can still read these.
            {key: value for key, value in asdict(alert).items() if value is not None}
            for alert in (*again, *waiting)
        ]

    @property
    def held(self) -> list[Alert]:
        """Return the alerts that will show, or show again."""
        return [*self._repeating, *self.queue.waiting]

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
        if source := self._watch.source(report=bool(self._last_shown)):
            return source
        return f"-re -loop 1 -framerate 5 -i {shlex.quote(str(self._picture))}"

    def follow_size(self, entity_id: str) -> None:
        """Notice when Apple TV opens the video of this camera full screen."""
        self._watch.follow_size(entity_id)

    def _quiet(self) -> None:
        if not self._last_shown:  # One that repeats stays for who opens the camera.
            self._run(self._async_clear())

    def _video_opened(self) -> Callable[[], None]:
        """Return what to do once someone has seen the video that starts now."""
        shown = list(self._last_shown)

        def _seen() -> None:
            for alert in shown:
                self._repeats.stop(alert)

        return _seen

    def _show_again(self, alert: Alert) -> Callable[[], None]:
        return lambda: self._run(self._async_show_again(alert))

    async def _async_show_again(self, alert: Alert) -> None:
        if alert not in self._repeats:  # Closed since the timer ran out.
            return
        try:
            await self.async_add(alert)
        except Exception:
            _LOGGER.exception("Could not show an urgent notification again")
        if alert not in (*self.queue.waiting, *self._last_shown):
            # There was no room, or it could not be drawn, so try once more later.
            self._repeats.shown(alert, self._show_again(alert))

    def forget(self, alert: Alert, closed: bool) -> None:
        """Do not show an alert again. One not shown yet still shows, unless closed."""
        if closed:
            self.queue.drop(alert)
        if alert in self._repeating:
            self._repeating.remove(alert)
        if alert in self._last_shown:
            self._last_shown.remove(alert)
            if not self._last_shown and not self.queue.busy:
                self._quiet()
        self._save_waiting()

    async def _async_clear(self) -> None:
        """Take an alert out of the camera, which everyone in Apple Home can open."""
        try:
            await self._async_draw([self._first], unless=lambda: self.queue.busy)
        except Exception:
            _LOGGER.exception("Could not clear the last alert")
            return
        if self.on_picture and not self.queue.busy:
            self.on_picture()

    def _call_later(self, over: Callable[[], None]) -> Callable[[], None]:
        latest = self.hass.loop.time() + POPUP_SECONDS + READING_SECONDS

        @callback
        def _over(_now: object) -> None:
            nonlocal cancel
            if self._watch.reading and self.hass.loop.time() < latest:
                cancel = async_call_later(self.hass, 2, _over)
            else:
                over()

        cancel = async_call_later(self.hass, POPUP_SECONDS, _over)
        return lambda: cancel()

    def _run(self, work: Awaitable[None]) -> None:
        self.entry.async_create_background_task(self.hass, work, f"{DOMAIN} next alert")

    async def _async_show(self, alerts: list[Alert]) -> int:
        # One stopped while its camera answered is no longer in the queue.
        shown = await self._async_draw(
            alerts, unless=lambda: alerts[0] not in self.queue.waiting
        )
        if not shown or self.queue.stopped:
            return 0
        first_time = [alert for alert in alerts[:shown] if alert not in self._repeating]
        self._last_shown = [alert for alert in alerts[:shown] if alert in self._repeats]
        for alert in self._last_shown:
            if alert not in self._repeating:
                self._repeating.append(alert)
            self._repeats.shown(alert, self._show_again(alert))
        self._save_waiting()
        # Apple TV asks for the picture as soon as the bell rings, so it goes first.
        if self.on_picture:
            self.on_picture()
        if self.on_ring:
            self.on_ring(first_time)
        return shown

    async def _async_draw(
        self, alerts: list[Alert], unless: Callable[[], bool] = lambda: False
    ) -> int:
        picture = None
        if taking := self._pictures.get(alerts[0].picture or ""):
            await asyncio.wait({taking})  # This has a time limit of its own.
            picture = None if taking.cancelled() else taking.result()
        async with self._drawing:
            # A new alert may have come while this waited for its turn.
            if unless() or self.queue.stopped:
                return 0
            image, shown, page = await self.hass.async_add_executor_job(
                draw,
                alerts,
                self._look(),
                self._details(),
                picture,
                words(self.hass.config.language)["more"],
            )
            small, large = await asyncio.gather(
                self._async_make_clip(image),
                self._async_make_clip(page) if page else asyncio.sleep(0),
            )
            # It may have been stopped while its video was made.
            if unless() or self.queue.stopped:
                return 0
            await self.hass.async_add_executor_job(_replace, self._picture, image)
            self.image = image
            self._watch.clip = Clip(small, large) if small else None
        return shown

    async def _async_make_clip(self, image: bytes) -> bytes | None:
        """Turn a picture into one second of video for the live view.

        HomeKit only gets what is inside the video. An MP4 file keeps what a player
        needs to decode H.264 outside it, so Apple TV could not play one.
        """
        options = [
            *("-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-i", "pipe:0"),
            *("-vf", "loop=loop=9:size=1,setpts=N/10/TB", "-r", "10", "-an"),
            *("-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage"),
            *("-profile:v", "baseline", "-pix_fmt", "yuv420p", "-g", "10"),
            *("-f", "mpegts", "pipe:1"),
        ]
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                get_ffmpeg_manager(self.hass).binary,
                *options,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            async with asyncio.timeout(CLIP_TIMEOUT_SECONDS):
                video, error = await process.communicate(image)
            if process.returncode or not video:
                raise OSError(error.decode(errors="replace").strip()[-300:])
        except (HomeAssistantError, OSError, TimeoutError, ValueError) as err:
            # The pop-up only needs the picture, so ring anyway.
            _LOGGER.warning("The live view may not work for this alert: %r", err)
            return None
        finally:
            if process is not None and process.returncode is None:
                process.kill()
                await process.wait()
        return video


class AlertScreen:
    """Decides what the pretend doorbells show."""

    def __init__(self, hass: HomeAssistant, entry: AlertsConfigEntry) -> None:
        """Set up the screen."""
        self.hass = hass
        self.entry = entry
        self.repeats = Repeats(self._later, self._stopped_repeating)
        # Camera pictures of the alerts still to be shown, the oldest first.
        self._pictures: dict[str, asyncio.Task[bytes | None]] = {}
        self.main = Doorbell(
            hass,
            entry,
            self._look,
            self._details,
            self._pictures,
            self._any_tv_busy,
            self._go_on,
            self.repeats,
        )
        self.tvs = {
            tv.subentry_id: Doorbell(
                hass,
                entry,
                self._look,
                self._details,
                self._pictures,
                self._main_busy,
                self._go_on,
                self.repeats,
                tv,
            )
            for tv in entry.subentries.values()
            if tv.subentry_type == SUBENTRY_APPLE_TV
        }
        self._categories_store = categories_store(hass)
        self.categories = Categories(lambda: dt_util.now().toordinal())
        self._started = False
        self._early: list[tuple[Alert, Context | None]] = []

    async def async_start(self) -> None:
        """Draw the first pictures and follow Home Assistant's notifications."""
        # First, so that nothing added while the rest loads is missed.
        self.entry.async_on_unload(
            async_follow_notifications(
                self.hass,
                self._show_notification,
                lambda: (
                    self.entry.options.get(CONF_SHOW_NOTIFICATIONS, True)
                    and self.entry.options.get(CONF_SHOW_SIGN_INS, True)
                ),
            )
        )
        first = Alert(self.words["first"], self.words["first_title"])
        for doorbell in self.doorbells:
            await doorbell.async_start(first)
        self.categories.load(await self._categories_store.async_load() or {})

        @callback
        def _resume(_hass: HomeAssistant) -> None:
            self._started = True
            for doorbell in self.doorbells:
                doorbell.queue.resume()
            early, self._early = self._early, []
            for alert, context in early:
                self._show_notification(alert, context)

        # HomeKit only listens for the bell once Home Assistant has started.
        self.entry.async_on_unload(async_at_started(self.hass, _resume))

    @property
    def doorbells(self) -> list[Doorbell]:
        """Return the doorbell for every Apple TV, then those for one each."""
        return [self.main, *self.tvs.values()]

    # Every Apple TV shows the main doorbell, so its pop-ups and those of a single
    # Apple TV take turns. Two different Apple TVs do not wait for each other.
    def _any_tv_busy(self) -> bool:
        return any(tv.queue.busy for tv in self.tvs.values())

    def _main_busy(self) -> bool:
        return self.main.queue.busy

    def _go_on(self) -> None:
        self._drop_pictures()
        for doorbell in self.doorbells:
            doorbell.queue.go_on()

    def _later(self, seconds: float, then: Callable[[], None]) -> Callable[[], None]:
        @callback
        def _then(_now: object) -> None:
            then()

        return async_call_later(self.hass, seconds, _then)

    def _stopped_repeating(self, alert: Alert, closed: bool) -> None:
        for doorbell in self.doorbells:
            doorbell.forget(alert, closed)

    async def async_send(
        self,
        alert: Alert,
        *,
        keep_copy: bool = True,
        category: str | None = None,
        context: Context | None = None,
        tvs: Iterable[str] = (),
        camera: str | None = None,
    ) -> None:
        """Show an alert on every Apple TV, or only on those in `tvs`.

        It shows at once, or when the pop-up now on screen is over.

        An alert whose category is off only leaves a copy. Without a category of its
        own, an alert has the one its automation has in Home Assistant.
        """
        if keep_copy and self.entry.options.get(CONF_KEEP_COPY, True):
            text = "\n\n".join(part for part in (alert.message, alert.details) if part)
            async_keep_copy(self.hass, text, alert.title or self.words["new"])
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
        alert = replace(
            alert,
            message=alert.message[:MAX_MESSAGE_LENGTH],
            details=alert.details and alert.details[:MAX_MESSAGE_LENGTH],
            title=alert.title and alert.title[:MAX_TITLE_LENGTH],
            time=alert.time or self._time_now(),
            sent=sent,
        )
        if camera and self._details() != DETAILS_OFF:
            alert = replace(alert, picture=self._take_picture(camera))
        chosen = [self.tvs[tv] for tv in dict.fromkeys(tvs)] or [self.main]
        if alert.repeat:
            where = frozenset(doorbell.key for doorbell in chosen)
            self.repeats.add(alert, (alert.title, alert.message, where))
        # An automation that stops meanwhile must not leave the alert half shown.
        adding = [
            self.hass.async_create_task(doorbell.async_add(alert), f"{DOMAIN} add")
            for doorbell in chosen
        ]

        @callback
        def _added(task: asyncio.Task[None]) -> None:
            self._drop_pictures()
            # Nobody is left to hear of it if the automation stopped.
            if sending.cancelled() and not task.cancelled() and task.exception():
                _LOGGER.error("Could not show a notification: %r", task.exception())

        for one in adding:
            one.add_done_callback(_added)
        sending = asyncio.shield(asyncio.gather(*adding))
        await sending

    def _take_picture(self, camera: str) -> str:
        """Start taking a picture, and return the key to find it with.

        The alert takes its place in the queue meanwhile, so a slow camera changes
        neither the order nor what stops it.
        """
        key = random_uuid_hex()
        self._pictures[key] = self.entry.async_create_background_task(
            self.hass, self._async_take_picture(camera), f"{DOMAIN} picture"
        )
        return key

    @callback
    def _drop_pictures(self) -> None:
        """Forget the pictures of alerts that will not show, or not again."""
        kept = {alert.picture for doorbell in self.doorbells for alert in doorbell.held}
        for key in self._pictures.keys() - kept:
            self._pictures.pop(key).cancel()

    async def _async_take_picture(self, camera: str) -> bytes | None:
        try:
            async with asyncio.timeout(CAMERA_TIMEOUT_SECONDS):
                data = await async_camera_picture(self.hass, camera)
            return await async_smaller(self.hass, data)
        except Exception as err:  # Cameras fail in many ways, and the words matter more.
            _LOGGER.warning("No picture from %s: %r", camera, err)
            return None

    @callback
    def _show_notification(self, alert: Alert, context: Context | None) -> None:
        """Show what Home Assistant added to its own Notifications, if wanted."""
        if not self.entry.options.get(CONF_SHOW_NOTIFICATIONS, True):
            return
        if not self._started:
            alert = replace(alert, time=self._time_now())
            self._early.append((alert, context))
            del self._early[MAX_WAITING:]
        elif len(self.main.queue.waiting) < MAX_WAITING:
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

    async def async_send_test(
        self, tvs: Iterable[str] = (), *, details: bool = False
    ) -> None:
        """Send a test alert. No copy is kept, as there is nothing to catch up on."""
        test = Alert(self.words["test"], self.words["test_title"])
        await self.async_send(
            self._sample_details() if details else test,
            keep_copy=False,
            tvs=tvs,
        )

    async def async_preview(self, sample: str) -> bytes:
        """Draw sample alerts with the settings in use, without showing them."""
        if sample == "opened":
            alert = replace(self._sample_details(), time=self._time_now())
            image, _, page = await self.hass.async_add_executor_job(
                draw, [alert], self._look(), DETAILS_OPENED
            )
            return page or image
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
        image, *_ = await self.hass.async_add_executor_job(
            draw, alerts, self._look(), self._details()
        )
        return image

    def _sample_details(self) -> Alert:
        return Alert(
            self.words["batteries"],
            self.words["batteries_title"],
            "mdi:battery-alert",
            details=self.words["batteries_list"],
        )

    @property
    def words(self) -> dict[str, str]:
        """Return the words for the language Home Assistant uses now."""
        return words(self.hass.config.language)

    @property
    def busy(self) -> bool:
        """Return whether a new alert would wait for the one on screen."""
        return self.main.queue.busy or self._any_tv_busy()

    async def async_stop(self) -> None:
        """Show nothing more, and wait for pictures still being made."""
        for doorbell in self.doorbells:
            doorbell.queue.stop()
        self.repeats.pause()
        for doorbell in self.doorbells:
            await doorbell.async_stop()

    async def async_save(self) -> None:
        """Keep what was not shown. This comes last, as more may arrive until then."""
        await self._categories_store.async_save(self.categories.data())
        # Home Assistant's own notifications go to the main one, so it is last.
        for doorbell in reversed(self.doorbells):
            await doorbell.async_save()

    def _details(self) -> str:
        return self.entry.options.get(CONF_DETAILS, DETAILS_OPENED)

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

    def _run(self, work: Awaitable[None]) -> None:
        self.entry.async_create_background_task(self.hass, work, f"{DOMAIN} notification")


def kept_tvs(hass: HomeAssistant) -> list[str]:
    """Return the ids of the Apple TVs that have a stored picture."""
    folder = storage_folder(hass)
    return [path.name for path in folder.iterdir() if path.is_dir()] if folder.is_dir() else []


def remove_files(hass: HomeAssistant, tv_id: str | None = None) -> None:
    """Delete the stored pictures and clips, or only those of one Apple TV."""
    shutil.rmtree(storage_folder(hass, tv_id), ignore_errors=True)
