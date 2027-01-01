#!/usr/bin/python3
"""DEB lifecycle test in a temporary root; group commands are harmless stubs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

artifact = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='synology-deb-test-') as directory:
    base = Path(directory)
    root = base / 'root'
    root.mkdir()
    stubs = base / 'bin'
    stubs.mkdir()
    for name, body in {
        'getent': '#!/bin/sh\nexit 1\n',
        'addgroup': '#!/bin/sh\nprintf "%s\\n" "$*" >> "$PACKAGE_TEST_LOG"\n',
    }.items():
        path = stubs / name
        path.write_text(body)
        path.chmod(0o755)
    state = root / 'home/test/.config/synology-manager/devices.json'
    state.parent.mkdir(parents=True)
    state.write_text('[{"sentinel":"must survive"}]')
    log = base / 'groups.log'
    env = dict(os.environ, PATH=str(stubs) + ':/usr/sbin:/usr/bin:/sbin:/bin', PACKAGE_TEST_LOG=str(log), TAR_OPTIONS='--no-same-owner')
    common = ['fakeroot', 'dpkg', '--root=' + str(root), '--force-script-chrootless', '--force-depends', '--log=' + str(base / 'dpkg.log')]
    for args in [['--install', str(artifact)], ['--install', str(artifact)], ['--remove', 'synology-manager'], ['--purge', 'synology-manager']]:
        result = subprocess.run(common + args, env=env, text=True, capture_output=True)
        if result.returncode:
            print(result.stdout, result.stderr)
            raise SystemExit(result.returncode)
        assert state.read_text() == '[{"sentinel":"must survive"}]'
        if args[0] == '--install':
            assert (root / 'usr/lib/synology-manager/app.py').exists()
            assert (root / 'usr/lib/synology-manager/locales/zh_CN.json').exists()
        print(args[0], 'OK; user settings unchanged')
    assert log.read_text().splitlines() == ['--system synology-manager'] * 2
    assert not (root / 'usr/libexec/synology-manager-helper').exists()
    assert not (root / 'etc/polkit-1/rules.d/50-synology-manager-package.rules').exists()
    print('Package lifecycle passed in isolated root; actual Polkit/mount behavior not tested.')
