#!/bin/sh
# BGP labeled-unicast between the box and a neighbour, with traffic through VPP (#731, stage 3).
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
. /src/lab/verdict.sh
# What the LDP lab proved for LDP, for BGP: that a real bgpd, speaking
# labeled-unicast (RFC 8277) to a real neighbour, gets its labels into VPP and
# that a packet crosses the LSP.
#
#   [host] 10.7.7.2 --- 10.7.7.1 [VPP "Prisma", AS 65001] 10.0.0.1 --- 10.0.0.2 [P, AS 65002] 10.0.1.1 --- 10.0.1.2 [far, AS 65003, lo 10.8.8.8]
#
# far originates 10.8.8.8/32 in the labeled-unicast family and P passes it on with a
# label of its own (a route a router originates itself goes out with implicit-null,
# which is no label at all, so it takes a transit router to have one to push); the box learns it, zebra writes `encap mpls <label>` into the kernel and
# linux_nl gives it to VPP, which has to PUSH the label. The capture on P's port
# reads what VPP actually put on the wire.
#
# `off` activates the neighbour in the plain unicast family only: the SAME checks
# run, and have to go red, because nothing then carries a label.
# OFF-RED-AT-LEAST: 4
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

mkdir -p /etc/frr /var/run/frr
cat > /etc/frr/zebra.conf <<'EOF2'
hostname prisma-routing
EOF2
# The neighbour carries labels in the labeled-unicast family. `off` activates it
# in the plain unicast family only, so nothing carries a label.
# A prefix is originated in this family by `redistribute connected`: a `network`
# statement was accepted and stored by FRR 10.7.1 and put nothing in the
# labeled-unicast table (measured in a probe: the table stayed empty until the
# redistribute).
# FRR activates a neighbour in IPv4 unicast on its own, and then refuses to
# activate it in labeled-unicast as well ("Cannot activate peer for both").
NODEFAULT="no bgp default ipv4-unicast"
if [ "$MODE" = off ]; then NODEFAULT=""; fi
printf 'hostname prisma-routing\n' > /etc/frr/bgpd.conf
chown -R frr:frr /var/run/frr /etc/frr
start_frr bgpd
# The box's BGP is configured the way an operator does it: through the VTY, as
# statements, and committed (#731 stage 3). The block is left with `exit` and not
# `exit-address-family`: measured on FRR 10.7.1, vtysh's validation pass refuses
# `exit-address-family` right after a `redistribute` in a labeled-unicast block
# ("Unknown command") and takes `exit`; it takes both after a `network`.
BOXLU="labeled-unicast"; [ "$MODE" = off ] && BOXLU="unicast"
BGPCFG=$($HX -c configure -c "router bgp 65001" -c "bgp router-id 10.0.0.1" \
  -c "no bgp ebgp-requires-policy" -c "no bgp network import-check" ${NODEFAULT:+-c "$NODEFAULT"} \
  -c "neighbor 10.0.0.2 remote-as 65002" -c "address-family ipv4 $BOXLU" \
  -c "neighbor 10.0.0.2 activate" -c "redistribute connected" -c "exit" -c "exit" -c commit 2>&1)
echo "$BGPCFG" | sed 's/^/  vty: /'

mkdir -p /var/run/frr/P /etc/frr/P
cat > /etc/frr/P/zebra.conf <<'EOF2'
hostname P
EOF2
cat > /etc/frr/P/bgpd.conf <<'EOF2'
hostname P
router bgp 65002
 bgp router-id 10.0.0.2
 no bgp ebgp-requires-policy
 no bgp network import-check
 no bgp default ipv4-unicast
 neighbor 10.0.0.1 remote-as 65001
 neighbor 10.0.1.2 remote-as 65003
 address-family ipv4 labeled-unicast
  neighbor 10.0.0.1 activate
  neighbor 10.0.1.2 activate
 exit-address-family
exit
EOF2
mkdir -p /var/run/frr/far /etc/frr/far
cat > /etc/frr/far/zebra.conf <<'EOF2'
hostname far
EOF2
cat > /etc/frr/far/bgpd.conf <<'EOF2'
hostname far
router bgp 65003
 bgp router-id 10.8.8.8
 no bgp ebgp-requires-policy
 no bgp network import-check
 no bgp default ipv4-unicast
 neighbor 10.0.1.1 remote-as 65002
 address-family ipv4 labeled-unicast
  neighbor 10.0.1.1 activate
  redistribute connected
 exit-address-family
