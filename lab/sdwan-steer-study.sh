#!/bin/sh
# SD-WAN 8: steering by prefix and DSCP on VPP 26.06, measured before it is
# built (#642).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its table goes into docs/sdwan.md, and it
# is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-steer-study
#
#   one VPP                                    netns peer (Linux)
#   pg0 10.1.0.1/24, fd00:1::1/64  (the LAN)
#   tun0 gre 10.255.0.1/30  ==== src 192.0.2.1 dst 192.0.2.2 ====  the path the
#                                                                  routing table takes
#   tun1 gre 10.255.1.1/30  ==== src 192.0.2.1 dst 192.0.2.3 ====  the steered path
#   host-u 192.0.2.1/24 ------------- veth ----------------------- 192.0.2.2, .3
#
# Which tunnel a packet left by is read off each tunnel's tx counter, for
# streams of the packet generator that differ by destination and by DSCP.
# Rows: the routing table alone; `abf` (ACL-based forwarding) on a prefix;
# the classifier on DSCP into a policy table; both on one interface; a path
# that goes away, with and without a lower-preference fallback; IPv6; the
# cost in clocks per packet of each node.
set -u
mkdir -p /run/vpp
cat > /tmp/s.conf <<C
unix { nodaemon cli-listen /run/vpp/cli.sock log /tmp/vpp.unix.log }
cpu { main-core 2 }
plugins {
  plugin dpdk_plugin.so { disable }
  plugin bpa_plugin.so { disable }
}
C
vpp -c /tmp/s.conf > /tmp/vpp.log 2>&1 &
n=0
until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n + 1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -20 /tmp/vpp.log; exit 1; }
v() { vppctl "$@" 2>&1 | tr -d '\r'; }
echo "=== conditions ==="
echo "  $(v show version)"
echo "  load average at start: $(cat /proc/loadavg)"

ip netns add peer
ip link add host-u type veth peer name peer-u
ip link set peer-u netns peer
ip link set host-u up
ip netns exec peer ip link set peer-u up
ip netns exec peer ip addr add 192.0.2.2/24 dev peer-u
ip netns exec peer ip addr add 192.0.2.3/24 dev peer-u
v create host-interface name host-u >/dev/null
v set interface state host-host-u up
v set interface ip address host-host-u 192.0.2.1/24
v create packet-generator interface pg0 >/dev/null
v set interface state pg0 up
v set interface ip address pg0 10.1.0.1/24
v enable ip6 interface pg0
v set interface ip address pg0 fd00:1::1/64
T0=$(v create gre tunnel src 192.0.2.1 dst 192.0.2.2 | tr -d ' ')
T1=$(v create gre tunnel src 192.0.2.1 dst 192.0.2.3 | tr -d ' ')
for t in $T0 $T1; do v set interface state "$t" up; v enable ip6 interface "$t"; done
v set interface ip address "$T0" 10.255.0.1/30
v set interface ip address "$T1" 10.255.1.1/30
v set interface ip address "$T0" fd00:ff:0::1/64
v set interface ip address "$T1" fd00:ff:1::1/64
v ip route add 0.0.0.0/0 via 10.255.0.2 "$T0"
v ip route add ::/0 via fd00:ff:0::2 "$T0"
echo "  tunnels: $T0 (the table's), $T1 (the steered)"

