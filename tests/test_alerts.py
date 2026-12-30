"""Run inside the Home Assistant image: python -m unittest discover -s tests."""

from io import BytesIO
from time import perf_counter
import unittest

from support import Alert, AlertQueue, render, words
from PIL import Image


class QueueTest(unittest.IsolatedAsyncioTestCase):
    """The queue must show everything, once, in order."""

    def setUp(self):
        self.shown, self.timers, self.tasks, self.fits, self.fail = [], [], [], 4, set()
        self.queue = AlertQueue(
            self.show,
            self.call_later,
            self.tasks.append,
            quiet=lambda: self.quiet.append(len(self.shown)),
        )
        self.quiet = []

    async def show(self, alerts):
        if alerts[0].message in self.fail:
            raise OSError("no")
        self.shown.append([a.message for a in alerts[: self.fits]])
        return min(len(alerts), self.fits)

    def call_later(self, over):
        self.timers.append(over)
        return lambda: self.timers.remove(over)

    async def popup_over(self):
        self.timers.pop()()
        while self.tasks:
            await self.tasks.pop(0)

    async def test_first_alert_shows_at_once(self):
        await self.queue.async_add(Alert("a"))
        self.assertEqual(self.shown, [["a"]])

    async def test_one_stopped_before_it_shows_does_not_hold_up_the_next(self):
        async def stopped(alerts):
            self.queue._show = self.show
            return 0

        self.queue._show = stopped
        await self.queue.async_add(Alert("a"))
        self.assertEqual(self.timers, [])
        await self.queue.async_add(Alert("b"))
        self.assertEqual(self.shown, [["b"]])

    async def test_a_flood_does_not_wait_for_hours(self):
        for number in range(500):
            await self.queue.async_add(Alert(str(number)))
        self.assertEqual(len(self.queue.waiting), 20)
        self.queue.restore([Alert("old")] * 500)
        self.assertEqual(len(self.queue.waiting), 20)

    async def test_urgent_goes_ahead_of_others_in_the_order_sent(self):
        self.fits = 1
        for alert in (Alert("a"), Alert("b"), Alert("c", urgent=True), Alert("d")):
            await self.queue.async_add(alert)
        await self.queue.async_add(Alert("e", urgent=True))
        for _ in range(4):
            await self.popup_over()
        self.assertEqual(self.shown, [["a"], ["c"], ["e"], ["b"], ["d"]])

    async def test_urgent_during_drawing_does_not_drop_or_repeat_one(self):
        real = self.queue._show

        async def show(alerts):
            self.queue._show = real
            await self.queue.async_add(Alert("urgent", urgent=True))
            return await real(alerts)

        self.queue._show = show
        await self.queue.async_add(Alert("a"))
        await self.popup_over()
        self.assertEqual(self.shown, [["a"], ["urgent"]])

    async def test_urgent_has_room_when_the_queue_is_full(self):
        for number in range(30):
            await self.queue.async_add(Alert(str(number)))
        await self.queue.async_add(Alert("urgent", urgent=True))
        self.assertEqual(len(self.queue.waiting), 20)
        self.assertEqual(self.queue.waiting[0].message, "urgent")

    async def test_the_picture_is_cleared_only_after_the_last_popup(self):
        await self.queue.async_add(Alert("a"))
        await self.queue.async_add(Alert("b"))
        await self.popup_over()
        self.assertEqual(self.quiet, [])
        await self.popup_over()
        self.assertEqual(self.quiet, [2])

    async def test_nothing_is_shown_once_stopped(self):
        await self.queue.async_add(Alert("a"))
        await self.queue.async_add(Alert("b"))
        self.queue.stop()
        await self.queue.async_add(Alert("c"))
        self.assertEqual(self.shown, [["a"]])
        self.assertEqual(self.timers, [])
        self.assertEqual([a.message for a in self.queue.waiting], ["b", "c"])

    async def test_restored_alerts_show_after_a_pause(self):
        self.queue.restore([Alert("a"), Alert("b")])
        self.queue.resume()
        self.assertEqual(self.shown, [])
        await self.popup_over()
        self.assertEqual(self.shown, [["a", "b"]])

    async def test_restored_alerts_show_with_a_new_one(self):
        self.queue.restore([Alert("a")])
        await self.queue.async_add(Alert("b"))
        self.queue.resume()
        self.assertEqual(self.shown, [["a", "b"]])
        self.assertEqual(self.queue.waiting, [])

    async def test_alerts_during_a_popup_are_shown_together_afterwards(self):
        for name in "abc":
            await self.queue.async_add(Alert(name))
        self.assertEqual(self.shown, [["a"]])
        await self.popup_over()
        self.assertEqual(self.shown, [["a"], ["b", "c"]])

    async def test_what_does_not_fit_waits_for_the_next_popup(self):
        self.fits = 2
        for name in "abcde":
            await self.queue.async_add(Alert(name))
        for _ in range(3):
            await self.popup_over()
        self.assertEqual(self.shown, [["a"], ["b", "c"], ["d", "e"]])

    async def test_screen_is_free_again_after_a_quiet_popup(self):
        await self.queue.async_add(Alert("a"))
        await self.popup_over()
        await self.queue.async_add(Alert("b"))
        self.assertEqual(self.shown, [["a"], ["b"]])

    async def test_a_failure_is_reported_and_does_not_block_the_rest(self):
        self.fail = {"a"}
        with self.assertRaises(OSError):
            await self.queue.async_add(Alert("a"))
        await self.queue.async_add(Alert("b"))
        await self.popup_over()
        self.assertEqual(self.shown, [["b"]])

    async def test_an_alert_arriving_while_drawing_waits(self):
        async def slow(alerts):
            self.queue._show = self.show
            await self.queue.async_add(Alert("b"))
            self.shown.append(["a"])
            return 1

        self.queue._show = slow
        await self.queue.async_add(Alert("a"))
        await self.popup_over()
        self.assertEqual(self.shown, [["a"], ["b"]])

    async def test_stop_counts_what_was_missed_and_clears_the_timer(self):
        for name in "abc":
            await self.queue.async_add(Alert(name))
        self.queue.stop()
        self.assertEqual((len(self.queue.waiting), self.timers), (2, []))


