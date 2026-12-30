"""Experimental MIPS32r2 little-endian build, isolated from the stable catalog."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from .core import ROOT, SRC, prepare_source
from .release import profiles

TRIPLE = 'mipsel-unknown-linux-musl'


def target_spec(spec):
    # LLVM lowers i64 operations to the lock-based __atomic_* runtime in Zig.
    # This only applies to this statically linked, single-process executable.
    if (spec.get('llvm-target') != TRIPLE or spec.get('target-endian', 'little') != 'little'
            or spec.get('cpu') != 'mips32r2' or spec.get('target-pointer-width') != 32
            or '+soft-float' not in spec.get('features', '').split(',')
            or spec.get('max-atomic-width') != 32):
        raise ValueError('unexpected Rust MIPS target specification')
    return {**spec, 'max-atomic-width': 64}


def verify_header(header):
    if (len(header) < 52 or header[:6] != b'\x7fELF\x01\x01'
            or header[18:20] != b'\x08\x00' or header[39] >> 4 != 7):
        raise ValueError('expected a little-endian MIPS32r2 ELF')


def build(profile):
    prepare_source('mipsel', profiles[profile])
    tools = ROOT / 'mipsel'
    tools.mkdir(exist_ok=True)
    env = dict(os.environ, RUSTUP_TOOLCHAIN='1.100.0', RUSTC_BOOTSTRAP='1',
               GO='/nonexistent', CARGO_PROFILE_RELEASE_STRIP='symbols',
               CMAKE_POLICY_VERSION_MINIMUM='3.5', CARGO_TARGET_DIR=str(SRC / 'target'),
               RUSTFLAGS='-C target-feature=+crt-static -C link-self-contained=no')
    spec = subprocess.check_output(['rustc', '-Zunstable-options', '--print', 'target-spec-json',
                                    '--target', TRIPLE], env=env)
    target = tools / (TRIPLE + '.json')
    target.write_text(json.dumps(target_spec(json.loads(spec)), indent=2) + '\n')
    # cc-rs and CMake both pass Rust's target spelling. Zig uses musleabi.
    for compiler in ('cc', 'c++'):
        wrapper = tools / compiler
        wrapper.write_text('''#!/bin/bash
args=()
for a; do case "$a" in -target|mipsel-unknown-linux-musl|--target=mipsel-unknown-linux-musl) ;; *) args+=("$a");; esac; done
exec zig ''' + compiler + ''' -target mipsel-linux-musleabi -mcpu=mips32r2 -fno-sanitize=all "${args[@]}"
''')
        wrapper.chmod(0o755)
    zig_env = subprocess.check_output(['zig', 'env'], text=True)
    inc = Path(re.search(r'\.lib_dir = "([^"]+)"', zig_env)[1]) / 'libc/include'
    flags = ['--target=mipsel-linux-musl', '-msoft-float']
    for name in ('mips-linux-musl', 'generic-musl', 'mips-linux-any', 'any-linux-any'):
        flags.extend(['-isystem', str(inc / name)])
    key = TRIPLE.replace('-', '_')
    env.update({'CC_' + key: str(tools / 'cc'), 'CXX_' + key: str(tools / 'c++'),
                'AR_' + key: shutil.which('llvm-ar') or 'llvm-ar',
                'RANLIB_' + key: shutil.which('llvm-ranlib') or 'llvm-ranlib',
                'BINDGEN_EXTRA_CLANG_ARGS_' + key: ' '.join(flags),
                'CARGO_TARGET_' + key.upper() + '_LINKER': str(tools / 'cc')})
    subprocess.run(['cargo', 'build', '-Zbuild-std=std,panic_unwind', '-Zjson-target-spec',
                    '--release', '--locked', '--target', target, '-p', 'concord-desktop'],
                   cwd=SRC, env=env, check=True)
    binary = SRC / 'target' / TRIPLE / 'release/concord'
    with binary.open('rb') as f:
        verify_header(f.read(52))
    dest = ROOT / ('concord-mipsel-' + profile + '-raw')
    shutil.copy(binary, dest)
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=profiles)
    print(build(parser.parse_args().profile))
