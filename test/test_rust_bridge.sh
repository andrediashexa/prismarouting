#!/bin/sh
# The original suites, unmodified, against the Rust port (#678).
#
# Builds rust/crates/prisma-py into the Python module prisma_native, then runs
# each suite below through rust/pyshim/run.py, whose import hook answers
# `import <module>` with the port for every module prisma_native.PORTED names.
# A suite here passes against the Python in `make test` already; passing here
# too is the port being held to the same behaviour, by the same checks.
#
# The list is every suite that imports a ported module, directly or through
# the module under test: a caller's suite is where a difference in a return
# type shows, which the module's own suite may not exercise.
#
# NO-OFF-RUN: the control is a mutation of the port, not an off switch. The
# acceptance of #678 records one: dropshow.percent() to two decimals turns
# test_dropshow.py red through this runner, with the Python untouched.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO" || exit 1
SUITES="test/test_wgkeys.py test/test_dropshow.py test/test_opshow.py
test/test_cgnatshow.py test/test_eventwatch.py test/test_bfdtraps.py
test/test_prismash_igp.py test/test_prismash_units.py test/test_apiserver.py
test/test_loadview.py test/test_cpuview.py test/test_logstate.py
test/test_schedule.py test/test_logmon.py
test/test_prismash_config.py test/test_typedcfg.py test/test_typedcfg_bng.py
test/test_typedcfg_phase4.py test/test_typedcfg_routing.py
test/test_prismash_policy.py test/test_cgnat_prefix_lists.py
test/test_cgnat_on_interface.py test/test_cfgedit.py test/test_ha_equality.py
test/test_vrf_devices.py test/test_wan.py test/test_pppoeclient.py
test/test_quality.py test/test_mtupin.py test/test_prismash_refusals.py
test/test_prismash_bgp.py test/test_steering.py test/test_aaa.py
test/test_pppoe.py test/test_prismash_apply.py test/test_a_readback_survives.py
test/test_dataplane_if.py test/test_mgmt_linux_only.py
test/test_prismash_system.py"
checks=0; failures=0; overlaid=""
# PRISMA_RUST_ONLY narrows the swap; a stale one in the environment would
# narrow it to nothing and run every suite against the Python.
unset PRISMA_RUST_ONLY PRISMA_NATIVE_DIR

echo "=== the original suites against the Rust port ==="
if ! command -v cargo >/dev/null 2>&1 || [ ! -f rust/.cargo/config.toml ]; then
  echo "  no cargo, or no vendor cache ('make rust-vendor'): nothing to run"
  echo "1 NOT MEASURED"; exit 0
fi
if ! out=$(cd rust && cargo build --locked --offline --release -p prisma-py 2>&1); then
  printf '%s\n' "$out" | tail -20 | sed 's/^/    | /'
  echo "  FAIL: prisma-py does not build"; echo "1 FAILURES"; exit 1
fi
mkdir -p rust/target/pyshim
# A new file renamed over the old, never a copy onto it: a process that has
# the module loaded keeps its own inode, where a copy in place rewrites the
# pages it is running and kills it with SIGSEGV (#679).
cp rust/target/release/libprisma_native.so rust/target/pyshim/.prisma_native.$$
mv -f rust/target/pyshim/.prisma_native.$$ rust/target/pyshim/prisma_native.abi3.so

for s in $SUITES; do
  checks=$((checks + 1))
  out=$(timeout 900 python3 rust/pyshim/run.py "$s" 2>&1); rc=$?
  verdict=$(printf '%s\n' "$out" | grep -E '^(ALL TESTS PASSED|[0-9]+ FAILURES)$' | tail -1)
  # The hook says which modules answered; a run where it did not is the
  # Python's, and passing it would prove nothing about the port.
  hooked=$(printf '%s\n' "$out" | grep -c '^rust: [a-z].* answered by prisma_native$')
  # Which partial modules this suite actually had laid over (#679's review:
  # the "answered" line is printed whether or not a partial module was
  # imported, so it says nothing about them).
  overlaid="$overlaid $(printf '%s\n' "$out" | sed -n 's/^rust: overlaid //p' | tr ',' '\n' | awk '{print $1}')"
  if [ "$verdict" = "ALL TESTS PASSED" ] && [ "$hooked" = 1 ] && [ "$rc" = 0 ]; then
    echo "  [ ok ] $s"
  else
    echo "  FAIL: $s: ${verdict:-no verdict}, exit $rc, hook lines $hooked"
    printf '%s\n' "$out" | grep -E 'FAIL|Error|Traceback' | head -8 | sed 's/^/    | /'
    failures=$((failures + 1))
  fi
done

# Every module ported in part was laid over in at least one suite, or no
# suite here tests its port at all.
for m in $(python3 -c "import sys; sys.path.insert(0, 'rust/target/pyshim'); import prisma_native; print(' '.join(prisma_native.PARTIAL))"); do
  checks=$((checks + 1))
  if printf '%s\n' $overlaid | grep -qx "$m"; then
    echo "  [ ok ] $m was laid over in at least one suite"
  else
    echo "  FAIL: $m is ported in part and no suite here had it laid over"
    failures=$((failures + 1))
  fi
done

printf '\n%u checks, %d failures\n' "$checks" "$failures"
if [ "$failures" -gt 0 ]; then echo "$failures FAILURES"; exit 1; fi
echo "ALL TESTS PASSED"
