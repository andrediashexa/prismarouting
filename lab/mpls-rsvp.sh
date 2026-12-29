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
export PRISMA_RSVP_CONFIG PRISMA_RSVP_STATE
printf '{"router-id": "10.0.0.2", "label-base": 1000}\n' > /tmp/m.json
printf '{"router-id": "10.0.1.2"}\n' > /tmp/t.json
# The head's tunnel is configured the way an operator does it, in the VTY, which
# writes the file the daemon reads (#740). Off mode leaves the VTY out.
printf '{"router-id": "10.0.0.1"}\n' > /tmp/h.json
if [ "$MODE" != off ]; then
  PRISMA_RSVP_CONFIG=/tmp/h.json $HX -c configure \
    -c "mpls traffic-eng router-id 10.0.0.1" \
    -c "mpls traffic-eng tunnel to-tail destination 10.0.1.2" \
    -c "mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2" \
    -c "mpls traffic-eng tunnel to-tail steer 10.8.8.8/32" \
    -c "mpls traffic-eng tunnel to-tail refresh 3" \
    -c commit 2>&1 | tail -3 | sed 's/^/  vty: /'
  echo "  rsvp.json: $(tr -d '\n ' < /tmp/h.json | cut -c1-200)"
fi
ip netns exec M env PRISMA_RSVP_CONFIG=/tmp/m.json PRISMA_RSVP_STATE=/tmp/m-state.json python3 $RSVP > /tmp/m.log 2>&1 &
ip netns exec T env PRISMA_RSVP_CONFIG=/tmp/t.json PRISMA_RSVP_STATE=/tmp/t-state.json python3 $RSVP > /tmp/t.log 2>&1 &
sleep 1
env PRISMA_RSVP_CONFIG=/tmp/h.json PRISMA_RSVP_STATE=/tmp/h-state.json python3 $RSVP > /tmp/h.log 2>&1 &

wait_for() { _t=$1; shift; _i=0; until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done; }
state_of() { python3 -c "import json,sys; d=json.load(open('$1')); print(' '.join(f\"{x['name']}:{x['role']}:{x['state']}:in={x['in']}:out={x['out']}\" for x in d))" 2>/dev/null; }

