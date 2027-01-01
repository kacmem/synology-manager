import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import power
from test_manager_settings import app


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'power-state.json'
        patcher = patch.object(power, 'STATE_FILE', self.path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_first_start(self):
        self.assertEqual(power.load_state(), {})

    def test_round_trip_and_permissions(self):
        state = {'nas.local': 'waiting', 'other.local': 'offline'}
        power.save_state(state)
        self.assertEqual(power.load_state(), state)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_corruption_is_not_reset(self):
        for content in ('{', '[]', '{"nas.local": "unknown"}',
                        '{"nas.local": null}', '{"nas.local": []}',
                        '{"NAS.local": "waiting"}',
                        '{"nas.local":"waiting","nas.local":"offline"}'):
            with self.subTest(content=content):
                self.path.write_text(content)
                with self.assertRaises(ValueError):
                    power.load_state()
                self.assertEqual(self.path.read_text(), content)

    def test_unreadable_not_treated_as_empty(self):
        with patch.object(Path, 'read_text', side_effect=PermissionError('denied')):
            with self.assertRaises(ValueError):
                power.load_state()

    def test_invalid_encoding(self):
        self.path.write_bytes(b'\xff')
        with self.assertRaises(ValueError):
            power.load_state()
        self.assertEqual(self.path.read_bytes(), b'\xff')

    def test_write_failure_preserves_previous_state(self):
        state = {'nas.local': 'waiting'}
        power.save_state(state)
        for operation in ('fsync', 'replace'):
            with self.subTest(operation=operation), patch('power.os.' + operation, side_effect=OSError('disk failure')):
                with self.assertRaises(OSError):
                    power.save_state({})
            self.assertEqual(power.load_state(), state)
            self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_save_preserves_state(self):
        power.save_state({'nas.local': 'waiting'})
        with self.assertRaises(ValueError):
            power.save_state({'nas.local': 'unexpected'})
        self.assertEqual(power.load_state(), {'nas.local': 'waiting'})


@unittest.skipIf(app is None, 'GTK bindings unavailable')
class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.device = dict(name='ARCHIVE', host='nas.local', share='home', user='testuser')
        self.manager = SimpleNamespace(
            power_state={'nas.local': 'waiting'}, power_error=None,
            power_checks={}, power_busy=set(), busy=set(), suspended={'ARCHIVE'},
            status={'ARCHIVE': True}, retry_after={}, failures={}, auto_blocked=set(),
            log=Mock(), message=Mock(), refresh=Mock(), refresh_table=Mock(),
            related_devices=lambda _: [self.device], selected=lambda: self.device,
        )
        self.manager.commit_power_state = lambda proposed, interactive=False: app.Manager.commit_power_state(self.manager, proposed, interactive)

    def test_failed_resume_keeps_block_and_no_popup_loop(self):
        self.manager.power_state = {'nas.local': 'offline'}
        with patch.object(power, 'save_state', side_effect=OSError('disk full')):
            for _ in range(3):
                app.Manager.check_power_state(self.manager, self.device)
        self.assertEqual(self.manager.power_state, {'nas.local': 'offline'})
        self.assertIn('ARCHIVE', self.manager.suspended)
        self.manager.log.assert_called_once()
        self.manager.message.assert_not_called()

    def test_resume_after_storage_recovers(self):
        self.manager.power_state = {'nas.local': 'offline'}
        with patch.object(power, 'save_state', side_effect=[OSError('disk full'), None]):
            app.Manager.check_power_state(self.manager, self.device)
            app.Manager.check_power_state(self.manager, self.device)
        self.assertEqual(self.manager.power_state, {})
        self.assertNotIn('ARCHIVE', self.manager.suspended)
        self.assertIsNone(self.manager.power_error)

    def test_failed_offline_transition_keeps_waiting(self):
        self.manager.status['ARCHIVE'] = False
        self.manager.power_checks['nas.local'] = 2
        with patch.object(power, 'save_state', side_effect=OSError('disk full')):
            app.Manager.check_power_state(self.manager, self.device)
        self.assertEqual(self.manager.power_state, {'nas.local': 'waiting'})

    def test_disconnect_not_started_when_block_cannot_be_saved(self):
        self.manager.power_state = {}
        dialog = Mock()
        dialog.run.return_value = app.Gtk.ResponseType.YES
        with patch.object(app.Gtk, 'MessageDialog', return_value=dialog), patch.object(power, 'save_state', side_effect=OSError('disk full')), patch.object(app.threading, 'Thread') as thread:
            app.Manager.prepare_shutdown(self.manager)
        thread.assert_not_called()
        self.assertEqual(self.manager.power_state, {})
        self.assertEqual(self.manager.busy, set())
        self.manager.message.assert_called_once()

    def test_manual_mount_success_with_failed_unblock_is_reported(self):
        self.manager.busy.add('ARCHIVE')
        with patch.object(power, 'save_state', side_effect=OSError('disk full')):
            app.Manager.operation_finished(self.manager, self.device, 'mount', True, '')
        self.assertEqual(self.manager.power_state, {'nas.local': 'waiting'})
        self.assertNotIn('ARCHIVE', self.manager.busy)
        self.manager.message.assert_called_once()
        self.manager.log.assert_any_call('ARCHIVE: ' + app.tr('подключён'))
        self.manager.refresh.assert_called_once()
