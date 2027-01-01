import ast
import json
import string
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import i18n
import device_order
import disk_usage
import caja_integration as caja
from gi.repository import Gio, GLib


class LanguageTests(unittest.TestCase):
    def tearDown(self):
        i18n.activate('ru')

    def test_all_catalogs_cover_all_messages_and_placeholders(self):
        root = Path(__file__).resolve().parents[1]
        keys = set()
        for path in root.glob('*.py'):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'tr':
                    self.assertIsInstance(node.args[0], ast.Constant, str(path))
                    keys.add(node.args[0].value)
        formatter = string.Formatter()
        for language in i18n.LANGUAGES:
            i18n.activate(language)
            catalog = json.loads((root / 'locales' / (language + '.json')).read_text())
            self.assertFalse(keys - catalog.keys(), (language, keys - catalog.keys()))
            for key in keys:
                self.assertTrue(catalog[key])
                params = {field for _, field, _, _ in formatter.parse(key) if field}
                self.assertEqual(params, {field for _, field, _, _ in formatter.parse(catalog[key]) if field}, (language, key))
                catalog[key].format(**dict.fromkeys(params, 'TEST'))

    def test_language_setting_survives_reload_and_failed_write(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(i18n, 'SETTINGS', Path(directory) / 'language.json'):
            i18n.save_language('de')
            self.assertEqual(i18n.preference(), 'de')
            with patch('i18n.os.replace', side_effect=OSError('disk full')):
                with self.assertRaises(OSError):
                    i18n.save_language('en')
            self.assertEqual(i18n.preference(), 'de')
            self.assertEqual(len(list(Path(directory).iterdir())), 1)

    def test_all_languages_translate_ui(self):
        for language in i18n.LANGUAGES:
            i18n.activate(language)
            self.assertEqual(i18n.language, language)
            if language != 'ru':
                self.assertNotEqual(i18n.tr('Подключить'), 'Подключить')


class OrderTests(unittest.TestCase):
    def test_online_first_alphabetical_without_mutating_config(self):
        devices = [{'name': n} for n in ('Zulu', 'alpha', 'Beta', 'Offline', 'Unknown')]
        original = devices.copy()
        result = device_order.ordered(devices, {'Zulu': True, 'alpha': True, 'Beta': True, 'Offline': False})
        self.assertEqual([d['name'] for d in result], ['alpha', 'Beta', 'Zulu', 'Offline', 'Unknown'])
        self.assertEqual(devices, original)


class ProcessTests(unittest.TestCase):
    def tearDown(self):
        disk_usage._pending.clear()

    def test_timeout_does_not_wait_or_spawn_another_process(self):
        process = Mock()
        process.communicate.side_effect = subprocess.TimeoutExpired('df', 5)
        process.poll.return_value = None
        with patch.object(disk_usage.subprocess, 'Popen', return_value=process) as spawn:
            with self.assertRaises(subprocess.TimeoutExpired):
                disk_usage.get_usage('/mnt/nas/TEST')
            with self.assertRaises(TimeoutError):
                disk_usage.get_usage('/mnt/nas/TEST')
            self.assertEqual(spawn.call_count, 1)
            process.kill.assert_called_once()
            self.assertEqual(process.communicate.call_count, 1)
            process.wait.assert_not_called()

    def test_completed_previous_process_allows_new_request(self):
        previous = Mock()
        previous.poll.return_value = -9
        disk_usage._pending['/test'] = previous
        process = Mock(returncode=0)
        process.communicate.return_value = ('Size Used Avail\n1000 600 400\n', '')
        with patch.object(disk_usage.subprocess, 'Popen', return_value=process):
            self.assertEqual(disk_usage.get_usage('/test')['percent'], 60)
        self.assertEqual(disk_usage._pending, {})


class BookmarkConflictTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'bookmarks'
        self.path.write_text('file:///home/user Original\n')
        for name, value in [('BOOKMARKS', self.path), ('MANAGED_FILE', Path(self.temp.name) / 'managed.json')]:
            patcher = patch.object(caja, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_external_edit_between_read_and_write_is_merged(self):
        real = Gio.File.replace_contents
        first = True
        def conflict(file, content, etag, *args):
            nonlocal first
            if first:
                first = False
                self.path.write_text('file:///home/user Original\nfile:///home/user/Pictures My pictures\n')
                # Exercise real GIO stale-etag handling.
                stat = self.path.stat()
                import os
                os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1000000000))
            return real(file, content, etag, *args)
        with patch.object(Gio.File, 'replace_contents', conflict):
            caja.sync(['ARCHIVE'])
        self.assertIn('My pictures', self.path.read_text())
        self.assertIn('/mnt/nas/ARCHIVE', self.path.read_text())
        self.assertTrue(self.path.with_name('bookmarks~').exists())

    def test_repeated_conflict_does_not_claim_ownership(self):
        error = GLib.Error.new_literal(Gio.io_error_quark(), 'changed', Gio.IOErrorEnum.WRONG_ETAG)
        with patch.object(Gio.File, 'replace_contents', side_effect=error):
            with self.assertRaises(RuntimeError):
                caja.sync(['ARCHIVE'])
        self.assertEqual(self.path.read_text(), 'file:///home/user Original\n')
        self.assertFalse(caja.MANAGED_FILE.exists())


