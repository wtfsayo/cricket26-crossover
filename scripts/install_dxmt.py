#!/usr/bin/env python3
"""Install DXMT v0.80 into CrossOver's bundled DXMT directory, or restore the backup.

CrossOver 26.3 bundles DXMT v0.72, which renders Cricket 26's shadows and lighting as
flickering rectangular blocks. DXMT v0.80 renders them correctly. CrossOver loads DXMT
only from its own lib/dxmt directory, so the files are replaced in place after a backup.
A CrossOver update restores its bundled version; run this again afterwards.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

VERSION = 'v0.80'
URL = 'https://github.com/3Shain/dxmt/releases/download/v0.80/dxmt-v0.80-builtin.tar.gz'
SHA256 = '8f260e36b5739e68f3bad613381441385c4dc7b85b78ba8de653d5a6a264529d'
CROSSOVER = Path('/Applications/CrossOver.app/Contents/SharedSupport/CrossOver')
FILES = [
    'i386-windows/d3d10core.dll', 'i386-windows/d3d11.dll', 'i386-windows/dxgi.dll',
    'i386-windows/winemetal.dll', 'x86_64-unix/winemetal.so',
    'x86_64-windows/d3d10core.dll', 'x86_64-windows/d3d11.dll', 'x86_64-windows/dxgi.dll',
    'x86_64-windows/nvapi64.dll', 'x86_64-windows/nvngx.dll', 'x86_64-windows/winemetal.dll',
]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def same_files(a, b):
    return all((b/name).is_file() and sha256(a/name) == sha256(b/name) for name in FILES if (a/name).is_file())


def copy_files(source, target):
    for name in FILES:
        src = source/name
        if not src.is_file():
            continue
        dst = target/name
        dst.parent.mkdir(parents=True, exist_ok=True)
        temp = dst.with_name(dst.name + '.install-new')
        shutil.copyfile(src, temp)
        os.replace(temp, dst)


def refuse_if_wine_running():
    running = subprocess.run(['pgrep', '-x', 'wineserver'], capture_output=True, text=True).stdout.split()
    if running:
        sys.exit('A wineserver is running (pid ' + ', '.join(running) + '). Quit every CrossOver program first.')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tarball', type=Path, help=f'local copy of the {VERSION} builtin release; downloaded when omitted')
    parser.add_argument('--crossover', type=Path, default=CROSSOVER, help='CrossOver SharedSupport/CrossOver directory')
    parser.add_argument('--backup', type=Path, default=Path.home()/'Library/Application Support/cricket26-crossover/dxmt-crossover-backup')
    parser.add_argument('--restore', action='store_true', help='copy the backup back into CrossOver')
    args = parser.parse_args()
    installed = args.crossover/'lib/dxmt'
    if not (installed/'x86_64-unix/winemetal.so').is_file():
        sys.exit(f'No CrossOver DXMT found at {installed}')
    refuse_if_wine_running()

    if args.restore:
        if not (args.backup/'x86_64-unix/winemetal.so').is_file():
            sys.exit(f'No backup at {args.backup}')
        copy_files(args.backup, installed)
        print(f'Restored CrossOver DXMT from {args.backup}')
        return

    with tempfile.TemporaryDirectory(prefix='dxmt-') as temp:
        tarball = args.tarball
        if tarball is None:
            tarball = Path(temp)/'dxmt.tar.gz'
            subprocess.run(['curl', '-fsSL', '-o', str(tarball), URL], check=True)
        if sha256(tarball) != SHA256:
            sys.exit(f'{tarball} does not match the recorded {VERSION} SHA-256 {SHA256}')
        with tarfile.open(tarball) as archive:
            archive.extractall(temp, filter='data')
        release = Path(temp)/VERSION
        missing = [name for name in FILES if not (release/name).is_file()]
        if missing:
            sys.exit('Release archive lacks ' + ', '.join(missing))

        if same_files(release, installed):
            print(f'DXMT {VERSION} is already installed in {installed}')
            return
        if (args.backup/'x86_64-unix/winemetal.so').is_file():
            if not same_files(installed, args.backup):
                sys.exit(f'{args.backup} holds a different DXMT than CrossOver currently has. '
                         'Move it aside or pass another --backup path; it is not overwritten.')
        else:
            copy_files(installed, args.backup)
        copy_files(release, installed)
        if not same_files(release, installed):
            sys.exit('Installed files do not match the release; restore with --restore')
    print(f'Installed DXMT {VERSION} into {installed}; CrossOver original kept in {args.backup}')


if __name__ == '__main__':
    main()
