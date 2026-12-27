#!/bin/sh
# BGP VPNv4 (L3VPN) between the box and a PE, a customer in a VRF each side (#738, stage 5 of #731).
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
. /src/lab/verdict.sh
#
#   [host] 10.7.7.2 --- [VPP "Prisma", AS 65001, vrf red = table 10] 10.0.0.1 --- 10.0.0.2 [P] 10.0.1.1 --- 10.0.1.2 [pe2, AS 65001, lo 10.255.0.2, vrf red: 10.9.9.0/24]
#
# The transport LSP is static (a `label` on the route, a pop on P), so this lab
# measures the VPN half and nothing else: pe2 exports 10.9.9.0/24 in `ipv4 vpn`
# with a VPN label, the box imports it into its VRF red, and zebra writes the
# route into the KERNEL's table 10 with TWO labels (transport/VPN); linux_nl
# gives it to VPP, which has to push both. The return is the other way: the
# box's own VPN label comes back with the packet and VPP has to deliver it into
# the VRF.
#
# The egress half needs prisma-routing-leaks (#738): zebra writes the box's own VPN
# label as `16 dev red`, which linux-nl cannot give VPP, and the daemon does.
#
# `off` leaves `ipv4 vpn` unactivated: the same checks run and have to go red.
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
ip netns exec P ip addr add 10.0.0.2/24 dev veth-p0
ip netns exec P ip addr add 10.0.1.1/24 dev veth-p1
ip netns exec pe2 ip addr add 10.0.1.2/24 dev veth-e0
ip netns exec pe2 ip addr add 10.255.0.2/32 dev lo
ip netns exec host ip addr add 10.7.7.2/24 dev veth-h
ip netns exec P ip link set veth-p0 up; ip netns exec P ip link set veth-p1 up
ip netns exec pe2 ip link set veth-e0 up
ip netns exec host ip link set veth-h up
ip netns exec host ip route add default via 10.7.7.1
ip netns exec P sysctl -qw net.ipv4.ip_forward=1 net.mpls.platform_labels=1000
ip netns exec P sysctl -qw net.mpls.conf.veth-p0.input=1 net.mpls.conf.veth-p1.input=1
# pe2: its customer is a dummy device in VRF red, and the VRF takes labels.
ip netns exec pe2 sysctl -qw net.mpls.platform_labels=1000 net.mpls.conf.veth-e0.input=1 net.ipv4.ip_forward=1
ip netns exec pe2 ip link add red type vrf table 10
ip netns exec pe2 ip link set red up
ip netns exec pe2 ip link add cust type dummy
ip netns exec pe2 ip link set cust master red
ip netns exec pe2 ip addr add 10.9.9.1/24 dev cust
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
vppctl set interface ip address host-veth-vpp 10.0.0.1/24
vppctl set interface ip address host-veth-vpph 10.7.7.1/24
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
vtysh -c "configure terminal" -c "ip route 10.255.0.2/32 10.0.0.2 label 100" 2>&1 | head -2
ip netns exec P ip -f mpls route add 100 via inet 10.0.1.2 dev veth-p1
ip netns exec P ip -f mpls route add 101 via inet 10.0.0.1 dev veth-p0
ip netns exec P ip route add 10.255.0.2/32 via 10.0.1.2

if [ "$MODE" = off ]; then VPNACT=""; else VPNACT="activate"; fi
VPNCFG=$($HX -c configure -c "router bgp 65001" -c "bgp router-id 10.0.0.1" \
  -c "no bgp ebgp-requires-policy" -c "no bgp default ipv4-unicast" \
  -c "neighbor 10.255.0.2 remote-as 65001" -c "neighbor 10.255.0.2 update-source vppwan0" \
  -c "address-family ipv4 vpn" ${VPNACT:+-c "neighbor 10.255.0.2 activate"} -c "exit" \
  -c commit 2>&1)
