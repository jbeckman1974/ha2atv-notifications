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

    def use(self, name: str, source: str | None = None) -> tuple[bool, bool]:
        """Note a category; return whether it may show and whether to save.

        `source` is the id of Home Assistant's own category, if it is one. It keeps
        the switch as it was when the category gets a new name.
        """
        name = _tidy(name)
        if not name:
            return True, False
        today = self._day()
        key = name.casefold()
        old = next(
            (
                other
                for other, some in self._known.items()
                if source and some.get("source") == source and other != key
            ),
            None,
        )
        if old is not None:
            renamed = self._known.pop(old)
            taken = self._known.get(key, {})
            # Off wins, or a category kept off the television would come back.
            on = renamed["on"] and taken.get("on", True)
            self._known[key] = {**renamed, "name": name, "on": on}
            if not taken.get("on", True):
                self._note_off(key, taken.get("source"), *taken.get("off", ()))
        known = self._known.get(key)
        if known is None:
            on = True
            for some in self._known.values():
                if source in some.get("off", ()):
                    # Its own switch counts from now on.
                    some["off"] = [other for other in some["off"] if other != source]
                    on = False
            known = self._known[key] = {"name": name, "on": on, "used": today}
            if source:
                known["source"] = source
            self._forget_old()
            return on, True
        changed = old is not None or known["used"] != today
        if source and (known.get("source"), known["name"]) != (source, name):
            if not known["on"] and known.get("source") != source:
                self._note_off(key, known.get("source"))
            known.update(source=source, name=name)
            changed = True
        known["used"] = today
        return known["on"], changed

    def _note_off(self, key: str, *sources: str | None) -> None:
        """Remember Home Assistant categories that were off when another took their name."""
        off = [*self._known[key].get("off", ()), *(some for some in sources if some)]
        if off:
            self._known[key]["off"] = list(dict.fromkeys(off))[-MAX_CATEGORIES:]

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
        too_many = len(on) - MAX_CATEGORIES
        for index, key in enumerate(on):
            if index < too_many or self._known[key]["used"] < oldest:
                del self._known[key]
