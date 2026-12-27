#!/bin/sh
# RSVP-TE: a label switched path signalled by prisma-routing-rsvp, with traffic through VPP (#739, stage 6 of #731).
. /src/lab/lib.sh   # startup_conf, use_binary_api
. /src/lab/verdict.sh
#
#   [host] 10.7.7.2 --- 10.7.7.1 [VPP "Prisma" = head end] 10.0.0.1 --- 10.0.0.2 [M, transit] 10.0.1.1 --- 10.0.1.2 [T, tail, lo 10.8.8.8]
#
# Three copies of the same daemon, one in each place, and no other RSVP anywhere:
# FRR has none. The head is told to build a tunnel to 10.0.1.2 through 10.0.0.2
# and to steer 10.8.8.8/32 into it. It sends a Path, M passes it on, T answers
# with a Resv that asks for implicit null (M pops: the penultimate hop), M answers
# with the label it allocated, and the head writes `encap mpls <label>` in the
# KERNEL's table, which linux_nl gives to VPP. A packet from the host for 10.8.8.8
# has to leave VPP under that label, M has to pop it and T has to get a plain IP
# packet. Then the tunnel is taken out of the configuration and everything it
# wrote has to go.
#
# `off` gives the head no tunnel: the same checks run and have to go red.
# OFF-RED-AT-LEAST: 4
set -u
MODE=${1:-on}
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
mkpair() { ip link add "$1" type veth peer name "$2" 2>/dev/null; [ -n "${3:-}" ] && ip link set "$2" netns "$3"; }
for ns in M T host; do ip netns add $ns 2>/dev/null; ip netns exec $ns ip link set lo up; done
mkpair veth-vpp veth-m0 M
mkpair veth-m1 veth-t0 T; ip link set veth-m1 netns M
mkpair veth-vpph veth-h host
ip link set veth-vpp up; ip link set veth-vpph up
# The kernel end of a veth that VPP holds answers ARP with its own MAC ("l3 mac mismatch").
sysctl -qw net.ipv4.conf.veth-vpp.arp_ignore=8 net.ipv4.conf.veth-vpph.arp_ignore=8
ip netns exec M ip addr add 10.0.0.2/24 dev veth-m0
ip netns exec M ip addr add 10.0.1.1/24 dev veth-m1
ip netns exec T ip addr add 10.0.1.2/24 dev veth-t0
ip netns exec T ip addr add 10.8.8.8/32 dev lo
ip netns exec host ip addr add 10.7.7.2/24 dev veth-h
ip netns exec M ip link set veth-m0 up; ip netns exec M ip link set veth-m1 up
ip netns exec T ip link set veth-t0 up
ip netns exec host ip link set veth-h up
ip netns exec host ip route add default via 10.7.7.1
ip netns exec M sysctl -qw net.ipv4.ip_forward=1 net.mpls.platform_labels=2000
ip netns exec M sysctl -qw net.mpls.conf.veth-m0.input=1 net.mpls.conf.veth-m1.input=1
ip netns exec T sysctl -qw net.ipv4.ip_forward=1
# The way back for the reply, which is ordinary IP.
ip netns exec M ip route add 10.7.7.0/24 via 10.0.0.1
ip netns exec T ip route add 10.7.7.0/24 via 10.0.1.1
sysctl -qw net.mpls.platform_labels=2000
sysctl -p /src/appliance/etc/sysctl.conf >/dev/null 2>&1 || true

vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 &
n=0; until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -25 /tmp/vpp.log; exit 1; }
use_binary_api
HX="python3 /src/src/prismash/prismash.py"
vppctl create host-interface name veth-vpp >/dev/null; vppctl set interface state host-veth-vpp up
vppctl create host-interface name veth-vpph >/dev/null; vppctl set interface state host-veth-vpph up
$HX -c configure -c "interface host-veth-vpp" -c "linux-name vppwan0" -c exit \
    -c "interface host-veth-vpph" -c "linux-name vppwan1" -c exit -c commit 2>&1 | tail -1 | sed 's/^/  pair: /'