class SharedScreenTest(unittest.IsolatedAsyncioTestCase):
    """The doorbell for every Apple TV and those for one each take turns."""

    def setUp(self):
        self.shown, self.timers, self.work = [], {}, []
        self.main = self.queue("main", lambda: self.den.busy or self.bed.busy)
        self.den = self.queue("den", lambda: self.main.busy)
        self.bed = self.queue("bed", lambda: self.main.busy)

    def queue(self, name, blocked):
        async def show(alerts):
            self.shown.append((name, [alert.message for alert in alerts]))
            return len(alerts)

        def later(over):
            self.timers[name] = over
            return lambda: self.timers.pop(name, None)

        def freed():
            for queue in (self.main, self.den, self.bed):
                queue.go_on()

        return AlertQueue(show, later, self.work.append, blocked, freed)

    async def over(self, name):
        self.timers.pop(name)()
        while self.work:
            await self.work.pop(0)

    async def test_two_apple_tvs_do_not_wait_for_each_other(self):
        await self.den.async_add(Alert("a"))
        await self.bed.async_add(Alert("b"))
        self.assertEqual(self.shown, [("den", ["a"]), ("bed", ["b"])])

    async def test_one_for_all_waits_until_each_is_free(self):
        await self.den.async_add(Alert("a"))
        await self.bed.async_add(Alert("b"))
        await self.main.async_add(Alert("c"))
        await self.over("den")
        self.assertEqual(len(self.shown), 2)
        await self.over("bed")
        self.assertEqual(self.shown[2:], [("main", ["c"])])

    async def test_one_for_a_single_apple_tv_waits_for_one_for_all(self):
        await self.main.async_add(Alert("a"))
        await self.den.async_add(Alert("b"))
        self.assertEqual(self.shown, [("main", ["a"])])
        await self.over("main")
        self.assertEqual(self.shown[1:], [("den", ["b"])])
        self.assertEqual(self.den.waiting, [])


