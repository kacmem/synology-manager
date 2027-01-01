#!/usr/bin/python3
"""Build an all-architecture DEB without root or changes to the installed app."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.0.0~rc2'
DEFAULT_MAINTAINER = 'kacmem <dremov.p.v@gmail.com>'
HOMEPAGE = 'https://github.com/kacmem'
RUNTIME = ['app.py', 'add_device.py', 'autostart.py', 'caja_integration.py',
           'config_store.py', 'credentials.py', 'device_order.py', 'discovery.py',
           'disk_usage.py', 'event_log.py', 'i18n.py', 'power.py', 'tray.py', 'setup_launchers.py']


def build(output, maintainer=DEFAULT_MAINTAINER):
    if not re.fullmatch(r"[^\r\n<>]+ <[^\s<>@]+@[^\s<>@]+>", maintainer):
        raise ValueError("Use a public maintainer contact: Name <email>")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='deb-', dir=output) as directory:
        stage = Path(directory)
        def write(name, data, mode=0o644):
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data, encoding='utf-8')
            path.chmod(mode)
        for name in RUNTIME:
            write('usr/lib/synology-manager/' + name, (ROOT / name).read_text())
        for source in (ROOT / 'locales').glob('*.json'):
            write('usr/lib/synology-manager/locales/' + source.name, source.read_text())
        helper = (ROOT / 'helper.py').read_text()
        write('usr/libexec/synology-manager-helper', helper, 0o755)
        write('usr/bin/synology-manager', '#!/bin/sh\nexec /usr/bin/python3 /usr/lib/synology-manager/app.py "$@"\n', 0o755)
        write('usr/bin/synology-manager-setup', '#!/bin/sh\nexec /usr/bin/python3 /usr/lib/synology-manager/setup_launchers.py "$@"\n', 0o755)
        package = ROOT / 'packaging/debian'
        for destination, source in [
            ('usr/share/applications/synology-manager.desktop', 'synology-manager.desktop'),
            ('usr/share/polkit-1/actions/local.synology-manager.package.policy', 'local.synology-manager.package.policy'),
            ('etc/polkit-1/rules.d/50-synology-manager-package.rules', '50-synology-manager-package.rules'),
        ]:
            write(destination, (package / source).read_text())
        write('DEBIAN/postinst', (package / 'postinst').read_text(), 0o755)
        write('DEBIAN/conffiles', '/etc/polkit-1/rules.d/50-synology-manager-package.rules\n')
        write('DEBIAN/control', f'''Package: synology-manager
Version: {VERSION}
Architecture: all
Maintainer: {maintainer}
Homepage: {HOMEPAGE}
Section: net
Priority: optional
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-3.0, gir1.2-ayatanaappindicator3-0.1, gir1.2-secret-1, cifs-utils, smbclient, avahi-utils, pkexec, polkitd, caja, adduser
Recommends: gnome-keyring, fonts-noto-cjk
Description: Desktop CIFS manager for Linux Mint MATE
 NAS discovery, safe disconnection, Keyring credentials and Caja bookmarks.
 Includes Russian, English, German, French, Spanish, Portuguese and Chinese.
''')
        write('usr/share/doc/synology-manager/copyright', '''Synology Manager
Copyright 2026 Synology Manager contributors
License: GPL-3.0-only
This program is distributed under the GNU General Public License version 3.
See /usr/share/common-licenses/GPL-3 or the accompanying LICENSE file.
''')
        for source in [ROOT / 'LICENSE', ROOT / 'README.md', *(ROOT / 'docs').glob('*.md')]:
            destination = ('usr/share/doc/synology-manager/' +
                           ('docs/' if source.parent.name == 'docs' else '') + source.name)
            write(destination, source.read_text())
        for path in stage.rglob('*'):
            if path.is_dir():
                path.chmod(0o755)
        artifact = output / ('synology-manager_' + VERSION + '_all.deb')
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(stage), str(artifact)], check=True)
        return artifact


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--maintainer', default=DEFAULT_MAINTAINER, help='Public contact: Name <email>')
    options = parser.parse_args()
    print(build(options.output.resolve(), options.maintainer))
