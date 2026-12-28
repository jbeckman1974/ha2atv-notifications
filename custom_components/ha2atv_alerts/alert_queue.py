"""Decides when each alert is shown, so close-together alerts are never lost."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import logging

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Alert:
    """One message for the television."""

    message: str
    title: str | None = None
    icon: str | None = None
    time: str | None = None
    color: str | None = None


class AlertQueue:
    """Shows an alert at once, or holds it until the current pop-up is over.

    `show` draws and rings for as many of the waiting alerts as fit, and returns
    how many it showed. `call_later` runs a callback once the pop-up is over and
    returns a function that cancels it. `run` starts a coroutine in the background.
    """

    def __init__(
        self,
        show: Callable[[list[Alert]], Awaitable[int]],
        call_later: Callable[[Callable[[], None]], Callable[[], None]],
        run: Callable[[Awaitable[None]], None],
    ) -> None:
        """Set up an empty queue."""
        self._show = show
        self._call_later = call_later
        self._run = run
        self._waiting: list[Alert] = []
        self._showing = False
        self._cancel_timer: Callable[[], None] | None = None
        self._stopped = False

    @property
    def busy(self) -> bool:
        """Return whether a new alert would have to wait."""
        return self._showing or self._cancel_timer is not None

    async def async_add(self, alert: Alert) -> None:
        """Show an alert now if the screen is free, otherwise hold it."""
        self._waiting.append(alert)
        if not self.busy:
            await self._async_show_waiting()

    def stop(self) -> int:
        """Stop the timer and return how many alerts were never shown."""
        self._stopped = True
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
        return len(self._waiting)

    async def _async_show_waiting(self) -> None:
        self._showing = True
        shown = 1  # If drawing fails, drop only the first alert so the rest still show.
        try:
            shown = await self._show(list(self._waiting))
        finally:
            del self._waiting[: max(shown, 1)]
            self._showing = False
            if not self._stopped:
                self._cancel_timer = self._call_later(self._popup_over)

    def _popup_over(self) -> None:
        self._cancel_timer = None
        if self._waiting:
            self._run(self._async_show_in_background())

    async def _async_show_in_background(self) -> None:
        # An alert may have taken the screen between the timer and this task.
        if self.busy or not self._waiting:
            return
        try:
            await self._async_show_waiting()
        except Exception:
            _LOGGER.exception("Could not show a waiting alert")
