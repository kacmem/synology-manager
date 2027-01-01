"""XDG Autostart: no dependency on GTK or a separately installed launcher."""

import configparser
import os
import shutil
from pathlib import Path

from config_store import atomic_write
from i18n import tr


FILENAME = "synology-manager.desktop"
APP = Path(__file__).resolve().with_name("app.py")


def config_home():
    value = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    return value if value.is_absolute() else Path.home() / ".config"


def entry_path():
    user = config_home() / "autostart" / FILENAME
    if user.exists():
        return user
    for directory in os.environ.get("XDG_CONFIG_DIRS", "/etc/xdg").split(":"):
        base = Path(directory)
        candidate = base / "autostart" / FILENAME
        if base.is_absolute() and candidate.exists():
            return candidate
    return user


def autostart_enabled():
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        parser.read_string(entry_path().read_text(encoding="utf-8"))
        entry = parser["Desktop Entry"]
        if entry.get("Type") != "Application" or not entry.get("Exec", "").strip():
            return False
        if entry.getboolean("Hidden", fallback=False):
            return False
        if not entry.getboolean("X-MATE-Autostart-enabled", fallback=True):
            return False
        if not entry.getboolean("X-GNOME-Autostart-enabled", fallback=True):
            return False
        desktops = set(os.environ.get("XDG_CURRENT_DESKTOP", "MATE").split(":"))
        only = set(entry.get("OnlyShowIn", "").split(";")) - {""}
        excluded = set(entry.get("NotShowIn", "").split(";")) - {""}
        if (only and not only & desktops) or excluded & desktops:
            return False
        executable = entry.get("TryExec", "")
        if executable and not shutil.which(executable):
            return False
        return True
    except (OSError, UnicodeError, ValueError, KeyError, configparser.Error):
        return False


def quote_exec(value):
    """Escape both Desktop Entry string values and the Exec quoting layer."""
    value = str(value)
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(tr("Недопустимые символы в пути приложения"))
    escaped = "".join("\\" + char if char in '\\"`$' else char for char in value)
    return '"' + escaped.replace("\\", "\\\\").replace("%", "%%") + '"'


def desktop_entry(enabled=True):
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Synology Manager\n"
        "Comment=Synology NAS manager\n"
        "Exec=/usr/bin/python3 " + quote_exec(APP) + " --background\n"
        "TryExec=/usr/bin/python3\n"
        "Icon=network-server\n"
        "Terminal=false\n"
        "Hidden=" + ("false" if enabled else "true") + "\n"
    )


def set_autostart(enabled):
    # Hidden=true also overrides a system-wide entry of the same name.
    atomic_write(config_home() / "autostart" / FILENAME, desktop_entry(enabled))