exit
EOF2
touch /etc/frr/P/vtysh.conf /etc/frr/far/vtysh.conf
chown -R frr:frr /var/run/frr/far /etc/frr/far
chown -R frr:frr /var/run/frr/P /etc/frr/P
ip netns exec P /usr/lib/frr/zebra -d -N P -A 127.0.0.1 -f /etc/frr/P/zebra.conf
ip netns exec P /usr/lib/frr/mgmtd -d -N P -A 127.0.0.1
ip netns exec P /usr/lib/frr/staticd -d -N P -A 127.0.0.1
ip netns exec P /usr/lib/frr/bgpd -d -N P -A 127.0.0.1 -f /etc/frr/P/bgpd.conf
ip netns exec far /usr/lib/frr/zebra -d -N far -A 127.0.0.1 -f /etc/frr/far/zebra.conf
ip netns exec far /usr/lib/frr/mgmtd -d -N far -A 127.0.0.1
ip netns exec far /usr/lib/frr/staticd -d -N far -A 127.0.0.1
ip netns exec far /usr/lib/frr/bgpd -d -N far -A 127.0.0.1 -f /etc/frr/far/bgpd.conf
n=0; until [ -S /var/run/frr/P/mgmtd_fe.sock ] || [ "$n" -ge 15 ]; do sleep 1; n=$((n+1)); done
n=0; until [ -S /var/run/frr/far/mgmtd_fe.sock ] || [ "$n" -ge 15 ]; do sleep 1; n=$((n+1)); done
ip netns exec P vtysh -N P -c "configure terminal" -c "ip route 10.7.7.0/24 10.0.0.1" 2>&1 | head -2
ip netns exec far vtysh -N far -c "configure terminal" -c "ip route 10.7.7.0/24 10.0.1.1" 2>&1 | head -2

wait_for() {  # wait_for <seconds> <command...>
  _t=$1; shift; _i=0
  until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done
}

echo "=== the session ==="
wait_for 40 sh -c 'vtysh -c "show bgp neighbors 10.0.0.2" | grep -q "BGP state = Established"'
expect_in "the box's BGP session with P is established" "BGP state = Established" "$(vtysh -c 'show bgp neighbors 10.0.0.2' 2>&1)"
wait_for 20 sh -c 'vtysh -c "show bgp ipv4 labeled-unicast 10.8.8.8/32" 2>/dev/null | grep -qi label || vtysh -c "show bgp ipv4 unicast 10.8.8.8/32" 2>/dev/null | grep -q "10.8.8.8"'
echo "=== the label the box was given for 10.8.8.8/32 ==="
if [ "$MODE" = on ]; then
  echo "  P's view:"; ip netns exec P vtysh -N P -c "show bgp ipv4 labeled-unicast 10.8.8.8/32" 2>&1 | head -14 | sed 's/^/    /'
  echo "  P's kernel label routes:"; ip netns exec P ip -f mpls route show 2>&1 | head -4 | sed 's/^/    /'
fi
BIND=$(vtysh -c "show bgp ipv4 labeled-unicast 10.8.8.8/32" 2>&1)
echo "$BIND" | sed 's/^/    /' | head -14
# "Remote labels" is what the neighbour gave; "Local label" is the one this box
# allocated for what it passes on, a different number that happened to match
# the first time this ran.
LBL=$(echo "$BIND" | sed -n 's/.*Remote labels: *\([0-9][0-9]*\).*/\1/p' | head -1)
expect "a label for 10.8.8.8/32 exists and is a number (${LBL:-none})" sh -c "case '${LBL:-x}' in ''|x|*[!0-9]*) exit 1;; esac"
wait_for 20 sh -c 'ip route show 10.8.8.8/32 | grep -q "encap mpls"'
KR=$(ip route show 10.8.8.8/32)
expect_in "zebra gave the kernel an encap mpls route" "encap mpls" "$KR"
echo "    kernel: $KR"

