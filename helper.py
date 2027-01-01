#!/usr/bin/python3 -I

import os
import sys
import json
import re
import stat
import pwd
import grp
import fcntl
import tempfile
import subprocess

from pathlib import Path


def authorized(uid):
    if uid < 1000 or uid == 65534:
        return False
    try:
        account = pwd.getpwuid(uid)
        group = grp.getgrnam("synology-manager")
        return group.gr_gid in os.getgrouplist(account.pw_name, account.pw_gid)
    except KeyError:
        return False


BASE = Path("/mnt/nas")

RUNTIME = Path("/run/synology-manager")


def decode_mount_field(value):
    return re.sub(
        r"\\([0-7]{3})",
        lambda match: chr(
            int(match.group(1), 8)
        ),
        value
    )


def mounted(path):
    matches = []
    with open("/proc/self/mountinfo") as file:
        for line in file:
            left, right = line.rstrip().split(
                " - ", 1
            )

            target = decode_mount_field(
                left.split()[4]
            )

            if target.startswith(str(path) + "/"):
                raise RuntimeError("Обнаружено вложенное монтирование")

            if target == str(path):
                fs, source, *_ = right.split()

                matches.append((
                    fs,
                    decode_mount_field(source)
                ))

    if len(matches) > 1:
        raise RuntimeError("Обнаружены наложенные монтирования")
    return matches[0] if matches else None


def safe_directory(path):
    path.mkdir(mode=0o755, exist_ok=True)

    info = path.lstat()

    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != 0
        or info.st_mode & 0o022
    ):
        raise RuntimeError(
            "Небезопасный каталог: " + str(path)
        )


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Некорректный запрос")

    if data.get("action") not in (
        "mount", "unmount"
    ):
        raise ValueError(
            "Недопустимая операция"
        )

    for key in ("name", "host", "share", "user"):
        value = data.get(key)

        if (
            not isinstance(value, str)
            or not value
            or len(value) > 253
            or any(
                ord(c) < 32 or ord(c) == 127
                for c in value
            )
        ):
            raise ValueError(
                "Некорректный параметр: " + key
            )

    name = data["name"]
    host = data["host"]
    share = data["share"]

    if not re.fullmatch(
        r"[A-Za-z0-9_-]{1,64}", name
    ):
        raise ValueError(
            "Недопустимое название NAS"
        )

    if not re.fullmatch(
        r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,252}",
        host
    ):
        raise ValueError(
            "Недопустимый адрес NAS"
        )

    if (
        share in (".", "..")
        or any(c in share for c in "/\\,")
    ):
        raise ValueError(
            "Недопустимая общая папка"
        )

    if data["action"] == "mount":
        password = data.get("password")

        if (
            not isinstance(password, str)
            or len(password) > 4096
            or any(
                c in password for c in "\n\r\0"
            )
        ):
            raise ValueError(
                "Некорректный пароль"
            )

    return BASE / name, f"//{host}/{share}"


def main():
    if os.geteuid() != 0:
        raise RuntimeError(
            "Требуются системные права"
        )

    if len(sys.argv) != 1:
        raise RuntimeError(
            "Аргументы запуска запрещены"
        )

    uid = int(os.environ["PKEXEC_UID"])

    if not authorized(uid):
        raise RuntimeError(
            "Неавторизованный пользователь"
        )

    gid = pwd.getpwuid(uid).pw_gid

    raw = sys.stdin.read(65537)

    if len(raw) > 65536:
        raise RuntimeError(
            "Превышен размер запроса"
        )

    data = json.loads(raw)

    path, source = validate(data)

    safe_directory(Path("/mnt"))
    safe_directory(BASE)
    safe_directory(Path("/run"))
    safe_directory(RUNTIME)

    RUNTIME.chmod(0o700)

    lock_path = RUNTIME / (
        data["name"] + ".lock"
    )

    fd = os.open(
        lock_path,
        os.O_CREAT
        | os.O_RDWR
        | os.O_NOFOLLOW,
        0o600
    )

    with os.fdopen(fd, "a") as lock:
        info = os.fstat(lock.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != 0
            or info.st_nlink != 1
            or info.st_mode & 0o077
        ):
            raise RuntimeError("Небезопасный файл блокировки")

        try:
            fcntl.flock(
                lock,
                fcntl.LOCK_EX
                | fcntl.LOCK_NB
            )

        except BlockingIOError:
            raise RuntimeError(
                "Операция уже выполняется"
            )

        current = mounted(path)

        if (
            current
            and current != ("cifs", source)
        ):
            raise RuntimeError(
                "Точка занята другой файловой системой"
            )

        if data["action"] == "mount":
            if current:
                return

            safe_directory(path)

            if any(path.iterdir()):
                raise RuntimeError(
                    "Каталог монтирования не пуст"
                )

            path.chmod(0o555)

            fd, authfile = tempfile.mkstemp(
                prefix="credentials-",
                dir=RUNTIME
            )

            try:
                with os.fdopen(fd, "w") as file:
                    file.write(
                        "username="
                        + data["user"] + "\n"
                    )

                    file.write(
                        "password="
                        + data["password"] + "\n"
                    )

                options = (
                    f"credentials={authfile},"
                    f"uid={uid},gid={gid},"
                    "iocharset=utf8,"
                    "nosuid,nodev,noexec"
                )

                subprocess.run(
                    [
                        "/usr/bin/mount",
                        "-t", "cifs",
                        "-o", options,
                        "--",
                        source,
                        str(path)
                    ],
                    check=True,
                    stdin=subprocess.DEVNULL,
                    pass_fds=(lock.fileno(),)
                )

                if mounted(path) != ("cifs", source):
                    raise RuntimeError("Монтирование не подтверждено")

            finally:
                os.unlink(authfile)

        else:
            if not current:
                return

            subprocess.run(
                [
                    "/usr/bin/umount",
                    "--",
                    str(path)
                ],
                check=True,
                stdin=subprocess.DEVNULL,
                    pass_fds=(lock.fileno(),)
            )

            if mounted(path) is not None:
                raise RuntimeError("Размонтирование не подтверждено")


if __name__ == "__main__":
    try:
        main()

    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
