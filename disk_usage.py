from i18n import tr
import i18n
import subprocess
import math
import threading

_pending = {}
_pending_lock = threading.Lock()


def format_size(size):
    value = float(size)

    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return (
                f"{value:.1f}"
                .removesuffix(".0")
                .replace(".", "," if i18n.language in ("ru", "de", "fr", "es", "pt") else ".")
                + " " + unit
            )

        value /= 1024


def get_usage(path):
    # Keep a timed-out process until it really exits. SIGKILL cannot interrupt
    # every kernel I/O wait, and communicate() after kill could hang as well.
    with _pending_lock:
        previous = _pending.get(path)
        if previous is not None:
            if previous.poll() is None:
                raise TimeoutError(tr('Предыдущий запрос объёма ещё выполняется'))
            previous.communicate()
            del _pending[path]
        process = subprocess.Popen(
            ["/usr/bin/df", "-B1", "--output=size,used,avail", "--", path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            stdin=subprocess.DEVNULL,
        )
        _pending[path] = process
    try:
        output, error = process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        raise
    with _pending_lock:
        _pending.pop(path, None)
    if process.returncode:
        raise RuntimeError(error.strip())

    lines = output.strip().splitlines()

    total, used, free = map(
        int, lines[-1].split()
    )

    usable = used + free

    percent = (
        math.ceil(used * 100 / usable)
        if usable > 0 else 0
    )

    return {
        "total": format_size(total),
        "used": format_size(used),
        "free": format_size(free),
        "percent": max(0, min(100, percent))
    }
