# Synology Manager 1.0.0-rc2

**Pre-release for Linux Mint MATE.** Publish this release with GitHub's **Set as a pre-release** option.

Synology Manager connects NAS shared folders as ordinary filesystem paths under `/mnt/nas`.
It is designed for desktops where storage devices are switched on when needed: discover a NAS,
select a share, save credentials in Keyring and let the application reconnect when SMB becomes available.

Maintainer: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)

## Included

- CIFS mounts, availability monitoring, capacity display and safe disconnection.
- Automount blocks that survive restarting the application.
- Caja bookmarks, a tray icon, optional login autostart and Open DSM.
- Seven UI languages, selected through the invariant **🌐 Language** menu.
- Available NAS devices first, then unavailable devices, alphabetically within each group.
- Public source layout with generic fixtures and group-based authorization; no fixed personal UID.
- README documentation in English, Russian, German, French, Spanish, Portuguese and Simplified Chinese.
- GPL-3.0-only license, source archive and installable DEB.

## Assets

| File | Purpose |
| --- | --- |
| `synology-manager_1.0.0~rc2_all.deb` | Installable package; apt resolves system dependencies |
| `synology-manager-1.0.0-rc2-source.tar.gz` | Clean source, translations, documentation and build tools |
| `SHA256SUMS` | SHA-256 checksums of the release assets |

The source archive includes the code corresponding to the DEB. No compiled native application
is required: it is a Python/GTK program packaged as an architecture-independent DEB.

## Install

Quit any previously running manager. In the directory containing the downloaded package:

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

Log out of MATE and back in, then run `synology-manager`. Do not run the GUI with sudo.
Only authorize trusted local users. Existing manual-install users can run
`synology-manager-setup` without sudo to migrate their launchers with backups.
Settings and Keyring entries are preserved; the old source checkout is not deleted.

## Testing and limitations

See `docs/TEST_STATUS.md` for exact automated results. Automated checks do not replace
real package lifecycle, Polkit, network-loss, desktop-layout or long-running tests.
The intermittent `Gdk-CRITICAL` warning is still being investigated. CIFS kernel waits may
remain blocked despite timeouts. Bookmark conflict handling is not a shared transaction with Caja.
This is not yet a confirmed stable 1.0 release. See the README for operation and recovery details.

---

## Краткое описание на русском

Synology Manager подключает общие папки NAS как обычные пути Linux, автоматически
ожидает появления накопителей в сети и позволяет штатно отключать их перед выключением.
Включены Keyring, закладки Caja, трей, автозапуск, открытие DSM, семь языков интерфейса
и сортировка доступных устройств сверху. Меню **🌐 Language** узнаваемо на любом языке.

Подготовлены чистые исходники без персональной истории, README на семи языках и DEB.
Версия **1.0.0-rc2** предназначена для испытаний: реальная установка/удаление, длительная
работа и некоторые аварийные сценарии ещё требуют проверки. Лицензия — GPL-3.0-only.