class SelectionTests(unittest.TestCase):
    def test_sort_preserves_selection_after_online_change(self):
        from test_manager_settings import app
        if app is None:
            self.skipTest('GTK bindings unavailable')
        from types import SimpleNamespace
        devices = [dict(name=name, host=name.lower()+'.local', share='home', user='test') for name in ('Zulu', 'Alpha')]
        store = app.Gtk.ListStore(str, str, str, str, str, int)
        store.append(['Zulu', '', '', '', '', -1])
        store.append(['Alpha', '', '', '', '', -1])
        manager = SimpleNamespace(
            selected=lambda: devices[0], devices=devices, status={'Alpha': True, 'Zulu': False},
            store=store, busy=set(), power_state={}, suspended=set(), auto_blocked=set(), usage={},
            tree=Mock(), footer=Mock(), update_buttons=Mock(), update_caja_bookmarks=Mock(), tray=None,
        )
        with patch.object(app, 'is_mounted', return_value=False), patch.object(app, 'mount_info', return_value=None):
            app.Manager.refresh_table(manager)
        self.assertEqual([row[0] for row in store], ['Alpha', 'Zulu'])
        iterator = manager.tree.get_selection().select_iter.call_args.args[0]
        self.assertEqual(store[iterator][0], 'Zulu')


class AuthorizationTests(unittest.TestCase):
    def test_package_helper_requires_dedicated_group(self):
        import helper
        from types import SimpleNamespace
        with patch.object(helper.pwd, 'getpwuid', return_value=SimpleNamespace(pw_name='person', pw_gid=1001)), patch.object(helper.grp, 'getgrnam', return_value=SimpleNamespace(gr_gid=250)):
            with patch.object(helper.os, 'getgrouplist', return_value=[1001]):
                self.assertFalse(helper.authorized(1001))
            with patch.object(helper.os, 'getgrouplist', return_value=[1001, 250]):
                self.assertTrue(helper.authorized(1001))
                self.assertFalse(helper.authorized(0))
                self.assertFalse(helper.authorized(65534))


class InitialLanguageTests(unittest.TestCase):
    def test_supported_system_languages_and_fallback(self):
        import os
        for locale, expected in [('ru_RU.UTF-8', 'ru'), ('en_US.UTF-8', 'en'),
                                 ('de_DE.UTF-8', 'de'), ('fr_FR.UTF-8', 'fr'),
                                 ('es_ES.UTF-8', 'es'), ('pt_PT.UTF-8', 'pt'),
                                 ('zh_CN.UTF-8', 'zh_CN'), ('C.UTF-8', 'en')]:
            with self.subTest(locale=locale), patch.dict(os.environ, {'LANG': locale}, clear=True):
                self.assertEqual(i18n.system_language(), expected)
