import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import autostart


class AutostartTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = patch.dict(os.environ, {
            'XDG_CONFIG_HOME': str(self.root / 'user'),
            'XDG_CONFIG_DIRS': str(self.root / 'system'),
            'XDG_CURRENT_DESKTOP': 'MATE',
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.path = self.root / 'user/autostart' / autostart.FILENAME

    def write(self, extra='', system=False):
        path = self.root / 'system/autostart' / autostart.FILENAME if system else self.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('[Desktop Entry]\nType=Application\nExec=/usr/bin/true\n' + extra)

    def test_missing_entry(self):
        self.assertFalse(autostart.autostart_enabled())

    def test_enable_without_launcher_and_idempotence(self):
        autostart.set_autostart(True)
        first = self.path.read_bytes()
        autostart.set_autostart(True)
        self.assertEqual(first, self.path.read_bytes())
        self.assertTrue(autostart.autostart_enabled())
        self.assertEqual(first.count(b'--background'), 1)

    def test_disabled_keys(self):
        for key in ('Hidden=true', 'X-MATE-Autostart-enabled=false',
                    'X-GNOME-Autostart-enabled=false', 'OnlyShowIn=GNOME;',
                    'NotShowIn=MATE;', 'TryExec=/does/not/exist'):
            with self.subTest(key=key):
                self.write(key + '\n')
                self.assertFalse(autostart.autostart_enabled())

    def test_mate_entry(self):
        self.write('OnlyShowIn=MATE;GNOME;\n')
        self.assertTrue(autostart.autostart_enabled())

    def test_user_disable_overrides_system(self):
        self.write(system=True)
        self.assertTrue(autostart.autostart_enabled())
        autostart.set_autostart(False)
        self.assertFalse(autostart.autostart_enabled())
        self.assertTrue(self.path.exists())

    def test_malformed(self):
        self.write('Hidden=maybe\n')
        self.assertFalse(autostart.autostart_enabled())
        self.path.write_text('not a desktop entry')
        self.assertFalse(autostart.autostart_enabled())

    def test_write_failure_preserves_entry(self):
        self.write()
        before = self.path.read_bytes()
        with patch('config_store.os.replace', side_effect=OSError('disk error')):
            with self.assertRaises(OSError):
                autostart.set_autostart(False)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_exec_round_trip_with_gio(self):
        # Real GLib launcher parsing, no application is launched.
        try:
            from gi.repository import Gio
        except ImportError:
            self.skipTest('Gio unavailable')
        for name in ('project space', 'данные', 'a"b', 'a$b', 'a`b', 'a\\b', '100%'):
            with self.subTest(name=name):
                app = self.root / name / 'app.py'
                with patch.object(autostart, 'APP', app):
                    autostart.set_autostart(True)
                info = Gio.DesktopAppInfo.new_from_filename(str(self.path))
                self.assertIsNotNone(info)
                # get_commandline leaves field codes unexpanded. Use GLib's
                # command-line parser to verify quoting independently.
                from gi.repository import GLib
                ok, args = GLib.shell_parse_argv(info.get_commandline())
                self.assertTrue(ok)
                self.assertEqual(args, ['/usr/bin/python3', str(app).replace('%', '%%'), '--background'])

    def test_desktop_validation(self):
        import shutil
        if not shutil.which('desktop-file-validate'):
            self.skipTest('desktop-file-validate unavailable')
        autostart.set_autostart(True)
        subprocess.run(['desktop-file-validate', str(self.path)], check=True, capture_output=True)

    def test_reject_newline_in_path(self):
        with patch.object(autostart, 'APP', Path('/tmp/bad\npath/app.py')):
            with self.assertRaises(ValueError):
                autostart.set_autostart(True)
