#!/bin/sh
# BGP VPNv6 (RFC 4659): an IPv6 customer in a VRF at each end, over an IPv6 core (#742, stage 9 of #731).
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
. /src/lab/verdict.sh
#
#   [host] 2001:db8:7::2 --- [VPP "Prisma", vrf red] 2001:db8:a::1 --- [P] --- 2001:db8:b::2 [pe2, lo 2001:db8:ff::2, vrf red: 2001:db8:9::/64]
#
# lab/mpls-vpn.sh with IPv6 everywhere. The core has to be IPv6: FRR refuses the
# family on a session with no IPv6 address (#742). What is its own here:
#
#   * the box's label has to be looked up in the IPv6 table. The kernel writes
#     `16 dev red` for either family; prisma-routing-leaks asks bgpd which.
#   * the VRF then gets an IPv4 address and an IPv4 export with the session up,
#     and no `bgp router-id` typed. FRR 10.7.1 put the RD in the place of the
#     export RT there, and the reload could leave the new routes unexported
#     (src/prismash/vpnexport.py).
#
# `off` leaves `ipv6 vpn` unactivated: the same checks run and have to go red.
# OFF-RED-AT-LEAST: 4
set -u
MODE=${1:-on}
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
mkpair() { ip link add "$1" type veth peer name "$2" 2>/dev/null; [ -n "${3:-}" ] && ip link set "$2" netns "$3"; }
for ns in P pe2 host; do ip netns add $ns 2>/dev/null; ip netns exec $ns ip link set lo up; done
mkpair veth-vpp veth-p0 P
mkpair veth-p1 veth-e0 pe2; ip link set veth-p1 netns P
mkpair veth-vpph veth-h host
ip link set veth-vpp up; ip link set veth-vpph up
# The kernel end of a veth that VPP holds answers ARP with its own MAC ("l3 mac mismatch").
sysctl -qw net.ipv4.conf.veth-vpp.arp_ignore=8 net.ipv4.conf.veth-vpph.arp_ignore=8
ip netns exec P ip -6 addr add 2001:db8:a::2/64 dev veth-p0 nodad
ip netns exec P ip -6 addr add 2001:db8:b::1/64 dev veth-p1 nodad
ip netns exec pe2 ip -6 addr add 2001:db8:b::2/64 dev veth-e0 nodad
ip netns exec pe2 ip -6 addr add 2001:db8:ff::2/128 dev lo
ip netns exec host ip -6 addr add 2001:db8:7::2/64 dev veth-h nodad
ip netns exec P ip link set veth-p0 up; ip netns exec P ip link set veth-p1 up
ip netns exec pe2 ip link set veth-e0 up
ip netns exec host ip link set veth-h up
ip netns exec host ip -6 route add default via 2001:db8:7::1
ip netns exec P sysctl -qw net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1 net.mpls.platform_labels=1000
ip netns exec P sysctl -qw net.mpls.conf.veth-p0.input=1 net.mpls.conf.veth-p1.input=1
# pe2: its customer is a dummy device in VRF red, and the VRF takes labels.
ip netns exec pe2 sysctl -qw net.mpls.platform_labels=1000 net.mpls.conf.veth-e0.input=1 net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1
ip netns exec pe2 ip link add red type vrf table 10
ip netns exec pe2 ip link set red up
ip netns exec pe2 ip link add cust type dummy
ip netns exec pe2 ip link set cust master red
ip netns exec pe2 ip -6 addr add 2001:db8:9::1/64 dev cust nodad
ip netns exec pe2 ip link set cust up
ip netns exec pe2 sysctl -qw net.mpls.conf.red.input=1 net.ipv4.tcp_l3mdev_accept=1 net.ipv4.udp_l3mdev_accept=1
sysctl -qw net.mpls.platform_labels=1000
sysctl -p /src/appliance/etc/sysctl.conf >/dev/null 2>&1 || true

vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 &
n=0; until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -25 /tmp/vpp.log; exit 1; }
use_binary_api
HX="python3 /src/src/prismash/prismash.py"
vppctl create host-interface name veth-vpp >/dev/null; vppctl set interface state host-veth-vpp up
vppctl create host-interface name veth-vpph >/dev/null; vppctl set interface state host-veth-vpph up
# The VRF and the customer port in it, through the VTY, as an operator does it.
$HX -c configure -c "interface host-veth-vpp" -c "linux-name vppwan0" -c exit \
    -c "interface host-veth-vpph" -c "linux-name vppwan1" -c "vrf 10" -c exit \
    -c "vrf red table 10" -c commit 2>&1 | tail -2 | sed 's/^/  vty: /'
