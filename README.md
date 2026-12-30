# Concord OpenWrt

Static [Concord](https://github.com/concord-net/concord/tree/75f4014f32e149732979cf167485820199263400) executables for OpenWrt. This repository builds the core used by [Concord Clash](https://github.com/daniil5uvorov/concord-clash). To install from your browser, [download the LuCI package](https://github.com/daniil5uvorov/concord-clash/releases/latest) and let the wizard choose the correct CPU architecture.

[Download standalone binaries](https://github.com/daniil5uvorov/concord-openwrt/releases/latest) · [Build workflow](.github/workflows/release.yml) · [License](LICENSE)

## Choose a profile

| Profile | Outbound protocols |
| --- | --- |
| **Popular** | VLESS with REALITY and XHTTP, Hysteria 2, AnyTLS, Naive and WireGuard with AmneziaWG |
| **Extended** | Popular plus Shadowsocks, TUIC, OpenVPN, Mieru and MASQUE |
| **Full** | Extended plus VMess, Trojan, HTTP, SOCKS5, SSH, SSR, Hysteria, Gost Relay, Snell and ShadowQUIC |

Full includes all 20 supported outbound protocols. Every profile also includes direct, reject, dns and rematch. EasyTier and Tailscale require external libraries that are outside these builds.

VLESS supports REALITY and XHTTP together in all profiles. Use `network: xhttp` with `reality-opts` and `xhttp-opts`. The interoperability test uses `stream-one`. This revision of Concord does not support REALITY over XHTTP with HTTP/3. To enable AmneziaWG, use `amnezia-wg-option` on a `wireguard` node.

## Release matrix

| Architecture | CPU requirements | Profiles | Formats |
| --- | --- | --- | --- |
| `aarch64` | 64-bit ARMv8 | All three | raw, UPX |
| `x86_64` | 64-bit x86 | All three | raw, UPX |
| `armv7` | ARMv7 with VFPv3 or later | All three | UPX |
| `i686` | 32-bit x86 with SSE2 | All three | UPX |

Each release contains 18 executables. For example, `concord-aarch64-extended-upx` is the compressed Extended build for 64-bit ARM. Check the SHA-256 digest in `SHA256SUMS` before installing a binary manually. Grant execute permission and check your configuration with `./concord -t -c config.yaml`. Install `ca-bundle` for the system trust store.

The LuCI wizard uses `catalog.txt`. Each line contains the architecture, comma-separated protocol IDs, packing format, byte count, SHA-256 digest and versioned HTTPS URL. The wizard uses UPX to reduce flash usage. Raw builds are available separately for 64-bit systems. UPX cannot change the CPU architecture. MIPS32 lacks the 64-bit atomics this revision requires from the Rust standard library.

## Build and verify

The build pins Concord to `75f4014f32e149732979cf167485820199263400`. [The build script](builder/core.py) restricts outbound construction and advertised capabilities before link-time optimization. Shared code may remain in smaller profiles. For 32-bit musl targets, the script generates QuickJS bindings and adapts the certificate verification time argument to musl's 64-bit C type.

GitHub Actions runs checks on pushes. Pushing a new `vX.Y.Z` tag starts a job per architecture and profile. Publication requires all 12 jobs and a complete catalog. A manual run builds artifacts without publishing. See [the tool setup](builder/install-ci.sh) for pinned versions.

With the tools installed, run these commands from the repository root.

```sh
python3 -m unittest discover tests
python3 -m builder.release export aarch64 popular
```

The script fetches the pinned source and writes the binaries to `cores/`. Use separate working directories for parallel builds. On a matching Linux host, run the loopback test with Python, OpenSSL and curl.

```sh
python3 tests/xhttp.py cores/concord-aarch64-popular-upx
```

The test starts two local Concord processes and a TLS fixture, sends a request through VLESS with REALITY and XHTTP, then stops the server and checks that the request can no longer succeed. It requires no public proxy or subscription.

Releases include the corresponding upstream source archive, build script, GPL license and third-party notices.

## Automatic updates

The [upstream workflow](.github/workflows/upstream.yml) checks the latest stable GitHub release of concord-net/concord every three hours. It compares numeric build suffixes such as `+3`, resolves the tag to a commit and rejects retagged or divergent history. A new upstream release bumps the OpenWrt patch version, pins the commit and starts the complete release workflow. The two projects have independent version numbers.

A failed matrix does not publish a release. Fix incompatibilities before tagging another build. To retry a transient failure, rerun failed jobs in Actions. To recover a missed dispatch, run the release workflow on the pending tag with the publish option enabled. Use the upstream workflow's manual trigger on main to check for updates immediately.
