#!/bin/sh
# VPP pushes a label onto an IPv6 packet when the kernel's route says so (#731, stage 4).
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
. /src/lab/verdict.sh
# Whether VPP pushes a label onto an IPv6 packet when the KERNEL's route says so:
# `ip -6 route ... encap mpls <label> via <v6 next hop>`, which is what zebra
# writes for an IPv6 route learned with a label. Linux takes no IPv4 next hop on
# an IPv6 route ("IPv6 does not support RTA_VIA attribute", measured), so a 6PE
# route - an IPv6 prefix whose next hop is an IPv4 LSP - cannot be written to
# the kernel at all; this lab is about the half that can.
#
#   [host] 2001:db8:7::2 --- [VPP "Prisma"] --- [P] --- [far, lo 2001:db8:8::8]
#
# P pops label 100 and forwards the IPv6 packet on; the capture on P's port reads
# what VPP put on the wire.
#
# `off` leaves the route unlabelled: the same checks run and have to go red.
# OFF-RED-AT-LEAST: 2
set -u
MODE=${1:-on}
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src

mkpair() {  # mkpair <a> <b> <ns of b>
  ip link add "$1" type veth peer name "$2" 2>/dev/null
  [ -n "${3:-}" ] && ip link set "$2" netns "$3"
}
for ns in P far host; do ip netns add $ns 2>/dev/null; ip netns exec $ns ip link set lo up; done

mkpair veth-vpp veth-p0 P
mkpair veth-p1 veth-f0 far; ip link set veth-p1 netns P
mkpair veth-vpph veth-h host
ip link set veth-vpp up; ip link set veth-vpph up

ip netns exec P ip addr add 10.0.0.2/24 dev veth-p0
ip netns exec P ip addr add 10.0.1.1/24 dev veth-p1
ip netns exec far ip addr add 10.0.1.2/24 dev veth-f0
ip netns exec far ip addr add 10.8.8.8/32 dev lo
ip netns exec host ip addr add 10.7.7.2/24 dev veth-h
# Named, not listed: inside a namespace /sys/class/net still shows the HOST's
# interfaces (sysfs is not remounted), so a loop over it tries to raise ens18.
ip netns exec P ip link set veth-p0 up; ip netns exec P ip link set veth-p1 up
ip netns exec far ip link set veth-f0 up
ip netns exec host ip link set veth-h up
ip netns exec host ip route add default via 10.7.7.1
ip netns exec P sysctl -qw net.ipv4.ip_forward=1
ip netns exec far sysctl -qw net.ipv4.ip_forward=1
# The KERNEL's label forwarding, per namespace. The box's own kernel has no
# forwarding to do (VPP does), but zebra there still needs MPLS to install into.
for ns in P far; do ip netns exec $ns sysctl -qw net.mpls.platform_labels=1000; done
ip netns exec P sysctl -qw net.mpls.conf.veth-p0.input=1 net.mpls.conf.veth-p1.input=1
ip netns exec far sysctl -qw net.mpls.conf.veth-f0.input=1
sysctl -qw net.mpls.platform_labels=1000
sysctl -p /src/appliance/etc/sysctl.conf >/dev/null 2>&1 || true

vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 &
n=0; until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -25 /tmp/vpp.log; exit 1; }
use_binary_api
HX="python3 /src/src/prismash/prismash.py"
vppctl create host-interface name veth-vpp >/dev/null
vppctl set interface state host-veth-vpp up
$HX -c "configure" -c "interface host-veth-vpp" -c "linux-name vppwan0" -c "exit" -c "commit" 2>&1 | tail -1 | sed 's/^/  pair: /'
vppctl set interface mtu 1500 host-veth-vpp
vppctl set interface ip address host-veth-vpp 10.0.0.1/24
vppctl create host-interface name veth-vpph >/dev/null
vppctl set interface state host-veth-vpph up
# The subscriber side gets its pair like the LSR side does. Without one the
# box's zebra has never heard of 10.7.7.0/24, so LDP advertises no label for
# it: P allocated one anyway, far pushed it on the reply, and P had no route
# for it and dropped. A routed interface with no pair is invisible to FRR,
# which is what the product's own pairs exist to prevent.
$HX -c "configure" -c "interface host-veth-vpph" -c "linux-name vppwan1" -c "exit" -c "commit" 2>&1 | tail -1 | sed 's/^/  pair: /'
ip link set vppwan1 up 2>/dev/null
# The address goes on AFTER the pair, as for vppwan0: linux_cp mirrors a change
# of address onto the pair, and does not copy one that was there before. Done the
# other way round the kernel had no 10.7.7.1, zebra had no connected prefix and
# the box advertised no label for the subscriber network.
vppctl set interface ip address host-veth-vpph 10.7.7.1/24
sleep 1
echo "  vppwan1 in the kernel: $(ip -4 -br addr show vppwan1 2>&1 | head -1)"
# What the box has to do to carry a label: VPP's own switch for it on the port
# that faces the LSR. The kernel side is the sysctl above. NOT enabled on the
# host-facing port: no label is expected there.
vppctl mpls table add 0 2>&1 | head -1
vppctl set interface mpls host-veth-vpp enable
ip link set vppwan0 up
sysctl -qw net.mpls.conf.vppwan0.input=1
echo "  vppwan0 kernel mpls input: $(cat /proc/sys/net/mpls/conf/vppwan0/input 2>&1)"


