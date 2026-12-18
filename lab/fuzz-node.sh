#!/bin/sh
# Generated packets through the real translation node, until the dataplane dies or the batches run out (#676).
# NO-OFF-RUN: there is no feature to switch off. The control is the revision: run it at 75a8fef9~1, before #672's fix, where it MUST kill the dataplane, and at the fix, where it MUST not.
#
#   sh tools/lab.sh fuzz-node [<revision>] [<batches>] [<seed>]
#
# Experiment 0b of #675. The standalone harnesses of `make fuzz` cannot reach
# a node (VLIB_NODE_FN needs VPP), and #672 lived in one: the parsers returned
# a null L4 header correctly and the node read the TCP flags through it. This
# builds the plugin at <revision> (default: the tree as it is), starts VPP,
# and sends batches of 256 packets that lab/mkfuzz.py writes into bpa-in2out
# through the packet generator, checking after each batch that the SAME VPP
# process still answers. It prints the batch and the seed that killed it, which
# reproduce it, and how long it took.
set -u
REV=${1:-}
BATCHES=${2:-200}
SEED=${3:-1}
mkdir -p /run/vpp /vpp_plugins /vat2_plugins
if [ -n "$REV" ]; then
  # The plugin of another revision, built beside this tree's: only CMakeLists
  # and src/ are taken from it, so the lab itself is this tree's.
  rm -rf /tmp/rev /tmp/rev-build && mkdir -p /tmp/rev /tmp/rev-build
  git config --global --add safe.directory /src
  git -C /src archive "$REV" CMakeLists.txt VERSION src tools | tar -x -C /tmp/rev || {
    echo "fuzz-node: cannot read revision $REV" >&2; exit 1; }
  (cd /tmp/rev-build && cmake -G Ninja /tmp/rev >/dev/null && ninja >/dev/null) || {
    echo "fuzz-node: the plugin at $REV does not build" >&2; exit 1; }
  BUILT=/tmp/rev-build
else
  (cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
    mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
  }
  BUILT=/src/.build-vpp
fi
# VPP's add_vpp_plugin() writes the plugin straight into /vpp_plugins, which
# is where startup-test.conf looks: whichever tree was built last is the one
# VPP loads, so say which.
[ -f /vpp_plugins/bpa_plugin.so ] || {
  echo "fuzz-node: the build left no /vpp_plugins/bpa_plugin.so" >&2; exit 1; }
echo "  plugin: built from ${REV:-this tree} in $BUILT"
cd /src
. /src/lab/lib.sh
use_binary_api

vpp -c "$(startup_conf test)" > /tmp/vpp.log 2>&1 &
VPP_PID=$!
wait_vpp

vppctl create packet-generator interface pg0 >/dev/null
vppctl create packet-generator interface pg1 >/dev/null
vppctl set interface state pg0 up; vppctl set interface state pg1 up
vppctl set interface ip address pg0 100.64.3.254/22
vppctl set interface ip address pg1 200.150.0.1/24
vppctl set ip neighbor pg1 200.150.0.2 02:00:00:00:00:02
vppctl ip route add 0.0.0.0/0 via 200.150.0.2 pg1
vppctl bpa pool lab inside 100.64.0.0/22 outside 200.150.0.16/30 block 512
vppctl set interface bpa in2out pg0
vppctl set interface bpa out2in pg1

echo "=========== ${REV:-this tree}: $BATCHES batches of 256, seed $SEED ==========="
START=$(date +%s)
DIED=; SENT=0; BROKEN=
b=0
while [ "$b" -lt "$BATCHES" ]; do
  # A batch the generator did not write, or the dataplane did not take, is a
  # broken lab, not a survived batch: the run stops and the verdict fails.
  if ! python3 /src/lab/mkfuzz.py "$((SEED * 100000 + b))" 256 /tmp/batch.pcap; then
    BROKEN="mkfuzz.py failed on batch $b"; break
  fi
  if ! out=$(vppctl packet-generator new "name fz limit 256 node ip4-input interface pg0 pcap /tmp/batch.pcap" 2>&1) \
      || [ -n "$out" ]; then
    BROKEN="the packet generator refused batch $b: $out"; break
  fi
  vppctl packet-generator enable-stream fz >/dev/null
  sleep 0.3
  vppctl packet-generator delete fz >/dev/null 2>&1
  if ! kill -0 "$VPP_PID" 2>/dev/null || grep -q "received signal" /tmp/vpp.log; then
    DIED=$b; break
  fi
  SENT=$((SENT + 256))
  b=$((b + 1))
done
ELAPSED=$(( $(date +%s) - START ))
# A crash that lands after the last batch's check, or a dataplane that hangs,
# is caught here: the same process, still alive after a settle, with no
# signal in its log, answering the CLI with its version line.
sleep 2
LIVE=yes
kill -0 "$VPP_PID" 2>/dev/null || LIVE=
grep -q "received signal" /tmp/vpp.log && LIVE=
ALIVE=$(timeout 10 vppctl show version 2>&1 | head -1)
TRANSLATED=$(vppctl show errors 2>/dev/null | grep -E "bpa-in2out .*packets translated" | awk '{s+=$1} END{print s+0}')

echo
if [ -n "$DIED" ]; then
  echo "  the dataplane DIED in batch $DIED (seed $((SEED * 100000 + DIED))), after $SENT packets and $ELAPSED s"
  grep -A3 "received signal" /tmp/vpp.log | head -8
elif [ -n "$BROKEN" ]; then
  echo "  the LAB broke: $BROKEN"
else
  echo "  the dataplane survived $SENT packets in $ELAPSED s; $TRANSLATED translated"
fi

echo
echo "=========== VERDICT ==========="
. /src/lab/verdict.sh
expect "the generator reached the CGNAT: packets were translated" \
  test -n "$DIED" -o "${TRANSLATED:-0}" -gt 0
expect "every batch was generated and taken by the dataplane" test -z "$BROKEN"
expect "the same VPP process answers after every batch" test -z "$DIED"
expect "and it is the same process, alive, with no signal logged, at the end" \
  test -n "$LIVE"
expect "and it answers the CLI with its version at the end" \
  sh -c 'case "$1" in "vpp v"*) exit 0;; esac; exit 1' _ "$ALIVE"
verdict