vppctl set interface mtu 1500 host-veth-vpp
vppctl set interface ip address host-veth-vpp 2001:db8:a::1/64
vppctl set interface ip address host-veth-vpph 2001:db8:7::1/64
vppctl mpls table add 0 >/dev/null 2>&1; vppctl set interface mpls host-veth-vpp enable
ip link set vppwan0 up; ip link set vppwan1 up 2>/dev/null
sysctl -qw net.mpls.conf.vppwan0.input=1 net.mpls.conf.red.input=1
sleep 2
echo "  box vrf: $(ip -br link show type vrf | tr '\n' ' ')  vppwan1: $(ip -br addr show vppwan1 | tr -s ' ')"

mkdir -p /etc/frr /var/run/frr
printf 'hostname prisma-routing\n' > /etc/frr/zebra.conf
printf 'hostname prisma-routing\n' > /etc/frr/bgpd.conf
chown -R frr:frr /var/run/frr /etc/frr
start_frr bgpd
# The static transport: the box reaches pe2's loopback through P with label 100
# (P pops it toward pe2) and pe2 reaches the box through P with label 101.
n=0; until [ -S /var/run/frr/mgmtd_fe.sock ] || [ "$n" -ge 15 ]; do sleep 1; n=$((n+1)); done
vtysh -c "configure terminal" -c "ipv6 route 2001:db8:ff::2/128 2001:db8:a::2 label 100" 2>&1 | head -2
ip netns exec P ip -f mpls route add 100 via inet6 2001:db8:b::2 dev veth-p1
ip netns exec P ip -f mpls route add 101 via inet6 2001:db8:a::1 dev veth-p0
ip netns exec P ip -6 route add 2001:db8:ff::2/128 via 2001:db8:b::2

if [ "$MODE" = off ]; then VPNACT=""; else VPNACT="activate"; fi
VPNCFG=$($HX -c configure -c "router bgp 65001" -c "bgp router-id 10.0.0.1" \
  -c "no bgp ebgp-requires-policy" -c "no bgp default ipv4-unicast" \
  -c "neighbor 2001:db8:ff::2 remote-as 65001" -c "neighbor 2001:db8:ff::2 update-source vppwan0" \
  -c "address-family ipv6 vpn" ${VPNACT:+-c "neighbor 2001:db8:ff::2 activate"} -c "exit" \
  -c commit 2>&1)
echo "$VPNCFG" | sed 's/^/  vty: /' | head -12
VRFCFG=$($HX -c configure -c "router bgp 65001 vrf red" -c "address-family ipv6 unicast" \
  -c "redistribute connected" -c "rt vpn export 65001:10" -c "rt vpn import 65001:20" \
  -c "label vpn export auto" -c "rd vpn export 65001:1" -c "export vpn" -c "import vpn" -c "exit" -c "exit" -c commit 2>&1)
echo "$VRFCFG" | sed 's/^/  vty: /' | head -12

mkdir -p /var/run/frr/pe2 /etc/frr/pe2
cat > /etc/frr/pe2/zebra.conf <<'EOF2'
hostname pe2
EOF2
cat > /etc/frr/pe2/bgpd.conf <<'EOF2'
hostname pe2
router bgp 65001
 bgp router-id 10.255.0.2
 no bgp ebgp-requires-policy
 no bgp default ipv4-unicast
 neighbor 2001:db8:a::1 remote-as 65001
 neighbor 2001:db8:a::1 update-source 2001:db8:ff::2
 !
 address-family ipv6 vpn
  neighbor 2001:db8:a::1 activate
 exit-address-family
exit
EOF2
touch /etc/frr/pe2/vtysh.conf
chown -R frr:frr /var/run/frr/pe2 /etc/frr/pe2
ip netns exec pe2 /usr/lib/frr/zebra -d -N pe2 -A 127.0.0.1 -f /etc/frr/pe2/zebra.conf
ip netns exec pe2 /usr/lib/frr/mgmtd -d -N pe2 -A 127.0.0.1
ip netns exec pe2 /usr/lib/frr/staticd -d -N pe2 -A 127.0.0.1
ip netns exec pe2 /usr/lib/frr/bgpd -d -N pe2 -A 127.0.0.1 -f /etc/frr/pe2/bgpd.conf
n=0; until [ -S /var/run/frr/pe2/mgmtd_fe.sock ] || [ "$n" -ge 15 ]; do sleep 1; n=$((n+1)); done
ip netns exec pe2 vtysh -N pe2 -c "configure terminal" -c "ipv6 route 2001:db8:a::1/128 2001:db8:b::1 label 101" 2>&1 | head -2
# pe2's VRF goes in by vtysh, as the box's does: read from bgpd.conf at start the
# export route target came out as the RD (measured: RT 65001:7 for an RD of 65001:7
# and a configured `rt vpn export 65001:20`).
ip netns exec pe2 vtysh -N pe2 -c "configure terminal" -c "router bgp 65001 vrf red" -c "address-family ipv6 unicast" \
  -c "redistribute connected" -c "rt vpn export 65001:20" -c "rt vpn import 65001:10" -c "label vpn export auto" \
  -c "rd vpn export 65001:7" -c "export vpn" -c "import vpn" 2>&1 | head -3

