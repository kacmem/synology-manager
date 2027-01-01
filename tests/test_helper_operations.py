"""Exercise privileged orchestration without privileges or real mount calls."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, mock_open

import helper


def mount_line(target, fs='cifs', source='//nas.local/home', mid=42):
    return f'{mid} 1 0:1 / {target} rw - {fs} {source} rw\n'


class MountTableTests(unittest.TestCase):
    def test_normal_and_escaped_source(self):
        with patch('builtins.open', mock_open(read_data=mount_line('/mnt/nas/ARCHIVE', source=r'//nas.local/My\040Files'))):
            self.assertEqual(helper.mounted('/mnt/nas/ARCHIVE'), ('cifs', '//nas.local/My Files'))

    def test_nested_and_stacked_rejected(self):
        for text in (mount_line('/mnt/nas/ARCHIVE/child'),
                     mount_line('/mnt/nas/ARCHIVE') + mount_line('/mnt/nas/ARCHIVE', fs='tmpfs', mid=43)):
            with self.subTest(text=text), patch('builtins.open', mock_open(read_data=text)):
                with self.assertRaises(RuntimeError):
                    helper.mounted('/mnt/nas/ARCHIVE')

    def test_sibling_not_nested(self):
        with patch('builtins.open', mock_open(read_data=mount_line('/mnt/nas/ARCHIVE2'))):
            self.assertIsNone(helper.mounted('/mnt/nas/ARCHIVE'))

    def test_symlink_directory_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'real').mkdir()
            (root / 'link').symlink_to(root / 'real', target_is_directory=True)
            with self.assertRaises(RuntimeError):
                helper.safe_directory(root / 'link')


class HelperOperationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.base = root / 'nas'
        self.runtime = root / 'run'
        self.base.mkdir()
        self.runtime.mkdir(mode=0o700)
        self.data = dict(action='mount', name='ARCHIVE', host='nas.local', share='home', user='testuser', password='private-test-secret')
        self.current = None
        self.commands = []
        def directory(path):
            if path in (self.base, self.runtime, self.base / 'ARCHIVE'):
                path.mkdir(exist_ok=True)
        # Only the privileged boundaries are mocked; credentials and lock IO
        # use real temporary files with actual permissions and cleanup.
        patches = [patch.object(helper, 'authorized', return_value=True), patch.object(helper, 'BASE', self.base), patch.object(helper, 'RUNTIME', self.runtime),
                   patch.object(helper, 'safe_directory', side_effect=directory),
                   patch.object(helper.os, 'geteuid', return_value=0),
                   patch.object(helper.pwd, 'getpwuid', return_value=SimpleNamespace(pw_gid=1000)),
                   patch.object(helper.os, 'fstat', side_effect=lambda fd: SimpleNamespace(
                       st_mode=os.stat(self.runtime / 'ARCHIVE.lock').st_mode, st_uid=0, st_nlink=1)),
                   patch.dict(os.environ, {'PKEXEC_UID': '1000'}),
                   patch.object(helper.sys, 'argv', ['helper']),
                   patch.object(helper, 'mounted', side_effect=lambda _: self.current),
                   patch.object(helper.subprocess, 'run', side_effect=self.run_command)]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def run_command(self, command, **kwargs):
        self.commands.append(command)
        self.assertNotIn(self.data['password'], ' '.join(command))
        self.assertNotIn('-f', command)
        self.assertNotIn('-l', command)
        if command[0].endswith('/mount'):
            credentials = list(self.runtime.glob('credentials-*'))
            self.assertEqual(len(credentials), 1)
            self.assertEqual(credentials[0].stat().st_mode & 0o777, 0o600)
            self.assertIn('password=' + self.data['password'], credentials[0].read_text())
            self.assertIn('nosuid,nodev,noexec', command[4])
            self.current = ('cifs', '//nas.local/home')
        else:
            self.current = None

    def call(self):
        with patch.object(helper.sys, 'stdin', io.StringIO(json.dumps(self.data))):
            helper.main()

    def test_mount_and_cleanup(self):
        self.call()
        self.assertEqual(len(self.commands), 1)
        self.assertEqual(list(self.runtime.glob('credentials-*')), [])
        self.assertEqual((self.base / 'ARCHIVE').stat().st_mode & 0o777, 0o555)

    def test_mount_failure_cleans_secret(self):
        with patch.object(helper.subprocess, 'run', side_effect=RuntimeError('failed')):
            with self.assertRaises(RuntimeError):
                self.call()
        self.assertEqual(list(self.runtime.glob('credentials-*')), [])

    def test_noop_is_idempotent(self):
        self.current = ('cifs', '//nas.local/home')
        self.call()
        self.assertEqual(self.commands, [])

    def test_foreign_mount_not_touched(self):
        self.current = ('ext4', '/dev/example')
        with self.assertRaises(RuntimeError):
            self.call()
        self.assertEqual(self.commands, [])

    def test_unmount_and_postcondition(self):
        self.current = ('cifs', '//nas.local/home')
        self.data['action'] = 'unmount'
        self.call()
        self.assertEqual(self.commands, [['/usr/bin/umount', '--', str(self.base / 'ARCHIVE')]])

    def test_false_success_rejected(self):
        with patch.object(helper.subprocess, 'run', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'не подтверждено'):
                self.call()
        self.assertEqual(list(self.runtime.glob('credentials-*')), [])
