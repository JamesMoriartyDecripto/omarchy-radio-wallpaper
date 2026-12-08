"""Tests for wallpaper.py: run with `python3 -m unittest discover -s tests`."""
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


def load_module(home, wallpapers=None):
    env = {"HOME": str(home), "XDG_STATE_HOME": str(home / "state")}
    if wallpapers:
        env["OMARCHY_RADIO_WALLPAPERS"] = str(wallpapers)
    with mock.patch.dict(os.environ, env, clear=False):
        if not wallpapers:
            os.environ.pop("OMARCHY_RADIO_WALLPAPERS", None)
        with mock.patch("pathlib.Path.home", return_value=home):
            spec = importlib.util.spec_from_file_location("wallpaper", ROOT / "wallpaper.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class Desktop:
    """A fake Omarchy background that wallpaper.py reads and switches."""

    def __init__(self, module, current):
        self.module = module
        self.current = current.resolve()
        self.switches = []

    def switch(self, path):
        self.current = Path(path).resolve()
        self.switches.append(self.current)

    def __enter__(self):
        self.patches = [
            mock.patch.object(self.module, "switch", self.switch),
            mock.patch.object(self.module, "selected_background", lambda: self.current),
        ]
        for patch in self.patches:
            patch.start()
        return self

    def __exit__(self, *exc):
        for patch in self.patches:
            patch.stop()


class WallpaperTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.tracks = self.home / "tracks"
        self.tracks.mkdir()
        for name in ("01 - One.jpg", "02 - Two.jpg"):
            (self.tracks / name).write_bytes(b"jpg")
        theme = self.home / ".local/state/omarchy/current/theme/backgrounds"
        theme.mkdir(parents=True)
        self.theme_image = theme / "1-theme.jpg"
        self.theme_image.write_bytes(b"jpg")
        self.mine = self.home / "mine.png"
        self.mine.write_bytes(b"png")
        self.module = load_module(self.home, self.tracks)

    def tearDown(self):
        self.temp.cleanup()

    def state(self):
        path = self.module.STATE
        return json.loads(path.read_text()) if path.exists() else None

    def test_applies_track_and_restores_users_wallpaper(self):
        with Desktop(self.module, self.mine) as desktop:
            self.module.reconcile("reconcile", "a", "01 - One.jpg")
            self.assertEqual(desktop.current, self.tracks / "01 - One.jpg")
            self.module.reconcile("reconcile", "a", "02 - Two.jpg")
            self.assertEqual(self.state()["previous"], str(self.mine))
            self.module.reconcile("reconcile", "a", "")
            self.assertEqual(desktop.current, self.mine)
            self.assertIsNone(self.state())

    def test_manual_change_wins_until_playback_stops(self):
        with Desktop(self.module, self.mine) as desktop:
            self.module.reconcile("reconcile", "a", "01 - One.jpg")
            other = self.home / "other.png"
            other.write_bytes(b"png")
            desktop.current = other.resolve()
            self.module.reconcile("reconcile", "a", "")
            self.assertEqual(desktop.current, other.resolve())

    def test_restores_a_catalog_image_the_user_picked(self):
        with Desktop(self.module, self.tracks / "01 - One.jpg") as desktop:
            self.module.reconcile("reconcile", "a", "02 - Two.jpg")
            self.module.reconcile("reconcile", "a", "")
            self.assertEqual(desktop.current, self.tracks / "01 - One.jpg")

    def test_keeps_a_catalog_image_the_user_picks_during_playback(self):
        with Desktop(self.module, self.mine) as desktop:
            self.module.reconcile("reconcile", "a", "01 - One.jpg")
            desktop.current = self.tracks / "02 - Two.jpg"
            self.module.reconcile("reconcile", "a", "")
            self.assertEqual(desktop.current, self.tracks / "02 - Two.jpg")

    def test_interrupted_after_switch_still_restores(self):
        with Desktop(self.module, self.mine) as desktop:
            applied = desktop.switch

            def switch_then_die(path):
                applied(path)
                raise KeyboardInterrupt

            with mock.patch.object(self.module, "switch", switch_then_die):
                with self.assertRaises(KeyboardInterrupt):
                    self.module.reconcile("reconcile", "a", "01 - One.jpg")
            self.module.reconcile("release", "a", "")
            self.assertEqual(desktop.current, self.mine)

    def test_interrupted_between_tracks_still_restores(self):
        with Desktop(self.module, self.mine) as desktop:
            self.module.reconcile("reconcile", "a", "01 - One.jpg")
            with mock.patch.object(self.module, "switch", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    self.module.reconcile("reconcile", "a", "02 - Two.jpg")
            self.module.reconcile("release", "a", "")
            self.assertEqual(desktop.current, self.mine)

    def test_release_by_another_owner_is_ignored(self):
        with Desktop(self.module, self.mine) as desktop:
            self.module.reconcile("reconcile", "new", "01 - One.jpg")
            self.module.reconcile("release", "old", "")
            self.assertEqual(desktop.current, self.tracks / "01 - One.jpg")
            self.module.reconcile("release", "new", "")
            self.assertEqual(desktop.current, self.mine)

    def test_missing_image_restores_and_fails(self):
        with Desktop(self.module, self.mine) as desktop:
            self.module.reconcile("reconcile", "a", "01 - One.jpg")
            with self.assertRaises(OSError):
                self.module.reconcile("reconcile", "a", "99 - Missing.jpg")
            self.assertEqual(desktop.current, self.mine)

    def test_rejects_paths_outside_the_folder(self):
        with Desktop(self.module, self.mine):
            for name in ("../mine.png", "/etc/passwd", "notes.txt"):
                with self.assertRaises(ValueError):
                    self.module.reconcile("reconcile", "a", name)

    def test_bundled_folder_is_the_default(self):
        module = load_module(self.home)
        self.assertEqual(module.WALLPAPERS, ROOT / "wallpapers")


class CatalogTest(unittest.TestCase):
    def test_every_track_has_a_bundled_wallpaper(self):
        text = (ROOT / "Tracks.js").read_text()
        files = [line.split('"file": "', 1)[1].rsplit('"', 1)[0]
                 for line in text.splitlines() if '"file": "' in line]
        self.assertEqual(len(files), 33)
        for name in files:
            self.assertTrue((ROOT / "wallpapers" / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