echo "=== the tunnel ==="
wait_for 20 sh -c 'grep -q ":up:" /tmp/h-state.json 2>/dev/null || python3 -c "import json,sys; sys.exit(0 if any(x[\"state\"]==\"up\" for x in json.load(open(\"/tmp/h-state.json\"))) else 1)"'
echo "    head: $(state_of /tmp/h-state.json)"
echo "    M   : $(state_of /tmp/m-state.json)"
echo "    T   : $(state_of /tmp/t-state.json)"
expect_in "the head's tunnel is up with a label from M" ":ingress:up:" "$(state_of /tmp/h-state.json)"
expect_in "M holds the LSP as a transit" ":transit:up:" "$(state_of /tmp/m-state.json)"
expect_in "T holds it as the egress" ":egress:up:" "$(state_of /tmp/t-state.json)"
SCREEN=$(PRISMA_RSVP_STATE=/tmp/h-state.json $HX -c "show mpls traffic-eng tunnel" 2>&1)
echo "$SCREEN" | sed 's/^/    screen: /'
expect_in "the VTY shows the tunnel at its head, with the next hop" "ingress" "$SCREEN"
expect_in "and the next hop it signals through" "10.0.0.2" "$SCREEN"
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
  # A LABEL IS WITHDRAWN BY SILENCE TOO. Everything below is a neighbour that
  # says nothing: no PathTear, no ResvTear. RFC 2205 3.7 gives the head
  # (3 + 0.5) * 1.5 * refresh to notice, 15.75 s at the 3 s set here, and a head
  # that goes on pushing the label sends the traffic to nobody.
  labels_of() { ip netns exec "$1" ip -f mpls route show 2>/dev/null | grep -c "via inet"; }
  echo "=== M's daemon dies without a word ==="
  _t0=$(date +%s); kill -9 "$(ps -eo pid,args | awk '/python3 .*prisma-routing-rsvp/ {print $1}' | while read -r p; do
    grep -qz 'PRISMA_RSVP_STATE=/tmp/m-state.json' "/proc/$p/environ" 2>/dev/null && echo "$p"; done | head -1)"
  wait_for 40 sh -c '! ip route show 10.8.8.8/32 | grep -q encap'
  _t=$(($(date +%s) - _t0)); echo "    the head let go after $_t s"
  expect_not_in "the head takes its route back by itself" "encap" "$(ip route show 10.8.8.8/32 2>&1)"
  expect "within the lifetime of the state, 16 s, and a refresh ($_t s)" test "$_t" -le 20
  sleep 2
  expect_not_in "and VPP lost the label" "mpls-label" "$(vppctl show ip fib 10.8.8.8/32 2>&1)"
  expect_not_in "the VTY does not say the tunnel is up" " up " "$(PRISMA_RSVP_STATE=/tmp/h-state.json $HX -c "show mpls traffic-eng tunnel" 2>&1)"
  echo "=== M's daemon starts again ==="
  ip netns exec M env PRISMA_RSVP_CONFIG=/tmp/m.json PRISMA_RSVP_STATE=/tmp/m-state.json python3 $RSVP >> /tmp/m.log 2>&1 &
  wait_for 40 sh -c 'ip route show 10.8.8.8/32 | grep -q encap'
  sleep 2; ip netns exec host ping -c 4 -W 2 -i 0.4 10.8.8.8 > /tmp/ping3.txt 2>&1
  echo "    head: $(state_of /tmp/h-state.json); M's labels: $(ip netns exec M ip -f mpls route show | tr '\n' ';')"
  expect_in "the tunnel comes back by itself" ":ingress:up:" "$(state_of /tmp/h-state.json)"
  expect_in "with traffic" " 0% packet loss" "$(cat /tmp/ping3.txt)"
  expect "and M holds one label for it, not the dead daemon's too ($(labels_of M))" test "$(labels_of M)" = 1
  echo "=== the link to M goes down, and comes back ==="
  ip netns exec M ip link set veth-m0 down
  wait_for 40 sh -c '! ip route show 10.8.8.8/32 | grep -q encap'
  expect_not_in "the head's route goes" "encap" "$(ip route show 10.8.8.8/32 2>&1)"
  sleep 2; expect_not_in "and VPP's label" "mpls-label" "$(vppctl show ip fib 10.8.8.8/32 2>&1)"
  ip netns exec M ip link set veth-m0 up; sleep 1
  ip netns exec M ip route replace 10.7.7.0/24 via 10.0.0.1
  wait_for 60 sh -c 'ip route show 10.8.8.8/32 | grep -q encap'
  sleep 2; ip netns exec host ping -c 2 -W 1 10.8.8.8 >/dev/null 2>&1; ip netns exec host ping -c 4 -W 2 -i 0.4 10.8.8.8 > /tmp/ping4.txt 2>&1
  echo "    head: $(state_of /tmp/h-state.json)"
  expect_in "and the tunnel carries traffic again" " 0% packet loss" "$(cat /tmp/ping4.txt)"
  echo "=== the tunnel removed, in the VTY ==="
  PRISMA_RSVP_CONFIG=/tmp/h.json $HX -c configure \
    -c "no mpls traffic-eng tunnel to-tail" -c commit 2>&1 | tail -3 | sed 's/^/  vty: /'
  echo "  rsvp.json: $(tr -d '\n ' < /tmp/h.json | cut -c1-200)"
  wait_for 15 sh -c '! ip route show 10.8.8.8/32 | grep -q encap'
  expect_not_in "the head's route is gone" "encap" "$(ip route show 10.8.8.8/32 2>&1)"
  wait_for 15 sh -c "! ip netns exec M ip -f mpls route show | grep -q 'via inet 10.0.1.2'"
  expect_not_in "M's label is gone (the PathTear reached it)" "via inet" "$(ip netns exec M ip -f mpls route show 2>&1)"
  sleep 2
  expect_not_in "and VPP lost the label (a stale label is a leak)" "mpls-label" "$(vppctl show ip fib 10.8.8.8/32 2>&1)"
fi
echo "--- logs"; for f in h m t; do echo "  $f:"; tail -6 /tmp/$f.log | sed 's/^/    /'; done
verdict
