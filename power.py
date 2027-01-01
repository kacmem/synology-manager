from i18n import tr
import os
import json
import tempfile
import re

from pathlib import Path


STATE_FILE = (
    Path.home()
    / ".config/synology-manager/power-state.json"
)


def host_key(device):
    return device["host"].lower().rstrip(".")


def validate_state(state):
    if not isinstance(state, dict):
        raise ValueError(tr('Ожидался объект с блокировками NAS'))
    for host, value in state.items():
        if (
            not isinstance(host, str)
            or not re.fullmatch(r"[a-z0-9_][a-z0-9_.-]{0,252}", host)
            or host.endswith(".")
            or value not in ("waiting", "offline")
        ):
            raise ValueError(tr('Некорректная запись блокировки NAS'))
    return state


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(tr('Повторяющийся адрес NAS'))
        result[key] = value
    return result


def load_state():
    try:
        content = STATE_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        # No state has been saved yet on a first launch.
        return {}
    except (OSError, UnicodeError) as exc:
        raise ValueError(
            tr('Не удалось прочитать блокировки: {p0}. Автоподключение не запущено. Проверьте файл и права доступа.').format(p0=STATE_FILE)
        ) from exc
    try:
        return validate_state(json.loads(content, object_pairs_hook=unique_object))
    except ValueError as exc:
        raise ValueError(
            tr('Повреждён файл блокировок: {p0}. Автоподключение не запущено. Файл сохранён без изменений; требуется восстановление.').format(p0=STATE_FILE)
        ) from exc


def save_state(state):
    validate_state(state)
    STATE_FILE.parent.mkdir(
        parents=True, exist_ok=True
    )

    fd, temporary = tempfile.mkstemp(
        dir=STATE_FILE.parent
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(state, file, indent=2)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary, STATE_FILE)

    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def mark_offline(state, host):
    if host not in state:
        return False

    if state[host] == "waiting":
        state[host] = "offline"
        return True

    return False


def mark_online(state, host):
    if state.get(host) == "offline":
        del state[host]
        return True

    return False