vppctl set interface mtu 1500 host-veth-vpp
vppctl set interface ip address host-veth-vpp 10.0.0.1/24
vppctl set interface ip address host-veth-vpph 10.7.7.1/24
vppctl mpls table add 0 >/dev/null 2>&1; vppctl set interface mpls host-veth-vpp enable
ip link set vppwan0 up; ip link set vppwan1 up
sleep 2
ip netns exec M ping -c 1 -W 1 10.0.0.1 >/dev/null 2>&1

RSVP=/src/appliance/prisma-routing-rsvp
export PRISMA_RSVP_CONFIG PRISMA_RSVP_STATE PRISMA_RSVP_DEBUG=1
printf '{"router-id": "10.0.0.2", "label-base": 1000}\n' > /tmp/m.json
printf '{"router-id": "10.0.1.2"}\n' > /tmp/t.json
if [ "$MODE" = off ]; then
  printf '{"router-id": "10.0.0.1"}\n' > /tmp/h.json
else
  printf '{"router-id": "10.0.0.1", "tunnels": [{"name": "to-tail", "destination": "10.0.1.2", "hops": ["10.0.0.2", "10.0.1.2"], "prefixes": ["10.8.8.8/32"], "refresh": 3}]}\n' > /tmp/h.json
fi
ip netns exec M env PRISMA_RSVP_CONFIG=/tmp/m.json PRISMA_RSVP_STATE=/tmp/m-state.json python3 $RSVP > /tmp/m.log 2>&1 &
ip netns exec T env PRISMA_RSVP_CONFIG=/tmp/t.json PRISMA_RSVP_STATE=/tmp/t-state.json python3 $RSVP > /tmp/t.log 2>&1 &
sleep 1
env PRISMA_RSVP_CONFIG=/tmp/h.json PRISMA_RSVP_STATE=/tmp/h-state.json python3 $RSVP > /tmp/h.log 2>&1 &

wait_for() { _t=$1; shift; _i=0; until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done; }
state_of() { python3 -c "import json,sys; d=json.load(open('$1')); print(' '.join(f\"{x['name']}:{x['role']}:{x['state']}:in={x['in']}:out={x['out']}\" for x in d))" 2>/dev/null; }

vppctl clear trace >/dev/null 2>&1; vppctl trace add virtio-input 10 >/dev/null 2>&1
ip netns exec M timeout 8 tcpdump -l -nn -e -i veth-m0 -c 6 'ip proto 46' > /tmp/rsvpM.txt 2>&1 &
timeout 8 tcpdump -l -nn -e -i veth-vpp -c 6 'ip proto 46' > /tmp/rsvpV.txt 2>&1 &
timeout 8 tcpdump -l -nn -e -i vppwan0 -c 6 'ip proto 46' > /tmp/rsvpK.txt 2>&1 &
sleep 5
echo "  DIAG rsvp at M's port:"; cat /tmp/rsvpM.txt | cut -c1-200 | sed 's/^/    /'
echo "  DIAG rsvp at the box's port:"; cat /tmp/rsvpV.txt | cut -c1-200 | sed 's/^/    /'
echo "  DIAG rsvp at the kernel's tap vppwan0:"; cat /tmp/rsvpK.txt | cut -c1-200 | sed 's/^/    /'
echo "  DIAG head route: $(ip route get 10.0.0.2 2>&1 | head -1)"
echo "  DIAG trace:"; vppctl show trace 2>&1 | grep -vE "^\s*$" | head -40 | cut -c1-180 | sed 's/^/    /'
echo "  DIAG interfaces:"; vppctl show interface 2>&1 | grep -E "^[a-z]|rx packets|tx packets|drops|punt" | head -30 | sed 's/^/    /'
echo "  DIAG nodes:"; vppctl show node virtio-input 2>&1 | head -3 | sed 's/^/    /'
echo "  DIAG vpp errors:"; vppctl show errors 2>&1 | head -40 | sed 's/^/    /'
echo "=== the tunnel ==="
wait_for 20 sh -c 'grep -q ":up:" /tmp/h-state.json 2>/dev/null || python3 -c "import json,sys; sys.exit(0 if any(x[\"state\"]==\"up\" for x in json.load(open(\"/tmp/h-state.json\"))) else 1)"'
echo "    head: $(state_of /tmp/h-state.json)"
echo "    M   : $(state_of /tmp/m-state.json)"
echo "    T   : $(state_of /tmp/t-state.json)"
expect_in "the head's tunnel is up with a label from M" ":ingress:up:" "$(state_of /tmp/h-state.json)"
expect_in "M holds the LSP as a transit" ":transit:up:" "$(state_of /tmp/m-state.json)"
expect_in "T holds it as the egress" ":egress:up:" "$(state_of /tmp/t-state.json)"
LBL=$(state_of /tmp/h-state.json | sed -n 's/.*out=\([0-9]*\).*/\1/p')
KR=$(ip route show 10.8.8.8/32 2>&1)
echo "    kernel: $KR"
expect_in "the head wrote a route with the label M gave (${LBL:-none})" "encap mpls  ${LBL:-x} " "$KR"
MR=$(ip netns exec M ip -f mpls route show 2>&1)
echo "    M mpls: $MR"
expect_in "M pops that label toward T (the penultimate hop)" "${LBL:-x} via inet 10.0.1.2" "$MR"
sleep 2
FIB=$(vppctl show ip fib 10.8.8.8/32 2>&1)
echo "$FIB" | grep -E "mpls-label|labels:" | sed 's/^/    VPP: /'
expect_in "VPP's FIB has the label for 10.8.8.8/32" "[${LBL:-x}:64:" "$FIB"

