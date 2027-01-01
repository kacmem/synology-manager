import gi

gi.require_version("Secret", "1")

from gi.repository import Secret

SCHEMA = Secret.Schema.new(
    "local.synology-manager.credentials",
    Secret.SchemaFlags.NONE,
    {
        "host": Secret.SchemaAttributeType.STRING,
        "share": Secret.SchemaAttributeType.STRING,
        "user": Secret.SchemaAttributeType.STRING
    }
)


def attributes(device):
    return {
        "host": device["host"],
        "share": device["share"],
        "user": device["user"]
    }


def lookup(device):
    return Secret.password_lookup_sync(
        SCHEMA,
        attributes(device),
        None
    )


def store(device, password):
    return Secret.password_store_sync(
        SCHEMA,
        attributes(device),
        Secret.COLLECTION_DEFAULT,
        "Synology Manager: " + device["name"],
        password,
        None
    )


def clear(device):
    return Secret.password_clear_sync(
        SCHEMA,
        attributes(device),
        None
    )