wait_for() { _t=$1; shift; _i=0; until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done; }
# The leaks daemon, as prisma-routing-leaks.service runs it.
python3 /src/appliance/prisma-routing-leaks > /tmp/leaks.log 2>&1 &


vpn() { vtysh -c "show bgp $1 vpn" 2>&1; }
# The label a route of the box's own is announced with, and its RT.
own() { vpn "$1" | grep -A3 -F "$2" | grep -m1 "UN="; }
lbl() { own "$1" "$2" | sed -n 's/.*label=\([0-9]*\).*/\1/p'; }

echo "=== IPv6 alone in the VRF ==="
wait_for 40 sh -c 'ip -6 route show table 10 | grep -q "encap mpls"'
KR=$(ip -6 route show table 10 2001:db8:9::/64 2>&1); echo "    kernel: $KR"
expect_in "pe2's prefix is in the kernel's table 10 with TWO labels" "100/" "$KR"
wait_for 30 sh -c 'vtysh -c "show bgp ipv6 vpn" | grep -A3 -F 2001:db8:7::/64 | grep -q label='
L6=$(lbl ipv6 2001:db8:7::/64)
expect_in "the box exports its own prefix with the RT it was given" "EC{65001:10}" "$(own ipv6 2001:db8:7::/64)"
expect_in "and pe2 has it in its VRF" "2001:db8:7::/64" "$(ip netns exec pe2 vtysh -N pe2 -c 'show bgp vrf red ipv6 unicast' 2>&1)"
wait_for 30 sh -c "grep -q 'label $L6 (IPv6)' /tmp/leaks.log"
sed 's/^/    leaks: /' /tmp/leaks.log
vppctl show mpls fib "${L6:-0}" 2>&1 | grep -E "eos|lookup" | sed 's/^/    VPP: /'
expect_in "the daemon gave VPP label ${L6:-?} as IPv6's" "label ${L6:-x} (IPv6) for red" "$(cat /tmp/leaks.log)"
ping6() { ip netns exec host ping -6 -c 4 -W 2 -i 0.4 2001:db8:9::1 2>&1; }
ping6 >/dev/null
expect_in "the host reaches pe2's customer through the VPN and back" " 0% packet loss" "$(ping6)"

echo "=== the VRF gets IPv4 with the session up ==="
vppctl set interface ip address host-veth-vpph 10.7.7.1/24
wait_for 15 sh -c 'ip -4 addr show dev vppwan1 | grep -q 10.7.7.1'
sleep 3
V4=$($HX -c configure -c "router bgp 65001 vrf red" -c "address-family ipv4 unicast" -c "redistribute connected" \
  -c "rt vpn both 65001:10" -c "label vpn export auto" -c "rd vpn export 65001:1" -c "export vpn" -c "import vpn" \
  -c exit -c exit -c commit 2>&1)
expect_in "the box commits it" "commit complete" "$V4"
wait_for 20 sh -c 'vtysh -c "show bgp ipv4 vpn" | grep -A3 -F 10.7.7.0/24 | grep -q label='
L4=$(lbl ipv4 10.7.7.0/24)
expect_in "the new IPv4 prefix is exported" "EC{65001:10}" "$(own ipv4 10.7.7.0/24)"
expect_in "and the IPv6 one still carries its RT, not the RD" "EC{65001:10}" "$(own ipv6 2001:db8:7::/64)"
expect_in "the configuration says so too" "rt vpn export 65001:10" "$(vtysh -c 'show running-config bgpd' 2>&1)"
wait_for 30 sh -c "grep -q 'label $L4 (IPv4) for red.*installed' /tmp/leaks.log"
expect "two labels, one for each family ($L4 and $L6)" test -n "$L4" -a "$L4" != "$L6"
expect_in "label ${L4:-?} is IPv4's" "label ${L4:-x} (IPv4) for red" "$(tail -3 /tmp/leaks.log)"
expect_not_in "and label ${L6:-?} was never taken for IPv4's after it" "label ${L6:-x} (IPv4) for red (VPP's MPLS table 0, a lookup in table 10): installed" "$(tail -2 /tmp/leaks.log)"
expect_in "IPv6 still passes both ways" " 0% packet loss" "$(ping6)"

if [ "$MODE" = on ]; then
  echo "=== withdrawn: no stale label ==="
  ip netns exec pe2 vtysh -N pe2 -c "configure terminal" -c "router bgp 65001 vrf red" -c "address-family ipv6 unicast" -c "no redistribute connected" 2>&1 | head -2
  wait_for 40 sh -c '! ip -6 route show table 10 | grep -q "encap mpls"'
  expect_not_in "the kernel's route lost its labels when pe2 withdrew" "encap mpls" "$(ip -6 route show table 10 2>&1)"
  sleep 3
  expect_not_in "and VPP lost them" "mpls-label" "$(vppctl show ip6 fib table 10 2001:db8:9::/64 2>&1)"
fi
verdict
