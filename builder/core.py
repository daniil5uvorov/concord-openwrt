"""One private source tree per worker. Only compile pinned, enumerated inputs."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REV = "fcd534e14290150415c52bff02509ad330499105"
UPSTREAM = "v0.1.1+3"
SCHEMA = "v1-" + REV[:12]
TARGETS = {
    "aarch64": "aarch64-unknown-linux-musl",
    "x86_64": "x86_64-unknown-linux-musl",
    "armv7": "armv7-unknown-linux-musleabihf",
    "i686": "i686-unknown-linux-musl",
}
ARCHES = tuple(TARGETS)
PROTOCOLS = "anytls gost-relay http hysteria hysteria2 masque mieru naive openvpn shadowquic snell socks5 ss ssh ssr trojan tuic vless vmess wireguard".split()
BASE = ["direct", "reject", "dns", "rematch"]
ROOT = Path(os.environ.get("WORK", ".work")).resolve()
SRC = ROOT / "concord"
CACHE = ROOT / SCHEMA


def job(arch, protocols, packing):
    enabled = sorted(set(protocols.split(",")))
    if arch not in ARCHES or packing not in ("raw", "upx") or not set(enabled) <= set(PROTOCOLS):
        raise ValueError("invalid build parameters")
    return "/".join([arch, ",".join(enabled), packing])


def specialize(factory, config, protocols):
    """Remove constructor references so release LTO can drop unreachable code."""
    import json
    selected = protocols.split(",")
    found = set()

    def arm(match):
        kind, module = match.groups()
        name = module.replace("_", "-")
        found.add(name)
        if name in selected:
            return match.group()
        return f'ProxyKind::{kind}(_) => Err(BuildError::unsupported("{name} excluded by Concord Clash")),'

    factory = re.sub(r"ProxyKind::(\w+)\(opts\) => crate::(\w+)::build\(def, opts, ctx\),", arm, factory)
    if found != set(PROTOCOLS) | {"easytier"}:
        raise RuntimeError(f"unrecognized Concord factory: {found}")
    config, count = re.subn(r"proxy_types: T0_PROXY_TYPES\s+\.iter\(\)\s+\.chain\(T1_PROXY_TYPES\)\s+\.copied\(\)\s+\.collect\(\)",
                            "proxy_types: vec!" + json.dumps(BASE + selected), config)
    if count != 1:
        raise RuntimeError("unrecognized Concord capabilities")
    return factory, config.replace("is not implemented yet", "excluded by Concord Clash")


def prepare():
    ROOT.mkdir(exist_ok=True, parents=True)
    if not (SRC / ".git").exists():
        subprocess.run(["git", "init", "-q", SRC], check=True)
        subprocess.run(["git", "-C", SRC, "fetch", "--depth=1", "https://github.com/concord-net/concord.git", REV], check=True)
        subprocess.run(["git", "-C", SRC, "checkout", "--detach", REV], check=True)
    if subprocess.check_output(["git", "-C", SRC, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise RuntimeError("unexpected revision, use a fresh WORK directory")


def prepare_source(arch, protocols):
    prepare()
    paths = ["crates/proxy/src/build.rs", "crates/config/src/proxy/parse.rs"]
    originals = [subprocess.check_output(["git", "show", REV + ":" + p], cwd=SRC, text=True) for p in paths]
    for name, content in zip(paths, specialize(*originals, protocols)):
        if (SRC / name).read_text() != content:
            (SRC / name).write_text(content)
    # QuickJS ships no pre-generated Rust bindings for 32-bit musl.
    manifest = "crates/mitm/Cargo.toml"
    content = subprocess.check_output(["git", "show", REV + ":" + manifest], cwd=SRC, text=True)
    if arch in ("armv7", "i686", "mipsel"):
        content = content.replace('rquickjs = { workspace = true, optional = true }',
                                  'rquickjs = { workspace = true, optional = true, features = ["bindgen"] }')
    if (SRC / manifest).read_text() != content:
        (SRC / manifest).write_text(content)
    # musl 1.2 C headers use time64. Rust libc still exposes a 32-bit time_t.
    verify = "vendor/boring/src/x509/verify.rs"
    content = subprocess.check_output(["git", "show", REV + ":" + verify], cwd=SRC, text=True)
    if arch in ("armv7", "i686", "mipsel"):
        content = content.replace("X509_VERIFY_PARAM_set_time(self.as_ptr(), time)",
                                  "X509_VERIFY_PARAM_set_time(self.as_ptr(), i64::from(time))")
    if (SRC / verify).read_text() != content:
        (SRC / verify).write_text(content)


def compile_core(arch, protocols):
    target = TARGETS[arch]
    prepare_source(arch, protocols)
    env = dict(os.environ, RUSTUP_TOOLCHAIN="1.100.0", GO="/nonexistent", CARGO_PROFILE_RELEASE_STRIP="symbols",
               CMAKE_POLICY_VERSION_MINIMUM="3.5", CARGO_TARGET_DIR=str(SRC / "target"))
    subprocess.run(["cargo", os.getenv("CARGO_BUILD_CMD", "zigbuild"), "--release", "--locked",
                    "--target", target, "-p", "concord-desktop"], cwd=SRC, env=env, check=True)
    return SRC / "target" / target / "release/concord"


def build(key):
    arch, protocols, packing = key.split("/")
    assert key == job(arch, protocols, packing)
    out = CACHE / key
    out.mkdir(exist_ok=True, parents=True)
    binary = out / "concord"
    if not binary.exists():
        tmp = out / ".building"
        if packing == "raw":
            shutil.copyfile(compile_core(arch, protocols), tmp)
        else:
            raw = build(job(arch, protocols, "raw"))
            shutil.copyfile(raw, tmp)
            tmp.chmod(0o755)
            subprocess.run(["upx", "-9", tmp], check=True)
            subprocess.run(["upx", "-t", tmp], check=True)
        tmp.chmod(0o755)
        tmp.replace(binary)
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    manifest = out / "manifest"
    manifest.write_text(f"{SCHEMA}/{key} {binary.stat().st_size} {digest}\n")
    subprocess.run(["usign", "-S", "-s", ROOT / "secret", "-m", manifest], check=True)
    return binary


def init_keys():
    os.umask(0o077)
    ROOT.mkdir(exist_ok=True, parents=True)
    if not (ROOT / "secret").exists():
        subprocess.run(["usign", "-G", "-s", ROOT / "secret", "-p", ROOT / "public"], check=True)
    (ROOT / "secret").chmod(0o600)


if __name__ == "__main__":
    init_keys()
    print(build(job(*sys.argv[1:])))