# streams: name, then the pg data, each an Ethernet frame to pg0's own MAC and
# sent into ethernet-input, as a LAN delivers it. Measured: a stream sent
# straight into ip4-input has no Ethernet header, and the classifier's "l3"
# mask, which reads 14 bytes past the frame's start, then missed every packet
# (ip4-inacl: "table_index -1, no table"). DSCP EF is 46: TOS 184 (0xb8).
PGMAC=$(v show hardware-interfaces pg0 | awk '/Ethernet address/ {print $3; exit}')
E4="IP4: 00:00:5e:00:53:01 -> $PGMAC"
E6="IP6: 00:00:5e:00:53:01 -> $PGMAC"
S_PLAIN="$E4 UDP: 10.1.0.10 -> 198.51.100.10 UDP: 1000 -> 2000 incrementing 30"
S_PFX="$E4 UDP: 10.1.0.10 -> 203.0.113.10 UDP: 1000 -> 2000 incrementing 30"
S_EF="$E4 UDP: 10.1.0.10 -> 198.51.100.10 tos 184 UDP: 1000 -> 2000 incrementing 30"
S_PFX_EF="$E4 UDP: 10.1.0.10 -> 203.0.113.10 tos 184 UDP: 1000 -> 2000 incrementing 30"
S6_PLAIN="$E6 UDP: fd00:1::10 -> 2001:db8:9::10 UDP: 1000 -> 2000 incrementing 30"
S6_PFX="$E6 UDP: fd00:1::10 -> 2001:db8:113::10 UDP: 1000 -> 2000 incrementing 30"
S6_EF="$E6 UDP: fd00:1::10 -> 2001:db8:9::10 traffic-class 184 UDP: 1000 -> 2000 incrementing 30"

txof() { v show interface "$1" | awk '/tx packets/ {print $NF; exit}'; }
# send <ip4|ip6> <data>: 1000 packets, then which tunnel carried them
send() {
  node=ethernet-input
  v packet-generator delete s >/dev/null 2>&1
  v clear interfaces
  r=$(v packet-generator new "{ name s limit 1000 size 100-100 node $node interface pg0 data { $2 } }")
  [ -n "$r" ] && { echo "pg: $r"; return; }
  v packet-generator enable-stream s
  sleep 1
  a=$(txof "$T0"); b=$(txof "$T1")
  echo "tun0 ${a:-0} tun1 ${b:-0}"
}
row() { printf '  %-62s %s\n' "$1" "$2"; }

echo
echo "=== 1. the routing table alone ==="
row "plain to 198.51.100.10" "$(send ip4 "$S_PLAIN")"
row "plain to 203.0.113.10" "$(send ip4 "$S_PFX")"
row "DSCP EF to 198.51.100.10" "$(send ip4 "$S_EF")"

echo
echo "=== 2. abf: 203.0.113.0/24 over tun1, fallback the table (pref 1) ==="
v set acl-plugin acl permit src 0.0.0.0/0 dst 203.0.113.0/24 >/dev/null
v abf policy add id 1 acl 0 via 10.255.1.2 "$T1" preference 0
v abf policy add id 1 acl 0 via ip4-lookup-in-table 0 preference 1
v abf attach ip4 policy 1 pg0
v show abf policy | sed 's/^/    /'
row "plain to 203.0.113.10 (matches)" "$(send ip4 "$S_PFX")"
row "plain to 198.51.100.10 (does not)" "$(send ip4 "$S_PLAIN")"

echo
echo "=== 3. the steered path goes away ==="
v set interface state "$T1" down
row "tun1 admin down: to 203.0.113.10" "$(send ip4 "$S_PFX")"
v set interface state "$T1" up
row "tun1 up again: to 203.0.113.10" "$(send ip4 "$S_PFX")"
# The far end dead with the tunnel still up - what BFD sees and VPP does not.
ip netns exec peer ip addr del 192.0.2.3/24 dev peer-u
v clear ip neighbors >/dev/null 2>&1
row "far end gone, tun1 still up: to 203.0.113.10" "$(send ip4 "$S_PFX")"
ip netns exec peer ip addr add 192.0.2.3/24 dev peer-u
# The product's own reaction to BFD or a demotion: the steered path taken out
# of the policy, the fallback left. Timed as the CLI call.
t0=$(date +%s%N)
v abf policy del id 1 acl 0 via 10.255.1.2 "$T1" preference 0 >/dev/null
t1=$(date +%s%N)
row "steered path removed from the policy ($(( (t1 - t0) / 1000000 )) ms)" "$(send ip4 "$S_PFX")"
v abf policy add id 1 acl 0 via 10.255.1.2 "$T1" preference 0
row "and put back" "$(send ip4 "$S_PFX")"
echo "  abf with ONE path and no fallback, tun1 admin down:"
v abf attach ip4 del policy 1 pg0
v abf policy add id 2 acl 0 via 10.255.1.2 "$T1"
v abf attach ip4 policy 2 pg0
v set interface state "$T1" down
row "    to 203.0.113.10" "$(send ip4 "$S_PFX")"
v show errors | grep -iE "drop|abf|no route" | head -4 | sed 's/^/      /'
v set interface state "$T1" up
v abf attach ip4 del policy 2 pg0
v abf attach ip4 policy 1 pg0

