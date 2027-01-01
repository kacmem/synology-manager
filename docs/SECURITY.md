# Security model and known limitations

Synology Manager is a local desktop NAS client, not a backup system, multi-tenant storage
service or remote administration agent. Protect and back up important data independently.

## Privilege boundary

The GUI runs as a regular user. Polkit authorizes only the packaged root-owned helper,
only for a local active session, and only for members of the `synology-manager` group.
The helper also checks that the invoking UID belongs to that group and is not root,
a system-range UID or the nobody UID. It does not trust a GUI-supplied UID.

The helper accepts JSON through stdin and only mount/unmount actions. It validates
names and host/share parameters, restricts mount paths to `/mnt/nas`, uses argument
arrays instead of a shell and uses fixed command paths. It rejects foreign, nested
or stacked mounts detected at the target and checks directory/lock-file ownership.
Its Python interpreter uses isolated mode (`-I`); it does not import user UI code.

Older manually installed helpers and authorization rules are not owned by the DEB and
are not removed automatically. Review and retire obsolete manual installations separately.

Group members are trusted local users. They can request operations for any host/share
accepted by validation, not only devices in their personal JSON. Mount paths are shared
system paths; the group is not a per-user isolation mechanism. Do not grant this group
to untrusted accounts. Other root processes are outside this threat model.

## Credentials and data

Passwords are stored in Secret Service rather than devices.json. Mount passwords travel
through stdin and a temporary root-only credential file in a root-only runtime directory.
They are not included in command-line arguments. Normal completion removes the temporary
file; an abnormal helper termination may leave a root-only file until reboot.

The app does not intentionally log passwords or send analytics. Discovery and file access
contact network services; Open DSM explicitly launches a browser to the configured host.
SMB credentials are not sent to that browser. DSM currently uses HTTP port 5000 and honors
browser/server redirects; use appropriate NAS HTTPS settings for your network.
Mounts use `nosuid,nodev,noexec`. No force/lazy unmount is used. These controls do not make
an untrusted NAS safe or replace operating-system security updates.

## Concurrency and failures

- The helper uses per-target advisory locks. A lock FD is passed to the child command;
  behavior of the entire mount/mount.cifs chain after a killed parent still needs real tests.
- A timed-out disk-usage query cannot spawn another query for the same path until the
  previous process exits. Kernel I/O may remain uninterruptible despite SIGKILL.
- Quitting the GUI does not cancel a pending system operation. Never infer that a NAS
  is safe to power off merely because the application window disappeared.
- GIO etag checks and backups reduce bookmark conflicts. They are not a shared transaction
  with Caja, and cannot prevent every subsequent write by another application.
- Corrupt/unreadable automount-block state prevents monitoring from starting. A missing
  state file is treated as a first launch; external deletion and sudden power loss are
  not covered by a complete recovery guarantee.

## Reporting

This pre-release has not received an independent security audit. If the GitHub repository
provides **Report a vulnerability**, use that private channel. Otherwise email [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
without disclosing sensitive details publicly. Do not include passwords,
private device configurations, addresses, usernames or home-directory paths in public issues.
