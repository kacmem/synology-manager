# Synology Manager

**A small desktop application that makes NAS shared folders easier to use on Linux Mint MATE.**

English · [Русский](docs/README.ru.md) · [Deutsch](docs/README.de.md) · [Français](docs/README.fr.md) · [Español](docs/README.es.md) · [Português](docs/README.pt.md) · [简体中文](docs/README.zh-CN.md)

**Version:** 1.0.0-rc2 — pre-release for testing. **License:** GPL-3.0-only.
Independent community project; not affiliated with or endorsed by Synology Inc.

![](./docs/img/en.png)

## What problem does it solve?

A file manager can open a NAS using an `smb://` address. However, some video editors,
media libraries and other desktop programs work more reliably with ordinary filesystem
paths. Synology Manager mounts a selected SMB shared folder through the Linux CIFS
filesystem, giving applications a path such as `/mnt/nas/ARCHIVE`.

It is intended for a desktop where NAS devices may be switched on only when needed.
An offline NAS is a normal state: the application keeps monitoring it and can connect
when its SMB service becomes available. It does not require all devices to be online
at login, modify `/etc/fstab`, or turn off your NAS.

## What it does

- Discover SMB servers on the local network or add a NAS by hostname/IP address.
- List shared folders, test access and optionally save credentials in GNOME Keyring.
- Automatically mount configured shares when the NAS becomes available.
- Show connection status, capacity, used/free space and usage percentage.
- List available NAS devices first, alphabetically within each group, without losing selection.
- Maintain Caja bookmarks for available, mounted shares while preserving unrelated bookmarks.
- Safely disconnect registered shares of the same hostname and pause automount.
- Run in the system tray, optionally start at login and open DSM in the default browser.
- Offer Russian, English, German, French, Spanish, Portuguese and Simplified Chinese UI.

## How it works

The GUI runs as your ordinary user. It checks SMB availability and reads passwords from
Keyring. A separate root-owned helper, authorized through Polkit, validates requests
and runs only mount/unmount operations under `/mnt/nas`. Passwords are not passed in
command-line arguments or saved in the device JSON. Mounts use `nosuid,nodev,noexec`.

Disconnect first saves an automount block, then attempts a normal unmount. A busy
share is **not** forcibly detached. The block survives restarting the application;
it clears after an observed offline/online cycle or a successful manual connection.
A network outage can resemble a power cycle, so this is not a power-management system.

## Requirements

The target platform is **Linux Mint 22.1 MATE / Ubuntu 24.04 base**, with Python 3,
GTK 3, PyGObject, Caja, Polkit, CIFS utilities, Samba client, Avahi, Ayatana AppIndicator
and a working Secret Service such as GNOME Keyring. The DEB declares its dependencies;
install it with `apt`, not by copying the helper yourself.

Other desktops/distributions are not yet validated. The package is `Architecture: all`
because its application code is Python, but it still needs compatible system packages.
For Chinese text, a font such as `fonts-noto-cjk` is recommended. SMB1 is not supported.

## Install

Download `synology-manager_1.0.0~rc2_all.deb` from this repository’s **Releases** page.
Open a terminal in the download folder and run as your normal desktop user:

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

**Log out of the desktop session and log in again.** Opening another terminal alone
is not enough to refresh all session group memberships. Then launch **Synology Manager**
from the applications menu, or run:

```bash
synology-manager
```

Only add trusted local users to the `synology-manager` group: members can request NAS
mount/unmount operations. The application itself must **never** be run with `sudo`.

If migrating from an older manual installation, quit the old application and run
`synology-manager-setup` **without sudo** before logging out. This explicitly replaces
user launchers with package launchers, backs up existing launchers and preserves the
previous autostart choice. It does not delete the old source checkout.

## First use and everyday operation

1. Click **Add**, discover your NAS or enter its address, and provide the SMB account.
2. Retrieve/select a shared folder. Test the connection, then add it. Save the password
   in Keyring if you want automatic connections. New installations start with an empty list.
3. Double-click a connected row to open it in Caja. Right-click for connection settings,
   automount/password options, removal from the list, copying the local path or **Open DSM**.
4. Before turning off a NAS, finish file transfers, close programs using it and choose
   **Disconnect**. Wait for **Ready to power off**. Check other computers using the NAS,
   then power it off yourself. The application cannot check other clients’ open files.

“Available” means the SMB service is reachable; an online but unmounted NAS stays in
the upper group. Capacity is shown in binary units such as GiB/TiB.
DSM opens `http://<configured-host>:5000/`; browser redirects are honored. Custom DSM
ports are not configurable yet. SMB credentials are never sent to the browser.

Closing the window hides it in the tray. **Quit** in the tray exits the application.
Enable login autostart in the tray menu if desired. Choose **🌐 Language** to select a
language by its native name, then quit and restart. On first use, the application tries
the system language, falling back to English. Existing logs and external diagnostics
keep the language in which they were produced.

## Update, uninstall and personal data

Quit the application before installing a newer DEB with `sudo apt install ./<new-file>.deb`.
Personal settings and passwords are preserved. Before uninstalling, disconnect shares
normally if needed, disable autostart and quit:

```bash
sudo apt remove synology-manager
```

Device settings and the language choice are in `~/.config/synology-manager/`, logs in
`~/.local/state/synology-manager/`, and passwords in GNOME Keyring. Removal, including
purge, does not delete this personal data or NAS files, and does not force-unmount shares.
Group membership is also retained; an administrator can revoke it separately:

```bash
sudo gpasswd -d "$USER" synology-manager
```

## Release status and limitations

This is a **release candidate**, not a production-readiness guarantee. Programmatic tests
cover translations, settings, sorting, selected-row preservation and error handling.
Real MATE UI, package lifecycle, network-loss and long-running tests remain necessary.

- Kernel CIFS I/O can stay blocked despite a timeout or SIGKILL. Quitting the GUI does
  not cancel a system mount operation. Do not power off the NAS until its result is known.
- Bookmark version checks and backups reduce conflicts; concurrent writes from Caja
  are not protected by a shared transaction.
- An intermittent `Gdk-CRITICAL` warning remains under investigation.
- A corrupt automount-block file stops monitoring rather than silently clearing blocks.
- Historical logs and diagnostics from external programs may not be translated.

See [security and limitations](docs/SECURITY.md), [building from source](docs/BUILDING.md),
[release notes](docs/RELEASE_NOTES.md) and [test status](docs/TEST_STATUS.md).

## Contributing and license

Bug reports should include the application version, distribution/desktop, steps to
reproduce and sanitized diagnostics. Remove passwords, usernames, private hostnames,
IP addresses and personal paths before posting logs. Translation improvements are welcome.
Do not post a sensitive security report in a public issue; see the security document.

Released under the **GNU General Public License version 3 only**. See [LICENSE](LICENSE).

## Maintainer

GitHub: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