echo
echo "=== 4. DSCP EF by the classifier into table 100 (tun1, fallback table 0) ==="
v ip table add 100
v ip route add 0.0.0.0/0 table 100 via 10.255.1.2 "$T1" preference 0
v ip route add 0.0.0.0/0 table 100 via ip4-lookup-in-table 0 preference 1
v classify table mask l3 ip4 tos
v classify session acl-hit-next permit table-index 0 match l3 ip4 tos 184 action set-ip4-fib-id 100
v set interface input acl intfc pg0 ip4-table 0
row "DSCP EF to 198.51.100.10 (matches)" "$(send ip4 "$S_EF")"
row "plain to 198.51.100.10 (does not)" "$(send ip4 "$S_PLAIN")"
v set interface state "$T1" down
row "tun1 admin down: DSCP EF" "$(send ip4 "$S_EF")"
v set interface state "$T1" up
echo "  the ECN bits: TOS 185 (EF with ECT(1)) against a mask of the whole byte"
row "    TOS 185 to 198.51.100.10" "$(send ip4 "$E4 UDP: 10.1.0.10 -> 198.51.100.10 tos 185 UDP: 1000 -> 2000 incrementing 30")"

echo
echo "=== 5. both on pg0: which one decides a packet both match ==="
v show interface features pg0 2>/dev/null | sed -n '/ip4-unicast/,/^$/p' | head -12 | sed 's/^/    /'
row "203.0.113.10 with EF (abf says tun1, classifier says table 100)" "$(send ip4 "$S_PFX_EF")"
v ip route add 203.0.113.0/24 table 100 via 10.255.0.2 "$T0"
row "  with table 100 sending 203.0.113.0/24 to tun0" "$(send ip4 "$S_PFX_EF")"
v ip route del 203.0.113.0/24 table 100 via 10.255.0.2 "$T0"

echo
echo "=== 6. one mechanism: DSCP picks a policy table, prefixes are routes in it ==="
# abf off; the classifier alone. Table A matches the DSCP bits only (mask
# 0xfc, so ECN does not matter), each DSCP named by a rule a session; a miss
# chains to table B, which matches the IP version nibble (every IPv4 packet:
# a mask of nothing is refused, -7) and sends it to the "any DSCP" table. A
# rule's prefix is a route in the table of its DSCP, and so longest-prefix
# match decides between rules; every table ends in a default that looks up
# table 0 (the routing table) at preference 1 behind any path it steers.
#   R1  dst 203.0.113.0/24, any DSCP         -> tun1
#   R2  DSCP EF, any destination             -> tun1
#   R3  dst 198.51.100.128/25 and DSCP EF    -> tun0   (more specific than R2)
v abf attach ip4 del policy 1 pg0
# The interface takes one input table per family: section 4's is detached
# first (measured: attaching another over it left the first in place).
v set interface input acl intfc pg0 ip4-table 0 del
lastt() { v show classify tables | awk '$1 ~ /^[0-9]+$/ {i=$1} END {print i}'; }
v ip table add 200
v ip table add 246
for t in 200 246; do
  v ip route add 0.0.0.0/0 table $t via ip4-lookup-in-table 0 preference 1
  v ip route add 203.0.113.0/24 table $t via 10.255.1.2 "$T1" preference 0
  v ip route add 203.0.113.0/24 table $t via ip4-lookup-in-table 0 preference 1
done
v ip route add 0.0.0.0/0 table 246 via 10.255.1.2 "$T1" preference 0
# The box's own and connected prefixes, looked up in table 0 from every
# policy table: measured in section 4's table, a rule for "any destination"
# otherwise took a packet to the box's own address (10.1.0.1) into tun1.
LOCAL4="10.1.0.0/24 192.0.2.0/24 10.255.0.0/30 10.255.1.0/30"
[ "${NOLOCAL:-}" ] && LOCAL4=""
for t in 200 246; do for p in $LOCAL4; do
  v ip route add "$p" table $t via ip4-lookup-in-table 0
