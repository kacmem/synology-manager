import unittest

import power


class PowerTests(unittest.TestCase):

    def test_host_key(self):
        self.assertEqual(
            power.host_key({
                "host": "NAS_ARCHIVE.local."
            }),
            "nas_archive.local"
        )

    def test_offline_transition(self):
        state = {"nas.local": "waiting"}

        self.assertTrue(
            power.mark_offline(state, "nas.local")
        )

        self.assertEqual(
            state["nas.local"], "offline"
        )

    def test_online_transition(self):
        state = {"nas.local": "offline"}

        self.assertTrue(
            power.mark_online(state, "nas.local")
        )

        self.assertNotIn("nas.local", state)

    def test_no_premature_resume(self):
        state = {"nas.local": "waiting"}

        self.assertFalse(
            power.mark_online(state, "nas.local")
        )

        self.assertEqual(
            state["nas.local"], "waiting"
        )


if __name__ == "__main__":
    unittest.main()
