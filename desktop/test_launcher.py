"""Launcher helpers that need no window: python -m unittest desktop/test_launcher.py"""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import launcher  # noqa: E402


class Theme(unittest.TestCase):
    def db(self, root: Path, value: str) -> None:
        (root / "data").mkdir()
        with sqlite3.connect(root / "data" / "prefs.db") as db:
            db.execute("CREATE TABLE user_prefs (user_id TEXT, key TEXT, value TEXT)")
            db.execute("INSERT INTO user_prefs VALUES ('local', 'theme', ?)", (value,))

    def test_no_db_is_daylight(self):
        self.assertEqual(launcher.saved_colors(Path(tempfile.mkdtemp())), launcher.DAYLIGHT)

    def test_saved_theme_wins_and_bad_values_fall_back(self):
        root = Path(tempfile.mkdtemp())
        self.db(root, json.dumps({"colors": {"bg": "#000000", "primary": "red;}</style>"}}))
        c = launcher.saved_colors(root)
        self.assertEqual(c["bg"], "#000000")
        self.assertEqual(c["primary"], launcher.DAYLIGHT["primary"])   # never raw CSS

    def test_splash_gets_the_colours(self):
        page = launcher.splash({**launcher.DAYLIGHT, "bg": "#123456"})
        self.assertIn("--bg:#123456", page)
        self.assertLess(page.index("--bg:#123456"), page.index("</head>"))


class WindowSize(unittest.TestCase):
    def test_fits_small_screens_and_caps_big_ones(self):
        self.assertEqual(launcher.window_size((1366, 768)), (1161, 652))
        self.assertEqual(launcher.window_size((2560, 1440)), (1400, 900))
        self.assertEqual(launcher.window_size(None), (1400, 900))


class Versions(unittest.TestCase):
    def test_order(self):
        self.assertGreater(launcher.version_tuple("v0.10.0"), launcher.version_tuple("0.9.3"))
        self.assertEqual(launcher.version_tuple("v1.2.3"), (1, 2, 3))


if __name__ == "__main__":
    unittest.main()
