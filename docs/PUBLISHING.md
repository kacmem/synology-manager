# GitHub publication checklist

This directory is a clean public source export. It contains no prior private Git history.
Do not copy an older checkout's `.git`, project-context notes, personal JSON files or logs
into this repository. The application has not been published automatically.

1. Use the GitHub account [kacmem](https://github.com/kacmem). The prepared repository
   name is `synology-manager`; the public contact is `dremov.p.v@gmail.com`.
2. Create an empty GitHub repository. Do not ask GitHub to generate another README or license.
3. Extract the source archive and enter its top-level directory. Review its contents, then
   initialize a **new** repository. Configure a public commit identity before committing:

   ```bash
   git init -b main
   git config user.name "kacmem"
   git config user.email "dremov.p.v@gmail.com"
   git add .
   git commit -m "Prepare Synology Manager 1.0.0-rc2"
   git remote add origin "https://github.com/kacmem/synology-manager.git"
   git push -u origin main
   ```

   The commands assume you have created an empty repository named `synology-manager`
   in that account. If you choose a different name, change the remote URL. No repository
   has been created by these preparations. The source archive has no `.git` directory;
   extract it rather than uploading it as the only repository source file.
4. Create tag `v1.0.0-rc2` on the reviewed source commit and a GitHub Release marked pre-release.
5. Paste `docs/RELEASE_NOTES.md` into the release description. Upload the DEB, corresponding
   source archive and `SHA256SUMS`. The README already explains download and installation
   and links to the confirmed maintainer account.
6. Review rendered language navigation, source files and downloadable assets. Verify hashes
   after downloading. Add public project contact details to GitHub's About/Issues settings.
7. Before a stable 1.0 tag, complete the real-world checks in `docs/TEST_STATUS.md`.

Suggested short About text:

> Desktop NAS manager for Linux Mint MATE: CIFS automount, Keyring, Caja bookmarks,
> safe disconnection, tray controls and seven UI languages. GPL-3.0.

Suggested topics: `linux`, `linux-mint`, `mate`, `synology`, `nas`, `smb`, `cifs`, `gtk`, `python`.

Use screenshots with fictional NAS names and paths. Do not publish desktop images that
contain personal usernames, addresses, unrelated windows or private filenames.

## Public maintainer contact

- GitHub: [kacmem](https://github.com/kacmem)
- Email: [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
- DEB Maintainer: `kacmem <dremov.p.v@gmail.com>`

These details are included at the maintainer’s explicit request. The email is also used
in the example Git commit configuration above. The former anonymous placeholder is removed.
Local workstation paths, device addresses, credentials and private Git history remain excluded.
