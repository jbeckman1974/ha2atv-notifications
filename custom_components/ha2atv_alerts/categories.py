"""Remembers the categories alerts have used, and which ones stay off the television."""

from collections.abc import Callable
from typing import Any
import unicodedata

KEEP_DAYS = 90
MAX_LENGTH = 40
# A template that makes a new name every time must not fill the settings page.
MAX_CATEGORIES = 50


def _tidy(name: str) -> str:
    return " ".join(unicodedata.normalize("NFC", name).split())[:MAX_LENGTH].rstrip()


class Categories:
    """The categories, by name in lower case. `day` returns today as a day number."""

    def __init__(self, day: Callable[[], int]) -> None:
        """Start without categories."""
        self._day = day
        self._known: dict[str, dict[str, Any]] = {}

    def load(self, saved: dict[str, dict[str, Any]]) -> None:
        """Bring back saved categories."""
        self._known = saved
        self._forget_old()

    def data(self) -> dict[str, dict[str, Any]]:
        """Return a copy to save, as saving goes on while alerts arrive."""
        return {key: dict(some) for key, some in self._known.items()}

    def listing(self) -> list[dict[str, Any]]:
        """Return the names and whether each is on, in alphabetical order."""
        self._forget_old()
        return [
            {"name": some["name"], "on": some["on"]}
            for _, some in sorted(self._known.items())
        ]

    def use(self, name: str) -> tuple[bool, bool]:
        """Note a category; return whether it may show and whether to save."""
        name = _tidy(name)
        if not name:
            return True, False
        today = self._day()
        known = self._known.get(name.casefold())
        if known is None:
            known = self._known[name.casefold()] = {"name": name, "on": True, "used": today}
            self._forget_old()
            return True, True
        changed = known["used"] != today
        known["used"] = today
        return known["on"], changed

    def switch(self, name: str, on: bool) -> bool:
        """Turn a category on or off; return False if there is no such category."""
        known = self._known.get(_tidy(name).casefold())
        if known is None:
            return False
        known["on"] = on
        # A category just switched on must not leave the list for being old.
        known["used"] = self._day()
        return True

    def _forget_old(self) -> None:
        # Categories that are off stay, or their alerts would start to show again.
        oldest = self._day() - KEEP_DAYS
        on = sorted(
            (key for key, some in self._known.items() if some["on"]),
            key=lambda key: self._known[key]["used"],
        )
        too_many = max(0, len(self._known) - MAX_CATEGORIES)
        for index, key in enumerate(on):
            if index < too_many or self._known[key]["used"] < oldest:
                del self._known[key]
