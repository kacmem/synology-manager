#!/usr/bin/python3
"""Build anonymous-source release assets; never includes private Git history or caches."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

from build_deb import build, ROOT, VERSION, DEFAULT_MAINTAINER

TAG = '1.0.0-rc2'
FILES = {'.gitignore', 'README.md', 'LICENSE', 'SECURITY.md', 'CONTRIBUTING.md'}
DIRECTORIES = {'docs', 'locales', 'packaging', 'tests', 'tools'}
EXCLUDED = {'.git', '__pycache__', '.pytest_cache', '.venv', 'dist', 'build'}


def sources():
    result = []
    for path in sorted(ROOT.rglob('*')):
        relative = path.relative_to(ROOT)
        if any(part in EXCLUDED for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError('Symlinks are not permitted in the publication source')
        if not path.is_file() or path.suffix in ('.pyc', '.log'):
            continue
        if len(relative.parts) == 1:
            include = path.name in FILES or path.suffix == '.py'
        else:
            include = relative.parts[0] in DIRECTORIES
        if include:
            result.append(path)
    return result


def anonymous(info):
    info.uid = info.gid = 0
    info.uname = info.gname = ''
    info.pax_headers = {}
    info.mtime = 0
    return info


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--maintainer', default=DEFAULT_MAINTAINER, help='Public name and email')
    args = parser.parse_args()
    output = ROOT / 'dist'
    deb = build(output, args.maintainer)
    subprocess.run(['/usr/bin/python3', str(ROOT / 'tools/check_package_contents.py'), str(deb)], check=True)
    source = output / ('synology-manager-' + TAG + '-source.tar.gz')
    selected = sources()
    with tarfile.open(source, 'w:gz', format=tarfile.PAX_FORMAT) as archive:
        for path in selected:
            archive.add(path, arcname='synology-manager-' + TAG + '/' + path.relative_to(ROOT).as_posix(), recursive=False, filter=anonymous)
    sums = output / 'SHA256SUMS'
    sums.write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.name + '\n' for path in (deb, source)))
    notes = output / 'RELEASE_DESCRIPTION.md'
    notes.write_bytes((ROOT / 'docs/RELEASE_NOTES.md').read_bytes())
    bundle = output / ('synology-manager-github-' + TAG + '.zip')
    with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in selected:
            archive.write(path, 'repository/' + path.relative_to(ROOT).as_posix())
        for path in (deb, source, sums, notes):
            archive.write(path, 'release-assets/' + path.name)
    print('Source files:', len(selected))
    for path in (deb, source, sums, notes, bundle):
        print(path.name, path.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
