#!/usr/bin/python3
"""Inspect a built DEB without installing it or changing file ownership."""
import io
import os
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

artifact = Path(sys.argv[1]).resolve()

def files(option):
    data = subprocess.check_output(['dpkg-deb', option, str(artifact)])
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as archive:
        result = {}
        for member in archive.getmembers():
            assert member.uid == 0 and member.gid == 0, member.name
            assert '..' not in Path(member.name).parts and not member.name.startswith('/')
            if member.isfile():
                result[member.name.removeprefix('./')] = (archive.extractfile(member).read(), member.mode)
            else:
                assert member.isdir(), member.name
        return result

payload = files('--fsys-tarfile')
control = files('--ctrl-tarfile')
assert not any(name.startswith(('home/', 'root/', 'usr/local/')) for name in payload)
assert len([name for name in payload if '/locales/' in name]) == 7
helper, mode = payload['usr/libexec/synology-manager-helper']
assert mode == 0o755 and b'ALLOWED_UID' not in helper
assert helper.startswith(b'#!/usr/bin/python3 -I\n')
for name, (content, mode) in payload.items():
    if name.endswith('.py') or name.endswith('/synology-manager-helper'):
        compile(content, name, 'exec')
    assert not mode & 0o022, name
ET.fromstring(payload['usr/share/polkit-1/actions/local.synology-manager.package.policy'][0])
assert control['conffiles'][0].strip() == b'/etc/polkit-1/rules.d/50-synology-manager-package.rules'
# Exercise postinst twice with harmless group-command stubs.
with tempfile.TemporaryDirectory(prefix='package-content-test-') as directory:
    root = Path(directory)
    script = root / 'postinst'
    script.write_bytes(control['postinst'][0])
    subprocess.run(['/bin/sh', '-n', str(script)], check=True)
    mark = root / 'group-created'
    (root / 'getent').write_text('#!/bin/sh\ntest -e "$TEST_GROUP_MARK"\n')
    (root / 'addgroup').write_text('#!/bin/sh\ntest "$*" = "--system synology-manager"\nprintf created > "$TEST_GROUP_MARK"\n')
    for name in ('getent', 'addgroup'):
        (root / name).chmod(0o755)
    env = dict(os.environ, PATH=str(root)+':/usr/bin:/bin', TEST_GROUP_MARK=str(mark))
    for _ in range(2):
        subprocess.run(['/bin/sh', str(script), 'configure'], env=env, check=True)
    assert mark.read_text() == 'created'
    desktop = root / 'synology-manager.desktop'
    desktop.write_bytes(payload['usr/share/applications/synology-manager.desktop'][0])
    subprocess.run(['desktop-file-validate', str(desktop)], check=True)
print('DEB structure, modes, ownership, Python, XML, desktop and postinst stub checks: OK')
print('Real installation, upgrade/removal, group membership and Polkit: NOT tested here')
