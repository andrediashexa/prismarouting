#!/bin/sh
# The hold-down queue of released ports (#707).
#
#   sh tools/lab.sh quarantine        the queue gives its consumed front back
#
# WHY THIS LAB EXISTS. The first production box's dataplane aborted out of
# memory after 34.5 hours, in a vector growing inside bpa_session_free(). The
# queue of ports waiting out their hold-down is a vector with a head index, and
# it was reset only when it EMPTIED. lab/soak.sh leaves a tail of silence in
# every cycle, longer than the timeout plus the hold-down, so the queue emptied
# every cycle and the leak could not be seen: it measured the case in which the
# defect does not exist. This lab never lets the queue empty - it sends without
# a pause, so each port released is replaced by the next - and reads the
# length of the vector, which `show bpa quarantine` prints as "held".
#
# NO-OFF-RUN: the old behaviour is the code this fix removed, and a switch added only for this lab to flip would be a second queue to keep; the control is this lab run against 0.160.3's plugin with only `show bpa quarantine` added (numbers in #707), and test/test_bpa_quarantine.c, which is red with the old rule.
set -u

mkdir -p /run/vpp /vpp_plugins /var/log/prisma-routing /etc/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
use_binary_api

SECS=${LAB_SECONDS:-60}

mkdir -p /var/run/frr /etc/frr
printf 'hostname prisma-routing\n' > /etc/frr/zebra.conf
chown -R frr:frr /var/run/frr /etc/frr 2>/dev/null
start_frr
vpp -c "$(startup_conf test)" > /tmp/vpp.log 2>&1 &
wait_vpp

vppctl create packet-generator interface pg0 >/dev/null
vppctl create packet-generator interface pg1 >/dev/null
vppctl set interface state pg0 up; vppctl set interface state pg1 up
vppctl set interface ip address pg0 100.64.3.254/22
vppctl set interface ip address pg1 200.150.0.1/24
vppctl set ip neighbor pg1 200.150.0.2 02:00:00:00:00:02
vppctl ip route add 8.8.0.0/16 via 200.150.0.2 pg1
vppctl bpa pool q inside 100.64.0.0/22 outside 200.150.0.16/28 \
    ports 10000-20000 block 64 mode dynamic max-blocks 8
vppctl set interface bpa in2out pg0
vppctl set interface bpa out2in pg1
# A session lives 2 s, then its port waits 3 s: the queue holds about five
# seconds of releases and, because traffic never stops, never empties.
vppctl bpa timeouts udp 2 port-holddown 3 >/dev/null

held() { vppctl show bpa quarantine | awk '$1 ~ /^[0-9]+$/ {if ($3>m) m=$3} END{print m+0}'; }
waiting() { vppctl show bpa quarantine | awk '$1 ~ /^[0-9]+$/ {if ($2>m) m=$2} END{print m+0}'; }

echo "=========== the queue under traffic that never pauses (${SECS}s) ==========="
# One stream that does not stop. 401 source addresses against 40,000 source
# ports, stepped together, are coprime: the pairs do not repeat for 1,600 s, so
# at 10,000 packets a second every packet opens a session, every session ends
# after the 2 s the box keeps a UDP session, and about 10,000 ports a second go
# into the queue for the whole run.
RATE=10000
vppctl packet-generator new "name s limit 100000000 rate $RATE node ip4-input \
    interface pg0 size 60-60 \
    data { UDP: 100.64.0.1-100.64.1.145 -> 8.8.8.8 \
           UDP: 1024-41023 -> 53 incrementing 8 }" >/dev/null
vppctl packet-generator enable >/dev/null
t=0; HELD_MAX=0; WAIT_MAX=0
while [ "$t" -lt "$SECS" ]; do
  sleep 2; t=$((t+2))
  [ "$t" -eq 10 ] && echo "  sessions at 10 s: $(vppctl show bpa session | tail -1 | tr -d '\r')"
  H=$(held); W=$(waiting)
  [ "$H" -gt "$HELD_MAX" ] && HELD_MAX=$H
  [ "$W" -gt "$WAIT_MAX" ] && WAIT_MAX=$W
  [ $((t % 10)) -eq 0 ] && echo "  t=${t}s waiting $W held $H"
done
vppctl packet-generator disable >/dev/null 2>&1
vppctl show bpa quarantine | sed 's/^/  /'
echo "  most waiting at once: $WAIT_MAX; longest the vector was: $HELD_MAX"

echo
echo "=========== checks ==========="
fails=0
ck() { if [ "$2" = "$3" ]; then echo "  [ ok ] $1"; else echo "  [FAIL] $1 (got '$2', want '$3')"; fails=$((fails+1)); fi; }
ck "the queue held ports the whole run (it did not just empty)" "$([ "$WAIT_MAX" -gt 1000 ] && echo yes || echo no)" yes
ck "the screen names its columns: waiting, held and released-early" \
   "$(vppctl show bpa quarantine | tr -d '\r' | grep -c 'waiting .*held .*released-early')" 1
ck "the vector stays within twice what waits plus 4096" \
   "$([ "$HELD_MAX" -le $(( 2 * WAIT_MAX + 4096 )) ] && echo yes || echo no)" yes
echo
if [ "$fails" -eq 0 ]; then echo "LAB PASSED"; else echo "LAB FAILED: $fails check(s)"; exit 1; fi
