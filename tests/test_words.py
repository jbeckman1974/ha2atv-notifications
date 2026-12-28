"""Every language must have all the words, or gaps show up on screen."""

import json
from pathlib import Path
import re
import unittest

from support import PACKAGE, words


# The owner wants the English settled first. Home Assistant shows English until then.
NOT_TRANSLATED_YET = {
    "/config_panel/appearance",
    "/config_panel/more",
    "/config_panel/more_note",
    "/config_panel/no_show",
    "/config_panel/notifications",
    "/config_panel/theatrium",
    "/config_panel/visualizer",
    "/config_panel/door_note",
    "/config_panel/door_note_note",
    "/config_panel/door_note_text",
    "/config_panel/show_sign_ins",
    "/config_panel/show_sign_ins_note",
    "/config_subentries/apple_tv/entry_type",
    "/config_subentries/apple_tv/error/name_taken",
    "/config_subentries/apple_tv/error/no_name",
    "/config_subentries/apple_tv/initiate_flow/user",
    "/config_subentries/apple_tv/step/user/data/name",
    "/config_subentries/apple_tv/step/user/data_description/name",
    "/config_subentries/apple_tv/step/user/description",
    "/config_subentries/apple_tv/step/user/title",
    "/exceptions/no_such_tv/message",
    "/services/send/fields/apple_tv/description",
    "/services/send/fields/apple_tv/name",
}


def keys(tree, path=""):
    """Return every key in a translation file, with its path."""
    if not isinstance(tree, dict):
        return {path}
    return {found for key, value in tree.items() for found in keys(value, f"{path}/{key}")}


class WordsTest(unittest.TestCase):
    """The wording on the television and on the settings page."""

    def test_every_language_has_the_same_words(self):
        folder = Path(PACKAGE) / "translations"
        files = {file.stem: json.loads(file.read_text()) for file in folder.glob("*.json")}
        self.assertEqual(set(files), set(words.WORDS))
        for language, tree in files.items():
            with self.subTest(language):
                self.assertEqual(
                    keys(tree) | NOT_TRANSLATED_YET, keys(files["en"])
                )
                self.assertEqual(set(words.WORDS[language]), set(words.WORDS["en"]))

    def test_the_settings_page_uses_only_words_that_exist(self):
        script = (Path(PACKAGE) / "frontend" / "settings.js").read_text()
        rows = script[script.index("const ROWS") : script.index("const HELP")]
        used = set(re.findall(r'"([a-z_0-9]+)"', rows)) | {"appearance", "notifications"}
        used |= set(re.findall(r'#(?:text|say)\("([a-z0-9_]+)"', script))
        used |= set(re.findall(r'#fail\(error, "([a-z_]+)"', script))
        used |= {"categories_note", "no_categories_note", "door_note_text"}
        used |= {"one_notification", "list", "sent", "waiting"}
        english = json.loads((Path(PACKAGE) / "translations" / "en.json").read_text())
        self.assertEqual(used, set(english["config_panel"]))


if __name__ == "__main__":
    unittest.main()
