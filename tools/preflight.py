#!/usr/bin/python3
"""Read-only checks for a public package installation. No NAS connections."""
import grp
import hashlib
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import autostart


def check_system_file(path, source):
    try:
        for entry in [*reversed(path.parents), path]:
            info = entry.lstat()
            if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                return f'CHECK ownership, permissions or symlink: {entry}'
        if not stat.S_ISREG(path.lstat().st_mode):
            return f'CHECK file type: {path}'
        if hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
            return f'DIFFERS from source: {path}'
        if source.name == 'helper.py' and not os.access(path, os.X_OK):
            return f'NOT EXECUTABLE: {path}'
        return f'OK: {path}'
    except OSError as exc:
        return f'UNAVAILABLE: {path} ({exc.strerror})'


def main():
    print('Synology Manager: read-only installation checks')
    print('Desktop:', os.environ.get('XDG_CURRENT_DESKTOP', 'unknown'))
    print('Autostart enabled:', autostart.autostart_enabled())
    try:
        group = grp.getgrnam('synology-manager')
        print('Current process has NAS authorization group:', group.gr_gid in os.getgroups())
    except KeyError:
        print('Authorization group is not installed.')
    for destination, source in [
        ('/usr/libexec/synology-manager-helper', ROOT / 'helper.py'),
        ('/usr/share/polkit-1/actions/local.synology-manager.package.policy', ROOT / 'packaging/debian/local.synology-manager.package.policy'),
        ('/etc/polkit-1/rules.d/50-synology-manager-package.rules', ROOT / 'packaging/debian/50-synology-manager-package.rules'),
    ]:
        print(check_system_file(Path(destination), source))
    print('This does not test login, effective Polkit rules or real CIFS operations.')


if __name__ == '__main__':
    main()
