"""Controller checks without a display, NAS, Keyring calls or real user files."""
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

try:
    import gi
    for namespace, version in [('Gtk', '3.0'), ('Secret', '1'), ('AyatanaAppIndicator3', '0.1')]:
        gi.require_version(namespace, version)
except (ImportError, ValueError):
    app = None
else:
    previous_log = sys.modules.get('event_log')
    sys.modules['event_log'] = Mock()
    try:
        import app
    finally:
        if previous_log is None:
            del sys.modules['event_log']
        else:
            sys.modules['event_log'] = previous_log


@unittest.skipIf(app is None, 'GTK/Secret/Indicator bindings unavailable')
class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.device = dict(name='ARCHIVE', host='nas.local', share='home', user='testuser')
        self.manager = SimpleNamespace(
            devices=[self.device], message=Mock(), busy=set(),
            selected=lambda: self.device, status={}, suspended=set(),
            auto_blocked=set(), retry_after={}, failures={},
            refresh=Mock(), refresh_table=Mock(), log=Mock(),
        )
        self.manager.commit_devices = lambda devices: app.Manager.commit_devices(self.manager, devices)

    def test_failed_save_does_not_publish_changes(self):
        original = self.manager.devices
        with patch.object(app.config_store, 'save', side_effect=OSError('disk full')):
            self.assertFalse(self.manager.commit_devices([]))
        self.assertIs(self.manager.devices, original)
        self.manager.message.assert_called_once()

    def test_success_publishes_after_save(self):
        def save(path, proposed):
            self.assertEqual(self.manager.devices, [self.device])
            self.assertEqual(proposed, [])
        with patch.object(app.config_store, 'save', side_effect=save):
            self.assertTrue(self.manager.commit_devices([]))
        self.assertEqual(self.manager.devices, [])

    def test_edit_blocks_automount_during_dialog(self):
        updated = dict(self.device, name='NEW')
        def dialog(device):
            self.assertIn('ARCHIVE', self.manager.busy)
            return updated
        self.manager.device_dialog = dialog
        with patch.object(app, 'mount_info', return_value=None), patch.object(app.config_store, 'save'):
            app.Manager.edit_device(self.manager)
        self.assertEqual(self.manager.devices, [updated])
        self.assertNotIn('ARCHIVE', self.manager.busy)

    def test_edit_rechecks_mount_after_dialog(self):
        self.manager.device_dialog = lambda _: dict(self.device, name='NEW')
        with patch.object(app, 'mount_info', side_effect=[None, ('cifs', '//nas.local/home')]), patch.object(app.config_store, 'save') as save:
            app.Manager.edit_device(self.manager)
        save.assert_not_called()
        self.assertEqual(self.manager.devices, [self.device])

    def test_remove_blocks_automount_and_preserves_on_save_failure(self):
        dialog = Mock()
        def run():
            self.assertIn('ARCHIVE', self.manager.busy)
            return app.Gtk.ResponseType.YES
        dialog.run.side_effect = run
        with patch.object(app.Gtk, 'MessageDialog', return_value=dialog), patch.object(app, 'mount_info', return_value=None), patch.object(app.config_store, 'save', side_effect=OSError('disk full')):
            app.Manager.remove_device(self.manager)
        self.assertEqual(self.manager.devices, [self.device])
        self.assertNotIn('ARCHIVE', self.manager.busy)
        self.manager.log.assert_not_called()
