from i18n import tr
import os
import re
import subprocess
import tempfile


def valid_host(host):
    return bool(
        re.fullmatch(
            r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,252}",
            host
        )
    )


def valid_share(share):
    return (
        bool(share)
        and share not in (".", "..")
        and not any(
            c in share for c in "/\\,\n\r\0"
        )
    )


def parse_avahi(output):
    devices = {}

    for line in output.splitlines():
        fields = line.split(";")

        if len(fields) < 9:
            continue

        if fields[0] != "=":
            continue

        if fields[2] != "IPv4":
            continue

        host = fields[6].rstrip(".")
        address = fields[7]
        port = fields[8]

        if port != "445":
            continue

        if valid_host(host):
            devices[host.lower()] = {
                "host": host,
                "address": address
            }

    return sorted(
        devices.values(),
        key=lambda item: item["host"].lower()
    )


def discover():
    result = subprocess.run(
        [
            "/usr/bin/avahi-browse",
            "-r", "-t", "-p",
            "_smb._tcp"
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=True
    )

    return parse_avahi(result.stdout)


def parse_shares(output):
    shares = []

    for line in output.splitlines():
        fields = line.split("|", 2)

        if len(fields) < 2:
            continue

        if fields[0] != "Disk":
            continue

        share = fields[1]

        if valid_share(share):
            shares.append(share)

    return sorted(
        set(shares),
        key=str.casefold
    )


def smb_command(host, user, password, arguments):
    if not valid_host(host):
        raise ValueError(tr('Некорректный адрес NAS'))

    if not user:
        raise ValueError(tr('Укажи пользователя'))

    if any(
        c in value
        for value in (user, password)
        for c in "\n\r\0"
    ):
        raise ValueError(
            tr('Недопустимые символы в учётных данных')
        )

    runtime = os.environ.get("XDG_RUNTIME_DIR")

    with tempfile.TemporaryDirectory(
        prefix="synology-manager-",
        dir=runtime
    ) as directory:

        authfile = os.path.join(
            directory, "credentials"
        )

        fd = os.open(
            authfile,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600
        )

        with os.fdopen(fd, "w") as file:
            file.write("username = " + user + "\n")
            file.write("password = " + password + "\n")

        result = subprocess.run(
            [
                "/usr/bin/smbclient",
                "-A", authfile,
                "--option=client min protocol=SMB2",
                "-t", "8",
                *arguments
            ],
            capture_output=True,
            text=True,
            timeout=20
        )

        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip()
                or result.stdout.strip()
                or tr('Ошибка подключения SMB')
            )

        return result.stdout


def list_shares(host, user, password):
    output = smb_command(
        host, user, password,
        ["-g", "-L", host]
    )

    return parse_shares(output)


def check_share(host, user, password, share):
    if not valid_share(share):
        raise ValueError(
            tr('Некорректное имя общей папки')
        )

    smb_command(
        host, user, password,
        ["//" + host + "/" + share, "-c", "quit"]
    )

    return True
