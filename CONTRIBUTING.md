# Contributing

Start with the [README](README.md) and [build instructions](docs/BUILDING.md).
Changes should preserve existing configuration and credentials and keep privileged
operations inside the helper boundary. Never test failure cases against important NAS data.

Before submitting a change:

1. Run syntax checks and the full unittest suite; report skipped tests.
2. Add regression tests for behavior changes and failures, without relying on personal NAS hosts.
3. Update all seven locale catalogs when introducing a translated UI message. Keep template
   fields unchanged. `🌐 Language` deliberately stays identical in every UI language.
4. Update documentation and disclose which real-system tests were not performed.
5. Check diffs and archives for credentials, home paths, local addresses and generated logs.

Use synthetic fixtures such as `nas.example` and documentation addresses such as
`192.0.2.10`, never a contributor's real NAS. Screenshots should use fictional data.
Translation corrections are welcome; preserve the meaning of mount state and power warnings.

Contributions are provided under GPL-3.0-only. Include attribution for third-party code
and make sure its license is compatible. No contributor agreement is required by this project.
