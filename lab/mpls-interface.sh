#!/bin/sh
# `mpls` on an interface: the box carries a label when the statement is there,
# and only then (#733, stage 1 of #731).
. /src/lab/lib.sh   # startup_conf, use_binary_api
. /src/lab/verdict.sh
#
#   [A] 10.1.0.2 --- 10.1.0.1 [VPP "Prisma"] 10.2.0.1 --- 10.2.0.2 [B]
#                    host-veth-a, pair va0           host-veth-b
#
# A pushes label 100 on what it sends to 10.9.9.9 (its own kernel does it). The
# box has one static label route: 100 swaps to 200 out of host-veth-b. What
# B's port receives, read with tcpdump -Q in, is what VPP sent.
#
# The statement is the only thing that changes between the phases, so every
# difference is the statement's: the dataplane's half AND the kernel's, read
# through `show running-config` the way an operator reads them, then through
# the kernel's own switch, then on the wire.
#
# `off` never types `mpls`, and the checks that say the box carries labels go
# red; the checks that say it does not stay green, which is correct: the box
# was never told to.
# OFF-RED-AT-LEAST: 3
set -u
MODE=${1:-on}
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src

for ns in A B; do ip netns add $ns 2>/dev/null; ip netns exec $ns ip link set lo up; done
ip link add veth-a type veth peer name veth-a0; ip link set veth-a0 netns A
ip link add veth-b type veth peer name veth-b0; ip link set veth-b0 netns B
ip link set veth-a up; ip link set veth-b up
# The kernel end of each veth is only the wire VPP's af-packet reads. The box's
# kernel owns 10.1.0.1 (linux_cp mirrors VPP's address onto the pair), so by
# default it ANSWERS A's ARP on veth-a with veth-a's own MAC, A sends the frame
# to that, and VPP drops it as "l3 mac mismatch": five runs found that, by
# trace. A real card is the dataplane's and has no kernel netdev to answer.
sysctl -qw net.ipv4.conf.veth-a.arp_ignore=8 net.ipv4.conf.veth-b.arp_ignore=8
ip netns exec A ip addr add 10.1.0.2/24 dev veth-a0; ip netns exec A ip link set veth-a0 up
ip netns exec B ip addr add 10.2.0.2/24 dev veth-b0; ip netns exec B ip link set veth-b0 up
ip netns exec A sysctl -qw net.mpls.platform_labels=1000
# A's kernel pushes label 100 on what it sends to 10.9.9.9.
ip netns exec A ip route add 10.9.9.9/32 encap mpls 100 via 10.1.0.1 dev veth-a0
# The label table comes from the appliance's own sysctl file, as on a box.
sysctl -p /src/appliance/etc/sysctl.conf >/dev/null 2>&1 || true
echo "  platform_labels: $(cat /proc/sys/net/mpls/platform_labels)"

vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 &
n=0; until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -25 /tmp/vpp.log; exit 1; }
use_binary_api
HX="python3 /src/src/prismash/prismash.py"
vppctl create host-interface name veth-a >/dev/null
vppctl create host-interface name veth-b >/dev/null
vppctl set interface state host-veth-a up
vppctl set interface state host-veth-b up
# A pair for the port that faces A, so the kernel half exists to be asserted.
# The address after the pair, for the reason lab/mpls-ldp.sh gives.
$HX -c "configure" -c "interface host-veth-a" -c "linux-name va0" -c "exit" -c "commit" 2>&1 | tail -1 | sed 's/^/  pair: /'
ip link set va0 up 2>/dev/null
vppctl set interface ip address host-veth-a 10.1.0.1/24
vppctl set interface ip address host-veth-b 10.2.0.1/24
# The one static label route: 100 swaps to 200 toward B.
vppctl mpls table add 0 2>&1 | head -1
vppctl set interface mpls host-veth-b enable
vppctl mpls local-label add eos 100 via 10.2.0.2 host-veth-b out-labels 200 2>&1 | head -2
sleep 1

