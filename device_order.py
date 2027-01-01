"""Ordering is independent of translated status labels and mount state."""


def ordered(devices, status):
    return sorted(devices, key=lambda d: (
        status.get(d['name']) is not True, d['name'].casefold(), d['name']
    ))
