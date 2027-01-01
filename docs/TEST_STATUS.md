# Test status — 1.0.0-rc2

This is a pre-release. The following results describe automated checks, not a claim
that all real-device or package lifecycle scenarios have passed.

## Passed

- 74 unittest cases, with no skips in the build environment.
- Python syntax compilation.
- Coverage of translated messages in all seven catalogs and matching format placeholders.
- Persistent language choice, write failure handling, supported system locales and fallback.
- Available-first alphabetical sorting and preservation of the selected row.
- Configuration and automount-block validation and failure handling.
- Bookmark conflict retry using real GIO stale-etag errors against temporary files.
- One pending disk-usage process per mount path, with no blocking wait after timeout/kill.
- Group-based helper authorization logic, using mocked system account/group lookups.
- DEB archive structure, root ownership metadata, file modes, Python, XML and desktop entry.
- Maintainer script run twice using harmless substitutes for group-management commands.
- Local Markdown links and publication-source checks for accidental personal files.

Privileged operations in unit tests are mocked. No tests write to a real NAS or access
actual saved credentials. Test usernames, hostnames and network addresses are synthetic.
The publisher should also verify downloaded asset checksums before installation.

## Still required before a stable release

- Real graphical layout and behavior in MATE, including every UI language and CJK fonts.
- Effective Polkit authorization for allowed and denied accounts in real login sessions.
- Real DEB install, upgrade, reinstall, remove and purge in a disposable supported system.
- NAS connectivity loss/recovery, busy resources, long-running use and different NAS models.
- Reproduction and diagnosis of the intermittent `Gdk-CRITICAL` warning.
- Review of translations by fluent speakers.

The build environment cannot open a desktop display. Full package lifecycle testing
was blocked by its file-ownership emulation restrictions; that is not a passed lifecycle
test. `tools/test_package_lifecycle.py` is provided for a compatible separate environment.

See [security limitations](SECURITY.md) for CIFS kernel waits, bookmark concurrency and
state-recovery limits. Do not mark this release as stable solely because unit tests pass.