echo "$VPNCFG" | sed 's/^/  vty: /' | head -12
VRFCFG=$($HX -c configure -c "router bgp 65001 vrf red" -c "address-family ipv4 unicast" \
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
 neighbor 10.0.0.1 remote-as 65001
 neighbor 10.0.0.1 update-source 10.255.0.2
 !
 address-family ipv4 vpn
  neighbor 10.0.0.1 activate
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
ip netns exec pe2 vtysh -N pe2 -c "configure terminal" -c "ip route 10.0.0.1/32 10.0.1.1 label 101" 2>&1 | head -2
# pe2's VRF goes in by vtysh, as the box's does: read from bgpd.conf at start the
# export route target came out as the RD (measured: RT 65001:7 for an RD of 65001:7
# and a configured `rt vpn export 65001:20`).
ip netns exec pe2 vtysh -N pe2 -c "configure terminal" -c "router bgp 65001 vrf red" -c "address-family ipv4 unicast" \
  -c "redistribute connected" -c "rt vpn export 65001:20" -c "rt vpn import 65001:10" -c "label vpn export auto" \
  -c "rd vpn export 65001:7" -c "export vpn" -c "import vpn" 2>&1 | head -3

wait_for() { _t=$1; shift; _i=0; until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done; }
# The leaks daemon, as prisma-routing-leaks.service runs it.
python3 /src/appliance/prisma-routing-leaks > /tmp/leaks.log 2>&1 &

echo "=== the session ==="
wait_for 40 sh -c 'vtysh -c "show bgp ipv4 vpn summary" | grep -E "^10.255.0.2" | grep -qv -E "Idle|Active|Connect"'
SUM=$(vtysh -c "show bgp ipv4 vpn summary" 2>&1)
echo "$SUM" | grep -E "^Neighbor|^10.255" | sed 's/^/    /'
expect "the box's ipv4 vpn session with pe2 is established" sh -c "vtysh -c 'show bgp ipv4 vpn summary' | grep -E '^10.255.0.2' | grep -qv -E 'Idle|Active|Connect'"

echo "=== the route pe2 exports reaches the box's VRF ==="
wait_for 40 sh -c 'vtysh -c "show bgp vrf red ipv4 unicast" | grep -q 10.9.9.0'
expect_in "10.9.9.0/24 is in the box's VRF red, learned from pe2" "10.9.9.0/24" "$(vtysh -c 'show bgp vrf red ipv4 unicast' 2>&1)"
wait_for 20 sh -c 'ip route show table 10 | grep -q "encap mpls"'
KR=$(ip route show table 10 10.9.9.0/24 2>&1)
echo "    kernel: $KR"
expect_in "zebra gave the kernel's table 10 a route with TWO labels" "100/" "$KR"
VLBL=$(echo "$KR" | sed -n 's/.*encap mpls *100\/\([0-9]*\).*/\1/p' | head -1)
sleep 2
FIB=$(vppctl show ip fib table 10 10.9.9.0/24 2>&1)
echo "$FIB" | grep -E "mpls-label|labels:" | sed 's/^/    VPP: /'
expect_in "VPP's table 10 holds both labels (pe2's VPN label ${VLBL:-?} under 100)" "[100:64:0:neos][${VLBL:-x}:64:0:eos]" "$FIB"

echo "=== the box's own VPN label reaches VPP ==="
BOXLBL=$(ip -f mpls route show 2>&1 | awk '$2=="dev" && $3=="red" {print $1}' | head -1)
echo "    kernel mpls: $(ip -f mpls route show 2>&1 | tr '\n' ';')"
expect "zebra gave the kernel a label for red (${BOXLBL:-none})" sh -c "case '${BOXLBL:-x}' in ''|x|*[!0-9]*) exit 1;; esac"
wait_for 30 sh -c "vppctl show mpls fib ${BOXLBL:-0} | grep -q 'lookup in vrf10'"
MF=$(vppctl show mpls fib ${BOXLBL:-0} 2>&1)
echo "$MF" | grep -E "eos|lookup" | sed 's/^/    VPP: /'
expect_in "prisma-routing-leaks made VPP look label ${BOXLBL:-?} up in table 10" "lookup in vrf10" "$MF"

echo "=== a packet through the VPN, and back ==="
ip netns exec host ping -c 2 -W 2 -i 0.3 10.9.9.1 >/dev/null 2>&1
ip netns exec P timeout 10 tcpdump -l -nn -e -i veth-p0 -c 8 'mpls' > /tmp/capV.txt 2>/dev/null &
CAP=$!
sleep 1
ip netns exec host ping -c 4 -W 2 -i 0.4 10.9.9.1 > /tmp/pingV.txt 2>&1
sleep 1; kill $CAP 2>/dev/null; wait $CAP 2>/dev/null
expect_in "the host reaches pe2's customer 10.9.9.1 through the VPN" " 0% packet loss" "$(cat /tmp/pingV.txt)"
OUT=$(grep -E "10.7.7.2 > 10.9.9.1" /tmp/capV.txt | head -1)
BACK=$(grep -E "10.9.9.1 > 10.7.7.2" /tmp/capV.txt | head -1)
echo "    out : $OUT" | cut -c1-230; echo "    back: $BACK" | cut -c1-230
expect_in "VPP put TWO labels on the way out (transport 100, then the VPN label)" "(label 100, tc 0, ttl 64) (label ${VLBL:-x}," "$OUT"
expect_in "and the reply came back under the box's label ${BOXLBL:-?}" "label ${BOXLBL:-x}," "$BACK"

if [ "$MODE" = on ]; then
  echo "=== withdrawn: no stale label ==="
  ip netns exec pe2 vtysh -N pe2 -c "configure terminal" -c "router bgp 65001 vrf red" -c "address-family ipv4 unicast" -c "no redistribute connected" 2>&1 | head -2
  wait_for 40 sh -c '! ip route show table 10 | grep -q "encap mpls"'
  expect_not_in "the kernel's route lost its labels when pe2 withdrew" "encap mpls" "$(ip route show table 10 2>&1)"
  sleep 3
  expect_not_in "and VPP lost them (a stale label is a leak)" "mpls-label" "$(vppctl show ip fib table 10 10.9.9.0/24 2>&1)"
fi
verdict
