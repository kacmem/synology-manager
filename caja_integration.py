from i18n import tr
import os
import json
import tempfile

from gi.repository import Gio, GLib

from pathlib import Path


CONFIG_HOME = Path(
    os.environ.get(
        "XDG_CONFIG_HOME",
        str(Path.home() / ".config")
    )
)

BOOKMARKS = (
    CONFIG_HOME / "gtk-3.0" / "bookmarks"
)

MANAGED_FILE = (
    Path.home()
    / ".config"
    / "synology-manager"
    / "managed-bookmarks.json"
)


def read_bookmarks():
    try:
        return BOOKMARKS.read_text(
            encoding="utf-8"
        ).splitlines()

    except FileNotFoundError:
        legacy = Path.home() / ".gtk-bookmarks"

        if legacy.exists():
            return legacy.read_text(
                encoding="utf-8"
            ).splitlines()

        return []


def read_managed():
    try:
        data = json.loads(
            MANAGED_FILE.read_text()
        )

        if isinstance(data, list):
            return set(
                item for item in data
                if isinstance(item, str)
            )

    except (OSError, ValueError):
        pass

    return set()


def atomic_write(path, content):
    path = path.resolve()

    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    fd, temporary = tempfile.mkstemp(
        prefix=".synology-manager-",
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


def bookmark_line(name):
    path = Path("/mnt/nas") / name

    return path.as_uri() + " " + name


def sync_once(names):
    desired = {
        bookmark_line(name)
        for name in names
    }

    try:
        _, raw, etag = Gio.File.new_for_path(str(BOOKMARKS)).load_contents(None)
        existing = raw.decode("utf-8").splitlines()
    except GLib.Error as exc:
        if not exc.matches(Gio.io_error_quark(), Gio.IOErrorEnum.NOT_FOUND):
            raise
        etag = None
        existing = read_bookmarks()
    managed = read_managed()

    # Удаляем только ранее созданные нами
    # закладки отключённых накопителей.

    result = [
        line for line in existing
        if line not in managed
        or line in desired
    ]

    new_managed = {
        line for line in result
        if line in managed
        and line in desired
    }

    existing_uris = {
        line.split(" ", 1)[0]
        for line in result
        if line.strip()
    }

    # Добавляем только отсутствующие закладки.
    # Пользовательские закладки не дублируем.

    for line in sorted(desired):
        uri = line.split(" ", 1)[0]

        if uri not in existing_uris:
            result.append(line)
            new_managed.add(line)
            existing_uris.add(uri)

    # Не перезаписываем файл без необходимости.

    if result != existing:
        content = ("\n".join(result) + "\n" if result else "").encode("utf-8")
        BOOKMARKS.parent.mkdir(parents=True, exist_ok=True)
        if etag is None:
            # Never overwrite a file another process created after our read.
            fd = os.open(BOOKMARKS, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
        else:
            Gio.File.new_for_path(str(BOOKMARKS)).replace_contents(
                content, etag, True, Gio.FileCreateFlags.NONE, None
            )

    if new_managed != managed:
        atomic_write(
            MANAGED_FILE,
            json.dumps(
                sorted(new_managed),
                ensure_ascii=False,
                indent=2
            )
        )


def sync(names):
    for attempt in range(3):
        try:
            return sync_once(names)
        except FileExistsError:
            continue
        except GLib.Error as exc:
            if exc.matches(Gio.io_error_quark(), Gio.IOErrorEnum.WRONG_ETAG):
                continue
            raise
    raise RuntimeError(tr('Закладки изменяются другим приложением. Повтор при следующей проверке.'))
