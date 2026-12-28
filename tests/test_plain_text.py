"""Home Assistant's own notifications must read well, and not ring without end."""

from time import perf_counter
import unittest

from support import plain_text


class PlainTextTest(unittest.TestCase):
    """Messages written for a web page, shown on a television."""

    def test_formatting(self):
        for markdown, text in {
            "The washer is done": "The washer is done",
            "Login attempt from [192.168.0.9](/config/logs)": "Login attempt from 192.168.0.9",
            "The **backup** finished. [Show backups](/config/backup)": "The backup finished.",
            "It failed.\n\n[Logs](/a) [Help](/b).": "It failed.",
            "- [demo](https://example.com) ([Show logs](/config/logs?a=b))": "• demo",
            "Please check your [logs](/config/logs).": "Please check your logs.",
            "[Update ready](/config/updates)": "Update ready",
            "[Front door](/a) is open. [Garage](/b) is shut": "Front door is open. Garage is shut",
            "**Back door** is *open*": "Back door is open",
            "# Backup\n\nIt __failed__.": "Backup\nIt failed.",
            "![map](/local/map.png)\nSomeone is home": "Someone is home",
            "One<br>Two<br/>Three": "One\nTwo\nThree",
            "- Hall\n- Kitchen": "• Hall\n• Kitchen",
            "`sensor.washing_machine_state` is off": "sensor.washing_machine_state is off",
            "sensor.washing_machine_state is off": "sensor.washing_machine_state is off",
            "2 * 3 * 4 is 24": "2 * 3 * 4 is 24",
            "Below <5 °C and >3": "Below <5 °C and >3",
            "Salt &amp; water": "Salt & water",
            "```yaml\na: 1\n```": "a: 1",
            "See <https://example.com/a>": "See https://example.com/a",
            "-3 °C outside": "-3 °C outside",
            "   \n ": "",
        }.items():
            with self.subTest(markdown):
                self.assertEqual(plain_text.plain_text(markdown), text)

    def test_awkward_text_is_quick(self):
        for text in ("." * 9000, ".[a](b)" * 2000, ". " * 9000, "([a](" * 2000, "[" * 9000, "*a" * 9000, "<a" * 9000, "_ " * 9000, "\n" * 9000, "![" * 9000, " \t" * 9000):
            start = perf_counter()
            plain_text.plain_text(text)
            self.assertLess(perf_counter() - start, 0.5, text[:4])


class WithoutLinksTest(unittest.TestCase):
    """Words from outside must not become links or pictures in Notifications."""

    def test_marks_are_broken_and_the_words_stay(self):
        text = '![x](http://a.b/c.png) [y](http://a.b) <img src="http://a.b">\n[z]: http://a.b'
        made = plain_text.without_links(text)
        self.assertEqual(made.replace("\u200b", ""), text)
        for mark in ("](", "]:", "][", "<i"):
            self.assertNotIn(mark, made)

    def test_ordinary_words_are_untouched(self):
        self.assertEqual(plain_text.without_links("The washer is done"), "The washer is done")


class OneLineTest(unittest.TestCase):
    """Check the line for Activity."""

    def test_title_and_message_share_a_line(self) -> None:
        """Without a title, only the message is there."""
        self.assertEqual(plain_text.one_line("Bedtime", "15 minutes\nto go", 255), "Bedtime: 15 minutes to go")
        self.assertEqual(plain_text.one_line(None, "Washer done", 255), "Washer done")

    def test_long_text_is_cut(self) -> None:
        """Activity needs only the start."""
        self.assertEqual(len(plain_text.one_line("A", "b" * 999, 255)), 255)


class SignInLimitTest(unittest.TestCase):
    """Check how often failed sign-ins show."""

    def test_each_kind_shows_once_in_ten_minutes(self) -> None:
        """A blocked address still shows straight after a failed sign-in."""
        limit = plain_text.SignInLimit()
        self.assertTrue(limit.allows("http-login", 0))
        self.assertFalse(limit.allows("http-login", 599))
        self.assertTrue(limit.allows("ip-ban", 599))
        self.assertTrue(limit.allows("http-login", 600))


class RepeatsTest(unittest.TestCase):
    """The same notification, over and over."""

    def setUp(self):
        self.repeats = plain_text.Repeats()

    def new(self, text, now, key="a", update=True):
        return self.repeats.is_new(key, text, now, update=update)

    def test_progress_shows_three_times_in_ten_minutes(self):
        self.assertTrue(self.new("Copied 1%", 0, update=False))
        self.assertTrue(self.new("Copied 2%", 60))
        self.assertTrue(self.new("Copied 3%", 120))
        self.assertFalse(self.new("Copied 50%", 599))
        self.assertTrue(self.new("Copied 60%", 600))
        self.assertFalse(self.new("Copied 61%", 659))

    def test_another_room_is_not_a_repeat(self):
        self.assertTrue(self.new("Smoke in room 1", 0, update=False))
        self.assertTrue(self.new("Smoke in room 2", 5))

    def test_new_words_show_at_once(self):
        self.assertTrue(self.new("Door open", 0))
        self.assertTrue(self.new("Door closed", 1))
        self.assertTrue(self.new("Door open", 2))

    def test_one_added_again_shows(self):
        self.assertTrue(self.new("Motion", 0, update=False))
        self.assertTrue(self.new("Motion", 5, update=False))

    def test_others_do_not_matter(self):
        self.assertTrue(self.new("Motion", 0))
        self.assertTrue(self.new("Motion", 1, key="b"))


if __name__ == "__main__":
    unittest.main()
