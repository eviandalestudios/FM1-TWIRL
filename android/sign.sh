#!/usr/bin/env bash
# Signs X-unsigned.apk as X.apk with the key in $KEYSTORE_BASE64 / $KEYSTORE_PASSWORD, then removes the unsigned one.
# Run by .github/workflows/android.yml; the key itself is never in the repo (README.md, The signing key).
set -euo pipefail
umask 077

# The key that was in this public repo until 2026-12-30: anyone can have it.
exposed=c03961bb9bae34a62c18623c2c3651296b3ec501b1ab275d11478986e2d89c90

unsigned=$1
signed=${unsigned%-unsigned.apk}.apk
[ "$signed" != "$unsigned" ] || { echo "expected a name ending in -unsigned.apk: $unsigned" >&2; exit 1; }
if [ -n "${ANDROID_HOME:-}" ]; then
    PATH="$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1):$PATH"
fi

key=$(mktemp)
trap 'rm -f "$key"' EXIT
printf %s "$KEYSTORE_BASE64" | base64 -d > "$key"
apksigner sign --ks "$key" --ks-type PKCS12 --ks-key-alias twirl --ks-pass env:KEYSTORE_PASSWORD \
    --out "$signed" "$unsigned"

certs=$(apksigner verify --print-certs "$signed")
echo "$certs"
if grep -qi "$exposed" <<< "$certs"; then
    rm -f "$signed"
    echo "refusing: this is the old key that was public in the repo" >&2
    exit 1
fi
rm -f "$unsigned" "$signed.idsig"
