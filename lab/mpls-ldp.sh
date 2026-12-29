#!/bin/sh
# LDP between the box and a label switching router, with traffic through VPP (#731, stage 2).
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
. /src/lab/verdict.sh
# What lab/mpls-spike.sh could not say: that a REAL ldpd, speaking to a real
# neighbour, gets its labels into VPP and that a packet crosses the LSP.
#
#   [host]  10.7.7.2 --- 10.7.7.1 [VPP "Prisma"] 10.0.0.1 --- 10.0.0.2 [P] 10.0.1.1 --- 10.0.1.2 [far]
#                                  zebra + ldpd on vppwan0           zebra + ldpd      zebra + ldpd, lo 10.8.8.8
#
# P and far run FRR in their own namespaces with the KERNEL doing their label
# forwarding (that is what mpls_router is for); only the box under test has VPP
# in the path. The one prefix that matters is 10.8.8.8/32, behind P: far gives P
# implicit-null for it (it is far's own), P gives Prisma a real label, and
# Prisma has to PUSH it. A host behind VPP pings 10.8.8.8 and the capture on P's
# port reads what VPP actually put on the wire.
#
# `off` removes the LDP interface from the box, which is the only way to know
# the checks can fail: the SAME checks run and have to go red.
# OFF-RED-AT-LEAST: 6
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
for ns in P far; do
  ip netns exec $ns sysctl -qw net.mpls.platform_labels=1000
done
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
# LDP advertises a CONNECTED prefix only on an interface it is enabled on. The
# subscriber side (vppwan1) is enabled too: P allocates a label for every route it
# has, 10.7.7.0/24 included, and when the box advertised nothing for it P kept
# a label with nowhere to send it, far pushed it on the reply, and the reply died
# at P. Which prefixes get a label is an operator's choice and the VTY has to
# offer it (`label local allocate`); the lab picks the simple one.
LDPIF=vppwan0; [ "$MODE" = off ] && LDPIF=""
printf 'hostname prisma-routing\n' > /etc/frr/ldpd.conf
# The daemons run as frr and cannot write /var/run/frr as root's: without this none of them starts, and nothing says so.
chown -R frr:frr /var/run/frr /etc/frr
start_frr ldpd
# The box's LDP is configured the way an operator does it: through the VTY, as
# statements, and committed (#731 stage 2).
LDPCFG=$($HX -c configure -c "mpls ldp" -c "router-id 10.0.0.1" -c "address-family ipv4" \
  -c "discovery transport-address 10.0.0.1" ${LDPIF:+-c "interface $LDPIF" -c "exit" -c "interface vppwan1" -c "exit"} \
  -c "exit-address-family" -c "exit" -c commit 2>&1)
echo "$LDPCFG" | sed 's/^/  vty: /'
echo "  ldpd running config:"; vtysh -c "show running-config" 2>&1 | sed -n '/mpls ldp/,/^exit/p' | sed 's/^/    /'
# 10.0.1.1 is P's TRANSPORT address (its other port): the session is a TCP
# connection to it, so the box has to be able to reach it.
vtysh -c "configure terminal" -c "ip route 10.8.8.8/32 10.0.0.2" -c "ip route 10.0.1.1/32 10.0.0.2" 2>&1 | head -2
if ! vtysh -c "show version" >/dev/null 2>&1; then
  echo "  DIAG vtysh cannot reach the box's FRR:"
  ps -eo pid,user,args | grep -E "zebra|ldpd|mgmtd|staticd" | grep -v grep | cut -c1-120 | sed 's/^/    /'
  ls -la /var/run/frr | sed 's/^/    /'
fi

mkdir -p /var/run/frr/P /etc/frr/P /var/run/frr/far /etc/frr/far
# Static routes are staticd's in FRR 10, behind mgmtd: written in zebra.conf they
# are not read, and staticd takes no -f (it said so only in the lab's log), so
# they go in by vtysh below. Without them P had no route to 10.8.8.8, its session
# with far never opened and it had no label to hand the box.
cat > /etc/frr/P/zebra.conf <<'EOF2'
hostname P
EOF2
cat > /etc/frr/P/ldpd.conf <<'EOF2'
hostname P
mpls ldp
 router-id 10.0.1.1
 address-family ipv4
  discovery transport-address 10.0.1.1
  interface veth-p0
  interface veth-p1
 exit-address-family