done; done
v ip route add 198.51.100.128/25 table 246 via 10.255.0.2 "$T0" preference 0
v ip route add 198.51.100.128/25 table 246 via ip4-lookup-in-table 0 preference 1
v classify table mask hex 0000000000000000000000000000f000
TB=$(lastt)
v classify session acl-hit-next permit table-index "$TB" match hex 00000000000000000000000000004000 action set-ip4-fib-id 200
v classify table mask hex 000000000000000000000000000000fc next-table "$TB"
TA=$(lastt)
v classify session acl-hit-next permit table-index "$TA" match hex 000000000000000000000000000000b8 action set-ip4-fib-id 246
v set interface input acl intfc pg0 ip4-table "$TA"
echo "  tables: A=$TA (DSCP) -> B=$TB (any IPv4)"
v show inacl type ip4 | sed 's/^/    /'
v trace add pg-input 1
send ip4 "$S_PFX" >/dev/null
v show trace | grep -A2 "ip4-inacl" | sed 's/^/    trace: /'
v clear trace
row "plain to 198.51.100.10 (no rule: the table's path)" "$(send ip4 "$S_PLAIN")"
row "plain to 203.0.113.10 (R1)" "$(send ip4 "$S_PFX")"
row "EF to 198.51.100.10 (R2)" "$(send ip4 "$S_EF")"
row "EF to 198.51.100.200 (R3 beats R2)" "$(send ip4 "$E4 UDP: 10.1.0.10 -> 198.51.100.200 tos 184 UDP: 1000 -> 2000 incrementing 30")"
row "EF with ECT(1), TOS 185, to 198.51.100.10 (R2)" "$(send ip4 "$E4 UDP: 10.1.0.10 -> 198.51.100.10 tos 185 UDP: 1000 -> 2000 incrementing 30")"
row "EF to 203.0.113.10 (R1 and R2 agree)" "$(send ip4 "$S_PFX_EF")"
row "AF41, TOS 136, to 203.0.113.10 (R1 only)" "$(send ip4 "$E4 UDP: 10.1.0.10 -> 203.0.113.10 tos 136 UDP: 1000 -> 2000 incrementing 30")"
row "to the box's own pg0 address 10.1.0.1 (R2 must not take it)" "$(send ip4 "$E4 UDP: 10.1.0.10 -> 10.1.0.1 tos 184 UDP: 1000 -> 2000 incrementing 30")"
v show errors | awk '/ip4-local|ip4-udp-lookup|udp/ && $1+0 > 0' | head -3 | sed 's/^/      /'
v set interface state "$T1" down
row "tun1 admin down: EF to 198.51.100.10" "$(send ip4 "$S_EF")"
row "tun1 admin down: plain to 203.0.113.10" "$(send ip4 "$S_PFX")"
v set interface state "$T1" up
t0=$(date +%s%N)
for t in 200 246; do v ip route del 203.0.113.0/24 table $t via 10.255.1.2 "$T1"; done
v ip route del 0.0.0.0/0 table 246 via 10.255.1.2 "$T1"
t1=$(date +%s%N)
row "tun1's 3 paths removed, as a demotion would ($(( (t1 - t0) / 1000000 )) ms)" "$(send ip4 "$S_EF")"
for t in 200 246; do v ip route add 203.0.113.0/24 table $t via 10.255.1.2 "$T1" preference 0; done
v ip route add 0.0.0.0/0 table 246 via 10.255.1.2 "$T1" preference 0