running() { $HX -c "show running-config interface host-veth-a" 2>&1; }
kin() { cat /proc/sys/net/mpls/conf/va0/input 2>/dev/null || echo none; }
# What reaches B's port after A sent labelled packets: the labels, one a line.
wire() {
  rm -f /tmp/cap.txt
  ip netns exec B timeout 8 tcpdump -l -nn -e -Q in -i veth-b0 -c 1 mpls > /tmp/cap.txt 2>/dev/null &
  _c=$!
  sleep 1
  ip netns exec A ping -c 6 -W 1 -i 0.3 10.9.9.9 >/dev/null 2>&1
  wait $_c
  cut -c1-170 /tmp/cap.txt
}
diag() {
  echo "  -- diag: what the box has for label 100, and what it dropped"
  vppctl show mpls fib 100 2>&1 | sed 's/^/    /' | head -8
  vppctl show errors 2>&1 | grep -i "mpls\|drop" | sed 's/^/    /' | head -6
  echo "    kernel input va0: $(kin)"
  echo "  -- diag: what A put on its port (label 100 expected), and what VPP counted"
  ip netns exec A timeout 5 tcpdump -l -nn -e -Q out -i veth-a0 -c 2 > /tmp/aout.txt 2>/dev/null &
  _a=$!; sleep 1
  ip netns exec A ping -c 3 -W 1 -i 0.3 10.9.9.9 >/dev/null 2>&1; wait $_a
  cut -c1-170 /tmp/aout.txt | sed 's/^/    A out: /'
  ip netns exec A ip route show 10.9.9.9 | sed 's/^/    A route: /'
  ip netns exec A ip neigh show | sed 's/^/    A neigh: /'
  vppctl show interface host-veth-a 2>&1 | sed 's/^/    /' | head -12
  echo "    MACs: va0 $(cat /sys/class/net/va0/address)  veth-a $(cat /sys/class/net/veth-a/address)  VPP $(vppctl show hardware-interfaces host-veth-a 2>&1 | awk '/Ethernet address/ {print $3}')"
  vppctl clear trace >/dev/null 2>&1; vppctl trace add af-packet-input 20 >/dev/null 2>&1
  ip netns exec A ping -c 3 -W 1 -i 0.3 10.9.9.9 >/dev/null 2>&1
  sleep 1
  vppctl show trace 2>&1 | sed 's/^/    trace: /' | head -40
  vppctl show errors 2>&1 | grep -i "mpls\|mismatch\|unknown\|no route\|drop" | sed 's/^/    /' | head -14
}

echo "=== the statement ==="
if [ "$MODE" = on ]; then
  $HX -c "configure" -c "interface host-veth-a" -c "mpls" -c "exit" -c "commit" 2>&1 | sed 's/^/  commit: /'
fi
R=$(running)
expect_in "show running-config names mpls on the interface" " mpls" "$R"
expect_in "and the kernel accepts labels on its pair" "1" "$(kin)"
W=$(wire); echo "    wire: $W"
[ -z "$W" ] && diag
expect_in "and the label is swapped, 100 in and 200 out" "label 200" "$W"

echo "=== no mpls ==="
if [ "$MODE" = on ]; then
  $HX -c "configure" -c "interface host-veth-a" -c "no mpls" -c "exit" -c "commit" 2>&1 | sed 's/^/  commit: /'
fi
R=$(running)
expect_not_in "the statement is gone from the running configuration" " mpls" "$R"
expect_in "and the kernel no longer accepts labels on the pair" "0" "$(kin)"
W=$(wire); echo "    wire: ${W:-nothing}"
expect_not_in "and a labelled packet is dropped, not forwarded" "label" "$W"

echo "=== the kernel cannot hold a label ==="
# The refusal is the point: a label table of zero makes every route zebra writes
# fail with "invalid argument", and the operator would see an LDP session that
# never forwards and no reason. Typed in both modes: it is the box's own check.
sysctl -qw net.mpls.platform_labels=0
OUT=$($HX -c "configure" -c "interface host-veth-a" -c "mpls" -c "exit" -c "commit" 2>&1)
echo "$OUT" | sed 's/^/    /' | tail -4
sysctl -qw net.mpls.platform_labels=1048575
expect_in "an empty label table is refused by name" "label table is empty" "$OUT"
expect_not_in "and the refused commit left the port without labels" " mpls" "$(running)"

echo "=== and back on ==="
if [ "$MODE" = on ]; then
  $HX -c "configure" -c "interface host-veth-a" -c "mpls" -c "exit" -c "commit" 2>&1 | sed 's/^/  commit: /'
fi
W=$(wire); echo "    wire: ${W:-nothing}"
expect_in "turned on again, the label is swapped again" "label 200" "$W"

echo "  vpp errors: $(grep -c -i 'exceeded\|error' /tmp/vpp.log)"
verdict
