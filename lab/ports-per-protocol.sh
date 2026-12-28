#!/bin/sh
# A block of N ports is N of TCP and N of UDP, not N of both together (#752).
#
#   sh tools/lab.sh ports-per-protocol        UDP after TCP has taken every port
#   sh tools/lab.sh ports-per-protocol off    the first filling is UDP as well:
#                                             the ports ARE taken, and the
#                                             checks on UDP MUST fail
#
# The second half matters as much as the first: two sessions on one public port
# are only right if a reply on it reaches the one of its own protocol.
#
# OFF-RED-AT-LEAST: 4
set -u
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
MODE=${1:-on}
FIRST=TCP; [ "$MODE" = off ] && FIRST=UDP

mkdir -p /run/vpp /vpp_plugins /var/log/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/verdict.sh

vpp -c "$(startup_conf test)" > /tmp/vpp.log 2>&1 &
n=0
until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -20 /tmp/vpp.log; exit 1; }

vppctl create packet-generator interface pg0 >/dev/null
vppctl create packet-generator interface pg1 >/dev/null
vppctl set interface state pg0 up
vppctl set interface state pg1 up
vppctl set interface ip address pg0 100.64.3.254/22
vppctl set interface ip address pg1 200.150.0.1/24
vppctl set ip neighbor pg1 200.150.0.2 02:00:00:00:00:02
vppctl set ip neighbor pg0 100.64.0.5 02:00:00:00:00:05
vppctl set ip neighbor pg0 100.64.0.9 02:00:00:00:00:09
vppctl ip route add 8.8.8.8/32 via 200.150.0.2 pg1
vppctl bpa pool lab inside 100.64.0.0/22 outside 200.150.0.16/30 block 8
vppctl set interface bpa in2out pg0
vppctl set interface bpa out2in pg1
vppctl bpa timeouts udp 600
vppctl bpa timeouts tcp-established 600 >/dev/null 2>&1

