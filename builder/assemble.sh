#!/bin/bash
set -euo pipefail
mkdir -p dist
python3 -m builder.release catalog "$1" "$2" > dist/catalog.txt
cp cores/concord-* dist/
python3 -c 'from builder.core import prepare; prepare()'
rev=$(python3 -c 'from builder.core import REV; print(REV)')
git -C .work/concord archive --format=tar.gz --prefix=concord/ "$rev" > dist/concord-source.tar.gz
for name in LICENSE THIRD_PARTY_NOTICES.md; do
    git -C .work/concord show "$rev:$name" >"dist/$name"
done
cp builder/core.py dist/
(cd dist && sha256sum * >SHA256SUMS)
