"""Turns Home Assistant's own notifications into text for the television."""

from html import unescape
import re

# More than fits on screen. It also keeps the patterns below quick.
_MAX_LENGTH = 2000
_REPEAT_SECONDS = 600
_REPEATS = 3

_CHANGES = [
    (re.compile(pattern, re.MULTILINE), new)
    for pattern, new in (
        (r"^\s*(?:```.*|~~~.*|[-*_]{3,}\s*)$", ""),
        (r"!\[[^\]\n]*\]\([^)\n]*\)", ""),
        # Links to select, such as "Show logs", are no use on a television. Those that
        # are part of a sentence keep their words.
        (r"[ \t]*\(\[[^\]\n]+\]\([^)\n]*\)\)", ""),
        (r"(?<=[.!?\n])(?:\s*\[[^\]\n]+\]\([^)\n]*\)[.!]?)+\s*\Z", ""),
        (r"\[([^\]\n]+)\]\([^)\n]*\)", r"\1"),
        (r"<(https?://[^<>\s]+)>", r"\1"),
        (r"<br\s*/?>", "\n"),
        (r"</?[a-zA-Z][^<>\n]*>", ""),
        (r"^[ \t]{0,3}(?:#{1,6}[ \t]+|>[ \t]?)", ""),
        (r"^([ \t]*)[-*+][ \t]+", "• "),
        (r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1", r"\2"),
        (r"(?<![\w*])\*(?=[^\s*])([^*\n]*[^\s*])\*(?![\w*])", r"\1"),
        (r"(?<!\w)_(?=[^\s_])([^_\n]*[^\s_])_(?!\w)", r"\1"),
        (r"`+([^`\n]+)`+", r"\1"),
        (r"\\([\\`*_{}\[\]()#+\-.!>~|])", r"\1"),
        (r"[ \t]+$", ""),
        (r"\n{2,}", "\n"),
    )
]


def plain_text(markdown: str) -> str:
    """Return a message without its links, pictures and formatting marks."""
    text = markdown[:_MAX_LENGTH].replace("\r\n", "\n")
    for pattern, new in _CHANGES:
        text = pattern.sub(new, text)
    return unescape(text).strip()


def without_links(text: str) -> str:
    """Return a message whose links, pictures and HTML show as the text they are.

    Home Assistant formats its Notifications. A message may hold words from outside,
    such as the subject of an email, and those must not load a picture from anywhere.
    An invisible space breaks the marks, as not every app understands backslashes.
    """
    return re.sub(r"([\]<])", "\\1\u200b", text)


def one_line(title: str | None, message: str, longest: int) -> str:
    """Return a title and a message as one short line."""
    text = " ".join(": ".join(part for part in (title, message) if part).split())
    return text if len(text) <= longest else text[: longest - 1].rstrip() + "…"


class SignInLimit:
    """Lets each kind of failed sign-in warning show once in ten minutes.

    Anyone who can reach Home Assistant can cause them, without an account.
    """

    def __init__(self) -> None:
        """Start without any."""
        self._shown: dict[str, float] = {}

    def allows(self, key: str, now: float) -> bool:
        """Return whether to show it, and remember it if so."""
        shown = self._shown.get(key)
        if shown is not None and 0 <= now - shown < _REPEAT_SECONDS:
            return False
        self._shown[key] = now
        return True


class Repeats:
    """Tells a notification with something new to say from one that only counts on.

    Some are updated all the time, such as a download that shows its progress. An
    update that differs only in its numbers shows three times in ten minutes at most.
    """

    def __init__(self) -> None:
        """Start without any."""
        self._shown: dict[str, tuple[str, list[float]]] = {}

    def is_new(self, key: str, text: str, now: float, *, update: bool) -> bool:
        """Return whether to show it, and remember it if so."""
        for other, (words, times) in list(self._shown.items()):
            if times := [time for time in times if now - time < _REPEAT_SECONDS]:
                self._shown[other] = (words, times)
            else:
                del self._shown[other]
        words = re.sub(r"\d+", "", text)
        before, times = self._shown.get(key, (words, []))
        if not update or before != words:
            times = []
        elif len(times) >= _REPEATS:
            return False
        self._shown[key] = (words, [*times, now])
        return True
