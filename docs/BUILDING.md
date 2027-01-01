# Building and developing

## Supported baseline

The project targets Linux Mint 22.1 MATE / Ubuntu 24.04. Use the distribution's
`/usr/bin/python3`: PyGObject and GI libraries usually come from system packages.
Running with an unrelated virtual environment may hide those dependencies.

For development and package checks:

```bash
sudo apt install python3 python3-gi gir1.2-gtk-3.0 \
  gir1.2-ayatanaappindicator3-0.1 gir1.2-secret-1 \
  cifs-utils smbclient avahi-utils pkexec polkitd caja \
  gnome-keyring desktop-file-utils fakeroot
```

This is a dependency list for the supported platform, not an instruction to reinstall
packages already present. A working desktop Secret Service is needed for real credentials.

## Tests

From the repository root:

```bash
/usr/bin/python3 -m compileall -q .
/usr/bin/python3 -m unittest discover -s tests -v
```

Tests use temporary files and mocked privileged boundaries. They do not require NAS
credentials or root and do not intentionally alter your own NAS configuration.
Some tests require GI bindings; inspect skipped tests instead of treating skips as coverage.

For development, install the package to provide the root-owned helper and Polkit policy,
authorize your normal user as described in the README, then run `python3 app.py` from
this checkout. All public builds use `/usr/libexec/synology-manager-helper`.
Never point the Polkit helper path at a user-writable checkout or run the GUI with sudo.
Close the packaged GUI before running a source version; both use the same application ID
and personal settings. Use a separate desktop user for destructive or failure tests.

## Build a DEB

The application is Python: building creates an installable package, not a native binary.
No root privileges or downloads are needed during the build itself.

The default public maintainer is `kacmem <dremov.p.v@gmail.com>`, approved for this
project. The package Homepage points to [the GitHub account](https://github.com/kacmem).

```bash
/usr/bin/python3 tools/build_deb.py
/usr/bin/python3 tools/check_package_contents.py \
  'dist/synology-manager_1.0.0~rc2_all.deb'
```

Build all release assets, source archive and checksums:

```bash
/usr/bin/python3 tools/make_release.py
```

For a fork, `--maintainer 'Name <email>'` overrides the public maintainer contact.
Update the Homepage constant for your fork as well.

The output is `Architecture: all`. System dependencies still determine which distributions
and architectures can run it. Version numbers are recorded in `app.py` and
`tools/build_deb.py`; update them together for a release.

`check_package_contents.py` inspects archive paths, ownership, modes, helper content,
Python syntax, XML and the desktop entry. It runs postinst twice with harmless substitutes
for group-management commands. It does not install the package.

## Package lifecycle tests

In a separate compatible test environment with fakeroot:

```bash
/usr/bin/python3 tools/test_package_lifecycle.py \
  'dist/synology-manager_1.0.0~rc2_all.deb'
```

This uses a temporary installation root and stub group-management commands. It needs
working fakeroot/chown emulation and is not supported by every sandbox. Do not remove
those safeguards to run it on your main installation. It does not replace testing a
real installation, group membership, login session, Polkit, upgrade, removal and purge
in a disposable VM with the required dependencies.

## Layout

| Location | Purpose |
| --- | --- |
| `app.py`, `tray.py`, `add_device.py` | GTK interface and controllers |
| `helper.py` | Isolated privileged mount/unmount boundary |
| `credentials.py` | GNOME Keyring / Secret Service integration |
| `power.py`, `config_store.py` | Persistent blocks and configuration validation |
| `caja_integration.py` | Bookmarks and conflict handling |
| `disk_usage.py`, `discovery.py` | Background disk queries and NAS discovery |
| `i18n.py`, `locales/` | UI language preferences and catalogs |
| `device_order.py` | Availability/name sorting |
| `packaging/debian/` | Package launchers, Polkit and maintainer script |
| `tests/` | Regression tests without real NAS writes |
| `tools/` | Build and verification commands |

The source tree contains no personal devices.json, credentials, runtime logs or former
private Git history. Test users, hosts and addresses are synthetic examples.
