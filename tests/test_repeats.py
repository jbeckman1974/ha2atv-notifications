"""Alerts that repeat until someone closes them."""

import importlib
import unittest

from support import Alert, AlertQueue

repeats = importlib.import_module("alerts_under_test.repeats")
FREEZER = Alert("Open", "Freezer", urgent=True, repeat=True, sent=1)


class RepeatsTest(unittest.TestCase):
    """What repeats, and what ends it."""

    def setUp(self):
        self.timers, self.stopped = [], []
        self.repeats = repeats.Repeats(
            self.later, lambda alert, closed: self.stopped.append((alert, closed))
        )

    def later(self, seconds, then):
        timer = (seconds, then)
        self.timers.append(timer)
        return lambda: timer in self.timers and self.timers.remove(timer)

    def test_shows_again_after_a_minute_until_closed(self):
        again = []
        self.repeats.add(FREEZER)
        self.repeats.shown(FREEZER, lambda: again.append(1))
        self.assertEqual([seconds for seconds, _ in self.timers], [1800, 60])
        self.timers[1][1]()
        self.assertEqual(again, [1])
        self.repeats.stop(FREEZER)
        self.assertEqual((self.timers, self.stopped), ([], [(FREEZER, True)]))
        self.repeats.shown(FREEZER, lambda: again.append(2))
        self.assertEqual(self.timers, [])

    def test_ends_at_the_limit_without_being_closed(self):
        self.repeats.add(FREEZER, age=600)
        self.assertEqual(self.timers[0][0], 1200)
        self.timers[0][1]()
        self.assertEqual(self.stopped, [(FREEZER, False)])
        self.repeats.add(FREEZER, age=1800)
        self.assertNotIn(FREEZER, self.repeats)

    def test_the_same_alert_sent_again_replaces_the_first(self):
        newer = Alert("Open", "Freezer", urgent=True, repeat=True, sent=2)
        self.repeats.add(FREEZER, "key")
        self.repeats.add(newer, "key")
        self.assertNotIn(FREEZER, self.repeats)
        self.assertIn(newer, self.repeats)

    def test_stop_by_title(self):
        leak = Alert("Leak", "Water", urgent=True, repeat=True)
        self.repeats.add(FREEZER)
        self.repeats.add(leak)
        self.repeats.stop_all("freezer")
        self.assertNotIn(FREEZER, self.repeats)
        self.assertIn(leak, self.repeats)
        self.repeats.stop_all()
        self.assertNotIn(leak, self.repeats)

    def test_a_flood_does_not_repeat_without_end(self):
        for number in range(50):
            self.repeats.add(Alert(str(number), repeat=True))
        self.assertEqual(len(self.timers), 20)

    def test_a_pause_keeps_what_repeats(self):
        self.repeats.add(FREEZER)
        self.repeats.pause()
        self.assertEqual(self.timers, [])
        self.assertIn(FREEZER, self.repeats)

    def test_only_a_person_closes_a_video_early(self):
        end = b"frame=9\nprogress=end\n"
        self.assertTrue(repeats.was_closed(6, end))
        self.assertFalse(repeats.was_closed(30.2, end))  # Apple TV did.
        self.assertFalse(repeats.was_closed(0.4, end))
        self.assertFalse(repeats.was_closed(6, b"progress=continue\n"))  # It failed.


class DropTest(unittest.IsolatedAsyncioTestCase):
    """A closed alert must not come up once more."""

    async def test_a_waiting_alert_can_be_taken_out(self):
        async def show(alerts):
            return 1

        queue = AlertQueue(show, lambda over: lambda: None, lambda work: None)
        await queue.async_add(Alert("a"))
        await queue.async_add(FREEZER)
        queue.drop(FREEZER)
        self.assertEqual(queue.waiting, [])
