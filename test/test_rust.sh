#!/bin/sh
# The Rust crates under rust/ (#677): formatted, linted with every warning an
# error, their own tests, and the licence, ban and source checks of cargo-deny.
#
# OFFLINE, like the rest of `make test`. The crates come from the vendor cache
# `make rust-vendor` fills once from Cargo.lock, whose checksums are what pins
# them; nothing here touches the network. A machine with no cargo, or with no
# vendor cache, is NOT MEASURED, and says which, rather than passing a suite
# that ran nothing.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO/rust" || exit 1
checks=0; failures=0; unmeasured=0
want=$(sed -n 's/^channel = "\(.*\)"$/\1/p' rust-toolchain.toml)

step() {
  # step <what> <command...>
  _what=$1; shift
  checks=$((checks + 1))
  if _out=$("$@" 2>&1); then
    echo "  [ ok ] $_what"
  else
    echo "  FAIL: $_what"
    printf '%s\n' "$_out" | tail -20 | sed 's/^/    | /'
    failures=$((failures + 1))
  fi
}

echo "=== the Rust crates ==="
if ! command -v cargo >/dev/null 2>&1; then
  echo "  no cargo on this machine: install rustup; rust/rust-toolchain.toml"
  echo "  names the version it then installs"
  unmeasured=1
elif [ ! -f .cargo/config.toml ]; then
  echo "  no vendor cache: run 'make rust-vendor' once, with the network"
  unmeasured=1
else
  step "the toolchain is the pinned one: $want" \
    sh -c "rustc --version | grep -q '^rustc $want '"
  step "cargo fmt --check" cargo fmt --check
  step "cargo clippy, every warning an error" \
    cargo clippy --locked --offline --all-targets -- -D warnings
  step "cargo test" cargo test --locked --offline
  if command -v cargo-deny >/dev/null 2>&1; then
    step "cargo deny: licences, bans, sources" \
      cargo deny --offline check licenses bans sources
  else
    echo "  cargo-deny is not installed: 'cargo install --locked cargo-deny'"
    unmeasured=1
  fi
fi

printf '\n%u checks, %d failures\n' "$checks" "$failures"
if [ "$failures" -gt 0 ]; then
  echo "$failures FAILURES"; exit 1
elif [ "$unmeasured" -gt 0 ]; then
  echo "1 NOT MEASURED"; exit 0
fi
echo "ALL TESTS PASSED"
