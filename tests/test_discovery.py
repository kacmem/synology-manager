import unittest

import discovery


class DiscoveryTests(unittest.TestCase):

    def test_hosts(self):
        self.assertTrue(
            discovery.valid_host("192.0.2.10")
        )
        self.assertTrue(
            discovery.valid_host(
                "nas_archive.local"
            )
        )
        self.assertFalse(
            discovery.valid_host("-option")
        )

    def test_shares(self):
        output = (
            "Disk|home|Home directory\n"
            "Disk|video|Video files\n"
            "IPC|IPC$|IPC Service\n"
        )

        self.assertEqual(
            discovery.parse_shares(output),
            ["home", "video"]
        )

    def test_share_validation(self):
        self.assertTrue(
            discovery.valid_share("0")
        )
        self.assertTrue(
            discovery.valid_share("Видео")
        )
        self.assertFalse(
            discovery.valid_share("../other")
        )

    def test_avahi(self):
        output = (
            "=;eth0;IPv4;ARCHIVE;_smb._tcp;"
            "local;nas_archive.local;"
            "192.0.2.10;445;\n"
        )

        self.assertEqual(
            discovery.parse_avahi(output),
            [{
                "host": "nas_archive.local",
                "address": "192.0.2.10"
            }]
        )


if __name__ == "__main__":
    unittest.main()
