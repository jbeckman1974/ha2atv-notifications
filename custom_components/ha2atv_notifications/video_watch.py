"""Notices when the video of an alert is closed."""

import asyncio
from collections.abc import Callable
import logging
from pathlib import Path
import shlex
import shutil
import tempfile

from homeassistant.core import HomeAssistant

from .repeats import was_closed

_LOGGER = logging.getLogger(__name__)


class VideoWatch:
    """Listens to the player that HomeKit Bridge starts for each viewer.

    The player reports its progress to a socket that only Home Assistant's own user
    can open. The report ends when the player does.
    """

    def __init__(
        self, hass: HomeAssistant, opened: Callable[[], Callable[[], None]]
    ) -> None:
        """Set up. `opened` returns what to call if that viewer closes the video."""
        self.hass = hass
        self._opened = opened
        self._folder: Path | None = None
        self._server: asyncio.Server | None = None

    async def async_start(self) -> None:
        """Start listening."""
        try:
            self._folder = Path(
                await self.hass.async_add_executor_job(tempfile.mkdtemp, "", "ha2atv-")
            )
            self._server = await asyncio.start_unix_server(
                self._async_follow, self._folder / "video"
            )
        except (OSError, NotImplementedError) as err:
            _LOGGER.warning(
                "Closing a notification on Apple TV will not stop it repeating: %r", err
            )

    async def async_stop(self) -> None:
        """Stop listening."""
        if self._server is not None:
            self._server.close()
            self._server = None
        if self._folder is not None:
            await self.hass.async_add_executor_job(shutil.rmtree, self._folder, True)
            self._folder = None

    @property
    def options(self) -> str:
        """Return the player options that make it report here."""
        if self._server is None or self._folder is None:
            return ""
        return f"-progress {shlex.quote(f'unix:{self._folder / "video"}')} "

    async def _async_follow(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        closed = self._opened()
        start = self.hass.loop.time()
        report = b""
        try:
            while part := await reader.read(4096):
                report = (report + part)[-200:]
        except OSError:
            return
        finally:
            writer.close()
        # Home Assistant ends every video when it stops, which nobody asked for.
        if (
            self._server is not None
            and not self.hass.is_stopping
            and was_closed(self.hass.loop.time() - start, report)
        ):
            closed()