# IPv6 on every link. The box's addresses go on AFTER its pairs, as for IPv4:
# linux_cp mirrors a change of address, not one that was there before.
vppctl set interface ip address host-veth-vpp 2001:db8:a::1/64
vppctl set interface ip address host-veth-vpph 2001:db8:7::1/64
ip netns exec P ip -6 addr add 2001:db8:a::2/64 dev veth-p0 nodad
ip netns exec P ip -6 addr add 2001:db8:b::1/64 dev veth-p1 nodad
ip netns exec far ip -6 addr add 2001:db8:b::2/64 dev veth-f0 nodad
ip netns exec far ip -6 addr add 2001:db8:8::8/128 dev lo nodad
ip netns exec host ip -6 addr add 2001:db8:7::2/64 dev veth-h nodad
ip netns exec host ip -6 route add default via 2001:db8:7::1
for ns in P far; do ip netns exec $ns sysctl -qw net.ipv6.conf.all.forwarding=1; done
ip netns exec P ip -6 route add 2001:db8:8::8/128 via 2001:db8:b::2
ip netns exec P ip -6 route add 2001:db8:7::/64 via 2001:db8:a::1
ip netns exec far ip -6 route add 2001:db8:7::/64 via 2001:db8:b::1
# P pops label 100 and hands the IPv6 packet to far.
ip netns exec P ip -f mpls route add 100 via inet6 2001:db8:b::2 dev veth-p1
sleep 2
echo "  vppwan0 in the kernel: $(ip -6 -br addr show vppwan0 2>&1 | head -1)"

wait_for() {  # wait_for <seconds> <command...>
  _t=$1; shift; _i=0
  until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done
}

echo "=== the route the kernel holds, the way zebra writes a 6PE one ==="
if [ "$MODE" = on ]; then
  ip -6 route add 2001:db8:8::8/128 encap mpls 100 via 2001:db8:a::2 dev vppwan0 2>&1 | head -2 | sed 's/^/    ip: /'
else
  ip -6 route add 2001:db8:8::8/128 via 2001:db8:a::2 dev vppwan0 2>&1 | head -2 | sed 's/^/    ip: /'
fi
KR=$(ip -6 route show 2001:db8:8::8/128)
echo "    kernel: $KR"
expect_in "the kernel has an encap mpls route for the IPv6 prefix" "encap mpls" "$KR"
sleep 2
echo "  VPP's FIB:"; vppctl show ip6 fib 2001:db8:8::8/128 2>&1 | head -8 | cut -c1-200 | sed 's/^/    /'

echo "=== a packet through the LSP ==="
ip netns exec host ping -6 -c 2 -W 2 -i 0.3 2001:db8:8::8 >/dev/null 2>&1
rm -f /tmp/cap.txt
ip netns exec P timeout 12 tcpdump -l -nn -e -Q in -i veth-p0 -c 1 'mpls or icmp6' > /tmp/cap.txt 2>/dev/null &
CAP=$!
sleep 1
ip netns exec host ping -6 -c 4 -W 2 -i 0.4 2001:db8:8::8 > /tmp/ping.txt 2>&1
wait $CAP
tail -3 /tmp/ping.txt | sed 's/^/    ping: /'
cut -c1-170 /tmp/cap.txt | sed 's/^/    wire: /'
expect_in "the host reaches the IPv6 prefix through the LSP" " 0% packet loss" "$(cat /tmp/ping.txt)"
expect_in "and VPP put a LABEL on the wire for it" "MPLS" "$(cat /tmp/cap.txt)"
expect_in "and it is the label the route says (100)" "label 100" "$(cat /tmp/cap.txt)"
if [ "$VERDICT_FAILURES" -gt 0 ]; then
  echo "=== DIAG ==="
  vppctl show ip6 neighbors 2>&1 | head -6 | sed 's/^/    /'
  vppctl show ip6 fib 2001:db8:8::8/128 2>&1 | head -10 | cut -c1-200 | sed 's/^/    /'
  vppctl show mpls interface 2>&1 | head -3 | sed 's/^/    /'
  vppctl show errors 2>&1 | grep -iE "ip6|mpls|drop" | head -8 | sed 's/^/    /'
  ip -6 route show | head -8 | sed 's/^/    kernel: /'
  ip netns exec P ip -f mpls route show | sed 's/^/    P: /'
fi
verdict
