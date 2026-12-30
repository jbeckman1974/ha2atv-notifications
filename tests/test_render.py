"""Checks how long words are drawn."""

import unittest
from unittest import mock

from support import Alert, render


class MessageWidthTest(unittest.TestCase):
    """Check when a message takes a second line."""

    def _lines(self, message: str, note: str = "", whole: bool = False) -> int:
        """Return how many lines the message takes."""
        counts: list[int] = []
        real = render._fit_message

        def _note(*args):
            result = real(*args)
            counts.append(len(result[0]))
            return result

        with mock.patch.object(render, "_fit_message", _note):
            render.draw_alerts(
                [Alert(message, "Car", time="2:16")],
                render.make_look(note=note),
                whole=whole,
            )
        return counts[-1]

    def test_uses_the_whole_width(self) -> None:
        """Only a last line beside Apple's badge has to be shorter."""
        for message in ("80%, ready for the morning", "Movement detected in the yard"):
            with self.subTest(message=message):
                self.assertEqual(self._lines(message, note="A note."), 1)
                self.assertEqual(self._lines(message, whole=True), 1)

    def test_long_message_still_wraps(self) -> None:
        """Text does not shrink further to save a line."""
        self.assertEqual(self._lines("The freezer has been open for 10 minutes"), 2)


class MarginTest(unittest.TestCase):
    """Check the space beside the note."""

    def _margin(self, message: str) -> tuple[int, bool]:
        """Return the space at the sides, and whether the note is still there."""
        with mock.patch.object(render, "_add_note", wraps=render._add_note) as note:
            render.draw_alerts(
                [Alert(message, "Car", time="2:16")], render.make_look(note="A note.")
            )
        return note.call_args.args[3], bool(note.call_args.args[1])

    def test_note_matches_the_badge(self) -> None:
        """The note is as far from its side as Apple's badge is from the other."""
        self.assertEqual(self._margin("Ready"), (render._NOTE_MARGIN, True))

    def test_long_message_keeps_the_note(self) -> None:
        """The notification grows instead."""
        long = (
            "The freezer has been open for 10 minutes and the temperature is now "
            "23 degrees, so check the door"
        )
        self.assertEqual(self._margin(long), (render._NOTE_MARGIN, True))


class LongTitleTest(unittest.TestCase):
    """Check that a long title is not cut in the middle of a word."""

    def _lines(self, title: str, **choices: str) -> list[str]:
        """Return every line of words in the picture."""
        drawn: list[str] = []
        real = render._draw_lines

        def _note(draw, lines, *rest) -> None:
            drawn.extend(lines)
            real(draw, lines, *rest)

        with mock.patch.object(render, "_draw_lines", _note):
            render.draw_alerts(
                [Alert("Das Programm ist beendet", title, time="18:42")],
                render.make_look(**choices),
            )
        return drawn

    def test_long_words_stay_whole(self) -> None:
        """German and Dutch join words, so a title can be one long word."""
        for size in render.TEXT_SIZES:
            for icon in render.ICON_SIZES:
                for title in (
                    "Geschirrspülmaschine",
                    "Luftfeuchtigkeitswarnung",
                    "Luchtvochtigheidswaarschuwing",
                    "Wäsche",
                ):
                    with self.subTest(size=size, icon=icon, title=title):
                        lines = self._lines(title, text_size=size, icon_size=icon)
                        self.assertIn(title, lines)

    def test_message_stays_whole_below_a_long_title(self) -> None:
        """The title's own line must not push the message out."""
        lines = self._lines("Luftfeuchtigkeitswarnung", text_size="extra_large")
        self.assertIn("beendet", " ".join(lines))


class LongWordInAListTest(unittest.TestCase):
    """Check that words in a list are not cut either."""

    def test_long_words_stay_whole(self) -> None:
        """The time moves under the words, or the list gets shorter."""
        messages = ["Geschirrspülmaschine fertig", "Wohnzimmerfenster offen", "Müll"]
        for size in render.TEXT_SIZES:
            for icon in render.ICON_SIZES:
                drawn: list[str] = []
                real = render._draw_lines

                def _note(draw, lines, *rest, drawn=drawn, real=real) -> None:
                    drawn.extend(lines)
                    real(draw, lines, *rest)

                with mock.patch.object(render, "_draw_lines", _note):
                    _, count, _ = render.draw_alerts(
                        [Alert(text, time="18:42") for text in messages],
                        render.make_look(text_size=size, icon_size=icon),
                    )
                with self.subTest(size=size, icon=icon):
                    self.assertGreater(count, 1)
                    words = " ".join(drawn).split()
                    wanted = " ".join(messages[:count]).split()
                    self.assertEqual(words, wanted)


if __name__ == "__main__":
    unittest.main()