echo
echo "=== 7. IPv6: abf on a prefix, and the same unified shape ==="
# Measured: `permit dst <v6 prefix>` with no src makes an ACL of no rules,
# silently; with `src ::/0` it is the rule asked for. The CLI answers
# "ACL index:<n>".
A6=$(v set acl-plugin acl permit src ::/0 dst 2001:db8:113::/48 | sed -n 's/.*index:\([0-9]*\).*/\1/p')
v abf policy add id 6 acl "$A6" via fd00:ff:1::2 "$T1" preference 0
v abf policy add id 6 acl "$A6" via ip6-lookup-in-table 0 preference 1
v abf attach ip6 policy 6 pg0
echo "    acl $A6: $(v show acl-plugin acl index "$A6" | tail -1)"
v show abf attach pg0 | sed 's/^/    /'
row "abf: to 2001:db8:113::10 (matches)" "$(send ip6 "$S6_PFX")"
v abf attach ip6 del policy 6 pg0
v ip6 table add 246
v ip route add ::/0 table 246 via fd00:ff:1::2 "$T1" preference 0
v ip route add ::/0 table 246 via ip6-lookup-in-table 0 preference 1
# IPv6's traffic class straddles bytes 0-1 of the header: its DSCP bits are
# 0x0fc0 there, at frame offset 14 (measured: one byte later, it missed).
v classify table mask hex 00000000000000000000000000000fc0
T6=$(lastt)
v classify session acl-hit-next permit table-index "$T6" match hex 00000000000000000000000000000b80 action set-ip6-fib-id 246
v set interface input acl intfc pg0 ip6-table "$T6"
v show inacl type ip6 | sed 's/^/    /'
v trace add pg-input 1
send ip6 "$S6_EF" >/dev/null
v show trace | grep -B1 -A3 "ip6-inacl\|ip6-input" | head -12 | sed 's/^/    trace: /'
v clear trace
row "classifier: EF to 2001:db8:9::10 (matches)" "$(send ip6 "$S6_EF")"
row "EF with ECT(1), traffic-class 185" "$(send ip6 "$E6 UDP: fd00:1::10 -> 2001:db8:9::10 traffic-class 185 UDP: 1000 -> 2000 incrementing 30")"
row "plain to 2001:db8:9::10 (no rule)" "$(send ip6 "$S6_PLAIN")"

echo
echo "=== 8. what each costs: clocks per packet, 1 and 100 rules ==="
cost() {   # <label> <data>
  v packet-generator delete s >/dev/null 2>&1
  v packet-generator new "{ name s limit 2000000 size 100-100 node ethernet-input interface pg0 data { $2 } }" >/dev/null
  v clear runtime
  v packet-generator enable-stream s
  sleep 3
  v packet-generator disable-stream s
  # Columns: Name State Calls Vectors Suspends Clocks Vectors/Call.
  v show runtime | awk -v l="$1" '$1 ~ /^(abf-input-ip4|ip4-inacl|ip4-lookup|ip4-rewrite)$/ {printf "    %-28s %-16s %s clocks\n", l, $1, $(NF-1)}'
}
v abf attach ip4 policy 1 pg0
cost "abf, 1 prefix, matching" "$S_PFX"
cost "abf + classifier, EF" "$S_EF"
R=""
for i in $(seq 1 100); do R="$R permit src 0.0.0.0/0 dst 172.16.$i.0/24,"; done
v set acl-plugin acl index 0 $R permit src 0.0.0.0/0 dst 203.0.113.0/24 >/dev/null
echo "    acl 0 now: $(v show acl-plugin acl index 0 | awk '/acl-index/ {print $3, $4}')"
cost "abf, 101 prefixes, last" "$S_PFX"
v abf attach ip4 del policy 1 pg0
cost "classifier only, EF" "$S_EF"
cost "classifier only, no DSCP" "$S_PLAIN"

echo
echo "=== 9. an abf policy on an ACL that does not exist ==="
v abf attach ip4 del policy 1 pg0
v abf policy add id 9 acl 42 via 10.255.1.2 "$T1"
echo "  accepted: $(v show abf policy | grep -c 'policy:9') policy naming acl 42, which no ACL is"
v abf attach ip4 policy 9 pg0
send ip4 "$S_PFX" > /dev/null 2>&1
sleep 2
if vppctl show version >/dev/null 2>&1; then echo "  a packet through it: VPP still up"
else echo "  a packet through it: VPP IS GONE"; grep -iE "signal|abort|#[0-9] " /tmp/vpp.log | head -6 | sed 's/^/    /'; fi
echo
echo "  load average at end: $(cat /proc/loadavg)"
