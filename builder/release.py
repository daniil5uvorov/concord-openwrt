"""Export only the selected ELF files. Never export the builder's signing key."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
from .core import ARCHES, PROTOCOLS, CACHE, build, init_keys, job

profiles = {
    **{p: p for p in PROTOCOLS},
    'popular': 'hysteria2,ss,trojan,vless,vmess',
    'extended': 'anytls,http,hysteria2,socks5,ss,trojan,tuic,vless,vmess,wireguard',
    'full': ','.join(sorted(PROTOCOLS)),
}


def verify(path, arch):
    data = path.read_bytes()
    machine = {'aarch64': b'\xb7\x00', 'x86_64': b'\x3e\x00'}[arch]
    if data[:6] != b'\x7fELF\x02\x01' or data[18:20] != machine:
        raise ValueError(f'wrong ELF architecture: {path.name}')
    return len(data), hashlib.sha256(data).hexdigest()


def export(folder, arch, profile):
    init_keys()
    protocols = profiles[profile]
    build(job(arch, protocols, 'upx'))
    folder.mkdir(exist_ok=True, parents=True)
    for packing in ('raw', 'upx'):
        path = CACHE / job(arch, protocols, packing) / 'concord'
        verify(path, arch)
        shutil.copy(path, folder / f'concord-{arch}-{profile}-{packing}')


def catalog(folder, repo, tag):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo) or not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
        raise ValueError('expected owner/project and vX.Y.Z')
    url = f'https://github.com/{repo}/releases/download/{tag}'
    rows = []
    for arch in ARCHES:
        for profile, protocols in profiles.items():
            for packing in ('raw', 'upx'):
                filename = f'concord-{arch}-{profile}-{packing}'
                size, sha = verify(folder / filename, arch)
                rows.append(f'{arch} {protocols} {packing} {size} {sha} {url}/{filename}')
    return '\n'.join(rows) + '\n'


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest='command', required=True)
    compile_one = commands.add_parser('export')
    compile_one.add_argument('arch', choices=ARCHES)
    compile_one.add_argument('profile', choices=profiles)
    index = commands.add_parser('catalog')
    index.add_argument('repo')
    index.add_argument('tag')
    args = cli.parse_args()
    if args.command == 'export':
        export(Path('cores'), args.arch, args.profile)
    else:
        print(catalog(Path('cores'), args.repo, args.tag), end='')
