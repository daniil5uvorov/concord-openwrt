"""Loopback interoperability check for the release executable, using only local fixtures."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
import uuid

payload = uuid.uuid4().hex.encode()


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


def serve(tls=None):
    server = ThreadingHTTPServer(('127.0.0.1', 0), Fixture)
    if tls:
        server.socket = tls.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_port


# Public RFC 7748 test vector. Both Concord endpoints listen on loopback only.
check = r'''
set -eu
d=$(mktemp -d)
mkdir "$d/client" "$d/server"
cleanup() {
    if [ -n "${client:-}" ]; then kill "$client" 2>/dev/null || true; fi
    if [ -n "${server:-}" ]; then kill "$server" 2>/dev/null || true; fi
    rm -rf "$d"
}
trap cleanup EXIT
cat >"$d/server/config.yaml" <<END
mixed-port: 19273
listeners:
  - name: test-server
    type: vless
    listen: 127.0.0.1
    port: 19274
    users: [{username: test, uuid: $id}]
    reality-config:
      dest: "$host:$tls"
      private-key: dwdtCnMYpX08FsFyUbJmRd9ML4frwJkqsXf7pR25LCo
      short-id: ["0123abcd"]
      server-names: [inner.test]
      proxy: DIRECT
    xhttp-config: {path: /xh, host: inner.test, mode: stream-one}
rules:
  - MATCH,DIRECT
END
cat >"$d/client/config.yaml" <<END
mixed-port: 19275
proxies:
  - name: test-node
    type: vless
    server: 127.0.0.1
    port: 19274
    uuid: $id
    tls: true
    servername: inner.test
    client-fingerprint: chrome
    reality-opts: {public-key: hSDwCYkwp1R0i33ctD73Wg2_Og0mOBr066SpjqqbTmo, short-id: "0123abcd"}
    network: xhttp
    xhttp-opts: {path: /xh, host: inner.test, mode: stream-one}
rules:
  - MATCH,test-node
END
for role in client server; do
    result=$("$bin" -t -c "$d/$role/config.yaml")
    echo "$result" | grep -F '"warnings":[]' || { echo "$result"; exit 1; }
done
"$bin" run -d "$d/server" >"$d/server.log" 2>&1 &
server=$!
"$bin" run -d "$d/client" >"$d/client.log" 2>&1 &
client=$!
# Unpacking two UPX binaries concurrently under QEMU can take several seconds.
for i in $(seq 1 30); do
    if grep -q 'started' "$d/server.log" && grep -q 'started' "$d/client.log"; then break; fi
    if ! kill -0 "$server" || ! kill -0 "$client"; then
        tail -n 12 "$d/client.log" "$d/server.log"
        exit 1
    fi
    sleep 1
done
get() {
    curl -fsS --noproxy '' --proxy socks5h://127.0.0.1:19275 --max-time 12 "http://$host:$http/"
}
for i in 1 2 3 4 5; do
    sleep 1
    if [ "$(get)" = "$expected" ]; then
        kill "$server"
        wait "$server" || true
        server=''
        if [ "$(get 2>/dev/null)" = "$expected" ]; then
            echo 'Unexpected direct route'; exit 1
        fi
        echo 'VLESS + REALITY + XHTTP stream-one OK'
        exit 0
    fi
done
tail -n 12 "$d/client.log" "$d/server.log"
exit 1
'''

with tempfile.TemporaryDirectory() as work:
    key, cert = Path(work)/'key.pem', Path(work)/'cert.pem'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                    '-keyout', key, '-out', cert, '-subj', '/CN=inner.test'], check=True, stderr=subprocess.DEVNULL)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.set_alpn_protocols(['h2', 'http/1.1'])
    ctx.load_cert_chain(cert, key)
    wrapper = os.getenv('VM_SSH')
    host = '10.0.2.2' if wrapper else '127.0.0.1'
    args = [wrapper, 'sh -s'] if wrapper else ['sh', '-s']
    import shlex
    env = dict(host=host, tls=serve(ctx), http=serve(), expected=payload.decode(),
               id=uuid.uuid4(), bin=sys.argv[1])
    script = ''.join(f'{k}={shlex.quote(str(v))}\n' for k,v in env.items()) + check
    subprocess.run(args, input=script, text=True, check=True, timeout=130)
