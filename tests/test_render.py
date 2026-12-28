"""Checks how long words are drawn."""

import unittest
from unittest import mock

from support import Alert, render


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
                    _, count = render.draw_alerts(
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