exit
EOF2
cat > /etc/frr/far/zebra.conf <<'EOF2'
hostname far
EOF2
cat > /etc/frr/far/ldpd.conf <<'EOF2'
hostname far
mpls ldp
 router-id 10.8.8.8
 address-family ipv4
  discovery transport-address 10.8.8.8
  interface veth-f0
 exit-address-family
exit
EOF2
touch /etc/frr/P/vtysh.conf /etc/frr/far/vtysh.conf
chown -R frr:frr /var/run/frr/P /etc/frr/P /var/run/frr/far /etc/frr/far
for ns in P far; do
  ip netns exec $ns /usr/lib/frr/zebra -d -N $ns -A 127.0.0.1 -f /etc/frr/$ns/zebra.conf
  ip netns exec $ns /usr/lib/frr/mgmtd -d -N $ns -A 127.0.0.1
  ip netns exec $ns /usr/lib/frr/staticd -d -N $ns -A 127.0.0.1
  ip netns exec $ns /usr/lib/frr/ldpd -d -N $ns -A 127.0.0.1 -f /etc/frr/$ns/ldpd.conf
done
# The statics go in by vtysh, as on the box: staticd behind mgmtd does not read
# a file it is given with -f, and says nothing about it.
n=0; until [ -S /var/run/frr/P/mgmtd_fe.sock ] && [ -S /var/run/frr/far/mgmtd_fe.sock ] || [ "$n" -ge 15 ]; do sleep 1; n=$((n+1)); done
ip netns exec P vtysh -N P -c "configure terminal" -c "ip route 10.8.8.8/32 10.0.1.2" -c "ip route 10.7.7.0/24 10.0.0.1" 2>&1 | head -2
ip netns exec far vtysh -N far -c "configure terminal" -c "ip route 10.7.7.0/24 10.0.1.1" -c "ip route 10.0.0.0/24 10.0.1.1" 2>&1 | head -2
echo "  P's route to 10.8.8.8: $(ip netns exec P ip route show 10.8.8.8/32)"
# far's transport address is its loopback, which only P can reach by the static
# route above: the session needs both ends to reach each other's.
ip netns exec far ip route add 10.0.1.1/32 dev veth-f0 2>/dev/null

wait_for() {  # wait_for <seconds> <command...>
  _t=$1; shift; _i=0
  until "$@" >/dev/null 2>&1; do _i=$((_i+1)); [ "$_i" -ge "$_t" ] && return 1; sleep 1; done
}

echo "=== the sessions ==="
nbr() { vtysh -c "show mpls ldp neighbor" 2>&1; }
pnbr() { ip netns exec P vtysh -N P -c "show mpls ldp neighbor" 2>&1; }
wait_for 40 sh -c 'vtysh -c "show mpls ldp neighbor" | grep -q OPERATIONAL'
expect_in "the box has an LDP neighbour in OPERATIONAL" "OPERATIONAL" "$(nbr)"
wait_for 40 sh -c 'ip netns exec P vtysh -N P -c "show mpls ldp neighbor" | grep -c OPERATIONAL | grep -q 2'
expect_in "P is OPERATIONAL with both the box and far" "OPERATIONAL" "$(pnbr)"
# What the operator types in the VTY, not in FRR's shell (#741).
VN=$($HX -c "show mpls ldp neighbor" 2>&1); echo "$VN" | sed 's/^/    vty: /'
expect_in "show mpls ldp neighbor: the session, OPERATIONAL" "OPERATIONAL" "$VN"
VB=$($HX -c "show mpls ldp binding" 2>&1)
expect_in "show mpls ldp binding: a prefix of the far router" "10.8.8.8/32" "$VB"
VD=$($HX -c "show mpls ldp discovery" 2>&1)
expect_in "show mpls ldp discovery: the interface that found the neighbour" "vppwan0" "$VD"
VT=$($HX -c "show mpls table" 2>&1); echo "$VT" | sed 's/^/    vty: /'
expect_in "show mpls table: the label this box swaps" "LDP" "$VT"

if [ "$MODE" = on ]; then
  sleep 6
  echo "=== STATE: every node's view, taken while the sessions are up ==="
  echo "  box neighbours:"; vtysh -c "show mpls ldp neighbor" 2>&1 | head -4 | sed 's/^/    /'
  echo "  box bindings (all):"; vtysh -c "show mpls ldp binding" 2>&1 | head -12 | sed 's/^/    /'
  echo "  P neighbours:"; ip netns exec P vtysh -N P -c "show mpls ldp neighbor" 2>&1 | head -5 | sed 's/^/    /'
  echo "  P bindings (all):"; ip netns exec P vtysh -N P -c "show mpls ldp binding" 2>&1 | head -14 | sed 's/^/    /'
  echo "  far bindings (all):"; ip netns exec far vtysh -N far -c "show mpls ldp binding" 2>&1 | head -10 | sed 's/^/    /'
  echo "  P's kernel mpls routes:"; ip netns exec P ip -f mpls route show 2>&1 | head -6 | sed 's/^/    /'
  echo "  P's kernel route to 10.8.8.8:"; ip netns exec P ip route show 10.8.8.8/32 | sed 's/^/    /'
