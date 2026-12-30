#!/bin/bash
set -euo pipefail
export RUSTUP_TOOLCHAIN=1.100.0
target=$(python3 -c 'from builder.core import TARGETS; import sys; print(TARGETS[sys.argv[1]])' "$1")
rustup toolchain install "$RUSTUP_TOOLCHAIN" --profile minimal --target "$target"
python3 -m venv "$RUNNER_TEMP/env"
source "$RUNNER_TEMP/env/bin/activate"
pip install --only-binary=:all: cargo-zigbuild==0.23.0 ziglang==0.17.0
ln -sf "$(python3 -c 'import ziglang;print(next(iter(ziglang.__path__)))')/zig" "$VIRTUAL_ENV/bin/zig"
zig version
python3 -c 'from importlib.metadata import version; assert version("cargo-zigbuild") == "0.23.0"'
echo "$VIRTUAL_ENV/bin" >> "$GITHUB_PATH"
cd "$RUNNER_TEMP"
curl -fsSL --retry 3 https://github.com/upx/upx/releases/download/v5.3.1/upx-5.3.1-amd64_linux.tar.xz -o upx.tar.xz
echo "a559745c9de96101f77cab4a71c396556181b748fcade73e51cc5a6268dcecad  upx.tar.xz" | sha256sum -c -
tar -xJf upx.tar.xz -C "$VIRTUAL_ENV/bin" --strip-components=1 upx-5.3.1-amd64_linux/upx
git clone --quiet https://github.com/openwrt/usign.git
git -C usign checkout c4c72b1b07945ee192361dc751291a7c98d6adcd
cmake -S usign -B build -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build
cp build/usign "$VIRTUAL_ENV/bin/"
