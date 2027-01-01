import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import caja_integration as caja


class CajaTests(unittest.TestCase):

    def setUp(self):
        self.directory = (
            tempfile.TemporaryDirectory()
        )

        base = Path(self.directory.name)

        self.bookmarks = base / "bookmarks"
        self.managed = base / "managed.json"

        self.bookmarks.write_text(
            "file:///home/user/Documents Documents\n"
        )

        self.p1 = patch.object(
            caja, "BOOKMARKS", self.bookmarks
        )

        self.p2 = patch.object(
            caja, "MANAGED_FILE", self.managed
        )

        self.p1.start()
        self.p2.start()

    def tearDown(self):
        self.p1.stop()
        self.p2.stop()
        self.directory.cleanup()

    def test_add(self):
        caja.sync(["ARCHIVE"])

        self.assertIn(
            "file:///mnt/nas/ARCHIVE ARCHIVE",
            self.bookmarks.read_text()
        )

    def test_remove(self):
        caja.sync(["ARCHIVE"])
        caja.sync([])

        self.assertNotIn(
            "/mnt/nas/ARCHIVE",
            self.bookmarks.read_text()
        )

    def test_preserve_user_bookmarks(self):
        caja.sync(["ARCHIVE"])
        caja.sync([])

        self.assertIn(
            "file:///home/user/Documents Documents",
            self.bookmarks.read_text()
        )

    def test_no_duplicates(self):
        caja.sync(["ARCHIVE"])
        caja.sync(["ARCHIVE"])

        self.assertEqual(
            self.bookmarks.read_text().count(
                "file:///mnt/nas/ARCHIVE"
            ),
            1
        )

    def test_existing_user_bookmark(self):
        self.bookmarks.write_text(
            "file:///mnt/nas/ARCHIVE My archive\n"
        )

        caja.sync(["ARCHIVE"])
        caja.sync([])

        self.assertEqual(
            self.bookmarks.read_text(),
            "file:///mnt/nas/ARCHIVE My archive\n"
        )


if __name__ == "__main__":
    unittest.main()