fi
echo "=== the label the box was given for 10.8.8.8/32 ==="
BIND=$(vtysh -c "show mpls ldp binding 10.8.8.8/32" 2>&1)
echo "$BIND" | sed 's/^/    /' | head -6
LBL=$(echo "$BIND" | awk '$2=="10.8.8.8/32" && $5 ~ /^[0-9]+$/ {print $5}' | head -1)
expect "a binding for 10.8.8.8/32 exists and is a number (${LBL:-none})" sh -c "case '${LBL:-x}' in ''|x|*[!0-9]*) exit 1;; esac"
wait_for 20 sh -c 'ip route show 10.8.8.8/32 | grep -q "encap mpls"'
KR=$(ip route show 10.8.8.8/32)
expect_in "zebra gave the kernel an encap mpls route" "encap mpls" "$KR"
echo "    kernel: $KR"

echo "=== a packet through the LSP ==="
# The first packet of a new path waits for ARP at the box and at P and is lost
# (3 of 4 came back the first time it ran). Warmed up here, and then what is
# measured is the LSP and not the ARP.
ip netns exec host ping -c 2 -W 2 -i 0.3 10.8.8.8 >/dev/null 2>&1
# On P's port FROM the box: what VPP sent, not what P did.
rm -f /tmp/cap.txt
ip netns exec P timeout 12 tcpdump -l -nn -e -Q in -i veth-p0 -c 1 'mpls or icmp' > /tmp/cap.txt 2>/dev/null &
CAP=$!
ip netns exec far timeout 8 tcpdump -l -nn -e -i veth-f0 -c 8 'icmp or mpls' > /tmp/far.txt 2>/dev/null &
CAPF=$!
ip netns exec P timeout 8 tcpdump -l -nn -e -Q out -i veth-p0 -c 4 'icmp or mpls' > /tmp/pback.txt 2>/dev/null &
CAPB=$!
sleep 1
ip netns exec host ping -c 4 -W 2 -i 0.4 10.8.8.8 > /tmp/ping.txt 2>&1
wait $CAP
wait $CAPF
wait $CAPB
echo "    P's kernel label routes at this moment:"; ip netns exec P ip -f mpls route show | sed 's/^/      /'
echo "    P toward the box (the reply, if it got that far):"; cut -c1-190 /tmp/pback.txt | sed 's/^/      /'
tail -3 /tmp/ping.txt | sed 's/^/    ping: /'
cut -c1-200 /tmp/far.txt | sed 's/^/    far:  /'
cat /tmp/cap.txt | cut -c1-160 | sed 's/^/    wire: /'
expect_in "the host reaches 10.8.8.8 through the LSP" " 0% packet loss" "$(cat /tmp/ping.txt)"
expect_in "and VPP put a LABEL on the wire for it" "MPLS" "$(cat /tmp/cap.txt)"
expect_in "and it is the label P gave (${LBL:-?})" "label ${LBL:-none}" "$(cat /tmp/cap.txt)"