echo "=== a packet through the LSP ==="
ip netns exec host ping -c 2 -W 2 -i 0.3 10.8.8.8 >/dev/null 2>&1
rm -f /tmp/cap.txt
ip netns exec P timeout 12 tcpdump -l -nn -e -Q in -i veth-p0 -c 1 'mpls or icmp' > /tmp/cap.txt 2>/dev/null &
CAP=$!
sleep 1
ip netns exec host ping -c 4 -W 2 -i 0.4 10.8.8.8 > /tmp/ping.txt 2>&1
wait $CAP
tail -3 /tmp/ping.txt | sed 's/^/    ping: /'
cut -c1-160 /tmp/cap.txt | sed 's/^/    wire: /'
expect_in "the host reaches 10.8.8.8 through the LSP" " 0% packet loss" "$(cat /tmp/ping.txt)"
expect_in "and VPP put a LABEL on the wire for it" "MPLS" "$(cat /tmp/cap.txt)"
expect_in "and it is the label P gave (${LBL:-?})" "label ${LBL:-none}" "$(cat /tmp/cap.txt)"

if [ "$MODE" = on ]; then
  echo "=== the label is withdrawn ==="
  ip netns exec far vtysh -N far -c "configure terminal" -c "router bgp 65003" -c "address-family ipv4 labeled-unicast" \
    -c "no redistribute connected" 2>&1 | head -2
  wait_for 40 sh -c '! ip route show 10.8.8.8/32 | grep -q "encap mpls"'
  KR2=$(ip route show 10.8.8.8/32)
  expect_not_in "the kernel route lost its label when BGP withdrew it" "encap mpls" "$KR2"
  rm -f /tmp/cap2.txt
  ip netns exec P timeout 10 tcpdump -l -nn -e -Q in -i veth-p0 -c 1 'mpls or icmp' > /tmp/cap2.txt 2>/dev/null &
  CAP=$!
  sleep 1
  ip netns exec host ping -c 3 -W 2 -i 0.4 10.8.8.8 > /tmp/ping2.txt 2>&1
  wait $CAP
  cut -c1-160 /tmp/cap2.txt | sed 's/^/    wire: /'
  expect_not_in "and VPP stopped putting a label on the wire (a stale label is a leak)" "MPLS" "$(cat /tmp/cap2.txt)"
fi
if [ "$VERDICT_FAILURES" -gt 0 ]; then
  echo "=== DIAG ==="
  vtysh -c "show bgp neighbors 10.0.0.2" 2>&1 | grep -E "BGP state|Last reset|capabilit|Label|label|Notification|Local host" | head -12 | sed 's/^/    box: /'
  ip netns exec P vtysh -N P -c "show bgp neighbors 10.0.0.1" 2>&1 | grep -E "BGP state|Last reset|Label|label|Notification" | head -8 | sed 's/^/    P: /'
  vtysh -c "show bgp ipv4 labeled-unicast summary" 2>&1 | head -8 | sed 's/^/    box: /'
  echo "  -- P's bgpd as it runs"
  ip netns exec P vtysh -N P -c "show running-config" 2>&1 | sed -n '/router bgp/,/^exit/p' | sed 's/^/    P: /'
  ip netns exec P vtysh -N P -c "show bgp ipv4 labeled-unicast" 2>&1 | head -8 | sed 's/^/    P: /'
  ip netns exec P ip addr show lo | grep inet | sed 's/^/    P: /'
  vtysh -c "show bgp ipv4 labeled-unicast" 2>&1 | head -8 | sed 's/^/    box: /'
  echo "  -- activating by hand, to read what FRR says"
  vtysh -c "configure terminal" -c "router bgp 65001" -c "address-family ipv4 labeled-unicast" -c "neighbor 10.0.0.2 activate" 2>&1 | head -4 | sed 's/^/    box: /'
  vtysh -c "show running-config" 2>&1 | sed -n '/address-family ipv4 labeled/,/exit-address/p' | sed 's/^/    box: /'
  grep -i "error\|unknown\|warn" /var/log/frr/*.log /tmp/*.log 2>/dev/null | grep -i "bgp" | head -5 | cut -c1-200
  vtysh -c "show running-config" 2>&1 | sed -n '/router bgp/,/^exit/p' | sed 's/^/    box: /'
  vtysh -c "show bgp ipv4 labeled-unicast" 2>&1 | head -10 | sed 's/^/    box: /'
  ip netns exec P vtysh -N P -c "show bgp ipv4 labeled-unicast summary" 2>&1 | head -8 | sed 's/^/    P: /'
  vppctl show ip fib 10.8.8.8/32 2>&1 | head -6 | cut -c1-200 | sed 's/^/    /'
  vppctl show mpls interface 2>&1 | head -3 | sed 's/^/    /'
fi
verdict
