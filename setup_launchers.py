#!/usr/bin/python3
"""Explicit per-user migration; never executed by package maintainer scripts."""
import os
import shutil
import time
from pathlib import Path
import autostart
from config_store import atomic_write


def main():
    if os.geteuid() == 0:
        raise SystemExit('Run this command as your normal desktop user, without sudo.')
    data = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
    if not data.is_absolute():
        data = Path.home() / '.local/share'
    launcher = data / 'applications/synology-manager.desktop'
    auto = autostart.config_home() / 'autostart' / autostart.FILENAME
    enabled = autostart.autostart_enabled()
    backup = Path.home() / '.config/synology-manager/backups' / ('launchers-' + str(time.time_ns()))
    backup.mkdir(parents=True, mode=0o700)
    for source in (launcher, auto):
        if source.exists():
            target = backup / (('auto-' if source == auto else 'menu-') + source.name)
            shutil.copy2(source, target)
    template = Path('/usr/share/applications/synology-manager.desktop')
    atomic_write(launcher, template.read_text())
    # Keep the user's previous choice and point any enabled entry at this install.
    autostart.set_autostart(enabled)
    print('Launchers updated. Autostart:', enabled)
    print('Backup:', backup)


if __name__ == '__main__':
    main()
