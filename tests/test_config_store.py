import unittest
import tempfile

from pathlib import Path

import config_store


class ConfigTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()

        self.path = (
            Path(self.temp.name)
            / "devices.json"
        )

        self.device = {
            "name": "ARCHIVE",
            "host": "nas.local",
            "share": "home",
            "user": "testuser",
            "auto_mount": True
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_save_load(self):
        config_store.save(
            self.path, [self.device]
        )

        self.assertEqual(
            config_store.load(self.path),
            [self.device]
        )

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            config_store.validate([
                self.device,
                self.device.copy()
            ])

    def test_password_rejected(self):
        device = dict(self.device)
        device["password"] = "secret"

        with self.assertRaises(ValueError):
            config_store.validate([device])

    def test_invalid_name(self):
        device = dict(self.device)
        device["name"] = "../etc"

        with self.assertRaises(ValueError):
            config_store.validate([device])

    def test_backup(self):
        config_store.save(
            self.path, [self.device]
        )

        config_store.save(self.path, [])

        self.assertEqual(
            config_store.load(
                self.path.with_suffix(".json.bak")
            ),
            [self.device]
        )

    def test_corrupt_configuration(self):
        self.path.write_text("{broken")

        with self.assertRaises(ValueError):
            config_store.load(self.path)

        with self.assertRaises(ValueError):
            config_store.save(self.path, [])


if __name__ == "__main__":
    unittest.main()
