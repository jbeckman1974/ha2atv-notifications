"""Categories must never hide an alert the person did not switch off."""

import unittest

from support import categories


class CategoriesTest(unittest.TestCase):
    """The switches on the settings page."""

    def setUp(self):
        self.today = 1000
        self.some = categories.Categories(lambda: self.today)

    def names(self):
        return [row["name"] for row in self.some.listing()]

    def test_a_new_category_shows_and_is_listed(self):
        self.assertEqual(self.some.use("Laundry"), (True, True))
        self.assertEqual(self.some.listing(), [{"name": "Laundry", "on": True}])

    def test_capitals_and_spaces_make_no_difference(self):
        self.some.use("Front  Door ")
        self.assertTrue(self.some.switch("front door", False))
        self.assertEqual(self.some.use("FRONT DOOR"), (False, False))
        self.assertEqual(self.names(), ["Front Door"])

    def test_no_name_always_shows(self):
        self.assertEqual(self.some.use("  \n"), (True, False))
        self.assertEqual(self.names(), [])

    def test_unknown_category_cannot_be_switched(self):
        self.assertFalse(self.some.switch("Laundry", False))

    def test_it_is_saved_once_a_day(self):
        self.some.use("Laundry")
        self.assertEqual(self.some.use("Laundry"), (True, False))
        self.today += 1
        self.assertEqual(self.some.use("Laundry"), (True, True))

    def test_old_ones_leave_unless_they_are_off(self):
        self.some.use("Old")
        self.some.use("Off")
        self.some.switch("Off", False)
        self.today += categories.KEEP_DAYS
        self.assertEqual(self.names(), ["Off", "Old"])
        self.today += 1
        self.assertEqual(self.names(), ["Off"])
        self.assertEqual(self.some.use("Off")[0], False)

    def test_a_name_made_new_each_time_cannot_fill_the_list(self):
        self.some.use("Off")
        self.some.switch("Off", False)
        for number in range(categories.MAX_CATEGORIES * 2):
            self.assertTrue(self.some.use(f"At {number}")[0])
        self.assertEqual(len(self.names()), categories.MAX_CATEGORIES + 1)
        self.assertIn("Off", self.names())
        self.assertIn(f"At {number}", self.names())

    def test_many_that_are_off_leave_room_for_new_ones(self):
        for number in range(categories.MAX_CATEGORIES + 5):
            self.some.use(f"Off {number}")
            self.some.switch(f"Off {number}", False)
        self.some.use("New")
        self.assertIn("New", self.names())

    def test_long_names_are_cut_the_same_way_each_time(self):
        self.some.use("x" * 500)
        self.assertTrue(self.some.switch(self.names()[0], False))
        self.assertFalse(self.some.use("x" * 500)[0])

    def test_a_new_name_in_home_assistant_keeps_the_switch(self):
        self.some.use("Laundry", "id1")
        self.some.switch("Laundry", False)
        self.assertEqual(self.some.use("Washing", "id1"), (False, True))
        self.assertEqual(self.some.listing(), [{"name": "Washing", "on": False}])
        self.assertEqual(self.some.use("Washing", "id1"), (False, False))

    def test_a_new_name_that_is_taken_follows_that_switch(self):
        self.some.use("Laundry", "id1")
        self.some.use("Washing")
        self.some.switch("Washing", False)
        self.assertFalse(self.some.use("Washing", "id1")[0])
        self.assertEqual(self.names(), ["Washing"])

    def test_typed_and_home_assistant_names_share_a_switch(self):
        self.some.use("laundry")
        self.some.switch("laundry", False)
        self.assertFalse(self.some.use("Laundry", "id1")[0])
        self.assertEqual(self.names(), ["Laundry"])

    def test_a_category_that_is_off_stays_off_under_a_name_that_is_on(self):
        self.some.use("Public")
        self.some.use("Private", "id1")
        self.some.switch("Private", False)
        self.assertFalse(self.some.use("Public", "id1")[0])
        self.assertEqual(self.names(), ["Public"])

    def test_a_category_that_is_off_stays_off_when_another_takes_its_name(self):
        self.some.use("A", "id1")
        self.some.use("B", "id2")
        self.some.switch("B", False)
        self.some.use("B", "id1")
        self.assertFalse(self.some.use("C", "id2")[0])
        self.assertTrue(self.some.use("D", "id3")[0])
        self.some.switch("C", True)
        self.today += 100
        self.assertEqual(self.names(), ["B"])
        self.assertTrue(self.some.use("C", "id2")[0])

    def test_a_new_category_with_the_name_of_one_that_is_off(self):
        self.some.use("B", "id2")
        self.some.switch("B", False)
        self.some.use("B", "id1")
        self.assertFalse(self.some.use("C", "id2")[0])

    def test_they_survive_a_restart(self):
        self.some.use("Laundry")
        self.some.switch("Laundry", False)
        again = categories.Categories(lambda: self.today)
        again.load(self.some.data())
        self.assertFalse(again.use("laundry")[0])


if __name__ == "__main__":
    unittest.main()