# one packet: <ingress> <proto> <source> <sport> <destination> <dport> [flags]
send() {
  if [ "$2" = TCP ]; then
    _h=$(python3 /src/lab/mktcp.py "$3" "$5" "$4" "$6" "${7:-syn}")
    _len=$(( ${#_h} / 2 - 1 )); _data="hex $_h"
  else
    _len=80; _data="UDP: $3 -> $5 UDP: $4 -> $6 incrementing 8"
  fi
  vppctl packet-generator new "name p limit 1 node ip4-input interface $1 \
      size $_len-$_len data { $_data }" >/dev/null
  vppctl packet-generator enable >/dev/null; sleep 0.2
  vppctl packet-generator delete p >/dev/null 2>&1
}
# <count> sessions of <proto> from <subscriber>, source ports from <first>
# what each was translated to is kept in $MAP, from the packet's own trace
MAP=/tmp/ports-map; : > "$MAP"
fill() {
  i=0
  while [ "$i" -lt "$4" ]; do
    vppctl clear trace >/dev/null; vppctl trace add pg-input 1 >/dev/null
    send pg0 "$1" "$2" $(( $3 + i )) 8.8.8.8 53
    vppctl show trace | grep -o 'BPA in2out .*new session' >> "$MAP"
    i=$((i + 1))
  done
}
pubs() { grep "proto $1 " "$MAP" | grep -F "$2:" | grep -oE '200\.150\.0\.[0-9]+:[0-9]+' | sort; }
sub() { vppctl show bpa subscriber "$1"; }
each() { sub "$1" | sed -n "s/.*$2 \([0-9]*\),.*ports each.*/\1/p" | head -1; }
refused() { sub "$1" | sed -n 's/.*refusals: ports \([0-9]*\).*/\1/p'; }

echo "=========== 1. $FIRST takes every port of the block ==========="
fill "$FIRST" 100.64.0.5 30001 8
S1=$(sub 100.64.0.5); printf '%s\n' "$S1" | sed 's/^/  /'
fill "$FIRST" 100.64.0.5 30101 1
FULL=$(refused 100.64.0.5)
echo "  one more: refused ${FULL:-?}"

echo
echo "=========== 2. and UDP has as many of its own ==========="
fill UDP 100.64.0.5 40001 8
S2=$(sub 100.64.0.5); printf '%s\n' "$S2" | sed 's/^/  /'
UDP_IN=$(each 100.64.0.5 udp); TCP_IN=$(each 100.64.0.5 tcp); AFTER=$(refused 100.64.0.5)
BLOCKS=$(printf '%s\n' "$S2" | grep -c '^  block ')
T_PORTS=$(pubs tcp 100.64.0.5); U_PORTS=$(pubs udp 100.64.0.5)
sed 's/^/  /' "$MAP"
fill UDP 100.64.0.5 40101 1
OVER=$(refused 100.64.0.5)

echo
echo "=========== 3. one public port, two sessions: each reply to its own ==========="
PUB=$(grep "100.64.0.5:30003 .*proto tcp" "$MAP" | grep -oE '200\.150\.0\.[0-9]+:[0-9]+')
UPRIV=$(grep -- "-> ${PUB:-none} proto udp" "$MAP" | grep -oE '100\.64\.0\.5:[0-9]+' | head -1)
echo "  public ${PUB:-?}: tcp from 100.64.0.5:30003, udp from ${UPRIV:-?}"
back() {  # <proto>: what the reply on $PUB was translated to
  vppctl clear trace >/dev/null; vppctl trace add pg-input 1 >/dev/null
  send pg1 "$1" 8.8.8.8 53 "${PUB%:*}" "${PUB#*:}" syn,ack; sleep 0.2
  vppctl show trace
}
if [ -n "$PUB" ]; then RT=$(back TCP); RU=$(back UDP); else RT=; RU=; fi
printf '%s\n' "$RT" | grep "BPA" | sed 's/^/  tcp: /'; printf '%s\n' "$RU" | grep "BPA" | sed 's/^/  udp: /'

echo
echo "=========== 4. a forward for TCP withholds the port from TCP only ==========="
fill UDP 100.64.0.9 50000 1
FP=$(sub 100.64.0.9 | sed -n 's/^  block 0 .* ports \([0-9]*\)-.*/\1/p')
vppctl bpa forward lab tcp "$((FP + 3))" to 100.64.0.9 80 2>&1 | sed 's/^/  /'
fill UDP 100.64.0.9 50001 7
fill TCP 100.64.0.9 51001 8
sub 100.64.0.9 | sed 's/^/  /'
F_UDP=$(each 100.64.0.9 udp); F_REF=$(refused 100.64.0.9)
TOP=$(vppctl show bpa top 5); printf '%s\n' "$TOP" | sed 's/^/  /'

echo
echo "=========== VERDICT ==========="
expect "a ninth session of the same protocol is refused: the block is 8 (${FULL:-none})" test "${FULL:-0}" -eq 1
expect "UDP has 8 sessions with TCP holding its 8 (tcp ${TCP_IN:-?}, udp ${UDP_IN:-?})" test "${UDP_IN:-0}" -eq 8 -a "${TCP_IN:-0}" -eq 8
expect "none of them was refused (${AFTER:-?})" test "${AFTER:-9}" -eq 1
expect "in the one block it had (${BLOCKS:-?})" test "${BLOCKS:-0}" -eq 1
expect "on the same eight public ports" test -n "$T_PORTS" -a "$T_PORTS" = "$U_PORTS"
expect "and a ninth UDP is refused (${OVER:-?})" test "${OVER:-0}" -eq 2
expect_in "the TCP reply reaches the TCP session's own port" "100.64.0.5:30003" "$RT"
expect_in "and the UDP reply the UDP session's" "${UPRIV:-none}" "$RU"
expect "UDP uses the port a TCP forward holds (${F_UDP:-?} of 8)" test "${F_UDP:-0}" -eq 8
expect "and TCP does not: one of eight refused (${F_REF:-?})" test "${F_REF:-0}" -eq 1
expect_in "the ranking gives the fullest protocol, not the sum" "8/8" "$(printf '%s\n' "$TOP" | tr -d ' ')"
verdict
