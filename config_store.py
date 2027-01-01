from i18n import tr
import os
import re
import json
import tempfile

from pathlib import Path


def validate(devices):
    if not isinstance(devices, list):
        raise ValueError(
            tr('Некорректный формат конфигурации')
        )

    names = set()

    for device in devices:
        if not isinstance(device, dict):
            raise ValueError(
                tr('Некорректная запись NAS')
            )

        for key in ("name", "host", "share", "user"):
            if not isinstance(device.get(key), str):
                raise ValueError(
                    tr('Отсутствует параметр: ') + key
                )

            if not device[key]:
                raise ValueError(
                    tr('Пустой параметр: ') + key
                )

            if len(device[key]) > 253:
                raise ValueError(tr('Слишком длинный параметр: ') + key)

            if any(
                ord(c) < 32 or ord(c) == 127
                for c in device[key]
            ):
                raise ValueError(
                    tr('Недопустимые символы: ') + key
                )

        name = device["name"]

        if not re.fullmatch(
            r"[A-Za-z0-9_-]{1,64}", name
        ):
            raise ValueError(
                tr('Некорректное название NAS')
            )

        if name.casefold() in names:
            raise ValueError(
                tr('Повторяющееся название NAS')
            )

        names.add(name.casefold())

        if not re.fullmatch(
            r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,252}",
            device["host"]
        ):
            raise ValueError(
                tr('Некорректный адрес NAS')
            )

        if (
            device["share"] in (".", "..")
            or any(
                c in device["share"]
                for c in "/\\,"
            )
        ):
            raise ValueError(
                tr('Некорректная общая папка')
            )

        if not isinstance(
            device.get("auto_mount", True),
            bool
        ):
            raise ValueError(
                tr('Некорректная настройка автоподключения')
            )

        if "password" in device:
            raise ValueError(
                tr('Пароль не должен храниться в JSON')
            )

    return devices


def load(path):
    return validate(
        json.loads(
            path.read_text(encoding="utf-8")
        )
    )


def atomic_write(path, content):
    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    fd, temporary = tempfile.mkstemp(
        prefix=".config-",
        dir=path.parent
    )

    try:
        with os.fdopen(
            fd, "w", encoding="utf-8"
        ) as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary, path)

    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def save(path, devices):
    validate(devices)

    content = json.dumps(
        devices,
        ensure_ascii=False,
        indent=2
    )

    if path.exists():
        previous = path.read_text(
            encoding="utf-8"
        )

        validate(json.loads(previous))

        if previous == content:
            return

        atomic_write(
            path.with_suffix(".json.bak"),
            previous
        )

    atomic_write(path, content)