class RenderTest(unittest.TestCase):
    """The picture must always be the right size and readable."""

    def draw(self, *alerts):
        data, count, _ = render.draw_alerts(list(alerts))
        with Image.open(BytesIO(data)) as image:
            self.assertEqual((image.format, image.width), ("JPEG", 1280))
            self.assertTrue(400 <= image.height <= render.MAX_HEIGHT)
            self.assertEqual(image.height % 2, 0)
        return count

    def test_odd_messages_still_draw(self):
        for text in ("x", "", "   ", "🧺", "a" * 400, "word " * 200, "a\n\nb", "日本語", "\x00"):
            with self.subTest(text[:10]):
                self.assertEqual(self.draw(Alert(text, text, "mdi:not-an-icon")), 1)

    def test_text_never_goes_below_the_readable_size(self):
        lines, font = render._fit("word " * 200, render._MEDIUM, 1150, 450, 144)
        self.assertEqual(font.size, render.MIN_SIZE)
        self.assertTrue(lines[-1].endswith("…"))
        self.assertLessEqual(len(lines) * font.size * render._LINE, 450)
        self.assertTrue(all(font.getlength(line) <= 1150 for line in lines))

    def test_short_alerts_share_a_picture_and_long_ones_do_not(self):
        self.assertEqual(self.draw(*[Alert("Door open")] * 6), render.MAX_ROWS)
        self.assertEqual(self.draw(Alert("word " * 60), Alert("Door open")), 1)

    def test_words_stay_clear_of_the_time_badge(self):
        long = "word " * 200
        for alerts in (
            [Alert(long, "T", time="23:58")],
            [Alert(long)],
            [Alert("The washer is done and it is ready for the dryer", time="23:58")],
            [Alert("Back door is wide open now")] * 2,
            [Alert("Back door open", time="23:58")] * 2,
            [Alert("Back door is wide open now")] * 3,
            [Alert("Back door open", time="23:58")] * 3,
            [Alert("Door", time="23:58")] * 4,
            [Alert("Back door", "Security", time="23:58")] * 2,
        ):
            with Image.open(BytesIO(render.draw_alerts(alerts)[0])) as image:
                low = image.height
                area = (render._BADGE_LEFT + 4, low - 110, 1250, low - 30)
                corner = image.convert("L").crop(area)
                self.assertLess(corner.getextrema()[1], 110)

    def test_short_alerts_get_a_short_picture(self):
        heights = []
        for alerts in ([Alert("Door")], [Alert("Door")] * 2, [Alert("Door")] * 3):
            with Image.open(BytesIO(render.draw_alerts(alerts)[0])) as image:
                heights.append(image.height)
        self.assertLess(heights[0], heights[1])
        self.assertLess(heights[1], heights[2])

    def test_every_look_draws_a_full_picture(self):
        alerts = [Alert("Dryer finished"), Alert("Back door is open")]
        for text in render.TEXT_SIZES:
            for icon in render.ICON_SIZES:
                for background in render.BACKGROUNDS:
                    look = render.make_look(text, icon, "red", background)
                    for some in (alerts, alerts[:1], [Alert("Dryer", time="4:20")]):
                        data, count, _ = render.draw_alerts(some, look)
                        with Image.open(BytesIO(data)) as image:
                            self.assertEqual(image.width, 1280)
                            self.assertEqual(image.height % 2, 0)
                            self.assertTrue(400 <= image.height <= 960)
                            corner = image.convert("L").getpixel((5, 5))
                        self.assertEqual(corner > 128, background == "light")
                        self.assertGreaterEqual(count, 1)

    def test_the_tile_takes_the_chosen_color(self):
        for name, color in render.TILE_COLORS.items():
            alert = Alert("Water leak", "Kitchen", color=name)
            with Image.open(BytesIO(render.draw_alerts([alert])[0])) as image:
                left = render._MARGIN + 12
                column = [image.convert("RGB").getpixel((left, y)) for y in range(image.height)]
            close = [p for p in column if all(abs(a - b) < 6 for a, b in zip(p, color))]
            self.assertGreater(len(close), 80, name)

    def test_the_note_is_added_without_losing_a_message(self):
        note = words.DOOR_NOTE
        for text in render.TEXT_SIZES:
            for icon in render.ICON_SIZES:
                look = render.make_look(text, icon, note=note)
                for some in ([Alert("Door", time="4:20")], [Alert("Door")] * 3, [Alert("Door")] * 4):
                    with Image.open(BytesIO(render.draw_alerts(some, look)[0])) as image:
                        self.assertTrue(400 <= image.height <= 960)
                        self.assertEqual(image.height % 2, 0)
        look = render.make_look(note=note)
        self.assertEqual(render.draw_alerts([Alert("Door")] * 4, look)[1], 4)
        three = [Alert("Ready for the morning", "Car charged", time="4:20")] * 3
        for some in (look, render.make_look()):
            self.assertEqual(render.draw_alerts(three, some, whole=True)[1], 3)
        # A message that needs the room is drawn as if there were no note.
        long = [Alert("word " * 200 + "…", "Title")]
        self.assertEqual(render.draw_alerts(long, look)[0], render.draw_alerts(long)[0])

    def test_a_long_message_makes_the_notification_taller(self):
        look = render.make_look(note=words.DOOR_NOTE)
        data, _, cut = render.draw_alerts([Alert("word " * 25, "Title")], look)
        with Image.open(BytesIO(data)) as image:
            self.assertGreater(image.height, 720)
        self.assertFalse(cut)

    def test_the_note_fits_two_lines_clear_of_the_badge(self):
        font = render._font(render._MEDIUM, render._NOTE_SIZE)
        for note in (words.DOOR_NOTE, "x" * 80, "word " * 16, "One line", "", "🧺"):
            lines = render._note_lines(render.make_look(note=note), render._NOTE_MARGIN)
            self.assertLessEqual(len(lines), 2)
            for line in lines:
                right = render._NOTE_MARGIN + render._NOTE_INDENT + font.getlength(line)
                self.assertLess(right, render._BADGE_LEFT)
        self.assertEqual(render._note_lines(render.make_look(note="🧺"), 96), [])
        self.assertEqual(
            render._note_lines(render.make_look(note=words.DOOR_NOTE), 96),
            ["This is a message from Home Assistant.", "Please disregard the text below"],
        )

    def test_huge_messages_are_drawn_quickly(self):
        for message in ("x" * 100_000, "word " * 100_000, "line\n" * 100_000):
            started = perf_counter()
            render.draw_alerts([Alert(message, message)])
            self.assertLess(perf_counter() - started, 2)

    def test_long_words_are_split_without_losing_letters(self):
        word = "Donaudampfschifffahrtsgesellschaft" * 3
        font = render._font(render._MEDIUM, 72)
        lines = render._wrap(word, font, 900)
        self.assertEqual("".join(lines), word)
        self.assertTrue(all(font.getlength(line) <= 900 for line in lines))

    def test_emoji_are_left_out_and_accents_kept(self):
        self.assertEqual(render.clean("Wäsche 🧺 fertig"), "Wäsche fertig")

    def test_icons(self):
        mask = render.icon_mask("mdi:solar-power", 96)
        # The panel's lower half was once lost to the wrong fill rule.
        self.assertIsNotNone(mask.crop((0, 48, 96, 96)).getbbox())
        self.assertIsNone(render.icon_mask("mdi:not-an-icon", 96))
        self.assertIsNone(render.icon_mask("hue:bulb", 96))


if __name__ == "__main__":
    unittest.main()
