"""Run: python3 -m unittest test_mdb_database"""
import tempfile
import unittest
import zipfile
from pathlib import Path

from mdb_database import DatabaseError, find_mdb, jumped_offsets, update_database
from repository import GameRepository


class MdbDatabaseTest(unittest.TestCase):
    def test_long_record_offsets(self):
        # fields really at 10, 200, 300, 700 (end 720), stored modulo 256; two blocks are crossed
        # before field 3, one of them between fields 1 and 2
        self.assertEqual(jumped_offsets([10, 200, 300 % 256, 700 % 256], 720 % 256, [2, 3]),
                         ([10, 200, 300, 700], 720))
        # a field longer than a block: the same jump index appears twice
        self.assertEqual(jumped_offsets([10, 600 % 256], 620 % 256, [1, 1]), ([10, 600], 620))

    def test_bad_file_keeps_current_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with zipfile.ZipFile(tmp / "update.zip", "w") as z:
                z.writestr("Atari ST/Atari ST.mdb", b"not a database")
            (tmp / "db.sqlite3").write_bytes(b"current")
            repo = GameRepository(tmp / "db.sqlite3")
            with self.assertRaises(DatabaseError):
                update_database(repo, *find_mdb(tmp))
            repo.close()
            self.assertEqual((tmp / "db.sqlite3").read_bytes(), b"current")

    def test_missing_database_is_empty(self):
        repo = GameRepository(Path("does-not-exist.sqlite3"))
        self.assertEqual((repo.list_games(), list(repo.referenced_paths())), ([], []))
        self.assertFalse(Path("does-not-exist.sqlite3").exists())


if __name__ == "__main__":
    unittest.main()
