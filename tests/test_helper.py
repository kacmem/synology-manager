import unittest

import helper


class HelperTests(unittest.TestCase):

    def setUp(self):
        self.data = {
            "action": "mount",
            "name": "ARCHIVE",
            "host": "nas.local",
            "share": "home",
            "user": "testuser",
            "password": "example"
        }

    def test_valid(self):
        path, source = helper.validate(self.data)

        self.assertEqual(
            str(path), "/mnt/nas/ARCHIVE"
        )

        self.assertEqual(
            source, "//nas.local/home"
        )

    def test_path_traversal(self):
        self.data["name"] = "../etc"

        with self.assertRaises(ValueError):
            helper.validate(self.data)

    def test_invalid_action(self):
        self.data["action"] = "execute"

        with self.assertRaises(ValueError):
            helper.validate(self.data)

    def test_invalid_host(self):
        self.data["host"] = "-option"

        with self.assertRaises(ValueError):
            helper.validate(self.data)

    def test_invalid_share(self):
        self.data["share"] = "home,exec"

        with self.assertRaises(ValueError):
            helper.validate(self.data)

    def test_credential_injection(self):
        self.data["password"] = "abc\nusername=root"

        with self.assertRaises(ValueError):
            helper.validate(self.data)

    def test_mount_field(self):
        self.assertEqual(
            helper.decode_mount_field(
                r"//nas.local/My\040Files"
            ),
            "//nas.local/My Files"
        )


if __name__ == "__main__":
    unittest.main()