echo "=== a packet through the LSP ==="
ip netns exec host ping -c 2 -W 2 -i 0.3 10.8.8.8 >/dev/null 2>&1
ip netns exec M timeout 10 tcpdump -l -nn -e -Q in -i veth-m0 -c 3 'mpls' > /tmp/capM.txt 2>/dev/null &
CM=$!
ip netns exec T timeout 10 tcpdump -l -nn -e -Q in -i veth-t0 -c 3 'icmp' > /tmp/capT.txt 2>/dev/null &
CT=$!
sleep 1
ip netns exec host ping -c 4 -W 2 -i 0.4 10.8.8.8 > /tmp/ping.txt 2>&1
sleep 1; kill $CM $CT 2>/dev/null; wait $CM $CT 2>/dev/null
expect_in "the host reaches 10.8.8.8 through the LSP" " 0% packet loss" "$(cat /tmp/ping.txt)"
echo "    at M: $(head -1 /tmp/capM.txt | cut -c1-200)"
echo "    at T: $(head -1 /tmp/capT.txt | cut -c1-200)"
expect_in "VPP put the label on the wire (M saw it)" "label ${LBL:-x}," "$(cat /tmp/capM.txt)"
expect_not_in "and M popped it: T got plain IP" "MPLS" "$(cat /tmp/capT.txt)"

if [ "$MODE" = on ]; then
  echo "=== the soft state is kept ==="
  sleep 12
  expect_in "after four refreshes the tunnel is still up" ":ingress:up:" "$(state_of /tmp/h-state.json)"
  expect_in "and M still holds it" ":transit:up:" "$(state_of /tmp/m-state.json)"
  echo "=== the tunnel removed ==="
  printf '{"router-id": "10.0.0.1"}\n' > /tmp/h.json
  wait_for 15 sh -c '! ip route show 10.8.8.8/32 | grep -q encap'
  expect_not_in "the head's route is gone" "encap" "$(ip route show 10.8.8.8/32 2>&1)"
  wait_for 15 sh -c "! ip netns exec M ip -f mpls route show | grep -q 'via inet 10.0.1.2'"
  expect_not_in "M's label is gone (the PathTear reached it)" "via inet" "$(ip netns exec M ip -f mpls route show 2>&1)"
  sleep 2
  expect_not_in "and VPP lost the label (a stale label is a leak)" "mpls-label" "$(vppctl show ip fib 10.8.8.8/32 2>&1)"
fi
echo "--- logs"; for f in h m t; do echo "  $f:"; tail -6 /tmp/$f.log | sed 's/^/    /'; done
verdict
