#!/bin/sh
# A non-first TCP fragment has no TCP header, and the dataplane must survive it (#672).
# NO-OFF-RUN: the fix is a guard on a null pointer, with no switch in the product; an off mode would be a switch added only for this lab to flip. The control is this lab run against the tree before it (0.158.6 plus nothing): the dataplane died with SIGSEGV at faulting address 0xd in bpa_in2out_node_fn and 3 checks went red (2026-12-17, see #672).
#
# On the first production box, 2026-12-17, a worker read the TCP flags of a
# packet that had no TCP header - the segment's second fragment, matched to its
# session by the ports VPP's shallow reassembly kept - through a null pointer,
# and the whole dataplane died (SIGSEGV in bpa_out2in_node_fn, faulting
# address 0xd, the flags' offset). bpa_in2out_node_fn read them the same way.
# lab/frag.sh sends UDP only, and a UDP datagram's fragment never reached that
# read, which is why nothing had ever seen it.
#
# Both directions: a TCP segment in two fragments from the subscriber (in2out),
# then the server's reply, in two fragments, to the public port that session
# opened (out2in). The checks that matter are that the SAME VPP process is
# still answering afterwards and that the packets came out.
set -u
mkdir -p /run/vpp /vpp_plugins /vat2_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/lib.sh   # startup_conf, use_binary_api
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
vppctl ip route add 8.8.8.8/32 via 200.150.0.2 pg1
vppctl bpa pool lab inside 100.64.0.0/22 outside 200.150.0.16/30 block 512
vppctl set interface bpa in2out pg0
vppctl set interface bpa out2in pg1

# send <interface> <src> <dst> <sport> <dport> <label>
# The two fragments of one TCP segment, the first carrying the header.
send() {
  for w in first second; do
    H=$(python3 /src/lab/mkfrag.py "$2" "$3" "$4" "$5" $w tcp)
    L=$(( ${#H} / 2 - 1 ))
    vppctl packet-generator new "name f$6$w limit 1 node ip4-input interface $1 \
        size ${L}-${L} data { hex $H }" >/dev/null
  done
  vppctl packet-generator enable >/dev/null; sleep 2
  vppctl packet-generator delete "f$6first" >/dev/null 2>&1
  vppctl packet-generator delete "f$6second" >/dev/null 2>&1
}

echo "=========== subscriber -> server: the segment in two fragments ==========="
vppctl clear trace >/dev/null; vppctl trace add pg-input 6 >/dev/null
send pg0 100.64.0.5 8.8.8.8 12345 53 up
IN_TRACE=$(vppctl show trace)
IN_ALIVE=$(vppctl show version 2>&1)
kill -0 "$VPP_PID" 2>/dev/null && IN_PID=$VPP_PID || IN_PID=

echo "=========== server -> subscriber: the reply in two fragments ==========="
# The public address and port the first segment opened, read off its trace.
PUB=$(printf '%s\n' "$IN_TRACE" | grep -oE "> 200\.150\.0\.[0-9]+:[0-9]+" | head -1 | tr -d '> ')
echo "  session opened: ${PUB:-none}"
vppctl clear trace >/dev/null; vppctl trace add pg-input 6 >/dev/null
if [ -n "$PUB" ]; then
  send pg1 8.8.8.8 "${PUB%:*}" 53 "${PUB#*:}" down
fi
OUT_TRACE=$(vppctl show trace)
kill -0 "$VPP_PID" 2>/dev/null && OUT_PID=$VPP_PID || OUT_PID=

echo
echo "=========== VERDICT ==========="
. /src/lab/verdict.sh
expect_in "the dataplane answers after the subscriber's fragments" "vpp" "$IN_ALIVE"
expect "and it is the same process, not one started again" \
  test -n "$IN_PID" -a "$IN_PID" = "$VPP_PID"
expect_in "the subscriber's second fragment was recognised" \
  "[non-first fragment]" "$IN_TRACE"
expect "a session was opened" test -n "$PUB"
expect "the same process is up after the server's fragments too" \
  test -n "$OUT_PID" -a "$OUT_PID" = "$VPP_PID"
expect_in "the server's second fragment was translated back" \
  "BPA out2in" "$OUT_TRACE"
expect_not_in "and the log holds no signal" "received signal" \
  "$(cat /tmp/vpp.log 2>/dev/null)"
verdict
