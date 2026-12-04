"""Run: python3 -m unittest test_data_layout"""
import tempfile
import unittest
from pathlib import Path

from data_layout import DataLayout, packaged_root


class DataLayoutTest(unittest.TestCase):
    def test_packaged_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            exe, home = tmp / "GamebaseST.app/Contents/MacOS/GamebaseST", tmp / "home"
            library = home / "Library/Application Support/GamebaseST"
            self.assertEqual(packaged_root(exe, "darwin", home), library)
            (tmp / "atarist.sqlite3").write_text("x")  # existing setup beside the app
            self.assertEqual(packaged_root(exe, "darwin", home), tmp)
            self.assertEqual(packaged_root(tmp / "bin/GamebaseST", "linux", home), tmp / "bin")

    def test_hatari_config_is_copied_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            layout = DataLayout(root=tmp, data=Path(tmp) / "data")
            layout.ensure_hatari_config()
            self.assertTrue(layout.hatari_config.is_file())
            layout.hatari_config.write_text("mine")
            layout.ensure_hatari_config()
            self.assertEqual(layout.hatari_config.read_text(), "mine")


if __name__ == "__main__":
    unittest.main()
