#!/bin/sh
# The Rust toolchain's version is written once, in rust/rust-toolchain.toml,
# and the dev image installs exactly that version (#677). Two places that
# must agree, held to each other, because the day they differ the labs build
# with one compiler and `make test` with another, and nothing says so.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
fail=0
check() {
  if [ "$1" = 0 ]; then echo "  [ ok ] $2"; else echo "  FAIL: $2"; fail=$((fail + 1)); fi
}
echo "=== one Rust toolchain version ==="
want=$(sed -n 's/^channel = "\(.*\)"$/\1/p' "$REPO/rust/rust-toolchain.toml")
image=$(sed -n 's/^ARG RUST_VERSION=\(.*\)$/\1/p' "$REPO/build/Dockerfile.dev")
[ -n "$want" ]; check $? "rust-toolchain.toml names a version: '$want'"
[ "$want" = "$image" ]; check $? "build/Dockerfile.dev installs the same: '$image'"
# A channel such as "stable" floats with the day it is installed on.
echo "$want" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'
check $? "and it is a version, not a channel that floats"
grep -q 'sha256sum -c' "$REPO/build/Dockerfile.dev"
check $? "the image checks rustup-init's checksum before running it"
echo
if [ "$fail" -gt 0 ]; then echo "$fail FAILURES"; exit 1; fi
echo "ALL TESTS PASSED"