if [ "$MODE" = on ]; then
  # P's ldpd is killed: no withdraw, only a session its kernel closes. Its labels are
  # in P's kernel still, so what is measured is this box: it has to let go when
  # the session does, and take the label again when P is back.
  echo "=== P's ldpd dies without a word ==="
  _t0=$(date +%s); kill -9 $(ps -eo pid,args | awk '/\/ldpd .*-N P / {print $1}') 2>/dev/null
  wait_for 200 sh -c '! ip route show 10.8.8.8/32 | grep -q "encap mpls"'
  echo "    the box let go after $(($(date +%s) - _t0)) s"
  expect_not_in "the kernel route lost the dead neighbour's label" "encap mpls" "$(ip route show 10.8.8.8/32)"
  sleep 2
  expect_not_in "and VPP too" "mpls-label" "$(vppctl show ip fib 10.8.8.8/32 2>&1)"
  ip netns exec host ping -c 4 -W 2 -i 0.4 10.8.8.8 > /tmp/ping5.txt 2>&1
  expect_in "the traffic goes on as plain IP, by the IGP's route" " 0% packet loss" "$(cat /tmp/ping5.txt)"
  ip netns exec P /usr/lib/frr/ldpd -d -N P -A 127.0.0.1 -f /etc/frr/P/ldpd.conf 2>/dev/null
  wait_for 90 sh -c 'ip route show 10.8.8.8/32 | grep -q "encap mpls"'
  expect_in "P back: the label comes back by itself" "encap mpls" "$(ip route show 10.8.8.8/32)"
  sleep 3
  echo "=== the label is withdrawn ==="
  ip netns exec P vtysh -N P -c "configure terminal" -c "mpls ldp" -c "address-family ipv4" \
    -c "no interface veth-p0" 2>&1 | head -2
  wait_for 40 sh -c '! ip route show 10.8.8.8/32 | grep -q "encap mpls"'
  KR2=$(ip route show 10.8.8.8/32)
  expect_not_in "the kernel route lost its label when LDP went" "encap mpls" "$KR2"
  rm -f /tmp/cap2.txt
  ip netns exec P timeout 10 tcpdump -l -nn -e -Q in -i veth-p0 -c 1 'mpls or icmp' > /tmp/cap2.txt 2>/dev/null &
  CAP=$!
  sleep 1
  ip netns exec host ping -c 3 -W 2 -i 0.4 10.8.8.8 > /tmp/ping2.txt 2>&1
  wait $CAP
  cut -c1-160 /tmp/cap2.txt | sed 's/^/    wire: /'
  expect_not_in "and VPP stopped putting a label on the wire (a stale label is a leak)" "MPLS" "$(cat /tmp/cap2.txt)"
fi
echo "  vpp errors: $(grep -c -i 'exceeded\|error' /tmp/vpp.log)"
if [ "$VERDICT_FAILURES" -gt 0 ]; then
  echo "=== DIAG: layer by layer, so the first one that is wrong is the cause ==="
  echo "  -- L2/L3: P to the box, the box to P"
  ip netns exec P ping -c 2 -W 1 10.0.0.1 2>&1 | tail -2 | sed 's/^/    /'
  echo "  -- VPP's own view"
  vppctl show ip neighbors 2>&1 | head -6 | sed 's/^/    /'
  vppctl show ip fib 10.8.8.8/32 2>&1 | head -6 | cut -c1-200 | sed 's/^/    /'
  vppctl show mpls interface 2>&1 | head -3 | sed 's/^/    /'
  echo "  -- LDP discovery: hellos seen"
  vtysh -c "show mpls ldp discovery" 2>&1 | head -6 | sed 's/^/    box: /'
  ip netns exec P vtysh -N P -c "show mpls ldp discovery" 2>&1 | head -8 | sed 's/^/    P:   /'
  echo "  -- LDP neighbours"
  vtysh -c "show mpls ldp neighbor" 2>&1 | head -6 | sed 's/^/    box: /'
  ip netns exec P vtysh -N P -c "show mpls ldp neighbor" 2>&1 | head -8 | sed 's/^/    P:   /'
  echo "  -- is LDP listening, and the kernel's sockets on 646"
  ss -lntu 2>/dev/null | grep -E ":646" | sed 's/^/    box: /'
  ip netns exec P ss -lntu 2>/dev/null | grep -E ":646" | sed 's/^/    P:   /'
  echo "  -- the hello on the wire (P's port, from the box, 5 s), in full"
  ip netns exec P timeout 6 tcpdump -nn -v -Q in -i veth-p0 -c 2 'udp port 646' 2>&1 | head -12 | cut -c1-200 | sed 's/^/    /'
  echo "  -- the sessions' TCP, both of P's ports, 8 s"
  ip netns exec P timeout 9 tcpdump -nn -i any -c 6 'tcp port 646' 2>&1 | head -10 | cut -c1-170 | sed 's/^/    /'
  echo "  -- P's LDP interfaces and far's neighbours"
  ip netns exec P vtysh -N P -c "show mpls ldp interface" 2>&1 | head -6 | sed 's/^/    P: /'
  ip netns exec far vtysh -N far -c "show mpls ldp neighbor" 2>&1 | head -4 | sed 's/^/    far: /'
  echo "  -- the box's kernel route to P's transport address"
  ip route get 10.0.1.1 2>&1 | head -1 | sed 's/^/    /'
  echo "  -- the box's ldpd configuration as it runs"
  vtysh -c "show running-config" 2>&1 | sed -n '/mpls ldp/,/^exit/p' | sed 's/^/    /'
fi
verdict
